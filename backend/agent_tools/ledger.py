"""Bounded recorded ledger rows, not financial reconstruction or write receipts."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func
from sqlalchemy.orm import Session, sessionmaker
from starlette.concurrency import run_in_threadpool

from backend.agent_tools.portfolio import AccountScope, AllowedIDs, scope_name
from backend.models import PortfolioORM as Account, PortfolioTransactionORM as Transaction
from backend.services.portfolio_accounts import owned_accounts

logger = logging.getLogger(__name__)
PRICE_MEANINGS = {
    "buy": "recorded_unit_price", "sell": "recorded_unit_price",
    "opening": "recorded_unit_cost_non_cash_opening",
    "deposit": "recorded_cash_amount", "withdrawal": "recorded_cash_amount", "dividend": "recorded_cash_amount",
}
TEXT_LIMITS = {"symbol": 64, "type": 16, "currency": 8, "date": 16, "fees_currency": 8, "lot_id": 64, "notes": 20000}


class TransactionSummary(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    id: UUID
    portfolio_id: UUID
    symbol: str = Field(max_length=64)
    type: str = Field(max_length=16)
    shares: float
    price: float | None
    currency: str | None = Field(max_length=8)
    date: str = Field(max_length=16)
    fees: float
    fees_currency: str | None = Field(max_length=8)
    lot_id: str = Field(max_length=64)
    created_at: datetime
    price_semantics: Literal["recorded_unit_price", "recorded_unit_cost_non_cash_opening", "recorded_cash_amount", "not_established_for_recorded_type"]
    issues: list[Literal["recorded_type_unknown", "recorded_negative_price", "recorded_negative_fees", "recorded_security_quantity_nonpositive"]] = Field(default_factory=list, max_length=4)
    truncated_fields: list[Literal["symbol", "type", "currency", "date", "fees_currency", "lot_id", "notes"]] = Field(default_factory=list, max_length=7)


class TransactionDetail(TransactionSummary):
    notes: str = Field(max_length=20000)
    notes_characters: int = Field(ge=0)


class LedgerBase(BaseModel):
    portfolio_id: UUID
    account_scope: AccountScope
    checked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    evidence_scope: Literal["recorded_transaction_rows_only_not_verified_complete_history"] = "recorded_transaction_rows_only_not_verified_complete_history"
    monetary_semantics: Literal["recorded_native_price_amount_and_fee_units_no_fx_or_totals"] = "recorded_native_price_amount_and_fee_units_no_fx_or_totals"
    quantity_semantics: Literal["recorded_asset_units_for_security_rows_cash_rows_do_not_establish_asset_quantity"] = "recorded_asset_units_for_security_rows_cash_rows_do_not_establish_asset_quantity"
    date_semantics: Literal["recorded_calendar_label_not_verified_execution_or_acquisition_time"] = "recorded_calendar_label_not_verified_execution_or_acquisition_time"
    timestamp_semantics: Literal["recorded_creation_wall_time_timezone_not_verified"] = "recorded_creation_wall_time_timezone_not_verified"
    identity_semantics: Literal["stored_transaction_uuid_not_durable_operation_receipt_lot_label_not_holding_uuid"] = "stored_transaction_uuid_not_durable_operation_receipt_lot_label_not_holding_uuid"
    snapshot_semantics: Literal["live_read_not_persisted_no_content_revision"] = "live_read_not_persisted_no_content_revision"
    operation_data_included: Literal[False] = False
    generated_answer: Literal[False] = False
    issues: list[str] = Field(default_factory=list, max_length=2)


class TransactionsResult(LedgerBase):
    status: Literal["available", "partial", "empty", "not_found", "invalid_cursor", "unavailable"]
    transactions: list[TransactionSummary] = Field(default_factory=list, max_length=20)
    has_more: bool = False
    next_after_id: UUID | None = None
    pagination_semantics: Literal["live_uuid_ascending_not_chronological_or_snapshot_keep_portfolio"] = "live_uuid_ascending_not_chronological_or_snapshot_keep_portfolio"


class TransactionResult(LedgerBase):
    status: Literal["available", "partial", "not_found", "unavailable"]
    transaction: TransactionDetail | None = None


def project(row, *, detail=False):
    values, truncated, issues = dict(row._mapping), [], []
    for name, maximum in TEXT_LIMITS.items():
        value = values.get(name)
        if isinstance(value, str) and len(value) > maximum:
            truncated.append(name); values[name] = value[:maximum]
    kind = values["type"]
    values["price_semantics"] = PRICE_MEANINGS.get(kind, "not_established_for_recorded_type")
    if kind not in PRICE_MEANINGS: issues.append("recorded_type_unknown")
    if values["price"] is not None and values["price"] < 0: issues.append("recorded_negative_price")
    if values["fees"] < 0: issues.append("recorded_negative_fees")
    if kind in {"buy", "sell", "opening"} and values["shares"] <= 0: issues.append("recorded_security_quantity_nonpositive")
    values.update(truncated_fields=truncated, issues=issues)
    return (TransactionDetail if detail else TransactionSummary).model_validate(values)


class LedgerReads:
    def __init__(self, sessions: sessionmaker[Session]): self.sessions = sessions

    def _account(self, db: Session, owner: str, ids: AllowedIDs, portfolio_id: str):
        query = owned_accounts(db, owner).with_entities(Account.id).filter(Account.id == portfolio_id)
        return query if ids is None else query.filter(Account.id.in_(ids))

    def _query(self, db: Session, owner: str, ids: AllowedIDs, portfolio_id: str, *, detail=False):
        columns = [Transaction.id, Transaction.portfolio_id, Transaction.shares, Transaction.price, Transaction.fees, Transaction.created_at]
        for name, maximum in TEXT_LIMITS.items():
            if name != "notes" or detail:
                columns.append(func.substr(getattr(Transaction, name), 1, maximum+1).label(name))
        if detail: columns.append(func.length(Transaction.notes).label("notes_characters"))
        query = db.query(*columns).join(Account, Account.id == Transaction.portfolio_id).filter(Account.user_id == owner, Account.id == portfolio_id)
        return query if ids is None else query.filter(Account.id.in_(ids))

    def _read(self, owner: str, ids: AllowedIDs, portfolio_id: str, transaction_id: str | None, limit: int, after_id: str | None):
        detail = transaction_id is not None
        result_type = TransactionResult if detail else TransactionsResult
        base = dict(portfolio_id=portfolio_id, account_scope=scope_name(ids))
        with self.sessions() as db:
            if self._account(db, owner, ids, portfolio_id).first() is None: return result_type(status="not_found", **base)
            query = self._query(db, owner, ids, portfolio_id, detail=detail)
            if detail:
                row = query.filter(Transaction.id == transaction_id).first()
                transaction = project(row, detail=True) if row is not None else None
                return TransactionResult(status="not_found" if transaction is None else "partial" if transaction.truncated_fields or transaction.issues else "available", transaction=transaction, **base)
            if after_id is not None:
                if query.with_entities(Transaction.id).filter(Transaction.id == after_id).first() is None:
                    return TransactionsResult(status="invalid_cursor", issues=["cursor_unavailable_for_scope"], **base)
                query = query.filter(Transaction.id > after_id)
            rows = query.order_by(Transaction.id).limit(limit+1).all()
            transactions = [project(row) for row in rows[:limit]]
            return TransactionsResult(status="partial" if any(t.truncated_fields or t.issues for t in transactions) else "available" if transactions else "empty",
                transactions=transactions, has_more=len(rows)>limit, next_after_id=transactions[-1].id if len(rows)>limit else None, **base)

    async def list(self, owner: str, ids: AllowedIDs, portfolio_id: UUID | str, limit: int = 10, after_id: UUID | str | None = None) -> TransactionsResult:
        if type(limit) is not int or not 1 <= limit <= 20: raise ValueError("Use a limit from 1 to 20")
        portfolio_id = str(UUID(str(portfolio_id)))
        after_id = str(UUID(str(after_id))) if after_id is not None else None
        try: return await run_in_threadpool(self._read, owner, ids, portfolio_id, None, limit, after_id)
        except Exception as error:
            logger.warning("Portfolio ledger listing unavailable (%s)", type(error).__name__)
            return TransactionsResult(status="unavailable", portfolio_id=portfolio_id, account_scope=scope_name(ids), issues=["transaction_read_unavailable"])

    async def get(self, owner: str, ids: AllowedIDs, portfolio_id: UUID | str, transaction_id: UUID | str) -> TransactionResult:
        portfolio_id, transaction_id = str(UUID(str(portfolio_id))), str(UUID(str(transaction_id)))
        try: return await run_in_threadpool(self._read, owner, ids, portfolio_id, transaction_id, 1, None)
        except Exception as error:
            logger.warning("Portfolio transaction detail unavailable (%s)", type(error).__name__)
            return TransactionResult(status="unavailable", portfolio_id=portfolio_id, account_scope=scope_name(ids), issues=["transaction_read_unavailable"])

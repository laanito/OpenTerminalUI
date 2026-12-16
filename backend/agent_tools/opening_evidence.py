"""Bounded recorded opening evidence; no repair, inference or provider work."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import String, cast, func
from starlette.concurrency import run_in_threadpool

from backend.agent_tools.portfolio import AccountScope, AllowedIDs, scope_name
from backend.models import PortfolioORM as Account, PortfolioTransactionORM as Transaction
from backend.services.portfolio_repairs import opening_evidence_view

logger = logging.getLogger(__name__)
MAX_SOURCE_CHARACTERS = 65536
MAX_HISTORY = 5


class RecordedOpening(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    basis_status: Literal["known", "unknown"] = "known"  # Existing legacy default.
    acquisition_date: str | None = Field(default=None, max_length=10)
    provenance: str = Field(max_length=2000)
    contribution_value: float | None = Field(default=None, ge=0, strict=True)
    contribution_currency: str | None = Field(default=None, max_length=8)


class OpeningState(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    transaction_id: UUID
    portfolio_id: UUID
    symbol: str = Field(max_length=64)
    shares: float = Field(gt=0, strict=True)
    observed_date: str = Field(max_length=16)
    price: float | None = Field(ge=0, strict=True)
    currency: str | None = Field(max_length=8)
    opening: RecordedOpening
    evidence_revision: int = Field(ge=0, strict=True)


class OpeningHistory(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    revision: int = Field(ge=0, strict=True)
    price: float | None = Field(ge=0, strict=True)
    currency: str | None = Field(max_length=8)
    opening: RecordedOpening
    repaired_at: str = Field(max_length=64)
    reason: str = Field(max_length=2000)


class OpeningEvidenceResult(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    status: Literal["available", "partial", "not_found", "unavailable"]
    portfolio_id: UUID
    transaction_id: UUID
    account_scope: AccountScope
    evidence: OpeningState | None = None
    history: list[OpeningHistory] = Field(default_factory=list, max_length=MAX_HISTORY)
    history_count: int | None = Field(default=None, ge=0)
    history_truncated: bool = False
    issues: list[str] = Field(default_factory=list, max_length=3)
    checked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    history_semantics: Literal["latest_five_prior_states_newest_first_not_complete_when_truncated"] = "latest_five_prior_states_newest_first_not_complete_when_truncated"
    revision_semantics: Literal["opening_evidence_only_not_account_settings_or_ledger_clock"] = "opening_evidence_only_not_account_settings_or_ledger_clock"
    monetary_semantics: Literal["recorded_unit_cost_and_separate_contribution_value_no_cash_or_fx"] = "recorded_unit_cost_and_separate_contribution_value_no_cash_or_fx"
    date_semantics: Literal["recorded_observation_and_documented_acquisition_not_verified_execution"] = "recorded_observation_and_documented_acquisition_not_verified_execution"
    snapshot_semantics: Literal["single_live_source_read_not_persisted_or_durable_operation_receipt"] = "single_live_source_read_not_persisted_or_durable_operation_receipt"
    raw_operation_data_included: Literal[False] = False
    generated_answer: Literal[False] = False

    @model_validator(mode="after")
    def consistent(self):
        if (self.status in {"available", "partial"}) != (self.evidence is not None):
            raise ValueError("Opening status and source must agree")
        if self.evidence is None and (self.history or self.history_count is not None or self.history_truncated):
            raise ValueError("No source evidence is available")
        return self


def recorded_opening(value):
    if not isinstance(value, dict): raise ValueError("Invalid recorded opening")
    return RecordedOpening.model_validate({key: value[key] for key in RecordedOpening.model_fields if key in value})


class OpeningEvidenceReads:
    def __init__(self, sessions): self.sessions = sessions

    def _read(self, owner, ids, portfolio_id, transaction_id):
        base = dict(portfolio_id=portfolio_id, transaction_id=transaction_id, account_scope=scope_name(ids))
        # Bound JSON and scalar text in the SAME source query, before decoding.
        # No ORM read can race a size preflight and materialize an enlarged body.
        columns = [Transaction.id, Transaction.portfolio_id, Transaction.shares, Transaction.price,
            func.substr(Transaction.symbol,1,65).label("symbol"),
            func.substr(Transaction.date,1,17).label("date"),
            func.substr(Transaction.currency,1,9).label("currency"),
            func.substr(cast(Transaction.operation_data,String),1,MAX_SOURCE_CHARACTERS+1).label("operation_json")]
        with self.sessions() as db:
            query = db.query(*columns).join(Account,Account.id==Transaction.portfolio_id).filter(
                Account.user_id==owner, Account.id==portfolio_id, Transaction.id==transaction_id, Transaction.type=="opening")
            if ids is not None: query=query.filter(Account.id.in_(ids))
            row=query.first()
            if row is None: return OpeningEvidenceResult(status="not_found",**base)
            raw=row.operation_json
            if not isinstance(raw,str) or len(raw)>MAX_SOURCE_CHARACTERS:
                return OpeningEvidenceResult(status="unavailable",issues=["opening_source_exceeds_bounds_or_invalid"],**base)
            data=json.loads(raw)
            if not isinstance(data,dict): raise ValueError("Invalid opening source")
            if not data.get("opening"): return OpeningEvidenceResult(status="not_found",**base)
            values=dict(row._mapping);values.pop("operation_json")
            values["operation_data"]=data
            view=opening_evidence_view(SimpleNamespace(**values),portfolio_id)
            history=view.pop("evidence_history")
            view.pop("applied_repairs")  # No hashes, repair IDs or unrelated raw JSON.
            if not isinstance(history,list): raise ValueError("Invalid opening history")
            view["opening"]=recorded_opening(view["opening"])
            current=OpeningState.model_validate(view)
            recent=[]
            for entry in reversed(history[-MAX_HISTORY:]):
                if not isinstance(entry,dict): raise ValueError("Invalid prior evidence")
                item={key:entry[key] for key in OpeningHistory.model_fields if key in entry}
                item["opening"]=recorded_opening(item.get("opening"))
                recent.append(OpeningHistory.model_validate(item))
            issues=["opening_history_truncated"] if len(history)>MAX_HISTORY else []
            if current.opening.basis_status=="known" and (current.price is None or current.currency is None or current.opening.acquisition_date is None):
                issues.append("recorded_basis_incomplete")
            elif current.opening.basis_status=="unknown" and (current.price is not None or current.currency is not None):
                issues.append("recorded_basis_inconsistent")
            return OpeningEvidenceResult(status="partial" if issues else "available",evidence=current,history=recent,
                history_count=len(history),history_truncated=len(history)>MAX_HISTORY,issues=issues,**base)

    async def get(self, owner: str, ids: AllowedIDs, portfolio_id: UUID | str, transaction_id: UUID | str):
        portfolio_id,transaction_id=str(UUID(str(portfolio_id))),str(UUID(str(transaction_id)))
        try: return await run_in_threadpool(self._read,owner,ids,portfolio_id,transaction_id)
        except Exception as error:
            logger.warning("Portfolio opening evidence unavailable (%s)",type(error).__name__)
            return OpeningEvidenceResult(status="unavailable",portfolio_id=portfolio_id,transaction_id=transaction_id,
                account_scope=scope_name(ids),issues=["opening_evidence_unavailable"])

"""Expiring source-content reviews; no financial data is stored in the manifest."""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from uuid import UUID, uuid4
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import String, cast, func, select

from backend.models import PortfolioORM as Account, PortfolioHoldingORM as Holding, PortfolioTransactionORM as Transaction
from backend.models.agent_mutation import PortfolioDeleteReview
from backend.models import PortfolioCashRecovery
from backend.services.agent_mutations import AgentMutationStore, MutationError
from backend.services.portfolio_accounts import owned_account, PortfolioAccountError

DELETE_SCOPES = frozenset({"connection:read", "portfolio:read", "portfolio:accounts:delete"})
MAX_HOLDINGS, MAX_TRANSACTIONS, MAX_SOURCE_CHARS, MAX_SOURCE_BYTES = 100, 500, 250000, 1048576
MAX_REVIEWS, REVIEW_SECONDS = 100, 600


class ReviewRequired(MutationError): code = "portfolio_delete_review_unavailable_or_expired"
class ReviewConflict(MutationError): code = "portfolio_delete_content_changed"
class ReviewTooLarge(MutationError): code = "portfolio_delete_scope_too_large"
class ReviewLimited(MutationError): code = "portfolio_delete_review_admission_limited"


class DeleteReviewResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["ready", "not_found", "scope_too_large", "unavailable", "admission_limited"]
    portfolio_id: UUID
    review_id: UUID | None = None
    settings_revision: int | None = None
    holdings_count: int | None = None
    transactions_count: int | None = None
    recorded_opening_cash_nonzero: bool | None = None
    recorded_currency: str | None = Field(default=None, max_length=8)
    created_at: int | None = None
    expires_at: int | None = None
    scope_semantics: Literal["delete_account_and_cascaded_holdings_ledger_invalidate_owned_derived_chunks"] = "delete_account_and_cascaded_holdings_ledger_invalidate_owned_derived_chunks"
    retained_semantics: Literal["contextual_notes_journal_saved_evidence_and_receipts_are_not_deleted"] = "contextual_notes_journal_saved_evidence_and_receipts_are_not_deleted"
    guard_semantics: Literal["bounded_current_persisted_content_not_history_or_market_valuation"] = "bounded_current_persisted_content_not_history_or_market_valuation"
    financial_semantics: Literal["record_removal_not_broker_execution_or_cash_transfer"] = "record_removal_not_broker_execution_or_cash_transfer"
    source_bodies_included: Literal[False] = False
    provider_access: Literal[False] = False
    generated_answer: Literal[False] = False


def snapshot(db, owner, portfolio_id):
    """Caller holds account FOR UPDATE (SQLite writer); all app child writers do too.

    Also lock existing child rows. PG parent row lock blocks new FK children;
    direct unsupported SQL with disabled constraints is outside this contract.
    """
    header = db.execute(select(Account.id, Account.revision, func.substr(Account.currency,1,9).label("currency"), Account.starting_cash).where(
        Account.id == portfolio_id, Account.user_id == owner).with_for_update()).one()
    models = [(Account, 1), (Holding, MAX_HOLDINGS), (Transaction, MAX_TRANSACTIONS)]
    recovery_id = db.scalar(select(Account.opening_cash_recovery_id).where(Account.id==portfolio_id,Account.user_id==owner))
    if recovery_id:
        models.append((PortfolioCashRecovery, 1))
    queries, total = [], 0
    for model, maximum in models:
        columns = list(model.__table__.columns)
        size = sum(func.coalesce(func.length(cast(column, String)), 0) for column in columns)
        query = db.query(*columns)
        if model is Account: query = query.filter(Account.id == portfolio_id, Account.user_id == owner)
        else:
            query = query.join(Account, Account.id == model.portfolio_id).filter(Account.id == portfolio_id, Account.user_id == owner)
            if model is PortfolioCashRecovery:
                query = query.filter(model.id==recovery_id,model.user_id==owner)
        query = query.order_by(model.id).limit(maximum+1)
        sizes = query.with_entities(model.id, size.label("characters")).with_for_update().all()
        if len(sizes)>maximum: raise ReviewTooLarge()
        total += sum(row.characters for row in sizes)
        if total>MAX_SOURCE_CHARS: raise ReviewTooLarge()
        queries.append(query)
    # Use only persisted columns, with deterministic keys/order; preserve null/0,
    # narratives and ALL embedded operation evidence in the guard, never output.
    groups = [[dict(row._mapping) for row in query.with_for_update().all()] for query in queries]
    def encode(value):
        if isinstance(value, (date, datetime)): return value.isoformat()
        raise ValueError("Unsupported source type")
    encoded = json.dumps(groups,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False,default=encode).encode("utf-8")
    if len(encoded)>MAX_SOURCE_BYTES: raise ReviewTooLarge()
    return header, len(groups[1]), len(groups[2]), hashlib.sha256(encoded).hexdigest()


class AccountDeletionReviews:
    def __init__(self, oauth):
        self.oauth, self.sessions = oauth, oauth.sessions
        self.policy = AgentMutationStore(oauth, tool="portfolio_delete")

    def review(self, token, portfolio_id):
        from backend.agent_tools.portfolio_mutations import PortfolioAccountMutations, AccountNotFound
        target=str(UUID(str(portfolio_id)))
        principal=self.policy._preflight(token)
        try:
            with self.sessions.begin() as db:
                principal=self.policy._locked(db,token,principal)
                if principal.portfolio_ids is not None and target not in principal.portfolio_ids:
                    return DeleteReviewResult(status="not_found",portfolio_id=target)
                PortfolioAccountMutations.authorize(db,principal,target)
                owned_account(db,target,principal.owner_id,lock=True)
                header,holdings,transactions,fingerprint=snapshot(db,principal.owner_id,target)
                now=self.oauth._now()
                db.query(PortfolioDeleteReview).filter(PortfolioDeleteReview.user_id==principal.owner_id,
                    PortfolioDeleteReview.expires_at<=now).delete(synchronize_session=False)
                count=db.scalar(select(func.count()).select_from(PortfolioDeleteReview).where(PortfolioDeleteReview.user_id==principal.owner_id))
                if count>=MAX_REVIEWS: raise ReviewLimited()
                row=PortfolioDeleteReview(id=str(uuid4()),user_id=principal.owner_id,portfolio_id=target,settings_revision=header.revision,
                    source_fingerprint=fingerprint,fingerprint_version=2,holdings_count=holdings,transactions_count=transactions,
                    created_at=now,expires_at=now+REVIEW_SECONDS)
                db.add(row);db.flush()
                result=DeleteReviewResult(status="ready",portfolio_id=target,review_id=row.id,settings_revision=header.revision,
                    holdings_count=holdings,transactions_count=transactions,recorded_opening_cash_nonzero=header.starting_cash!=0,
                    recorded_currency=header.currency,created_at=row.created_at,expires_at=row.expires_at)
                self.policy._verify(db,token)
                return result
        except AccountNotFound:return DeleteReviewResult(status="not_found",portfolio_id=target)
        except PortfolioAccountError as error:
            if error.status==404:return DeleteReviewResult(status="not_found",portfolio_id=target)
            return DeleteReviewResult(status="unavailable",portfolio_id=target)
        except ReviewTooLarge:return DeleteReviewResult(status="scope_too_large",portfolio_id=target)
        except ReviewLimited:return DeleteReviewResult(status="admission_limited",portfolio_id=target)

    def check(self, db, principal, target, review_id):
        row=db.scalar(select(PortfolioDeleteReview).where(PortfolioDeleteReview.id==review_id,
            PortfolioDeleteReview.user_id==principal.owner_id,PortfolioDeleteReview.portfolio_id==target).with_for_update())
        if row is None or row.expires_at<=self.oauth._now() or row.fingerprint_version!=2 or row.used_at is not None: raise ReviewRequired()
        owned_account(db,target,principal.owner_id,lock=True)
        header,holdings,transactions,fingerprint=snapshot(db,principal.owner_id,target)
        if (header.revision,holdings,transactions,fingerprint)!=(row.settings_revision,row.holdings_count,row.transactions_count,row.source_fingerprint):raise ReviewConflict()
        if row.expires_at<=self.oauth._now(): raise ReviewRequired()
        row.used_at=self.oauth._now()
        return row.settings_revision

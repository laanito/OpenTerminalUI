"""Separately consented funded-base review, guarded setting and original receipts."""
from __future__ import annotations

import json
from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select

from backend.models import PortfolioFundedBaseChange as Change
from backend.agent_tools.portfolio import AccountScope, scope_name
from backend.agent_tools.portfolio_mutations import AccountCurrency, AccountRevision
from backend.agent_tools.portfolio_operations import PortfolioOperations, OperationNotFound
from backend.services import portfolio_funded_base as domain
from backend.services.agent_mutations import (AgentMutationStore, MutationError, MutationOutcome,
    MutationReceipt, MutationConflict, RevisionConflict, _operation_id)

SCOPES = frozenset({"connection:read", "portfolio:read", "portfolio:base:funded:write"})
TOOL = "portfolio_funded_base_set"


class FundedContextUnavailable(MutationError): code = "funded_base_context_unavailable"
class FundedSourceChanged(MutationError): code = "funded_base_source_changed"
class FundedSourceInvalid(MutationError): code = "funded_base_source_ineligible_or_invalid"


class OriginalFundedOrigin(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    opening_amount: float = Field(gt=0, strict=True)
    origin_status: Literal["recorded", "recovered"]
    origin_currency: AccountCurrency
    origin_boundary: date
    evidence_revision: AccountRevision | None
    evidence_recorded_at: datetime | None

    @model_validator(mode="after")
    def evidence_clock(self):
        recovered = self.origin_status == "recovered"
        if recovered != (self.evidence_revision is not None) or recovered != (self.evidence_recorded_at is not None):
            raise ValueError("Origin and evidence clocks must agree")
        return self


class FundedBaseReview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["ready", "not_found", "unavailable"]
    portfolio_id: UUID
    account_scope: AccountScope
    currency: AccountCurrency | None = None
    settings_revision: AccountRevision | None = None
    origin: OriginalFundedOrigin | None = None
    source_fingerprint: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    issues: list[str] = Field(default_factory=list, max_length=1)
    review_semantics: Literal["live_source_guard_not_persisted_approval_or_verified_funding"] = "live_source_guard_not_persisted_approval_or_verified_funding"
    narratives_included: Literal[False] = False
    generated_answer: Literal[False] = False

    @model_validator(mode="after")
    def coherent(self):
        fields = (self.currency, self.settings_revision, self.origin, self.source_fingerprint)
        if self.status == "ready":
            if any(value is None for value in fields) or self.issues:raise ValueError("Ready review requires guarded origin")
        elif any(value is not None for value in fields):raise ValueError("Failed review cannot contain source fields")
        return self


class OriginalFundedChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    portfolio_id: UUID
    before_currency: AccountCurrency
    after_currency: AccountCurrency
    prior_settings_revision: AccountRevision
    resulting_settings_revision: AccountRevision
    origin: OriginalFundedOrigin
    intent: Literal["reporting_base_setting_only"]
    reason: str = Field(min_length=1, max_length=2000)
    recorded_at: datetime


class FundedBaseResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["found", "not_found"] = "found"
    receipt: MutationReceipt | None = None
    change: OriginalFundedChange | None = None
    indexing_requested: Literal[False] = False
    indexing_status: Literal["not_checked"] = "not_checked"
    result_semantics: Literal["original_committed_outcome_not_current_settings_or_origin"] = "original_committed_outcome_not_current_settings_or_origin"
    financial_semantics: Literal["reporting_base_only_no_native_money_conversion_or_funding"] = "reporting_base_only_no_native_money_conversion_or_funding"
    revision_semantics: Literal["original_resulting_settings_revision_not_evidence_or_manifest_clock"] = "original_resulting_settings_revision_not_evidence_or_manifest_clock"
    timestamp_semantics: Literal["recorded_wall_times_timezone_not_verified"] = "recorded_wall_times_timezone_not_verified"

    @model_validator(mode="after")
    def coherent(self):
        if self.status == "not_found":
            if self.receipt is not None or self.change is not None:raise ValueError("Missing outcome cannot include a receipt")
        else:
            r, c = self.receipt, self.change
            if r is None or c is None or r.tool != TOOL or r.record_id is not None:raise ValueError("Original receipt required")
            unchanged = c.before_currency == c.after_currency
            if (r.resource_revision != c.resulting_settings_revision
                    or r.result_code != ("unchanged" if unchanged else "updated")
                    or c.resulting_settings_revision != c.prior_settings_revision + (0 if unchanged else 1)):
                raise ValueError("Original settings outcome mismatch")
        return self


class FundedBases:
    def __init__(self, oauth):
        self.oauth, self.sessions = oauth, oauth.sessions
        self.store = AgentMutationStore(oauth, tool=TOOL)

    @staticmethod
    def review_in_session(db, owner, ids, pid):
        base = dict(portfolio_id=pid, account_scope=scope_name(ids))
        if ids is not None and pid not in ids:return FundedBaseReview(status="not_found", **base)
        try:
            view = domain.review_funded_base(db, owner, pid)
            origin = OriginalFundedOrigin.model_validate({key:view[key] for key in OriginalFundedOrigin.model_fields})
            return FundedBaseReview(status="ready", currency=view["currency"], settings_revision=view["settings_revision"],
                origin=origin, source_fingerprint=view["source_fingerprint"], **base)
        except domain.FundedBaseError as error:
            return FundedBaseReview(status="not_found" if error.status == 404 else "unavailable",
                issues=[] if error.status == 404 else [FundedSourceInvalid.code], **base)
        except Exception:return FundedBaseReview(status="unavailable", issues=["funded_base_review_unavailable"], **base)

    def review(self, token, portfolio_id):
        pid = str(UUID(str(portfolio_id))); initial = self.store._preflight(token)
        with self.sessions.begin() as db:
            principal = self.store._locked(db, token, initial)
            result = self.review_in_session(db, principal.owner_id, principal.portfolio_ids, pid)
            self.store._verify(db, token)
            return result

    @staticmethod
    def authorize(db, principal, target, *, intended=None):
        row = db.execute(select(Change.user_id, Change.portfolio_id).where(Change.id == target)).first()
        if row is not None:
            if row.user_id != principal.owner_id or (intended is not None and row.portfolio_id != intended):
                raise FundedContextUnavailable()
            pid = row.portfolio_id
        elif intended is not None:pid = intended
        else:raise FundedContextUnavailable()
        try:PortfolioOperations.authorize_account(db, principal, pid)
        except OperationNotFound:raise FundedContextUnavailable() from None

    @staticmethod
    def original_change(db, owner, target):
        row = domain._record(db, owner, identity=target)
        if row is None:raise FundedContextUnavailable()
        origin = OriginalFundedOrigin.model_validate({key:row[key] for key in OriginalFundedOrigin.model_fields})
        fields = {key:row[key] for key in OriginalFundedChange.model_fields if key != "origin"}
        return row, OriginalFundedChange(origin=origin, **fields)

    def apply(self, db, principal, target, request):
        if target != domain.funded_base_manifest_id(principal.owner_id, request["operation_id"]):raise FundedContextUnavailable()
        payload = domain.FundedBaseRequest.model_validate_json(json.dumps({key:request[key] for key in domain.FundedBaseRequest.model_fields}))
        try:
            result = domain.set_funded_base(db, principal.owner_id, request["portfolio_id"],
                operation_id=request["operation_id"], actor=principal.client_id, request=payload)
        except domain.FundedBaseError as error:
            if error.status == 404:raise FundedContextUnavailable() from None
            if "revision changed" in error.detail:raise RevisionConflict() from None
            if "source changed" in error.detail:raise FundedSourceChanged() from None
            if "identity conflict" in error.detail:raise MutationConflict() from None
            raise FundedSourceInvalid() from None
        if result["replayed"]:raise MutationConflict()  # Never adopt internal-only outcomes as new MCP commits.
        return MutationOutcome(result_code=result["result_code"], resource_revision=result["resource_revision"])

    def result(self, token, receipt):
        initial = self.store._preflight(token)
        with self.sessions.begin() as db:
            principal = self.store._locked(db, token, initial)
            self.authorize(db, principal, receipt.target_id)
            row, change = self.original_change(db, principal.owner_id, receipt.target_id)
            if row["resulting_settings_revision"] != receipt.resource_revision or row["result_code"] != receipt.result_code:raise FundedContextUnavailable()
            self.store._verify(db, token)
            return FundedBaseResult(receipt=receipt, change=change)

    def execute(self, token, operation_id, portfolio_id, request: domain.FundedBaseRequest):
        operation_id = _operation_id(operation_id); request = domain.FundedBaseRequest.model_validate(request)
        pid = str(UUID(str(portfolio_id))); principal = self.store._preflight(token)
        target = domain.funded_base_manifest_id(principal.owner_id, operation_id)
        def authorize(db, current, resource):return self.authorize(db, current, resource, intended=pid)
        receipt = self.store.execute(token, operation_id=operation_id, target_id=target,
            payload=dict(operation_id=operation_id, portfolio_id=pid, **request.model_dump(mode="json")),
            authorize_target=authorize, apply=self.apply)
        return self.result(token, receipt)

    def lookup(self, token, operation_id):
        receipt = self.store.lookup(token, operation_id=operation_id, authorize_target=self.authorize)
        return self.result(token, receipt) if receipt else FundedBaseResult(status="not_found")

"""Separately consented legacy opening-cash recovery and original receipts."""
from __future__ import annotations

import json
from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select

from backend.models import PortfolioCashRecovery as Recovery
from backend.agent_tools.portfolio_operations import PortfolioOperations, OperationNotFound
from backend.agent_tools.portfolio_mutations import AccountCurrency
from backend.services import portfolio_cash_recovery as domain
from backend.services.agent_mutations import (
    AgentMutationStore, MutationError, MutationOutcome, MutationReceipt,
    MutationConflict, RevisionConflict, _operation_id,
)

SCOPES=frozenset({"connection:read","portfolio:read","portfolio:cash:evidence","portfolio:cash:evidence:write"})
TOOL="portfolio_opening_cash_recover"
CashEvidenceRevision=Annotated[int,Field(ge=0,le=9223372036854775807,strict=True,description="Reviewed opening-CASH evidence revision, not settings revision. Keep original guards on exact retries; never auto-advance on conflict.")]


class CashContextUnavailable(MutationError): code="opening_cash_context_unavailable"
class CashSourceChanged(MutationError): code="opening_cash_source_changed"
class CashSourceInvalid(MutationError): code="opening_cash_source_ineligible_or_invalid"


class OriginalCashEvidence(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False)
    amount: float = Field(ge=0,strict=True)
    currency: AccountCurrency
    boundary_date: date
    revision: int = Field(ge=1,le=9223372036854775807,strict=True)
    provenance: str = Field(min_length=1,max_length=2000)
    reason: str = Field(min_length=1,max_length=2000)
    recorded_at: datetime


class OriginalCashChange(BaseModel):
    model_config=ConfigDict(extra="forbid")
    portfolio_id: UUID
    before: OriginalCashEvidence | None
    after: OriginalCashEvidence
    outcome_recorded_at: datetime


class CashRecoveryResult(BaseModel):
    model_config=ConfigDict(extra="forbid")
    status: Literal["found","not_found"] = "found"
    receipt: MutationReceipt | None = None
    change: OriginalCashChange | None = None
    indexing_requested: Literal[False] = False
    indexing_status: Literal["not_checked"] = "not_checked"
    result_semantics: Literal["original_committed_outcome_not_current_evidence"] = "original_committed_outcome_not_current_evidence"
    financial_semantics: Literal["documented_origin_changes_valuation_no_amount_cash_event_or_base_edit"] = "documented_origin_changes_valuation_no_amount_cash_event_or_base_edit"
    revision_semantics: Literal["opening_cash_evidence_not_account_settings_or_manifest_version"] = "opening_cash_evidence_not_account_settings_or_manifest_version"
    timestamp_semantics: Literal["recorded_wall_times_timezone_not_verified"] = "recorded_wall_times_timezone_not_verified"

    @model_validator(mode="after")
    def coherent(self):
        if self.status=="not_found":
            if self.receipt is not None or self.change is not None:raise ValueError("Missing outcome cannot include evidence")
        else:
            if self.receipt is None or self.change is None or self.receipt.tool!=TOOL or self.receipt.record_id is not None:
                raise ValueError("Original receipt and evidence required")
            prior=self.change.before
            if self.receipt.resource_revision!=self.change.after.revision:raise ValueError("Original evidence revision mismatch")
            if self.receipt.result_code=="unchanged":
                if prior is None or prior!=self.change.after:raise ValueError("No-op must retain original evidence")
            elif self.receipt.result_code!="updated" or self.change.after.revision!=(prior.revision if prior else 0)+1:
                raise ValueError("Updated evidence must advance its own revision")
        return self


class CashRecoveries:
    def __init__(self,oauth):
        self.oauth,self.sessions=oauth,oauth.sessions
        self.store=AgentMutationStore(oauth,tool=TOOL)

    @staticmethod
    def authorize(db,principal,target,*,intended=None):
        row=db.execute(select(Recovery.user_id,Recovery.portfolio_id).where(Recovery.id==target)).first()
        if row is not None:
            if row.user_id!=principal.owner_id or (intended is not None and row.portfolio_id!=intended):
                raise CashContextUnavailable()
            try:PortfolioOperations.authorize_account(db,principal,row.portfolio_id)
            except OperationNotFound:raise CashContextUnavailable() from None
        elif intended is not None:
            try:PortfolioOperations.authorize_account(db,principal,intended)
            except OperationNotFound:raise CashContextUnavailable() from None
        else:raise CashContextUnavailable()

    @staticmethod
    def original_change(db,owner,target):
        row=domain._record(db,owner,identity=target)
        if row is None:raise CashContextUnavailable()
        prior=domain._record(db,owner,identity=row["prior_id"],portfolio_id=row["portfolio_id"]) if row["prior_id"] else None
        if ((prior is None)!=(row["prior_revision"]==0)
                or (prior is not None and (prior["revision"]!=row["prior_revision"] or prior["result_code"]!="updated"))):
            raise CashContextUnavailable()
        def evidence(value):
            return OriginalCashEvidence.model_validate({key:value[key] for key in OriginalCashEvidence.model_fields})
        before=evidence(prior) if prior else None
        # A no-op outcome's recording time is operational metadata, not a new
        # source-evidence recording time. The current head/history stayed intact.
        after=before if row["result_code"]=="unchanged" else evidence(row)
        return row,OriginalCashChange(portfolio_id=row["portfolio_id"],before=before,after=after,outcome_recorded_at=row["recorded_at"])

    def apply(self,db,principal,target,request):
        pid=request["portfolio_id"]
        if target!=domain.recovery_manifest_id(principal.owner_id,request["operation_id"]):raise CashContextUnavailable()
        payload=domain.RecoveryRequest.model_validate_json(json.dumps({key:request[key] for key in domain.RecoveryRequest.model_fields}))
        try:
            result=domain.recover_opening_cash(db,principal.owner_id,pid,operation_id=request["operation_id"],actor=principal.client_id,request=payload)
        except domain.RecoveryError as error:
            if error.status==404:raise CashContextUnavailable() from None
            if "revision changed" in error.detail:raise RevisionConflict() from None
            if "source changed" in error.detail:raise CashSourceChanged() from None
            if "identity conflict" in error.detail:raise MutationConflict() from None
            raise CashSourceInvalid() from None
        if result["replayed"]:raise MutationConflict()  # Never manufacture a new MCP receipt for an earlier internal-only outcome.
        return MutationOutcome(result_code=result["result_code"],resource_revision=result["resource_revision"])

    def result(self,token,receipt):
        initial=self.store._preflight(token)
        with self.sessions.begin() as db:
            principal=self.store._locked(db,token,initial)
            self.authorize(db,principal,receipt.target_id)
            row,change=self.original_change(db,principal.owner_id,receipt.target_id)
            if row["revision"]!=receipt.resource_revision or row["result_code"]!=receipt.result_code:raise CashContextUnavailable()
            self.store._verify(db,token)
            return CashRecoveryResult(receipt=receipt,change=change)

    def execute(self,token,operation_id,portfolio_id,request: domain.RecoveryRequest):
        operation_id=_operation_id(operation_id)
        request=domain.RecoveryRequest.model_validate(request)
        pid=str(UUID(str(portfolio_id)));principal=self.store._preflight(token)
        target=domain.recovery_manifest_id(principal.owner_id,operation_id)
        def authorize(db,current,resource):return self.authorize(db,current,resource,intended=pid)
        receipt=self.store.execute(token,operation_id=operation_id,target_id=target,
            payload=dict(operation_id=operation_id,portfolio_id=pid,**request.model_dump(mode="json")),authorize_target=authorize,apply=self.apply)
        return self.result(token,receipt)

    def lookup(self,token,operation_id):
        receipt=self.store.lookup(token,operation_id=operation_id,authorize_target=self.authorize)
        return self.result(token,receipt) if receipt else CashRecoveryResult(status="not_found")

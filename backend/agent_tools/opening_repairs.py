"""Revision-guarded opening evidence repair, not general ledger correction."""
from __future__ import annotations

import math
from typing import Annotated, Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import String, cast, func, select

from backend.agent_tools.portfolio_operations import OpeningEvidence, NullableOperationCurrency, PortfolioOperations
from backend.agent_tools.opening_evidence import MAX_SOURCE_CHARACTERS
from backend.models import PortfolioORM as Account, PortfolioHoldingORM as Holding, PortfolioTransactionORM as Transaction
from backend.models import PortfolioEvidenceRepairContext as RepairContext
from backend.services.agent_mutations import AgentMutationStore, MutationError, MutationDenied, MutationOutcome, MutationReceipt, RevisionConflict, _operation_id
from backend.services.portfolio_accounts import PortfolioAccountError
from backend.services.portfolio_repairs import PortfolioOpeningRepairRequest, PortfolioRepairError, repair_opening

REPAIR_SCOPES=frozenset({"connection:read","portfolio:read","portfolio:evidence","portfolio:evidence:write"})
EvidenceRevision=Annotated[int,Field(ge=0,le=9223372036854775806,strict=True,
    description="Reviewed OPENING EVIDENCE revision, not account settings or ledger revision. Keep unchanged on exact retries; never automatically advance after conflict.")]


class EvidenceRepairNotFound(MutationError): code="opening_evidence_target_not_found"
class EvidenceRepairInvalid(MutationError): code="opening_evidence_repair_invalid"
class EvidenceRepairConflict(MutationError): code="opening_evidence_repair_state_conflict"
class EvidenceSourceTooLarge(MutationError): code="opening_evidence_source_exceeds_bounds"
class EvidenceContextUnavailable(MutationError): code="opening_evidence_context_unavailable"


class OpeningRepairChanges(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False)
    unit_price: float | None = Field(ge=0,strict=True)
    currency: NullableOperationCurrency
    opening: OpeningEvidence
    reason: str = Field(min_length=1,max_length=2000)

    @model_validator(mode="after")
    def valid_evidence(self):
        self.domain(UUID(int=1),0)
        return self

    def domain(self,repair_id,expected_revision):
        return PortfolioOpeningRepairRequest(repair_id=repair_id,expected_revision=expected_revision,
            price=self.unit_price,currency=self.currency,opening=self.opening,reason=self.reason)


class OriginalEvidenceRepair(BaseModel):
    model_config=ConfigDict(extra="forbid")
    transaction_id: UUID
    portfolio_id: UUID
    semantics: Literal["original_opening_repair_context_not_current_evidence_or_balances"] = "original_opening_repair_context_not_current_evidence_or_balances"


class EvidenceRepairResult(BaseModel):
    status: Literal["found","not_found"] = "found"
    receipt: MutationReceipt | None = None
    repair: OriginalEvidenceRepair | None = None
    indexing_requested: Literal[False] = False
    indexing_status: Literal["not_checked"] = "not_checked"
    effect: Literal["recorded_opening_evidence_and_existing_lot_basis_only_no_quantity_or_cash_event"] = "recorded_opening_evidence_and_existing_lot_basis_only_no_quantity_or_cash_event"
    revision_semantics: Literal["original_committed_opening_evidence_revision_not_current_or_account_settings"] = "original_committed_opening_evidence_revision_not_current_or_account_settings"


class OpeningRepairs:
    def __init__(self,oauth):
        self.oauth,self.sessions=oauth,oauth.sessions
        self.store=AgentMutationStore(oauth,tool="portfolio_opening_evidence_repair")

    @classmethod
    def authorize(cls,db,principal,target,*,intended=None):
        context=db.get(RepairContext,target)
        if context is not None:
            if context.user_id!=principal.owner_id: raise EvidenceRepairNotFound()
            if intended is not None and context.portfolio_id!=intended: raise EvidenceRepairNotFound()
            PortfolioOperations.authorize_account(db,principal,context.portfolio_id)
            source=db.execute(select(Transaction.portfolio_id).where(Transaction.id==target).with_for_update()).first()
            if source is not None and source.portfolio_id!=context.portfolio_id: raise EvidenceRepairNotFound()
        elif intended is not None:
            PortfolioOperations.authorize_account(db,principal,intended)
            if db.scalar(select(Transaction.id).where(Transaction.id==target,Transaction.portfolio_id==intended)) is None:
                raise EvidenceRepairNotFound()
        else: raise EvidenceContextUnavailable()

    @staticmethod
    def guard(db,owner,pid,target):
        account=db.execute(select(*(func.length(getattr(Account,key)) for key in ("description","name","currency","benchmark_symbol"))).where(Account.id==pid,Account.user_id==owner)).first()
        if account is None: raise EvidenceRepairNotFound()
        if any((n or 0)>limit for n,limit in zip(account,(20000,128,8,32))):raise EvidenceSourceTooLarge()
        lengths=("notes","symbol","lot_id","date","currency","fees_currency")
        header=db.execute(select(Transaction.type,func.length(cast(Transaction.operation_data,String)),
            *(func.length(getattr(Transaction,key)) for key in lengths)).where(
            Transaction.id==target,Transaction.portfolio_id==pid).with_for_update()).first()
        if header is None or header[0]!="opening": raise EvidenceRepairNotFound()
        if header[1] is None or header[1]>MAX_SOURCE_CHARACTERS or any((n or 0)>limit for n,limit in zip(header[2:],(20000,64,64,16,8,8))):
            raise EvidenceSourceTooLarge()
        # Source JSON is bounded and locked before shared ORM loading. Validate
        # the mutable evidence clock before a shared increment can overflow BIGINT.
        row=db.get(Transaction,target,populate_existing=True)
        data=row.operation_data
        if not isinstance(data,dict) or not isinstance(data.get("opening"),dict):raise EvidenceRepairInvalid()
        revision=data.get("evidence_revision",0)
        if type(revision) is not int or not 0<=revision<9223372036854775807:raise EvidenceRepairInvalid()
        if not math.isfinite(row.shares) or row.shares<=0 or (row.price is not None and (not math.isfinite(row.price) or row.price<0)):
            raise EvidenceRepairInvalid()
        lots=db.query(Holding.shares,Holding.cost_basis_per_share,func.length(Holding.notes),func.length(Holding.cost_basis_currency)).filter_by(
            portfolio_id=pid,symbol=row.symbol,lot_id=row.lot_id).limit(2).with_for_update().all()
        if len(lots)>1:raise EvidenceRepairConflict()
        for shares,cost,notes,currency in lots:
            if (notes or 0)>20000 or (currency or 0)>8:raise EvidenceSourceTooLarge()
            if not math.isfinite(shares) or shares<=0 or (cost is not None and (not math.isfinite(cost) or cost<0)):raise EvidenceRepairInvalid()

    def apply_for(self,operation_id):
        def apply(db,principal,target,request):
            pid=request["portfolio_id"]
            self.guard(db,principal.owner_id,pid,target)
            changes=OpeningRepairChanges.model_validate(request["changes"])
            repair_id=uuid5(NAMESPACE_URL,f"openterminalui:opening-evidence-repair:{principal.owner_id}:{operation_id}")
            try:
                outcome=repair_opening(db,principal.owner_id,pid,target,changes.domain(repair_id,request["expected_revision"]))
            except PortfolioRepairError as error:
                if error.status==404:raise EvidenceRepairNotFound() from None
                if error.status==409:
                    if "Opening evidence changed" in error.detail:raise RevisionConflict() from None
                    raise EvidenceRepairConflict() from None
                raise EvidenceRepairInvalid() from None
            except PortfolioAccountError as error:
                if error.status==404:raise EvidenceRepairNotFound() from None
                raise EvidenceRepairConflict() from None
            # The audit grows inside the SAME transaction. Fail closed if its
            # new size would make the source unreadable through the evidence tool.
            size=db.scalar(select(func.length(cast(Transaction.operation_data,String))).where(Transaction.id==target))
            if size is None or size>MAX_SOURCE_CHARACTERS:raise EvidenceSourceTooLarge()
            if db.get(RepairContext,target) is None:
                db.add(RepairContext(id=target,user_id=principal.owner_id,portfolio_id=pid))
            return MutationOutcome(result_code="updated",resource_revision=outcome["evidence_revision"])
        return apply

    def result(self,token,receipt):
        initial=self.store._preflight(token)
        with self.sessions.begin() as db:
            principal=self.store._locked(db,token,initial)
            self.authorize(db,principal,receipt.target_id)
            context=db.get(RepairContext,receipt.target_id)
            result=EvidenceRepairResult(receipt=receipt,repair=OriginalEvidenceRepair(transaction_id=context.id,portfolio_id=context.portfolio_id))
            self.store._verify(db,token)
            return result

    def execute(self,token,operation_id,portfolio_id,transaction_id,expected_revision,changes:OpeningRepairChanges):
        from pydantic import TypeAdapter
        operation_id=_operation_id(operation_id)
        pid,target=str(UUID(str(portfolio_id))),str(UUID(str(transaction_id)))
        expected_revision=TypeAdapter(EvidenceRevision).validate_python(expected_revision)
        def authorize(db,current,identity):return self.authorize(db,current,identity,intended=pid)
        receipt=self.store.execute(token,operation_id=operation_id,target_id=target,
            payload={"portfolio_id":pid,"expected_revision":expected_revision,"changes":changes.model_dump(mode="json")},
            authorize_target=authorize,apply=self.apply_for(operation_id))
        return self.result(token,receipt)

    def lookup(self,token,operation_id):
        receipt=self.store.lookup(token,operation_id=operation_id,authorize_target=self.authorize)
        return self.result(token,receipt) if receipt else EvidenceRepairResult(status="not_found")

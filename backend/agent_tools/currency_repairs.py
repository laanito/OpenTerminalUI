"""Reviewed recorded-unit relabels, never FX conversion or ledger reconciliation."""
from __future__ import annotations

import math
from typing import Annotated, Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import String, cast, func, select

from backend.models import PortfolioORM as Account, PortfolioHoldingORM as Holding, PortfolioTransactionORM as Transaction, PortfolioCurrencyRepairManifest as Manifest
from backend.agent_tools.portfolio_operations import PortfolioOperations, OperationNotFound
from backend.agent_tools.portfolio_mutations import AccountCurrency
from backend.agent_tools.portfolio import AccountScope, scope_name
from backend.agent_tools.ledger import PRICE_MEANINGS
from backend.services.agent_mutations import AgentMutationStore, MutationError, MutationDenied, MutationOutcome, MutationReceipt, _operation_id
from backend.services.portfolio_repairs import currency_source_fingerprint, repair_holding_currency, repair_transaction_currency, PortfolioHoldingCurrencyUpdateRequest, PortfolioTransactionCurrencyUpdateRequest, PortfolioRepairError

CurrencySourceKind=Literal["holding","transaction"]
SourceFingerprint=Annotated[str,Field(pattern=r"^[0-9a-f]{64}$",description="Exact source_fingerprint returned by review, not a revision or authorization. Keep on exact retries; never auto-refresh after conflict.")]
RepairReason=Annotated[str,Field(min_length=1,max_length=2000)]
SCOPES=frozenset({"connection:read","portfolio:read","portfolio:currency:write"})
MODELS={"holding":Holding,"transaction":Transaction}


class CurrencyTargetNotFound(MutationError): code="currency_repair_target_not_found"
class CurrencySourceInvalid(MutationError): code="currency_repair_source_invalid"
class CurrencySourceTooLarge(MutationError): code="currency_repair_source_exceeds_bounds"
class CurrencySourceChanged(MutationError): code="currency_repair_source_changed"
class CurrencyOpeningRequired(MutationError): code="use_opening_evidence_repair"


class CurrencyChanges(BaseModel):
    model_config=ConfigDict(extra="forbid")
    currency: AccountCurrency = Field(default=None, validate_default=False)
    fees_currency: AccountCurrency = Field(default=None, validate_default=False)

    @model_validator(mode="after")
    def explicit_units(self):
        if not self.model_fields_set or any(getattr(self,key) is None for key in self.model_fields_set):
            raise ValueError("Supply at least one explicit supported recorded unit; null cannot clear a unit")
        return self


class CurrencyReview(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False)
    status: Literal["ready","not_found","unavailable"]
    portfolio_id: UUID
    source_id: UUID
    source_kind: CurrencySourceKind
    account_scope: AccountScope
    source_fingerprint: str | None = None
    symbol: str | None = Field(default=None,max_length=64)
    recorded_type: str | None = Field(default=None,max_length=16)
    quantity: float | None = None
    recorded_price: float | None = None
    recorded_currency: str | None = Field(default=None,max_length=8)
    recorded_fees: float | None = None
    recorded_fees_currency: str | None = Field(default=None,max_length=8)
    price_semantics: str | None = None
    issues: list[str] = Field(default_factory=list,max_length=2)
    guard_semantics: Literal["current_persisted_row_not_revision_history_clock_or_durable_receipt"] = "current_persisted_row_not_revision_history_clock_or_durable_receipt"
    financial_semantics: Literal["recorded_unit_relabel_not_fx_conversion_or_paired_ledger_lot_repair"] = "recorded_unit_relabel_not_fx_conversion_or_paired_ledger_lot_repair"
    narratives_included: Literal[False] = False
    raw_operation_data_included: Literal[False] = False
    generated_answer: Literal[False] = False


class OriginalCurrencyRepair(BaseModel):
    portfolio_id: UUID
    source_id: UUID
    source_kind: CurrencySourceKind
    before_currency: str | None = Field(max_length=8)
    after_currency: str | None = Field(max_length=8)
    before_fees_currency: str | None = Field(max_length=8)
    after_fees_currency: str | None = Field(max_length=8)


class CurrencyRepairResult(BaseModel):
    status: Literal["found","not_found"] = "found"
    receipt: MutationReceipt | None = None
    repair: OriginalCurrencyRepair | None = None
    indexing_requested: Literal[False] = False
    indexing_status: Literal["not_checked"] = "not_checked"
    revision_semantics: Literal["immutable_original_manifest_version_one_not_source_revision"] = "immutable_original_manifest_version_one_not_source_revision"


class CurrencyRepairs:
    def __init__(self,oauth):
        self.oauth,self.sessions=oauth,oauth.sessions
        self.store=AgentMutationStore(oauth,tool="portfolio_currency_repair")

    @staticmethod
    def source(db,principal,pid,kind,identity):
        if kind not in MODELS:raise CurrencySourceInvalid()
        if principal.portfolio_ids is not None and pid not in principal.portfolio_ids:raise CurrencyTargetNotFound()
        try:PortfolioOperations.authorize_account(db,principal,pid)
        except OperationNotFound:raise CurrencyTargetNotFound() from None
        account=db.execute(select(*(func.length(getattr(Account,key)) for key in ("description","name","currency","benchmark_symbol"))).where(Account.id==pid,Account.user_id==principal.owner_id)).first()
        if account is None:raise CurrencyTargetNotFound()
        if any((n or 0)>limit for n,limit in zip(account,(20000,128,8,32))):raise CurrencySourceTooLarge()
        model=MODELS[kind]
        size=sum(func.coalesce(func.length(cast(c,String)),0) for c in model.__table__.columns)
        header=db.execute(select(model.id,size).where(model.id==identity,model.portfolio_id==pid).with_for_update()).first()
        if header is None:raise CurrencyTargetNotFound()
        if header[1]>65536:raise CurrencySourceTooLarge()
        row=db.get(model,identity,populate_existing=True)
        limits={"symbol":64,"lot_id":64,"notes":20000,"cost_basis_currency":8,"purchase_date":16} if kind=="holding" else {"symbol":64,"lot_id":64,"notes":20000,"currency":8,"fees_currency":8,"date":16,"type":16}
        if any(len(getattr(row,key) or "")>limit for key,limit in limits.items()):raise CurrencySourceTooLarge()
        if kind=="holding":
            if db.scalar(select(Transaction.id).where(Transaction.portfolio_id==pid,Transaction.symbol==row.symbol,Transaction.lot_id==row.lot_id,Transaction.type=="opening").limit(1)):
                raise CurrencyOpeningRequired()
            numbers=(row.shares,row.cost_basis_per_share)
        else:
            if row.type=="opening":raise CurrencyOpeningRequired()
            if row.type not in PRICE_MEANINGS:raise CurrencySourceInvalid()
            numbers=(row.shares,row.price,row.fees)
        if any(value is not None and (not math.isfinite(value) or value<0) for value in numbers):raise CurrencySourceInvalid()
        if kind=="holding" and row.shares<=0:raise CurrencySourceInvalid()
        return row

    @staticmethod
    def units(row,kind):
        return (row.cost_basis_currency,None) if kind=="holding" else (row.currency,row.fees_currency)

    @classmethod
    def authorize(cls,db,principal,target,*,intended=None):
        manifest=db.get(Manifest,target)
        if manifest is not None:
            if manifest.user_id!=principal.owner_id:raise CurrencyTargetNotFound()
            PortfolioOperations.authorize_account(db,principal,manifest.portfolio_id)
            if intended is not None and intended!=(manifest.portfolio_id,manifest.source_kind,manifest.source_id):raise CurrencyTargetNotFound()
            model=MODELS[manifest.source_kind]
            source=db.scalar(select(model.portfolio_id).where(model.id==manifest.source_id).with_for_update())
            if source is not None and source!=manifest.portfolio_id:raise CurrencyTargetNotFound()
        elif intended is not None:PortfolioOperations.authorize_account(db,principal,intended[0])
        else:raise CurrencyTargetNotFound()

    def review(self,token,portfolio_id,source_kind,source_id):
        pid,identity=str(UUID(str(portfolio_id))),str(UUID(str(source_id)))
        initial=self.store._preflight(token)
        base=dict(portfolio_id=pid,source_id=identity,source_kind=source_kind,account_scope=scope_name(initial.portfolio_ids))
        try:
            with self.sessions.begin() as db:
                principal=self.store._locked(db,token,initial)
                row=self.source(db,principal,pid,source_kind,identity)
                currency,fees_currency=self.units(row,source_kind)
                result=CurrencyReview(status="ready",source_fingerprint=currency_source_fingerprint(row),symbol=row.symbol,
                    recorded_type=row.type if source_kind=="transaction" else "holding",quantity=row.shares,
                    recorded_price=row.price if source_kind=="transaction" else row.cost_basis_per_share,
                    recorded_currency=currency,recorded_fees=row.fees if source_kind=="transaction" else None,
                    recorded_fees_currency=fees_currency,price_semantics=PRICE_MEANINGS[row.type] if source_kind=="transaction" else "recorded_unit_cost",**base)
                self.store._verify(db,token)
                return result
        except CurrencyTargetNotFound:return CurrencyReview(status="not_found",**base)
        except MutationDenied:raise
        except MutationError as error:return CurrencyReview(status="unavailable",issues=[error.code],**base)
        except Exception:return CurrencyReview(status="unavailable",issues=["currency_review_unavailable"],**base)

    def apply(self,db,principal,target,request):
        pid,kind,identity=request["portfolio_id"],request["source_kind"],request["source_id"]
        row=self.source(db,principal,pid,kind,identity)
        changes=CurrencyChanges.model_validate(request["changes"])
        values=changes.model_dump(exclude_unset=True)
        if kind=="holding" and set(values)!={"currency"}:raise CurrencySourceInvalid()
        before=self.units(row,kind)
        try:
            if kind=="holding":repair_holding_currency(db,principal.owner_id,pid,identity,PortfolioHoldingCurrencyUpdateRequest(**values),expected_source_fingerprint=request["source_fingerprint"])
            else:repair_transaction_currency(db,principal.owner_id,pid,identity,PortfolioTransactionCurrencyUpdateRequest(**values),expected_source_fingerprint=request["source_fingerprint"])
        except PortfolioRepairError as error:
            if error.status==409:raise CurrencySourceChanged() from None
            if error.status==413:raise CurrencySourceTooLarge() from None
            raise CurrencySourceInvalid() from None
        after=self.units(row,kind)
        db.add(Manifest(id=target,user_id=principal.owner_id,portfolio_id=pid,source_id=identity,source_kind=kind,
            before_currency=before[0],after_currency=after[0],before_fees_currency=before[1],after_fees_currency=after[1],reason=request["reason"]))
        return MutationOutcome(result_code="unchanged" if before==after else "updated",resource_revision=1)

    def result(self,token,receipt):
        initial=self.store._preflight(token)
        with self.sessions.begin() as db:
            principal=self.store._locked(db,token,initial)
            self.authorize(db,principal,receipt.target_id)
            row=db.get(Manifest,receipt.target_id)
            repair=OriginalCurrencyRepair(**{key:getattr(row,key) for key in OriginalCurrencyRepair.model_fields})
            self.store._verify(db,token)
            return CurrencyRepairResult(receipt=receipt,repair=repair)

    def execute(self,token,operation_id,portfolio_id,source_kind,source_id,source_fingerprint,changes:CurrencyChanges,reason):
        from pydantic import TypeAdapter
        operation_id=_operation_id(operation_id)
        if source_kind not in MODELS:raise ValueError("Invalid source kind")
        source_fingerprint=TypeAdapter(SourceFingerprint).validate_python(source_fingerprint)
        reason=TypeAdapter(RepairReason).validate_python(reason)
        if not reason.strip():raise ValueError("A reviewed repair reason is required")
        pid,identity=str(UUID(str(portfolio_id))),str(UUID(str(source_id)))
        principal=self.store._preflight(token)
        target=str(uuid5(NAMESPACE_URL,f"openterminalui:currency-repair:{principal.owner_id}:{operation_id}"))
        def authorize(db,current,resource):return self.authorize(db,current,resource,intended=(pid,source_kind,identity))
        receipt=self.store.execute(token,operation_id=operation_id,target_id=target,
            payload=dict(portfolio_id=pid,source_kind=source_kind,source_id=identity,source_fingerprint=source_fingerprint,changes=changes.model_dump(exclude_unset=True),reason=reason),authorize_target=authorize,apply=self.apply)
        return self.result(token,receipt)

    def lookup(self,token,operation_id):
        receipt=self.store.lookup(token,operation_id=operation_id,authorize_target=self.authorize)
        return self.result(token,receipt) if receipt else CurrencyRepairResult(status="not_found")

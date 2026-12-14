"""Named recorded financial operations; never broker execution or affordability proof."""
from __future__ import annotations

import math
import re
from datetime import date, datetime
from typing import Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, ConfigDict, Field, model_validator, field_validator
from sqlalchemy import func, select

from backend.models import PortfolioORM as Account, PortfolioHoldingORM as Holding, PortfolioTransactionORM as Transaction
from backend.models.agent_mutation import PortfolioOperationManifest as Manifest
from backend.services.agent_mutations import AgentMutationStore, MutationError, MutationDenied, MutationConflict, MutationOutcome, MutationReceipt, _operation_id
from backend.services.portfolio_accounts import PortfolioAccountError
from backend.services.portfolio_operations import PortfolioOpeningData, PortfolioTransactionCreateRequest, PortfolioOperationError, record_operation
from backend.agent_tools.portfolio_mutations import AccountCurrency

OPERATION_SCOPES=frozenset({"connection:read","portfolio:read","portfolio:operations:write"})

# Keep null inside the enum: some MCP bridges strip nullable union branches,
# leaving a currency-only enum that incorrectly rejects explicit unknown units.
NullableOperationCurrency = Literal[AccountCurrency, None]


class OperationNotFound(MutationError): code="portfolio_operation_target_not_found"
class OperationStateConflict(MutationError): code="portfolio_operation_state_conflict"
class OperationSourceTooLarge(MutationError): code="portfolio_operation_source_exceeds_bounds"
class OperationInvalid(MutationError): code="portfolio_operation_invalid"
class OperationContextUnavailable(MutationError): code="portfolio_operation_context_unavailable"


class OpeningEvidence(PortfolioOpeningData):
    model_config=ConfigDict(extra="forbid")
    contribution_currency: NullableOperationCurrency = None
    contribution_value: float | None = Field(default=None,ge=0,allow_inf_nan=False,strict=True)

    @field_validator("contribution_currency",mode="before")
    @classmethod
    def normalize_currency(cls,value):
        # Override the legacy REST normalizer: GBp must never become GBP.
        return value

    @field_validator("acquisition_date",mode="before")
    @classmethod
    def calendar_date(cls,value):
        if value is None or (isinstance(value,date) and not isinstance(value,datetime)):return value
        if not isinstance(value,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",value):raise ValueError("Use an explicit recorded ISO acquisition date, not a timestamp")
        return value


class OperationInput(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False)
    type: Literal["buy","sell","deposit","withdrawal","dividend","opening"]
    symbol: str = Field(default="",max_length=64)
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    quantity: float | None = Field(default=None,gt=0,strict=True)
    unit_price: float | None = Field(default=None,ge=0,strict=True)
    amount: float | None = Field(default=None,gt=0,strict=True)
    currency: NullableOperationCurrency = None
    fees: float = Field(default=0,ge=0,strict=True)
    fees_currency: NullableOperationCurrency = None
    lot_id: str = Field(default="",max_length=64)
    notes: str = Field(default="",max_length=10000)
    opening: OpeningEvidence | None = None

    @model_validator(mode="after")
    def shape(self):
        security=self.type in {"buy","sell","opening"}
        if security:
            if not self.symbol.strip() or self.quantity is None or self.amount is not None: raise ValueError("Security operations need symbol/asset quantity, never a cash amount field")
        elif self.quantity is not None or self.unit_price is not None or self.amount is None or self.lot_id:
            raise ValueError("Cash events require amount, not quantity/unit_price/lot")
        if self.type in {"deposit","withdrawal"} and self.symbol.strip().upper() not in {"","CASH"}: raise ValueError("Cash transfers use CASH, not a security symbol")
        if self.type=="dividend" and not self.symbol.strip(): raise ValueError("Dividend requires the recorded symbol")
        if self.type=="opening":
            if self.opening is None or "unit_price" not in self.model_fields_set or "currency" not in self.model_fields_set:
                raise ValueError("Opening requires provenance and explicit unit_price/currency, null for unknown basis")
            if self.fees or self.fees_currency is not None: raise ValueError("Non-cash opening has no fees")
        else:
            if self.opening is not None or self.currency is None: raise ValueError("Recorded monetary currency is required; opening evidence only belongs to openings")
            if self.type in {"buy","sell"} and (self.unit_price is None or self.unit_price<=0): raise ValueError("Trades require positive unit price")
            if self.fees and self.fees_currency is None: raise ValueError("Nonzero fees require their independently recorded currency")
        # Shared date/opening rules, including no future operation. Placeholder is
        # validation only; the actual stable identity is derived at execution.
        self.domain(str(UUID(int=1)))
        return self

    def domain(self, identity):
        return PortfolioTransactionCreateRequest(type=self.type,symbol=self.symbol.strip().upper(),date=self.date,
            shares=self.quantity or 0,price=self.unit_price if self.type in {"buy","sell","opening"} else self.amount,
            currency=self.currency,fees=self.fees,fees_currency=self.fees_currency,lot_id=self.lot_id.strip(),
            notes=self.notes,opening=self.opening,operation_id=identity)


class OriginalOperation(BaseModel):
    model_config=ConfigDict(extra="forbid")
    transaction_id: UUID
    portfolio_id: UUID
    type: Literal["buy","sell","deposit","withdrawal","dividend","opening"]
    lot_id: str = Field(max_length=64)
    manifest_version: Literal[1] = 1
    semantics: Literal["original_committed_record_not_current_ledger_or_execution"] = "original_committed_record_not_current_ledger_or_execution"
    lot_semantics: Literal["stored_lot_label_not_holding_uuid_or_complete_sale_allocation"] = "stored_lot_label_not_holding_uuid_or_complete_sale_allocation"


class OperationResult(BaseModel):
    status: Literal["found","not_found"] = "found"
    receipt: MutationReceipt | None = None
    operation: OriginalOperation | None = None
    indexing_requested: Literal[False] = False
    indexing_status: Literal["not_checked"] = "not_checked"
    execution_semantics: Literal["record_supplied_operation_no_broker_or_buying_power_verification"] = "record_supplied_operation_no_broker_or_buying_power_verification"
    revision_semantics: Literal["immutable_original_manifest_version_not_account_or_ledger_clock"] = "immutable_original_manifest_version_not_account_or_ledger_clock"


class PortfolioOperations:
    def __init__(self,oauth):
        self.oauth,self.sessions=oauth,oauth.sessions
        self.store=AgentMutationStore(oauth,tool="portfolio_operation_record")

    @staticmethod
    def authorize_account(db,principal,portfolio_id):
        if principal.portfolio_ids is not None and portfolio_id not in principal.portfolio_ids: raise MutationDenied()
        owner=db.scalar(select(Account.user_id).where(Account.id==portfolio_id).with_for_update())
        if owner is not None and owner!=principal.owner_id: raise OperationNotFound()
        # Missing source may retain an original receipt. New writes require it.

    @classmethod
    def authorize(cls,db,principal,target,*,intended=None):
        manifest=db.get(Manifest,target)
        if manifest is not None:
            if manifest.user_id!=principal.owner_id: raise OperationNotFound()
            cls.authorize_account(db,principal,manifest.portfolio_id)
            if intended is not None: cls.authorize_account(db,principal,intended)
            source=db.execute(select(Transaction.portfolio_id).where(Transaction.id==target).with_for_update()).first()
            if source is not None and source.portfolio_id!=manifest.portfolio_id: raise OperationNotFound()
        elif intended is not None:
            cls.authorize_account(db,principal,intended)
        else: raise OperationContextUnavailable()

    @staticmethod
    def guard(db,owner,pid,payload):
        header=db.execute(select(func.length(Account.description),func.length(Account.name),func.length(Account.currency),func.length(Account.benchmark_symbol)).where(Account.id==pid,Account.user_id==owner)).first()
        if header is None: raise OperationNotFound()
        if any((length or 0)>maximum for length,maximum in zip(header,(20000,128,8,32))):raise OperationSourceTooLarge()
        if payload.type not in {"buy","sell","opening"}:return
        query=db.query(Holding.id,Holding.shares,Holding.cost_basis_per_share,func.length(Holding.notes),func.length(Holding.lot_id),func.length(Holding.purchase_date),func.length(Holding.cost_basis_currency)).filter(Holding.portfolio_id==pid,Holding.symbol==payload.symbol)
        if payload.lot_id:query=query.filter(Holding.lot_id==payload.lot_id)
        rows=query.order_by(Holding.id).limit(101).with_for_update().all()
        if len(rows)>100 or sum(r[3] or 0 for r in rows)>100000: raise OperationSourceTooLarge()
        for row in rows:
            if any((length or 0)>maximum for length,maximum in zip(row[4:],(64,16,8))):raise OperationSourceTooLarge()
            if not math.isfinite(row.shares) or row.shares<=0 or (row.cost_basis_per_share is not None and (not math.isfinite(row.cost_basis_per_share) or row.cost_basis_per_share<0)):raise OperationInvalid()

    def apply(self,db,principal,target,request):
        try:
            pid=request["portfolio_id"]
            payload=OperationInput.model_validate(request["operation"]).domain(target)
            # Stable per-operation lot by default; caller may deliberately merge
            # a returned lot label for buys or select one for a sale.
            if payload.type in {"buy","opening"} and not payload.lot_id:payload.lot_id=target
            self.guard(db,principal.owner_id,pid,payload)
            if db.scalar(select(Transaction.id).where(Transaction.id==target)) is not None or db.get(Manifest,target) is not None: raise OperationStateConflict()
            row=record_operation(db,principal.owner_id,pid,payload,max_lots=100)
            if row.lot_id and len(row.lot_id)>64: raise OperationInvalid()
            db.add(Manifest(id=target,user_id=principal.owner_id,portfolio_id=pid,version=1,type=row.type,lot_id=row.lot_id))
            return MutationOutcome(result_code="created",resource_revision=1)
        except (PortfolioOperationError,PortfolioAccountError) as error:
            if error.status==404:raise OperationNotFound() from None
            if error.status==409:raise OperationStateConflict() from None
            if error.status==413:raise OperationSourceTooLarge() from None
            raise OperationInvalid() from None

    def result(self,token,receipt):
        # Observe immutable manifest under original authority, not current row
        # content; failure after commit must still lead to same-operation lookup.
        principal=self.store._preflight(token)
        with self.sessions.begin() as db:
            principal=self.store._locked(db,token,principal)
            self.authorize(db,principal,receipt.target_id)
            row=db.get(Manifest,receipt.target_id)
            original=OriginalOperation(transaction_id=row.id,portfolio_id=row.portfolio_id,type=row.type,lot_id=row.lot_id,manifest_version=row.version)
            self.store._verify(db,token)
            return OperationResult(receipt=receipt,operation=original)

    def record(self,token,operation_id,portfolio_id,operation:OperationInput):
        operation_id=_operation_id(operation_id);pid=str(UUID(str(portfolio_id)))
        principal=self.store._preflight(token)
        target=str(uuid5(NAMESPACE_URL,f"openterminalui:portfolio-operation:{principal.owner_id}:{operation_id}"))
        def authorize(db,current,identity):return self.authorize(db,current,identity,intended=pid)
        receipt=self.store.execute(token,operation_id=operation_id,target_id=target,
            payload={"portfolio_id":pid,"operation":operation.model_dump(mode="json")},authorize_target=authorize,apply=self.apply)
        return self.result(token,receipt)

    def lookup(self,token,operation_id):
        receipt=self.store.lookup(token,operation_id=operation_id,authorize_target=self.authorize)
        return self.result(token,receipt) if receipt else OperationResult(status="not_found")

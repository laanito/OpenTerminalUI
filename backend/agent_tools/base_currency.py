"""Reviewed base settings for zero recorded opening cash, never FX conversion."""
from __future__ import annotations

import math
from typing import Literal, get_args
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter
from sqlalchemy import func, select

from backend.models import PortfolioORM as Account, PortfolioBaseCurrencyManifest as Manifest
from backend.agent_tools.portfolio import AccountScope, scope_name
from backend.agent_tools.portfolio_mutations import AccountCurrency, AccountRevision
from backend.agent_tools.portfolio_operations import PortfolioOperations, OperationNotFound
from backend.agent_tools.currency_repairs import RepairReason
from backend.services.agent_mutations import AgentMutationStore, MutationError, MutationDenied, MutationOutcome, MutationReceipt, RevisionConflict, _operation_id
from backend.services.portfolio_accounts import PortfolioAccountError, PortfolioUpdateRequest, update_account

SCOPES=frozenset({"connection:read","portfolio:read","portfolio:base:write"})


class BaseTargetNotFound(MutationError): code="portfolio_base_target_not_found"
class BaseSourceTooLarge(MutationError): code="portfolio_base_source_exceeds_bounds"
class BaseSourceInvalid(MutationError): code="portfolio_base_source_invalid"
class BaseOpeningNotZero(MutationError): code="portfolio_base_requires_zero_opening_cash"


class BaseCurrencyReview(BaseModel):
    model_config=ConfigDict(extra="forbid")
    status: Literal["ready","not_found","unavailable"]
    portfolio_id: UUID
    account_scope: AccountScope
    settings_revision: AccountRevision | None = None
    recorded_currency: str | None = Field(default=None,max_length=8)
    recorded_opening_cash_zero: bool | None = None
    issues: list[str] = Field(default_factory=list,max_length=1)
    review_semantics: Literal["single_locked_settings_read_not_persisted_review_or_content_snapshot"] = "single_locked_settings_read_not_persisted_review_or_content_snapshot"
    financial_semantics: Literal["zero_recorded_opening_cash_not_current_cash_no_conversion"] = "zero_recorded_opening_cash_not_current_cash_no_conversion"
    narratives_included: Literal[False] = False
    generated_answer: Literal[False] = False


class OriginalBaseCurrencyChange(BaseModel):
    portfolio_id: UUID
    before_currency: AccountCurrency
    after_currency: AccountCurrency
    prior_settings_revision: AccountRevision
    resulting_settings_revision: AccountRevision


class BaseCurrencyResult(BaseModel):
    status: Literal["found","not_found"] = "found"
    receipt: MutationReceipt | None = None
    change: OriginalBaseCurrencyChange | None = None
    indexing_requested: Literal[False] = False
    indexing_status: Literal["not_checked"] = "not_checked"
    revision_semantics: Literal["original_resulting_account_settings_revision_not_current_or_content_clock"] = "original_resulting_account_settings_revision_not_current_or_content_clock"
    financial_semantics: Literal["base_setting_only_no_funding_fx_or_native_row_relabel"] = "base_setting_only_no_funding_fx_or_native_row_relabel"


class BaseCurrencies:
    def __init__(self,oauth):
        self.oauth,self.sessions=oauth,oauth.sessions
        self.store=AgentMutationStore(oauth,tool="portfolio_base_currency_set")

    @staticmethod
    def account(db,principal,pid):
        if principal.portfolio_ids is not None and pid not in principal.portfolio_ids:raise BaseTargetNotFound()
        try:PortfolioOperations.authorize_account(db,principal,pid)
        except OperationNotFound:raise BaseTargetNotFound() from None
        header=db.execute(select(Account.revision,func.substr(Account.currency,1,9).label("currency"),Account.starting_cash,
            *(func.length(getattr(Account,key)) for key in ("name","description","benchmark_symbol"))).where(
                Account.id==pid,Account.user_id==principal.owner_id).with_for_update()).first()
        if header is None:raise BaseTargetNotFound()
        if len(header.currency or "")>8 or any((length or 0)>limit for length,limit in zip(header[3:],(128,20000,32))):raise BaseSourceTooLarge()
        if header.currency not in get_args(AccountCurrency) or not isinstance(header.revision,int) or not 1<=header.revision<=9223372036854775807:raise BaseSourceInvalid()
        try:opening=float(header.starting_cash)
        except (TypeError,ValueError,OverflowError):raise BaseSourceInvalid() from None
        if not math.isfinite(opening):raise BaseSourceInvalid()
        return header,opening

    @staticmethod
    def authorize(db,principal,target,*,intended=None):
        manifest=db.get(Manifest,target)
        if manifest is not None:
            if manifest.user_id!=principal.owner_id:raise BaseTargetNotFound()
            if intended is not None and intended!=manifest.portfolio_id:raise BaseTargetNotFound()
            PortfolioOperations.authorize_account(db,principal,manifest.portfolio_id)
        elif intended is not None:PortfolioOperations.authorize_account(db,principal,intended)
        else:raise BaseTargetNotFound()

    def review(self,token,portfolio_id):
        pid=str(UUID(str(portfolio_id)));initial=self.store._preflight(token)
        base=dict(portfolio_id=pid,account_scope=scope_name(initial.portfolio_ids))
        try:
            with self.sessions.begin() as db:
                principal=self.store._locked(db,token,initial)
                header,opening=self.account(db,principal,pid)
                result=BaseCurrencyReview(status="ready" if opening==0 else "unavailable",settings_revision=header.revision,
                    recorded_currency=header.currency,recorded_opening_cash_zero=opening==0,
                    issues=[] if opening==0 else [BaseOpeningNotZero.code],**base)
                self.store._verify(db,token)
                return result
        except BaseTargetNotFound:return BaseCurrencyReview(status="not_found",**base)
        except MutationDenied:raise
        except MutationError as error:return BaseCurrencyReview(status="unavailable",issues=[error.code],**base)
        except Exception:return BaseCurrencyReview(status="unavailable",issues=["portfolio_base_review_unavailable"],**base)

    def apply(self,db,principal,target,request):
        pid=request["portfolio_id"]
        header,opening=self.account(db,principal,pid)
        if header.revision!=request["expected_revision"]:raise RevisionConflict()
        if opening!=0:raise BaseOpeningNotZero()
        try:row=update_account(db,principal.owner_id,pid,PortfolioUpdateRequest(currency=request["currency"],expected_revision=request["expected_revision"]))
        except PortfolioAccountError as error:
            if error.status==404:raise BaseTargetNotFound() from None
            if error.status==409:raise RevisionConflict() from None
            raise BaseSourceInvalid() from None
        db.add(Manifest(id=target,user_id=principal.owner_id,portfolio_id=pid,before_currency=header.currency,
            after_currency=row.currency,prior_settings_revision=header.revision,resulting_settings_revision=row.revision,reason=request["reason"]))
        return MutationOutcome(result_code="unchanged" if header.currency==row.currency else "updated",resource_revision=row.revision)

    def result(self,token,receipt):
        initial=self.store._preflight(token)
        with self.sessions.begin() as db:
            principal=self.store._locked(db,token,initial)
            self.authorize(db,principal,receipt.target_id)
            row=db.get(Manifest,receipt.target_id)
            change=OriginalBaseCurrencyChange(**{key:getattr(row,key) for key in OriginalBaseCurrencyChange.model_fields})
            self.store._verify(db,token)
            return BaseCurrencyResult(receipt=receipt,change=change)

    def execute(self,token,operation_id,portfolio_id,expected_revision,currency,reason):
        operation_id=_operation_id(operation_id)
        expected_revision=TypeAdapter(AccountRevision).validate_python(expected_revision)
        currency=TypeAdapter(AccountCurrency).validate_python(currency)
        reason=TypeAdapter(RepairReason).validate_python(reason)
        if not reason.strip():raise ValueError("An explicit reviewed reason is required")
        pid=str(UUID(str(portfolio_id)));principal=self.store._preflight(token)
        target=str(uuid5(NAMESPACE_URL,f"openterminalui:portfolio-base:{principal.owner_id}:{operation_id}"))
        def authorize(db,current,resource):return self.authorize(db,current,resource,intended=pid)
        receipt=self.store.execute(token,operation_id=operation_id,target_id=target,
            payload=dict(portfolio_id=pid,expected_revision=expected_revision,currency=currency,reason=reason),authorize_target=authorize,apply=self.apply)
        return self.result(token,receipt)

    def lookup(self,token,operation_id):
        receipt=self.store.lookup(token,operation_id=operation_id,authorize_target=self.authorize)
        return self.result(token,receipt) if receipt else BaseCurrencyResult(status="not_found")

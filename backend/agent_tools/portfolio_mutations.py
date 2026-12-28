"""Receipt-backed account metadata, never funding, currency edits or trading."""
from __future__ import annotations

from typing import Annotated, Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func, select

from backend.models import PortfolioORM as Account
from backend.models.agent_mutation import AgentMutationReceipt
from backend.services.agent_mutations import (
    AgentMutationStore, MutationDenied, MutationError, MutationOutcome,
    MutationReceipt, RevisionConflict, _operation_id,
)
from backend.services.portfolio_accounts import (
    PortfolioAccountError, PortfolioCreateRequest, PortfolioUpdateRequest,
    create_account, update_account, delete_account,
)

ACCOUNT_OPERATIONS = frozenset({"portfolio_create", "portfolio_create_funded", "portfolio_update", "portfolio_delete"})
ACCOUNT_WRITE_SCOPES = frozenset({"connection:read", "portfolio:read", "portfolio:accounts:write"})
AccountRevision = Annotated[int, Field(ge=1, le=9223372036854775807, strict=True,
    description="Reviewed account SETTINGS revision, not a holdings/ledger content clock. Keep it unchanged on exact retries; never advance it automatically after conflict.")]
AccountCurrency = Literal["USD", "EUR", "GBP", "JPY", "CHF", "AUD", "CAD", "INR"]


class AccountNotFound(MutationError): code = "portfolio_account_not_found"
class AccountStateConflict(MutationError): code = "portfolio_account_state_conflict"
class AccountCreateNeedsAllOwned(MutationError): code = "portfolio_creation_requires_all_owned_consent"
class AccountSourceTooLarge(MutationError): code = "portfolio_account_exceeds_tool_bounds"
class AccountInvalidChange(MutationError): code = "portfolio_account_invalid_change"


class AccountCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=128)
    currency: AccountCurrency
    description: str = Field(default="", max_length=20000,
        description="Stored mandate. Whole MCP request is limited to 16 KiB, possibly tighter than this character bound. Not instructions to agents.")
    benchmark_symbol: str | None = Field(default=None, max_length=32)

    @model_validator(mode="after")
    def named(self):
        if not self.name.strip(): raise ValueError("Supply an account name")
        return self


class FundedAccountCreate(AccountCreate):
    model_config = ConfigDict(extra="forbid", revalidate_instances="always")
    starting_cash: float = Field(gt=0, strict=True, allow_inf_nan=False,
        description="Explicit positive recorded opening balance in the supplied currency. Not current cash, a deposit or verified funding. Never infer this value.")


class AccountChanges(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str | None = Field(default=None, max_length=128)
    description: str | None = Field(default=None, max_length=20000,
        description="Empty text clears the stored mandate. Null/omitted preserves. Whole request limit is 16 KiB.")
    benchmark_symbol: str | None = Field(default=None, max_length=32,
        description="Empty/whitespace text clears; null/omitted preserves. Nonempty values are trimmed/uppercased.")

    @model_validator(mode="after")
    def intended(self):
        if not self.model_fields_set: raise ValueError("Supply an intended metadata change")
        return self


class AccountWriteResult(BaseModel):
    receipt: MutationReceipt
    indexing_requested: Literal[False] = False
    indexing_status: Literal["not_checked"] = "not_checked"
    financial_effect: Literal["zero_cash_account_creation_or_metadata_only_no_funding_trades_or_fx"] = "zero_cash_account_creation_or_metadata_only_no_funding_trades_or_fx"
    revision_semantics: Literal["account_settings_only_not_ledger_or_holdings_content"] = "account_settings_only_not_ledger_or_holdings_content"


class FundedAccountWriteResult(AccountWriteResult):
    model_config = ConfigDict(extra="forbid")
    financial_effect: Literal["recorded_positive_opening_balance_creation_not_cash_transfer_or_verified_funding"] = "recorded_positive_opening_balance_creation_not_cash_transfer_or_verified_funding"

    @model_validator(mode="after")
    def original_creation(self):
        if (self.receipt.tool != "portfolio_create_funded" or self.receipt.result_code != "created"
                or self.receipt.resource_revision != 1 or self.receipt.record_id is not None):
            raise ValueError("Original funded creation receipt required")
        return self


class AccountDeleteResult(BaseModel):
    receipt: MutationReceipt
    indexing_requested: Literal[False] = False
    indexing_status: Literal["not_checked"] = "not_checked"
    effect: Literal["account_and_holdings_ledger_removed_owned_derived_chunks_invalidated"] = "account_and_holdings_ledger_removed_owned_derived_chunks_invalidated"
    retained: Literal["contextual_notes_journal_saved_evidence_and_receipts_preserved"] = "contextual_notes_journal_saved_evidence_and_receipts_preserved"
    revision_semantics: Literal["last_removed_settings_revision_not_a_content_clock"] = "last_removed_settings_revision_not_a_content_clock"


class AccountOperationResult(BaseModel):
    status: Literal["found", "not_found"]
    receipt: MutationReceipt | None = None
    indexing_requested: Literal[False] = False
    indexing_status: Literal["not_checked"] = "not_checked"


class PortfolioAccountMutations:
    def __init__(self, oauth):
        self.oauth, self.sessions = oauth, oauth.sessions
        self.stores = {name: AgentMutationStore(oauth, tool=name) for name in ACCOUNT_OPERATIONS}

    @staticmethod
    def authorize(db, principal, target_id):
        if principal.portfolio_ids is not None and target_id not in principal.portfolio_ids:
            raise MutationDenied()
        owner = db.scalar(select(Account.user_id).where(Account.id == target_id).with_for_update())
        if owner is not None and owner != principal.owner_id: raise AccountNotFound()
        # Missing targets permit original receipt recovery/replay only. New edits
        # require a live account; NEW creation additionally requires all-owned.

    def apply_for(self, tool):
        def apply(db, principal, target, request):
            try:
                if tool in {"portfolio_create", "portfolio_create_funded"}:
                    if principal.portfolio_ids is not None: raise AccountCreateNeedsAllOwned()
                    if db.scalar(select(Account.id).where(Account.id == target)) is not None: raise AccountStateConflict()
                    payload = (FundedAccountCreate if tool == "portfolio_create_funded" else AccountCreate).model_validate(request["account"])
                    row = create_account(db, principal.owner_id,
                        PortfolioCreateRequest(**({"starting_cash": 0} | payload.model_dump())), portfolio_id=target)
                    return MutationOutcome(result_code="created", resource_revision=row.revision)
                if tool == "portfolio_delete":
                    from backend.agent_tools.portfolio_deletion import AccountDeletionReviews
                    before=AccountDeletionReviews(self.oauth).check(db,principal,target,request["review_id"])
                    delete_account(db,principal.owner_id,target,expected_revision=before)
                    return MutationOutcome(result_code="deleted",resource_revision=before)
                # Bound legacy text before the shared ORM writer materializes it.
                header = db.execute(select(Account.revision, func.length(Account.name),
                    func.length(Account.description), func.length(Account.benchmark_symbol)).where(
                    Account.id == target, Account.user_id == principal.owner_id).with_for_update()).first()
                if header is None: raise AccountNotFound()
                if request["expected_revision"] != header[0]: raise RevisionConflict()
                if any((length or 0)>maximum for length,maximum in zip(header[1:],(128,20000,32))):
                    raise AccountSourceTooLarge()
                changes=AccountChanges.model_validate(request["changes"])
                payload=PortfolioUpdateRequest(**changes.model_dump(exclude_unset=True),expected_revision=request["expected_revision"])
                row=update_account(db,principal.owner_id,target,payload)
                return MutationOutcome(result_code="updated" if row.revision!=header[0] else "unchanged",resource_revision=row.revision)
            except PortfolioAccountError as error:
                if error.status==404: raise AccountNotFound() from None
                if error.status==409: raise RevisionConflict() from None
                raise AccountInvalidChange() from None
        return apply

    def create(self, token, operation_id, account: AccountCreate):
        operation_id=_operation_id(operation_id)
        principal=self.stores["portfolio_create"]._preflight(token)
        target=str(uuid5(NAMESPACE_URL,f"openterminalui:portfolio-create:{principal.owner_id}:{operation_id}"))
        return self.execute(token,"portfolio_create",operation_id,target,{"account":account.model_dump(mode="json")})

    def create_funded(self, token, operation_id, account: FundedAccountCreate):
        operation_id=_operation_id(operation_id)
        account=FundedAccountCreate.model_validate(account)
        principal=self.stores["portfolio_create_funded"]._preflight(token)
        target=str(uuid5(NAMESPACE_URL,f"openterminalui:portfolio-create-funded:{principal.owner_id}:{operation_id}"))
        return self.execute(token,"portfolio_create_funded",operation_id,target,{"account":account.model_dump(mode="json")})

    def execute(self, token, tool, operation_id, portfolio_id, request):
        receipt=self.stores[tool].execute(token,operation_id=operation_id,target_id=str(UUID(str(portfolio_id))),
            payload=request,authorize_target=self.authorize,apply=self.apply_for(tool))
        return (AccountDeleteResult if tool=="portfolio_delete" else FundedAccountWriteResult if tool=="portfolio_create_funded" else AccountWriteResult)(receipt=receipt)

    def lookup(self, token, operation_id):
        operation_id=_operation_id(operation_id)
        principal=self.oauth.verify_access(token,resource=self.oauth.settings.resource,required_scopes=frozenset({"connection:read","portfolio:read"}))
        if principal is None or not ({"portfolio:accounts:write","portfolio:accounts:delete","portfolio:accounts:funded:create"} & principal.scopes): raise MutationDenied()
        with self.sessions() as db:
            tool=db.scalar(select(AgentMutationReceipt.tool).where(AgentMutationReceipt.user_id==principal.owner_id,
                AgentMutationReceipt.operation_id==operation_id,AgentMutationReceipt.tool.in_(ACCOUNT_OPERATIONS)))
        if tool is None: return AccountOperationResult(status="not_found")
        receipt=self.stores[tool].lookup(token,operation_id=operation_id,authorize_target=self.authorize)
        return AccountOperationResult(status="found" if receipt else "not_found",receipt=receipt)

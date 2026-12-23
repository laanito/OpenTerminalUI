"""Read-only bounded legacy opening-cash review; no remote recovery writer."""
from datetime import date, datetime, timezone
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator
from starlette.concurrency import run_in_threadpool

from backend.agent_tools.portfolio import AccountScope, scope_name
from backend.services.portfolio_cash_recovery import review_recovery, RecoveryError
from backend.services.forex_service import SUPPORTED_CURRENCIES

SCOPES = frozenset({"connection:read", "portfolio:read", "portfolio:cash:evidence"})


class RecoveredCash(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    currency: str = Field(max_length=8)
    boundary_date: date
    provenance: str = Field(max_length=2000)
    reason: str = Field(max_length=2000)
    recorded_at: datetime

    @model_validator(mode="after")
    def valid_evidence(self):
        if (self.currency not in SUPPORTED_CURRENCIES or not self.provenance.strip() or not self.reason.strip()
                or self.boundary_date>self.recorded_at.date() or self.recorded_at.date()>datetime.now(timezone.utc).date()):
            raise ValueError("Invalid recovered evidence")
        return self


class CashReviewResult(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    status: Literal["ready", "not_found", "unavailable"]
    portfolio_id: UUID
    account_scope: AccountScope
    recorded_opening_amount: float | None = Field(default=None,ge=0,strict=True)
    current_base: str | None = Field(default=None,max_length=8)
    created_at: datetime | None = None
    settings_revision: int | None = Field(default=None,ge=1,le=9223372036854775807,strict=True)
    evidence_revision: int | None = Field(default=None,ge=0,le=9223372036854775807,strict=True)
    source_fingerprint: str | None = Field(default=None,pattern=r"^[0-9a-f]{64}$")
    evidence: RecoveredCash | None = None
    issues: list[str] = Field(default_factory=list,max_length=1)
    checked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    review_semantics: Literal["live_source_guard_not_persisted_approval_or_operation_receipt"] = "live_source_guard_not_persisted_approval_or_operation_receipt"
    monetary_semantics: Literal["recorded_opening_cash_not_current_cash_no_conversion"] = "recorded_opening_cash_not_current_cash_no_conversion"
    evidence_semantics: Literal["later_documented_assertion_not_creation_capture_or_verified_funding"] = "later_documented_assertion_not_creation_capture_or_verified_funding"
    timestamp_semantics: Literal["recorded_wall_times_timezone_not_verified"] = "recorded_wall_times_timezone_not_verified"
    history_included: Literal[False] = False
    generated_answer: Literal[False] = False

    @model_validator(mode="after")
    def coherent(self):
        fields=(self.recorded_opening_amount,self.current_base,self.created_at,self.settings_revision,self.evidence_revision,self.source_fingerprint)
        if self.status=="ready":
            if any(value is None for value in fields) or (self.evidence_revision==0)!=(self.evidence is None):
                raise ValueError("Ready review requires consistent source evidence")
        elif any(value is not None for value in fields) or self.evidence is not None:
            raise ValueError("Failed review cannot contain source evidence")
        return self


class CashReviewReads:
    def __init__(self,sessions):self.sessions=sessions

    @staticmethod
    def read_in_session(db,owner,ids,portfolio_id):
        base=dict(portfolio_id=portfolio_id,account_scope=scope_name(ids))
        if ids is not None and portfolio_id not in ids:
            return CashReviewResult(status="not_found",**base)
        try:
            view=review_recovery(db,owner,portfolio_id)
            current=view["evidence"]
            evidence=RecoveredCash.model_validate({key:current[key] for key in RecoveredCash.model_fields}) if current else None
            return CashReviewResult(status="ready",recorded_opening_amount=view["amount"],current_base=view["currency"],
                created_at=view["created_at"],settings_revision=view["settings_revision"],evidence_revision=view["evidence_revision"],
                source_fingerprint=view["source_fingerprint"],evidence=evidence,**base)
        except RecoveryError as error:
            return CashReviewResult(status="not_found" if error.status==404 else "unavailable",
                issues=[] if error.status==404 else ["legacy_cash_source_ineligible_or_invalid"],**base)
        except Exception:
            return CashReviewResult(status="unavailable",issues=["cash_review_unavailable"],**base)

    def _read(self,owner,ids,portfolio_id):
        with self.sessions.begin() as db:return self.read_in_session(db,owner,ids,portfolio_id)

    async def get(self,owner,ids,portfolio_id):
        portfolio_id=str(UUID(str(portfolio_id)))
        try:return await run_in_threadpool(self._read,owner,ids,portfolio_id)
        except Exception:
            return CashReviewResult(status="unavailable",portfolio_id=portfolio_id,account_scope=scope_name(ids),issues=["cash_review_unavailable"])

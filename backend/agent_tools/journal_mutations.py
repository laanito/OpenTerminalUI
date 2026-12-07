"""Named Journal lifecycle tools. No provider, synthesis or Portfolio side effects."""
from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Annotated, Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.orm import load_only

from backend.models.agent_mutation import AgentMutationReceipt
from backend.models.brain import BrainChunkORM
from backend.models.journal import JournalEntry
from backend.services.agent_mutations import AgentMutationStore, MutationError, MutationDenied, MutationOutcome, MutationReceipt, RevisionConflict, _operation_id
from backend.services.journal_writes import JournalEntryCreate, JournalEntryUpdate, JournalError, create_entry, update_entry, delete_entry

JOURNAL_OPERATIONS = frozenset({"journal_create", "journal_update", "journal_close", "journal_reopen", "journal_delete"})
Revision = Annotated[int, Field(ge=1, le=9223372036854775807, strict=True, description="Use the reviewed current entry revision for a new action. Exact retries keep the original value; never auto-advance it to bypass a conflict.")]
JournalResourceID = Annotated[UUID, Field(description="Use receipt.target_id or a Journal read entry.resource_id. Never substitute the integer record_id/entry_id for this UUID.")]
Unit = Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9]{0,15}$", max_length=16)]
Tag = Annotated[str, Field(min_length=1, max_length=64)]
Positive = Annotated[float, Field(gt=0, allow_inf_nan=False)]
Fee = Annotated[float, Field(ge=0, allow_inf_nan=False)]
MAX_NOTES = 20000
MAX_TAG_JSON_CHARS = 8192


class JournalNotFound(MutationError): code = "journal_entry_not_found"
class JournalStateConflict(MutationError): code = "journal_state_conflict"
class JournalUnitRequired(MutationError): code = "journal_recorded_unit_required"
class JournalUnitConflict(MutationError): code = "journal_recorded_unit_conflict"
class JournalInvalidChange(MutationError): code = "journal_invalid_change"
class JournalSourceTooLarge(MutationError): code = "journal_source_exceeds_tool_bounds"
class JournalNonfiniteOutcome(MutationError): code = "journal_numeric_outcome_not_finite"


def normalized(model, *, partial=False):
    data = model.model_dump(mode="json", exclude_unset=partial)
    if isinstance(model, JournalChanges):
        data = JournalEntryUpdate.model_validate(model.model_dump(exclude_unset=True)).model_dump(mode="json", exclude_unset=True)
    # The shared domain deliberately stores naive UTC for aware inputs. Preserve
    # an explicit UTC offset in canonical MCP requests so retries validate again.
    for key in ("entry_date", "exit_date"):
        value = getattr(model, key, None)
        if key in data and value is not None:
            value = value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
            data[key] = value.isoformat()
    return data


class JournalCreate(JournalEntryCreate):
    model_config = ConfigDict(extra="forbid")
    monetary_currency: Unit
    direction: Literal["LONG", "SHORT"]
    entry_date: AwareDatetime
    exit_date: AwareDatetime | None = None
    notes: str | None = Field(default=None, max_length=MAX_NOTES, description="Whole MCP request is limited to 16 KiB, which can be tighter than this character bound.")
    tags: list[Tag] = Field(default_factory=list, max_length=20)


class JournalChanges(BaseModel):
    model_config = ConfigDict(extra="forbid")
    symbol: str | None = Field(default=None, min_length=1, max_length=20)
    direction: Literal["LONG", "SHORT"] | None = None
    entry_date: AwareDatetime | None = None
    entry_price: Positive | None = None
    exit_date: AwareDatetime | None = None
    exit_price: Positive | None = None
    quantity: Positive | None = None
    fees: Fee | None = None
    monetary_currency: Unit | None = None
    strategy: str | None = Field(default=None, max_length=100)
    setup: str | None = Field(default=None, max_length=100)
    emotion: str | None = Field(default=None, max_length=50)
    notes: str | None = Field(default=None, max_length=MAX_NOTES, description="Whole MCP request is limited to 16 KiB, which can be tighter than this character bound.")
    tags: list[Tag] | None = Field(default=None, max_length=20)
    rating: int | None = Field(default=None, ge=1, le=5)

    @model_validator(mode="after")
    def nonempty(self):
        if not self.model_fields_set:
            raise ValueError("Supply at least one intended field change")
        JournalEntryUpdate.model_validate(self.model_dump(exclude_unset=True))
        return self


class JournalExit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    exit_date: AwareDatetime
    exit_price: Positive
    fees: Fee | None = None
    monetary_currency: Unit | None = None


class JournalIndexState(BaseModel):
    status: Literal["current", "missing", "stale", "source_deleted", "unavailable"] = "unavailable"
    indexing_requested: Literal[False] = False
    observed_resource_revision: int | None = None
    checked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    compatibility: Literal["dimension_only_model_identity_unverified"] = Field(default="dimension_only_model_identity_unverified", description="Stored vector shape is checked internally; current embedding-provider/model compatibility is not established.")


class JournalWriteResult(BaseModel):
    receipt: MutationReceipt
    indexing: JournalIndexState


class JournalOperationResult(BaseModel):
    status: Literal["found", "not_found"]
    receipt: MutationReceipt | None = None
    indexing: JournalIndexState = Field(default_factory=JournalIndexState)


def canonical_resource(value):
    if not isinstance(value, str) or str(UUID(value)) != value:
        raise ValueError("Use the exact Journal resource UUID returned by the terminal")
    return value


class JournalMutations:
    def __init__(self, oauth):
        self.oauth, self.sessions = oauth, oauth.sessions
        self.stores = {name: AgentMutationStore(oauth, tool=name) for name in JOURNAL_OPERATIONS}

    @staticmethod
    def authorize(db, principal, target_id):
        owner = db.scalar(select(JournalEntry.user_id).where(JournalEntry.resource_id == target_id).with_for_update())
        if owner is not None and owner != principal.owner_id:
            raise JournalNotFound()
        # Missing live targets are allowed for original owner-bound receipt
        # recovery/replay. New non-create actions still require a live owned row.

    @staticmethod
    def row(db, principal, target_id, *, lean=False):
        header = db.execute(select(JournalEntry.id, func.length(JournalEntry.notes),
            func.length(cast(JournalEntry.tags, String))).where(JournalEntry.user_id == principal.owner_id,
            JournalEntry.resource_id == target_id).with_for_update()).first()
        if header is None:
            raise JournalNotFound()
        if not lean and ((header[1] or 0) > MAX_NOTES or (header[2] or 0) > MAX_TAG_JSON_CHARS):
            raise JournalSourceTooLarge()
        query = db.query(JournalEntry).filter(JournalEntry.user_id == principal.owner_id, JournalEntry.resource_id == target_id)
        if lean:
            query = query.options(load_only(JournalEntry.id, JournalEntry.user_id, JournalEntry.resource_id, JournalEntry.revision))
        return query.with_for_update().populate_existing().one()

    @staticmethod
    def invalidate(db, owner_id, entry_id):
        ref = str(entry_id)
        db.query(BrainChunkORM).filter(BrainChunkORM.user_id == owner_id, BrainChunkORM.source == "journal",
            or_(BrainChunkORM.meta_json["source_ref_id"].as_string() == ref, BrainChunkORM.ref_id == ref)).delete(synchronize_session=False)

    @staticmethod
    def check_outcome(row):
        if any(value is not None and not math.isfinite(value) for value in (row.pnl, row.pnl_pct)):
            raise JournalNonfiniteOutcome()

    def apply_for(self, tool):
        def apply(db, principal, target, request):
            try:
                if tool == "journal_create":
                    if db.scalar(select(JournalEntry.id).where(JournalEntry.resource_id == target)) is not None:
                        raise JournalStateConflict()
                    payload = JournalCreate.model_validate(request["entry"])
                    row = create_entry(db, principal.owner_id, payload, resource_id=target)
                    self.check_outcome(row)
                    self.invalidate(db, principal.owner_id, row.id)
                    return MutationOutcome(result_code="created", resource_revision=row.revision, record_id=row.id)
                row = self.row(db, principal, target, lean=tool == "journal_delete")
                before = row.revision
                if request["expected_revision"] != before:
                    raise RevisionConflict()
                if tool == "journal_delete":
                    id = row.id
                    delete_entry(db, principal.owner_id, id, expected_revision=before, expected_resource_id=target)
                    self.invalidate(db, principal.owner_id, id)
                    return MutationOutcome(result_code="deleted", resource_revision=before, record_id=id)
                closed = row.exit_price is not None
                if tool == "journal_close":
                    if closed:
                        raise JournalStateConflict()
                    data = {k:v for k,v in request["exit"].items() if v is not None}
                    supplied = data.get("monetary_currency")
                    if supplied and row.monetary_currency and supplied != row.monetary_currency:
                        raise JournalUnitConflict()
                    if not (supplied or row.monetary_currency):
                        raise JournalUnitRequired()
                elif tool == "journal_reopen":
                    if not closed:
                        raise JournalStateConflict()
                    data = {"clear_exit":True}
                else:
                    data = request["changes"]
                    if {"entry_price", "exit_price", "fees", "quantity"} & data.keys() and not data.get("monetary_currency", row.monetary_currency):
                        raise JournalUnitRequired()
                payload = JournalEntryUpdate.model_validate({**data, "expected_revision":before, "expected_resource_id":target})
                row = update_entry(db, principal.owner_id, row.id, payload)
                if tool == "journal_update" and (row.exit_price is not None) != closed:
                    raise JournalStateConflict()  # Explicit close/reopen only.
                self.check_outcome(row)
                if row.revision != before:
                    self.invalidate(db, principal.owner_id, row.id)
                return MutationOutcome(result_code="updated" if row.revision != before else "unchanged", resource_revision=row.revision, record_id=row.id)
            except JournalError as exc:
                if exc.status == 404:
                    raise JournalNotFound() from None
                if exc.status == 409:
                    raise RevisionConflict() from None
                raise JournalInvalidChange() from None
        return apply

    def observe(self, token, receipt):
        from backend.services.brain.indexer import journal_chunks
        from backend.services.brain.note_search import _valid_vector
        store = self.stores[receipt.tool]
        try:
            initial = store._preflight(token)
            with self.sessions.begin() as db:
                principal = store._locked(db, token, initial)
                self.authorize(db, principal, receipt.target_id)
                try:
                    row = self.row(db, principal, receipt.target_id)
                except JournalNotFound:
                    store._verify(db, token)
                    return JournalIndexState(status="source_deleted")
                chunks = journal_chunks(row)
                if len(chunks) > 32:
                    store._verify(db, token)
                    return JournalIndexState(status="unavailable", observed_resource_revision=row.revision)
                ref = str(row.id)
                rows = list(db.scalars(select(BrainChunkORM).where(BrainChunkORM.user_id == principal.owner_id,
                    BrainChunkORM.source == "journal", or_(BrainChunkORM.meta_json["source_ref_id"].as_string() == ref,
                    BrainChunkORM.ref_id == ref)).limit(65)))
                indexed = {r.ref_id:r for r in rows}
                current = len(rows) == len(chunks) and all(c["ref_id"] in indexed
                    and indexed[c["ref_id"]].content_hash == c["content_hash"]
                    and _valid_vector(indexed[c["ref_id"]].vector_json, indexed[c["ref_id"]].dim) for c in chunks)
                store._verify(db, token)
                return JournalIndexState(status="current" if current else "stale" if rows else "missing", observed_resource_revision=row.revision)
        except Exception:
            return JournalIndexState(status="unavailable")

    def create(self, token, operation_id, entry):
        operation_id = _operation_id(operation_id)
        store = self.stores["journal_create"]
        principal = store._preflight(token)
        target = str(uuid5(NAMESPACE_URL, f"openterminalui:journal-create:{principal.owner_id}:{operation_id}"))
        return self.execute(token, "journal_create", operation_id, target, {"entry":normalized(entry)})

    def execute(self, token, tool, operation_id, resource_id, request):
        target = canonical_resource(resource_id)
        store = self.stores[tool]
        receipt = store.execute(token, operation_id=operation_id, target_id=target, payload=request,
            authorize_target=self.authorize, apply=self.apply_for(tool))
        return JournalWriteResult(receipt=receipt, indexing=self.observe(token, receipt))

    def lookup(self, token, operation_id):
        operation_id = _operation_id(operation_id)
        principal = self.oauth.verify_access(token, resource=self.oauth.settings.resource,
            required_scopes=frozenset({"connection:read", "journal:read"}))
        if principal is None or not ({"journal:write", "journal:delete"} & principal.scopes):
            raise MutationDenied()
        with self.sessions() as db:
            tool = db.scalar(select(AgentMutationReceipt.tool).where(AgentMutationReceipt.user_id == principal.owner_id,
                AgentMutationReceipt.operation_id == operation_id, AgentMutationReceipt.tool.in_(JOURNAL_OPERATIONS)))
        if tool is None:
            return JournalOperationResult(status="not_found")
        receipt = self.stores[tool].lookup(token, operation_id=operation_id, authorize_target=self.authorize)
        if receipt is None:
            return JournalOperationResult(status="not_found")
        return JournalOperationResult(status="found", receipt=receipt, indexing=self.observe(token, receipt))

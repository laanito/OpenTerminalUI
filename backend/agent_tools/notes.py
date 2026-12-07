"""Typed external Note ingestion; persistence receipts and indexing are separate."""
from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select, text, or_
from starlette.concurrency import run_in_threadpool

from backend.api.routes.external_notes import ExternalNoteUpsert, _stable_note_id
from backend.api.routes.notes import _normalize_symbol, _normalize_tags
from backend.models.notes import NoteORM
from backend.models.brain import BrainChunkORM
from backend.services.agent_mutations import AgentMutationStore, MutationDenied, MutationOutcome, MutationReceipt, RevisionConflict
from backend.services.note_writes import advance_revision, revision_of

OperationID = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$", max_length=64)]
INDEX_TIMEOUT_SECONDS = 20
CONTEXTS = ("general", "security", "watchlist", "news")


class ExternalIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,15}$", max_length=16)
    external_id: str = Field(min_length=1, max_length=38)


    @field_validator("external_id")
    @classmethod
    def clean_id(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("external_id must not be blank")
        return value


class NoteIngest(ExternalNoteUpsert):
    model_config = ConfigDict(extra="forbid")
    context: Literal["general", "security", "watchlist", "news"] = "general"
    tags: list[Annotated[str, Field(max_length=64)]] = Field(default_factory=list, max_length=30)
    expected_revision: int = Field(ge=0, le=9223372036854775807, strict=True)

    def normalized(self):
        data = self.model_dump(mode="json")
        data.update(title=self.title.strip(), symbol=_normalize_symbol(self.symbol),
            tags=_normalize_tags([*self.tags, "external", f"source:{self.source}"]),
            effective_at_supplied="effective_at" in self.model_fields_set)
        return data


class ExternalNoteState(BaseModel):
    status: Literal["absent", "available", "deleted"]
    note_id: str
    revision: int
    context: str | None = None


class IndexState(BaseModel):
    status: Literal["current", "missing", "stale", "not_requested", "unavailable"] = "not_requested"
    checked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    compatibility: Literal["dimension_only_model_identity_unverified"] = "dimension_only_model_identity_unverified"


class NoteWriteResult(BaseModel):
    receipt: MutationReceipt
    indexing: IndexState


class NoteOperationResult(BaseModel):
    status: Literal["found", "not_found"]
    receipt: MutationReceipt | None = None
    indexing: IndexState = Field(default_factory=IndexState)


class ExternalNoteTools:
    def __init__(self, oauth):
        self.mutations = AgentMutationStore(oauth)
        self.sessions = oauth.sessions

    @staticmethod
    def authorize(db, principal, target_id):
        row = db.get(NoteORM, target_id)
        if row is not None and (row.user_id != principal.owner_id or row.context not in CONTEXTS):
            raise MutationDenied()
        revision_of(db, principal.owner_id, target_id, exists=row is not None)

    @staticmethod
    def apply(db, principal, target_id, request):
        row = db.get(NoteORM, target_id)
        expected = request["expected_revision"]
        current = revision_of(db, principal.owner_id, target_id, exists=row is not None)
        if current != expected:
            raise RevisionConflict()
        fields = {key: request[key] for key in ("body", "title", "symbol", "context", "tags")}
        fields["ref_id"] = f'{request["source"]}:{request["external_id"]}'
        if row is not None and row.ref_id != fields["ref_id"]:
            raise MutationDenied()
        if request["effective_at_supplied"]:
            fields["effective_at"] = datetime.fromisoformat(request["effective_at"]) if request["effective_at"] else None
        def equal(key, value):
            old = getattr(row, key)
            if key == "effective_at" and old is not None:
                old = old.replace(tzinfo=timezone.utc) if old.tzinfo is None else old.astimezone(timezone.utc)
            return old == value
        if row is not None and all(equal(k, v) for k, v in fields.items()):
            return MutationOutcome(result_code="unchanged", resource_revision=current)
        created = row is None
        revision = advance_revision(db, principal.owner_id, target_id, exists=not created, expected=expected)
        if created:
            row = NoteORM(id=target_id, user_id=principal.owner_id)
            db.add(row)
        for key, value in fields.items():
            setattr(row, key, value)
        return MutationOutcome(result_code="created" if created else "updated", resource_revision=revision)

    def state(self, token, identity):
        principal = self.mutations._preflight(token)
        with self.sessions.begin() as db:
            principal = self.mutations._locked(db, token, principal)
            target = _stable_note_id(principal.owner_id, identity.source, identity.external_id.strip())
            self.authorize(db, principal, target)
            row = db.get(NoteORM, target)
            revision = revision_of(db, principal.owner_id, target, exists=row is not None)
            self.mutations._verify(db, token)
            return ExternalNoteState(status="available" if row else "deleted" if revision else "absent",
                note_id=target, revision=revision, context=row.context if row else None)

    @staticmethod
    def index_state(db, owner_id, target):
        from backend.services.brain.indexer import note_chunks
        from backend.services.brain.note_search import _valid_vector
        note = db.get(NoteORM, target)
        if note is None or note.user_id != owner_id or note.context not in CONTEXTS:
            return IndexState(status="missing")
        expected = note_chunks(note)
        rows = list(db.scalars(select(BrainChunkORM).where(BrainChunkORM.user_id == owner_id,
            BrainChunkORM.source == "note", or_(BrainChunkORM.meta_json["source_ref_id"].as_string() == target, BrainChunkORM.ref_id == target)).limit(65)))
        by_id = {r.ref_id: r for r in rows}
        if not rows:
            return IndexState(status="missing")
        current = len(rows) == len(expected) and all(c["ref_id"] in by_id
            and by_id[c["ref_id"]].content_hash == c["content_hash"]
            and _valid_vector(by_id[c["ref_id"]].vector_json, by_id[c["ref_id"]].dim) for c in expected)
        return IndexState(status="current" if current else "stale")

    async def upsert(self, token, operation_id, payload, index=True):
        principal = await run_in_threadpool(self.mutations._preflight, token)
        target = _stable_note_id(principal.owner_id, payload.source, payload.external_id)
        receipt = await run_in_threadpool(self.mutations.execute, token, operation_id=operation_id,
            target_id=target, payload=payload.normalized(), authorize_target=self.authorize, apply=self.apply)
        # Never roll a committed receipt into an error because embeddings failed.
        indexing = IndexState()
        if index:
            try:
                indexing = await asyncio.wait_for(self.index_one(token, receipt), timeout=INDEX_TIMEOUT_SECONDS)
            except Exception:
                indexing = IndexState(status="unavailable")
        return NoteWriteResult(receipt=receipt, indexing=indexing)

    async def index_one(self, token, receipt):
        from backend.services.brain.indexer import note_chunks
        from backend.services.brain.note_search import _valid_vector
        from backend.services.brain.vector_store import VectorStore
        from backend.services.embeddings import get_embedding_service
        principal = await run_in_threadpool(self.mutations._preflight, token)
        def snapshot():
            with self.sessions.begin() as db:
                self.mutations._locked(db, token, principal)
                self.authorize(db, principal, receipt.target_id)
                note = db.get(NoteORM, receipt.target_id)
                if note is None or revision_of(db, principal.owner_id, note.id, exists=True) != receipt.resource_revision:
                    return None, IndexState(status="stale")
                state = self.index_state(db, principal.owner_id, note.id)
                return note_chunks(note), state
        chunks, state = await run_in_threadpool(snapshot)
        if chunks is None or state.status == "current":
            return state
        if not 1 <= len(chunks) <= 32:
            return IndexState(status="unavailable")
        embedder = get_embedding_service()
        vectors = await embedder.embed_texts([c["chunk_text"] for c in chunks])
        if len(vectors) != len(chunks) or not all(_valid_vector(v, embedder.dim) for v in vectors):
            return IndexState(status="unavailable")
        for chunk, vector in zip(chunks, vectors):
            chunk["vector"] = vector
        def persist():
            with self.sessions.begin() as db:
                current = self.mutations._locked(db, token, principal)
                self.authorize(db, current, receipt.target_id)
                note = db.get(NoteORM, receipt.target_id)
                if note is None or revision_of(db, current.owner_id, note.id, exists=True) != receipt.resource_revision:
                    return IndexState(status="stale")
                VectorStore(use_pgvector=False).upsert(db, current.owner_id, chunks, commit=False)
                db.query(BrainChunkORM).filter(BrainChunkORM.user_id == current.owner_id,
                    BrainChunkORM.source == "note", or_(BrainChunkORM.meta_json["source_ref_id"].as_string() == note.id, BrainChunkORM.ref_id == note.id),
                    BrainChunkORM.ref_id.not_in([c["ref_id"] for c in chunks])).delete(synchronize_session=False)
                # Mirror only this Note if the host already provisioned pgvector.
                # No extension/index/table DDL or other-domain index writes here.
                if db.get_bind().dialect.name == "postgresql" and db.scalar(text("SELECT EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid=to_regclass('brain_chunks') AND attname='embedding' AND NOT attisdropped)")):
                    for chunk in chunks:
                        db.execute(text("UPDATE brain_chunks SET embedding=CAST(:vector AS vector) "
                            "WHERE user_id=:owner AND source='note' AND ref_id=:ref"),
                            {"vector": json.dumps(chunk["vector"]), "owner": current.owner_id, "ref": chunk["ref_id"]})
                self.mutations._verify(db, token)
            return IndexState(status="current")
        return await run_in_threadpool(persist)

    async def lookup(self, token, operation_id):
        receipt = await run_in_threadpool(self.mutations.lookup, token, operation_id=operation_id, authorize_target=self.authorize)
        if receipt is None:
            return NoteOperationResult(status="not_found")
        principal = await run_in_threadpool(self.mutations._preflight, token)
        def observed():
            with self.sessions() as db:
                return self.index_state(db, principal.owner_id, receipt.target_id)
        try:
            indexing = await run_in_threadpool(observed)
        except Exception:
            indexing = IndexState(status="unavailable")
        return NoteOperationResult(status="found", receipt=receipt, indexing=indexing)

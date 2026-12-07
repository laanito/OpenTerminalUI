"""Synthetic external ingestion, cross-writer clocks and isolated indexing contracts."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import BackgroundTasks, Response
from sqlalchemy import select

from backend.tests.test_oauth_store import data, SETTINGS, REDIRECT, VERIFIER
from backend.services.oauth.store import challenge_for
from backend.agent_tools.notes import ExternalNoteTools, NoteIngest, ExternalIdentity
from backend.models import NoteORM, NoteRevisionORM, BrainChunkORM, AgentMutationReceipt, AgentMutationEvent, User
from backend.shared.db import Base
from backend.services.agent_mutations import MutationDenied, MutationConflict, RevisionConflict
from backend.api.routes import notes, external_notes


@pytest.fixture
def ingestion(data):
    if data.engine.dialect.name == "sqlite":
        Base.metadata.create_all(data.engine, tables=[m.__table__ for m in
            (NoteORM, NoteRevisionORM, BrainChunkORM, AgentMutationReceipt, AgentMutationEvent)])
    data.store.set_client_scopes(client_id=data.client, scopes=["connection:read", "notes:write"])
    grant = data.store.create_grant(owner_id=data.owner, client_id=data.client, name="Synthetic ingestion",
        scopes=["connection:read", "notes:write"], portfolio_ids=[])
    code = data.store.issue_code(owner_id=data.owner, grant_id=grant, client_id=data.client, resource=SETTINGS.resource,
        redirect_uri=REDIRECT, challenge=challenge_for(VERIFIER))
    pair = data.store.redeem_code(code=code, client_id=data.client, resource=SETTINGS.resource, redirect_uri=REDIRECT, verifier=VERIFIER)
    tools = ExternalNoteTools(data.store)
    identity = ExternalIdentity(source="youtube", external_id="synthetic-item")
    def payload(**changes):
        return NoteIngest(source=identity.source, external_id=identity.external_id, body="Synthetic original research", expected_revision=0, **changes)
    async def write(op="capture-1", note=None, index=False):
        return await tools.upsert(pair.access_token, op, note or payload(), index=index)
    return SimpleNamespace(data=data, tools=tools, token=pair.access_token, grant=grant, identity=identity, payload=payload, write=write)


@pytest.mark.asyncio
async def test_ingest_replay_identity_and_recovery_survive_service_restart(ingestion):
    m = ingestion
    assert m.tools.state(m.token, m.identity).revision == 0
    first = await m.write()
    second = await m.write()
    assert first.receipt.resource_revision == 1 and not first.receipt.replayed
    assert second.receipt.replayed and second.indexing.status == "not_requested"
    found = await ExternalNoteTools(m.data.store).lookup(m.token, "capture-1")
    assert found.status == "found" and found.receipt.resource_revision == 1 and found.indexing.status == "missing"
    state = m.tools.state(m.token, m.identity)
    assert state.status == "available" and state.revision == 1
    with m.data.sessions() as db:
        row = db.get(NoteORM, state.note_id)
        assert row.tags == ["external", "source:youtube"] and row.ref_id == "youtube:synthetic-item"
        assert db.get(NoteRevisionORM, row.id).revision == 1
    with pytest.raises(MutationConflict):
        await m.write(note=m.payload(title="changed request"))


@pytest.mark.asyncio
async def test_browser_and_legacy_api_writes_advance_same_clock(ingestion):
    m = ingestion
    first = await m.write()
    with m.data.sessions() as db:
        result = notes.update_note(first.receipt.target_id, notes.NoteUpdate(body="Browser edit", expected_revision=1),
            BackgroundTasks(), db, db.get(User, m.data.owner))
        assert result.revision == 2
    changed = m.payload().model_copy(update={"expected_revision":1})
    with pytest.raises(RevisionConflict): await m.write("stale", changed)
    with m.data.sessions() as db:
        result = external_notes.upsert_external_note(external_notes.ExternalNoteUpsert(source="youtube",external_id="synthetic-item",body="Legacy API replacement"),
            Response(), BackgroundTasks(), db, SimpleNamespace(user_id=m.data.owner), None)
        assert result.note.revision == 3
    assert (await m.write()).receipt.resource_revision == 1  # Original outcome only.
    with m.data.sessions() as db:
        assert db.get(NoteORM, first.receipt.target_id).body == "Legacy API replacement"


@pytest.mark.asyncio
async def test_deleted_identity_keeps_clock_and_requires_explicit_recreation(ingestion):
    m = ingestion
    first = await m.write()
    with m.data.sessions() as db:
        notes.delete_note(first.receipt.target_id, BackgroundTasks(), db, db.get(User, m.data.owner))
    state = m.tools.state(m.token, m.identity)
    assert state.status == "deleted" and state.revision == 2
    assert (await m.write()).receipt.replayed  # Must not resurrect it.
    with pytest.raises(RevisionConflict): await m.write("stale-create")
    recreated = m.payload().model_copy(update={"expected_revision":2})
    assert (await m.write("intentional-recreate", recreated)).receipt.resource_revision == 3
    with pytest.raises(RevisionConflict):
        await m.write("stale-edit", m.payload().model_copy(update={"expected_revision":1}))


@pytest.mark.asyncio
async def test_effective_date_preservation_clear_and_unchanged_outcome(ingestion):
    m = ingestion
    dated = m.payload(effective_at=datetime(2026,1,1,tzinfo=timezone.utc))
    first = await m.write(note=dated)
    omitted = m.payload().model_copy(update={"expected_revision":1})
    unchanged = await m.write("same-data", omitted)
    assert unchanged.receipt.result_code == "unchanged" and unchanged.receipt.resource_revision == 1
    clear = m.payload(effective_at=None).model_copy(update={"expected_revision":1})
    changed = await m.write("clear-date", clear)
    assert changed.receipt.resource_revision == 2
    with m.data.sessions() as db: assert db.get(NoteORM, first.receipt.target_id).effective_at is None


@pytest.mark.asyncio
async def test_existing_financial_context_and_revoked_grant_deny_recovery(ingestion):
    m = ingestion
    first = await m.write()
    with m.data.sessions.begin() as db: db.get(NoteORM, first.receipt.target_id).context = "holding"
    with pytest.raises(MutationDenied): await m.write()
    with pytest.raises(MutationDenied): await m.tools.lookup(m.token, "capture-1")
    with pytest.raises(MutationDenied): m.tools.state(m.token, m.identity)
    m.data.store.revoke_grant(owner_id=m.data.owner, grant_id=m.grant)
    with pytest.raises(MutationDenied): await m.write()


@pytest.mark.asyncio
async def test_embedding_failure_keeps_receipt_and_does_not_repeat_write(ingestion, monkeypatch):
    from backend.services import embeddings
    m = ingestion
    class Offline:
        dim = 2
        async def embed_texts(self, texts): raise RuntimeError("synthetic offline provider")
    monkeypatch.setattr(embeddings, "get_embedding_service", lambda: Offline())
    result = await m.write(index=True)
    assert result.receipt.persistence == "committed" and result.indexing.status == "unavailable"
    assert (await m.tools.lookup(m.token, "capture-1")).receipt.resource_revision == 1
    assert (await m.write(index=True)).receipt.replayed


@pytest.mark.asyncio
async def test_targeted_index_is_current_and_retry_does_not_reembed(ingestion, monkeypatch):
    from backend.services import embeddings
    m = ingestion
    calls = []
    class Embed:
        dim = 2
        async def embed_texts(self, texts):
            calls.extend(texts)
            return [[1.0,0.5] for _ in texts]
    monkeypatch.setattr(embeddings, "get_embedding_service", lambda: Embed())
    with m.data.sessions.begin() as db:
        db.add(BrainChunkORM(user_id=m.data.owner,source="journal",ref_id="unrelated",chunk_text="Untouched",title="Unrelated",meta_json={},content_hash="synthetic",dim=2,vector_json=[1,0]))
    result = await m.write(index=True)
    assert result.indexing.status == "current" and calls
    count = len(calls)
    assert (await m.write(index=True)).indexing.status == "current" and len(calls) == count
    assert (await m.tools.lookup(m.token,"capture-1")).indexing.status == "current"
    with m.data.sessions() as db:
        assert db.scalar(select(BrainChunkORM.chunk_text).where(BrainChunkORM.ref_id=="unrelated")) == "Untouched"


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["edit", "revoke"])
async def test_change_during_embedding_prevents_stale_or_unauthorized_index_write(ingestion, monkeypatch, change):
    from backend.services import embeddings
    m = ingestion
    class Embed:
        dim = 2
        async def embed_texts(self, texts):
            if change == "revoke":
                m.data.store.revoke_grant(owner_id=m.data.owner,grant_id=m.grant)
            else:
                state = m.tools.state(m.token,m.identity)
                with m.data.sessions() as db:
                    notes.update_note(state.note_id, notes.NoteUpdate(body="Newer browser view"), BackgroundTasks(), db, db.get(User,m.data.owner))
            return [[1.0,0.5] for _ in texts]
    monkeypatch.setattr(embeddings,"get_embedding_service",lambda: Embed())
    result = await m.write(index=True)
    assert result.receipt.persistence == "committed"
    assert result.indexing.status == ("stale" if change=="edit" else "unavailable")
    with m.data.sessions() as db:
        assert db.scalar(select(BrainChunkORM.id).where(BrainChunkORM.user_id==m.data.owner)) is None


def test_concurrent_distinct_operations_cannot_both_create_same_external_note(ingestion):
    m = ingestion
    def run(op):
        try: return asyncio.run(m.write(op)).receipt.result_code
        except RevisionConflict: return "conflict"
    with ThreadPoolExecutor(2) as pool: results=list(pool.map(run,["one","two"]))
    assert sorted(results) == ["conflict","created"]


@pytest.mark.asyncio
async def test_index_timeout_keeps_committed_receipt_and_recovery(ingestion, monkeypatch):
    from backend.agent_tools import notes as adapter
    from backend.services import embeddings
    m = ingestion
    class Slow:
        dim = 2
        async def embed_texts(self, texts):
            await asyncio.sleep(10)
            return [[1.0, 0.5] for _ in texts]
    monkeypatch.setattr(embeddings, "get_embedding_service", lambda: Slow())
    monkeypatch.setattr(adapter, "INDEX_TIMEOUT_SECONDS", 0.01)
    result = await m.write(index=True)
    assert result.receipt.persistence == "committed" and result.indexing.status == "unavailable"
    recovered = await m.tools.lookup(m.token, "capture-1")
    assert recovered.status == "found" and recovered.indexing.status == "missing"


@pytest.mark.asyncio
async def test_note_list_never_pairs_old_content_with_newer_revision(ingestion, monkeypatch):
    m = ingestion
    first = await m.write()
    original_serialize = notes._serialize
    changed = False
    def edit_after_list_snapshot(row, *, revision=None):
        nonlocal changed
        if not changed:
            changed = True
            with m.data.sessions() as other:
                notes.update_note(first.receipt.target_id, notes.NoteUpdate(body="Concurrent replacement"),
                    BackgroundTasks(), other, other.get(User,m.data.owner))
        return original_serialize(row, revision=revision)
    monkeypatch.setattr(notes, "_serialize", edit_after_list_snapshot)
    with m.data.sessions() as db:
        result = notes.list_notes(None, None, db, db.get(User,m.data.owner))
    assert result[0].body == "Synthetic original research" and result[0].revision == 1
    with pytest.raises(RevisionConflict):
        await m.write("edit-old-snapshot", m.payload().model_copy(update={"expected_revision":result[0].revision}))

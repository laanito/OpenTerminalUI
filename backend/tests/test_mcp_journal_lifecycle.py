"""Synthetic owner-scoped Journal lifecycle, retry and index invalidation contracts."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Barrier
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import event, select, func

from backend.tests.test_oauth_store import data, SETTINGS, REDIRECT, VERIFIER
from backend.services.oauth.store import challenge_for
from backend.agent_tools.journal_mutations import (JournalMutations, JournalCreate, JournalChanges, JournalExit,
    JournalNotFound, JournalStateConflict, JournalUnitRequired, JournalUnitConflict, JournalSourceTooLarge,
    JournalNonfiniteOutcome, normalized, MAX_NOTES)
from backend.agent_tools.journal import JournalReads
from backend.models import JournalEntry, BrainChunkORM, AgentMutationReceipt, AgentMutationEvent
from backend.services.agent_mutations import AgentMutationStore, MutationOutcome, MutationDenied, MutationConflict, RevisionConflict, MutationOutcomeUnknown
from backend.services.journal_writes import JournalEntryCreate, create_entry, delete_entry
from backend.shared.db import Base


@pytest.fixture
def lifecycle(data, monkeypatch):
    if data.engine.dialect.name == "sqlite":
        Base.metadata.create_all(data.engine, tables=[m.__table__ for m in (JournalEntry,BrainChunkORM,AgentMutationReceipt,AgentMutationEvent)])
    data.store.set_client_scopes(client_id=data.client, scopes=["connection:read","notes:write","journal:read","journal:write","journal:delete"])
    def mint(owner=None, scopes=None):
        owner=owner or data.owner
        grant=data.store.create_grant(owner_id=owner,client_id=data.client,name="Synthetic lifecycle",
            scopes=scopes or ["connection:read","journal:read","journal:write","journal:delete"],portfolio_ids=[])
        code=data.store.issue_code(owner_id=owner,grant_id=grant,client_id=data.client,resource=SETTINGS.resource,redirect_uri=REDIRECT,challenge=challenge_for(VERIFIER))
        pair=data.store.redeem_code(code=code,client_id=data.client,resource=SETTINGS.resource,redirect_uri=REDIRECT,verifier=VERIFIER)
        return grant,pair.access_token
    grant,token=mint()
    service=JournalMutations(data.store)
    def entry(**changes):
        values=dict(symbol="SYNTH",direction="LONG",entry_date="2026-01-01T10:00:00Z",entry_price=100,quantity=.125,fees=.01,monetary_currency="USD",notes="Synthetic entry rationale")
        values.update(changes)
        return JournalCreate.model_validate(values)
    def create(op="create",payload=None,access=None):return service.create(access or token,op,payload or entry())
    def action(tool,original,op,revision=None,changes=None,exit=None,access=None):
        receipt=original.receipt if hasattr(original,"receipt") else original
        request={"expected_revision":receipt.resource_revision if revision is None else revision}
        if changes is not None:request["changes"]=normalized(JournalChanges(**changes),partial=True)
        if exit is not None:request["exit"]=normalized(JournalExit(**exit))
        return service.execute(access or token,tool,op,receipt.target_id,request)
    def seed(original):
        from backend.services.brain.indexer import journal_chunks
        from backend.services.brain.vector_store import VectorStore
        with data.sessions() as db:
            row=db.get(JournalEntry,original.receipt.record_id)
            chunks=journal_chunks(row)
            for chunk in chunks:chunk["vector"]=[1.,.5]
            VectorStore(use_pgvector=False).upsert(db,data.owner,chunks)
    def no_provider():raise AssertionError("Journal lifecycle must not request embeddings")
    monkeypatch.setattr("backend.services.embeddings.get_embedding_service",no_provider)
    yield SimpleNamespace(data=data,service=service,grant=grant,token=token,mint=mint,entry=entry,create=create,action=action,seed=seed)
    # Journal's legacy owner column has no FK; explicitly remove only test rows.
    with data.sessions.begin() as db:db.query(JournalEntry).filter(JournalEntry.user_id.in_([data.owner,data.other])).delete(synchronize_session=False)


def test_create_edit_close_reopen_delete_and_original_receipts(lifecycle):
    m=lifecycle
    created=m.create()
    assert created.receipt.result_code=="created" and created.receipt.resource_revision==1 and created.receipt.record_id>0
    assert created.indexing.status=="missing" and not created.indexing.indexing_requested
    edited=m.action("journal_update",created,"edit",changes={"notes":"Synthetic reviewed rationale","tags":["reviewed"]})
    assert edited.receipt.resource_revision==2
    closed=m.action("journal_close",edited,"close",exit={"exit_price":110,"exit_date":"2026-01-02T10:00:00Z"})
    assert closed.receipt.resource_revision==3
    with m.data.sessions() as db:assert db.get(JournalEntry,created.receipt.record_id).pnl==pytest.approx(1.24)
    corrected=m.action("journal_update",closed,"correct-exit",changes={"exit_price":112})
    reopened=m.action("journal_reopen",corrected,"reopen")
    assert reopened.receipt.resource_revision==5
    deleted=m.action("journal_delete",reopened,"delete")
    assert deleted.receipt.result_code=="deleted" and deleted.receipt.resource_revision==5
    assert deleted.indexing.status=="source_deleted"
    found=JournalMutations(m.data.store).lookup(m.token,"delete")
    assert found.status=="found" and found.receipt.record_id==created.receipt.record_id and found.receipt.replayed
    replay=m.action("journal_delete",reopened,"delete")
    assert replay.receipt.committed_at==deleted.receipt.committed_at and replay.receipt.replayed
    assert m.create().receipt.replayed and m.create().receipt.resource_revision==1
    with m.data.sessions() as db:assert db.get(JournalEntry,created.receipt.record_id) is None


def test_same_operation_cannot_change_payload_target_or_action(lifecycle):
    m=lifecycle;first=m.create()
    with pytest.raises(MutationConflict):m.create(payload=m.entry(notes="Different"))
    with pytest.raises(MutationConflict):m.action("journal_update",first,"create",changes={"notes":"Cross action"})
    changed=m.action("journal_update",first,"edit",changes={"notes":"New"})
    with pytest.raises(RevisionConflict):m.action("journal_update",first,"stale",changes={"notes":"Old"})
    assert m.action("journal_update",first,"edit",changes={"notes":"New"}).receipt.resource_revision==2
    again=m.action("journal_update",changed,"later",changes={"notes":"Latest"})
    assert again.receipt.resource_revision==3 and m.action("journal_update",first,"edit",changes={"notes":"New"}).receipt.resource_revision==2


def test_owner_missing_and_scope_boundaries(lifecycle):
    m=lifecycle;first=m.create()
    _,other=m.mint(owner=m.data.other)
    with pytest.raises(JournalNotFound):m.action("journal_update",first,"foreign",changes={"notes":"No"},access=other)
    missing=first.receipt.model_copy(update={"target_id":str(uuid4())})
    with pytest.raises(JournalNotFound):m.action("journal_update",missing,"missing",changes={"notes":"No"},access=other)
    assert m.service.lookup(other,"create").status=="not_found"
    for scopes in [["connection:read"],["connection:read","notes:write"],["connection:read","journal:read"]]:
        _,token=m.mint(scopes=scopes)
        with pytest.raises(MutationDenied):m.create(access=token)
        with pytest.raises(MutationDenied):m.service.lookup(token,"create")
    _,writer=m.mint(scopes=["connection:read","journal:read","journal:write"])
    with pytest.raises(MutationDenied):m.action("journal_delete",first,"no-delete",access=writer)
    _,deleter=m.mint(scopes=["connection:read","journal:read","journal:delete"])
    with pytest.raises(MutationDenied):m.create("no-create",access=deleter)
    with pytest.raises(MutationDenied):m.service.lookup(deleter,"create")
    deleted=m.action("journal_delete",first,"delete",access=deleter)
    with pytest.raises(MutationDenied):m.service.lookup(writer,"delete")
    assert m.service.lookup(deleter,"delete").receipt.target_id==deleted.receipt.target_id


def test_revoked_authority_cannot_replay_or_recover(lifecycle):
    m=lifecycle;m.create()
    m.data.store.revoke_grant(owner_id=m.data.owner,grant_id=m.grant)
    with pytest.raises(MutationDenied):m.create()
    with pytest.raises(MutationDenied):m.service.lookup(m.token,"create")


def test_state_transitions_are_explicit_and_failed_actions_leave_no_receipt(lifecycle):
    m=lifecycle;first=m.create()
    with pytest.raises(JournalStateConflict):m.action("journal_reopen",first,"open-already")
    with pytest.raises(JournalStateConflict):m.action("journal_update",first,"bypass-close",changes={"exit_price":110,"exit_date":"2026-01-02T10:00:00Z"})
    closed=m.action("journal_close",first,"close",exit={"exit_price":110,"exit_date":"2026-01-02T10:00:00Z"})
    with pytest.raises(JournalStateConflict):m.action("journal_close",closed,"closed-already",exit={"exit_price":110,"exit_date":"2026-01-02T10:00:00Z"})
    with pytest.raises(JournalStateConflict):m.action("journal_update",closed,"bypass-reopen",changes={"exit_price":None,"exit_date":None})
    with m.data.sessions() as db:
        for op in ("open-already","bypass-close","closed-already","bypass-reopen"):
            assert db.get(AgentMutationReceipt,(m.data.owner,op)) is None
        assert db.get(JournalEntry,first.receipt.record_id).revision==2


def test_index_invalidation_is_atomic_scoped_and_replays_preserve_fresh_index(lifecycle):
    m=lifecycle;first=m.create();m.seed(first)
    with m.data.sessions.begin() as db:
        db.add(BrainChunkORM(user_id=m.data.owner,source="note",ref_id="unrelated",chunk_text="Synthetic other domain",title="Other",meta_json={},content_hash="synthetic",dim=2,vector_json=[1,0]))
    assert m.create().indexing.status=="current"
    edited=m.action("journal_update",first,"edit",changes={"notes":"Newer source"})
    assert edited.indexing.status=="missing"
    m.seed(edited)
    assert m.action("journal_update",first,"edit",changes={"notes":"Newer source"}).indexing.status=="current"
    unchanged=m.action("journal_update",edited,"no-change",changes={"notes":"Newer source"})
    assert unchanged.receipt.result_code=="unchanged" and unchanged.receipt.resource_revision==2 and unchanged.indexing.status=="current"
    with m.data.sessions() as db:assert db.scalar(select(BrainChunkORM.id).where(BrainChunkORM.source=="note",BrainChunkORM.ref_id=="unrelated"))


def test_invalidation_failure_rolls_back_entry_receipt_and_index(lifecycle,monkeypatch):
    m=lifecycle;first=m.create();m.seed(first)
    with monkeypatch.context() as patch:
        def fail(*args):raise RuntimeError("synthetic invalidation failure")
        patch.setattr(m.service,"invalidate",fail)
        with pytest.raises(MutationOutcomeUnknown):m.action("journal_update",first,"edit",changes={"notes":"Should roll back"})
    with m.data.sessions() as db:
        assert db.get(JournalEntry,first.receipt.record_id).revision==1
        assert db.get(AgentMutationReceipt,(m.data.owner,"edit")) is None
    assert m.create().indexing.status=="current"


def test_lost_commit_ack_is_reconciled_without_repeating_creation(lifecycle,monkeypatch):
    m=lifecycle;original=m.service.apply_for
    def wrapped(tool):
        apply=original(tool)
        def lose(db,*args):
            outcome=apply(db,*args)
            def failed(_):raise RuntimeError("synthetic lost acknowledgement")
            event.listen(db,"after_commit",failed,once=True)
            return outcome
        return lose
    with monkeypatch.context() as patch:
        patch.setattr(m.service,"apply_for",wrapped)
        with pytest.raises(MutationOutcomeUnknown):m.create()
    found=JournalMutations(m.data.store).lookup(m.token,"create")
    assert found.status=="found" and found.receipt.resource_revision==1
    assert m.create().receipt.replayed
    with m.data.sessions() as db:assert db.scalar(select(func.count()).select_from(JournalEntry).where(JournalEntry.user_id==m.data.owner))==1


def test_two_grants_retry_to_one_record_and_receipt(lifecycle):
    m=lifecycle;_,other=m.mint();barrier=Barrier(2)
    def run(token):barrier.wait(timeout=10);return m.create(access=token)
    with ThreadPoolExecutor(2) as pool:results=list(pool.map(run,[m.token,other]))
    assert sorted(r.receipt.replayed for r in results)==[False,True]
    assert results[0].receipt.record_id==results[1].receipt.record_id


def test_legacy_units_are_never_inferred_and_explicit_units_do_not_convert(lifecycle):
    m=lifecycle
    with m.data.sessions.begin() as db:
        row=create_entry(db,m.data.owner,JournalEntryCreate(symbol="BTC-USD",direction="LONG",entry_date=datetime(2026,1,1),entry_price=100,quantity=.125,fees=.01))
        id,target=row.id,row.resource_id
    receipt=SimpleNamespace(target_id=target,resource_revision=1)
    with pytest.raises(JournalUnitRequired):m.action("journal_update",receipt,"missing-unit",changes={"fees":.02})
    with pytest.raises(JournalUnitRequired):m.action("journal_close",receipt,"missing-close-unit",exit={"exit_price":110,"exit_date":"2026-01-02T10:00:00Z"})
    edited=m.action("journal_update",receipt,"legacy-notes",changes={"notes":"Reviewed legacy wall time without inventing timezone"})
    closed=m.action("journal_close",edited,"close-known",exit={"exit_price":110,"exit_date":"2026-01-02T10:00:00Z","monetary_currency":"USD"})
    reopened=m.action("journal_reopen",closed,"reopen")
    with pytest.raises(JournalUnitConflict):m.action("journal_close",reopened,"wrong-unit",exit={"exit_price":110,"exit_date":"2026-01-02T10:00:00Z","monetary_currency":"GBp"})
    with m.data.sessions() as db:assert db.get(JournalEntry,id).entry_price==100 and db.get(JournalEntry,id).monetary_currency=="USD"


def test_typed_inputs_require_timezone_units_and_bounded_changes(lifecycle):
    m=lifecycle
    for changes in [{"entry_date":"2026-01-01T10:00:00"},{"monetary_currency":None},{"notes":"x"*(MAX_NOTES+1)}]:
        with pytest.raises(ValidationError):m.entry(**changes)
    for changes in [{},{"symbol":"   "},{"user_id":m.data.other},{"clear_exit":True},{"notes":"x"*(MAX_NOTES+1)},{"entry_date":"2026-01-01T10:00:00"}]:
        with pytest.raises(ValidationError):JournalChanges(**changes)
    assert normalized(m.entry(entry_date="2026-01-01T12:00:00+02:00"))["entry_date"]=="2026-01-01T10:00:00+00:00"


def test_nonfinite_derived_outcome_is_not_persisted(lifecycle):
    m=lifecycle
    with pytest.raises(JournalNonfiniteOutcome):m.create(payload=m.entry(entry_price=1e-300,exit_price=1e300,exit_date="2026-01-02T10:00:00Z",quantity=1))
    with m.data.sessions() as db:assert db.get(AgentMutationReceipt,(m.data.owner,"create")) is None


def test_oversized_legacy_content_can_be_deleted_without_fetching_narrative(lifecycle):
    m=lifecycle
    with m.data.sessions.begin() as db:
        row=create_entry(db,m.data.owner,JournalEntryCreate(symbol="SYNTH",direction="LONG",entry_date=datetime(2026,1,1),entry_price=100,quantity=1,notes="x"*(MAX_NOTES+1)))
        receipt=SimpleNamespace(target_id=row.resource_id,resource_revision=1)
    with pytest.raises(JournalSourceTooLarge):m.action("journal_update",receipt,"too-large",changes={"strategy":"Review"})
    queries=[]
    def capture(conn,cursor,statement,*args):queries.append(statement)
    event.listen(m.data.engine,"before_cursor_execute",capture)
    try:deleted=m.action("journal_delete",receipt,"delete-large")
    finally:event.remove(m.data.engine,"before_cursor_execute",capture)
    assert deleted.receipt.result_code=="deleted"
    assert not any("journal_entries.notes AS journal_entries_notes" in sql for sql in queries)


@pytest.mark.asyncio
async def test_deleted_receipt_replay_cannot_touch_reused_integer_identity(lifecycle):
    m=lifecycle;first=m.create();deleted=m.action("journal_delete",first,"delete")
    with m.data.sessions.begin() as db:
        new=create_entry(db,m.data.owner,JournalEntryCreate(symbol="NEW",direction="LONG",entry_date=datetime(2026,1,1),entry_price=100,quantity=1))
        new_id,new_resource=new.id,new.resource_id
    assert new_resource!=first.receipt.target_id
    assert m.action("journal_delete",first,"delete").receipt.replayed
    assert m.create().receipt.replayed
    with m.data.sessions() as db:assert db.get(JournalEntry,new_id).resource_id==new_resource
    reads=JournalReads(m.data.sessions)
    assert (await reads.get(m.data.owner,resource_id=first.receipt.target_id)).status=="not_found"
    assert (await reads.get(m.data.owner,new_id,resource_id=first.receipt.target_id)).status=="not_found"
    assert (await reads.get(m.data.owner,resource_id=new_resource)).entry.id==new_id


def test_operation_namespaces_are_isolated_and_notes_hash_contract_remains(lifecycle):
    from backend.services.agent_mutations import _request_hash
    import hashlib,json
    m=lifecycle;first=m.create()
    _,notes=m.mint(scopes=["connection:read","notes:write"])
    assert AgentMutationStore(m.data.store).lookup(notes,operation_id="create",authorize_target=lambda *a:None) is None
    target=str(uuid4());payload={"body":"Synthetic"}
    expected=hashlib.sha256(json.dumps({"version":1,"tool":"notes_upsert_external","target_id":target,"request":payload},sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
    assert _request_hash(target,payload)[0]==expected
    AgentMutationStore(m.data.store).execute(notes,operation_id="note-op",target_id=target,payload=payload,
        authorize_target=lambda *a:None,apply=lambda *a:MutationOutcome(result_code="created",resource_revision=1))
    assert m.service.lookup(m.token,"note-op").status=="not_found"


@pytest.mark.asyncio
@pytest.mark.parametrize("original,remaining",[("journal_delete","journal:write"),("journal_create","journal:delete")])
async def test_recovery_rechecks_original_action_at_delivery_not_merely_either_scope(monkeypatch,original,remaining):
    from backend.agent_tools import permissions
    from mcp.server import MCPServer
    from mcp.types import CallToolResult
    from mcp.server.mcpserver.exceptions import ToolError
    calls=[]
    async def principal(store,required):
        calls.append(required)
        scopes=frozenset({"connection:read","journal:read","journal:write","journal:delete"}) if len(calls)==1 else frozenset({"connection:read","journal:read",remaining})
        return SimpleNamespace(scopes=scopes) if required <= scopes else None
    async def completed(*args,**kwargs):
        return CallToolResult(content=[],structured_content={"status":"found","receipt":{"tool":original}})
    monkeypatch.setattr(permissions,"principal_for",principal)
    monkeypatch.setattr(MCPServer,"call_tool",completed)
    server=permissions.ScopedMCPServer("Synthetic",grant_store=object())
    with pytest.raises(ToolError):await server.call_tool("journal_operation_get",{"operation_id":"synthetic"})
    assert calls[-1]==permissions.TOOL_SCOPES[original]

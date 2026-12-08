"""Synthetic atomic import, validation, durable recovery and isolation contracts."""
import csv
import io
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace

import pytest
from sqlalchemy import event, select, func

from backend.tests.test_mcp_journal_lifecycle import lifecycle
from backend.tests.test_oauth_store import data
from backend.agent_tools.journal_import import JournalImports, JournalImportInvalid, parse_import, MAX_CSV_BYTES
from backend.models.journal_import import JournalImportBatch, JournalImportRow
from backend.models import JournalEntry, AgentMutationReceipt, BrainChunkORM
from backend.services.agent_mutations import MutationConflict, MutationDenied, MutationOutcomeUnknown, MutationAdmissionLimited
from backend.shared.db import Base

HEADERS = ["row_key","symbol","direction","entry_date","entry_price","quantity","monetary_currency","exit_date","exit_price","fees","notes"]


def csv_text(records=None, headers=None):
    out=io.StringIO();writer=csv.DictWriter(out,fieldnames=headers or HEADERS)
    writer.writeheader()
    for row in records if records is not None else [{"row_key":"b"},{"row_key":"a","monetary_currency":"EUR"}]:
        value=dict(row_key="a",symbol="SYNTH",direction="LONG",entry_date="2026-01-01T10:00:00Z",
            entry_price="100",quantity=".125",monetary_currency="USD",exit_date="2026-01-02T10:00:00Z",
            exit_price="110",fees=".01",notes="Synthetic import rationale")
        value.update(row);writer.writerow({key:value.get(key,"") for key in writer.fieldnames})
    return out.getvalue()


@pytest.fixture
def imports(lifecycle):
    m=lifecycle
    if m.data.engine.dialect.name=="sqlite":
        Base.metadata.create_all(m.data.engine,tables=[JournalImportBatch.__table__,JournalImportRow.__table__])
    service=JournalImports(m.data.store)
    def counts():
        with m.data.sessions() as db:
            return tuple(db.scalar(select(func.count()).select_from(model).where(model.user_id==m.data.owner))
                for model in [JournalEntry,JournalImportBatch,AgentMutationReceipt])
    return SimpleNamespace(m=m,service=service,counts=counts,
        submit=lambda text=None,op="batch",token=None:service.submit(token or m.token,op,text or csv_text()))


def test_preview_is_read_only_not_reserved_and_exposes_no_csv_content(imports):
    c=imports;statements=[]
    def guard(conn,cursor,statement,params,context,many):
        assert statement.lstrip().upper().startswith("SELECT")
        statements.append(statement)
    event.listen(c.m.data.engine,"before_cursor_execute",guard)
    try:preview=c.service.preview(c.m.token,csv_text())
    finally:event.remove(c.m.data.engine,"before_cursor_execute",guard)
    assert preview.status=="valid" and preview.row_count==2 and preview.row_keys==["a","b"]
    assert not preview.persisted and statements and c.counts()==(0,0,0)
    assert "rationale" not in preview.model_dump_json()


def test_atomic_success_preserves_decimal_units_and_original_manifest_without_portfolio_effects(imports):
    c=imports;result=c.submit(csv_text([dict(row_key="p",monetary_currency="GBp"),dict(row_key="g",monetary_currency="GBP")]))
    assert result.receipt.tool=="journal_import" and result.receipt.result_code=="imported"
    assert result.receipt.record_id is None and result.receipt.resource_revision==1
    assert result.row_count==2 and result.indexing.status=="not_observed" and not result.indexing.indexing_requested
    assert c.counts()==(2,1,1)
    with c.m.data.sessions() as db:
        rows=list(db.scalars(select(JournalEntry).where(JournalEntry.user_id==c.m.data.owner)))
        assert {r.monetary_currency for r in rows}=={"GBP","GBp"}
        assert all(r.quantity==.125 and r.fees==.01 and r.pnl==pytest.approx(1.24) for r in rows)
        assert all(r.entry_date.tzinfo is None and r.entry_date.hour==10 for r in rows)
        from backend.models import PortfolioORM
        assert db.get(PortfolioORM,c.m.data.portfolio).starting_cash==0
    assert result.receipt.target_id not in {r.resource_id for r in result.rows}


def test_reorder_is_canonical_replay_and_original_rows_survive_live_changes_and_deletion(imports):
    c=imports;original=c.submit()
    reversed_csv=csv_text([dict(row_key="a",monetary_currency="EUR"),dict(row_key="b")])
    replay=c.submit(reversed_csv)
    assert replay.receipt.replayed and replay.rows==original.rows and c.counts()==(2,1,1)
    source=original.rows[0]
    receipt=SimpleNamespace(target_id=source.resource_id,resource_revision=1)
    changed=c.m.action("journal_update",receipt,"edit-import",changes={"notes":"Synthetic changed narrative"})
    c.m.action("journal_delete",changed,"delete-import")
    replacement=c.m.create(op="replacement")
    recovered=c.service.lookup(c.m.token,"batch")
    assert recovered.status=="found" and recovered.result.rows==original.rows
    assert c.submit().receipt.replayed and c.submit().rows[0].resource_revision==1
    with c.m.data.sessions() as db:
        assert db.scalar(select(JournalEntry).where(JournalEntry.resource_id==source.resource_id)) is None
        assert db.get(JournalEntry,replacement.receipt.record_id).resource_id==replacement.receipt.target_id


def test_changed_content_key_or_other_action_cannot_reuse_batch_operation(imports):
    c=imports;c.submit()
    for rows in [[dict(row_key="b",notes="Different"),dict(row_key="a",monetary_currency="EUR")],
                 [dict(row_key="different"),dict(row_key="a",monetary_currency="EUR")]]:
        with pytest.raises(MutationConflict):c.submit(csv_text(rows))
    with pytest.raises(MutationConflict):c.m.create(op="batch")
    assert c.counts()==(2,1,1)
    assert c.m.service.lookup(c.m.token,"batch").status=="not_found"
    c.m.create(op="single")
    assert c.service.lookup(c.m.token,"single").status=="not_found"


@pytest.mark.parametrize("bad",[dict(monetary_currency=""),dict(entry_date="2026-01-01T10:00:00"),
    dict(quantity="nan"),dict(exit_price="-1"),dict(exit_date="2025-01-01T00:00:00Z"),dict(row_key="bad key")])
def test_complete_validation_before_any_row_write(imports,monkeypatch,bad):
    c=imports
    def no_write(*a,**kw):raise AssertionError("Validation must precede all writes")
    monkeypatch.setattr("backend.agent_tools.journal_import.create_entry",no_write)
    text=csv_text([dict(row_key="good"),dict(row_key="bad")|bad])
    preview=c.service.preview(c.m.token,text)
    assert preview.status=="invalid" and preview.issues[0].row_number==3
    with pytest.raises(JournalImportInvalid):c.submit(text)
    assert c.counts()==(0,0,0)


@pytest.mark.parametrize("text,code",[
    ("", "csv_size_or_encoding"), ("x"*(MAX_CSV_BYTES+1),"csv_size_or_encoding"),
    ("á"*6001,"csv_size_or_encoding"), (csv_text()+"\x00","invalid_csv"),
    ("row_key,symbol\na,SYNTH\n","missing_header"),
    (csv_text(headers=HEADERS+["symbol"]),"duplicate_header"),
    (csv_text(headers=HEADERS+["unexpected"]),"unknown_header"),
    (csv_text([]),"no_rows"),
    (csv_text([dict(row_key=str(i)) for i in range(21)]),"too_many_rows"),
    (csv_text([dict(row_key="same"),dict(row_key="same")]),"duplicate_row_key"),
    (csv_text()+"too,few,columns\n","invalid_row"),
    (csv_text()+"a,\"not closed\n","invalid_csv"),
])
def test_csv_bounds_and_shape_are_explicit_without_partial_acceptance(text,code):
    _,preview=parse_import(text)
    assert preview.status=="invalid" and code in [i.code for i in preview.issues]
    assert preview.row_keys==[] and not preview.persisted


def test_shared_mapping_handles_bom_unicode_multiline_quoted_tags_and_timezone(imports):
    c=imports;out=io.StringIO();headers=HEADERS+["tags"]
    writer=csv.DictWriter(out,fieldnames=headers);writer.writeheader()
    row=next(csv.DictReader(io.StringIO(csv_text([dict(row_key="unicode",notes="Sí, a multiline\nsynthetic rationale",entry_date="2026-01-01T12:00:00+02:00")]))))
    writer.writerow(row|{"tags":"review, swing"})
    result=c.submit("\ufeff"+out.getvalue())
    with c.m.data.sessions() as db:
        stored=db.get(JournalEntry,result.rows[0].record_id)
        assert stored.entry_date.hour==10 and stored.tags==["review","swing"]
        assert "\n" in stored.notes and "Sí" in stored.notes


def test_nonfinite_derived_outcomes_are_rejected_before_writes(imports):
    c=imports;text=csv_text([dict(row_key="good"),dict(row_key="overflow",quantity="1e308",exit_price="1e308")])
    preview=c.service.preview(c.m.token,text)
    assert preview.status=="invalid" and preview.issues[0].code=="nonfinite_outcome"
    with pytest.raises(JournalImportInvalid):c.submit(text)
    assert c.counts()==(0,0,0)


def test_mid_batch_failure_rolls_back_every_row_manifest_and_receipt(imports,monkeypatch):
    from backend.agent_tools import journal_import
    c=imports;original=journal_import.create_entry;calls=[]
    def fail_second(*args,**kwargs):
        calls.append(True)
        if len(calls)==2:raise RuntimeError("Synthetic storage failure")
        return original(*args,**kwargs)
    monkeypatch.setattr(journal_import,"create_entry",fail_second)
    with pytest.raises(MutationOutcomeUnknown):c.submit()
    assert len(calls)==2 and c.counts()==(0,0,0)
    assert c.service.lookup(c.m.token,"batch").status=="not_found"


def test_lost_commit_ack_recovers_original_whole_batch_without_repeating(imports):
    c=imports;triggered=[]
    def lost(db):
        if not triggered and db.info.get("synthetic_import_commit"):
            triggered.append(True);raise RuntimeError("Synthetic lost acknowledgement")
    original=c.service.apply
    def marked(db,*args):
        result=original(db,*args);db.info["synthetic_import_commit"]=True;return result
    c.service.apply=marked
    event.listen(c.m.data.sessions.class_,"after_commit",lost)
    try:
        with pytest.raises(MutationOutcomeUnknown):c.submit()
    finally:event.remove(c.m.data.sessions.class_,"after_commit",lost)
    recovered=c.service.lookup(c.m.token,"batch")
    assert recovered.status=="found" and recovered.result.row_count==2 and recovered.result.receipt.replayed
    assert c.submit().rows==recovered.result.rows and c.counts()==(2,1,1)


def test_concurrent_grants_retry_to_one_batch(imports):
    c=imports;_,second=c.m.mint();barrier=Barrier(2)
    def run(token):barrier.wait(timeout=10);return c.submit(token=token)
    with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(run,[c.m.token,second]))
    assert sorted(r.receipt.replayed for r in results)==[False,True]
    assert results[0].rows==results[1].rows and c.counts()==(2,1,1)


def test_owner_scope_revocation_and_recovery_at_capacity(imports,monkeypatch):
    c=imports;c.submit()
    for scopes in [["connection:read","journal:read"],["connection:read","journal:read","journal:delete"],["connection:read","notes:write"]]:
        _,token=c.m.mint(scopes=scopes)
        for action in [lambda:c.service.preview(token,csv_text()),lambda:c.submit(token=token),lambda:c.service.lookup(token,"batch")]:
            with pytest.raises(MutationDenied):action()
    _,foreign=c.m.mint(owner=c.m.data.other)
    assert c.service.lookup(foreign,"batch").status=="not_found"
    monkeypatch.setattr("backend.services.agent_mutations.MAX_OWNER_RECEIPTS",0)
    assert c.submit().receipt.replayed and c.service.lookup(c.m.token,"batch").status=="found"
    with pytest.raises(MutationAdmissionLimited):c.submit(op="new-batch")
    c.m.data.store.revoke_grant(owner_id=c.m.data.owner,grant_id=c.m.grant)
    with pytest.raises(MutationDenied):c.service.lookup(c.m.token,"batch")


def test_replay_does_not_invalidate_fresh_index_and_other_sources_are_untouched(imports):
    from backend.services.brain.indexer import journal_chunks
    from backend.services.brain.vector_store import VectorStore
    c=imports;result=c.submit()
    with c.m.data.sessions() as db:
        row=db.get(JournalEntry,result.rows[0].record_id)
        chunks=journal_chunks(row)
        for chunk in chunks:chunk["vector"]=[1.,.5]
        VectorStore(use_pgvector=False).upsert(db,c.m.data.owner,chunks)
    with c.m.data.sessions() as db:
        before=list(db.scalars(select(BrainChunkORM.id).where(BrainChunkORM.user_id==c.m.data.owner)))
    assert c.submit().receipt.replayed
    with c.m.data.sessions() as db:
        assert list(db.scalars(select(BrainChunkORM.id).where(BrainChunkORM.user_id==c.m.data.owner)))==before


@pytest.mark.asyncio
async def test_import_authority_is_rechecked_before_delivery_with_actionable_recovery(monkeypatch):
    from backend.agent_tools import permissions
    from mcp.server import MCPServer
    from mcp.types import CallToolResult
    from mcp.server.mcpserver.exceptions import ToolError
    calls=[]
    async def principal(store,required):
        calls.append(required)
        return SimpleNamespace(scopes=permissions.TOOL_SCOPES["journal_import"]) if len(calls)==1 else None
    async def completed(*args,**kwargs):
        return CallToolResult(content=[],structured_content={"private":"PRIVATE_SYNTHETIC_RESULT"})
    monkeypatch.setattr(permissions,"principal_for",principal)
    monkeypatch.setattr(MCPServer,"call_tool",completed)
    server=permissions.ScopedMCPServer("Synthetic import",grant_store=object())
    with pytest.raises(ToolError) as error:await server.call_tool("journal_import",{"operation_id":"synthetic"})
    assert "journal_import_get" in str(error.value) and "SAME operation_id" in str(error.value)
    assert "PRIVATE_SYNTHETIC_RESULT" not in str(error.value)

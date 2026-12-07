"""Bounded owner-only Journal inspection over synthetic persisted records."""
from datetime import date, datetime
from types import SimpleNamespace

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from backend.agent_tools.journal import JournalReads, JournalFilters, MAX_NOTES
from backend.models.journal import JournalEntry
from backend.shared.db import Base


@pytest.fixture
def journal(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'journal.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine, tables=[JournalEntry.__table__])
    sessions = sessionmaker(bind=engine)
    def add(owner="alice", **changes):
        values = dict(user_id=owner, symbol="AAPL", direction="LONG", entry_date=datetime(2026,1,2,23,59),
            entry_price=100., quantity=.125, fees=.015, strategy="Breakout", setup="Review", emotion="calm",
            notes="PRIVATE_SYNTHETIC_NARRATIVE", tags=["swing", "review"], created_at=datetime(2026,1,2), updated_at=datetime(2026,1,2))
        values.update(changes)
        with sessions.begin() as db:
            row = JournalEntry(**values); db.add(row); db.flush()
            return row.id
    yield SimpleNamespace(engine=engine, sessions=sessions, add=add, service=JournalReads(sessions))
    engine.dispose()


@pytest.mark.asyncio
async def test_list_and_detail_are_owner_scoped_and_do_not_infer_money_or_recompute(journal):
    c=journal; own=c.add(pnl=0., pnl_pct=None); foreign=c.add("bob", symbol="SECRET")
    result=await c.service.list("alice")
    assert result.status == "available" and [r.id for r in result.entries] == [own]
    assert "PRIVATE_SYNTHETIC_NARRATIVE" not in result.model_dump_json() and "SECRET" not in result.model_dump_json()
    entry=(await c.service.get("alice", own)).entry
    assert entry.notes == "PRIVATE_SYNTHETIC_NARRATIVE" and entry.quantity == .125 and entry.fees == .015
    assert entry.pnl == 0. and entry.pnl_pct is None and entry.monetary_currency is None
    assert entry.quantity_unit == "asset_units"
    assert result.timestamp_semantics == "recorded_wall_time_timezone_not_verified"
    assert (await c.service.get("alice", foreign)).status == (await c.service.get("alice", 99999)).status == "not_found"
    assert "user_id" not in entry.model_dump()


@pytest.mark.asyncio
async def test_keyset_pages_have_stable_tie_breaks_and_no_foreign_cursor_leak(journal):
    c=journal; first=c.add(); foreign=c.add("bob"); second=c.add(); third=c.add()
    page=await c.service.list("alice", limit=1)
    assert [r.id for r in page.entries] == [third] and page.has_more
    page2=await c.service.list("alice", limit=1, before_id=page.next_before_id)
    assert [r.id for r in page2.entries] == [second] and page2.has_more
    page3=await c.service.list("alice", limit=1, before_id=page2.next_before_id)
    assert [r.id for r in page3.entries] == [first] and not page3.has_more and page3.next_before_id is None
    wrong=await c.service.list("alice", before_id=foreign)
    missing=await c.service.list("alice", before_id=99999)
    assert wrong.status == missing.status == "invalid_cursor" and wrong.issues == missing.issues
    assert not wrong.entries


@pytest.mark.asyncio
async def test_shared_filters_include_recorded_day_end_and_exact_all_tags(journal):
    c=journal; matching=c.add()
    c.add(symbol="MSFT"); c.add(strategy="Other"); c.add(emotion="fear"); c.add(tags=["swing-extra", "review"])
    c.add(entry_date=datetime(2026,1,3))
    filters=JournalFilters(symbol="aa", strategy="breakout", emotion="CALM", start_date=date(2026,1,2), end_date=date(2026,1,2), tags=[" swing ", "review", "swing"])
    result=await c.service.list("alice", filters)
    assert [r.id for r in result.entries] == [matching]
    assert filters.tags == ["swing", "review"]
    changed=await c.service.list("alice", JournalFilters(symbol="MSFT"), before_id=matching)
    assert changed.status == "invalid_cursor"


@pytest.mark.asyncio
async def test_bounded_tag_scan_can_continue_through_an_empty_partial_page(journal, monkeypatch):
    c=journal; matching=c.add(tags=["target"])
    c.add(tags=[]); c.add(tags=[]); c.add(tags=[])
    monkeypatch.setattr("backend.agent_tools.journal.MAX_TAG_SCAN", 2)
    filters=JournalFilters(tags=["target"])
    first=await c.service.list("alice", filters, limit=1)
    assert first.status == "partial" and not first.entries and first.has_more
    assert first.issues == ["scan_limit_reached"]
    second=await c.service.list("alice", filters, limit=1, before_id=first.next_before_id)
    assert [r.id for r in second.entries] == [matching] and not second.has_more


@pytest.mark.asyncio
async def test_text_truncation_is_explicit_and_never_mutates_records(journal):
    c=journal; text="x"*(MAX_NOTES+51); id=c.add(notes=text, tags=["z"*70]*101)
    result=await c.service.get("alice", id)
    assert result.status == "partial" and set(result.entry.truncated_fields) == {"notes", "tags"}
    assert len(result.entry.notes) == MAX_NOTES and result.entry.notes_characters == len(text)
    assert len(result.entry.tags) == 100 and max(map(len, result.entry.tags)) == 64
    with c.sessions() as db: assert db.get(JournalEntry, id).notes == text


@pytest.mark.asyncio
async def test_sql_is_read_only_and_list_does_not_fetch_narratives(journal):
    c=journal; id=c.add(); statements=[]
    def guard(conn,cursor,statement,params,context,many):
        assert statement.lstrip().upper().startswith("SELECT")
        statements.append(statement)
    event.listen(c.engine, "before_cursor_execute", guard)
    assert (await c.service.list("alice")).status == "available"
    assert statements and all("journal_entries.notes" not in s for s in statements)
    assert (await c.service.get("alice", id)).status == "available"


@pytest.mark.asyncio
async def test_invalid_records_are_unavailable_with_safe_logs(journal, caplog):
    c=journal; id=c.add(entry_price=float("inf"))
    result=await c.service.get("alice", id)
    assert result.status == "unavailable" and result.entry is None
    assert "PRIVATE_SYNTHETIC_NARRATIVE" not in caplog.text + result.model_dump_json()
    assert "ValidationError" in caplog.text


@pytest.mark.asyncio
async def test_empty_and_bounds_are_explicit(journal):
    assert (await journal.service.list("alice")).status == "empty"
    for value in [True, 0, -1, 2147483648, "1"]:
        with pytest.raises(ValueError): await journal.service.get("alice", value)
    with pytest.raises(ValueError): await journal.service.list("alice", limit=51)
    with pytest.raises(ValueError): await journal.service.list("alice", before_id=True)
    with pytest.raises(ValidationError): JournalFilters(start_date=date(2026,2,1), end_date=date(2026,1,1))
    with pytest.raises(ValidationError): JournalFilters(user_id="bob")


@pytest.mark.asyncio
async def test_recorded_currency_and_revision_are_exposed_without_unit_inference(journal):
    c=journal
    own=c.add(monetary_currency="GBp")
    result=await c.service.get("alice",own)
    assert result.entry.monetary_currency=="GBp" and result.entry.revision==1
    assert result.entry.resource_id and result.monetary_denomination=="per_entry_recorded_unit_not_verified"
    unknown=c.add()
    assert (await c.service.get("alice",unknown)).monetary_denomination=="not_recorded_in_journal"


@pytest.mark.asyncio
async def test_resource_uuid_readback_and_integer_constraint_are_owner_scoped(journal):
    c=journal;own=c.add();foreign=c.add("bob")
    with c.sessions() as db:
        owned_resource=db.get(JournalEntry,own).resource_id
        foreign_resource=db.get(JournalEntry,foreign).resource_id
    assert (await c.service.get("alice",resource_id=owned_resource)).entry.id==own
    assert (await c.service.get("alice",resource_id=foreign_resource)).status=="not_found"
    assert (await c.service.get("alice",foreign,resource_id=owned_resource)).status=="not_found"
    with pytest.raises(ValueError):await c.service.get("alice")

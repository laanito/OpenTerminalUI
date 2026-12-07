"""Synthetic Journal review contracts: units, coverage, bounds and owner isolation."""
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from pydantic import ValidationError
from sqlalchemy import event

from backend.tests.test_oauth_store import data
from backend.agent_tools.journal_review import JournalReview, ReviewFilters
from backend.models.journal import JournalEntry
from backend.shared.db import Base
from backend.services.journal_review import journal_gap_fields

WINDOW = dict(start_date="2026-01-01", end_date="2026-01-31")


@pytest.fixture
def review(data):
    if data.engine.dialect.name == "sqlite":
        Base.metadata.create_all(data.engine, tables=[JournalEntry.__table__])
    def add(owner=None, **changes):
        values = dict(user_id=owner or data.owner, symbol="SYNTH", direction="LONG",
            entry_date=datetime(2026,1,2), entry_price=100, quantity=.125, fees=.01,
            exit_date=datetime(2026,1,3), exit_price=110, pnl=1.24, pnl_pct=9.92,
            monetary_currency="USD", strategy="Breakout", setup="Review", emotion="calm",
            notes="PRIVATE_SYNTHETIC_REVIEW_NARRATIVE", tags=["swing","review"],
            created_at=datetime(2026,1,2), updated_at=datetime(2026,1,2))
        values.update(changes)
        with data.sessions.begin() as db:
            row=JournalEntry(**values);db.add(row);db.flush()
            return row.id
    async def run(kind="stats", **controls):
        filters=controls.pop("filters",ReviewFilters(**WINDOW))
        return await JournalReview(data.sessions).review(kind,data.owner,filters,**controls)
    yield SimpleNamespace(data=data,add=add,run=run)
    with data.sessions.begin() as db:
        db.query(JournalEntry).filter(JournalEntry.user_id.in_([data.owner,data.other])).delete(synchronize_session=False)


@pytest.mark.asyncio
async def test_money_is_per_case_sensitive_recorded_unit_unknown_never_summed_and_owner_isolated(review):
    c=review
    for unit,pnl in [("USD",2),("EUR",3),("GBP",4),("GBp",400),(None,900)]:
        c.add(monetary_currency=unit,pnl=pnl)
    c.add(c.data.other,monetary_currency="SECRET",pnl=1000000,symbol="PRIVATE_FOREIGN")
    result=await c.run()
    assert result.status=="partial" and result.matched_entries==5
    units={u.monetary_currency:u for u in result.units}
    assert {u:units[u].total_pnl for u in ["USD","EUR","GBP","GBp"]}==dict(USD=2,EUR=3,GBP=4,GBp=400)
    assert units[None].total_pnl is None and units[None].avg_pnl is None and units[None].money_status=="unit_unknown"
    assert units[None].outcome_entries==1 and units[None].wins==1
    assert "SECRET" not in result.model_dump_json() and "PRIVATE_" not in result.model_dump_json()
    assert "total_pnl" not in result.model_dump(exclude={"units"})
    # Stored PnL deliberately differs from entry/exit arithmetic; never recomputed.
    assert units["USD"].total_pnl==2


@pytest.mark.asyncio
async def test_zero_missing_and_open_outcomes_are_distinct_with_no_invented_percentages(review):
    c=review;c.add(pnl=0,pnl_pct=None);c.add(pnl=None,pnl_pct=None)
    c.add(exit_price=None,exit_date=None,pnl=None,pnl_pct=None)
    stats=await c.run();unit=stats.units[0]
    assert stats.status=="partial" and unit.closed_entries==2 and unit.open_entries==1
    assert unit.outcome_entries==1 and unit.closed_missing_pnl==1
    assert unit.total_pnl is None and unit.avg_pnl is None and unit.money_status=="incomplete"
    assert unit.breakeven==1 and unit.win_rate_pct==0 and unit.percentage_entries==0
    assert unit.avg_win_pct is None and unit.profit_factor is None and unit.current_streak is None
    curve=(await c.run("curve")).units[0]
    assert curve.status=="incomplete" and curve.points==[]
    day=(await c.run("calendar")).days[-1]
    assert day.money_status=="incomplete" and day.pnl is None


@pytest.mark.asyncio
async def test_curves_keep_identity_order_and_never_blend_units_or_unknowns(review):
    c=review
    first=c.add(pnl=2,exit_date=datetime(2026,2,1))
    second=c.add(pnl=-1,exit_date=datetime(2026,2,1))
    c.add(monetary_currency="EUR",pnl=8)
    c.add(monetary_currency=None,pnl=999)
    c.add(exit_price=None,exit_date=None,pnl=None)
    result=await c.run("curve");units={u.monetary_currency:u for u in result.units}
    assert [p.entry_id for p in units["USD"].points]==[first,second]
    assert [p.cumulative_pnl for p in units["USD"].points]==[2,1]
    assert all(p.resource_id and p.revision==1 for p in units["USD"].points)
    assert units["USD"].points[-1].exit_date.month==2  # Entry selection, not exit filtering.
    assert units["EUR"].points[0].cumulative_pnl==8
    assert units[None].points==[] and units[None].status=="unit_unknown"
    assert "not_portfolio_return" in result.curve_semantics


@pytest.mark.asyncio
async def test_missing_exit_date_withholds_curve_but_stats_keep_stored_pnl_and_coverage(review):
    review.add(exit_date=None,pnl=0)
    stats=await review.run();assert stats.units[0].total_pnl==0
    assert stats.units[0].closed_missing_exit_date==1 and stats.units[0].current_streak is None
    curve=await review.run("curve");assert curve.units[0].status=="incomplete" and not curve.units[0].points
    calendar=await review.run("calendar");assert calendar.days[0].date==date(2026,1,2) and calendar.days[0].pnl==0


@pytest.mark.asyncio
async def test_calendar_counts_open_entries_without_fabricated_outcomes_and_keeps_unit_buckets(review):
    c=review;c.add(pnl=2);c.add(monetary_currency="EUR",pnl=3)
    c.add(exit_price=None,exit_date=None,pnl=None)
    c.add(monetary_currency=None,pnl=7)
    result=await c.run("calendar")
    assert len(result.days)==4
    opened=next(d for d in result.days if d.date==date(2026,1,2))
    assert opened.entries==opened.open_entries==1 and opened.outcome_entries==0 and opened.pnl==0
    assert {d.monetary_currency:d.pnl for d in result.days if d.date==date(2026,1,3)}=={"USD":2,"EUR":3,None:None}


@pytest.mark.asyncio
async def test_filters_match_list_rules_inclusive_entry_dates_and_exact_all_tags(review):
    c=review;c.add(entry_date=datetime(2026,1,31,23,59,59,999999))
    c.add(entry_date=datetime(2026,2,1));c.add(strategy="Other");c.add(tags=["swing-extra","review"])
    c.add(emotion="fear");c.add(symbol="OTHER")
    filters=ReviewFilters(**WINDOW,symbol="synth",strategy="breakout",emotion="CALM",tags=["swing","review"])
    result=await c.run(filters=filters)
    assert result.matched_entries==1 and result.units[0].total_pnl==1.24
    assert result.selection_semantics=="inclusive_recorded_entry_dates"


@pytest.mark.asyncio
async def test_outcome_streaks_use_exit_order_and_breakeven_resets(review):
    for day,pnl,pct in [(6,-3,-3),(3,2,2),(4,0,0),(5,-1,None),(2,1,None)]:
        review.add(exit_date=datetime(2026,1,day),pnl=pnl,pnl_pct=pct)
    unit=(await review.run()).units[0]
    assert (unit.current_streak,unit.best_streak,unit.worst_streak)==(-2,2,-2)
    assert unit.wins==2 and unit.losses==2 and unit.breakeven==1
    assert unit.win_rate_pct==40 and unit.profit_factor==.75 and unit.total_pnl==-1
    assert unit.percentage_entries==3 and unit.avg_win_pct==2 and unit.avg_loss_pct==-3


@pytest.mark.asyncio
async def test_gaps_share_rest_facts_add_unit_and_page_without_narratives(review):
    c=review
    c.add()  # Complete record.
    first=c.add(exit_price=None,exit_date=None,pnl=None,notes=" \t\n",setup=None,emotion=None,monetary_currency=None)
    last=c.add(notes=None)
    foreign=c.add(c.data.other,notes=None)
    page=await c.run("gaps",limit=1)
    assert page.entries_needing_review==2 and page.complete_entries==1 and page.has_more
    assert [i.entry_id for i in page.items]==[last] and page.next_before_id==last
    next_page=await c.run("gaps",limit=1,before_id=page.next_before_id)
    assert [i.entry_id for i in next_page.items]==[first] and not next_page.has_more
    with c.data.sessions() as db:
        row=db.get(JournalEntry,first)
        shared=journal_gap_fields(row,now=page.checked_at,stale_after_days=30)
    assert next_page.items[0].missing==shared+["monetary_currency"]
    assert next_page.items[0].resource_id and next_page.items[0].revision==1
    assert "PRIVATE_" not in page.model_dump_json() and "notes" not in type(page.items[0]).model_fields
    for cursor in [foreign,2147483647]:
        result=await c.run("gaps",before_id=cursor)
        assert result.status=="invalid_cursor" and result.items==[] and result.gap_counts=={}


@pytest.mark.asyncio
async def test_age_is_record_update_not_thesis_interpretation_and_open_stray_pnl_is_ignored(review):
    review.add(exit_price=None,exit_date=None,pnl=99,updated_at=datetime.now(timezone.utc).replace(tzinfo=None))
    gaps=await review.run("gaps")
    assert "thesis_update" not in gaps.items[0].missing and "outcome" in gaps.items[0].missing
    stats=await review.run();assert stats.units[0].total_pnl==0 and stats.units[0].outcome_entries==0
    assert "open_record_has_exit_or_pnl_not_used_as_closed_outcome" in stats.issues


@pytest.mark.asyncio
async def test_scan_bound_never_reports_partial_aggregate_even_when_tags_would_narrow(review,monkeypatch):
    for i in range(3):review.add(tags=["target"] if i==0 else [])
    monkeypatch.setattr("backend.agent_tools.journal_review.MAX_REVIEW_ROWS",2)
    for kind in ["stats","calendar","curve","gaps"]:
        result=await review.run(kind,filters=ReviewFilters(**WINDOW,tags=["target"]))
        assert result.status=="scope_too_large" and result.matched_entries is None
        assert not getattr(result,"units",[]) and not getattr(result,"items",[]) and not getattr(result,"days",[])


@pytest.mark.asyncio
async def test_only_selects_no_full_narrative_or_tags_for_analytics_and_no_external_calls(review):
    review.add(notes="x"*100000,tags=["x"*10000])
    statements=[]
    def guard(conn,cursor,statement,params,context,many):
        assert statement.lstrip().upper().startswith("SELECT")
        statements.append(statement)
    event.listen(review.data.engine,"before_cursor_execute",guard)
    try:
        for kind in ["stats","calendar","curve"]:
            assert (await review.run(kind)).status=="available"
        assert all("journal_entries.notes" not in s and "journal_entries.tags" not in s for s in statements)
        assert (await review.run("gaps")).status=="unavailable"  # Oversized rationale is not silently treated as missing.
    finally:
        event.remove(review.data.engine,"before_cursor_execute",guard)


@pytest.mark.asyncio
async def test_invalid_nonfinite_source_or_aggregate_fails_safely_without_private_logs(review,caplog):
    review.add(pnl=1e308);review.add(pnl=1e308)
    result=await review.run()
    assert result.status=="unavailable" and not result.units
    assert "PRIVATE_" not in caplog.text+result.model_dump_json()


@pytest.mark.asyncio
async def test_incomplete_unit_does_not_hide_other_units_and_empty_metrics_are_not_zero(review):
    review.add(pnl=None)
    review.add(monetary_currency="EUR",pnl=0,pnl_pct=None)
    review.add(monetary_currency="GBP",exit_price=None,exit_date=None,pnl=None,pnl_pct=None)
    units={u.monetary_currency:u for u in (await review.run()).units}
    assert units["USD"].total_pnl is None and units["USD"].money_status=="incomplete"
    assert units["EUR"].total_pnl==0 and units["EUR"].breakeven==1
    assert units["GBP"].total_pnl==0 and units["GBP"].outcome_entries==0
    assert units["GBP"].win_rate_pct is None and units["GBP"].avg_pnl is None
    curves={u.monetary_currency:u for u in (await review.run("curve")).units}
    assert curves["USD"].points==[] and curves["EUR"].points[0].cumulative_pnl==0


@pytest.mark.asyncio
async def test_excess_units_and_oversized_tag_filters_never_return_partial_totals(review,monkeypatch):
    review.add(monetary_currency="USD");review.add(monetary_currency="EUR")
    monkeypatch.setattr("backend.agent_tools.journal_review.MAX_UNITS",1)
    for kind in ["stats","calendar","curve"]:
        result=await review.run(kind)
        assert result.status=="scope_too_large" and result.units==[] and result.matched_entries is None
    review.add(tags=["x"*9000])
    result=await review.run(filters=ReviewFilters(**WINDOW,tags=["review"]))
    assert result.status=="unavailable" and not result.units and result.matched_entries is None


@pytest.mark.asyncio
async def test_empty_and_typed_bounds_are_explicit(review):
    for kind in ["stats","calendar","curve","gaps"]:
        result=await review.run(kind)
        assert result.status=="empty" and result.matched_entries==0 and not result.generated_answer
    for payload in [{},dict(start_date="2026-02-01",end_date="2026-01-01"),dict(start_date="2025-01-01",end_date="2026-01-02"),dict(WINDOW,user_id="foreign")]:
        with pytest.raises(ValidationError):ReviewFilters(**payload)
    ReviewFilters(start_date="2024-01-01",end_date="2024-12-31")  # 366 inclusive leap-year days.
    for controls in [dict(limit=True),dict(limit=51),dict(before_id=True),dict(stale_after_days=0),dict(stale_after_days=366)]:
        with pytest.raises(ValueError):await review.run("gaps",**controls)

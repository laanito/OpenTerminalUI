"""Guards for the opt-in, disposable PostgreSQL CI contract."""

from __future__ import annotations

import os

import pytest
from sqlalchemy import inspect, text

from backend.shared.db import engine


pytestmark = pytest.mark.skipif(
    os.environ.get("OPENTERMINALUI_ALLOW_POSTGRES_TESTS") != "1",
    reason="requires the explicit disposable PostgreSQL test lane",
)


def test_postgres_lane_uses_migrated_disposable_database() -> None:
    assert engine.dialect.name == "postgresql"
    assert engine.url.database and engine.url.database.endswith(("_ci", "_test"))
    assert engine.url.username and engine.url.username.endswith(("_ci", "_test"))

    inspector = inspect(engine)
    account_revision = next(c for c in inspector.get_columns("portfolios") if c["name"] == "revision")
    assert not account_revision["nullable"] and "BIGINT" in str(account_revision["type"])
    for table in (
        "users",
        "journal_entries",
        "journal_import_batches",
        "journal_import_rows",
        "portfolios",
        "portfolio_holdings",
        "portfolio_transactions",
        "notes",
        "note_revisions",
        "api_keys",
        "brain_memos",
        "brain_chunks",
        "news_text_snapshots",
        "news_sentiment_assessments",
        "comparison_captures",
        "oauth_consent_requests",
        "oauth_clients",
        "oauth_grants",
        "oauth_codes",
        "oauth_token_families",
        "oauth_access_tokens",
        "oauth_refresh_tokens",
        "oauth_audit_events",
        "agent_mutation_receipts",
        "agent_mutation_events",
    ):
        assert inspector.has_table(table), f"missing migrated PostgreSQL table: {table}"

    with engine.connect() as connection:
        assert connection.execute(text("SELECT 1")).scalar_one() == 1

    holding_columns = {column["name"]: column for column in inspector.get_columns("portfolio_holdings")}
    transaction_columns = {column["name"]: column for column in inspector.get_columns("portfolio_transactions")}
    assert holding_columns["cost_basis_currency"]["nullable"] is True
    assert transaction_columns["currency"]["nullable"] is True
    assert transaction_columns["fees_currency"]["nullable"] is True
    memo_columns = {column["name"]: column for column in inspector.get_columns("brain_memos")}
    assert memo_columns["technical_context"]["nullable"] is True
    assert memo_columns["technical_context"]["default"] is None


def test_news_evidence_round_trip_and_owner_constraint_on_postgres() -> None:
    from datetime import datetime, timezone
    from uuid import uuid4
    from sqlalchemy.orm import Session
    from sqlalchemy.exc import IntegrityError
    from backend.models import User, NewsSentimentAssessmentORM
    from backend.services.news_evidence import NewsText, SentimentAssessment, ComparisonNewsOrigin, capture_text, append_assessment, get_text

    # Always roll back, even on assertion failure; the lane is disposable but
    # this contract need not leave test research behind.
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            with Session(bind=connection, join_transaction_mode="create_savepoint") as db:
                owner, other = str(uuid4()), str(uuid4())
                db.add_all([User(id=value, email=f"{value}@example.test", hashed_password="") for value in (owner, other)])
                db.flush()
                now = datetime.now(timezone.utc)
                snapshot = capture_text(db, user_id=owner, evidence=NewsText(
                    title="Exact headline", source_url="https://example.test/story", publisher="Example",
                    retrieved_at=now, text_scope="headline_only",
                    origin=ComparisonNewsOrigin(capture_id="retained-source", capture_content_hash="a"*64, citation_ids=("C1G1H1",)),
                ))
                result = append_assessment(db, user_id=owner, snapshot_id=snapshot.id, assessment=SentimentAssessment(
                    meaning="text_tone", method="lexicon", method_version="v1", input_text="Exact headline",
                    scored_at=now, status="complete", score=0, label="neutral",
                ))
                db.expire_all()
                assert get_text(db, user_id=owner, snapshot_id=snapshot.id).payload["title"] == "Exact headline"
                assert snapshot.captured_at.tzinfo is not None
                assert result.payload["scored_at"] == now.isoformat().replace("+00:00", "Z")
                assert get_text(db, user_id=other, snapshot_id=snapshot.id) is None
                import json
                from types import SimpleNamespace
                from backend.api.routes.comparison_captures import list_headline_sentiment
                retained = json.loads(list_headline_sentiment("retained-source", limit=20, offset=0, user=SimpleNamespace(id=owner), db=db).body)
                assert retained[0]["id"] == snapshot.id
                assert retained[0]["payload"]["origin"]["citation_ids"] == ["C1G1H1"]
                assert retained[0]["assessments"][0]["payload"] == result.payload
                from backend.api.routes.news_evidence import list_retained_headlines
                history = json.loads(list_retained_headlines(limit=20, offset=0, user=SimpleNamespace(id=owner), db=db).body)
                assert history == retained
                assert json.loads(list_retained_headlines(limit=20, offset=0, user=SimpleNamespace(id=other), db=db).body) == []
                assert json.loads(list_headline_sentiment("retained-source", limit=20, offset=0, user=SimpleNamespace(id=other), db=db).body) == []
                with pytest.raises(IntegrityError), db.begin_nested():
                    db.add(NewsSentimentAssessmentORM(
                        id=str(uuid4()), user_id=other, snapshot_id=snapshot.id, recorded_at=now, payload={},
                    ))
                    db.flush()
                from backend.models import ComparisonCaptureORM, NewsTextSnapshotORM
                from backend.services.news_evidence_lifecycle import lifecycle, delete_unreferenced, EvidencePinned, prune_batch
                capture_id = str(uuid4())
                db.add(ComparisonCaptureORM(id=capture_id, user_id=owner, captured_at=now,
                    mode="context", status="complete", content_hash="b" * 64,
                    payload={"sentiment_sources": [{"id": snapshot.id}]}))
                db.flush()
                status = lifecycle(db, owner, [snapshot], 90)[snapshot.id]
                assert status.state == "pinned" and status.referencing_capture_ids == [capture_id]
                with pytest.raises(EvidencePinned):
                    delete_unreferenced(db, owner, snapshot.id)
                db.delete(db.get(ComparisonCaptureORM, capture_id)); db.flush()
                assert lifecycle(db, owner, [snapshot], 90)[snapshot.id].state == "unreferenced"
                delete_unreferenced(db, owner, snapshot.id); db.flush()
                assert get_text(db, user_id=owner, snapshot_id=snapshot.id) is None
                from datetime import timedelta
                old_id = str(uuid4())
                db.add(NewsTextSnapshotORM(id=old_id, user_id=owner, captured_at=now - timedelta(days=91),
                    content_hash="c" * 64, payload={"title": "Old unreferenced test evidence"}))
                db.flush()
                result = prune_batch(lambda: Session(bind=connection, join_transaction_mode="create_savepoint"),
                    90, now=now, user_id=owner)
                assert result["deleted"] == 1
        finally:
            transaction.rollback()


def test_comparison_capture_json_ownership_and_delete_on_postgres() -> None:
    from datetime import datetime, timezone
    from uuid import uuid4
    from sqlalchemy.orm import Session
    from fastapi import HTTPException
    from backend.models import ComparisonCaptureORM, User
    from backend.api.routes.comparison_captures import get_capture, list_captures, delete_capture
    from backend.services.comparison_briefing import unavailable_briefing
    from backend.tests.test_comparison_briefing import _packet
    from types import SimpleNamespace

    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            with Session(bind=connection, join_transaction_mode="create_savepoint") as db:
                owner, other, capture_id = str(uuid4()), str(uuid4()), str(uuid4())
                db.add_all([User(id=value, email=f"{value}@example.test", hashed_password="") for value in (owner, other)])
                db.flush()
                payload = {
                    "schema_version": 1, "mode": "price", "selection": {"anchor": "AAPL", "comparisons": ["SPY"], "period": "1M", "context": None},
                    "generation": {"contract_version": "comparison-capture-v1", "protocol": "openai_compatible_chat_completions",
                        "profile": {"requested_profile": "deep", "resolved_profile": "fast", "model": "test"},
                        "enabled": False, "timeout_seconds": 1, "structured_output": "auto", "attempts": []},
                    "result": unavailable_briefing("disabled", evidence=_packet()).model_dump(mode="json"),
                }
                db.add(ComparisonCaptureORM(id=capture_id, user_id=owner, captured_at=datetime.now(timezone.utc),
                    mode="price", status="unavailable", content_hash="a"*64, payload=payload))
                db.flush(); db.expire_all()
                user = SimpleNamespace(id=owner)
                import json
                detail = json.loads(get_capture(capture_id, user, db).body)
                assert detail["content"] == payload
                assert datetime.fromisoformat(detail["captured_at"].replace("Z", "+00:00")).tzinfo is not None
                assert len(list_captures(limit=20, offset=0, user=user, db=db)) == 1
                for operation in (get_capture, delete_capture):
                    with pytest.raises(HTTPException) as failure:
                        operation(capture_id, SimpleNamespace(id=other), db)
                    assert failure.value.status_code == 404
                from copy import deepcopy
                from backend.api.routes.comparison_captures import CaptureLineage
                child_id = str(uuid4())
                child = deepcopy(payload)
                lineage = CaptureLineage(kind="fresh_refresh", parent_id=capture_id, parent_content_hash="a"*64,
                    source_generated_at=payload["result"]["generated_at"]).model_dump(mode="json")
                child["lineage"] = lineage
                db.add(ComparisonCaptureORM(id=child_id, user_id=owner, captured_at=datetime.now(timezone.utc),
                    mode="price", status="unavailable", content_hash="b"*64, payload=child))
                db.flush(); db.expire_all()
                summaries = list_captures(limit=20, offset=0, user=user, db=db)
                assert next(row for row in summaries if row.id == child_id).lineage.model_dump(mode="json") == lineage
                delete_capture(capture_id, user, db)
                assert db.get(ComparisonCaptureORM, capture_id) is None
                assert json.loads(get_capture(child_id, user, db).body)["content"] == child
                # Deep sentiment follow-ups embed exact retained methods/inputs
                # in portable JSON, independent of parent/text-row lifetimes.
                from backend.tests.generate_sentiment_briefing_fixture import fixture
                retained = fixture()["child"]
                sentiment_id = str(uuid4())
                db.add(ComparisonCaptureORM(id=sentiment_id, user_id=owner, captured_at=datetime.now(timezone.utc),
                    mode="context", status="complete", content_hash=retained["content_hash"], payload=retained["content"]))
                db.flush(); db.expire_all()
                opened = json.loads(get_capture(sentiment_id, user, db).body)
                assert opened["content"] == retained["content"]
                assert opened["content"]["sentiment_sources"][0]["assessments"][1]["payload"]["generation"]["attempts"]
                summary = next(row for row in list_captures(limit=20, offset=0, user=user, db=db) if row.id == sentiment_id)
                assert summary.lineage.kind == "retained_sentiment_interpretation"
                with pytest.raises(HTTPException) as failure:
                    get_capture(sentiment_id, SimpleNamespace(id=other), db)
                assert failure.value.status_code == 404
        finally:
            transaction.rollback()


def test_mutual_fund_ownership_and_assignment_on_postgres(monkeypatch) -> None:
    import asyncio
    from uuid import uuid4
    from fastapi import HTTPException
    from sqlalchemy.orm import Session
    from backend.models import User, PortfolioMutualFundHolding as Holding
    from backend.equity.routes import mutual_funds as routes
    from scripts.assign_legacy_mutual_funds import assign_legacy

    inspector = inspect(engine)
    column = next(c for c in inspector.get_columns("portfolio_mutual_funds") if c["name"] == "user_id")
    assert column["nullable"] is True and column["default"] is None
    assert any(fk["constrained_columns"] == ["user_id"] and fk["referred_table"] == "users" for fk in inspector.get_foreign_keys("portfolio_mutual_funds"))
    async def nav(code): return type("Performance", (), {"current_nav": 120.0})()
    monkeypatch.setattr(routes.mutual_fund_service, "get_fund_performance", nav)
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            with Session(bind=connection, join_transaction_mode="create_savepoint") as db:
                alice, bob = [User(id=str(uuid4()), email=f"{uuid4()}@example.test", hashed_password="") for _ in range(2)]
                db.add_all([alice, bob]); db.flush()
                legacy_id, other_id = str(uuid4()), str(uuid4())
                db.add_all([Holding(id=id, user_id=owner, scheme_code=101, scheme_name="Original fund", fund_house="Original house", category="Original category", units=1.125, avg_nav=100.25, sip_transactions='[{"original":true}]', added_at="2026-11-29") for id, owner in [(legacy_id, None), (other_id, bob.id)]]); db.flush()
                result = asyncio.run(routes.add_fund_to_portfolio(routes.PortfolioMutualFundCreate(scheme_code=101, scheme_name="Owned fund", units=.125, avg_nav=100), current_user=alice, db=db))
                owned_id = result["holding"]["id"]
                assert [r["id"] for r in asyncio.run(routes.get_portfolio_funds(current_user=alice, db=db))["items"]] == [owned_id]
                for id in [legacy_id, other_id]:
                    with pytest.raises(HTTPException) as failure:
                        asyncio.run(routes.remove_fund_from_portfolio(id, current_user=alice, db=db))
                    assert failure.value.status_code == 404
                with pytest.raises(ValueError): assign_legacy(db, alice.id, [legacy_id, other_id])
                assert db.get(Holding, legacy_id).user_id is None
                assert assign_legacy(db, alice.id, [legacy_id]) == 1
                original = db.get(Holding, legacy_id)
                assert original.units == 1.125 and original.avg_nav == 100.25 and original.sip_transactions == '[{"original":true}]'
                asyncio.run(routes.remove_fund_from_portfolio(owned_id, current_user=alice, db=db))
                assert db.get(Holding, other_id).user_id == bob.id
        finally:
            transaction.rollback()


@pytest.mark.asyncio
async def test_private_note_search_is_owner_scoped_and_fresh_without_index_ddl() -> None:
    from datetime import datetime
    from types import SimpleNamespace
    from uuid import uuid4
    from sqlalchemy.orm import sessionmaker
    from backend.models import User
    from backend.models.notes import NoteORM
    from backend.services.brain.indexer import note_chunks
    from backend.services.brain.vector_store import VectorStore
    from backend.services.brain.note_search import NoteSearch

    # This module's existing explicit CI/loopback/disposable-database guard applies.
    with engine.connect() as connection:
        transaction = connection.begin()
        sessions = sessionmaker(bind=connection, join_transaction_mode="create_savepoint")
        owner, other = str(uuid4()), str(uuid4())
        own_note = str(uuid4())
        try:
            with sessions() as db:
                db.add_all([User(id=value, email=f"{value}@example.test", hashed_password="") for value in (owner, other)])
                db.flush()
                for user, context, note_id, body in [(owner, "general", own_note, "Owned synthetic research"),
                        (other, "general", str(uuid4()), "SECRET_OTHER"), (owner, "holding", str(uuid4()), "SECRET_FINANCIAL")]:
                    row = NoteORM(id=note_id, user_id=user, context=context, body=body, title="Synthetic",
                        created_at=datetime(2026, 1, 1), updated_at=datetime(2026, 1, 1))
                    db.add(row); db.flush(); db.refresh(row)
                    chunks = note_chunks(row)
                    for chunk in chunks: chunk["vector"] = [1., 0.]
                    VectorStore(use_pgvector=False).upsert(db, user, chunks)
            async def embed(query): return [1., 0.]
            service = NoteSearch(sessions, lambda: SimpleNamespace(embed_query=embed))
            result = await service.search(owner, "synthetic query")
            assert result.status == "matches" and result.index_status == "ready"
            assert [c.ref_id for c in result.citations] == [own_note]
            assert "SECRET" not in result.model_dump_json()
            with sessions.begin() as db: db.get(NoteORM, own_note).body = "Changed synthetic research"
            stale = await service.search(owner, "synthetic query")
            assert stale.status == "unavailable" and stale.index_status == "stale"
        finally:
            transaction.rollback()


@pytest.mark.asyncio
async def test_journal_agent_reads_preserve_owner_fractional_units_and_unknown_currency() -> None:
    from datetime import date, datetime
    from uuid import uuid4
    from sqlalchemy.orm import sessionmaker
    from backend.models.journal import JournalEntry
    from backend.agent_tools.journal import JournalReads, JournalFilters

    with engine.connect() as connection:
        transaction = connection.begin()
        sessions = sessionmaker(bind=connection, join_transaction_mode="create_savepoint")
        owner, other = str(uuid4()), str(uuid4())
        try:
            with sessions() as db:
                own = JournalEntry(user_id=owner, symbol="SYNTH", direction="LONG", entry_date=datetime(2026,1,2,23,59),
                    entry_price=100, quantity=.125, fees=.015, notes="Synthetic owned narrative", tags=["review"])
                foreign = JournalEntry(user_id=other, symbol="SECRET", direction="SHORT", entry_date=datetime(2026,1,2),
                    entry_price=100, quantity=1, fees=0, notes="SECRET_OTHER", tags=[])
                db.add_all([own, foreign]); db.flush()
                own_id, foreign_id = own.id, foreign.id
                db.commit()
            service = JournalReads(sessions)
            result = await service.list(owner, JournalFilters(end_date=date(2026,1,2), tags=["review"]))
            assert result.status == "available" and [entry.id for entry in result.entries] == [own_id]
            assert "SECRET" not in result.model_dump_json() and "notes" not in result.entries[0].model_dump()
            detail = await service.get(owner, own_id)
            assert detail.entry.quantity == .125 and detail.entry.fees == .015
            assert detail.entry.monetary_currency is None and detail.entry.notes == "Synthetic owned narrative"
            assert (await service.get(owner, foreign_id)).status == "not_found"
        finally:
            transaction.rollback()


def test_journal_domain_revisions_recorded_units_and_transaction_rollback():
    from datetime import datetime
    from uuid import uuid4
    from sqlalchemy.orm import sessionmaker
    from backend.services.journal_writes import JournalEntryCreate, JournalEntryUpdate, JournalError, create_entry, update_entry, delete_entry
    from backend.models.journal import JournalEntry
    with engine.connect() as connection:
        transaction=connection.begin()
        sessions=sessionmaker(bind=connection,join_transaction_mode="create_savepoint")
        owner,other=str(uuid4()),str(uuid4())
        try:
            with sessions.begin() as db:
                row=create_entry(db,owner,JournalEntryCreate(symbol="SYNTH.L",direction="SHORT",entry_date=datetime(2026,1,1),entry_price=100,quantity=.125,fees=.01,monetary_currency="GBp"))
                id,resource=row.id,row.resource_id
            with sessions.begin() as db:
                row=update_entry(db,owner,id,JournalEntryUpdate(exit_date=datetime(2026,1,2),exit_price=90,expected_revision=1,expected_resource_id=resource))
                assert row.revision==2 and row.monetary_currency=="GBp" and row.pnl==pytest.approx(1.24)
            with sessions() as db:
                with pytest.raises(JournalError):update_entry(db,owner,id,JournalEntryUpdate(notes="Stale",expected_revision=1))
                with pytest.raises(JournalError):delete_entry(db,other,id)
                update_entry(db,owner,id,JournalEntryUpdate(clear_exit=True,expected_revision=2))
                db.rollback()
            with sessions() as db:
                row=db.get(JournalEntry,id)
                assert row.revision==2 and row.exit_price==90
                delete_entry(db,owner,id,expected_revision=2,expected_resource_id=resource)
                db.commit()
            with sessions() as db:assert db.get(JournalEntry,id) is None
        finally:
            transaction.rollback()

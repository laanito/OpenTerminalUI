"""Private Note search uses synthetic owned sources, never a live corpus/provider."""
import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from backend.models.user import User
from backend.models.notes import NoteORM
from backend.models.brain import BrainChunkORM
from backend.services.brain.indexer import note_chunks
from backend.services.brain.vector_store import VectorStore
from backend.services.brain.note_search import NoteSearch
from backend.shared.db import Base


@pytest.fixture
def corpus(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'notes.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine, tables=[User.__table__, NoteORM.__table__, BrainChunkORM.__table__])
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    with sessions.begin() as db:
        db.add_all([User(id=owner, email=f"{owner}@example.test", hashed_password="unused") for owner in ["alice", "bob"]])
    state = SimpleNamespace(queries=[], vector=[1., 0.], error=None)
    class Embedder:
        async def embed_query(self, query):
            state.queries.append(query)
            if state.error: raise state.error
            return state.vector
    service = NoteSearch(sessions, lambda: Embedder())
    def add(id, *, owner="alice", context="general", body="Private market research", indexed=True, vector=None, effective=None):
        with sessions() as db:
            note = NoteORM(id=id, user_id=owner, context=context, body=body, title=id,
                created_at=datetime(2026, 1, 1), updated_at=datetime(2026, 1, 1), effective_at=effective)
            db.add(note); db.commit(); db.refresh(note)
            if indexed:
                rows = note_chunks(note)
                for row in rows: row["vector"] = vector or [1., 0.]
                VectorStore(use_pgvector=False).upsert(db, owner, rows)
    yield SimpleNamespace(engine=engine, sessions=sessions, add=add, state=state, service=service)
    engine.dispose()


@pytest.mark.asyncio
async def test_private_context_and_owner_filters_precede_ranking_and_output(corpus):
    c = corpus
    for context in ["general", "security", "watchlist", "news"]: c.add(context, context=context)
    for context in ["holding", "transaction", "brain_memo"]: c.add("SECRET_"+context, context=context)
    c.add("SECRET_BOB", owner="bob")
    with c.sessions() as db:
        row = dict(source="journal", ref_id="secret-journal", title="SECRET_JOURNAL", chunk_text="SECRET_FINANCES", vector=[1., 0.], content_hash="not-a-note")
        VectorStore(use_pgvector=False).upsert(db, "alice", [row])
    result = await c.service.search("alice", "market context", 10)
    assert result.status == "matches" and result.index_status == "ready"
    assert {r.ref_id for r in result.citations} == {"general", "security", "watchlist", "news"}
    assert result.eligible_notes == 4 and result.fresh_chunks == 4
    assert "SECRET" not in result.model_dump_json()
    assert c.state.queries == ["market context"]  # Query only, never source text.
    assert not result.generated_answer


@pytest.mark.asyncio
async def test_recency_citations_and_chunk_limits_match_brain_contract(corpus):
    c = corpus
    c.add("older", body="Old expectation", effective=datetime(2020, 1, 1, tzinfo=timezone.utc))
    c.add("newer", body="Updated expectation "*100, effective=datetime.now(timezone.utc))
    result = await c.service.search("alice", "expectation", 1)
    citation = result.citations[0]
    assert citation.ref_id == "newer" and citation.effective_at.year >= 2026
    assert citation.effective_at.utcoffset().total_seconds() == 0
    assert citation.recorded_at.tzinfo is not None
    assert citation.content_hash and citation.chunk_index in (0, 1)
    assert len(citation.snippet) <= 281 and result.has_more


@pytest.mark.asyncio
async def test_search_executes_no_sql_writes_ddl_or_auto_index(corpus):
    c = corpus; c.add("fresh")
    statements = []
    def guard(conn, cursor, statement, params, context, many):
        statements.append(statement)
        assert statement.lstrip().upper().startswith("SELECT"), statement.split()[0]
    event.listen(c.engine, "before_cursor_execute", guard)
    result = await c.service.search("alice", "query")
    assert result.status == "matches" and statements


@pytest.mark.asyncio
async def test_empty_and_unindexed_are_distinct_and_do_not_embed(corpus):
    c = corpus; c.add("SECRET", owner="bob")
    empty = await c.service.search("alice", "query")
    assert empty.status == "no_matches" and empty.index_status == "not_applicable"
    c.add("not-indexed", indexed=False)
    missing = await c.service.search("alice", "query")
    assert missing.status == "unavailable" and missing.issues == ["index_missing"]
    assert not c.state.queries


@pytest.mark.asyncio
@pytest.mark.parametrize("field,value", [("body", "edited"), ("title", "new title"), ("tags", ["changed"]), ("effective_at", datetime(2026, 12, 1))])
async def test_changed_sources_are_withheld_until_reindexed(corpus, field, value):
    c = corpus; c.add("changed"); c.add("fresh")
    with c.sessions.begin() as db: setattr(db.get(NoteORM, "changed"), field, value)
    result = await c.service.search("alice", "query")
    assert result.status == "partial" and result.index_status == "incomplete"
    assert [r.ref_id for r in result.citations] == ["fresh"]


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["delete", "context", "owner"])
async def test_sources_rechecked_after_embedding_io(corpus, change):
    c = corpus; c.add("removed", body="SECRET_AFTER_REVOKE")
    class DuringEmbedding:
        async def embed_query(self, query):
            assert c.engine.pool.checkedout() == 0
            with c.sessions.begin() as db:
                row = db.get(NoteORM, "removed")
                if change == "delete": db.delete(row)
                elif change == "context": row.context = "holding"
                else: row.user_id = "bob"
            return [1., 0.]
    c.service.embedder_factory = DuringEmbedding
    result = await c.service.search("alice", "query")
    assert not result.citations and "SECRET" not in result.model_dump_json()


@pytest.mark.asyncio
async def test_tampered_index_body_is_not_trusted_even_with_unchanged_hash(corpus):
    c = corpus; c.add("fresh")
    with c.sessions.begin() as db: db.query(BrainChunkORM).one().chunk_text = "SECRET_TAMPER"
    result = await c.service.search("alice", "query")
    assert result.status == "unavailable" and not result.citations
    assert result.index_status == "stale" and result.issues == ["index_stale"]
    assert "SECRET" not in result.model_dump_json()


@pytest.mark.asyncio
async def test_dimension_drift_is_unavailable_not_no_matches(corpus):
    c = corpus; c.add("fresh"); c.state.vector = [1., 0., 0.]
    result = await c.service.search("alice", "query")
    assert result.status == "unavailable" and result.issues == ["embedding_dimension_mismatch"]


@pytest.mark.asyncio
async def test_embeddings_failure_timeout_cancellation_and_no_raw_errors(corpus, monkeypatch):
    c = corpus; c.add("fresh"); c.state.error = RuntimeError("SECRET_ENDPOINT")
    result = await c.service.search("alice", "query")
    assert result.issues == ["embeddings_unavailable"] and "SECRET" not in result.model_dump_json()
    class Slow:
        async def embed_query(self, query): await asyncio.sleep(10)
    c.service.embedder_factory = Slow
    monkeypatch.setattr("backend.services.brain.note_search.SEARCH_TIMEOUT_SECONDS", .02)
    assert (await c.service.search("alice", "query")).issues == ["search_timeout"]
    class Cancelled:
        async def embed_query(self, query): raise asyncio.CancelledError()
    c.service.embedder_factory = Cancelled
    with pytest.raises(asyncio.CancelledError): await c.service.search("alice", "query")


@pytest.mark.asyncio
async def test_corpus_and_query_bounds_fail_closed(corpus, monkeypatch):
    c = corpus; c.add("one"); c.add("two")
    monkeypatch.setattr("backend.services.brain.note_search.MAX_NOTES", 1)
    result = await c.service.search("alice", "query")
    assert result.issues == ["corpus_limit_exceeded"] and not c.state.queries
    for query, limit in [(" ", 1), ("x"*1001, 1), ("query", True), ("query", 11), ("\ud800", 1)]:
        with pytest.raises(ValueError): await c.service.search("alice", query, limit)


@pytest.mark.asyncio
async def test_ready_but_irrelevant_index_is_no_matches(corpus):
    corpus.add("unrelated", vector=[0., 1.])
    result = await corpus.service.search("alice", "query")
    assert result.status == "no_matches" and result.index_status == "ready"
    assert not result.citations and not result.issues


@pytest.mark.asyncio
@pytest.mark.parametrize("vector", [[], [0., 0.], [float("nan"), 0.], [True, 0.], [1e-300, 0.], [10**1000, 0.]])
async def test_invalid_query_embedding_is_not_evidence_of_absence(corpus, vector):
    corpus.add("fresh"); corpus.state.vector = vector
    result = await corpus.service.search("alice", "query")
    assert result.status == "unavailable" and result.issues == ["embeddings_unavailable"]


@pytest.mark.asyncio
async def test_vector_budget_prevents_large_corpus_materialization(corpus, monkeypatch):
    corpus.add("fresh")
    monkeypatch.setattr("backend.services.brain.note_search.MAX_VECTOR_VALUES", 1)
    result = await corpus.service.search("alice", "query")
    assert result.status == "unavailable" and result.issues == ["corpus_limit_exceeded"]
    assert not corpus.state.queries


def similarity_vector(score):
    import math
    return [score, math.sqrt(1-score*score)]


@pytest.mark.asyncio
async def test_moderate_nearest_neighbors_do_not_force_a_positive_result(corpus):
    corpus.add("candidate-a", vector=similarity_vector(.5))
    corpus.add("candidate-b", vector=similarity_vector(.4))
    result = await corpus.service.search("alice", "synthetic query")
    assert result.status == "no_matches" and result.index_status == "ready"
    assert not result.citations and not result.has_more
    assert result.selection_reason == "no_candidates_above_min_score"
    assert result.best_candidate_score == pytest.approx(.5)
    assert result.min_score == .6 and result.relevance_verification == "not_performed"
    assert not result.issues
    broader = await corpus.service.search("alice", "synthetic query", min_score=.3)
    assert broader.status == "matches" and len(broader.citations) == 2
    assert broader.min_score == .3 and broader.relevance_verification == "not_performed"


@pytest.mark.asyncio
async def test_recency_cannot_promote_below_threshold_candidates_or_inflate_has_more(corpus):
    corpus.add("older-accepted", vector=similarity_vector(.61), effective=datetime(2020,1,1))
    corpus.add("recent-rejected", vector=similarity_vector(.59), effective=datetime.now(timezone.utc))
    result = await corpus.service.search("alice", "synthetic query", limit=1)
    assert [citation.ref_id for citation in result.citations] == ["older-accepted"]
    assert not result.has_more and result.selection_reason == "candidates_above_min_score"


@pytest.mark.asyncio
async def test_relevance_rejection_does_not_hide_index_incompleteness(corpus):
    corpus.add("weak", vector=similarity_vector(.4))
    corpus.add("unindexed", indexed=False)
    result = await corpus.service.search("alice", "synthetic query")
    assert result.status == "partial" and result.index_status == "incomplete"
    assert result.selection_reason == "no_candidates_above_min_score" and not result.citations
    assert result.issues == ["index_incomplete"]


@pytest.mark.asyncio
@pytest.mark.parametrize("minimum", [-.01, 1.01, True, "0.6", float("nan"), float("inf"), 10**1000])
async def test_minimum_score_is_validated_before_embedding(corpus, minimum):
    corpus.add("fresh")
    with pytest.raises(ValueError): await corpus.service.search("alice", "query", min_score=minimum)
    assert not corpus.state.queries

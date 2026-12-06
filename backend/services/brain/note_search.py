"""Bounded owner-only Note retrieval. No synthesis, reindexing, DDL or writes."""
from __future__ import annotations

import asyncio
import logging
import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from starlette.concurrency import run_in_threadpool

from backend.models.notes import NoteORM
from backend.models.brain import BrainChunkORM
from backend.services.brain.indexer import note_chunks
from backend.services.brain.retrieval import _citations, _temporal_rerank
from backend.services.brain.vector_store import _cosine_topk
from backend.services.embeddings import get_embedding_service

ResearchQuery = Annotated[str, Field(min_length=1, max_length=1000)]
MinimumScore = Annotated[float, Field(ge=0, le=1, strict=True, allow_inf_nan=False)]
DEFAULT_MIN_SCORE = 0.6
NOTE_SEARCH_CONTEXTS = ("general", "security", "watchlist", "news")
MAX_NOTES = 1000
MAX_CHUNKS = 5000
MAX_SOURCE_CHARS = 2_000_000
MAX_DIM = 4096
MAX_VECTOR_VALUES = 2_000_000
SEARCH_TIMEOUT_SECONDS = 20
logger = logging.getLogger(__name__)


class NoteCitation(BaseModel):
    n: int = Field(ge=1, le=10)
    source: Literal["note"]
    title: str = Field(max_length=400)
    symbol: str | None = Field(default=None, max_length=64)
    snippet: str = Field(max_length=281)
    score: float = Field(allow_inf_nan=False)
    effective_at: datetime | None = None
    recorded_at: datetime | None = None
    updated_at: datetime | None = None
    route: str | None = Field(default=None, max_length=256)
    ref_id: str = Field(max_length=36)
    chunk_index: int = Field(ge=0)
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")

    @field_validator("effective_at", "recorded_at", "updated_at")
    @classmethod
    def utc_timestamp(cls, value):
        # Match Brain's legacy-naive-is-UTC interpretation without ambiguity
        # in the new typed interface; source/content identities stay unchanged.
        if value is None:
            return None
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


class NoteSearchResult(BaseModel):
    status: Literal["matches", "no_matches", "partial", "unavailable"]
    query: str = Field(max_length=1000)
    checked_at: datetime
    sources: list[Literal["note"]] = Field(default_factory=lambda: ["note"], max_length=1)
    contexts: list[Literal["general", "security", "watchlist", "news"]] = Field(default_factory=lambda: list(NOTE_SEARCH_CONTEXTS), max_length=4)
    index_status: Literal["ready", "incomplete", "missing", "stale", "not_applicable", "unavailable"] = "unavailable"
    eligible_notes: int = 0
    expected_chunks: int = 0
    fresh_chunks: int = 0
    embedding_compatibility: Literal["dimension_only_model_identity_unverified"] = "dimension_only_model_identity_unverified"
    generated_answer: Literal[False] = False
    min_score: float = Field(default=DEFAULT_MIN_SCORE, ge=0, le=1, allow_inf_nan=False)
    best_candidate_score: float | None = Field(default=None, allow_inf_nan=False)
    selection_reason: Literal["not_evaluated", "no_eligible_source_text", "no_candidates_above_min_score", "candidates_above_min_score"] = "not_evaluated"
    relevance_verification: Literal["not_performed"] = "not_performed"
    citations: list[NoteCitation] = Field(default_factory=list, max_length=10)
    has_more: bool = False
    issues: list[str] = Field(default_factory=list, max_length=5)


@dataclass
class _Corpus:
    rows: list[BrainChunkORM]
    notes: int
    expected: int
    issue: str | None = None


class _Unavailable(Exception):
    pass


def _valid_vector(vector, dim=None):
    try:
        return (isinstance(vector, list) and 1 <= len(vector) <= MAX_DIM
            and (dim is None or len(vector) == dim)
            and all(type(v) in (float, int) and math.isfinite(v) and abs(v) <= 1e10 for v in vector)
            and any(abs(v) >= 1e-15 for v in vector))
    except (ValueError, TypeError, OverflowError):
        return False


class NoteSearch:
    def __init__(self, sessions, embedder_factory=None):
        self.sessions = sessions
        self.embedder_factory = embedder_factory or get_embedding_service

    def _load(self, owner_id):
        with self.sessions() as db:
            notes = list(db.scalars(select(NoteORM).where(NoteORM.user_id == owner_id,
                NoteORM.context.in_(NOTE_SEARCH_CONTEXTS)).order_by(NoteORM.id).limit(MAX_NOTES + 1)))
            if len(notes) > MAX_NOTES:
                raise _Unavailable("corpus_limit_exceeded")
            expected = {}
            total_chars = 0
            for note in notes:
                tags = note.tags or []
                if (len(note.body or "") > 20000 or len(note.title or "") > 256 or len(note.symbol or "") > 64
                        or not isinstance(tags, list) or len(tags) > 100
                        or any(not isinstance(t, str) or len(t) > 64 for t in tags)):
                    raise _Unavailable("source_limit_exceeded")
                total_chars += len(note.body or "") + len(note.title or "") + sum(map(len, tags))
                if total_chars > MAX_SOURCE_CHARS:
                    raise _Unavailable("corpus_limit_exceeded")
                for chunk in note_chunks(note):
                    expected[chunk["ref_id"]] = chunk
                if len(expected) > MAX_CHUNKS:
                    raise _Unavailable("corpus_limit_exceeded")
            if not expected:
                return _Corpus([], len(notes), 0)
            owned_chunks = (BrainChunkORM.user_id == owner_id, BrainChunkORM.source == "note",
                BrainChunkORM.ref_id.in_(list(expected)))
            # Bound normal index-vector materialization before loading JSON arrays.
            dimensions = db.scalar(select(func.sum(BrainChunkORM.dim)).where(*owned_chunks)) or 0
            if dimensions > MAX_VECTOR_VALUES:
                raise _Unavailable("corpus_limit_exceeded")
            rows = db.scalars(select(BrainChunkORM).where(*owned_chunks))
            fresh = []
            seen = 0
            for row in rows:
                seen += 1
                current = expected[row.ref_id]
                # Hash alone is insufficient if an index row's body/meta was altered.
                if (all(getattr(row, field) == current[field] for field in
                        ("content_hash", "chunk_text", "meta_json", "title", "symbol"))
                        and _valid_vector(row.vector_json) and row.dim == len(row.vector_json)):
                    db.expunge(row)
                    fresh.append(row)
            issue = None
            if not seen:
                issue = "index_missing"
            elif not fresh:
                issue = "index_stale"
            elif len(fresh) < len(expected):
                issue = "index_incomplete"
            return _Corpus(fresh, len(notes), len(expected), issue)

    async def search(self, owner_id: str, query: str, limit: int = 6, min_score: float = DEFAULT_MIN_SCORE) -> NoteSearchResult:
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 1000 or type(limit) is not int or not 1 <= limit <= 10:
            raise ValueError("Use a nonblank query up to 1000 characters and limit from 1 to 10")
        query = query.strip()
        if type(min_score) not in (int, float) or not 0 <= min_score <= 1 or not math.isfinite(min_score):
            raise ValueError("Use a finite minimum similarity from 0 to 1")
        try:
            query.encode("utf-8")
        except UnicodeError:
            raise ValueError("Use valid query text") from None
        result = NoteSearchResult(status="unavailable", query=query, min_score=min_score, checked_at=datetime.now(timezone.utc))
        try:
            async with asyncio.timeout(SEARCH_TIMEOUT_SECONDS):
                corpus = await run_in_threadpool(self._load, owner_id)
                if not corpus.rows:
                    return self._empty(result, corpus)
                # Sessions are closed before the configured embedder sees the query.
                # This never asks it to embed/reindex source text or generate an answer.
                try:
                    vector = await self.embedder_factory().embed_query(query)
                except Exception:
                    return result.model_copy(update={"issues": ["embeddings_unavailable"]})
                if not _valid_vector(vector):
                    return result.model_copy(update={"issues": ["embeddings_unavailable"]})
                # Re-read after IO: deleted, edited or newly restricted sources must
                # not escape from the earlier snapshot while embeddings were pending.
                corpus = await run_in_threadpool(self._load, owner_id)
                return await run_in_threadpool(self._rank, result, corpus, vector, limit)
        except TimeoutError:
            return result.model_copy(update={"issues": ["search_timeout"]})
        except _Unavailable as exc:
            return result.model_copy(update={"issues": [str(exc)]})
        except Exception as exc:
            # Never log query text, database/provider errors or private bodies.
            logger.warning("MCP note research unavailable (%s)", type(exc).__name__)
            return result.model_copy(update={"issues": ["search_unavailable"]})

    @staticmethod
    def _empty(result, corpus):
        index_status = "not_applicable"
        if corpus.expected:
            index_status = "stale" if corpus.issue == "index_stale" else "missing"
        return result.model_copy(update={"status": "unavailable" if corpus.expected else "no_matches",
            "index_status": index_status,
            "selection_reason": "not_evaluated" if corpus.expected else "no_eligible_source_text",
            "eligible_notes": corpus.notes, "expected_chunks": corpus.expected,
            "issues": [corpus.issue or "index_missing"] if corpus.expected else []})

    @staticmethod
    def _rank(result, corpus, vector, limit):
        if not corpus.rows:
            return NoteSearch._empty(result, corpus)
        eligible = [r for r in corpus.rows if len(r.vector_json) == len(vector)]
        incomplete = len(eligible) != corpus.expected
        if not eligible:
            return result.model_copy(update={"index_status": "incomplete", "eligible_notes": corpus.notes,
                "expected_chunks": corpus.expected, "issues": ["embedding_dimension_mismatch"]})
        candidates = _cosine_topk(vector, eligible, max(limit * 4, 20))
        best_score = max((m.score for m in candidates), default=None)
        # Absolute selection precedes recency. A temporal bonus must not rescue
        # weak candidates; scores are model-dependent similarities, not confidence.
        candidates = [m for m in candidates if m.score >= result.min_score]
        ranked = _temporal_rerank(candidates, k=limit + 1)
        citations = [NoteCitation.model_validate(c) for c in _citations(ranked[:limit])]
        status = "matches" if citations else "no_matches"
        if incomplete:
            status = "partial"
        return result.model_copy(update={"status": status,
            "checked_at": datetime.now(timezone.utc), "index_status": "incomplete" if incomplete else "ready",
            "eligible_notes": corpus.notes, "expected_chunks": corpus.expected, "fresh_chunks": len(eligible),
            "citations": citations, "has_more": len(ranked) > limit,
            "best_candidate_score": best_score,
            "selection_reason": "candidates_above_min_score" if citations else "no_candidates_above_min_score",
            "issues": ["index_incomplete"] if incomplete else []})

"""Shared pure retrieval ranking and citation projection; no synthesis or IO."""
from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session
from backend.services.brain.vector_store import VectorMatch, VectorStore

_TEMPORAL_CANDIDATE_MULTIPLIER = 4
_TEMPORAL_MIN_CANDIDATES = 20
_TEMPORAL_RELEVANCE_WINDOW = 0.18
_TEMPORAL_RECENCY_WEIGHT = 0.12
_TEMPORAL_HALF_LIFE_DAYS = 120.0


def _parse_timestamp(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        parsed = value
    elif value:
        try:
            parsed = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _effective_at(match: VectorMatch) -> datetime | None:
    meta = getattr(match.chunk, "meta_json", None) or {}
    for key in ("effective_at", "updated_at", "recorded_at"):
        parsed = _parse_timestamp(meta.get(key))
        if parsed is not None:
            return parsed
    return None


def _temporal_rerank(
    matches: list[VectorMatch],
    *,
    k: int,
    now: datetime | None = None,
) -> list[VectorMatch]:
    """Blend semantic relevance with bounded recency inside a relevant pool.

    Semantic search remains the gate: only candidates close to the best semantic
    match receive a recency bonus. The bounded signal is strong enough to keep a
    slightly less similar current correction beside an older note, but cannot
    promote an unrelated new note over clearly relevant evidence.
    """
    if not matches or k <= 0:
        return []
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    else:
        current = current.astimezone(timezone.utc)

    best_semantic = max(match.score for match in matches)
    semantic_floor = max(0.2, best_semantic - _TEMPORAL_RELEVANCE_WINDOW)

    def rank_score(match: VectorMatch) -> float:
        if match.score < semantic_floor:
            return match.score
        effective_at = _effective_at(match)
        if effective_at is None:
            return match.score
        age_days = max(0.0, (current - effective_at).total_seconds() / 86_400.0)
        recency = math.pow(0.5, age_days / _TEMPORAL_HALF_LIFE_DAYS)
        return match.score + (_TEMPORAL_RECENCY_WEIGHT * recency)

    reranked = sorted(
        matches,
        key=lambda match: (rank_score(match), match.score),
        reverse=True,
    )
    return reranked[:k]


def rank_brain_candidates(
    store: VectorStore,
    db: Session,
    user_id: str,
    query_vector: list[float],
    *,
    k: int,
    sources: list[str] | None = None,
    now: datetime | None = None,
) -> list[VectorMatch]:
    """Use the same candidate window and temporal ranking for answers and evals."""
    candidate_k = max(k * _TEMPORAL_CANDIDATE_MULTIPLIER, _TEMPORAL_MIN_CANDIDATES)
    candidates = store.search(db, user_id, query_vector, k=candidate_k, sources=sources)
    return _temporal_rerank(candidates, k=k, now=now)


def _citations(matches: list[VectorMatch]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for i, m in enumerate(matches, start=1):
        meta = getattr(m.chunk, "meta_json", None) or {}
        snippet = m.chunk.chunk_text
        out.append(
            {
                "n": i,
                "source": m.chunk.source,
                "title": m.chunk.title,
                "symbol": m.chunk.symbol,
                "snippet": snippet[:280] + ("…" if len(snippet) > 280 else ""),
                "score": round(m.score, 4),
                "effective_at": meta.get("effective_at"),
                "recorded_at": meta.get("recorded_at"),
                "updated_at": meta.get("updated_at"),
                "route": meta.get("route"),
                # Chunk rows use an internal deterministic key. Citations keep the
                # original record ID so existing deep links/API consumers remain
                # stable across the v1.3 reindex.
                "ref_id": str(meta.get("source_ref_id", m.chunk.ref_id)),
                "chunk_index": meta.get("chunk_index"),
                "content_hash": m.chunk.content_hash or None,
            }
        )
    return out

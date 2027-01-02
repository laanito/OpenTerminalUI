"""Private retained transition evidence. No enrollment, authority or source writes.

Caller owns locks, a clean flushed session, any common receipt and transaction.
Recovery verifies retained evidence only. It never certifies live eligibility.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func, select

from backend.models import PortfolioOperationEffect as Effect, PortfolioReconciliation as Manifest
from backend.services import portfolio_counterfactual as planner, portfolio_operation_effects as effects
from backend.services.agent_mutations import _operation_id, _request_hash
from backend.services.portfolio_dependency_plan import (
    MAX_SUFFIX_BYTES, MAX_SUFFIX_CHARACTERS, MAX_SUFFIX_HOLDINGS, MAX_SUFFIX_OPERATIONS,
)

VERSION = 1
MAX_BYTES = 1048576
# Canonical request namespace only. No mutation policy or callable tool.
TOOL = "portfolio_reconciliation_commit"


class EvidenceUnavailable(ValueError):
    def __init__(self):
        super().__init__("reconciliation_evidence_unavailable")


def _require(condition):
    if not condition:
        raise EvidenceUnavailable()


def _uuid(value):
    _require(isinstance(value, str) and len(value) == 36)
    try:
        _require(str(UUID(value)) == value)
    except ValueError:
        raise EvidenceUnavailable() from None
    return value


class ReviewedRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")
    operation_id: str
    portfolio_id: str
    transaction_id: str
    review_version: int = Field(ge=1, le=1)
    review_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    confirmed: bool
    change: planner.ProposedChange

    @model_validator(mode="after")
    def validate_request(self):
        _operation_id(self.operation_id)
        _uuid(self.portfolio_id)
        _uuid(self.transaction_id)
        _require(self.confirmed)
        return self


@dataclass(frozen=True)
class PrefixBridge:
    v1_fingerprint: str
    v2_fingerprint: str
    holdings_count: int
    transactions_count: int
    old_profile: None = None
    new_profile: int = 2


def _check_source(owner, pid, source, version):
    _require(type(source.version) is int and source.version == version)
    _require(len(source.holdings) <= effects.MAX_HOLDINGS and len(source.transactions) <= effects.MAX_TRANSACTIONS)
    _require(source.fingerprint == effects.fingerprint_source(
        owner, pid, source.holdings, source.transactions, version=version))


def prove_bridge(owner, pid, legacy, recorded):
    """Compare both complete prefix encodings, including IDs, nulls and private fields."""
    _check_source(owner, pid, legacy, 1)
    _check_source(owner, pid, recorded, 2)
    for old, new in ((legacy.holdings, recorded.holdings), (legacy.transactions, recorded.transactions)):
        expected = {key: dict(row, original_id=None, original_created_at=None) for key, row in old.items()}
        _require(effects._encoded(expected, MAX_BYTES) == effects._encoded(new, MAX_BYTES))
    return PrefixBridge(legacy.fingerprint, recorded.fingerprint, len(legacy.holdings), len(legacy.transactions))


def _digest(value):
    return hashlib.sha256(effects._encoded(value, MAX_BYTES).encode()).hexdigest()


def _load_chain(db, owner, pid, ids, version):
    _require(isinstance(ids, list) and 1 <= len(ids) <= MAX_SUFFIX_OPERATIONS)
    _require(len({_uuid(tid) for tid in ids}) == len(ids))
    sizes = db.execute(select(Effect.transaction_id, func.length(Effect.payload_json)).where(
        Effect.user_id == owner, Effect.portfolio_id == pid, Effect.version == version,
        Effect.status == "captured", Effect.transaction_id.in_(ids))).all()
    _require(len(sizes) == len(ids) and all(size and size > 0 for _, size in sizes))
    _require(sum(size for _, size in sizes) <= MAX_SUFFIX_CHARACTERS)
    chain, total = [], 0
    for tid in ids:
        capture = effects.load_effect(db, owner, pid, tid, version=version)
        _require(capture and capture["status"] == "captured")
        total += len(effects._encoded(capture["payload"], effects.MAX_EFFECT_BYTES).encode())
        _require(total <= MAX_SUFFIX_BYTES)
        chain.append(capture)
    return chain


def _chain_proof(owner, pid, chain, bridge, version, prefix=None):
    """With a full prefix, independently verify each persisted post-state."""
    header = dict(fingerprint=bridge.v1_fingerprint if version == 1 else bridge.v2_fingerprint,
                  holdings_count=bridge.holdings_count, transactions_count=bridge.transactions_count)
    if prefix is not None:
        lots, txs = dict(prefix.holdings), dict(prefix.transactions)
    hashes, latest, created = [], {}, set()
    for capture in chain:
        body = capture["payload"]
        _require(body["before_source"] == header)
        count = header["holdings_count"]
        for item in body["holdings"]:
            hid, before, after = item["holding_id"], item["before"], item["after"]
            _require(before != after and (hid not in latest or latest[hid] == before))
            if before is None:
                _require(hid not in latest)
                created.add(hid)
            latest[hid] = after
            count += int(before is None) - int(after is None)
            if prefix is not None:
                _require(lots.get(hid) == before)
                if after is None:
                    del lots[hid]
                else:
                    lots[hid] = after
        header = body["after_source"]
        _require(header["holdings_count"] == count)
        if prefix is not None:
            tid = capture["transaction_id"]
            _require(tid not in txs)
            txs[tid] = body["transaction"]
            planner._check_order(lots, txs)
            _require(effects.fingerprint_source(owner, pid, lots, txs, version=version) == header["fingerprint"])
        hashes.append(_digest(dict(capture, recorded_at=capture["recorded_at"].isoformat())))
    return dict(version=version, ids=[c["transaction_id"] for c in chain], hashes=hashes,
                final=header), latest, created


def _dispositions(request, old, new, old_lots, new_lots, old_created, new_created):
    void = request.change.replacement is None
    _require(len(old) >= 2 and len(new) == len(old) - int(void))
    _require(old[0]["transaction_id"] == request.transaction_id)
    _require(not {c["transaction_id"] for c in old}.intersection(c["transaction_id"] for c in new))
    _require(not old_created.intersection(new_lots) and not new_created.intersection(old_lots))
    transactions, successors = [], {}
    for index, capture in enumerate(old):
        original = capture["payload"]
        source = original["transaction"]
        action = "replay" if index else ("void" if void else "amend")
        target = None
        if action != "void":
            following = new[index - int(void)]["payload"]
            target = following["transaction"]
            _require((target["original_id"], target["original_created_at"]) == (source["id"], source["created_at"]))
            expected = request.change.replacement if action == "amend" else planner._inputs(source)
            _require(all(target[key] == source[key] for key in ("type", "symbol", "lot_id")))
            values = expected.model_dump(mode="json")
            opening = values.pop("opening")
            _require(all(target[key] == value for key, value in values.items()))
            metadata = target["operation_data"]
            _require(metadata == {"opening": opening} or (opening is None and metadata is None))
            origins = [c["after"] for c in original["holdings"] if c["before"] is None]
            fresh = [c["after"] for c in following["holdings"] if c["before"] is None]
            _require(len(origins) == len(fresh) <= 1)
            if fresh:
                a, b = origins[0], fresh[0]
                _require((b["original_id"], b["original_created_at"]) == (a["id"], a["created_at"]))
                successors[a["id"]] = b["id"]
        transactions.append(dict(original_id=source["id"], disposition=action,
                                 successor_id=target["id"] if target else None))
    holdings = []
    references = old_lots.keys() | (new_lots.keys() - new_created)
    _require(len(references) <= MAX_SUFFIX_HOLDINGS)
    for hid in sorted(references):
        successor = successors.get(hid) if hid in old_created else hid
        if successor is None:
            disposition = "retired"
        elif successor in new_lots and new_lots[successor] is None:
            disposition = "exhausted"
        elif hid in old_created:
            disposition = "replaced"
        elif hid in old_lots and old_lots[hid] is None:
            disposition = "restored"
        else:
            disposition = "retained"
        holdings.append(dict(original_id=hid, successor_id=successor, disposition=disposition))
    return dict(transactions=transactions, holdings=holdings)


def _verify_replay(prefix, old, new, request):
    """Match both histories to the planner in the original identity space."""
    for projected in (False, True):
        lots = dict(prefix.holdings)
        planner._check_order(lots, prefix.transactions)
        _require(all(row["shares"] is not None and row["shares"] > 0 for row in lots.values()))
        remap = {}
        for index, capture in enumerate(old):
            original = capture["payload"]
            operation = planner._inputs(original["transaction"])
            if projected and index == 0:
                if request.change.replacement is None:
                    continue
                _require(operation != request.change.replacement)
                operation = request.change.replacement
            body = new[index - int(request.change.replacement is None)]["payload"] if projected else original
            before = dict(lots)
            allocations = planner._reduce(lots, operation, original)
            changes = {}
            for item in body["holdings"]:
                row = item["after"] or item["before"]
                hid = row.get("original_id") or row["id"]
                if projected and item["before"] is None:
                    remap[row["id"]] = hid
                _require(hid == remap.get(row["id"], row["id"]) and hid not in changes)
                after = item["after"]
                if projected and after is not None:
                    after = dict(after)
                    after["id"] = after.pop("original_id") or after["id"]
                    after["created_at"] = after.pop("original_created_at") or after["created_at"]
                changes[hid] = after
            expected = {key: lots.get(key) for key in before.keys() | lots.keys() if before.get(key) != lots.get(key)}
            _require(changes == expected)
            _require([asdict(a) for a in allocations] == [
                dict(holding_id=remap.get(a["holding_id"], a["holding_id"]), quantity=a["quantity"])
                for a in body["sale_allocations"]])


def manifest_id(owner, operation_id):
    return str(uuid5(NAMESPACE_URL, f"otui:portfolio-reconciliation:v1:{_uuid(owner)}:{_operation_id(operation_id)}"))


def _build(db, owner, request, *, actor_client_id, actor_grant_id, recorded_at, before_revision,
           after_revision, bridge, original_ids, successor_ids, prefixes=None):
    pid = request.portfolio_id
    identity = manifest_id(owner, request.operation_id)
    _require(isinstance(actor_client_id, str) and actor_client_id.strip() and len(actor_client_id) <= 128)
    _uuid(actor_grant_id)
    _require(all(type(n) is int and 0 < n < 2**63 for n in (recorded_at, before_revision, after_revision)))
    _require(after_revision == before_revision + 1)
    _require(bridge.old_profile is None and type(bridge.new_profile) is int and bridge.new_profile == 2)
    _require(type(bridge.holdings_count) is int and type(bridge.transactions_count) is int)
    request_hash, reviewed = _request_hash(identity, request.model_dump(mode="json"), tool=TOOL)
    old = _load_chain(db, owner, pid, original_ids, 1)
    new = _load_chain(db, owner, pid, successor_ids, 2)
    first, second = prefixes or (None, None)
    prior, old_lots, old_created = _chain_proof(owner, pid, old, bridge, 1, first)
    following, new_lots, new_created = _chain_proof(owner, pid, new, bridge, 2, second)
    outcome = _dispositions(request, old, new, old_lots, new_lots, old_created, new_created)
    if prefixes:
        _verify_replay(first, old, new, request)
    payload = dict(request=reviewed, bridge=asdict(bridge), original=prior, successor=following,
                   before_revision=before_revision, after_revision=after_revision, outcome=outcome)
    headers = dict(id=identity, user_id=owner, portfolio_id=pid, operation_id=request.operation_id,
                   actor_client_id=actor_client_id, actor_grant_id=actor_grant_id, recorded_at=recorded_at,
                   version=VERSION, request_hash=request_hash)
    return dict(**headers, payload_json=effects._encoded(payload, MAX_BYTES),
                content_hash=_digest(dict(headers=headers, payload=payload)))


def stage_manifest(db, owner, request, *, legacy_prefix, recorded_prefix, original_ids, successor_ids,
                   initial_fingerprint, final_fingerprint, before_revision, after_revision,
                   actor_client_id, actor_grant_id, recorded_at):
    """Insert only private evidence for already flushed captures. Never commit."""
    _require(not (db.new or db.dirty or db.deleted))
    request = ReviewedRequest.model_validate(request)
    bridge = prove_bridge(owner, request.portfolio_id, legacy_prefix, recorded_prefix)
    values = _build(db, owner, request, actor_client_id=actor_client_id, actor_grant_id=actor_grant_id,
                    recorded_at=recorded_at, before_revision=before_revision, after_revision=after_revision,
                    bridge=bridge, original_ids=original_ids, successor_ids=successor_ids,
                    prefixes=(legacy_prefix, recorded_prefix))
    payload = json.loads(values["payload_json"])
    _require(payload["original"]["final"]["fingerprint"] == initial_fingerprint)
    _require(payload["successor"]["final"]["fingerprint"] == final_fingerprint)
    db.add(Manifest(**values))
    db.flush()
    return values["id"]


def recover_manifest(db, owner, portfolio_id, operation_id):
    """Private original outcome only. This is neither delivery nor receipt authorization."""
    _require(not (db.new or db.dirty or db.deleted))
    where = (Manifest.user_id == owner, Manifest.portfolio_id == portfolio_id,
             Manifest.operation_id == _operation_id(operation_id))
    columns = [func.substr(c, 1, c.type.length + 1).label(c.name) if getattr(c.type, "length", None)
               else c for c in Manifest.__table__.columns if c.name != "payload_json"]
    header = db.execute(select(*columns, func.length(Manifest.payload_json).label("size")).where(*where)).mappings().one_or_none()
    if header is None:
        return None
    row = dict(header)
    size = row.pop("size")
    _require(type(size) is int and 0 < size <= MAX_BYTES and row["version"] == VERSION)
    body = db.scalar(select(func.substr(Manifest.payload_json, 1, MAX_BYTES + 1)).where(*where))
    try:
        _require(isinstance(body, str) and len(body) == size and len(body.encode()) <= MAX_BYTES)
        payload = json.loads(body)
        _require(effects._encoded(payload, MAX_BYTES) == body)
        headers = {key: value for key, value in row.items() if key != "content_hash"}
        _require(_digest(dict(headers=headers, payload=payload)) == row["content_hash"])
        request = ReviewedRequest.model_validate(payload["request"])
        _require(request.operation_id == operation_id and request.portfolio_id == portfolio_id)
        expected = _build(db, owner, request, actor_client_id=row["actor_client_id"],
                          actor_grant_id=row["actor_grant_id"], recorded_at=row["recorded_at"],
                          before_revision=payload["before_revision"], after_revision=payload["after_revision"],
                          bridge=PrefixBridge(**payload["bridge"]), original_ids=payload["original"]["ids"],
                          successor_ids=payload["successor"]["ids"])
        _require(expected == dict(row, payload_json=body))
    except (ValueError, KeyError, TypeError, RecursionError, OverflowError, AttributeError):
        raise EvidenceUnavailable() from None
    return dict(manifest_id=row["id"], portfolio_id=portfolio_id, operation_id=operation_id,
                version=VERSION, recorded_at=row["recorded_at"], **payload["outcome"])

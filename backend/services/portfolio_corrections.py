"""Internal exact frontier corrections. Trusted callers own authority and commit.

No public tools/routes/scopes, provider calls, independent execution verification,
or dependent-history replay. Outcomes are flushed audit, not committed receipts.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
import hashlib
import json
import re
from typing import Literal
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import String, Text, and_, delete, func, insert, or_, select

from backend.models import (PortfolioORM as Account, PortfolioHoldingORM as Holding,
    PortfolioTransactionORM as Transaction, PortfolioCashRecovery as Recovery,
    PortfolioCorrection as Correction, BrainChunkORM as Chunk)
from backend.services import portfolio_operation_effects as effects, portfolio_ordering as ordering
from backend.services.portfolio_accounts import PortfolioAccountError, lock_account_owner
from backend.services.portfolio_cash_recovery import _operation_id
from backend.services.portfolio_operations import (PortfolioOpeningData,
    PortfolioTransactionCreateRequest, record_operation, _record_operation)

VERSION = 1
MAX_OUTCOME_BYTES = 32768


class CorrectionError(PortfolioAccountError):
    def __init__(self, status, code):
        self.code = code
        super().__init__(status, code)


class ReplacementOpening(PortfolioOpeningData):
    model_config = ConfigDict(extra="forbid", revalidate_instances="always")
    basis_status: Literal["known", "unknown"]
    acquisition_date: date | None
    contribution_value: float | None = Field(ge=0, allow_inf_nan=False, strict=True)
    contribution_currency: str | None

    @field_validator("acquisition_date", mode="before")
    @classmethod
    def calendar_label(cls, value):
        if value is None or (isinstance(value, date) and not isinstance(value, datetime)):
            return value
        if not isinstance(value, str) or re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) is None:
            raise ValueError("Explicit acquisition calendar date required, not a timestamp")
        return value

    @field_validator("contribution_currency", mode="before")
    @classmethod
    def recorded_contribution_unit(cls, value):
        if value is not None and (not isinstance(value, str) or re.fullmatch(r"[A-Z]{3}", value) is None):
            raise ValueError("Explicit recorded contribution unit required")
        return value


class ReplacementOperation(BaseModel):
    """Complete replacement in recorded native units; no client operation identity."""
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False, revalidate_instances="always")
    type: Literal["buy", "sell", "deposit", "withdrawal", "dividend", "opening"]
    symbol: str = Field(max_length=64)
    shares: float = Field(ge=0)
    price: float | None = Field(ge=0)
    currency: str | None = Field(min_length=3, max_length=3)
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    fees: float = Field(ge=0)
    fees_currency: str | None = Field(min_length=3, max_length=3)
    lot_id: str = Field(max_length=64)
    notes: str = Field(max_length=10000)
    opening: ReplacementOpening | None

    @field_validator("currency", "fees_currency")
    @classmethod
    def explicit_unit(cls, value):
        if value is not None and (not value.isascii() or not value.isalpha() or value != value.upper()):
            raise ValueError("Use an explicit recorded uppercase unit, not an inferred conversion")
        return value

    @model_validator(mode="after")
    def validate_shared_rules(self):
        if self.type in {"deposit", "withdrawal", "dividend"} and (self.shares != 0 or self.lot_id):
            raise ValueError("Cash events require zero asset quantity and no lot")
        self.domain(str(UUID(int=1)))  # Validation only, never a source identity.
        return self

    def domain(self, identity):
        return PortfolioTransactionCreateRequest(**self.model_dump(mode="json"), operation_id=identity)


class _CorrectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")
    effect_version: int
    source_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    intent: Literal["void_recorded_mistake", "amend_recorded_mistake"]
    reason: str = Field(min_length=1, max_length=2000)
    replacement: ReplacementOperation | None

    @field_validator("effect_version", mode="before")
    @classmethod
    def exact_version(cls, value):
        if type(value) is not int:
            raise ValueError("Explicit supported effect version required")
        return value

    @field_validator("reason")
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError("Nonblank reviewed correction reason required")
        return value

    @model_validator(mode="after")
    def matching_intent(self):
        if (self.intent == "amend_recorded_mistake") != (self.replacement is not None):
            raise ValueError("Amend requires a complete replacement; void must not include one")
        return self


class CorrectionRequest(_CorrectionRequest):
    effect_version: Literal[1]


class RecordedCorrectionRequest(_CorrectionRequest):
    """Private v2 request. Public correction tools continue validating v1 only."""
    effect_version: Literal[2]


def correction_manifest_id(owner, operation_id):
    return str(uuid5(NAMESPACE_URL, f"otui:portfolio-correction:v1:{owner}:{operation_id}"))


def _bounded_row(db, model, where, *, text_limit=20000):
    columns = [func.substr(c, 1, (getattr(c.type, "length", None) or text_limit) + 1).label(c.name)
        if isinstance(c.type, (String, Text))
        else c for c in model.__table__.columns]
    row = db.execute(select(*columns).where(*where).with_for_update()).mappings().first()
    if row is None:
        return None
    result = dict(row)
    for c in model.__table__.columns:
        if isinstance(result[c.name], str) and len(result[c.name]) > (getattr(c.type, "length", None) or text_limit):
            raise CorrectionError(409, "account_source_unavailable")
    return result


def _settings(db, owner, pid):
    source = _bounded_row(db, Account, [Account.id == pid, Account.user_id == owner])
    if source is None:
        raise CorrectionError(404, "correction_target_not_found")
    identity = source["opening_cash_recovery_id"]
    recovery = _bounded_row(db, Recovery, [Recovery.id == identity, Recovery.user_id == owner,
        Recovery.portfolio_id == pid]) if identity else None
    if identity and recovery is None:
        raise CorrectionError(409, "account_source_unavailable")
    # Full bounded account/evidence content, not merely the SETTINGS revision.
    values = [source, recovery]
    for row in values:
        if row:
            for key, value in row.items():
                if isinstance(value, (date, datetime)):
                    row[key] = value.isoformat()
    try:
        return effects._encoded(values, 131072)
    except effects.CaptureUnavailable:
        raise CorrectionError(409, "account_source_unavailable") from None


def _verify_recorded_sale(body, holdings, current):
    """The native fingerprints do not cover the separate allocation list."""
    tx = body["transaction"]
    if tx["type"] != "sell":
        return
    eligible = [row for row in holdings.values() if row["symbol"] == tx["symbol"]
                and (not tx["lot_id"] or tx["lot_id"] == row["lot_id"])]
    try:
        expected = ordering.recorded_sale_allocations(eligible, tx["shares"])
    except ValueError:
        raise CorrectionError(409, "effect_invalid") from None
    projected = dict(holdings)
    for allocation in expected:
        hid = allocation["holding_id"]
        left = holdings[hid]["shares"] - allocation["quantity"]
        if left <= 1e-9:
            projected.pop(hid)
        else:
            projected[hid] = dict(holdings[hid], shares=left)
    if expected != body["sale_allocations"] or projected != current:
        raise CorrectionError(409, "effect_invalid")


def _plan(db, owner, pid, tid, *, version=VERSION):
    """Read exact owned target, complete capture and live frontier under locks."""
    # Identity headers only: no foreign transaction body or unbounded ORM source.
    if db.scalar(select(Account.id).where(Account.id == pid, Account.user_id == owner).with_for_update()) is None:
        raise CorrectionError(404, "correction_target_not_found")
    if db.scalar(select(Transaction.id).where(Transaction.id == tid, Transaction.portfolio_id == pid).with_for_update()) is None:
        raise CorrectionError(404, "correction_target_not_found")
    settings = _settings(db, owner, pid)
    try:
        capture = effects.load_effect(db, owner, pid, tid, version=version)
    except effects.CaptureUnavailable:
        raise CorrectionError(409, "effect_invalid") from None
    if capture is None:
        raise CorrectionError(409, "effect_missing")
    if capture["status"] != "captured":
        raise CorrectionError(409, capture["status"])
    try:
        current = effects.snapshot_source(db, owner, pid, version=version)
        if current.fingerprint != capture["after_fingerprint"]:
            raise CorrectionError(409, "source_changed_or_dependent_history")
        body = capture["payload"]
        if (body["transaction"] != current.transactions.get(tid)
                or body["after_source"] != effects._source_header(current)
                or body["before_source"]["transactions_count"] != len(current.transactions) - 1):
            raise CorrectionError(409, "effect_invalid")
        holdings, transactions = dict(current.holdings), dict(current.transactions)
        transactions.pop(tid)
        restore_ids, remove_ids = [], []
        for change in body["holdings"]:
            hid = change["holding_id"]
            if (change["after"] != holdings.get(hid)
                    or (version == effects.RECORDED_VERSION and change["before"] == change["after"])):
                raise CorrectionError(409, "effect_invalid")
            if change["before"] is None:
                holdings.pop(hid)
                remove_ids.append(hid)
            else:
                holdings[hid] = change["before"]
                restore_ids.append(hid)
        if (len(holdings) != body["before_source"]["holdings_count"]
                or effects.fingerprint_source(owner, pid, holdings, transactions, version=version) != capture["before_fingerprint"]):
            raise CorrectionError(409, "effect_invalid")
        if version == effects.RECORDED_VERSION:
            _verify_recorded_sale(body, holdings, current.holdings)
    except effects.CaptureUnavailable as error:
        raise CorrectionError(409, error.status) from None
    resurrect = set(restore_ids) - set(current.holdings)
    if resurrect and db.scalar(select(Holding.id).where(Holding.id.in_(resurrect)).limit(1)) is not None:
        raise CorrectionError(409, "holding_identity_conflict")
    capture_hash = hashlib.sha256(effects._encoded(body, effects.MAX_EFFECT_BYTES).encode()).hexdigest()
    guard = effects._encoded({"owner": owner, "portfolio_id": pid, "transaction_id": tid,
        "settings": settings, "capture_hash": capture_hash, "native_fingerprint": current.fingerprint}, 262144)
    return capture, current, holdings, restore_ids, remove_ids, hashlib.sha256(guard.encode()).hexdigest()


def review_correction(db, owner_id, portfolio_id, transaction_id):
    """Bounded eligibility only; not a persisted approval or raw audit endpoint."""
    return _review(db, owner_id, portfolio_id, transaction_id, VERSION)


def review_recorded_correction(db, owner_id, portfolio_id, transaction_id):
    return _review(db, owner_id, portfolio_id, transaction_id, effects.RECORDED_VERSION)


def _review(db, owner_id, portfolio_id, transaction_id, version):
    lock_account_owner(db, owner_id)
    try:
        capture, current, planned, restored, removed, guard = _plan(db, owner_id, portfolio_id, transaction_id, version=version)
    except CorrectionError as error:
        if error.status == 404:
            raise
        return dict(status="unavailable", portfolio_id=portfolio_id, transaction_id=transaction_id,
            effect_version=None, event_type=None, restored_holdings_count=None,
            removed_holdings_count=None, source_fingerprint=None, issues=[error.code])
    return dict(status="ready", portfolio_id=portfolio_id, transaction_id=transaction_id,
        effect_version=version, event_type=capture["payload"]["transaction"]["type"],
        restored_holdings_count=len(restored), removed_holdings_count=len(removed),
        source_fingerprint=guard, issues=[])


def _recorded_proof(db, row, outcome):
    """Bind the private audit and both retained effects independently of live rows."""
    def load(tid):
        capture = effects.load_effect(db, row["user_id"], row["portfolio_id"], tid,
                                      version=effects.RECORDED_VERSION)
        if not capture or capture["status"] != "captured":
            raise ValueError("Missing recorded capture")
        return capture

    def digest(capture):
        body = effects._encoded(capture["payload"], effects.MAX_EFFECT_BYTES)
        return [hashlib.sha256(body.encode()).hexdigest(), capture["recorded_at"].isoformat()]

    original = load(row["original_transaction_id"])
    if original["after_fingerprint"] != row["before_fingerprint"]:
        raise ValueError("Original source mismatch")
    following = original["before_fingerprint"]
    hashes = [digest(original)]
    if row["replacement_transaction_id"] is not None:
        successor = load(row["replacement_transaction_id"])
        if successor["before_fingerprint"] != following:
            raise ValueError("Replacement source mismatch")
        following = successor["after_fingerprint"]
        hashes.append(digest(successor))
    if following != row["after_fingerprint"]:
        raise ValueError("Final source mismatch")
    fields = {key: value for key, value in row.items() if key != "payload_json"}
    fields["recorded_at"] = row["recorded_at"].replace(tzinfo=None).isoformat()
    encoded = effects._encoded([fields, hashes, outcome], MAX_OUTCOME_BYTES)
    return hashlib.sha256(encoded.encode()).hexdigest()


def _record(db, owner, operation_id, *, version=VERSION):
    try:
        row = _bounded_row(db, Correction, [Correction.user_id == owner, Correction.operation_id == operation_id],
            text_limit=MAX_OUTCOME_BYTES)
    except CorrectionError:
        raise CorrectionError(409, "correction_outcome_invalid") from None
    if row is None:
        return None
    try:
        payload = json.loads(row["payload_json"])
        effects._encoded(payload, MAX_OUTCOME_BYTES)
        if version == effects.RECORDED_VERSION:
            if not isinstance(payload, dict) or row["version"] != version:
                raise ValueError("Invalid recorded correction version")
            proof = payload.pop("proof", None)
            if proof != _recorded_proof(db, row, payload):
                raise ValueError("Invalid recorded correction evidence")
    except (ValueError, TypeError, RecursionError, AttributeError, effects.CaptureUnavailable):
        raise CorrectionError(409, "correction_outcome_invalid") from None
    if (type(row["version"]) is not int or row["version"] != version or row["action"] not in {"void", "amend"}
            or not row["reason"].strip() or not isinstance(row["recorded_at"], datetime)
            or any(re.fullmatch(r"[0-9a-f]{64}", row[key]) is None for key in
                ("request_hash", "source_fingerprint", "before_fingerprint", "after_fingerprint"))
            or not isinstance(payload, dict) or set(payload) != {"restored_holding_ids", "removed_holding_ids"}):
        raise CorrectionError(409, "correction_outcome_invalid")
    for ids in payload.values():
        if (not isinstance(ids, list) or len(ids) > effects.MAX_HOLDINGS
                or any(not isinstance(value, str) or not 1 <= len(value) <= 36 for value in ids)
                or len(set(ids)) != len(ids)):
            raise CorrectionError(409, "correction_outcome_invalid")
    if set(payload["restored_holding_ids"]) & set(payload["removed_holding_ids"]):
        raise CorrectionError(409, "correction_outcome_invalid")
    if ((row["action"] == "amend") != (row["replacement_transaction_id"] is not None)
            or row["id"] != correction_manifest_id(owner, operation_id)):
        raise CorrectionError(409, "correction_outcome_invalid")
    row["payload"] = payload
    return row


def _outcome(row, *, replayed):
    return dict(target_id=row["id"], portfolio_id=row["portfolio_id"], action=row["action"],
        result_code="updated", resource_revision=1,
        original_transaction_id=row["original_transaction_id"], original_effect_version=row["version"],
        replacement_transaction_id=row["replacement_transaction_id"],
        replacement_effect_version=row["version"] if row["replacement_transaction_id"] else None,
        reason=row["reason"], recorded_at=row["recorded_at"], replayed=replayed,
        result_semantics="original_outcome_not_current_state",
        reference_disposition="original_references_preserved_not_retargeted_no_journal_sync", **row["payload"])


def correction_operation_get(db, owner_id, operation_id):
    """Retained original outcome. Caller enforces current original-action authority."""
    return _get(db, owner_id, operation_id, VERSION)


def recorded_correction_operation_get(db, owner_id, operation_id):
    return _get(db, owner_id, operation_id, effects.RECORDED_VERSION)


def _get(db, owner_id, operation_id, version):
    _operation_id(operation_id)
    row = _record(db, owner_id, operation_id, version=version)
    if row:
        _original_context(db, owner_id, row["portfolio_id"])
    return _outcome(row, replayed=True) if row else None


def _original_context(db, owner, pid):
    current_owner = db.scalar(select(Account.user_id).where(Account.id == pid))
    if current_owner is not None and current_owner != owner:
        raise CorrectionError(404, "correction_target_not_found")


def _invalidate(db, owner, pid, tid, holding_ids):
    ref = Chunk.meta_json["source_ref_id"].as_string()
    conditions = []
    for source, identities in (("portfolio", [pid]), ("transaction", [tid]), ("holding", holding_ids)):
        conditions.append(and_(Chunk.source == source, or_(Chunk.ref_id.in_(identities), ref.in_(identities))))
    db.query(Chunk).filter(Chunk.user_id == owner, or_(*conditions)).delete(synchronize_session=False)


def correct_operation(db, owner_id, portfolio_id, transaction_id, *, operation_id, actor, request):
    """Void/amend exact frontier; caller must wrap audit/receipt and commit atomically."""
    return _correct(db, owner_id, portfolio_id, transaction_id, operation_id, actor,
                    CorrectionRequest.model_validate(request))


def correct_recorded_operation(db, owner_id, portfolio_id, transaction_id, *, operation_id, actor, request):
    """Private profile 2 only. No enrollment or dependent-history authority."""
    return _correct(db, owner_id, portfolio_id, transaction_id, operation_id, actor,
                    RecordedCorrectionRequest.model_validate(request))


def _correct(db, owner_id, portfolio_id, transaction_id, operation_id, actor, request):
    version = request.effect_version
    _operation_id(operation_id)
    if not isinstance(actor, str) or not actor.strip() or len(actor) > 128:
        raise ValueError("Invalid bounded actor")
    request_hash = hashlib.sha256(effects._encoded([portfolio_id, transaction_id, actor,
        request.model_dump(mode="json")], 131072).encode()).hexdigest()
    lock_account_owner(db, owner_id)
    original = _record(db, owner_id, operation_id, version=version)
    if original:
        if original["request_hash"] != request_hash or original["portfolio_id"] != portfolio_id:
            raise CorrectionError(409, "correction_identity_conflict")
        _original_context(db, owner_id, portfolio_id)
        return _outcome(original, replayed=True)
    with db.begin_nested():
        capture, current, planned, restored, removed, guard = _plan(db, owner_id, portfolio_id, transaction_id, version=version)
        if request.source_fingerprint != guard:
            raise CorrectionError(409, "correction_source_changed")
        _invalidate(db, owner_id, portfolio_id, transaction_id, restored + removed)
        db.execute(delete(Transaction).where(Transaction.id == transaction_id, Transaction.portfolio_id == portfolio_id))
        # Delete only captured touched postimages, then restore exact originals;
        # this preserves exhausted UUIDs, notes, dates and raw floating-point values.
        touched = restored + removed
        if touched:
            db.execute(delete(Holding).where(Holding.portfolio_id == portfolio_id, Holding.id.in_(touched)))
        db.flush()
        for hid in restored:
            image = dict(planned[hid])
            if image["created_at"] is not None:
                image["created_at"] = datetime.fromisoformat(image["created_at"])
            # Core insert sends every explicit value, including null, without
            # ORM defaults inventing replacement dates/notes/cost evidence.
            db.execute(insert(Holding.__table__).values(**image))
        db.flush()
        if effects.snapshot_source(db, owner_id, portfolio_id, version=version).fingerprint != capture["before_fingerprint"]:
            raise CorrectionError(409, "restoration_verification_failed")
        replacement_id = None
        if request.replacement is not None:
            replacement_id = str(uuid4())
            payload = request.replacement.domain(replacement_id)
            if version == effects.RECORDED_VERSION:
                _record_operation(db, owner_id, portfolio_id, payload, amendment=capture)
            else:
                record_operation(db, owner_id, portfolio_id, payload)
                replacement_effect = effects.load_effect(db, owner_id, portfolio_id, replacement_id)
                if replacement_effect is None or replacement_effect["status"] != "captured":
                    raise CorrectionError(409, "replacement_effect_unavailable")
        if replacement_id and version == effects.RECORDED_VERSION:
            # Do not commit a successor that would itself fail frontier review.
            _, following, *_ = _plan(db, owner_id, portfolio_id, replacement_id, version=version)
        else:
            following = effects.snapshot_source(db, owner_id, portfolio_id, version=version)
        action = "void" if request.replacement is None else "amend"
        row = dict(id=correction_manifest_id(owner_id, operation_id), user_id=owner_id,
            portfolio_id=portfolio_id, operation_id=operation_id, request_hash=request_hash, actor=actor,
            action=action, original_transaction_id=transaction_id, replacement_transaction_id=replacement_id,
            version=version, source_fingerprint=guard, before_fingerprint=current.fingerprint,
            after_fingerprint=following.fingerprint, reason=request.reason,
            recorded_at=datetime.now(timezone.utc))
        outcome = dict(restored_holding_ids=restored, removed_holding_ids=removed)
        if version == effects.RECORDED_VERSION:
            row["recorded_at"] = row["recorded_at"].replace(tzinfo=None)
            outcome["proof"] = _recorded_proof(db, row, outcome)
        db.add(Correction(**row, payload_json=effects._encoded(outcome, MAX_OUTCOME_BYTES)))
        db.flush()
        return _outcome(_record(db, owner_id, operation_id, version=version), replayed=False)

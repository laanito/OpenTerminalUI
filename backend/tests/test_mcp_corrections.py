"""MCP correction consent/receipts/delivery on isolated DBs, never installed data."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import select

from backend.models import (AgentMutationReceipt, AgentMutationEvent, PortfolioORM as Account,
    PortfolioTransactionORM as Transaction, PortfolioHoldingORM as Holding, PortfolioCorrection as Correction)
from backend.agent_tools.corrections import (PortfolioCorrections, CorrectionResult, CorrectionReplacement,
    SCOPES, VOID, AMEND, CorrectionContextUnavailable, CorrectionSourceChanged)
from backend.services import portfolio_corrections as domain
from backend.services.agent_mutations import MutationDenied, MutationConflict, MutationOutcomeUnknown
from backend.services.portfolio_accounts import delete_account
from backend.tests.test_oauth_store import issue, redeem
from backend.tests.test_portfolio_corrections import correction_data, effect_data, account_data, data, record, replacement  # noqa: F401


@pytest.fixture
def writer(correction_data):
    d = correction_data
    if d.engine.dialect.name == "sqlite":
        for model in (AgentMutationReceipt, AgentMutationEvent): model.__table__.create(d.engine, checkfirst=True)
    d.store.set_client_scopes(client_id=d.client, scopes=sorted(SCOPES | {"portfolio:operations:write", "portfolio:accounts:write"}))
    def mint(scopes=None, ids=None, owner=None):
        grant = d.store.create_grant(owner_id=owner or d.owner, client_id=d.client, name="Synthetic corrections",
            scopes=sorted(SCOPES | {"portfolio:operations:write"}) if scopes is None else scopes, portfolio_ids=ids)
        return grant, redeem(d, code=issue(d, grant_id=grant, owner_id=owner or d.owner)).access_token
    grant, token = mint(ids=[d.portfolio])
    with d.sessions.begin() as db: tid = record(db, d).id
    return SimpleNamespace(data=d, token=token, grant=grant, mint=mint, tid=tid, service=PortfolioCorrections(d.store))


def request(m, replace=None):
    view = m.service.review(m.token, m.data.portfolio, m.tid)
    assert view.status == "ready", view
    return domain.CorrectionRequest(effect_version=view.effect_version, source_fingerprint=view.source_fingerprint,
        intent="void_recorded_mistake" if replace is None else "amend_recorded_mistake", replacement=replace,
        reason="Synthetic reviewed correction")


def send(m, op="correct", req=None, token=None):
    return m.service.execute(token or m.token, op, m.data.portfolio, m.tid, req or request(m))


def external_replacement(kind="buy"):
    value = dict(type=kind, symbol="SYNTH", date="2026-01-03", quantity=1., unit_price=12., amount=None,
        currency="EUR", fees=.25, fees_currency="GBP", lot_id="replacement", notes="Synthetic replacement", opening=None)
    if kind == "opening":
        value.update(unit_price=None, currency=None, fees=0., fees_currency=None,
            opening=dict(basis_status="unknown", acquisition_date=None, provenance="Synthetic documented transfer",
                contribution_value=None, contribution_currency=None))
    return value


@pytest.mark.parametrize("amend", [False, True])
def test_original_receipt_replay_and_recovery_with_exact_domain_outcome(writer, amend):
    m = writer; d = m.data
    req = request(m, replacement() if amend else None)
    first = send(m, req=req)
    assert first.receipt.persistence == "committed" and not first.receipt.replayed
    assert first.receipt.tool == (AMEND if amend else VOID)
    assert first.receipt.target_id not in {d.portfolio, m.tid}
    assert first.receipt.resource_revision == 1 and first.receipt.result_code == "updated"
    assert first.correction.original_transaction_id == UUID(m.tid)
    assert first.correction.action == ("amend" if amend else "void")
    replay = send(m, req=req)
    assert replay.receipt.replayed and replay.receipt.committed_at == first.receipt.committed_at
    assert replay.correction == first.correction
    recovered = m.service.lookup(m.token, "correct")
    assert recovered.correction == first.correction and recovered.receipt.replayed
    assert not first.indexing_requested and first.indexing_status == "not_checked"
    assert d.store.verify_correction_delivery(m.token, tool=first.receipt.tool, result=first.model_dump(mode="json"), operation_id="correct")
    with d.sessions() as db:
        assert db.get(Transaction, m.tid) is None
        assert db.query(Correction).filter_by(user_id=d.owner).count() == 1
        assert db.query(AgentMutationReceipt).filter_by(user_id=d.owner).count() == 1


@pytest.mark.parametrize("missing", sorted(SCOPES))
def test_each_required_scope_blocks_review_write_and_recovery_without_side_effects(writer, missing):
    m = writer; req = request(m)
    _, token = m.mint(scopes=sorted(SCOPES - {missing}), ids=[m.data.portfolio])
    for action in (lambda: m.service.review(token, m.data.portfolio, m.tid),
        lambda: send(m, token=token, req=req), lambda: m.service.lookup(token, "correct")):
        with pytest.raises(MutationDenied): action()
    with m.data.sessions() as db:
        assert db.get(Transaction, m.tid) is not None
        assert db.query(Correction).filter_by(user_id=m.data.owner).count() == 0


def test_void_only_grant_cannot_amend_or_recover_amendment(writer):
    m = writer; _, void_token = m.mint(scopes=sorted(SCOPES), ids=[m.data.portfolio])
    req = request(m, replacement())
    with pytest.raises(MutationDenied): send(m, req=req, token=void_token)
    result = send(m, req=req)
    with pytest.raises(MutationDenied): m.service.lookup(void_token, "correct")
    assert not m.data.store.verify_correction_delivery(void_token, tool="portfolio_correction_operation_get",
        result=result.model_dump(mode="json"), operation_id="correct")


def test_void_without_recording_permission_is_authorized(writer):
    m = writer; _, token = m.mint(scopes=sorted(SCOPES), ids=[m.data.portfolio])
    assert send(m, token=token).correction.action == "void"


def test_selected_foreign_and_unavailable_targets_have_no_authority(writer):
    m = writer; d = m.data; req = request(m)
    _, token = m.mint(ids=[])
    assert m.service.review(token, d.portfolio, m.tid).status == "not_found"
    with pytest.raises(MutationDenied): send(m, token=token, req=req)
    assert m.service.review(m.token, d.foreign, m.tid).status == "not_found"
    _, other = m.mint(owner=d.other, ids=[d.foreign])
    assert m.service.review(other, d.portfolio, m.tid).status == "not_found"
    assert m.service.lookup(other, "correct").status == "not_found"


def test_stale_guard_and_changed_identity_do_not_repeat_or_advance(writer):
    m = writer; req = request(m)
    with m.data.sessions.begin() as db: db.get(Account, m.data.portfolio).description = "Later mandate"
    with pytest.raises(CorrectionSourceChanged): send(m, req=req)
    assert m.service.lookup(m.token, "correct").status == "not_found"
    first = send(m)
    with pytest.raises(MutationConflict): send(m, req=req.model_copy(update={"reason": "Changed reason"}))
    assert m.service.lookup(m.token, "correct").correction == first.correction


def test_do_not_adopt_internal_only_outcomes_as_new_committed_mcp_receipts(writer):
    m = writer; req = request(m)
    with m.data.sessions.begin() as db:
        domain.correct_operation(db, m.data.owner, m.data.portfolio, m.tid,
            operation_id="correct", actor=m.data.client, request=req)
    with pytest.raises(MutationConflict): send(m, req=req)
    assert m.service.lookup(m.token, "correct").status == "not_found"
    with m.data.sessions() as db: assert db.get(AgentMutationReceipt, (m.data.owner, "correct")) is None


def test_common_audit_failure_rolls_back_correction_replacement_and_receipt(writer, monkeypatch):
    m = writer; req = request(m, replacement())
    def fail(*args): raise RuntimeError("Synthetic audit failure")
    monkeypatch.setattr(m.service.stores[AMEND], "_audit", fail)
    with pytest.raises(MutationOutcomeUnknown): send(m, req=req)
    with m.data.sessions() as db:
        assert db.get(Transaction, m.tid) is not None
        assert db.query(Transaction).filter_by(portfolio_id=m.data.portfolio).count() == 1
        assert db.query(Correction).filter_by(user_id=m.data.owner).count() == 0
        assert db.get(AgentMutationReceipt, (m.data.owner, "correct")) is None


def test_recovery_after_source_deletion_with_new_grant_never_recreates(writer):
    m = writer; d = m.data; req = request(m, replacement()); first = send(m, req=req)
    with d.sessions.begin() as db: delete_account(db, d.owner, d.portfolio)
    _, token = m.mint()  # Fresh all-owned consent can recover an absent original account.
    assert m.service.lookup(token, "correct").correction == first.correction
    assert send(m, req=req, token=token).receipt.replayed
    assert d.store.verify_correction_delivery(token, tool="portfolio_correction_operation_get", result=first.model_dump(mode="json"), operation_id="correct")
    with d.sessions.begin() as db:
        db.add(Account(id=d.portfolio, user_id=d.other, name="Foreign UUID reuse"))
    with pytest.raises(CorrectionContextUnavailable): m.service.lookup(token, "correct")


@pytest.mark.parametrize("change", ["reason", "action", "target", "operation", "time", "original", "replacement", "revision"])
def test_delivery_rejects_mismatched_converted_result_or_receipt(writer, change):
    m = writer; first = send(m, req=request(m, replacement()))
    value = first.model_dump(mode="json")
    if change == "reason": value["correction"]["reason"] = "Substituted reason"
    elif change == "action": value["correction"]["action"] = "void"
    elif change == "target": value["receipt"]["target_id"] = str(uuid4())
    elif change == "operation": value["receipt"]["operation_id"] = "different"
    elif change == "time": value["receipt"]["committed_at"] += 1
    elif change == "original": value["correction"]["original_transaction_id"] = str(uuid4())
    elif change == "replacement": value["correction"]["replacement_transaction_id"] = str(uuid4())
    else: value["receipt"]["resource_revision"] = 2
    assert not m.data.store.verify_correction_delivery(m.token, tool=AMEND, result=value, operation_id="correct")


def test_delivery_revocation_narrowing_and_missing_cannot_mask_committed_outcome(writer):
    m = writer; result = send(m)
    missing = CorrectionResult(status="not_found").model_dump(mode="json")
    assert not m.data.store.verify_correction_delivery(m.token, tool="portfolio_correction_operation_get", result=missing, operation_id="correct")
    assert m.data.store.verify_correction_delivery(m.token, tool="portfolio_correction_operation_get", result=missing, operation_id="absent")
    _, narrowed = m.mint(ids=[])
    assert not m.data.store.verify_correction_delivery(narrowed, tool=VOID, result=result.model_dump(mode="json"), operation_id="correct")
    m.data.store.revoke_grant(owner_id=m.data.owner, grant_id=m.grant)
    assert not m.data.store.verify_correction_delivery(m.token, tool=VOID, result=result.model_dump(mode="json"), operation_id="correct")


def test_ready_review_rechecked_after_conversion_and_does_not_expose_narratives(writer):
    m = writer; d = m.data; view = m.service.review(m.token, d.portfolio, m.tid)
    assert "PRIVATE" not in view.model_dump_json()
    assert d.store.verify_correction_delivery(m.token, tool="portfolio_operation_correction_review", result=view.model_dump(mode="json"))
    with d.sessions.begin() as db: db.get(Account, d.portfolio).description = "Changed after conversion"
    assert not d.store.verify_correction_delivery(m.token, tool="portfolio_operation_correction_review", result=view.model_dump(mode="json"))


def test_complete_nullable_replacement_schema_and_closed_fields():
    schema = CorrectionReplacement.model_json_schema()
    assert set(schema["required"]) == set(schema["properties"])
    for key in ("currency", "fees_currency"):
        assert None in schema["properties"][key]["enum"] and "anyOf" not in schema["properties"][key]
    opening = schema["$defs"]["CorrectionOpening"]
    assert set(opening["required"]) == set(opening["properties"])
    assert None in opening["properties"]["contribution_currency"]["enum"]
    assert CorrectionReplacement(**external_replacement("opening")).replacement().price is None
    bad = external_replacement(); bad.pop("fees_currency")
    with pytest.raises(ValidationError): CorrectionReplacement(**bad)
    with pytest.raises(ValidationError): CorrectionReplacement(**(external_replacement() | {"operation_id": str(uuid4())}))


def test_concurrent_exact_replays_have_one_source_effect_and_common_receipt(writer):
    m = writer; req = request(m, replacement()); barrier = Barrier(2)
    def run(_): barrier.wait(); return send(m, req=req)
    with ThreadPoolExecutor(max_workers=2) as pool: results = list(pool.map(run, range(2)))
    assert results[0].correction == results[1].correction
    assert sorted(result.receipt.replayed for result in results) == [False, True]
    with m.data.sessions() as db:
        assert db.query(Correction).filter_by(user_id=m.data.owner).count() == 1
        assert db.query(Transaction).filter_by(portfolio_id=m.data.portfolio).count() == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["revoke", "operation", "account", "transaction", "action"])
async def test_server_rechecks_original_authority_and_exact_request_after_conversion(writer, monkeypatch, change):
    from backend.agent_tools import permissions
    from mcp.server import MCPServer
    from mcp.types import CallToolResult
    from mcp.server.mcpserver.exceptions import ToolError
    m = writer; first = send(m); value = first.model_dump(mode="json")
    async def principal(store, required): return store.verify_access(m.token, resource=store.settings.resource, required_scopes=required)
    async def completed(*args, **kwargs):
        if change == "revoke": m.data.store.revoke_grant(owner_id=m.data.owner, grant_id=m.grant)
        return CallToolResult(content=[], structured_content=value)
    monkeypatch.setattr(permissions, "principal_for", principal)
    monkeypatch.setattr(permissions, "get_access_token", lambda: SimpleNamespace(token=m.token))
    monkeypatch.setattr(MCPServer, "call_tool", completed)
    server = permissions.ScopedMCPServer("Synthetic correction delivery", grant_store=m.data.store)
    args = dict(operation_id="wrong" if change == "operation" else "correct", portfolio_id=str(uuid4()) if change == "account" else m.data.portfolio,
        transaction_id=str(uuid4()) if change == "transaction" else m.tid)
    with pytest.raises(ToolError): await server.call_tool(AMEND if change == "action" else VOID, args)
    with m.data.sessions() as db: assert db.get(Transaction, m.tid) is None  # Commit preceded acknowledgement.


def test_domain_callback_cannot_smuggle_amendment_through_void_policy(writer):
    m = writer; d = m.data; req = request(m, replacement())
    _, token = m.mint(scopes=sorted(SCOPES), ids=[d.portfolio])
    store = m.service.stores[VOID]
    target = domain.correction_manifest_id(d.owner, "smuggled")
    def apply(db, principal, resource, payload): return m.service.apply(db, principal, resource, payload, tool=VOID)
    def authorize(db, principal, resource):
        return m.service.authorize(db, principal, resource, intended=(d.portfolio, m.tid, "amend"))
    with pytest.raises(MutationDenied):
        store.execute(token, operation_id="smuggled", target_id=target,
            payload=dict(operation_id="smuggled", portfolio_id=d.portfolio, transaction_id=m.tid, request=req.model_dump(mode="json")),
            authorize_target=authorize, apply=apply)
    with d.sessions() as db:
        assert db.get(Transaction, m.tid) is not None
        assert db.get(AgentMutationReceipt, (d.owner, "smuggled")) is None


@pytest.mark.parametrize("field,value", [("target_id", str(uuid4())), ("resource_revision", 2),
    ("result_code", "deleted"), ("original_transaction_id", str(uuid4()))])
def test_domain_result_mismatch_is_not_hidden_by_receipt_projection(writer, monkeypatch, field, value):
    m = writer; req = request(m, replacement())
    original = domain.correct_operation
    def malformed(*args, **kwargs): return original(*args, **kwargs) | {field: value}
    monkeypatch.setattr(domain, "correct_operation", malformed)
    with pytest.raises(CorrectionContextUnavailable): send(m, req=req)
    with m.data.sessions() as db:
        assert db.get(Transaction, m.tid) is not None
        assert db.query(Correction).filter_by(user_id=m.data.owner).count() == 0
        assert db.get(AgentMutationReceipt, (m.data.owner, "correct")) is None

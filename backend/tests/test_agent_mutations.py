"""Transactional receipt contracts on private SQLite and guarded PostgreSQL CI."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace
from uuid import uuid4

import pytest
import sqlalchemy as sa

from backend.tests.test_oauth_store import data, SETTINGS, REDIRECT, VERIFIER
from backend.services.oauth.store import challenge_for
from backend.services.agent_mutations import (AgentMutationStore, MutationOutcome, MutationDenied,
    MutationConflict, RevisionConflict, MutationContractError, MutationOutcomeUnknown)
from backend.models.agent_mutation import AgentMutationReceipt, AgentMutationEvent
from backend.shared.db import Base

DOMAIN = sa.Table("agent_receipt_test_domain", sa.MetaData(),
    sa.Column("id", sa.String(36), primary_key=True), sa.Column("user_id", sa.String(36), nullable=False),
    sa.Column("revision", sa.Integer, nullable=False), sa.Column("value", sa.Text, nullable=False))


@pytest.fixture
def mutation(data):
    if data.engine.dialect.name == "sqlite":
        Base.metadata.create_all(data.engine, tables=[AgentMutationReceipt.__table__, AgentMutationEvent.__table__])
    DOMAIN.create(data.engine, checkfirst=True)  # Synthetic domain only; never app metadata.
    data.store.set_client_scopes(client_id=data.client, scopes=["connection:read", "research:read", "research:notes", "notes:write"])
    def mint(owner=None, scopes=None):
        owner = owner or data.owner
        grant = data.store.create_grant(owner_id=owner, client_id=data.client, name="Internal disposable writer",
            scopes=scopes or ["connection:read", "notes:write"], portfolio_ids=[])
        code = data.store.issue_code(owner_id=owner, grant_id=grant, client_id=data.client,
            resource=SETTINGS.resource, redirect_uri=REDIRECT, challenge=challenge_for(VERIFIER))
        return grant, data.store.redeem_code(code=code, client_id=data.client, resource=SETTINGS.resource,
            redirect_uri=REDIRECT, verifier=VERIFIER)
    grant, pair = mint()
    calls=[]
    def authorize(db, principal, target_id):
        owner = db.scalar(sa.select(DOMAIN.c.user_id).where(DOMAIN.c.id == target_id))
        if owner is not None and owner != principal.owner_id: raise MutationDenied()
    def apply(db, principal, target_id, request):
        calls.append(principal.owner_id)
        row = db.execute(sa.select(DOMAIN).where(DOMAIN.c.id == target_id).with_for_update()).mappings().one_or_none()
        current = row["revision"] if row else 0
        if request["expected_revision"] != current: raise RevisionConflict()
        if row:
            if row["user_id"] != principal.owner_id: raise MutationDenied()
            db.execute(DOMAIN.update().where(DOMAIN.c.id == target_id).values(revision=current+1, value=request["body"]))
        else:
            db.execute(DOMAIN.insert().values(id=target_id,user_id=principal.owner_id,revision=1,value=request["body"]))
        return MutationOutcome(result_code="updated" if row else "created", resource_revision=current+1)
    store=AgentMutationStore(data.store)
    target=str(uuid4()); request={"body":"PRIVATE_SYNTHETIC_BODY", "expected_revision":0}
    def execute(op="capture-1", token=None, target_id=None, payload=None, apply_fn=None, authorize_fn=None):
        return store.execute(token or pair.access_token, operation_id=op, target_id=target_id or target,
            payload=request if payload is None else payload, authorize_target=authorize_fn or authorize, apply=apply_fn or apply)
    yield SimpleNamespace(data=data, store=store, target=target, request=request, pair=pair, grant=grant,
        mint=mint, apply=apply, authorize=authorize, execute=execute, calls=calls)
    with data.sessions.begin() as db: db.execute(DOMAIN.delete().where(DOMAIN.c.user_id.in_([data.owner,data.other])))


def test_first_execution_replay_and_restart_are_one_domain_change(mutation):
    m=mutation
    first=m.execute(); replay=m.execute()
    assert first.persistence=="committed" and not first.replayed and replay.replayed
    assert first.resource_revision==replay.resource_revision==1 and len(m.calls)==1
    restarted=AgentMutationStore(m.data.store)
    found=restarted.lookup(m.pair.access_token,operation_id="capture-1",authorize_target=m.authorize)
    assert found.replayed and found.target_id==m.target
    with m.data.sessions() as db:
        assert db.scalar(sa.select(sa.func.count()).select_from(DOMAIN).where(DOMAIN.c.user_id==m.data.owner))==1
        events=db.scalars(sa.select(AgentMutationEvent).where(AgentMutationEvent.user_id==m.data.owner)).all()
        assert {e.kind for e in events}=={"applied","replayed","looked_up"}
        receipt=db.get(AgentMutationReceipt,(m.data.owner,"capture-1"))
        assert len(receipt.request_hash)==64
        assert "PRIVATE_SYNTHETIC_BODY" not in str(receipt.__dict__) + str([e.__dict__ for e in events])


def test_payload_or_target_reuse_is_conflict_with_persisted_audit(mutation):
    m=mutation; m.execute()
    with pytest.raises(MutationConflict): m.execute(payload={"body":"different","expected_revision":0})
    with pytest.raises(MutationConflict): m.execute(target_id=str(uuid4()))
    assert len(m.calls)==1
    with m.data.sessions() as db:
        assert db.scalar(sa.select(sa.func.count()).select_from(AgentMutationEvent).where(AgentMutationEvent.user_id==m.data.owner,AgentMutationEvent.kind=="conflict"))==1


def test_callback_failure_rolls_back_domain_receipt_and_audit(mutation):
    m=mutation
    def fail(db,principal,target,request):
        m.apply(db,principal,target,request)
        raise RuntimeError("PRIVATE_EXCEPTION")
    with pytest.raises(MutationOutcomeUnknown) as error: m.execute(apply_fn=fail)
    assert str(error.value)=="outcome_unknown"
    with m.data.sessions() as db:
        assert db.get(AgentMutationReceipt,(m.data.owner,"capture-1")) is None
        assert db.scalar(sa.select(DOMAIN.c.id).where(DOMAIN.c.id==m.target)) is None
        assert not db.scalars(sa.select(AgentMutationEvent).where(AgentMutationEvent.user_id==m.data.owner)).all()
    assert m.execute().resource_revision==1


def test_domain_revision_conflict_rolls_back_and_replay_keeps_original_outcome(mutation):
    m=mutation; first=m.execute()
    with pytest.raises(RevisionConflict): m.execute(op="stale-edit",payload={"body":"new","expected_revision":0})
    second=m.execute(op="fresh-edit",payload={"body":"new","expected_revision":1})
    replay=m.execute()
    assert first.resource_revision==replay.resource_revision==1 and second.resource_revision==2
    with m.data.sessions() as db:
        assert db.scalar(sa.select(DOMAIN.c.revision).where(DOMAIN.c.id==m.target))==2
        assert db.get(AgentMutationReceipt,(m.data.owner,"stale-edit")) is None


def test_current_authority_and_target_guard_gate_replays_and_lookup(mutation):
    m=mutation; m.execute()
    def deny(*args): raise MutationDenied()
    with pytest.raises(MutationDenied): m.execute(authorize_fn=deny)
    with pytest.raises(MutationDenied): m.store.lookup(m.pair.access_token,operation_id="capture-1",authorize_target=deny)
    m.data.store.revoke_grant(owner_id=m.data.owner,grant_id=m.grant)
    with pytest.raises(MutationDenied): m.execute()
    with pytest.raises(MutationDenied): m.store.lookup(m.pair.access_token,operation_id="capture-1",authorize_target=m.authorize)


def test_read_grants_and_other_owners_cannot_obtain_or_change_outcome(mutation):
    m=mutation; m.execute()
    _,read=m.mint(scopes=["connection:read","research:notes"])
    with pytest.raises(MutationDenied): m.execute(token=read.access_token)
    _,other=m.mint(owner=m.data.other)
    assert m.store.lookup(other.access_token,operation_id="capture-1",authorize_target=m.authorize) is None
    with pytest.raises(MutationDenied): m.execute(token=other.access_token)
    assert len(m.calls)==1


def test_token_rotation_and_new_grant_do_not_duplicate_an_operation(mutation):
    m=mutation; m.execute()
    rotated=m.data.store.refresh(refresh_token=m.pair.refresh_token,client_id=m.data.client,resource=SETTINGS.resource)
    assert m.execute(token=rotated.access_token).replayed
    _,new=m.mint()
    assert m.execute(token=new.access_token).replayed and len(m.calls)==1


def test_expiry_before_commit_rolls_back_domain_and_receipt(mutation):
    m=mutation
    def expire(db,principal,target,request):
        result=m.apply(db,principal,target,request)
        m.data.clock[0]+=1000
        return result
    with pytest.raises(MutationDenied): m.execute(apply_fn=expire)
    with m.data.sessions() as db:
        assert db.get(AgentMutationReceipt,(m.data.owner,"capture-1")) is None
        assert db.scalar(sa.select(DOMAIN.c.id).where(DOMAIN.c.id==m.target)) is None


def test_callbacks_cannot_commit_the_domain_without_a_receipt(mutation):
    m=mutation
    def bad(db,principal,target,request):
        result=m.apply(db,principal,target,request);db.commit();return result
    with pytest.raises(MutationContractError): m.execute(apply_fn=bad)
    with m.data.sessions() as db: assert db.scalar(sa.select(DOMAIN.c.id).where(DOMAIN.c.id==m.target)) is None


def test_two_grants_concurrently_retry_to_one_committed_operation(mutation):
    m=mutation; _,second=m.mint(); barrier=Barrier(2)
    def run(token): barrier.wait(timeout=10);return m.execute(token=token)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(run,[m.pair.access_token,second.access_token]))
    assert sorted(r.replayed for r in results)==[False,True] and len(m.calls)==1


def test_request_hash_normalizes_key_order_and_rejects_unbounded_inputs(mutation):
    m=mutation; m.execute()
    assert m.execute(payload={"expected_revision":0,"body":"PRIVATE_SYNTHETIC_BODY"}).replayed
    for payload in [{"x":float("nan")},{"body":"x"*65537},{"x":object()}]:
        with pytest.raises(ValueError): m.execute(payload=payload)
    with pytest.raises(ValueError): m.execute(op="invalid operation id")


@pytest.mark.parametrize("change", ["client_ceiling", "client_disabled", "family_revoked"])
def test_live_authority_changes_deny_receipt_recovery(mutation, change):
    from backend.models.oauth import OAuthClient, OAuthTokenFamily
    m = mutation
    m.execute()
    with m.data.sessions.begin() as db:
        if change == "client_ceiling":
            db.execute(sa.update(OAuthClient).where(OAuthClient.id == m.data.client).values(scopes=["connection:read"]))
        elif change == "client_disabled":
            db.execute(sa.update(OAuthClient).where(OAuthClient.id == m.data.client).values(disabled_at=m.data.clock[0]))
        else:
            db.execute(sa.update(OAuthTokenFamily).where(OAuthTokenFamily.grant_id == m.grant).values(revoked_at=m.data.clock[0]))
    with pytest.raises(MutationDenied):
        m.execute()
    with pytest.raises(MutationDenied):
        m.store.lookup(m.pair.access_token, operation_id="capture-1", authorize_target=m.authorize)
    assert len(m.calls) == 1


def test_domain_receives_hashed_snapshot_not_mutable_caller_input(mutation):
    m = mutation
    def authorize(db, principal, target):
        m.authorize(db, principal, target)
        m.request["body"] = "changed after request hashing"
    m.execute(authorize_fn=authorize)
    with m.data.sessions() as db:
        assert db.scalar(sa.select(DOMAIN.c.value).where(DOMAIN.c.id == m.target)) == "PRIVATE_SYNTHETIC_BODY"
    assert m.execute(payload={"body": "PRIVATE_SYNTHETIC_BODY", "expected_revision": 0}).replayed


def test_boolean_target_guard_fails_closed(mutation):
    with pytest.raises(MutationContractError):
        mutation.execute(authorize_fn=lambda *args: False)
    assert mutation.calls == []


def test_lost_commit_acknowledgement_is_recovered_without_second_write(mutation):
    m = mutation
    def lose_acknowledgement(db, principal, target, request):
        outcome = m.apply(db, principal, target, request)
        def lost(_):
            raise RuntimeError("synthetic lost acknowledgement after durable commit")
        sa.event.listen(db, "after_commit", lost, once=True)
        return outcome
    with pytest.raises(MutationOutcomeUnknown):
        m.execute(apply_fn=lose_acknowledgement)
    recovered = AgentMutationStore(m.data.store).lookup(
        m.pair.access_token, operation_id="capture-1", authorize_target=m.authorize)
    assert recovered.resource_revision == 1 and recovered.persistence == "committed"
    assert m.execute().replayed and len(m.calls) == 1


def test_admission_limits_new_operations_but_preserves_original_recovery(mutation, monkeypatch):
    from backend.services import agent_mutations as module
    m = mutation
    m.execute()
    monkeypatch.setattr(module, "MAX_OWNER_RECEIPTS", 1)
    with pytest.raises(module.MutationAdmissionLimited):
        m.execute(op="new", target_id=str(uuid4()))
    assert m.execute().replayed
    assert m.store.lookup(m.pair.access_token,operation_id="capture-1",authorize_target=m.authorize).persistence == "committed"
    monkeypatch.setattr(module, "MAX_OWNER_RECEIPTS", 10000)
    monkeypatch.setattr(module, "MAX_OWNER_WRITES_PER_MINUTE", 1)
    with pytest.raises(module.MutationAdmissionLimited):
        m.execute(op="new", target_id=str(uuid4()))
    m.data.clock[0] += 61
    assert m.execute(op="new", target_id=str(uuid4())).resource_revision == 1
    with m.data.sessions() as db:
        count = db.scalar(sa.select(sa.func.count()).select_from(AgentMutationEvent).where(AgentMutationEvent.user_id==m.data.owner))
    for _ in range(3): m.execute()
    with m.data.sessions() as db:
        assert db.scalar(sa.select(sa.func.count()).select_from(AgentMutationEvent).where(AgentMutationEvent.user_id==m.data.owner)) == count


def test_domain_savepoint_release_remains_inside_common_receipt_transaction(mutation):
    m = mutation
    def nested(db, principal, target, request):
        with db.begin_nested():
            return m.apply(db, principal, target, request)
    first = m.execute(apply_fn=nested)
    assert first.persistence == "committed"
    assert m.execute(apply_fn=nested).replayed
    with m.data.sessions() as db:
        assert db.scalar(sa.select(DOMAIN.c.revision).where(DOMAIN.c.id == m.target)) == 1


@pytest.mark.parametrize("method", ["session", "root", "connection"])
@pytest.mark.parametrize("nested", [False, True])
def test_callback_root_commit_is_blocked_even_with_active_savepoint(mutation, method, nested):
    m = mutation
    def bad(db, principal, target, request):
        if nested: db.begin_nested()
        result = m.apply(db, principal, target, request)
        if method == "session": db.commit()
        elif method == "root": db.get_transaction().commit()
        else: db.connection().commit()
        return result
    with pytest.raises(MutationContractError): m.execute(apply_fn=bad)
    with m.data.sessions() as db:
        assert db.scalar(sa.select(DOMAIN.c.id).where(DOMAIN.c.id == m.target)) is None
        assert db.get(AgentMutationReceipt, (m.data.owner, "capture-1")) is None

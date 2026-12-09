"""Synthetic account-only reads, grant restrictions and delivery-time boundaries."""
from datetime import datetime
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import pytest
from sqlalchemy import event, update

from backend.agent_tools.portfolio import PortfolioReads
from backend.auth.jwt import browser_credential_version
from backend.models import PortfolioORM
from backend.models.oauth import OAuthGrant
from backend.services.oauth.consent import ConsentStore
from backend.services.oauth.store import OAuthError
from backend.tests.test_oauth_store import data, issue, redeem, REDIRECT, VERIFIER, challenge_for


@pytest.mark.asyncio
async def test_list_detail_primary_respect_owner_and_account_subset(data):
    reads = PortfolioReads(data.sessions)
    with data.sessions.begin() as db:
        row = db.get(PortfolioORM, data.portfolio)
        row.description, row.starting_cash, row.created_at = "Synthetic mandate", 123.45, datetime(2026,1,1)
        second = PortfolioORM(user_id=data.owner, name="Second", created_at=datetime(2026,1,2))
        db.add(second); db.flush(); second_id = second.id
    all_owned = await reads.list(data.owner, None)
    assert {str(a.id) for a in all_owned.accounts} == {data.portfolio, second_id}
    assert "description" not in all_owned.accounts[0].model_dump()
    selected = await reads.list(data.owner, (second_id,))
    assert [str(a.id) for a in selected.accounts] == [second_id]
    for target in (data.foreign, data.portfolio, str(uuid4())):
        result = await reads.get(data.owner, (second_id,), target)
        assert result.status == "not_found" and result.account is None and not result.issues
    primary = await reads.get(data.owner, None)
    assert str(primary.account.id) == data.portfolio
    assert (await reads.get(data.owner, (second_id,))).status == "not_found"
    detail = await reads.get(data.owner, (data.portfolio,), data.portfolio)
    assert detail.account.starting_cash == 123.45 and detail.account.description == "Synthetic mandate"
    assert detail.account.revision == 2 and "not_current_balance" in detail.monetary_semantics
    assert not detail.generated_answer


@pytest.mark.asyncio
async def test_empty_subset_and_empty_owner_never_create_accounts(data):
    reads = PortfolioReads(data.sessions)
    for owner, allowed in ((data.owner, ()), (str(uuid4()), None)):
        assert (await reads.list(owner, allowed)).status == "empty"
        assert (await reads.get(owner, allowed)).status == "not_found"
    with data.sessions() as db:
        assert db.query(PortfolioORM).filter_by(user_id=data.owner).count() == 1


@pytest.mark.asyncio
async def test_live_id_pages_and_invalid_cursors(data):
    reads = PortfolioReads(data.sessions)
    with data.sessions.begin() as db:
        db.add_all([PortfolioORM(user_id=data.owner, name="Synthetic page") for _ in range(4)])
    first = await reads.list(data.owner, None, 2)
    second = await reads.list(data.owner, None, 2, first.next_after_id)
    third = await reads.list(data.owner, None, 2, second.next_after_id)
    ids = [str(a.id) for page in [first, second, third] for a in page.accounts]
    assert ids == sorted(set(ids)) and len(ids) == 5
    assert first.has_more and second.has_more and not third.has_more and third.next_after_id is None
    for anchor in (data.foreign, str(uuid4())):
        bad = await reads.list(data.owner, None, 2, anchor)
        assert bad.status == "invalid_cursor" and not bad.accounts and not bad.has_more
    restricted = await reads.list(data.owner, (), 2, first.next_after_id)
    assert restricted.status == "invalid_cursor"
    with data.sessions.begin() as db:
        db.delete(db.get(PortfolioORM, str(first.next_after_id)))
    assert (await reads.list(data.owner, None, 2, first.next_after_id)).status == "invalid_cursor"


@pytest.mark.asyncio
async def test_sql_projection_bounds_legacy_text_and_excludes_list_narratives(data):
    with data.sessions.begin() as db:
        row = db.get(PortfolioORM, data.portfolio)
        row.description = "SYNTHETIC_"*5000
    statements = []
    def sql(_conn, _cursor, statement, _params, _context, _many): statements.append(statement)
    event.listen(data.engine, "before_cursor_execute", sql)
    try:
        page = await PortfolioReads(data.sessions).list(data.owner, None)
        assert page.status == "available" and "description" not in " ".join(statements)
        statements.clear()
        result = await PortfolioReads(data.sessions).get(data.owner, None, data.portfolio)
        assert result.status == "partial" and result.account.truncated_fields == ["description"]
        assert len(result.account.description) == 20000 and result.account.description_characters == 50000
        assert "substr(portfolios.description" in " ".join(statements).lower()
        assert not any(word in " ".join(statements).lower() for word in (" insert ", " delete ", " update ", "create table"))
    finally:
        event.remove(data.engine, "before_cursor_execute", sql)


@pytest.mark.asyncio
async def test_database_and_bad_record_failures_are_safe_not_empty(data, monkeypatch):
    reads = PortfolioReads(data.sessions)
    def fail(*args, **kwargs): raise RuntimeError("PRIVATE_SYNTHETIC_DATABASE_DETAIL")
    monkeypatch.setattr(reads, "_get", fail)
    result = await reads.get(data.owner, None, data.portfolio)
    assert result.status == "unavailable" and result.account is None
    assert "PRIVATE" not in result.model_dump_json()
    with pytest.raises(ValueError): await reads.list(data.owner, None, True)
    with pytest.raises(ValueError): await reads.get(data.owner, None, "not-a-uuid")


@pytest.mark.asyncio
async def test_invalid_recorded_opening_cash_is_unavailable_not_zero(data):
    with data.sessions.begin() as db:
        db.get(PortfolioORM, data.portfolio).starting_cash = float("inf")
    reads = PortfolioReads(data.sessions)
    assert (await reads.list(data.owner, None)).status == "available"  # summary does not read cash
    result = await reads.get(data.owner, None, data.portfolio)
    assert result.status == "unavailable" and result.account is None
    assert result.issues == ["account_read_unavailable"]


def consent_review(data):
    consent = ConsentStore(data.sessions, data.store.settings, clock=lambda: data.clock[0])
    data.store.set_client_scopes(client_id=data.client, scopes=["connection:read", "portfolio:read"])
    request_id = consent.begin_authorization(client_id=data.client, redirect_uri=REDIRECT, resource=consent.settings.resource,
        scope="connection:read", state="synthetic", challenge=challenge_for(VERIFIER), browser="b"*43)
    view = consent.review(request_id=request_id, owner_id=data.owner, browser="b"*43)
    return consent, view, dict(request_id=request_id, owner_id=data.owner, browser="b"*43,
        csrf_token=view.csrf_token, approve=True, name="Synthetic Portfolio read", credential_version=browser_credential_version(data.owner, ""))


@pytest.mark.parametrize("all_accounts", [False, True])
def test_consent_explicit_selection_or_all_and_old_grants_unchanged(data, all_accounts):
    consent, view, args = consent_review(data)
    assert "portfolio:read" in view.available_scopes and "portfolio:read" not in view.scopes
    assert [a.id for a in view.portfolio_options] == [data.portfolio]
    assert not view.portfolio_has_more
    result = consent.decide(**args, scopes=["connection:read", "portfolio:read"],
        portfolio_ids=[] if all_accounts else [data.portfolio], all_portfolios=all_accounts)
    code = parse_qs(urlparse(result).query)["code"][0]
    pair = consent.redeem_code(code=code, client_id=data.client, resource=consent.settings.resource, redirect_uri=REDIRECT, verifier=VERIFIER)
    principal = consent.verify_access(pair.access_token, resource=consent.settings.resource)
    assert principal.portfolio_ids == (None if all_accounts else (data.portfolio,))
    with data.sessions() as db:
        assert "portfolio:read" not in db.get(OAuthGrant, data.grant).scopes


@pytest.mark.parametrize("selection", [
    {}, {"all_portfolios": True, "portfolio_ids": ["owned"]}, {"portfolio_ids": ["foreign"]},
    {"portfolio_ids": [str(uuid4())]}, {"portfolio_ids": ["owned"], "scopes": ["connection:read"]},
])
def test_consent_invalid_selection_commits_nothing_and_can_be_retried(data, selection):
    consent, view, args = consent_review(data)
    selection = {**selection}
    if "portfolio_ids" in selection:
        selection["portfolio_ids"] = [data.portfolio if x == "owned" else data.foreign if x == "foreign" else x for x in selection["portfolio_ids"]]
    selection.setdefault("scopes", ["connection:read", "portfolio:read"])
    with pytest.raises(OAuthError): consent.decide(**args, **selection)
    assert len(consent.list_grants(owner_id=data.owner)) == 1
    consent.decide(**args, scopes=["connection:read", "portfolio:read"], portfolio_ids=[data.portfolio])


def test_consent_choices_bounded_and_no_portfolio_metadata_without_client_ceiling(data):
    with data.sessions.begin() as db:
        db.add_all([PortfolioORM(user_id=data.owner, name="Synthetic account") for _ in range(101)])
    consent, view, args = consent_review(data)
    assert len(view.portfolio_options) == 100 and view.portfolio_has_more
    data.store.set_client_scopes(client_id=data.client, scopes=["connection:read"])
    view = consent.review(request_id=args["request_id"], owner_id=data.owner, browser=args["browser"])
    assert not view.portfolio_options and not view.portfolio_has_more and "portfolio:read" not in view.available_scopes


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["restriction", "ownership", "revocation"])
async def test_in_flight_results_withheld_after_account_authority_changes(data, monkeypatch, change):
    from backend.services.oauth.runtime import build_runtime
    from backend.agent_tools import permissions
    from mcp.server.mcpserver.exceptions import ToolError
    data.store.set_client_scopes(client_id=data.client, scopes=["connection:read", "portfolio:read"])
    grant = data.store.create_grant(owner_id=data.owner, client_id=data.client, name="Read", scopes=["connection:read", "portfolio:read"], portfolio_ids=[data.portfolio])
    pair = redeem(data, issue(data, grant_id=grant))
    monkeypatch.setattr(permissions, "get_access_token", lambda: SimpleNamespace(token=pair.access_token))
    original = PortfolioReads.get
    async def get_then_change(self, *args, **kwargs):
        result = await original(self, *args, **kwargs)
        assert result.account is not None
        with data.sessions.begin() as db:
            if change == "restriction": db.get(OAuthGrant, grant).portfolio_ids = []
            elif change == "ownership": db.execute(update(PortfolioORM).where(PortfolioORM.id == data.portfolio).values(user_id=data.other))
            else: db.get(OAuthGrant, grant).revoked_at = data.clock[0]
        return result
    monkeypatch.setattr(PortfolioReads, "get", get_then_change)
    server = build_runtime(data.sessions, data.store.settings).mcp
    with pytest.raises(ToolError) as error:
        await server.call_tool("portfolio_get", {"portfolio_id": data.portfolio})
    assert "Owned" not in str(error.value)


def test_delivery_checks_restrict_future_accounts_unless_all_explicit(data):
    data.store.set_client_scopes(client_id=data.client, scopes=["connection:read", "portfolio:read"])
    for selected in ([data.portfolio], None, []):
        grant = data.store.create_grant(owner_id=data.owner, client_id=data.client, name="Read", scopes=["connection:read", "portfolio:read"], portfolio_ids=selected)
        pair = redeem(data, issue(data, grant_id=grant))
        scope = "all_owned_current_and_future" if selected is None else "selected_owned"
        with data.sessions.begin() as db:
            row = PortfolioORM(user_id=data.owner, name="Created later"); db.add(row); db.flush(); new_id = row.id
        assert data.store.verify_portfolio_delivery(pair.access_token, portfolio_ids=[new_id], account_scope=scope) is (selected is None)
        assert not data.store.verify_portfolio_delivery(pair.access_token, portfolio_ids=[data.foreign], account_scope=scope)


@pytest.mark.asyncio
async def test_delivery_database_failure_does_not_expose_exception_text(data, monkeypatch):
    from backend.services.oauth.runtime import build_runtime
    from backend.agent_tools import permissions
    from mcp.server.mcpserver.exceptions import ToolError
    data.store.set_client_scopes(client_id=data.client, scopes=["connection:read", "portfolio:read"])
    grant = data.store.create_grant(owner_id=data.owner, client_id=data.client, name="Read", scopes=["connection:read", "portfolio:read"], portfolio_ids=[data.portfolio])
    pair = redeem(data, issue(data, grant_id=grant))
    monkeypatch.setattr(permissions, "get_access_token", lambda: SimpleNamespace(token=pair.access_token))
    server = build_runtime(data.sessions, data.store.settings).mcp
    def fail(*args, **kwargs): raise RuntimeError("PRIVATE_SYNTHETIC_DATABASE_DETAIL")
    monkeypatch.setattr(server.grant_store, "verify_portfolio_delivery", fail)
    with pytest.raises(ToolError) as error:
        await server.call_tool("portfolio_get", {"portfolio_id": data.portfolio})
    assert "PRIVATE" not in str(error.value) and "could not be confirmed" in str(error.value)

"""Portfolio APIs expose one shared base-currency accounting result."""
from __future__ import annotations

from datetime import date, datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.api.routes import portfolios as portfolio_routes
from backend.main import app

pytestmark = pytest.mark.usefixtures("isolated_portfolio_http_db")


def test_invalid_native_opening_amount_stays_unavailable_in_list_and_detail():
    from backend.models import PortfolioORM
    client=TestClient(app);headers=_auth_headers(client)
    identity=client.post("/api/portfolios",headers=headers,json={"name":"Synthetic invalid opening","starting_cash":100}).json()["id"]
    with app.state.db_session_factory.begin() as db:db.get(PortfolioORM,identity).starting_cash=float("inf")
    listing=client.get("/api/portfolios",headers=headers)
    detail=client.get(f"/api/portfolios/{identity}",headers=headers)
    assert listing.status_code==detail.status_code==200
    item=next(row for row in listing.json()["items"] if row["id"]==identity)
    for row in (item,detail.json()):
        assert row["starting_cash"] is None and row["cash_balance"] is None
        assert row["opening_cash_origin"]["origin_status"]=="unavailable" and row["opening_cash_origin"]["currency"] is None


def test_rest_consumers_use_recovered_evidence_without_exposing_private_repair_text(monkeypatch):
    from backend.models import PortfolioORM
    from backend.services.portfolio_cash_recovery import review_recovery, recover_opening_cash, RecoveryRequest
    from backend.tests.test_portfolio_opening_cash import fx
    async def rate(source,target,day=None):return fx(source,target,day,rate=1.2)
    monkeypatch.setattr(portfolio_routes.forex_service,"get_valuation_rate",rate)
    client=TestClient(app);headers=_auth_headers(client)
    identity=client.post("/api/portfolios",headers=headers,json={"name":"Synthetic recovered origin","starting_cash":100,"currency":"USD"}).json()["id"]
    with app.state.db_session_factory.begin() as db:
        row=db.get(PortfolioORM,identity)
        # Disposable fixture only: model a pre-capture account, never live data.
        row.opening_cash_recorded_amount=row.opening_cash_recorded_currency=row.opening_cash_recorded_at=None
        row.created_at=datetime(2026,1,1);db.flush()
        view=review_recovery(db,row.user_id,identity)
        recover_opening_cash(db,row.user_id,identity,operation_id="synthetic",actor="PRIVATE-ACTOR",
            request=RecoveryRequest(expected_revision=0,source_fingerprint=view["source_fingerprint"],
                currency="EUR",boundary_date=date(2026,1,2),provenance="PRIVATE-PROVENANCE",reason="PRIVATE-REASON"))
    path=f"/api/portfolios/{identity}"
    detail=client.get(path,headers=headers)
    analytics=client.get(path+"/analytics",headers=headers)
    listing=client.get("/api/portfolios",headers=headers)
    report=client.get("/api/portfolios/report",headers=headers,params={"portfolio_id":identity,"reporting_currency":"USD"})
    assert all(r.status_code==200 for r in (detail,analytics,listing,report))
    for payload in (detail.json(),analytics.json(),next(r for r in listing.json()["items"] if r["id"]==identity)):
        assert payload["cash_balance"]==120 and payload["accounting"]["opening_cash"]["origin_status"]=="recovered"
    assert report.json()["metrics"]["cash_balance"]["value"]==120
    assert all("PRIVATE" not in r.text for r in (detail,analytics,listing,report))
    assert client.patch(path,headers=headers,json={"currency":"EUR"}).status_code==409


def test_rest_consumers_use_captured_cash_unit_and_boundary_without_enabling_base_edits(monkeypatch):
    from backend.models import PortfolioORM
    from backend.tests.test_portfolio_opening_cash import fx
    calls=[]
    async def rate(source,target,day=None):
        calls.append((source,target,day));return fx(source,target,day)
    monkeypatch.setattr(portfolio_routes.forex_service,"get_valuation_rate",rate)
    client=TestClient(app);headers=_auth_headers(client)
    identity=client.post("/api/portfolios",headers=headers,json={"name":"Synthetic origin","starting_cash":100,"currency":"USD"}).json()["id"]
    path=f"/api/portfolios/{identity}"
    assert client.patch(path,headers=headers,json={"currency":"EUR"}).status_code==409
    # Model a documented original unit distinct from current settings. This is
    # fixture setup, not an available funded-base editing endpoint.
    with app.state.db_session_factory.begin() as db:
        row=db.get(PortfolioORM,identity);row.currency="EUR";row.created_at=datetime(2026,2,1)
        row.opening_cash_recorded_at=datetime(2026,1,1)
    detail=client.get(path,headers=headers).json()
    listing=next(row for row in client.get("/api/portfolios",headers=headers).json()["items"] if row["id"]==identity)
    analytics=client.get(path+"/analytics",headers=headers).json()
    report=client.get("/api/portfolios/report",headers=headers,params={"portfolio_id":identity,"reporting_currency":"EUR"}).json()
    assert detail["cash_balance"]==listing["cash_balance"]==analytics["cash_balance"]==report["metrics"]["cash_balance"]["value"]==80
    assert detail["net_liquidation_value"]==80 and analytics["annualized_return"]==0
    assert detail["accounting"]["opening_cash"]["native"]=={"amount":100,"currency":"USD"}
    assert detail["currency"]=="EUR" and detail["starting_cash"]==100
    assert detail["opening_cash_origin"]["currency"]=="USD" and detail["opening_cash_origin"]["origin_status"]=="recorded"
    assert listing["starting_cash"]==100 and listing["opening_cash_origin"]==detail["opening_cash_origin"]
    assert calls and all(call==("USD","EUR",date(2026,1,1)) for call in calls)
    with app.state.db_session_factory.begin() as db:
        row=db.get(PortfolioORM,identity);row.opening_cash_recorded_amount=200
    invalid=client.get(path,headers=headers).json()
    assert invalid["cash_balance"] is None and invalid["net_liquidation_value"] is None
    assert invalid["accounting"]["opening_cash"]["origin_issue"]=="opening_cash_origin_amount_mismatch"


def _auth_headers(client: TestClient) -> dict[str, str]:
    password = "pw-accounting-routes-12345"
    email = f"accounting-{uuid4().hex[:10]}@example.com"
    client.post("/api/auth/register", json={"email": email, "password": password, "role": "trader"})
    login = client.post("/api/auth/login", json={"email": email, "password": password})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _install_market_contract(monkeypatch: pytest.MonkeyPatch, *, degraded: bool = False) -> None:
    async def quote(symbol: str) -> dict:
        assert symbol == "SAP.DE"
        return {
            "current_price": 120,
            "currency": "EUR",
            "change_pct": 2,
            "sector": "Technology",
            "exchange": "XETRA",
        }

    async def rate(source: str, target: str, requested_date: date | None = None) -> dict:
        assert target == "USD"
        rates = {
            ("EUR", date(2026, 1, 2)): 1.1,
            ("EUR", None): 1.2,
            ("GBP", date(2026, 1, 3)): 1.3,
        }
        selected = rates[(source, requested_date)]
        return {
            "base_currency": source,
            "quote_currency": target,
            "rate": selected,
            "rate_at": datetime(2026, 1, 3, tzinfo=timezone.utc),
            "requested_date": requested_date,
            "source": "test",
            "source_symbol": f"{source}{target}",
            "freshness": "stale" if degraded else "historical" if requested_date else "current",
            "cache_status": "stale" if degraded else "fresh",
            "degraded": degraded,
            "degraded_reason": "test stale cache" if degraded else None,
        }

    monkeypatch.setattr(portfolio_routes, "fetch_stock_snapshot_coalesced", quote)
    monkeypatch.setattr(portfolio_routes.forex_service, "get_valuation_rate", rate)


def test_list_detail_and_analytics_share_converted_totals(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_market_contract(monkeypatch)
    client = TestClient(app)
    headers = _auth_headers(client)
    portfolio_id = client.post(
        "/api/portfolios",
        headers=headers,
        json={"name": "Mixed", "currency": "USD", "starting_cash": 1000},
    ).json()["id"]
    holding = client.post(
        f"/api/portfolios/{portfolio_id}/holdings",
        headers=headers,
        json={
            "symbol": "SAP.DE",
            "shares": 2,
            "cost_basis_per_share": 100,
            "currency": "EUR",
            "purchase_date": "2026-01-02",
        },
    )
    assert holding.status_code == 200, holding.text
    deposit = client.post(
        f"/api/portfolios/{portfolio_id}/transactions",
        headers=headers,
        json={"type": "deposit", "price": 500, "currency": "GBP", "date": "2026-01-03"},
    )
    assert deposit.status_code == 200, deposit.text

    detail = client.get(f"/api/portfolios/{portfolio_id}", headers=headers).json()
    listing = next(row for row in client.get("/api/portfolios", headers=headers).json()["items"] if row["id"] == portfolio_id)
    analytics = client.get(f"/api/portfolios/{portfolio_id}/analytics", headers=headers).json()

    expected = {
        "total_value": 288,
        "cash_balance": 1430,
        "net_liquidation_value": 1718,
    }
    for payload in (detail, listing, analytics):
        for key, value in expected.items():
            assert payload[key] == pytest.approx(value)
    assert detail["total_cost"] == pytest.approx(220)
    assert analytics["unrealized_pnl"] == pytest.approx(68)
    assert analytics["accounting"]["status"] == "complete"
    assert analytics["accounting"]["base_currency"] == "USD"
    assert analytics["accounting"]["holdings"][0]["market_value_native"] == {
        "amount": 240,
        "currency": "EUR",
    }
    assert listing["accounting"]["status"] == "complete"


def test_unknown_legacy_currency_is_partial_not_assumed_base(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_market_contract(monkeypatch)
    client = TestClient(app)
    headers = _auth_headers(client)
    portfolio_id = client.post(
        "/api/portfolios",
        headers=headers,
        json={"name": "Legacy", "currency": "USD", "starting_cash": 1000},
    ).json()["id"]
    client.post(
        f"/api/portfolios/{portfolio_id}/holdings",
        headers=headers,
        json={"symbol": "SAP.DE", "shares": 1, "cost_basis_per_share": 100, "purchase_date": "2026-01-02"},
    )

    detail = client.get(f"/api/portfolios/{portfolio_id}", headers=headers).json()
    assert detail["accounting"]["status"] == "partial"
    assert detail["total_value"] == pytest.approx(144)
    assert detail["total_cost"] is None
    assert detail["cash_balance"] is None
    assert detail["net_liquidation_value"] is None
    assert {row["code"] for row in detail["accounting"]["issues"]} == {"currency_unknown"}


def test_stale_rates_keep_traceable_values_with_degraded_status(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_market_contract(monkeypatch, degraded=True)
    client = TestClient(app)
    headers = _auth_headers(client)
    portfolio_id = client.post(
        "/api/portfolios",
        headers=headers,
        json={"name": "Stale", "currency": "USD", "starting_cash": 1000},
    ).json()["id"]
    client.post(
        f"/api/portfolios/{portfolio_id}/holdings",
        headers=headers,
        json={"symbol": "SAP.DE", "shares": 1, "cost_basis_per_share": 100, "currency": "EUR", "purchase_date": "2026-01-02"},
    )

    detail = client.get(f"/api/portfolios/{portfolio_id}", headers=headers).json()
    assert detail["accounting"]["status"] == "degraded"
    assert detail["total_value"] == pytest.approx(144)
    assert detail["accounting"]["issues"] == []
    assert detail["accounting"]["degraded_reasons"] == ["test stale cache"]

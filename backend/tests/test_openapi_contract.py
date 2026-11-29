from __future__ import annotations

from backend.main import app


def test_password_changes_require_bearer_and_unverified_recovery_is_retired() -> None:
    schema = app.openapi()
    change = schema["paths"]["/api/auth/change-password"]["post"]
    assert change["security"] == [{"HTTPBearer": []}]
    assert {"204", "400", "401", "403", "409"} <= set(change["responses"])
    payload = schema["components"]["schemas"]["ChangePasswordRequest"]
    assert payload["additionalProperties"] is False
    assert set(payload["required"]) == {"current_password", "new_password"}
    retired = schema["paths"]["/api/auth/forgot-access"]["post"]
    assert retired["deprecated"] is True
    assert "410" in retired["responses"]
    assert "requestBody" not in retired


def test_openapi_describes_middleware_bearer_auth() -> None:
    operation = app.openapi()["paths"]["/api/charts/volume-profile/{symbol}"]["get"]

    assert operation["security"] == [{"HTTPBearer": []}]
    assert operation["x-openterminalui-auth"] == {
        "scheme": "bearer",
        "permission": "user",
    }


def test_openapi_describes_api_key_permissions() -> None:
    schema = app.openapi()
    read_operation = schema["paths"]["/api/v1/quote/{symbol}"]["get"]
    write_operation = schema["paths"]["/api/v1/notes/external"]["put"]

    assert schema["components"]["securitySchemes"]["XAPIKey"] == {
        "type": "apiKey",
        "in": "header",
        "name": "X-API-Key",
    }
    assert read_operation["security"] == [{"XAPIKey": []}]
    assert read_operation["x-openterminalui-auth"]["permission"] == "read"
    assert write_operation["security"] == [{"XAPIKey": []}]
    assert write_operation["x-openterminalui-auth"]["permission"] == "read_write"


def test_openapi_marks_exempt_routes_as_public() -> None:
    schema = app.openapi()

    assert schema["paths"]["/health"]["get"]["security"] == []
    assert schema["paths"]["/api/auth/login"]["post"]["security"] == []
    assert schema["paths"]["/api/v1/crypto/search"]["get"]["security"] == []


def test_comparison_briefing_evidence_is_mounted_and_bearer_scoped() -> None:
    schema = app.openapi()
    operation = schema["paths"]["/api/market-context/briefing-evidence"]["post"]
    assert operation["security"] == [{"HTTPBearer": []}]
    assert operation["x-openterminalui-auth"] == {"scheme": "bearer", "permission": "user"}
    assert "504" in operation["responses"]
    request = schema["components"]["schemas"]["ComparisonBriefingEvidenceRequest"]
    assert request["additionalProperties"] is False
    assert set(request["properties"]) == {"anchor", "comparisons", "period"}


def test_comparison_briefing_generation_and_stream_contracts() -> None:
    schema = app.openapi()
    for path in ("/api/market-context/briefing", "/api/market-context/briefing/stream"):
        operation = schema["paths"][path]["post"]
        assert operation["security"] == [{"HTTPBearer": []}]
        assert operation["x-openterminalui-auth"] == {"scheme": "bearer", "permission": "user"}
    stream = schema["paths"]["/api/market-context/briefing/stream"]["post"]
    assert set(stream["responses"]["200"]["content"]) == {"application/x-ndjson"}
    result = schema["components"]["schemas"]["ComparisonBriefingResult"]
    assert result["properties"]["citation_validation"]["const"] == "references_only_not_fact_checked"
    statement = schema["components"]["schemas"]["BriefingStatement"]
    assert statement["additionalProperties"] is False
    assert set(statement["required"]) == {"text", "citation_ids"}


def test_mutual_fund_private_routes_require_bearer_and_reject_owner_injection() -> None:
    schema = app.openapi()
    for path, method in [("/api/mutual-funds/portfolio", "get"), ("/api/mutual-funds/portfolio/add", "post"), ("/api/mutual-funds/portfolio/{holding_id}", "delete")]:
        assert schema["paths"][path][method]["security"] == [{"HTTPBearer": []}]
    request = schema["components"]["schemas"]["PortfolioMutualFundCreate"]
    assert request["additionalProperties"] is False
    assert "user_id" not in request["properties"]

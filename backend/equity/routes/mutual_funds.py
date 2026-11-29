from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

from backend.api.deps import get_db
from backend.auth.deps import get_current_user
from backend.models.user import User
from backend.db.models import PortfolioMutualFundHolding
from backend.equity.services.mutual_funds import MutualFundPerformance, mutual_fund_service

router = APIRouter(prefix="/api/mutual-funds", tags=["mutual-funds"])


class PortfolioMutualFund(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    id: str
    scheme_code: int
    scheme_name: str
    fund_house: str
    category: str
    units: float
    avg_nav: float
    current_nav: float
    invested_amount: float
    current_value: float
    pnl: float
    pnl_pct: float
    xirr: Optional[float] = None
    sip_transactions: list[dict[str, Any]] = Field(default_factory=list)
    added_at: str


class PortfolioMutualFundCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    scheme_code: int = Field(gt=0)
    scheme_name: str = Field(min_length=1, max_length=256)
    fund_house: Optional[str] = Field(default=None, max_length=128)
    category: Optional[str] = Field(default=None, max_length=128)
    units: float = Field(gt=0)
    avg_nav: float = Field(gt=0)
    xirr: Optional[float] = None
    sip_transactions: list[dict[str, Any]] = Field(default_factory=list)

    @field_validator("units", "avg_nav", "xirr", mode="before")
    @classmethod
    def reject_nonfinite_json(cls, value):
        # Avoid non-standard JSON NaN/Infinity leaking into a validation-error
        # response that itself cannot be JSON-encoded by Starlette.
        if isinstance(value, float) and not math.isfinite(value):
            raise HTTPException(status_code=422, detail="Holding numeric inputs must be finite")
        return value


@router.get("/search")
async def search_funds(q: str = Query(default=""), category: Optional[str] = None) -> dict[str, list[dict[str, Any]]]:
    funds = await mutual_fund_service.search_funds(q, category)
    sample = funds[:8]
    perfs = await mutual_fund_service.compare_funds([x.scheme_code for x in sample], period="1y") if sample else []
    perf_map = {x.scheme_code: x for x in perfs if isinstance(x, MutualFundPerformance)}
    return {
        "items": [
            {
                **fund.model_dump(),
                "returns_1y": perf_map.get(fund.scheme_code).returns_1y if perf_map.get(fund.scheme_code) else None,
            }
            for fund in funds
        ]
    }


@router.get("/compare")
async def compare_funds(codes: str, period: str = "1y") -> dict[str, Any]:
    scheme_codes: list[int] = []
    for raw in (codes or "").split(","):
        value = raw.strip()
        if value.isdigit():
            scheme_codes.append(int(value))
    if not scheme_codes:
        raise HTTPException(status_code=400, detail="Provide at least one valid scheme code in 'codes'")

    perf = await mutual_fund_service.compare_funds(scheme_codes, period=period)
    normalized = await mutual_fund_service.get_normalized_history(scheme_codes, period=period)
    return {
        "period": period,
        "funds": [x.model_dump() for x in perf],
        "normalized": normalized,
    }


@router.get("/top/{category}")
async def get_top_funds(category: str, sort_by: str = "returns_1y", limit: int = 20) -> dict[str, list[dict[str, Any]]]:
    rows = await mutual_fund_service.get_top_funds_by_category(category, sort_by=sort_by, limit=limit)
    return {"items": [x.model_dump() for x in rows]}


@router.get("/{scheme_code}/performance")
async def get_fund_performance(scheme_code: int) -> dict[str, Any]:
    try:
        out = await mutual_fund_service.get_fund_performance(scheme_code)
        return out.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{scheme_code}/nav-history")
async def get_fund_nav_history(scheme_code: int) -> dict[str, Any]:
    try:
        out = await mutual_fund_service.get_fund_nav_history(scheme_code)
        return out.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/rankings")
async def get_category_rankings(category: str = Query(...)) -> dict[str, Any]:
    rankings = await mutual_fund_service.get_category_rankings(category)
    return {"items": rankings}


@router.get("/{scheme_code}/rolling-returns")
async def get_rolling_returns(scheme_code: int, window: int = 3) -> dict[str, Any]:
    returns = await mutual_fund_service.get_rolling_returns(scheme_code, window_years=window)
    return {"items": returns}


@router.get("/sip-calc")
def calculate_sip(
    monthly_amount: float = Query(..., gt=0),
    years: int = Query(..., gt=0),
    expected_return: float = Query(..., gt=0)
) -> dict[str, Any]:
    return mutual_fund_service.calculate_sip(monthly_amount, years, expected_return)


@router.get("/overlap")
async def get_fund_overlap(codes: str = Query(...)) -> dict[str, Any]:
    scheme_codes = [int(c) for c in codes.split(",") if c.strip().isdigit()]
    if not scheme_codes:
        raise HTTPException(status_code=400, detail="Provide valid 'codes' as comma separated integers.")
    return await mutual_fund_service.get_fund_overlap(scheme_codes)


def _to_portfolio_payload(row: PortfolioMutualFundHolding, current_nav: float) -> PortfolioMutualFund:
    invested = float(row.units) * float(row.avg_nav)
    current_value = float(row.units) * float(current_nav)
    pnl = current_value - invested
    pnl_pct = (pnl / invested) * 100.0 if invested > 0 else 0.0
    sip: list[dict[str, Any]] = []
    try:
        parsed = json.loads(row.sip_transactions or "[]")
        if isinstance(parsed, list):
            sip = [x for x in parsed if isinstance(x, dict)]
    except Exception:
        sip = []
    return PortfolioMutualFund(
        id=row.id,
        scheme_code=row.scheme_code,
        scheme_name=row.scheme_name,
        fund_house=row.fund_house or "",
        category=row.category or "",
        units=float(row.units),
        avg_nav=float(row.avg_nav),
        current_nav=float(current_nav),
        invested_amount=invested,
        current_value=current_value,
        pnl=pnl,
        pnl_pct=pnl_pct,
        xirr=row.xirr,
        sip_transactions=sip,
        added_at=row.added_at,
    )


async def _current_nav_or_cost(row: PortfolioMutualFundHolding) -> float:
    try:
        perf = await mutual_fund_service.get_fund_performance(row.scheme_code)
        nav = float(perf.current_nav)
        if math.isfinite(nav) and nav > 0:
            return nav
    except Exception:
        pass
    # Retain the existing cost fallback; valuation provenance is separate work.
    return float(row.avg_nav)


@router.post("/portfolio/add")
async def add_fund_to_portfolio(
    fund: PortfolioMutualFundCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Create a holding owned only by the signed-in account."""
    row = PortfolioMutualFundHolding(
        user_id=current_user.id,
        id=str(uuid4()),
        scheme_code=int(fund.scheme_code),
        scheme_name=fund.scheme_name.strip(),
        fund_house=(fund.fund_house or "").strip(),
        category=(fund.category or "").strip(),
        units=float(fund.units),
        avg_nav=float(fund.avg_nav),
        xirr=fund.xirr,
        sip_transactions=json.dumps(fund.sip_transactions or []),
        added_at=datetime.now(timezone.utc).isoformat(),
    )
    # All provider work and output validation precede the write. After commit
    # there is no valuation lookup/refresh that can turn success into a 500.
    response = {"status": "created", "holding": _to_portfolio_payload(row, await _current_nav_or_cost(row)).model_dump()}
    try:
        # SIP metadata is arbitrary JSON: model float constraints do not cover
        # nested Any values. Match the HTTP renderer before committing as well.
        json.dumps(response, allow_nan=False, ensure_ascii=False).encode("utf-8")
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail="Holding metadata must contain valid UTF-8 text and finite JSON numbers") from exc
    db.add(row)
    db.commit()
    return response


@router.get("/portfolio")
async def get_portfolio_funds(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
) -> dict[str, Any]:
    """List only the signed-in account's holdings; unassigned legacy rows stay hidden."""
    rows = db.query(PortfolioMutualFundHolding).filter(PortfolioMutualFundHolding.user_id == current_user.id).all()
    out: list[PortfolioMutualFund] = []
    for row in rows:
        out.append(_to_portfolio_payload(row, await _current_nav_or_cost(row)))

    total_invested = sum(x.invested_amount for x in out)
    total_value = sum(x.current_value for x in out)
    total_pnl = total_value - total_invested
    total_pnl_pct = (total_pnl / total_invested) * 100.0 if total_invested > 0 else 0.0
    return {
        "items": [x.model_dump() for x in out],
        "summary": {
            "total_invested": total_invested,
            "total_current_value": total_value,
            "total_pnl": total_pnl,
            "total_pnl_pct": total_pnl_pct,
        },
    }


@router.delete("/portfolio/{holding_id}")
async def remove_fund_from_portfolio(
    holding_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Delete only an owned row; missing, foreign and unassigned IDs all return 404."""
    row = db.query(PortfolioMutualFundHolding).filter(
        PortfolioMutualFundHolding.id == holding_id,
        PortfolioMutualFundHolding.user_id == current_user.id,
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Holding not found")
    db.delete(row)
    db.commit()
    return {"status": "deleted", "id": holding_id}


@router.get("/{scheme_code}")
async def get_fund_details(scheme_code: int) -> dict[str, Any]:
    try:
        details = await mutual_fund_service.get_fund_meta(scheme_code)
        hist = await mutual_fund_service.get_fund_nav_history(scheme_code)
        perf = await mutual_fund_service.get_fund_performance(scheme_code)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "fund": details.model_dump() if details else None,
        "nav_history": hist.model_dump(),
        "performance": perf.model_dump(),
    }

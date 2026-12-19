"""Synthetic trade-review demonstration. Not a production or multi-tenant API."""

from collections.abc import Iterator
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

import pycountry
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import engine
from app.demo_models import Approval, CheckResult, Preflight, Trade, TradeVersion

router = APIRouter(prefix="/demo", tags=["synthetic demo"])


def get_session() -> Iterator[Session]:
    with Session(engine, expire_on_commit=False) as session:
        yield session


Database = Annotated[Session, Depends(get_session)]
ShortText = Annotated[str, Field(min_length=1, max_length=160)]


class TradeData(BaseModel):
    model_config = ConfigDict(from_attributes=True, str_strip_whitespace=True)

    buyer: ShortText
    supplier: ShortText
    origin_country: str
    destination_country: str
    product: ShortText
    hs_code: str | None = Field(default=None, max_length=6)
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    currency: str
    beneficiary_reference: str | None = Field(default=None, max_length=100)

    @field_validator("origin_country", "destination_country")
    @classmethod
    def country_code(cls, value: str) -> str:
        code = value.upper()
        if pycountry.countries.get(alpha_2=code) is None:
            raise ValueError("Use an ISO 3166-1 alpha-2 country code")
        return code

    @field_validator("currency")
    @classmethod
    def currency_code(cls, value: str) -> str:
        code = value.upper()
        if pycountry.currencies.get(alpha_3=code) is None:
            raise ValueError("Use an ISO 4217 currency code")
        return code


class TradeUpdate(BaseModel):
    expected_version: int = Field(gt=0)
    trade: TradeData


class ApprovalRequest(BaseModel):
    preflight_id: UUID
    decision: Literal["approved", "rejected"]


def require_trade(session: Session, trade_id: UUID, *, lock: bool = False) -> Trade:
    trade = session.get(Trade, trade_id, with_for_update=lock)
    if trade is None:
        raise HTTPException(404, "Trade not found")
    return trade


def trade_view(trade: Trade, version: TradeVersion) -> dict:
    return {
        "id": trade.id,
        "version": version.version,
        "trade": TradeData.model_validate(version).model_dump(mode="json"),
        "created_at": version.created_at,
    }


@router.post("/trades", status_code=201)
def create_trade(data: TradeData, session: Database) -> dict:
    trade = Trade(current_version=1)
    session.add(trade)
    session.flush()
    version = TradeVersion(trade_id=trade.id, version=1, **data.model_dump())
    session.add(version)
    session.commit()
    return trade_view(trade, version)


@router.get("/trades/{trade_id}")
def get_trade(trade_id: UUID, session: Database) -> dict:
    trade = require_trade(session, trade_id)
    version = session.get(TradeVersion, (trade_id, trade.current_version))
    return trade_view(trade, version)


@router.put("/trades/{trade_id}")
def update_trade(trade_id: UUID, data: TradeUpdate, session: Database) -> dict:
    trade = require_trade(session, trade_id, lock=True)
    if trade.current_version != data.expected_version:
        raise HTTPException(409, "Trade version has changed")
    trade.current_version += 1
    version = TradeVersion(
        trade_id=trade_id, version=trade.current_version, **data.trade.model_dump()
    )
    session.add(version)
    session.commit()
    return trade_view(trade, version)


@router.get("/trades/{trade_id}/versions")
def trade_versions(trade_id: UUID, session: Database) -> list[dict]:
    trade = require_trade(session, trade_id)
    versions = session.scalars(
        select(TradeVersion).where(TradeVersion.trade_id == trade_id).order_by(TradeVersion.version)
    )
    return [trade_view(trade, version) for version in versions]


@router.post("/trades/{trade_id}/preflights", status_code=201)
def run_preflight(trade_id: UUID, session: Database) -> dict:
    trade = require_trade(session, trade_id, lock=True)
    version = session.get(TradeVersion, (trade_id, trade.current_version))
    checks = [
        ("international_route", version.origin_country != version.destination_country,
         "Origin and destination must differ for this demo."),
        ("hs_code", bool(version.hs_code and len(version.hs_code) == 6 and version.hs_code.isdigit()),
         "Provide a six-digit HS code."),
        ("beneficiary_reference", bool(version.beneficiary_reference),
         "Provide a demonstration beneficiary reference."),
    ]
    run = Preflight(trade_id=trade_id, version=version.version, eligible=all(c[1] for c in checks))
    session.add(run)
    session.flush()
    for name, passed, explanation in checks:
        session.add(CheckResult(preflight_id=run.id, name=name, passed=passed, explanation=explanation))
    session.commit()
    return {
        "id": run.id, "trade_id": trade_id, "version": run.version, "eligible": run.eligible,
        "checks": [{"name": n, "passed": p, "explanation": e} for n, p, e in checks],
        "created_at": run.created_at,
    }


@router.post("/trades/{trade_id}/approvals", status_code=201)
def record_approval(trade_id: UUID, data: ApprovalRequest, session: Database) -> dict:
    trade = require_trade(session, trade_id, lock=True)
    run = session.get(Preflight, data.preflight_id)
    if run is None or run.trade_id != trade_id:
        raise HTTPException(404, "Preflight not found for this trade")
    if run.version != trade.current_version:
        raise HTTPException(409, "Preflight belongs to an outdated trade version")
    if data.decision == "approved" and not run.eligible:
        raise HTTPException(409, "Preflight is not eligible for approval")
    approval = Approval(preflight_id=run.id, decision=data.decision)
    session.add(approval)
    session.commit()
    return {
        "id": approval.id, "preflight_id": run.id, "trade_id": trade_id,
        "version": run.version, "decision": approval.decision, "created_at": approval.created_at,
    }


@router.get("/trades/{trade_id}/history")
def trade_history(trade_id: UUID, session: Database) -> list[dict]:
    require_trade(session, trade_id)
    versions = session.scalars(select(TradeVersion).where(TradeVersion.trade_id == trade_id))
    runs = session.scalars(select(Preflight).where(Preflight.trade_id == trade_id))
    approvals = session.execute(
        select(Approval, Preflight.version).join(Preflight).where(Preflight.trade_id == trade_id)
    )
    events = [{"type": "trade_version", "version": v.version, "at": v.created_at} for v in versions]
    events.extend({"type": "preflight", "id": r.id, "version": r.version,
                   "eligible": r.eligible, "at": r.created_at} for r in runs)
    events.extend({"type": "approval", "id": a.id, "version": v,
                   "decision": a.decision, "at": a.created_at} for a, v in approvals)
    return sorted(events, key=lambda event: event["at"])

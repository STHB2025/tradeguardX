"""Synthetic Beacon endpoints backed only by the mock transaction provider."""

from collections.abc import Iterator
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.beacon.providers import TransactionProvider, select_beacon_provider
from app.beacon.service import acknowledge_event, event_history, get_beacon_status, refresh_beacon
from app.core.config import get_settings
from app.core.database import engine

router = APIRouter(prefix="/v1/beacon", tags=["Beacon demo"])
Scenario = Literal["green", "amber", "red", "empty", "stale", "unavailable", "duplicate"]


def get_beacon_session() -> Iterator[Session]:
    with Session(engine, expire_on_commit=False) as session:
        yield session


def get_mock_provider(scenario: Scenario = "green") -> TransactionProvider:
    return select_beacon_provider(
        scenario=scenario,
        investec_adapter_enabled=get_settings().investec_sandbox_adapter_enabled,
    )


Database = Annotated[Session, Depends(get_beacon_session)]
Provider = Annotated[TransactionProvider, Depends(get_mock_provider)]


class AcknowledgeRequest(BaseModel):
    event_id: UUID


@router.get("/status")
def beacon_status(session: Database) -> dict:
    return get_beacon_status(session)


@router.post("/refresh")
def beacon_refresh(session: Database, provider: Provider) -> dict:
    return refresh_beacon(session, provider)


@router.get("/events")
def beacon_events(
    session: Database,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[dict]:
    return event_history(session, limit)


@router.post("/acknowledge")
def beacon_acknowledge(data: AcknowledgeRequest, session: Database) -> dict:
    try:
        result = acknowledge_event(session, data.event_id)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    return {**result, "payment_approved": False, "payment_released": False}

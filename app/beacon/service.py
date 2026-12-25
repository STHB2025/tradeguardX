"""Beacon normalization, synthetic status rules and durable event handling."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.beacon.models import BeaconAcknowledgement, BeaconEvent, BeaconPollState
from app.beacon.providers import ProviderUnavailable, TransactionProvider

AMBER_THRESHOLD = Decimal("1000")
RED_THRESHOLD = Decimal("10000")
MAX_DATA_AGE = timedelta(minutes=15)


class BeaconState(StrEnum):
    GREEN = "GREEN"
    AMBER = "AMBER"
    RED = "RED"
    UNKNOWN = "UNKNOWN"


def refresh_beacon(session: Session, provider: TransactionProvider) -> dict:
    now = datetime.now(timezone.utc)
    try:
        batch = provider.get_transactions()
    except ProviderUnavailable:
        poll = session.get(BeaconPollState, 1)
        if poll is None:
            poll = BeaconPollState(id=1, provider_available=False, refreshed_at=now)
            session.add(poll)
        else:
            poll.provider_available = False
            poll.refreshed_at = now
        session.commit()
        return get_beacon_status(session, now=now)

    latest: BeaconEvent | None = None
    for transaction in batch.transactions:
        values = {
            "provider": provider.provider_name,
            "provider_event_ref": transaction.provider_event_ref,
            "amount": transaction.amount,
            "currency": transaction.currency.upper(),
            "transaction_type": transaction.transaction_type,
            "occurred_at": transaction.occurred_at,
            "description": transaction.description,
            "source_environment": batch.source_environment,
        }
        session.execute(
            insert(BeaconEvent)
            .values(**values)
            .on_conflict_do_nothing(constraint="uq_beacon_provider_event")
        )
        event = session.scalar(select(BeaconEvent).where(
            BeaconEvent.provider == provider.provider_name,
            BeaconEvent.provider_event_ref == transaction.provider_event_ref,
        ))
        if latest is None or event.occurred_at > latest.occurred_at:
            latest = event

    poll = session.get(BeaconPollState, 1)
    if poll is None:
        poll = BeaconPollState(id=1, provider_available=True, refreshed_at=now)
        session.add(poll)
    poll.provider_available = True
    poll.refreshed_at = now
    poll.source_as_of = batch.as_of
    poll.latest_event_id = latest.id if latest else None
    session.commit()
    return get_beacon_status(session, now=now)


def state_for(event: BeaconEvent) -> tuple[BeaconState, str]:
    """Apply illustrative raw-amount thresholds to synthetic demo events."""
    if event.transaction_type.lower() != "debit":
        return BeaconState.GREEN, "No demo debit alert condition detected."
    if event.amount >= RED_THRESHOLD:
        return BeaconState.RED, "Synthetic demo amount reached the red review threshold."
    if event.amount >= AMBER_THRESHOLD:
        return BeaconState.AMBER, "Synthetic demo amount requires additional review."
    return BeaconState.GREEN, "No synthetic demo alert condition detected."


def get_beacon_status(session: Session, *, now: datetime | None = None) -> dict:
    checked_at = now or datetime.now(timezone.utc)
    poll = session.get(BeaconPollState, 1)
    if poll is None:
        return _unknown("No transaction refresh has completed.", None, None)
    if not poll.provider_available:
        return _unknown("Transaction provider is unavailable.", poll.latest_event_id, poll.source_as_of)
    if poll.source_as_of is None:
        return _unknown("Provider did not supply a data timestamp.", poll.latest_event_id, None)
    if checked_at - poll.source_as_of > MAX_DATA_AGE:
        return _unknown("Transaction data is stale.", poll.latest_event_id, poll.source_as_of)
    if poll.latest_event_id is None:
        return _unknown("No transaction data is available.", None, poll.source_as_of)

    event = session.get(BeaconEvent, poll.latest_event_id)
    if event is None:
        return _unknown("The latest transaction record is unavailable.", poll.latest_event_id, poll.source_as_of)
    state, message = state_for(event)
    acknowledgement = session.scalar(select(BeaconAcknowledgement).where(
        BeaconAcknowledgement.event_id == event.id
    ))
    return {
        "state": state.value,
        "message": message,
        "event_id": event.id,
        "timestamp": poll.source_as_of,
        "source_environment": event.source_environment,
        "acknowledgement_required": state in (BeaconState.AMBER, BeaconState.RED) and acknowledgement is None,
        "acknowledged": acknowledgement is not None,
    }


def acknowledge_event(session: Session, event_id) -> dict:
    existing = session.scalar(select(BeaconAcknowledgement).where(
        BeaconAcknowledgement.event_id == event_id
    ))
    if existing is not None:
        return {"event_id": existing.event_id, "acknowledged": True,
                "acknowledged_at": existing.acknowledged_at}
    status = get_beacon_status(session)
    if status["event_id"] != event_id or not status["acknowledgement_required"]:
        raise ValueError("This event does not currently require acknowledgement.")
    acknowledgement = BeaconAcknowledgement(event_id=event_id)
    session.add(acknowledgement)
    session.commit()
    return {"event_id": acknowledgement.event_id, "acknowledged": True,
            "acknowledged_at": acknowledgement.acknowledged_at}


def event_history(session: Session, limit: int = 100) -> list[dict]:
    events = session.execute(
        select(BeaconEvent, BeaconAcknowledgement)
        .outerjoin(BeaconAcknowledgement, BeaconAcknowledgement.event_id == BeaconEvent.id)
        .order_by(BeaconEvent.occurred_at.desc())
        .limit(limit)
    )
    return [{
        "event_id": event.id,
        "amount": str(event.amount),
        "currency": event.currency,
        "transaction_type": event.transaction_type,
        "transaction_date": event.occurred_at,
        "description": event.description,
        "source_environment": event.source_environment,
        "processed_at": event.processed_at,
        "acknowledged": acknowledgement is not None,
        "acknowledged_at": acknowledgement.acknowledged_at if acknowledgement else None,
    } for event, acknowledgement in events]


def _unknown(message: str, event_id, timestamp) -> dict:
    return {
        "state": BeaconState.UNKNOWN.value,
        "message": message,
        "event_id": event_id,
        "timestamp": timestamp,
        "source_environment": "synthetic",
        "acknowledgement_required": False,
        "acknowledged": False,
    }

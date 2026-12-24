"""Beacon transaction, current refresh and seen-alert records."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.demo_models import Base


class BeaconEvent(Base):
    __tablename__ = "beacon_events"
    __table_args__ = (
        UniqueConstraint("provider", "provider_event_ref", name="uq_beacon_provider_event"),
        CheckConstraint("source_environment IN ('synthetic', 'sandbox')", name="ck_beacon_source"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    provider_event_ref: Mapped[str] = mapped_column(String(120), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    transaction_type: Mapped[str] = mapped_column(String(40), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(String(160))
    source_environment: Mapped[str] = mapped_column(String(16), nullable=False)
    processed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class BeaconPollState(Base):
    __tablename__ = "beacon_poll_state"
    __table_args__ = (CheckConstraint("id = 1", name="ck_beacon_single_poll_state"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    provider_available: Mapped[bool] = mapped_column(Boolean, nullable=False)
    refreshed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source_as_of: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    latest_event_id: Mapped[UUID | None] = mapped_column(ForeignKey("beacon_events.id"))


class BeaconAcknowledgement(Base):
    __tablename__ = "beacon_acknowledgements"
    __table_args__ = (UniqueConstraint("event_id", name="uq_beacon_ack_event"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(ForeignKey("beacon_events.id"), nullable=False)
    acknowledged_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

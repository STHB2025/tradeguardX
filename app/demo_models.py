"""Relational records for the synthetic, single-workspace demonstration."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Index, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Trade(Base):
    __tablename__ = "demo_trades"
    __table_args__ = (CheckConstraint("current_version > 0", name="ck_demo_trade_version"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    current_version: Mapped[int] = mapped_column(default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TradeVersion(Base):
    __tablename__ = "demo_trade_versions"
    __table_args__ = (
        CheckConstraint("version > 0", name="ck_demo_version_number"),
        CheckConstraint("amount > 0", name="ck_demo_amount_positive"),
    )

    trade_id: Mapped[UUID] = mapped_column(ForeignKey("demo_trades.id"), primary_key=True)
    version: Mapped[int] = mapped_column(primary_key=True)
    buyer: Mapped[str] = mapped_column(String(160))
    supplier: Mapped[str] = mapped_column(String(160))
    origin_country: Mapped[str] = mapped_column(String(2))
    destination_country: Mapped[str] = mapped_column(String(2))
    product: Mapped[str] = mapped_column(String(160))
    hs_code: Mapped[str | None] = mapped_column(String(6))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    currency: Mapped[str] = mapped_column(String(3))
    beneficiary_reference: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Preflight(Base):
    __tablename__ = "demo_preflights"
    __table_args__ = (
        ForeignKeyConstraint(
            ["trade_id", "version"], ["demo_trade_versions.trade_id", "demo_trade_versions.version"]
        ),
        Index("ix_demo_preflight_trade_version", "trade_id", "version"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    trade_id: Mapped[UUID]
    version: Mapped[int]
    eligible: Mapped[bool]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CheckResult(Base):
    __tablename__ = "demo_check_results"
    __table_args__ = (UniqueConstraint("preflight_id", "name"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    preflight_id: Mapped[UUID] = mapped_column(ForeignKey("demo_preflights.id"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    passed: Mapped[bool]
    explanation: Mapped[str] = mapped_column(String(240))


class Approval(Base):
    __tablename__ = "demo_approvals"
    __table_args__ = (CheckConstraint("decision IN ('approved', 'rejected')", name="ck_demo_decision"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    preflight_id: Mapped[UUID] = mapped_column(ForeignKey("demo_preflights.id"), index=True)
    decision: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

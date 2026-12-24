"""Provider contract and synthetic fixtures. No banking API client is included."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Literal, Protocol

import pycountry
from pydantic import BaseModel, ConfigDict, Field, field_validator

Source = Literal["synthetic", "sandbox"]


class ProviderUnavailable(Exception):
    """The configured transaction source did not return usable data."""


class ProviderTransaction(BaseModel):
    """Provider-neutral input before persistence in Beacon's normalized format."""

    model_config = ConfigDict(str_strip_whitespace=True)

    provider_event_ref: str = Field(min_length=1, max_length=120)
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    currency: str = Field(min_length=3, max_length=3)
    transaction_type: str = Field(min_length=1, max_length=40)
    occurred_at: datetime
    description: str | None = None
    source_environment: Source

    @field_validator("occurred_at")
    @classmethod
    def require_aware_timestamp(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("Transaction timestamp must include a timezone")
        return value.astimezone(timezone.utc)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        code = value.upper()
        if pycountry.currencies.get(alpha_3=code) is None:
            raise ValueError("Provider currency must be an ISO 4217 alpha-3 code")
        return code


class TransactionBatch(BaseModel):
    as_of: datetime
    source_environment: Source
    transactions: list[ProviderTransaction]

    @field_validator("as_of")
    @classmethod
    def require_aware_as_of(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("Provider timestamp must include a timezone")
        return value.astimezone(timezone.utc)


class TransactionProvider(Protocol):
    """Interface for a future, separately authorized transaction source."""

    def get_transactions(self) -> TransactionBatch: ...


class MockTransactionProvider:
    """Returns clearly synthetic fixtures or simulates an unavailable feed."""

    def __init__(self, scenario: str = "green") -> None:
        self.scenario = scenario

    def get_transactions(self) -> TransactionBatch:
        now = datetime.now(timezone.utc)
        if self.scenario == "unavailable":
            raise ProviderUnavailable("Synthetic provider is configured as unavailable")
        if self.scenario == "empty":
            return TransactionBatch(as_of=now, source_environment="synthetic", transactions=[])
        amount = {
            "green": Decimal("125.00"),
            "amber": Decimal("2500.00"),
            "red": Decimal("12500.00"),
            "stale": Decimal("125.00"),
        }.get(self.scenario)
        if amount is None:
            raise ProviderUnavailable("Unknown synthetic scenario")
        age = timedelta(hours=2) if self.scenario == "stale" else timedelta(minutes=1)
        transaction = ProviderTransaction(
            provider_event_ref=f"synthetic-{self.scenario}-001",
            amount=amount,
            currency="USD",
            transaction_type="debit",
            occurred_at=now - age,
            description=f"SYNTHETIC {self.scenario.upper()} demo transaction",
            source_environment="synthetic",
        )
        return TransactionBatch(
            as_of=now - timedelta(hours=2) if self.scenario == "stale" else now,
            source_environment="synthetic",
            transactions=[transaction],
        )

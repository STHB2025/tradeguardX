"""Provider contract and synthetic fixtures. No banking API client is included."""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Literal, Protocol

import pycountry
from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator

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

    provider_name: str

    def get_transactions(self) -> TransactionBatch: ...


class MockTransactionProvider:
    """Returns clearly synthetic fixtures or simulates an unavailable feed."""

    provider_name = "mock"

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


# These typed wire models follow the Private Banking examples in the Investec
# Developer Community API quick start. They describe data only; this module
# does not make HTTP requests or perform authentication.
class InvestecAccount(BaseModel):
    account_id: str = Field(validation_alias="accountId")
    account_number: str = Field(validation_alias="accountNumber")
    account_name: str = Field(validation_alias="accountName")
    reference_name: str = Field(validation_alias="referenceName")
    product_name: str = Field(validation_alias="productName")
    kyc_compliant: bool = Field(validation_alias="kycCompliant")
    profile_id: str = Field(validation_alias="profileId")


class InvestecAccountsData(BaseModel):
    accounts: list[InvestecAccount]


class InvestecLinks(BaseModel):
    self: str


class InvestecMeta(BaseModel):
    total_pages: int = Field(validation_alias=AliasChoices("totalPages", "total_pages"), ge=1)


class InvestecAccountsResponse(BaseModel):
    data: InvestecAccountsData
    links: InvestecLinks
    meta: InvestecMeta


class InvestecBalance(BaseModel):
    account_id: str = Field(validation_alias="accountId")
    current_balance: Decimal = Field(validation_alias="currentBalance")
    available_balance: Decimal = Field(validation_alias="availableBalance")
    currency: str = Field(min_length=3, max_length=3)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        code = value.upper()
        if pycountry.currencies.get(alpha_3=code) is None:
            raise ValueError("Investec currency must be an ISO 4217 alpha-3 code")
        return code


class InvestecBalanceResponse(BaseModel):
    data: InvestecBalance
    links: InvestecLinks
    meta: InvestecMeta


class InvestecTransaction(BaseModel):
    account_id: str = Field(validation_alias="accountId")
    transaction_direction: Literal["DEBIT", "CREDIT"] = Field(validation_alias="type")
    transaction_type: str | None = Field(default=None, validation_alias="transactionType")
    status: str
    description: str
    card_number: str | None = Field(default=None, validation_alias="cardNumber")
    posted_order: int = Field(validation_alias="postedOrder", ge=0)
    posting_date: date = Field(validation_alias="postingDate")
    value_date: date | None = Field(default=None, validation_alias="valueDate")
    action_date: date | None = Field(default=None, validation_alias="actionDate")
    transaction_date: date = Field(validation_alias="transactionDate")
    amount: Decimal = Field(ge=0)
    running_balance: Decimal = Field(validation_alias="runningBalance")


class InvestecTransactionsData(BaseModel):
    transactions: list[InvestecTransaction]


class InvestecTransactionsResponse(BaseModel):
    data: InvestecTransactionsData
    links: InvestecLinks
    meta: InvestecMeta


class InvestecProviderContract(Protocol):
    """Data contract for a future adapter. HTTP and OAuth are outside scope."""

    def list_accounts(self) -> InvestecAccountsResponse: ...

    def get_account_balance(self, account_id: str) -> InvestecBalanceResponse: ...

    def get_account_transactions(
        self,
        account_id: str,
        *,
        from_date: date | None = None,
        to_date: date | None = None,
    ) -> InvestecTransactionsResponse: ...


class MockInvestecProvider:
    """Investec-shaped fixtures for tests and demos; all values are synthetic."""

    provider_name = "investec_synthetic"

    def __init__(self, scenario: str = "green") -> None:
        self.scenario = scenario
        self._as_of = datetime.now(timezone.utc)

    def list_accounts(self) -> InvestecAccountsResponse:
        return InvestecAccountsResponse.model_validate({
            "data": {"accounts": [{
                "accountId": "SYNTHETIC-ACCOUNT-001",
                "accountNumber": "000000000001",
                "accountName": "Synthetic Demo Account",
                "referenceName": "TradeGuard Synthetic Fixture",
                "productName": "Synthetic Private Bank Account",
                "kycCompliant": True,
                "profileId": "SYNTHETIC-PROFILE-001",
            }]},
            "links": {"self": "synthetic://investec/accounts"},
            "meta": {"totalPages": 1},
        })

    def get_account_balance(self, account_id: str) -> InvestecBalanceResponse:
        if account_id != "SYNTHETIC-ACCOUNT-001":
            raise ProviderUnavailable("Synthetic account fixture was not found")
        return InvestecBalanceResponse.model_validate({
            "data": {
                "accountId": account_id,
                "currentBalance": "10000.00",
                "availableBalance": "9500.00",
                "currency": "ZAR",
            },
            "links": {"self": f"synthetic://investec/accounts/{account_id}/balance"},
            "meta": {"totalPages": 1},
        })

    def get_account_transactions(
        self,
        account_id: str,
        *,
        from_date: date | None = None,
        to_date: date | None = None,
    ) -> InvestecTransactionsResponse:
        if self.scenario == "unavailable":
            raise ProviderUnavailable("Synthetic Investec fixture is configured as unavailable")
        if account_id != "SYNTHETIC-ACCOUNT-001":
            raise ProviderUnavailable("Synthetic account fixture was not found")
        amount = {
            "green": Decimal("125.00"),
            "amber": Decimal("2500.00"),
            "red": Decimal("12500.00"),
            "stale": Decimal("125.00"),
            "duplicate": Decimal("2500.00"),
            "empty": None,
        }.get(self.scenario, None)
        if self.scenario not in {"green", "amber", "red", "stale", "duplicate", "empty", "unavailable"}:
            raise ProviderUnavailable("Unknown synthetic Investec scenario")

        tx_date = self._as_of.date() - timedelta(days=2 if self.scenario == "stale" else 0)
        items: list[dict] = []
        if amount is not None:
            row = {
                "accountId": account_id,
                "type": "DEBIT",
                "transactionType": "CardPurchases",
                "status": "POSTED",
                "description": f"SYNTHETIC {self.scenario.upper()} DEMO TRANSACTION",
                "cardNumber": "000000xxxxxx0001",
                "postedOrder": {
                    "green": 1001,
                    "amber": 1002,
                    "red": 1003,
                    "stale": 1004,
                    "duplicate": 1005,
                }[self.scenario],
                "postingDate": tx_date.isoformat(),
                "valueDate": tx_date.isoformat(),
                "actionDate": tx_date.isoformat(),
                "transactionDate": tx_date.isoformat(),
                "amount": str(amount),
                "runningBalance": "10000.00",
            }
            items = [row, dict(row)] if self.scenario == "duplicate" else [row]
        items = [
            item for item in items
            if (from_date is None or date.fromisoformat(item["transactionDate"]) >= from_date)
            and (to_date is None or date.fromisoformat(item["transactionDate"]) <= to_date)
        ]
        return InvestecTransactionsResponse.model_validate({
            "data": {"transactions": items},
            "links": {"self": f"synthetic://investec/accounts/{account_id}/transactions"},
            "meta": {"totalPages": 1},
        })

    def get_transactions(self) -> TransactionBatch:
        if self.scenario == "unavailable":
            raise ProviderUnavailable("Synthetic Investec fixture is configured as unavailable")
        response = self.get_account_transactions("SYNTHETIC-ACCOUNT-001")
        transactions: list[ProviderTransaction] = []
        for item in response.data.transactions:
            identity = f"{item.account_id}:{item.posted_order}:{item.posting_date.isoformat()}"
            occurred = datetime.combine(item.transaction_date, datetime.min.time(), timezone.utc)
            transactions.append(ProviderTransaction(
                provider_event_ref=identity,
                amount=item.amount,
                currency="ZAR",
                transaction_type="debit" if item.transaction_direction == "DEBIT" else "credit",
                occurred_at=occurred,
                description=item.description,
                source_environment="synthetic",
            ))
        stale = self.scenario == "stale"
        return TransactionBatch(
            as_of=self._as_of - timedelta(hours=2) if stale else self._as_of,
            source_environment="synthetic",
            transactions=transactions,
        )


class InactiveInvestecProvider:
    """Placeholder selected only when the future adapter flag is enabled."""

    provider_name = "investec_sandbox_inactive"

    def get_transactions(self) -> TransactionBatch:
        raise ProviderUnavailable(
            "Investec sandbox adapter is not implemented; Beacon remains synthetic-only"
        )


def select_beacon_provider(
    *, scenario: str = "green", investec_adapter_enabled: bool = False
) -> TransactionProvider:
    """Select fixtures by default and refuse to imply a live adapter exists."""
    if investec_adapter_enabled:
        return InactiveInvestecProvider()
    return MockInvestecProvider(scenario)

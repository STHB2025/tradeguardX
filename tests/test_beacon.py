from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text

from app.beacon.api import get_mock_provider
from app.beacon.providers import (
    InvestecAccountsResponse,
    InvestecBalance,
    InvestecTransaction,
    InactiveInvestecProvider,
    MockInvestecProvider,
    MockTransactionProvider,
    ProviderUnavailable,
    select_beacon_provider,
)
from app.core.database import engine
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_beacon_test_records():
    with engine.begin() as connection:
        connection.execute(text(
            "TRUNCATE beacon_acknowledgements, beacon_poll_state, beacon_events CASCADE"
        ))
    app.dependency_overrides.clear()


def refresh(scenario: str) -> dict:
    response = client.post(f"/v1/beacon/refresh?scenario={scenario}")
    assert response.status_code == 200, response.text
    return response.json()


def test_no_refresh_is_unknown() -> None:
    # A fresh isolated test database starts with no provider snapshot.
    status = client.get("/v1/beacon/status").json()
    assert status["state"] == "UNKNOWN"
    assert status["acknowledgement_required"] is False


def test_all_synthetic_beacon_states() -> None:
    assert refresh("green")["state"] == "GREEN"
    assert refresh("amber")["state"] == "AMBER"
    assert refresh("red")["state"] == "RED"
    assert refresh("empty")["state"] == "UNKNOWN"
    assert refresh("stale")["state"] == "UNKNOWN"
    unavailable = refresh("unavailable")
    assert unavailable["state"] == "UNKNOWN"
    assert "unavailable" in unavailable["message"].lower()


def test_provider_selection_defaults_to_synthetic_and_adapter_stays_inactive() -> None:
    provider = select_beacon_provider()
    assert isinstance(provider, MockInvestecProvider)
    assert provider.get_transactions().source_environment == "synthetic"

    inactive = select_beacon_provider(investec_adapter_enabled=True)
    assert isinstance(inactive, InactiveInvestecProvider)
    with pytest.raises(ProviderUnavailable, match="not implemented"):
        inactive.get_transactions()


def test_investec_wire_models_validate_documented_account_shapes() -> None:
    accounts = MockInvestecProvider().list_accounts()
    account = accounts.data.accounts[0]
    assert account.account_id == "SYNTHETIC-ACCOUNT-001"
    assert account.account_name == "Synthetic Demo Account"

    balance = InvestecBalance.model_validate({
        "accountId": "SYNTHETIC-ACCOUNT-001",
        "currentBalance": 33607.16,
        "availableBalance": 33607.16,
        "currency": "zar",
    })
    assert balance.currency == "ZAR"
    assert str(balance.current_balance) == "33607.16"

    transaction = InvestecTransaction.model_validate({
        "accountId": "SYNTHETIC-ACCOUNT-001",
        "type": "DEBIT",
        "transactionType": "CardPurchases",
        "status": "POSTED",
        "description": "SYNTHETIC TEST",
        "cardNumber": "000000xxxxxx0001",
        "postedOrder": 1001,
        "postingDate": "2026-12-18",
        "valueDate": "2026-12-18",
        "actionDate": "2026-12-18",
        "transactionDate": "2026-12-18",
        "amount": 53.6,
        "runningBalance": 34679.66,
    })
    assert transaction.transaction_direction == "DEBIT"
    assert str(transaction.amount) == "53.6"

    wrapped = InvestecAccountsResponse.model_validate({
        "data": {"accounts": [{
            "accountId": "SYNTHETIC-ACCOUNT-002",
            "accountNumber": "000000000002",
            "accountName": "Synthetic Test",
            "referenceName": "Synthetic Test",
            "productName": "Synthetic Account",
            "kycCompliant": True,
            "profileId": "SYNTHETIC-PROFILE-002",
        }]},
        "links": {"self": "synthetic://accounts"},
        "meta": {"totalPages": 1},
    })
    assert wrapped.data.accounts[0].account_id == "SYNTHETIC-ACCOUNT-002"


def test_invalid_investec_transaction_shape_is_rejected() -> None:
    with pytest.raises(ValueError):
        InvestecTransaction.model_validate({
            "accountId": "SYNTHETIC-ACCOUNT-001",
            "type": "OTHER",
            "status": "POSTED",
            "description": "SYNTHETIC TEST",
            "postedOrder": -1,
            "postingDate": "not-a-date",
            "transactionDate": "2026-12-18",
            "amount": -1,
            "runningBalance": 0,
        })


def test_mock_investec_duplicate_transactions_are_deduplicated() -> None:
    status = refresh("duplicate")
    events = client.get("/v1/beacon/events").json()
    matching = [event for event in events if event["event_id"] == status["event_id"]]
    assert len(matching) == 1
    assert matching[0]["source_environment"] == "synthetic"


def test_duplicate_provider_event_is_stored_once() -> None:
    first = refresh("amber")
    second = refresh("amber")
    assert first["event_id"] == second["event_id"]
    matching = [event for event in client.get("/v1/beacon/events").json()
                if event["event_id"] == first["event_id"]]
    assert len(matching) == 1


def test_acknowledgement_only_records_that_alert_was_seen() -> None:
    status = refresh("red")
    assert status["acknowledgement_required"] is True
    response = client.post("/v1/beacon/acknowledge", json={"event_id": status["event_id"]})
    assert response.status_code == 200
    assert response.json()["acknowledged"] is True
    assert response.json()["payment_approved"] is False
    assert response.json()["payment_released"] is False
    repeated = client.post("/v1/beacon/acknowledge", json={"event_id": status["event_id"]})
    assert repeated.json()["acknowledged_at"] == response.json()["acknowledged_at"]
    history = client.get("/v1/beacon/events").json()
    assert history[0]["acknowledged"] is True
    current = client.get("/v1/beacon/status").json()
    assert current["state"] == "RED"
    assert current["acknowledgement_required"] is False


def test_unknown_event_cannot_be_acknowledged() -> None:
    refresh("green")
    response = client.post("/v1/beacon/acknowledge", json={"event_id": str(uuid4())})
    assert response.status_code == 409


def test_provider_can_be_replaced_through_interface() -> None:
    app.dependency_overrides[get_mock_provider] = lambda: MockTransactionProvider("empty")
    try:
        assert client.post("/v1/beacon/refresh").json()["state"] == "UNKNOWN"
    finally:
        app.dependency_overrides.clear()

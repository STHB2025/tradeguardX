from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text

from app.beacon.api import get_mock_provider
from app.beacon.providers import MockTransactionProvider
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

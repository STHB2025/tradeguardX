from fastapi.testclient import TestClient
import pytest

from app.main import app

client = TestClient(app)

TRADE = {
    "buyer": "Example Mediterranean Foods",
    "supplier": "Example Cape Grain Co",
    "origin_country": "ZA",
    "destination_country": "LY",
    "product": "Milled maize",
    "hs_code": "110220",
    "amount": "12500.00",
    "currency": "USD",
    "beneficiary_reference": "DEMO-BENEFICIARY-01",
}


def create_trade(**changes: object) -> dict:
    response = client.post("/demo/trades", json={**TRADE, **changes})
    assert response.status_code == 201, response.text
    return response.json()


def test_create_retrieve_and_version_trade() -> None:
    trade = create_trade()
    path = f"/demo/trades/{trade['id']}"
    assert client.get(path).json()["version"] == 1

    response = client.put(path, json={
        "expected_version": 1, "trade": {**TRADE, "amount": "13000.00"}
    })
    assert response.status_code == 200
    assert response.json()["version"] == 2
    assert response.json()["trade"]["amount"] == "13000.00"
    assert [v["version"] for v in client.get(f"{path}/versions").json()] == [1, 2]
    assert client.put(path, json={"expected_version": 1, "trade": TRADE}).status_code == 409


@pytest.mark.parametrize("field,value", [
    ("origin_country", "XX"), ("destination_country", "ZZ"), ("currency", "ZZZ"),
])
def test_invalid_iso_codes(field: str, value: str) -> None:
    assert client.post("/demo/trades", json={**TRADE, field: value}).status_code == 422


def test_failed_preflight_cannot_be_approved() -> None:
    trade = create_trade(hs_code="123", beneficiary_reference=None)
    path = f"/demo/trades/{trade['id']}"
    response = client.post(f"{path}/preflights")
    assert response.status_code == 201
    run = response.json()
    assert not run["eligible"]
    assert any(not check["passed"] for check in run["checks"])
    assert client.post(f"{path}/approvals", json={
        "preflight_id": run["id"], "decision": "approved"
    }).status_code == 409


def test_approval_and_outdated_evidence() -> None:
    trade = create_trade()
    path = f"/demo/trades/{trade['id']}"
    run = client.post(f"{path}/preflights").json()
    assert run["eligible"]
    assert all(check["passed"] for check in run["checks"])
    approval = {"preflight_id": run["id"], "decision": "approved"}
    assert client.post(f"{path}/approvals", json=approval).status_code == 201
    assert client.put(path, json={"expected_version": 1, "trade": {
        **TRADE, "amount": "14000.00"
    }}).status_code == 200
    assert client.post(f"{path}/approvals", json=approval).status_code == 409
    history = client.get(f"{path}/history").json()
    assert {event["type"] for event in history} == {"trade_version", "preflight", "approval"}


def test_preflight_must_belong_to_trade() -> None:
    first, second = create_trade(), create_trade()
    run = client.post(f"/demo/trades/{first['id']}/preflights").json()
    response = client.post(f"/demo/trades/{second['id']}/approvals", json={
        "preflight_id": run["id"], "decision": "approved"
    })
    assert response.status_code == 404

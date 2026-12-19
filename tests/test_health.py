from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.main import app

client = TestClient(app)


def test_health_reports_api_and_database_ready() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_liveness_does_not_require_database() -> None:
    with patch("app.main.engine.connect", side_effect=OperationalError("", {}, Exception())):
        response = client.get("/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_reports_database_outage() -> None:
    with patch("app.main.engine.connect", side_effect=OperationalError("", {}, Exception())):
        response = client.get("/ready")

    assert response.status_code == 503


def test_readiness_with_database() -> None:
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


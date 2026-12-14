
from datetime import datetime
from unittest.mock import patch

from freezegun import freeze_time
from sqlalchemy.exc import SQLAlchemyError

from models import db


def test_liveness_timestamp(client):
    response = client.get("/healthz/live")

    assert response.status_code == 200
    assert response.json["status"] == "alive"

    timestamp = datetime.fromisoformat(
        response.json["timestamp"]
    )

    assert timestamp.tzinfo is not None


def test_frozen_time_check(client):
    with freeze_time("2026-10-05 12:00:00"):
        response = client.get("/healthz/live")

    assert response.status_code == 200

    assert response.json["timestamp"].startswith(
        "2026-10-05T12:00:00"
    )


def test_readiness(client):
    response = client.get("/healthz/ready")

    assert response.status_code == 200
    assert response.json["status"] == "ready"
    assert response.json["database"] == "connected"


def test_database_unavailable(client):
    with patch.object(
        db.session,
        "execute",
        side_effect=SQLAlchemyError("Database unavailable")
    ):
        response = client.get("/healthz/ready")

    assert response.status_code == 503
    assert response.json["status"] == "not_ready"
    assert response.json["database"] == "unavailable"

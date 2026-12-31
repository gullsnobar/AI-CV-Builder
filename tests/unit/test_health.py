"""Test for the health route."""

from fastapi.testclient import TestClient

from app.main import app


def test_healthz_returns_ok():
    """The route answers 200 with the documented body."""
    response = TestClient(app).get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

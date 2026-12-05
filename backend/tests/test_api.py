from fastapi.testclient import TestClient

from app.main import app


def test_live_health() -> None:
    response = TestClient(app).get("/api/v1/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "live"


def test_ready_health_sees_pgvector() -> None:
    response = TestClient(app).get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json()["pgvector"]


def test_chat_requires_a_session_token() -> None:
    response = TestClient(app).post(
        "/api/v1/chat",
        json={"message": "Hello", "client_request_id": "request-1234"},
    )
    assert response.status_code == 422


def test_session_can_be_created() -> None:
    response = TestClient(app).post("/api/v1/sessions")
    assert response.status_code == 201
    body = response.json()
    assert body["token"]
    assert body["session_id"]

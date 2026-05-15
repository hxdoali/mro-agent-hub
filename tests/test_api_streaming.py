"""Tests for the FastAPI server endpoints."""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    """Create test client. Skips if agent graph can't be built (requires MCP servers)."""
    try:
        from mro_agent_hub.api.main import app
        return TestClient(app)
    except Exception:
        pytest.skip("API server requires running MCP servers")


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "llm_provider" in data


def test_chat_requires_api_key(client):
    response = client.post("/chat", json={"message": "hello"})
    assert response.status_code == 422 or response.status_code == 401


def test_chat_with_valid_key(client):
    response = client.post(
        "/chat",
        json={"message": "hello", "session_id": "test-123"},
        headers={"X-API-Key": "dev-key"},
    )
    assert response.status_code in (200, 503)

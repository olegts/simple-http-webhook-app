"""Integration tests for session endpoints.

Tests the full stack: HTTP → router → service → in-memory storage.
"""

from uuid import UUID

import pytest


class TestCreateSession:
    async def test_returns_201_status(self, http_client) -> None:
        response = await http_client.post("/api/v1/sessions")
        assert response.status_code == 201

    async def test_response_contains_id_as_valid_uuid(self, http_client) -> None:
        response = await http_client.post("/api/v1/sessions")
        data = response.json()
        # Raises ValueError if not a valid UUID — that's the assertion
        UUID(data["id"])

    async def test_response_contains_webhook_url(self, http_client) -> None:
        response = await http_client.post("/api/v1/sessions")
        data = response.json()
        assert "url" in data
        assert data["url"].endswith("/requests")

    async def test_url_contains_session_id(self, http_client) -> None:
        response = await http_client.post("/api/v1/sessions")
        data = response.json()
        assert data["id"] in data["url"]

    async def test_request_count_is_zero_on_creation(self, http_client) -> None:
        response = await http_client.post("/api/v1/sessions")
        data = response.json()
        assert data["request_count"] == 0

    async def test_response_contains_created_at(self, http_client) -> None:
        response = await http_client.post("/api/v1/sessions")
        data = response.json()
        assert "created_at" in data
        # ISO 8601 timestamp must be a non-empty string
        assert isinstance(data["created_at"], str)
        assert len(data["created_at"]) > 0

    async def test_each_call_creates_unique_session(self, http_client) -> None:
        r1 = await http_client.post("/api/v1/sessions")
        r2 = await http_client.post("/api/v1/sessions")
        assert r1.json()["id"] != r2.json()["id"]

    async def test_no_request_body_required(self, http_client) -> None:
        """POST /sessions must work with no body and no content-type header."""
        response = await http_client.post("/api/v1/sessions")
        assert response.status_code == 201


class TestGetSession:
    async def test_returns_200_for_existing_session(self, http_client) -> None:
        session_id = (await http_client.post("/api/v1/sessions")).json()["id"]
        response = await http_client.get(f"/api/v1/sessions/{session_id}")
        assert response.status_code == 200

    async def test_response_matches_created_session(self, http_client) -> None:
        created = (await http_client.post("/api/v1/sessions")).json()
        fetched = (await http_client.get(f"/api/v1/sessions/{created['id']}")).json()
        assert fetched["id"] == created["id"]
        assert fetched["url"] == created["url"]
        assert fetched["created_at"] == created["created_at"]
        assert fetched["request_count"] == 0

    async def test_returns_404_for_unknown_id(self, http_client) -> None:
        response = await http_client.get(f"/api/v1/sessions/{UUID('00000000-0000-0000-0000-000000000000')}")
        assert response.status_code == 404

    async def test_404_response_has_detail_field(self, http_client) -> None:
        response = await http_client.get(f"/api/v1/sessions/{UUID('00000000-0000-0000-0000-000000000001')}")
        assert "detail" in response.json()

    async def test_invalid_uuid_returns_422(self, http_client) -> None:
        """FastAPI auto-validates UUID path params — invalid strings return 422."""
        response = await http_client.get("/api/v1/sessions/not-a-uuid")
        assert response.status_code == 422

"""Integration tests for session endpoints.

Tests the full stack: HTTP → router → service → in-memory storage.
"""

from uuid import UUID

import pytest

UNKNOWN_ID = "00000000-0000-0000-0000-000000000000"


class TestCreateSession:
    async def test_returns_201_status(self, http_client) -> None:
        response = await http_client.post("/api/v1/sessions")
        assert response.status_code == 201

    async def test_response_contains_id_as_valid_uuid(self, http_client) -> None:
        response = await http_client.post("/api/v1/sessions")
        UUID(response.json()["id"])  # raises if invalid

    async def test_response_contains_webhook_url(self, http_client) -> None:
        data = (await http_client.post("/api/v1/sessions")).json()
        assert "url" in data
        assert data["url"].endswith("/requests")

    async def test_url_contains_session_id(self, http_client) -> None:
        data = (await http_client.post("/api/v1/sessions")).json()
        assert data["id"] in data["url"]

    async def test_request_count_is_zero_on_creation(self, http_client) -> None:
        data = (await http_client.post("/api/v1/sessions")).json()
        assert data["request_count"] == 0

    async def test_response_contains_created_at(self, http_client) -> None:
        data = (await http_client.post("/api/v1/sessions")).json()
        assert isinstance(data["created_at"], str)
        assert len(data["created_at"]) > 0

    async def test_each_call_creates_unique_session(self, http_client) -> None:
        r1 = (await http_client.post("/api/v1/sessions")).json()
        r2 = (await http_client.post("/api/v1/sessions")).json()
        assert r1["id"] != r2["id"]

    async def test_no_request_body_required(self, http_client) -> None:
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
        response = await http_client.get(f"/api/v1/sessions/{UNKNOWN_ID}")
        assert response.status_code == 404

    async def test_404_response_has_detail_field(self, http_client) -> None:
        response = await http_client.get(f"/api/v1/sessions/{UNKNOWN_ID}")
        assert "detail" in response.json()

    async def test_invalid_uuid_returns_422(self, http_client) -> None:
        response = await http_client.get("/api/v1/sessions/not-a-uuid")
        assert response.status_code == 422


class TestDeleteSession:
    async def test_returns_204_for_existing_session(self, http_client) -> None:
        session_id = (await http_client.post("/api/v1/sessions")).json()["id"]
        response = await http_client.delete(f"/api/v1/sessions/{session_id}")
        assert response.status_code == 204

    async def test_session_not_retrievable_after_delete(self, http_client) -> None:
        session_id = (await http_client.post("/api/v1/sessions")).json()["id"]
        await http_client.delete(f"/api/v1/sessions/{session_id}")
        response = await http_client.get(f"/api/v1/sessions/{session_id}")
        assert response.status_code == 404

    async def test_returns_404_for_unknown_id(self, http_client) -> None:
        response = await http_client.delete(f"/api/v1/sessions/{UNKNOWN_ID}")
        assert response.status_code == 404


class TestReceiveWebhook:
    async def test_returns_200_and_recorded_status(self, http_client) -> None:
        session_id = (await http_client.post("/api/v1/sessions")).json()["id"]
        response = await http_client.post(
            f"/api/v1/sessions/{session_id}/requests",
            content=b'{"event": "test"}',
            headers={"content-type": "application/json"},
        )
        assert response.status_code == 200
        assert response.json() == {"status": "recorded"}

    async def test_returns_404_for_unknown_session(self, http_client) -> None:
        response = await http_client.post(
            f"/api/v1/sessions/{UNKNOWN_ID}/requests", content=b"data"
        )
        assert response.status_code == 404

    async def test_increments_request_count(self, http_client) -> None:
        session_id = (await http_client.post("/api/v1/sessions")).json()["id"]
        await http_client.post(f"/api/v1/sessions/{session_id}/requests", content=b"x")
        await http_client.post(f"/api/v1/sessions/{session_id}/requests", content=b"x")
        data = (await http_client.get(f"/api/v1/sessions/{session_id}")).json()
        assert data["request_count"] == 2

    @pytest.mark.parametrize("content_type,body", [
        ("application/json", b'{"key": "value"}'),
        ("application/x-www-form-urlencoded", b"key=value"),
        ("text/plain", b"raw text"),
        (None, b""),
    ])
    async def test_accepts_any_content_type(
        self, http_client, content_type, body
    ) -> None:
        """Webhook endpoint must accept any content-type — core NFR."""
        session_id = (await http_client.post("/api/v1/sessions")).json()["id"]
        headers = {"content-type": content_type} if content_type else {}
        response = await http_client.post(
            f"/api/v1/sessions/{session_id}/requests", content=body, headers=headers
        )
        assert response.status_code == 200


class TestListRequests:
    async def test_returns_empty_list_for_new_session(self, http_client) -> None:
        session_id = (await http_client.post("/api/v1/sessions")).json()["id"]
        response = await http_client.get(f"/api/v1/sessions/{session_id}/requests")
        assert response.status_code == 200
        assert response.json() == []

    async def test_returns_recorded_request(self, http_client) -> None:
        session_id = (await http_client.post("/api/v1/sessions")).json()["id"]
        await http_client.post(
            f"/api/v1/sessions/{session_id}/requests",
            content=b'{"event": "order.created"}',
            headers={"content-type": "application/json", "x-webhook-secret": "abc"},
        )
        url = f"/api/v1/sessions/{session_id}/requests"
        requests = (await http_client.get(url)).json()
        assert len(requests) == 1
        assert requests[0]["body"] == '{"event": "order.created"}'
        assert requests[0]["headers"]["x-webhook-secret"] == "abc"
        assert requests[0]["content_type"] == "application/json"
        assert requests[0]["method"] == "POST"

    async def test_response_shape_has_required_fields(self, http_client) -> None:
        session_id = (await http_client.post("/api/v1/sessions")).json()["id"]
        await http_client.post(f"/api/v1/sessions/{session_id}/requests", content=b"x")
        url = f"/api/v1/sessions/{session_id}/requests"
        req = (await http_client.get(url)).json()[0]
        assert "id" in req
        assert "received_at" in req
        assert "method" in req
        assert "headers" in req
        assert "body" in req
        assert "content_type" in req

    async def test_body_json_populated_for_json_content_type(self, http_client) -> None:
        session_id = (await http_client.post("/api/v1/sessions")).json()["id"]
        await http_client.post(
            f"/api/v1/sessions/{session_id}/requests",
            content=b'{"order_id": 42, "amount": 99.99}',
            headers={"content-type": "application/json"},
        )
        url = f"/api/v1/sessions/{session_id}/requests"
        req = (await http_client.get(url)).json()[0]
        assert req["body_json"] == {"order_id": 42, "amount": 99.99}

    async def test_body_json_is_null_for_non_json_content_type(
        self, http_client
    ) -> None:
        session_id = (await http_client.post("/api/v1/sessions")).json()["id"]
        await http_client.post(
            f"/api/v1/sessions/{session_id}/requests",
            content=b"plain text",
            headers={"content-type": "text/plain"},
        )
        url = f"/api/v1/sessions/{session_id}/requests"
        req = (await http_client.get(url)).json()[0]
        assert req["body_json"] is None

    async def test_body_json_is_null_for_malformed_json(self, http_client) -> None:
        session_id = (await http_client.post("/api/v1/sessions")).json()["id"]
        await http_client.post(
            f"/api/v1/sessions/{session_id}/requests",
            content=b"not valid json",
            headers={"content-type": "application/json"},
        )
        url = f"/api/v1/sessions/{session_id}/requests"
        req = (await http_client.get(url)).json()[0]
        assert req["body_json"] is None

    async def test_returns_404_for_unknown_session(self, http_client) -> None:
        response = await http_client.get(f"/api/v1/sessions/{UNKNOWN_ID}/requests")
        assert response.status_code == 404


class TestClearRequests:
    async def test_returns_204(self, http_client) -> None:
        session_id = (await http_client.post("/api/v1/sessions")).json()["id"]
        response = await http_client.delete(f"/api/v1/sessions/{session_id}/requests")
        assert response.status_code == 204

    async def test_requests_empty_after_clear(self, http_client) -> None:
        session_id = (await http_client.post("/api/v1/sessions")).json()["id"]
        await http_client.post(f"/api/v1/sessions/{session_id}/requests", content=b"x")
        await http_client.delete(f"/api/v1/sessions/{session_id}/requests")
        url = f"/api/v1/sessions/{session_id}/requests"
        requests = (await http_client.get(url)).json()
        assert requests == []

    async def test_request_count_reset_after_clear(self, http_client) -> None:
        session_id = (await http_client.post("/api/v1/sessions")).json()["id"]
        await http_client.post(f"/api/v1/sessions/{session_id}/requests", content=b"x")
        await http_client.delete(f"/api/v1/sessions/{session_id}/requests")
        data = (await http_client.get(f"/api/v1/sessions/{session_id}")).json()
        assert data["request_count"] == 0

    async def test_returns_404_for_unknown_session(self, http_client) -> None:
        response = await http_client.delete(f"/api/v1/sessions/{UNKNOWN_ID}/requests")
        assert response.status_code == 404

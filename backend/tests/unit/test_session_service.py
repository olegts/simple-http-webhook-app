"""Unit tests for SessionService.

Storage is mocked via AsyncMock — tests verify business logic only.
"""

from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.models.session import Session, WebhookRequest
from app.services.session_service import SessionService, _parse_json_body


class TestCreateSession:
    async def test_returns_session_response(self) -> None:
        mock_repo = AsyncMock()
        mock_repo.create_session.return_value = Session(id=uuid4())
        service = SessionService(repository=mock_repo)

        result = await service.create_session(base_url="http://localhost:8000")

        assert result.id is not None
        assert result.request_count == 0

    async def test_url_points_to_requests_sub_collection(self) -> None:
        """Session URL must end in /requests — see ADR-005."""
        session = Session(id=uuid4())
        mock_repo = AsyncMock()
        mock_repo.create_session.return_value = session
        service = SessionService(repository=mock_repo)

        result = await service.create_session(base_url="http://localhost:8000")

        expected_url = f"http://localhost:8000/api/v1/sessions/{session.id}/requests"
        assert result.url == expected_url

    async def test_url_uses_provided_base_url(self) -> None:
        session = Session(id=uuid4())
        mock_repo = AsyncMock()
        mock_repo.create_session.return_value = session
        service = SessionService(repository=mock_repo)

        result = await service.create_session(base_url="https://webhooks.example.com")

        assert result.url.startswith("https://webhooks.example.com/")

    async def test_delegates_to_repository(self) -> None:
        mock_repo = AsyncMock()
        mock_repo.create_session.return_value = Session(id=uuid4())
        service = SessionService(repository=mock_repo)

        await service.create_session(base_url="http://localhost:8000")

        mock_repo.create_session.assert_called_once()


class TestGetSession:
    async def test_returns_session_response(self) -> None:
        session = Session(id=uuid4())
        mock_repo = AsyncMock()
        mock_repo.get_session.return_value = session
        service = SessionService(repository=mock_repo)

        result = await service.get_session(session.id, base_url="http://localhost:8000")

        assert result.id == session.id
        assert result.request_count == 0

    async def test_url_contains_session_id(self) -> None:
        session = Session(id=uuid4())
        mock_repo = AsyncMock()
        mock_repo.get_session.return_value = session
        service = SessionService(repository=mock_repo)

        result = await service.get_session(session.id, base_url="http://localhost:8000")

        assert str(session.id) in result.url

    async def test_raises_value_error_when_not_found(self) -> None:
        mock_repo = AsyncMock()
        mock_repo.get_session.return_value = None
        service = SessionService(repository=mock_repo)

        with pytest.raises(ValueError, match="not found"):
            await service.get_session(uuid4(), base_url="http://localhost:8000")


class TestDeleteSession:
    async def test_succeeds_when_session_exists(self) -> None:
        mock_repo = AsyncMock()
        mock_repo.delete_session.return_value = True
        service = SessionService(repository=mock_repo)

        await service.delete_session(uuid4())  # must not raise

        mock_repo.delete_session.assert_called_once()

    async def test_raises_value_error_when_not_found(self) -> None:
        mock_repo = AsyncMock()
        mock_repo.delete_session.return_value = False
        service = SessionService(repository=mock_repo)

        with pytest.raises(ValueError, match="not found"):
            await service.delete_session(uuid4())


class TestRecordRequest:
    async def test_stores_request_successfully(self) -> None:
        mock_repo = AsyncMock()
        mock_repo.add_request.return_value = True
        service = SessionService(repository=mock_repo)

        await service.record_request(uuid4(), method="POST", headers={}, body=b"hello")

        mock_repo.add_request.assert_called_once()

    async def test_decodes_body_as_utf8(self) -> None:
        mock_repo = AsyncMock()
        mock_repo.add_request.return_value = True
        service = SessionService(repository=mock_repo)
        session_id = uuid4()

        await service.record_request(
            session_id, method="POST", headers={}, body=b"hello"
        )

        stored_req: WebhookRequest = mock_repo.add_request.call_args[0][1]
        assert stored_req.body == "hello"

    async def test_uses_replacement_char_for_non_utf8_bytes(self) -> None:
        """Binary bodies must not raise — UTF-8 replacement chars used instead."""
        mock_repo = AsyncMock()
        mock_repo.add_request.return_value = True
        service = SessionService(repository=mock_repo)

        # Must not raise for invalid UTF-8 bytes
        await service.record_request(
            uuid4(), method="POST", headers={}, body=b"\xff\xfe"
        )

    async def test_extracts_content_type_from_headers(self) -> None:
        mock_repo = AsyncMock()
        mock_repo.add_request.return_value = True
        service = SessionService(repository=mock_repo)

        await service.record_request(
            uuid4(),
            method="POST",
            headers={"content-type": "application/json"},
            body=b"{}",
        )

        stored_req: WebhookRequest = mock_repo.add_request.call_args[0][1]
        assert stored_req.content_type == "application/json"

    async def test_raises_value_error_when_session_not_found(self) -> None:
        mock_repo = AsyncMock()
        mock_repo.add_request.return_value = False
        service = SessionService(repository=mock_repo)

        with pytest.raises(ValueError, match="not found"):
            await service.record_request(uuid4(), method="POST", headers={}, body=b"x")


class TestGetRequests:
    async def test_returns_list_of_responses(self) -> None:
        req = WebhookRequest(method="POST", headers={}, body="x")
        mock_repo = AsyncMock()
        mock_repo.get_requests.return_value = [req]
        service = SessionService(repository=mock_repo)

        result = await service.get_requests(uuid4())

        assert len(result) == 1
        assert result[0].id == req.id

    async def test_returns_empty_list_for_session_with_no_requests(self) -> None:
        mock_repo = AsyncMock()
        mock_repo.get_requests.return_value = []
        service = SessionService(repository=mock_repo)

        result = await service.get_requests(uuid4())

        assert result == []

    async def test_raises_value_error_when_session_not_found(self) -> None:
        mock_repo = AsyncMock()
        mock_repo.get_requests.return_value = None
        service = SessionService(repository=mock_repo)

        with pytest.raises(ValueError, match="not found"):
            await service.get_requests(uuid4())


class TestParseJsonBody:
    def test_returns_parsed_dict_for_json_content_type(self) -> None:
        result = _parse_json_body('{"key": "value"}', "application/json")
        assert result == {"key": "value"}

    def test_returns_parsed_list_for_json_array(self) -> None:
        result = _parse_json_body('[1, 2, 3]', "application/json")
        assert result == [1, 2, 3]

    def test_returns_none_for_non_json_content_type(self) -> None:
        assert _parse_json_body('{"key": "value"}', "text/plain") is None

    def test_returns_none_when_content_type_is_none(self) -> None:
        assert _parse_json_body('{"key": "value"}', None) is None

    def test_returns_none_for_invalid_json_body(self) -> None:
        """Malformed JSON with JSON content-type must not raise — return None."""
        assert _parse_json_body("not valid json", "application/json") is None

    def test_handles_json_content_type_with_charset(self) -> None:
        """application/json; charset=utf-8 must also be parsed."""
        result = _parse_json_body('{"x": 1}', "application/json; charset=utf-8")
        assert result == {"x": 1}


class TestClearRequests:
    async def test_succeeds_when_session_exists(self) -> None:
        mock_repo = AsyncMock()
        mock_repo.clear_requests.return_value = True
        service = SessionService(repository=mock_repo)

        await service.clear_requests(uuid4())  # must not raise

        mock_repo.clear_requests.assert_called_once()

    async def test_raises_value_error_when_session_not_found(self) -> None:
        mock_repo = AsyncMock()
        mock_repo.clear_requests.return_value = False
        service = SessionService(repository=mock_repo)

        with pytest.raises(ValueError, match="not found"):
            await service.clear_requests(uuid4())

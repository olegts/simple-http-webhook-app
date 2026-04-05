"""Unit tests for SessionService.

Storage is mocked via AsyncMock — tests verify business logic only.
"""

from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.models.session import Session
from app.services.session_service import SessionService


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

        expected_url = (
            f"http://localhost:8000/api/v1/sessions/{session.id}/requests"
        )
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

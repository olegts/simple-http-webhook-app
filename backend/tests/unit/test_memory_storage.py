"""Unit tests for InMemorySessionRepository.

Tests storage behaviour in isolation — no HTTP layer involved.
"""

import asyncio
from uuid import uuid4

import pytest

from app.storage.memory import InMemorySessionRepository


class TestCreateSession:
    async def test_returns_session_with_uuid(self) -> None:
        repo = InMemorySessionRepository()
        session = await repo.create_session()
        assert session.id is not None

    async def test_each_call_returns_unique_id(self) -> None:
        repo = InMemorySessionRepository()
        a = await repo.create_session()
        b = await repo.create_session()
        assert a.id != b.id

    async def test_new_session_has_zero_request_count(self) -> None:
        repo = InMemorySessionRepository()
        session = await repo.create_session()
        assert session.request_count == 0

    async def test_session_is_persisted_and_retrievable(self) -> None:
        repo = InMemorySessionRepository()
        created = await repo.create_session()
        retrieved = await repo.get_session(created.id)
        assert retrieved is not None
        assert retrieved.id == created.id

    async def test_concurrent_creates_produce_unique_sessions(self) -> None:
        """Concurrent session creation must not lose writes (asyncio.Lock check)."""
        repo = InMemorySessionRepository()
        sessions = await asyncio.gather(*[repo.create_session() for _ in range(20)])
        ids = {s.id for s in sessions}
        # All 20 concurrent creates must result in 20 unique sessions stored
        assert len(ids) == 20
        for session in sessions:
            stored = await repo.get_session(session.id)
            assert stored is not None


class TestGetSession:
    async def test_returns_none_for_unknown_id(self) -> None:
        repo = InMemorySessionRepository()
        result = await repo.get_session(uuid4())
        assert result is None

    async def test_returns_correct_session(self) -> None:
        repo = InMemorySessionRepository()
        created = await repo.create_session()
        result = await repo.get_session(created.id)
        assert result is not None
        assert result.id == created.id


class TestDeleteSession:
    async def test_returns_true_when_session_existed(self) -> None:
        repo = InMemorySessionRepository()
        session = await repo.create_session()
        result = await repo.delete_session(session.id)
        assert result is True

    async def test_returns_false_for_unknown_id(self) -> None:
        repo = InMemorySessionRepository()
        result = await repo.delete_session(uuid4())
        assert result is False

    async def test_session_no_longer_retrievable_after_delete(self) -> None:
        repo = InMemorySessionRepository()
        session = await repo.create_session()
        await repo.delete_session(session.id)
        assert await repo.get_session(session.id) is None

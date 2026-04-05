"""Unit tests for InMemorySessionRepository.

Tests storage behaviour in isolation — no HTTP layer involved.
"""

import asyncio
from uuid import uuid4

from app.models.session import WebhookRequest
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

    async def test_requests_cleaned_up_on_delete(self) -> None:
        """Deleting a session must also remove its requests from internal storage."""
        repo = InMemorySessionRepository()
        session = await repo.create_session()
        req = WebhookRequest(method="POST", headers={}, body="test")
        await repo.add_request(session.id, req)
        await repo.delete_session(session.id)
        # After delete, get_requests must return None (session gone)
        assert await repo.get_requests(session.id) is None


class TestAddRequest:
    async def test_returns_true_for_existing_session(self) -> None:
        repo = InMemorySessionRepository()
        session = await repo.create_session()
        req = WebhookRequest(method="POST", headers={}, body="hello")
        result = await repo.add_request(session.id, req)
        assert result is True

    async def test_returns_false_for_unknown_session(self) -> None:
        repo = InMemorySessionRepository()
        req = WebhookRequest(method="POST", headers={}, body="hello")
        result = await repo.add_request(uuid4(), req)
        assert result is False

    async def test_increments_request_count(self) -> None:
        repo = InMemorySessionRepository()
        session = await repo.create_session()
        req = WebhookRequest(method="POST", headers={}, body="x")
        await repo.add_request(session.id, req)
        stored = await repo.get_session(session.id)
        assert stored is not None
        assert stored.request_count == 1

    async def test_multiple_requests_accumulate_count(self) -> None:
        repo = InMemorySessionRepository()
        session = await repo.create_session()
        for _ in range(3):
            req = WebhookRequest(method="POST", headers={}, body="x")
            await repo.add_request(session.id, req)
        stored = await repo.get_session(session.id)
        assert stored is not None
        assert stored.request_count == 3


class TestGetRequests:
    async def test_returns_empty_list_for_new_session(self) -> None:
        repo = InMemorySessionRepository()
        session = await repo.create_session()
        result = await repo.get_requests(session.id)
        assert result == []

    async def test_returns_none_for_unknown_session(self) -> None:
        repo = InMemorySessionRepository()
        result = await repo.get_requests(uuid4())
        assert result is None

    async def test_returns_stored_requests(self) -> None:
        repo = InMemorySessionRepository()
        session = await repo.create_session()
        req = WebhookRequest(method="POST", headers={"x-test": "1"}, body="payload")
        await repo.add_request(session.id, req)
        result = await repo.get_requests(session.id)
        assert result is not None
        assert len(result) == 1
        assert result[0].id == req.id

    async def test_returns_copy_not_internal_reference(self) -> None:
        """Mutations to the returned list must not affect internal storage."""
        repo = InMemorySessionRepository()
        session = await repo.create_session()
        req = WebhookRequest(method="POST", headers={}, body="x")
        await repo.add_request(session.id, req)
        result = await repo.get_requests(session.id)
        assert result is not None
        result.clear()
        # Internal list must be unaffected
        stored = await repo.get_requests(session.id)
        assert stored is not None
        assert len(stored) == 1


class TestClearRequests:
    async def test_returns_true_for_existing_session(self) -> None:
        repo = InMemorySessionRepository()
        session = await repo.create_session()
        assert await repo.clear_requests(session.id) is True

    async def test_returns_false_for_unknown_session(self) -> None:
        repo = InMemorySessionRepository()
        assert await repo.clear_requests(uuid4()) is False

    async def test_removes_all_requests(self) -> None:
        repo = InMemorySessionRepository()
        session = await repo.create_session()
        req = WebhookRequest(method="POST", headers={}, body="x")
        await repo.add_request(session.id, req)
        await repo.clear_requests(session.id)
        result = await repo.get_requests(session.id)
        assert result == []

    async def test_resets_request_count_to_zero(self) -> None:
        repo = InMemorySessionRepository()
        session = await repo.create_session()
        req = WebhookRequest(method="POST", headers={}, body="x")
        await repo.add_request(session.id, req)
        await repo.clear_requests(session.id)
        stored = await repo.get_session(session.id)
        assert stored is not None
        assert stored.request_count == 0

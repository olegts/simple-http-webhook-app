"""Shared pytest fixtures for the full test suite."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import create_app
from app.storage.memory import InMemorySessionRepository


@pytest.fixture
def memory_repo() -> InMemorySessionRepository:
    """Fresh in-memory repository — isolated per test, no shared state."""
    return InMemorySessionRepository()


@pytest.fixture
async def http_client(memory_repo: InMemorySessionRepository) -> AsyncClient:
    """Async HTTP client wired to a test app instance with clean storage."""
    app = create_app(repository=memory_repo)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client

# Testing Patterns

**Project**: http-webhook-app
**Framework**: pytest + pytest-asyncio
**Coverage Tool**: pytest-cov (100% coverage required)
**HTTP Testing**: httpx AsyncClient (via `asgi_lifespan`)
**Test Location**: `backend/tests/`

---

## Test Organization

```
backend/tests/
├── unit/
│   ├── test_session_service.py    # Service layer tests (mocked storage)
│   ├── test_memory_storage.py     # InMemorySessionRepository tests
│   └── test_models.py             # Pydantic model validation tests
├── integration/
│   ├── test_sessions_api.py       # Full API tests via HTTP client
│   ├── test_webhooks_api.py       # Webhook receive + retrieve tests
│   └── test_openapi.py            # OpenAPI schema presence test
└── conftest.py                    # Shared fixtures (app, client, repo)
```

### Naming Conventions

| Element | Pattern | Example |
|---------|---------|---------|
| Test files | `test_<module>.py` | `test_session_service.py` |
| Test functions | `test_<action>_<context>` | `test_create_session_returns_uuid` |
| Fixtures | descriptive noun | `session_service`, `http_client` |

---

## Running Tests

| Action | Command |
|--------|---------|
| All tests | `cd backend && pytest` |
| Unit only | `pytest tests/unit/` |
| Integration only | `pytest tests/integration/` |
| Single file | `pytest tests/unit/test_session_service.py` |
| Single test | `pytest -k "test_create_session_returns_uuid"` |
| With coverage | `pytest --cov=app --cov-report=term-missing` |
| Coverage HTML | `pytest --cov=app --cov-report=html` |
| Verbose | `pytest -v` |

---

## Unit Test Pattern

```python
# backend/tests/unit/test_session_service.py
import pytest
from unittest.mock import AsyncMock
from uuid import uuid4
from app.services.session_service import SessionService

@pytest.mark.asyncio
async def test_create_session_returns_session_with_url():
    # Arrange — mock the repository
    mock_repo = AsyncMock()
    mock_repo.create_session.return_value = Session(id=uuid4())
    service = SessionService(repository=mock_repo)

    # Act
    result = await service.create_session(base_url="http://localhost:8000")

    # Assert
    assert result.url.startswith("http://localhost:8000/api/v1/sessions/")
    mock_repo.create_session.assert_called_once()
```

### Structure

```python
# Standard test structure:
async def test_<what>_<expected>():
    # Arrange — set up data and dependencies
    # Act    — call the function under test
    # Assert — verify the result
```

---

## Fixtures

### conftest.py

```python
# backend/tests/conftest.py
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import create_app
from app.storage.memory import InMemorySessionRepository

@pytest.fixture
def memory_repo() -> InMemorySessionRepository:
    """Fresh in-memory repository for each test."""
    return InMemorySessionRepository()

@pytest.fixture
async def http_client(memory_repo) -> AsyncClient:
    """HTTP test client with clean state per test."""
    app = create_app(repository=memory_repo)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
```

### Common Fixtures

| Fixture | Purpose |
|---------|---------|
| `memory_repo` | Fresh InMemorySessionRepository instance |
| `http_client` | AsyncClient wired to test app |
| `created_session` | Pre-created session (calls POST /sessions) |

---

## API Integration Test Pattern

```python
# backend/tests/integration/test_sessions_api.py
import pytest

@pytest.mark.asyncio
async def test_create_session_returns_201_with_url(http_client):
    response = await http_client.post("/api/v1/sessions")

    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert "url" in data
    assert data["request_count"] == 0

@pytest.mark.asyncio
async def test_receive_webhook_records_request(http_client):
    # Create session
    session = (await http_client.post("/api/v1/sessions")).json()
    session_id = session["id"]

    # Send webhook with custom headers + body
    response = await http_client.post(
        f"/api/v1/sessions/{session_id}",
        content=b'{"event": "order.created"}',
        headers={"Content-Type": "application/json", "X-Webhook-Secret": "abc123"},
    )
    assert response.status_code == 200

    # Verify it was recorded
    requests = (await http_client.get(f"/api/v1/sessions/{session_id}/requests")).json()
    assert len(requests) == 1
    assert requests[0]["headers"]["x-webhook-secret"] == "abc123"
```

---

## Mocking

### What to Mock

| Layer | In Unit Tests | In Integration Tests |
|-------|--------------|----------------------|
| Repository | ✅ `AsyncMock` | ❌ Use `memory_repo` fixture |
| External APIs | ✅ Always | ✅ Always |
| Time/UUID | ✅ When testing ordering | ❌ Not needed |
| File system | N/A | N/A |

### AsyncMock Pattern

```python
from unittest.mock import AsyncMock, patch

async def test_service_raises_when_session_missing():
    mock_repo = AsyncMock()
    mock_repo.get_session.return_value = None  # Simulate missing session
    service = SessionService(repository=mock_repo)

    with pytest.raises(ValueError, match="Session not found"):
        await service.get_session(uuid4())
```

---

## Parameterized Tests

```python
@pytest.mark.parametrize("content_type,body", [
    ("application/json", b'{"key": "value"}'),
    ("application/x-www-form-urlencoded", b"key=value"),
    ("text/plain", b"raw text"),
    (None, b""),  # No content-type header
])
@pytest.mark.asyncio
async def test_webhook_accepts_any_content_type(http_client, content_type, body):
    """Webhook endpoint must accept any content-type (core NFR)."""
    session_id = (await http_client.post("/api/v1/sessions")).json()["id"]
    headers = {"Content-Type": content_type} if content_type else {}

    response = await http_client.post(
        f"/api/v1/sessions/{session_id}", content=body, headers=headers
    )
    assert response.status_code == 200
```

---

## Coverage

### Configuration (`backend/pyproject.toml`)

```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
addopts = "--cov=app --cov-report=term-missing --cov-fail-under=100"

[tool.coverage.run]
source = ["app"]
omit = ["app/main.py"]  # Entry point excluded — tested via integration tests
```

### Generate HTML Report

```bash
pytest --cov=app --cov-report=html
open htmlcov/index.html
```

---

## Writing New Tests

### Checklist

1. Unit test for service logic → `tests/unit/test_<service>.py`
2. Integration test for new endpoint → `tests/integration/test_<resource>_api.py`
3. Parameterized test for edge cases (different content-types, empty body, etc.)
4. Verify: `pytest -k "test_new_feature" -v`

### Test File Template

```python
import pytest
from uuid import uuid4

class TestFeatureName:
    """Group related tests with a class."""

    @pytest.mark.asyncio
    async def test_happy_path(self, http_client):
        # Arrange, Act, Assert

    @pytest.mark.asyncio
    async def test_not_found_returns_404(self, http_client):
        response = await http_client.get(f"/api/v1/sessions/{uuid4()}")
        assert response.status_code == 404
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `RuntimeError: no running event loop` | Add `@pytest.mark.asyncio` or set `asyncio_mode = "auto"` |
| Tests share state | Each test gets a fresh `memory_repo` fixture — check fixture scope |
| Coverage below 100% | Run with `--cov-report=term-missing` to see uncovered lines |
| `httpx` connection refused | Verify `ASGITransport` is used, not real HTTP |

---

## Quick Reference

| Need | Location |
|------|----------|
| Test config | `backend/pyproject.toml` `[tool.pytest.ini_options]` |
| Shared fixtures | `backend/tests/conftest.py` |
| Coverage config | `backend/pyproject.toml` `[tool.coverage.run]` |
| HTTP test client | `conftest.py` `http_client` fixture |

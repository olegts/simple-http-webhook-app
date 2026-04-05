# Development Practices

**Project**: http-webhook-app
**Language**: Python 3.12+ | **Framework**: FastAPI
**Linter**: Ruff | **Formatter**: Ruff format | **Type Checker**: mypy

---

## Core Principles

| Principle | Meaning for This Project |
|-----------|--------------------------|
| **KISS** | Prefer the simplest solution. No premature abstractions. |
| **YAGNI** | Don't add features "for the future" not currently needed. |
| **Clean Code** | Functions do one thing. Names explain intent. No magic numbers. |
| **Comments** | Explain **why**, not what. Code should be self-documenting. |
| **100% Tests** | Every new function/branch needs a test. No exceptions. |

---

## Code Style

### Naming Conventions

| Element | Convention | Example |
|---------|------------|---------|
| Files | `snake_case.py` | `session_service.py` |
| Classes | `PascalCase` | `SessionService`, `InMemorySessionRepository` |
| Functions/methods | `snake_case` | `create_session`, `get_requests` |
| Variables | `snake_case` | `session_id`, `request_body` |
| Constants | `UPPER_SNAKE_CASE` | `MAX_REQUESTS_PER_SESSION` |
| Type aliases | `PascalCase` | `SessionId = UUID` |
| Private | `_single_underscore` | `_sessions: dict` |

### File Structure

```python
# Standard module structure:
# 1. Module docstring explaining purpose
# 2. Standard library imports
# 3. Third-party imports
# 4. Internal imports
# 5. Constants
# 6. Classes / functions

"""Session service — business logic for session lifecycle."""

from uuid import UUID  # stdlib
from fastapi import HTTPException  # third-party
from app.storage.base import SessionRepository  # internal
from app.models.session import Session  # internal
```

---

## Code Quality

### Commands

| Action | Command | Notes |
|--------|---------|-------|
| Lint | `ruff check backend/` | Shows violations |
| Lint + fix | `ruff check --fix backend/` | Auto-fixes safe issues |
| Format | `ruff format backend/` | Auto-formats |
| Type check | `mypy backend/app/` | Optional but recommended |
| All checks | `ruff check backend/ && ruff format --check backend/` | For CI |

### Configuration (`backend/pyproject.toml`)

```toml
[tool.ruff]
line-length = 88
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP"]  # pycodestyle, pyflakes, isort, pyupgrade

[tool.mypy]
strict = true
python_version = "3.12"
```

---

## Comments Policy

Write comments to explain **why**, not **what**:

```python
# ✅ GOOD — explains reasoning
# Use asyncio.Lock to prevent race conditions when multiple concurrent requests
# arrive for the same session simultaneously
async with self._lock:
    self._sessions[session_id].requests.append(request)

# ❌ BAD — just restates the code
# Append request to session
self._sessions[session_id].requests.append(request)
```

**Rule**: If the code is self-explanatory, no comment needed. Add a comment when the reader might wonder "why is this done this way?"

---

## Error Handling

### Patterns

```python
# In service layer — raise domain errors
async def get_session(self, session_id: UUID) -> Session:
    """Retrieve session or raise if not found."""
    session = await self._repo.get_session(session_id)
    if session is None:
        # Raise ValueError; router translates to 404 HTTPException
        raise ValueError(f"Session {session_id} not found")
    return session

# In API router — translate domain errors to HTTP
@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(session_id: UUID, service = Depends(get_session_service)):
    try:
        return await service.get_session(session_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
```

**Rules:**
- Service layer raises `ValueError` or custom domain exceptions
- Routers translate to `HTTPException` with appropriate status codes
- ❌ Never swallow exceptions silently with bare `except: pass`

---

## Logging

### Setup

```python
# backend/app/core/logging.py
import logging

# Use structured logging with context; keep it simple
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

def get_logger(name: str) -> logging.Logger:
    """Get module-level logger. Use __name__ as logger name."""
    return logging.getLogger(name)
```

### Usage

```python
# In any module
from app.core.logging import get_logger

logger = get_logger(__name__)

async def record_request(self, session_id: UUID, ...) -> None:
    logger.info("Recording webhook request", extra={"session_id": str(session_id)})
```

### Levels

| Level | Use For |
|-------|---------|
| `debug` | Detailed flow for troubleshooting (dev only) |
| `info` | Session created/deleted, webhook received |
| `warning` | Recoverable issues (e.g., session hit size limit) |
| `error` | Unexpected failures |

**Rules:**
- ✅ Include `session_id` in log context for traceability
- ❌ No request bodies in logs (may contain secrets)
- ❌ No excessive logging in hot paths (every webhook POST)

---

## Async Patterns

**Style**: `async/await` throughout — no mixing with sync blocking calls.

```python
# ✅ All service/storage methods are async
async def create_session(self) -> Session:
    async with self._lock:
        session = Session()
        self._sessions[session.id] = session
        return session

# ❌ Never use sync I/O or time.sleep inside async functions
# Use asyncio.sleep() if needed
```

---

## Configuration

```python
# backend/app/core/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """App configuration loaded from environment variables."""
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    base_url: str = "http://localhost:8000"
    log_level: str = "INFO"

    class Config:
        env_file = ".env"

# Singleton — import this everywhere
settings = Settings()
```

| Variable | Purpose | Default |
|----------|---------|---------|
| `BASE_URL` | Base URL for session URLs in responses | `http://localhost:8000` |
| `LOG_LEVEL` | Logging verbosity | `INFO` |
| `APP_PORT` | Server port | `8000` |

---

## Dependencies

```bash
# Add production dependency
uv add fastapi pydantic-settings

# Add dev dependency
uv add --dev pytest pytest-asyncio httpx pytest-cov ruff mypy

# Lock file: uv.lock — always commit
```

---

## Git Workflow

### Branch Naming

```
feature/<short-description>
fix/<short-description>
chore/<short-description>
```

### Commit Messages

```
feat: add session delete endpoint
fix: handle concurrent webhook requests with asyncio lock
test: add parameterized tests for content-type acceptance
chore: configure ruff linting
```

### PR Checklist

- [ ] `ruff check backend/` passes
- [ ] `pytest --cov=app --cov-fail-under=100` passes
- [ ] New code has comments explaining non-obvious decisions
- [ ] No hardcoded values — use `settings`

---

## Security

### Dependency Integrity

```bash
# Always commit uv.lock — it pins exact versions + SHA-256 checksums
git add uv.lock

# In CI: verify exact lock file is used (fail if lock is out of date)
uv sync --frozen

# Audit for published CVEs before each build
uv audit  # or: pip-audit
```

| Rule | Rationale |
|------|-----------|
| Always commit `uv.lock` | Reproducible builds; SHA-256 checksums prevent tampering |
| Use `uv sync --frozen` in CI | Prevents CI from silently updating deps on a stale lock |
| Run `uv audit` in CI | Catches CVEs published after the lock was created |
| Renovate/Dependabot for dep updates | Auto-opens PRs when upstream patches ship |
| Never use `*` version constraints | Unbound upper versions allow silent breakage |

### Secrets Management

- ❌ No secrets in code, environment files committed to git, or log output
- ❌ No request bodies in logs (may contain API keys or PII)
- ✅ Load secrets from environment variables via `pydantic-settings`
- ✅ `.env` files are in `.gitignore` — never commit

### Shell Command Safety

- ❌ Never `curl <url> | bash` — inspect scripts before running
- ❌ Never `pip install <package>` without reviewing the package name (typosquatting)
- ✅ Prefer `uv add <package>` — validates against lock file

### Docker Image Pinning

```dockerfile
# ❌ Don't use 'latest' in production
FROM python:3.12-slim

# ✅ Pin to a specific digest in production
FROM python:3.12-slim@sha256:<digest>
```

Development can use `3.12-slim`; production images should pin digests to prevent silent base image changes.

### Input Validation

- FastAPI validates UUID path parameters automatically — invalid strings return `422 Unprocessable Entity`
- Pydantic validates request body models at the API boundary — no manual checks needed
- The webhook endpoint intentionally accepts *any* body/headers — this is by design, not a security gap

---

## Don't Do

| ❌ Avoid | ✅ Instead | Why |
|----------|-----------|-----|
| Sync dict access without lock | Use `asyncio.Lock` | Race conditions under concurrent load |
| `print()` for debugging | `logger.debug()` | Consistent, configurable output |
| Hardcoded URLs/ports | Use `settings.base_url` | Configurable per environment |
| `except Exception: pass` | Log + re-raise or handle | Silent failures are hard to debug |
| Type: `Any` everywhere | Use specific types | Defeats mypy, reduces clarity |

---

## Quick Reference

| Need | Location |
|------|----------|
| Linter/formatter config | `backend/pyproject.toml` `[tool.ruff]` |
| Type checker config | `backend/pyproject.toml` `[tool.mypy]` |
| Custom exceptions | `backend/app/core/exceptions.py` |
| Logger setup | `backend/app/core/logging.py` |
| App configuration | `backend/app/core/config.py` |
| Shared utilities | `backend/app/core/` |

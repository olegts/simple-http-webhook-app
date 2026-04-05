# Architecture Guide

**Project**: http-webhook-app
**Style**: Layered (API → Service → Repository → Storage)
**Language**: Python 3.12+ | **Framework**: FastAPI
**Frontend**: React 18 + TypeScript + Vite

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│                   Frontend (React)                   │
│   webhook.app/{session-id}   React Router + Vite    │
└─────────────────────┬───────────────────────────────┘
                      │ HTTP/JSON
┌─────────────────────▼───────────────────────────────┐
│                Backend (FastAPI)                     │
│  ┌───────────┐  ┌───────────┐  ┌─────────────────┐  │
│  │  API Layer │  │  Service  │  │  Storage Layer  │  │
│  │ (Routers) │→ │  Layer    │→ │  (Repository)   │  │
│  └───────────┘  └───────────┘  └────────┬────────┘  │
│                                         │            │
│                              ┌──────────▼─────────┐  │
│                              │  InMemoryStorage   │  │
│                              │  (→ Redis/DB later)│  │
│                              └────────────────────┘  │
└─────────────────────────────────────────────────────┘
```

**Key Decision**: Repository pattern decouples business logic from storage implementation — swap in Redis or PostgreSQL without touching API or Service layers.

---

## Component Structure

```
http-webhook-app/
├── backend/
│   ├── app/
│   │   ├── api/              # FastAPI routers (HTTP boundary)
│   │   │   └── v1/
│   │   │       ├── sessions.py      # Session CRUD endpoints
│   │   │       └── webhooks.py      # Webhook receive endpoint
│   │   ├── models/           # Pydantic models (request/response schemas)
│   │   ├── services/         # Business logic (session lifecycle)
│   │   ├── storage/          # Repository pattern + implementations
│   │   │   ├── base.py              # SessionRepository Protocol
│   │   │   └── memory.py            # InMemorySessionRepository
│   │   ├── core/             # Config, exceptions, app factory
│   │   └── main.py           # FastAPI app entry point
│   ├── tests/                # pytest test suite
│   ├── pyproject.toml        # Dependencies (uv/pip)
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/              # Typed API client (fetch wrapper)
│   │   ├── components/       # Reusable UI components
│   │   ├── pages/            # Route-level page components
│   │   └── main.tsx
│   ├── package.json
│   └── Dockerfile
└── docker-compose.yml
```

---

## Design Patterns

| Pattern | Usage | Location |
|---------|-------|----------|
| Repository | Abstracts storage behind a Protocol | `backend/app/storage/base.py` |
| Protocol (Structural subtyping) | Storage interface contract | `backend/app/storage/base.py` |
| Dependency Injection | FastAPI `Depends()` injects repository | `backend/app/api/v1/sessions.py` |
| Factory | `create_app()` builds FastAPI instance | `backend/app/core/app_factory.py` |

### Primary Pattern: Repository via Protocol

```python
# backend/app/storage/base.py
from typing import Protocol
from uuid import UUID
from app.models.session import Session, WebhookRequest

class SessionRepository(Protocol):
    """Storage contract — implement this to swap backends."""

    async def create_session(self) -> Session: ...
    async def get_session(self, session_id: UUID) -> Session | None: ...
    async def delete_session(self, session_id: UUID) -> bool: ...
    async def add_request(self, session_id: UUID, req: WebhookRequest) -> None: ...
    async def get_requests(self, session_id: UUID) -> list[WebhookRequest]: ...
    async def clear_requests(self, session_id: UUID) -> bool: ...
```

**When to use**: All storage operations go through this interface. Never call storage directly from API layer.

---

## Layer Responsibilities

| Layer | Responsibility | Depends On | Notes |
|-------|----------------|------------|-------|
| API (Routers) | HTTP parsing, validation, response formatting | Service layer | No business logic |
| Service | Business rules, orchestration | Repository interface | No HTTP/storage details |
| Repository | Data persistence, retrieval | Storage implementation | Hides storage technology |
| Models | Pydantic schemas for data + API contracts | Nothing | Shared across layers |

---

## Dependency Rules

```
API Routers ──► Service ──► SessionRepository (Protocol)
                                    │
                                    ▼
                         InMemorySessionRepository
                         (→ RedisSessionRepository later)
```

| Rule | Enforced By |
|------|-------------|
| Routers never import storage directly | Convention + code review |
| Services only depend on Protocol, not concrete class | Python typing + FastAPI DI |
| Models have no external dependencies | Convention |

**Violations to avoid:**
- ❌ Calling storage dict/list directly from an API router
- ❌ Importing `InMemorySessionRepository` in service layer (use the Protocol)

---

## Data Flow

```
POST /sessions/{id}/requests  (incoming webhook — see ADR-005)
  │
  ├─> Router: parse headers, body, query params (any content-type)
  ├─> Service: build WebhookRequest model, call repository
  ├─> Repository: append to in-memory list (thread-safe)
  └─> Router: return 200 OK

GET /sessions/{id}/requests  (inspect recorded webhooks)
  │
  ├─> Router: validate UUID, optional pagination params
  ├─> Service: fetch from repository
  └─> Router: return JSON list of WebhookRequest models
```

---

## Key Abstractions

| Abstraction | Purpose |
|-------------|---------|
| `SessionRepository` | Storage contract — all implementations must satisfy this Protocol |
| `Session` | Pydantic model representing a webhook session |
| `WebhookRequest` | Pydantic model representing one recorded HTTP request |

---

## Adding New Storage Backend

To add Redis, PostgreSQL, or any other storage:

1. Create `backend/app/storage/redis.py` (or `postgres.py`)
2. Implement `SessionRepository` Protocol (all 6 methods)
3. Update `backend/app/core/dependencies.py` to inject the new implementation
4. No changes to API routers or Service layer needed

---

## Configuration

| Config Type | Location | Accessed Via |
|-------------|----------|--------------|
| Environment vars | `.env` / Docker env | `backend/app/core/config.py` (pydantic-settings) |
| App config | `backend/app/core/config.py` | `from app.core.config import settings` |
| Secrets | Environment vars only | Never hardcode |

---

## Boundaries

| ✅ DO | ❌ DON'T |
|-------|----------|
| Use `SessionRepository` Protocol in services | Import storage class directly in services |
| Accept any content-type in webhook endpoint | Reject unknown content-types |
| Keep routers thin (parse → delegate → respond) | Put business logic in routers |
| Use `asyncio.Lock` for thread-safe memory ops | Use plain dict without locking |
| Follow existing layer pattern for new features | Add new layers without justification |

---

## Quick Reference

| Need | Location |
|------|----------|
| FastAPI app entry | `backend/app/main.py` |
| Route handlers | `backend/app/api/v1/` |
| Business logic | `backend/app/services/` |
| Storage interface | `backend/app/storage/base.py` |
| In-memory storage | `backend/app/storage/memory.py` |
| Pydantic models | `backend/app/models/` |
| Configuration | `backend/app/core/config.py` |

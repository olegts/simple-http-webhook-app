# Architecture: http-webhook-app

**Purpose**: HTTP webhook inspection tool — create anonymous sessions, point any HTTP client at the session URL, and inspect what was received.

**Updated**: 2026-04-05

---

## System Overview

```
External HTTP Client (webhook sender)
        │
        │  POST /api/v1/sessions/{id}/requests
        ▼
┌─────────────────────────────────────────────────────┐
│                Backend (FastAPI)                     │
│                                                      │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  │
│  │  API Layer  │→ │   Service   │→ │  Repository │  │
│  │  (Routers)  │  │   Layer     │  │  (Protocol) │  │
│  └─────────────┘  └─────────────┘  └──────┬──────┘  │
│                                           │          │
│                                ┌──────────▼───────┐  │
│                                │ InMemoryStorage  │  │
│                                │ (→ Redis/DB MVP2)│  │
│                                └──────────────────┘  │
└─────────────────────────────────────────────────────┘
        │
        │  GET /api/v1/sessions/{id}/requests
        ▼
Browser / Frontend (React 18 + Vite)
```

---

## Layer Responsibilities

| Layer | Responsibility | No Business Logic? | Notes |
|-------|----------------|-------------------|-------|
| **API Routers** | HTTP parsing, validation, response formatting | ✅ | Thin — delegate to Service |
| **Service** | Business rules, orchestration | — | No HTTP/storage details |
| **Repository** | Data persistence behind a `Protocol` | — | Hides storage technology |
| **Models** | Pydantic schemas for data + API contracts | — | Shared across all layers |

---

## Dependency Rules

```
API Routers ──► SessionService ──► SessionRepository (Protocol)
                                          │
                                          ▼
                               InMemorySessionRepository
                               (satisfies Protocol via duck typing)
```

**Violations to avoid:**
- ❌ Calling `InMemorySessionRepository` directly from a router
- ❌ Importing the concrete storage class into the service layer

---

## Data Flow: Receiving a Webhook

```
POST /api/v1/sessions/{id}/requests  (incoming webhook)
  │
  ├─> Router: parse headers, body, query params (any content-type)
  ├─> Service: build WebhookRequest model, call repository.add_request()
  ├─> Repository: append to in-memory list (asyncio.Lock)
  └─> Router: return 200 OK  ← senders must not see errors or they retry
```

## Data Flow: Inspecting Recorded Webhooks

```
GET /api/v1/sessions/{id}/requests
  │
  ├─> Router: validate UUID path param (FastAPI auto-validates)
  ├─> Service: get_session() + get_requests()
  └─> Router: return JSON list of WebhookRequest models
```

---

## Key Decisions (ADRs)

| # | Decision | File |
|---|----------|------|
| 001 | FastAPI over Flask/Django | [decisions/001-fastapi.md](decisions/001-fastapi.md) |
| 002 | Repository pattern via Protocol | [decisions/002-repository-pattern.md](decisions/002-repository-pattern.md) |
| 003 | In-memory storage for MVP | [decisions/003-in-memory-storage.md](decisions/003-in-memory-storage.md) |
| 004 | Session data model | [decisions/004-session-model.md](decisions/004-session-model.md) |
| 005 | Webhook endpoint URL design | [decisions/005-webhook-endpoint-url.md](decisions/005-webhook-endpoint-url.md) |

---

## Adding a New Storage Backend

1. Create `backend/app/storage/<backend>.py`
2. Implement all methods of `SessionRepository` Protocol (`storage/base.py`)
3. Update `backend/app/core/dependencies.py` to inject the new class
4. No changes to routers or service layer required

---

## File Map

```
backend/
├── app/
│   ├── api/v1/
│   │   └── sessions.py       # Route handlers (HTTP boundary)
│   ├── models/
│   │   └── session.py        # Pydantic models (Session, SessionResponse)
│   ├── services/
│   │   └── session_service.py # Business logic
│   ├── storage/
│   │   ├── base.py            # SessionRepository Protocol (the contract)
│   │   └── memory.py          # InMemorySessionRepository (MVP impl)
│   ├── core/
│   │   ├── config.py          # pydantic-settings (BASE_URL, LOG_LEVEL, APP_PORT)
│   │   └── dependencies.py    # FastAPI Depends() providers
│   └── main.py                # create_app() factory + Uvicorn entry
└── tests/
    ├── conftest.py             # memory_repo + http_client fixtures
    ├── unit/
    │   ├── test_memory_storage.py
    │   └── test_session_service.py
    └── integration/
        └── test_sessions_api.py
```

# API Patterns Guide

**Project**: http-webhook-app
**Stack**: Python 3.12 / FastAPI / Pydantic v2
**Base URL**: `http://localhost:8000/api/v1`
**OpenAPI docs**: `http://localhost:8000/docs` (Swagger UI auto-generated)

---

## File Structure

| Purpose | Path |
|---------|------|
| Session endpoints | `backend/app/api/v1/sessions.py` |
| Webhook receive endpoint | `backend/app/api/v1/webhooks.py` |
| Router registration | `backend/app/api/router.py` |
| Pydantic request/response models | `backend/app/models/` |
| Dependencies (DI) | `backend/app/core/dependencies.py` |
| Exception handlers | `backend/app/core/exceptions.py` |

---

## Endpoint Map

| Method | Path | Description | Status |
|--------|------|-------------|--------|
| `POST` | `/sessions` | Create new webhook session | `201` |
| `GET` | `/sessions/{session_id}` | Get session info | `200` |
| `DELETE` | `/sessions/{session_id}` | Delete session + all requests | `204` |
| `POST` | `/sessions/{session_id}/requests` | Record incoming webhook | `200` |
| `GET` | `/sessions/{session_id}/requests` | List recorded requests | `200` |
| `DELETE` | `/sessions/{session_id}/requests` | Clear all requests | `204` |

---

## Endpoint Pattern

```python
# backend/app/api/v1/sessions.py
from fastapi import APIRouter, Depends, HTTPException, status
from uuid import UUID
from app.models.session import SessionResponse, RequestListResponse
from app.services.session_service import SessionService
from app.core.dependencies import get_session_service

router = APIRouter(prefix="/sessions", tags=["sessions"])

@router.post("", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(service: SessionService = Depends(get_session_service)):
    """Create a new anonymous webhook session. Returns session ID and target URL."""
    return await service.create_session()

@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(
    session_id: UUID,
    service: SessionService = Depends(get_session_service),
):
    """Delete session and all its recorded requests."""
    deleted = await service.delete_session(session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Session not found")
```

**To add a new endpoint:**
1. Add route function in appropriate router file
2. Define Pydantic model in `backend/app/models/`
3. Add business logic to `backend/app/services/`

---

## Webhook Receive Endpoint

The webhook endpoint must accept **any** HTTP POST — unknown content-types, arbitrary headers, raw bodies.

**URL**: `POST /sessions/{session_id}/requests` — see ADR-005 for why `/requests` is used instead of posting directly to `/sessions/{id}`.

```python
# backend/app/api/v1/sessions.py  (requests sub-collection handlers live here)
from fastapi import APIRouter, Request, Depends
from uuid import UUID
from app.services.session_service import SessionService
from app.core.dependencies import get_session_service

router = APIRouter(prefix="/sessions", tags=["sessions"])

@router.post("/{session_id}/requests")
async def receive_webhook(
    session_id: UUID,
    request: Request,  # Raw FastAPI Request to capture anything
    service: SessionService = Depends(get_session_service),
):
    """Record any incoming HTTP POST request for the given session."""
    body = await request.body()
    headers = dict(request.headers)
    await service.record_request(session_id, headers, body, str(request.url))
    # Always return 200 so webhook senders don't retry delivery
    return {"status": "recorded"}
```

**Rule**: Always return `200 OK` so webhook senders treat delivery as successful.

---

## Pydantic Models Pattern

```python
# backend/app/models/session.py
from pydantic import BaseModel, Field
from uuid import UUID, uuid4
from datetime import datetime, UTC

class Session(BaseModel):
    """Internal session model."""
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    request_count: int = 0

class SessionResponse(BaseModel):
    """API response for session creation/retrieval."""
    id: UUID
    url: str           # Full URL users point their webhooks at
    created_at: datetime
    request_count: int

class WebhookRequestResponse(BaseModel):
    """API response for a single recorded webhook request."""
    id: UUID
    received_at: datetime
    method: str
    headers: dict[str, str]
    body: str          # Raw body as string (decoded or base64 for binary)
    content_type: str | None
```

---

## Response Patterns

**Success (201 Created):**
```json
{
  "id": "fa39fac4-1258-4660-9adb-33ac5cd3583a",
  "url": "http://localhost:8000/api/v1/sessions/fa39fac4-1258-4660-9adb-33ac5cd3583a/requests",
  "created_at": "2024-01-15T10:30:00Z",
  "request_count": 0
}
```

**Error format:**
```json
{
  "detail": "Session not found"
}
```

FastAPI generates this format automatically from `HTTPException`.

---

## Status Codes

| Operation | Success | Error Codes |
|-----------|---------|-------------|
| Create session | `201 Created` | - |
| Get session/requests | `200 OK` | `404` not found |
| Receive webhook | `200 OK` | `404` session not found |
| Delete session/requests | `204 No Content` | `404` not found |

---

## Error Handling

```python
# backend/app/core/exceptions.py
from fastapi import HTTPException, status

def session_not_found(session_id) -> HTTPException:
    """Raise when a session UUID doesn't exist in storage."""
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Session {session_id} not found",
    )
```

**Pattern**: Raise `HTTPException` from routers. Service layer raises `ValueError`/custom exceptions that routers translate to HTTP responses.

---

## OpenAPI / Swagger

FastAPI generates OpenAPI spec automatically. Enhance with docstrings and `response_model`:

```python
@router.get(
    "/{session_id}/requests",
    response_model=list[WebhookRequestResponse],
    summary="List recorded webhook requests",
    description="Returns all HTTP requests recorded for this session, newest first.",
)
async def list_requests(...):
    ...
```

Swagger UI: `GET /docs` | ReDoc: `GET /redoc` | JSON spec: `GET /openapi.json`

---

## Conventions

| Aspect | Convention |
|--------|------------|
| Route naming | plural nouns, kebab-case: `/sessions`, `/webhook-requests` |
| Path params | UUID type: `session_id: UUID` |
| Async | All handlers are `async def` |
| Dependencies | FastAPI `Depends()` for service injection |
| Response models | Always declare `response_model=` for GET endpoints |
| Tags | Group by domain: `["sessions"]`, `["webhooks"]` |

---

## Anti-Patterns

| ❌ Avoid | ✅ Use Instead | Why |
|----------|----------------|-----|
| `dict` responses without `response_model` | Declare `response_model=` | Enables OpenAPI schema + validation |
| Reject unknown content-types | Accept all in webhook endpoint | Webhooks use any format |
| Return `404` for DELETE when not found | `404` is correct | Resource must exist to delete |
| Business logic in routers | Move to service layer | Testability + separation of concerns |

---

## Quick Reference

| Task | Syntax |
|------|--------|
| Define route | `@router.post("/path", response_model=Model, status_code=201)` |
| Inject service | `service: SessionService = Depends(get_session_service)` |
| Raise not found | `raise HTTPException(status_code=404, detail="...")` |
| Raw request body | `body = await request.body()` |
| UUID path param | `session_id: UUID` (auto-validated by FastAPI) |

# ADR-004: Session Data Model

**Date**: 2026-04-05
**Status**: Accepted

---

## Context

A "session" is the core entity of this application: it represents a unique webhook endpoint that users point their HTTP clients at. We need to decide:
- How to identify sessions (ID format)
- What metadata to store
- Authentication model
- Timestamp format

---

## Decision

```python
class Session(BaseModel):
    id: UUID = Field(default_factory=uuid4)          # UUID v4, generated on creation
    created_at: datetime = Field(                     # UTC, ISO 8601
        default_factory=lambda: datetime.now(UTC)
    )
    request_count: int = 0                            # Denormalized counter
```

API response adds the computed `url` field:

```python
class SessionResponse(BaseModel):
    id: UUID
    url: str           # Full webhook target URL (built by service from settings.BASE_URL)
    created_at: datetime
    request_count: int
```

---

## Rationale

### UUID v4 as session ID
- **Unguessable**: 122 bits of entropy — an attacker cannot enumerate or predict session IDs
- **Globally unique**: no central coordination or auto-increment sequence needed
- **Human-readable**: standard UUID string format works directly as a URL path segment
- FastAPI validates `session_id: UUID` path parameters automatically — invalid strings return 422

### Anonymous (no auth)
- This is a public inspection tool — anyone can create a session
- No login, no tokens, no user model
- Session ID is the bearer credential — only whoever knows the UUID can read it
- Matches the webhook.site / RequestBin mental model users already know

### UTC timestamps
- All `datetime` fields use `UTC` timezone — unambiguous, no daylight savings edge cases
- Serialized as ISO 8601 (`2024-01-15T10:30:00Z`) — parseable by any JSON client

### `request_count` denormalized
- `GET /sessions/{id}` returns the session without fetching all requests
- Incrementing a counter on write is O(1) vs scanning the requests list on every read
- Accepted trade-off: counter could diverge from actual list length on data corruption (very unlikely with in-memory store)

---

## Consequences

- **Good**: UUID v4 IDs are safe to expose publicly without enumeration risk
- **Good**: Anonymous model keeps the API surface minimal
- **Good**: Denormalized `request_count` makes session summary endpoints cheap
- **Neutral**: No expiry/TTL on sessions — acceptable for MVP (see ADR-003 known limitations)

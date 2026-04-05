# ADR-002: Repository Pattern via Python Protocol

**Date**: 2026-04-05
**Status**: Accepted

---

## Context

The MVP uses in-memory storage (a plain `dict`). The roadmap includes a Redis or PostgreSQL backend. We need to be able to swap storage without touching the API or business logic layers.

We also need a clear contract for what operations storage must support, so that:
- Tests can use a mock or a fresh in-memory instance
- A future Redis implementation knows exactly what interface to satisfy

---

## Decision

Define a `SessionRepository` **Protocol** in `backend/app/storage/base.py`. All storage implementations satisfy this interface via structural subtyping (duck typing). FastAPI's `Depends()` injects the concrete implementation at the API layer.

```python
# backend/app/storage/base.py
from typing import Protocol
from uuid import UUID
from app.models.session import Session

class SessionRepository(Protocol):
    async def create_session(self) -> Session: ...
    async def get_session(self, session_id: UUID) -> Session | None: ...
    # ... other methods
```

---

## Rationale

- **`typing.Protocol`** (not ABC) — no inheritance required; any class with matching method signatures satisfies the contract. This is Python's structural subtyping.
- **No coupling**: `SessionService` accepts `SessionRepository` (the Protocol), not `InMemorySessionRepository`. When we add Redis, the service doesn't change.
- **Test isolation**: Tests inject `InMemorySessionRepository()` directly — no mocking the entire storage layer.
- **FastAPI DI**: `Depends(get_repository)` in `core/dependencies.py` is the single place to change when swapping storage backends.

---

## Consequences

- **Good**: Storage is fully swappable — changing to Redis requires only: new class + update one `Depends()` call
- **Good**: Service and API layers are decoupled from storage technology
- **Good**: `Protocol` is zero-overhead at runtime; mypy validates structural conformance statically
- **Neutral**: Adds `storage/base.py` file as a thin layer — minimal overhead, clear payoff

---

## Rejected Alternatives

- **Abstract Base Class (ABC)**: Requires explicit inheritance. Adds coupling between impl and ABC. Protocol is cleaner for structural subtyping.
- **Direct dict access in routers**: No abstraction layer; impossible to test in isolation or swap storage without rewriting routers.

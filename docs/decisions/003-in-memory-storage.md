# ADR-003: In-Memory Storage for MVP

**Date**: 2026-04-05
**Status**: Accepted

---

## Context

The initial delivery is an MVP. We need the simplest storage implementation that:
- Works without external dependencies (no Redis, no PostgreSQL to set up)
- Handles concurrent async requests safely
- Can be replaced later (see ADR-002)

---

## Decision

Use `InMemorySessionRepository` backed by a single `dict[UUID, Session]` protected by a single `asyncio.Lock`.

```python
class InMemorySessionRepository:
    def __init__(self) -> None:
        self._sessions: dict[UUID, Session] = {}
        # Single lock prevents race conditions under concurrent webhook delivery
        self._lock = asyncio.Lock()
```

---

## Rationale

- **Simplest thing that works**: no infrastructure, no config, runs anywhere Python runs
- **Thread safety via `asyncio.Lock`**: FastAPI is async; multiple concurrent requests can arrive for the same session simultaneously. Without a lock, dict mutations are not safe across `await` boundaries.
- **O(1) lookup**: `dict[UUID, Session]` is constant-time for get/set operations
- **Repository pattern encapsulates it**: callers never touch the dict directly — swap is free (ADR-002)

---

## Known Limitations

| Limitation | Impact | Mitigation |
|------------|--------|------------|
| Data lost on restart | Sessions vanish if server restarts | Acceptable for MVP; Redis/DB in MVP2 |
| Single process only | Won't scale horizontally | Acceptable until load requires it |
| Memory grows unbounded | Long-running server leaks memory | Add TTL or max-sessions cap before production |

---

## Consequences

- **Good**: Zero setup — `pip install` and go; tests are fully in-process
- **Good**: `asyncio.Lock` is correct for async concurrency (no threading issues with ASGI)
- **Bad**: Not persistent — documented as known limitation; acceptable for MVP
- **Neutral**: Single `asyncio.Lock` for all operations serializes writes — fine at MVP load levels

---

## Rejected Alternatives

- **SQLite**: Persistent but adds a DB driver, migration tooling, and complexity for MVP
- **Redis**: Ideal for production but requires a running Redis instance — overkill for MVP
- **Locking per session**: More granular but complex — premature optimization at this stage

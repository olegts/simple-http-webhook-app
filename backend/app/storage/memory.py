"""In-memory implementation of SessionRepository.

Backed by two plain dicts (sessions + requests per session) protected by
a single asyncio.Lock to prevent race conditions when multiple concurrent
webhook requests arrive for the same session.

Known limitations (see ADR-003):
- Data is lost on server restart
- Does not scale across multiple processes
"""

import asyncio
from uuid import UUID

from app.models.session import Session, WebhookRequest


class InMemorySessionRepository:
    """Thread-safe in-memory session and request storage."""

    def __init__(self) -> None:
        self._sessions: dict[UUID, Session] = {}
        # Separate dict keeps Session lean — no requests list on every get_session call
        self._requests: dict[UUID, list[WebhookRequest]] = {}
        # Single lock prevents dict mutation races under concurrent async load
        self._lock = asyncio.Lock()

    async def create_session(self) -> Session:
        """Create a new session and persist it."""
        session = Session()
        async with self._lock:
            self._sessions[session.id] = session
            self._requests[session.id] = []
        return session

    async def get_session(self, session_id: UUID) -> Session | None:
        """Return session by ID, or None if it does not exist."""
        async with self._lock:
            return self._sessions.get(session_id)

    async def delete_session(self, session_id: UUID) -> bool:
        """Delete session and all its requests. Returns True if it existed."""
        async with self._lock:
            if session_id not in self._sessions:
                return False
            del self._sessions[session_id]
            del self._requests[session_id]
            return True

    async def add_request(self, session_id: UUID, req: WebhookRequest) -> bool:
        """Append request to session and increment request_count."""
        async with self._lock:
            if session_id not in self._sessions:
                return False
            self._requests[session_id].append(req)
            # Increment denormalized counter so GET /sessions/{id} is O(1)
            self._sessions[session_id].request_count += 1
            return True

    async def get_requests(self, session_id: UUID) -> list[WebhookRequest] | None:
        """Return all recorded requests, or None if session does not exist."""
        async with self._lock:
            if session_id not in self._sessions:
                return None
            # Return a copy to prevent external mutation of internal list
            return list(self._requests[session_id])

    async def clear_requests(self, session_id: UUID) -> bool:
        """Clear all requests and reset request_count. Returns True if session existed."""
        async with self._lock:
            if session_id not in self._sessions:
                return False
            self._requests[session_id] = []
            self._sessions[session_id].request_count = 0
            return True

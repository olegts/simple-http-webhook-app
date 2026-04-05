"""In-memory implementation of SessionRepository.

Backed by a plain dict protected by asyncio.Lock to prevent race conditions
when multiple concurrent webhook requests arrive for the same session.

Known limitations (see ADR-003):
- Data is lost on server restart
- Does not scale across multiple processes
"""

import asyncio
from uuid import UUID

from app.models.session import Session


class InMemorySessionRepository:
    """Thread-safe in-memory session storage using asyncio.Lock."""

    def __init__(self) -> None:
        self._sessions: dict[UUID, Session] = {}
        # Single lock prevents dict mutation races under concurrent async load
        self._lock = asyncio.Lock()

    async def create_session(self) -> Session:
        """Create a new session and persist it. Returns the stored Session."""
        session = Session()
        async with self._lock:
            self._sessions[session.id] = session
        return session

    async def get_session(self, session_id: UUID) -> Session | None:
        """Return session by ID, or None if it does not exist."""
        async with self._lock:
            return self._sessions.get(session_id)

    async def delete_session(self, session_id: UUID) -> bool:
        """Delete session by ID. Returns True if it existed, False otherwise."""
        async with self._lock:
            if session_id not in self._sessions:
                return False
            del self._sessions[session_id]
            return True

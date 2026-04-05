"""SessionRepository Protocol — the authoritative storage contract.

Any class that implements all methods below satisfies this Protocol via
structural subtyping (duck typing). No inheritance required.

To add a new backend (Redis, PostgreSQL, etc.):
1. Create backend/app/storage/<backend>.py
2. Implement all methods below
3. Update core/dependencies.py to inject the new class
"""

from typing import Protocol
from uuid import UUID

from app.models.session import Session


class SessionRepository(Protocol):
    """Storage interface for webhook sessions.

    All implementations must be async-safe (methods are coroutines).
    """

    async def create_session(self) -> Session:
        """Create and persist a new session. Returns the created Session."""
        ...

    async def get_session(self, session_id: UUID) -> Session | None:
        """Return session by ID, or None if it does not exist."""
        ...

    async def delete_session(self, session_id: UUID) -> bool:
        """Delete session and all its requests. Return True if it existed."""
        ...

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

from app.models.session import Session, WebhookRequest


class SessionRepository(Protocol):
    """Storage interface for webhook sessions and their recorded requests.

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

    async def add_request(self, session_id: UUID, req: WebhookRequest) -> bool:
        """Append a recorded request to the session.

        Returns True if the session existed and the request was stored,
        False if the session does not exist.
        Also increments session.request_count.
        """
        ...

    async def get_requests(self, session_id: UUID) -> list[WebhookRequest] | None:
        """Return all recorded requests for the session.

        Returns None if the session does not exist.
        Returns an empty list if the session exists but has no requests.
        """
        ...

    async def clear_requests(self, session_id: UUID) -> bool:
        """Remove all recorded requests for the session.

        Returns True if the session existed (even if it had no requests),
        False if the session does not exist.
        Also resets session.request_count to 0.
        """
        ...

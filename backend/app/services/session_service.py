"""Session business logic.

Orchestrates repository operations and builds API response models.
Has no knowledge of HTTP — that belongs in the router layer.
"""

from uuid import UUID

from app.models.session import SessionResponse
from app.storage.base import SessionRepository


class SessionService:
    """Handles session lifecycle: create, retrieve, delete."""

    def __init__(self, repository: SessionRepository) -> None:
        self._repo = repository

    def _build_response(self, session, base_url: str) -> SessionResponse:
        """Convert internal Session to API response, injecting the webhook URL."""
        return SessionResponse(
            id=session.id,
            url=f"{base_url}/api/v1/sessions/{session.id}/requests",
            created_at=session.created_at,
            request_count=session.request_count,
        )

    async def create_session(self, base_url: str) -> SessionResponse:
        """Create a new session and return the API response with the webhook URL."""
        session = await self._repo.create_session()
        return self._build_response(session, base_url)

    async def get_session(self, session_id: UUID, base_url: str) -> SessionResponse:
        """Return session info or raise ValueError if it does not exist."""
        session = await self._repo.get_session(session_id)
        if session is None:
            raise ValueError(f"Session {session_id} not found")
        return self._build_response(session, base_url)

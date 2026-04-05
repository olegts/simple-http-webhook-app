"""Session business logic.

Orchestrates repository operations and builds API response models.
Has no knowledge of HTTP — that belongs in the router layer.
"""

import json
from typing import Any
from uuid import UUID

from app.core.logging import get_logger
from app.models.session import (
    Session,
    SessionResponse,
    WebhookRequest,
    WebhookRequestResponse,
)
from app.storage.base import SessionRepository

logger = get_logger(__name__)


def _parse_json_body(body: str, content_type: str | None) -> Any | None:
    """Attempt to parse body as JSON when content-type indicates JSON.

    Returns None for non-JSON content-types or when the body is not valid JSON,
    so clients can always rely on the field being either a parsed value or null.
    """
    if content_type and "application/json" in content_type:
        try:
            return json.loads(body)
        except ValueError:
            return None
    return None


class SessionService:
    """Handles session lifecycle: create, retrieve, delete, and request recording."""

    def __init__(self, repository: SessionRepository) -> None:
        self._repo = repository

    def _build_session_response(
        self, session: Session, base_url: str
    ) -> SessionResponse:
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
        logger.info("Session created", extra={"session_id": str(session.id)})
        return self._build_session_response(session, base_url)

    async def get_session(self, session_id: UUID, base_url: str) -> SessionResponse:
        """Return session info or raise ValueError if it does not exist."""
        session = await self._repo.get_session(session_id)
        if session is None:
            raise ValueError(f"Session {session_id} not found")
        return self._build_session_response(session, base_url)

    async def delete_session(self, session_id: UUID) -> None:
        """Delete session and all its requests, or raise ValueError if not found."""
        deleted = await self._repo.delete_session(session_id)
        if not deleted:
            raise ValueError(f"Session {session_id} not found")
        logger.info("Session deleted", extra={"session_id": str(session_id)})

    async def record_request(
        self,
        session_id: UUID,
        method: str,
        headers: dict[str, str],
        body: bytes,
    ) -> None:
        """Record an incoming HTTP request against the session.

        Decodes body as UTF-8 with replacement chars for non-text bytes so
        binary payloads don't break the JSON response.
        """
        req = WebhookRequest(
            method=method,
            headers=headers,
            body=body.decode("utf-8", errors="replace"),
            content_type=headers.get("content-type"),
        )
        found = await self._repo.add_request(session_id, req)
        if not found:
            raise ValueError(f"Session {session_id} not found")

    async def get_requests(self, session_id: UUID) -> list[WebhookRequestResponse]:
        """Return all recorded requests, or raise ValueError if session not found."""
        requests = await self._repo.get_requests(session_id)
        if requests is None:
            raise ValueError(f"Session {session_id} not found")
        return [
            WebhookRequestResponse(
                **r.model_dump(),
                body_json=_parse_json_body(r.body, r.content_type),
            )
            for r in requests
        ]

    async def clear_requests(self, session_id: UUID) -> None:
        """Clear all recorded requests, or raise ValueError if session not found."""
        cleared = await self._repo.clear_requests(session_id)
        if not cleared:
            raise ValueError(f"Session {session_id} not found")

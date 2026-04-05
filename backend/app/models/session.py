"""Pydantic models for sessions and webhook requests.

Internal models (Session) are used for storage.
Response models (SessionResponse) are the API contract — never expose
internal fields that aren't part of the public contract.
"""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class Session(BaseModel):
    """Internal session model stored in the repository."""

    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    request_count: int = 0


class SessionResponse(BaseModel):
    """API response model for session creation and retrieval."""

    id: UUID
    # Full webhook target URL — built by SessionService using settings.BASE_URL
    url: str
    created_at: datetime
    request_count: int

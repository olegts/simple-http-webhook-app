"""Pydantic models for sessions and webhook requests.

Internal models (Session, WebhookRequest) are used for storage.
Response models (*Response) are the API contract — never expose
internal fields that aren't part of the public contract.
"""

from datetime import UTC, datetime
from typing import Any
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


class WebhookRequest(BaseModel):
    """Internal model for a single recorded HTTP request."""

    id: UUID = Field(default_factory=uuid4)
    received_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    method: str
    headers: dict[str, str]
    body: str  # Raw body decoded as UTF-8; replacement char used for non-text bytes
    content_type: str | None = None


class WebhookRequestResponse(BaseModel):
    """API response model for a single recorded webhook request."""

    id: UUID
    received_at: datetime
    method: str
    headers: dict[str, str]
    body: str
    content_type: str | None
    # Pre-parsed body when content-type is application/json and body is valid JSON;
    # None for non-JSON content-types or malformed JSON bodies
    body_json: Any | None = None

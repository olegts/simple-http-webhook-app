"""Session API endpoints.

Thin handlers: parse HTTP request → delegate to service → return response.
No business logic here.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import settings
from app.core.dependencies import get_session_service
from app.models.session import SessionResponse
from app.services.session_service import SessionService

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post(
    "",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create webhook session",
    description=(
        "Create a new anonymous webhook session. "
        "Returns the session ID and the webhook target URL to point HTTP clients at."
    ),
)
async def create_session(
    service: SessionService = Depends(get_session_service),
) -> SessionResponse:
    return await service.create_session(base_url=settings.base_url)


@router.get(
    "/{session_id}",
    response_model=SessionResponse,
    summary="Get session info",
    description="Return session metadata and current request count.",
)
async def get_session(
    session_id: UUID,
    service: SessionService = Depends(get_session_service),
) -> SessionResponse:
    try:
        return await service.get_session(session_id, base_url=settings.base_url)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

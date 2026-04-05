"""Session API endpoints.

Thin handlers: parse HTTP request → delegate to service → return response.
No business logic here.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.core.config import settings
from app.core.dependencies import get_session_service
from app.models.session import SessionResponse, WebhookRequestResponse
from app.services.session_service import SessionService

router = APIRouter(prefix="/sessions", tags=["sessions"])


def _not_found(exc: ValueError) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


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
        raise _not_found(e)


@router.delete(
    "/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete session",
    description="Delete the session and all its recorded requests.",
)
async def delete_session(
    session_id: UUID,
    service: SessionService = Depends(get_session_service),
) -> None:
    try:
        await service.delete_session(session_id)
    except ValueError as e:
        raise _not_found(e)


@router.post(
    "/{session_id}/requests",
    summary="Record incoming webhook",
    description=(
        "Webhook receive endpoint — point any HTTP client here. "
        "Accepts any method, content-type, headers, and body. "
        "Always returns 200 so senders do not retry delivery."
    ),
)
async def receive_webhook(
    session_id: UUID,
    request: Request,
    service: SessionService = Depends(get_session_service),
) -> dict:
    body = await request.body()
    try:
        await service.record_request(
            session_id,
            method=request.method,
            headers=dict(request.headers),
            body=body,
        )
    except ValueError as e:
        raise _not_found(e)
    # Always 200 — webhook senders must not see errors or they will retry
    return {"status": "recorded"}


@router.get(
    "/{session_id}/requests",
    response_model=list[WebhookRequestResponse],
    summary="List recorded requests",
    description="Return all HTTP requests recorded for this session, oldest first.",
)
async def list_requests(
    session_id: UUID,
    service: SessionService = Depends(get_session_service),
) -> list[WebhookRequestResponse]:
    try:
        return await service.get_requests(session_id)
    except ValueError as e:
        raise _not_found(e)


@router.delete(
    "/{session_id}/requests",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Clear all requests",
    description="Remove all recorded requests for the session. Session itself is preserved.",
)
async def clear_requests(
    session_id: UUID,
    service: SessionService = Depends(get_session_service),
) -> None:
    try:
        await service.clear_requests(session_id)
    except ValueError as e:
        raise _not_found(e)

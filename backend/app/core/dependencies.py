"""FastAPI dependency providers.

Each function is a `Depends()` factory. To swap the storage backend,
update `get_session_service` to inject a different repository implementation.
"""

from fastapi import Request

from app.services.session_service import SessionService


def get_session_service(request: Request) -> SessionService:
    """Inject SessionService using the repository stored on app state.

    The repository is attached to app.state in create_app(), so any
    implementation (in-memory, Redis, etc.) can be swapped there.
    """
    return SessionService(repository=request.app.state.repository)

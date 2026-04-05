"""FastAPI application factory and Uvicorn entry point."""

from fastapi import FastAPI

from app.api.router import api_router
from app.storage.memory import InMemorySessionRepository


def create_app(repository=None) -> FastAPI:
    """Build and return the FastAPI application.

    Accepts an optional repository for dependency injection in tests.
    Production uses InMemorySessionRepository by default.
    """
    if repository is None:
        repository = InMemorySessionRepository()

    app = FastAPI(
        title="HTTP Webhook App",
        description="Inspect HTTP webhooks — create a session, point any HTTP client at it.",
        version="0.1.0",
    )

    # Store repository on app state so dependencies.py can retrieve it
    app.state.repository = repository
    app.include_router(api_router)

    return app


# Uvicorn entry point: uvicorn app.main:app --reload
app = create_app()

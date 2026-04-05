"""FastAPI application factory and Uvicorn entry point."""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings
from app.storage.base import SessionRepository
from app.storage.memory import InMemorySessionRepository


def create_app(repository: SessionRepository | None = None) -> FastAPI:
    """Build and return the FastAPI application.

    Accepts an optional repository for dependency injection in tests.
    Production uses InMemorySessionRepository by default.
    """
    if repository is None:
        repository = InMemorySessionRepository()

    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    app = FastAPI(
        title="HTTP Webhook App",
        description=(
            "Inspect HTTP webhooks — create a session, "
            "point any HTTP client at it."
        ),
        version="0.1.0",
    )

    # Public anonymous API — any origin is allowed by design
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Store repository on app state so dependencies.py can retrieve it
    app.state.repository = repository
    app.include_router(api_router)

    return app


# Uvicorn entry point: uvicorn app.main:app --reload
app = create_app()

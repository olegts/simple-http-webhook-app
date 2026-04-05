"""Central router — registers all v1 API sub-routers."""

from fastapi import APIRouter

from app.api.v1 import sessions

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(sessions.router)

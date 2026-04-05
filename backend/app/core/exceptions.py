"""HTTP exception helpers — translate domain errors to HTTP responses."""

from fastapi import HTTPException, status


def not_found(exc: ValueError) -> HTTPException:
    """Build a 404 HTTPException from a domain ValueError."""
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=str(exc),
    )

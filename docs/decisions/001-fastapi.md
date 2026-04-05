# ADR-001: Use FastAPI as the Web Framework

**Date**: 2026-04-05
**Status**: Accepted

---

## Context

We need a Python web framework to build an async HTTP API that:
- Handles concurrent webhook deliveries without blocking
- Self-documents its API surface (OpenAPI/Swagger) without a separate spec file
- Validates request and response data at the boundary
- Has a clean dependency injection story for swappable storage

Candidates evaluated: FastAPI, Flask, Django REST Framework.

---

## Decision

Use **FastAPI** (≥ 0.115.0).

---

## Rationale

| Requirement | FastAPI | Flask | Django REST |
|-------------|---------|-------|-------------|
| Async-native (`async/await`) | ✅ ASGI first | ❌ WSGI (async bolt-on) | ❌ WSGI (partial async) |
| Auto OpenAPI from code | ✅ Built-in | ❌ Extension needed | ❌ drf-spectacular needed |
| Pydantic v2 validation | ✅ Native | ❌ Manual | ❌ Serializers |
| Dependency injection | ✅ `Depends()` | ❌ None | ❌ Views only |
| Overhead / boilerplate | Low | Low | High |

FastAPI is the only candidate that satisfies all four requirements out of the box.

---

## Consequences

- **Good**: Swagger UI at `/docs` for free; endpoint contracts are always in sync with code
- **Good**: `Depends()` pattern makes storage injection and test doubles trivial
- **Good**: Pydantic v2 validates all inputs/outputs at the API boundary automatically
- **Neutral**: Requires ASGI server (Uvicorn) — lightweight, no downside
- **Neutral**: FastAPI is a relatively young framework, but has reached production maturity

---

## Rejected Alternatives

- **Flask**: No native async support; requires separate OpenAPI tooling that can drift from code; no DI story
- **Django REST Framework**: Heavy ORM dependency; built for monolithic apps; significant overhead for a simple API service

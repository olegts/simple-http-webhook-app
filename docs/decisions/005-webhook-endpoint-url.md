# ADR-005: Webhook Receive Endpoint URL Design

**Date**: 2026-04-05
**Status**: Accepted

---

## Context

We need to decide the URL that external HTTP clients (webhook senders) POST to when sending a webhook to a session. Two obvious candidates:

| Option | URL |
|--------|-----|
| A | `POST /api/v1/sessions/{id}` |
| B | `POST /api/v1/sessions/{id}/requests` |

---

## Decision

Use **Option B**: `POST /api/v1/sessions/{id}/requests`

---

## Rationale

### REST semantics

`POST` to a collection URL creates a new resource *in that collection*. The correct mapping is:

| Verb | URL | Meaning |
|------|-----|---------|
| `POST` | `/sessions` | Create a new session in the sessions collection |
| `POST` | `/sessions/{id}/requests` | Create a new request in *this session's* requests collection |

`POST /sessions/{id}` would be semantically ambiguous — it suggests operating *on the session itself* (e.g., updating it), not creating something *inside* it.

### Symmetry with requests collection verbs

All three verbs for the requests sub-collection are consistent:

| Method | URL | Description |
|--------|-----|-------------|
| `POST` | `/sessions/{id}/requests` | Record incoming webhook |
| `GET` | `/sessions/{id}/requests` | List recorded requests |
| `DELETE` | `/sessions/{id}/requests` | Clear all requests |

### Trade-offs

| Concern | Impact |
|---------|--------|
| URL is longer than webhook.site's `/{uuid}` | Minor UX inconvenience; correctness outweighs brevity |
| Users must copy the full URL from the session response | Already the case — `url` field in `SessionResponse` contains the full path |

---

## Consequences

- **Good**: REST-correct — avoids semantic ambiguity on `POST /sessions/{id}`
- **Good**: Consistent verb/URL symmetry across all requests-collection operations
- **Good**: `url` field in `SessionResponse` always points to the correct endpoint — users never need to construct the URL manually
- **Neutral**: Slightly longer URL than minimal alternatives — not a practical concern

---

## Rejected Alternative

`POST /api/v1/sessions/{id}` — rejected because:
1. Semantically implies operating on the session entity, not creating a request inside it
2. Breaks the collection symmetry pattern (POST/GET/DELETE on `/requests`)
3. Conflates "session management" and "webhook receiving" endpoints at the same URL

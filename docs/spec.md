# API Spec — http-webhook-app

**Living document** — updated as endpoints are designed and implemented.
**Base URL**: `http://localhost:8000/api/v1`

---

## Status Legend

| Symbol | Meaning |
|--------|---------|
| 🔵 Specced | Contract defined, not yet implemented |
| 🟡 In Progress | Being implemented |
| ✅ Done | Implemented + tested at 100% coverage |

---

## Sessions

### `POST /sessions` — Create webhook session ✅

**Purpose**: Create a new anonymous webhook session. Returns the webhook target URL.

**Request**: No body, no authentication required.

**Response**: `201 Created`
```json
{
  "id": "<uuid-v4>",
  "url": "<base_url>/api/v1/sessions/<id>/requests",
  "created_at": "<iso8601-utc>",
  "request_count": 0
}
```

**Behaviour**:
- Generates a fresh UUID v4 on each call (unguessable)
- Persists session in storage
- Returns full webhook target URL from `settings.BASE_URL` pointing at `/requests` sub-collection (see ADR-005)
- `request_count` is always `0` on creation

**Errors**: None — creation always succeeds.

---

### `GET /sessions/{session_id}` — Get session info ✅

**Request**: UUID path parameter, no body.

**Response**: `200 OK` — same schema as POST response.

**Errors**:
- `404 Not Found` — session UUID does not exist

---

### `DELETE /sessions/{session_id}` — Delete session ✅

**Request**: UUID path parameter, no body.

**Response**: `204 No Content`

**Behaviour**: Deletes session and all its recorded requests.

**Errors**:
- `404 Not Found` — session UUID does not exist

---

## Requests (Webhook Recording)

### `POST /sessions/{session_id}/requests` — Record incoming webhook ✅

**Purpose**: Webhook receive endpoint — point any HTTP client here to record its request.

**Request**: Any body, any Content-Type, any headers. Never rejected.

**Response**: `200 OK`
```json
{"status": "recorded"}
```

**Behaviour**:
- Records method, headers, body, and timestamp
- Increments session `request_count`
- Always returns `200 OK` so senders don't retry delivery (see ADR-005)

**Errors**:
- `404 Not Found` — session UUID does not exist

---

### `GET /sessions/{session_id}/requests` — List recorded requests ✅

**Request**: UUID path parameter, no body.

**Response**: `200 OK`
```json
[
  {
    "id": "<uuid-v4>",
    "received_at": "<iso8601-utc>",
    "method": "POST",
    "headers": {"content-type": "application/json", "x-webhook-secret": "..."},
    "body": "<raw body as string>",
    "content_type": "application/json"
  }
]
```

**Errors**:
- `404 Not Found` — session UUID does not exist

---

### `DELETE /sessions/{session_id}/requests` — Clear all requests ✅

**Request**: UUID path parameter, no body.

**Response**: `204 No Content`

**Behaviour**: Removes all recorded requests for the session. Session itself is preserved.

**Errors**:
- `404 Not Found` — session UUID does not exist

---

## Implementation Progress

| Endpoint | Specced | Tests Written | Implemented | Coverage |
|----------|---------|---------------|-------------|----------|
| `POST /sessions` | ✅ | ✅ | ✅ | 100% |
| `GET /sessions/{id}` | ✅ | ✅ | ✅ | 100% |
| `DELETE /sessions/{id}` | ✅ | ✅ | ✅ | 100% |
| `POST /sessions/{id}/requests` | ✅ | ✅ | ✅ | 100% |
| `GET /sessions/{id}/requests` | ✅ | ✅ | ✅ | 100% |
| `DELETE /sessions/{id}/requests` | ✅ | ✅ | ✅ | 100% |

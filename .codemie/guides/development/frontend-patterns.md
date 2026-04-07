# Frontend Patterns

**Project**: http-webhook-app (frontend)
**Stack**: React 18 + TypeScript + Vite
**Routing**: React Router v6 (`/sessions/:sessionId`)
**HTTP Client**: native `fetch` wrapped in typed API client
**State**: `useState` + `useEffect` (no Redux — KISS principle)
**Testing**: Vitest + React Testing Library

---

## Project Structure

```
frontend/src/
├── api/
│   └── webhookApi.ts         # Typed API client (all backend calls here)
├── components/
│   ├── RequestGrid.tsx        # Scrollable grid of recorded requests
│   ├── RequestRow.tsx         # Single row in the grid
│   ├── SessionHeader.tsx      # Session URL display + copy button
│   └── ClearButton.tsx        # Delete/clear actions
├── pages/
│   ├── HomePage.tsx           # Landing page — create session
│   └── SessionPage.tsx        # Session view at /:sessionId
├── types/
│   └── api.ts                 # TypeScript types matching backend models
├── App.tsx                    # Router setup
└── main.tsx                   # Vite entry point
```

---

## URL Routing

Session pages are accessible at `webhook.app/:sessionId`:

```tsx
// frontend/src/App.tsx
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { HomePage } from "./pages/HomePage";
import { SessionPage } from "./pages/SessionPage";

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage />} />
        {/* Session view — bookmarkable URL */}
        <Route path="/:sessionId" element={<SessionPage />} />
      </Routes>
    </BrowserRouter>
  );
}
```

---

## API Client Pattern

All backend calls go through `webhookApi.ts` — never call `fetch` directly in components:

```typescript
// frontend/src/api/webhookApi.ts
const BASE_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api/v1";

export async function createSession(): Promise<Session> {
  const res = await fetch(`${BASE_URL}/sessions`, { method: "POST" });
  if (!res.ok) throw new Error(`Failed to create session: ${res.status}`);
  return res.json();
}

// signal: optional AbortSignal — pass one from AbortController to cancel in-flight polls
export async function getRequests(sessionId: string, signal?: AbortSignal): Promise<WebhookRequest[]> {
  const res = await fetch(`${BASE_URL}/sessions/${sessionId}/requests`, { signal });
  if (!res.ok) throw new Error(`Failed to fetch requests: ${res.status}`);
  return res.json();
}

export async function clearRequests(sessionId: string): Promise<void> {
  const res = await fetch(`${BASE_URL}/sessions/${sessionId}/requests`, { method: "DELETE" });
  if (!res.ok) throw new Error(`Failed to clear requests: ${res.status}`);
}

// Sends a test POST to the webhook URL via a relative path so it goes through
// the Vite proxy (dev) or nginx (prod) — avoids CORS preflight.
export async function sendTestRequest(
  webhookUrl: string,
  contentType: string,
  body: string,
): Promise<{ status: number; statusText: string }> {
  const relativeUrl = new URL(webhookUrl).pathname;
  const res = await fetch(relativeUrl, {
    method: "POST",
    headers: contentType ? { "Content-Type": contentType } : {},
    body: body || undefined,
  });
  return { status: res.status, statusText: res.statusText };
}
```

---

## TypeScript Types

```typescript
// frontend/src/types/api.ts
// Mirror backend Pydantic models exactly

export interface Session {
  id: string;
  url: string;
  created_at: string;  // ISO 8601
  request_count: number;
}

export interface WebhookRequest {
  id: string;
  received_at: string;
  method: string;
  headers: Record<string, string>;
  body: string;
  content_type: string | null;
}
```

---

## Page Component Pattern

```tsx
// frontend/src/pages/SessionPage.tsx
import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { getSession, getRequests, clearRequests } from "../api/webhookApi";
import type { Session, WebhookRequest } from "../types/api";

export function SessionPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();
  const [session, setSession] = useState<Session | null>(null);
  const [requests, setRequests] = useState<WebhookRequest[]>([]);
  const [clearError, setClearError] = useState<string | null>(null);

  // Load session on mount; redirect to home on 404
  useEffect(() => {
    if (!sessionId) return;
    getSession(sessionId).then(setSession).catch(() => navigate("/"));
  }, [sessionId, navigate]);

  // Poll every 2s — abort any previous in-flight request before issuing the next
  useEffect(() => {
    if (!sessionId) return;
    let controller = new AbortController();
    const poll = setInterval(() => {
      controller.abort();
      controller = new AbortController();
      getRequests(sessionId, controller.signal)
        .then(setRequests)
        .catch((err: unknown) => {
          if (err instanceof DOMException && err.name === "AbortError") return;
          clearInterval(poll);
          navigate("/");  // Session gone (404) — go home
        });
    }, 2000);
    return () => { clearInterval(poll); controller.abort(); };
  }, [sessionId, navigate]);

  const handleClear = async () => {
    if (!sessionId) return;
    try {
      await clearRequests(sessionId);
      setRequests([]);
      setClearError(null);
    } catch {
      // Do NOT clear local state — backend operation failed
      setClearError("Failed to clear requests. Please try again.");
    }
  };

  // Show loading state while session data is in-flight (prevents blank flash)
  if (!session) return <div>Loading…</div>;

  return (/* ... render with session, requests, clearError ... */);
}
```

---

## Component Pattern

```tsx
// frontend/src/components/RequestGrid.tsx
import { useMemo } from "react";
import type { WebhookRequest } from "../types/api";

interface Props {
  requests: WebhookRequest[];
  onClear: () => void;
}

// Functional component with typed props — no class components
export function RequestGrid({ requests, onClear }: Props) {
  // useMemo avoids re-creating the reversed array on every render
  const reversed = useMemo(() => [...requests].reverse(), [requests]);

  return (
    <div>
      <button onClick={onClear}>Clear</button>
      {/* Newest first */}
      <div style={{ overflowY: "auto", maxHeight: "80vh" }}>
        {reversed.map((req) => (
          <RequestRow key={req.id} request={req} />
        ))}
      </div>
    </div>
  );
}
```

---

## Conventions

| Aspect | Convention |
|--------|------------|
| Components | Functional only, TypeScript, named exports |
| Files | `PascalCase.tsx` for components, `camelCase.ts` for utilities |
| State | `useState` + `useEffect` — no external state library |
| Styling | CSS modules or inline styles (no CSS-in-JS dependencies) |
| API calls | Always in `api/webhookApi.ts`, never inline in components |
| Error handling | `error` state string displayed inline; no alert() |
| Environment vars | `VITE_*` prefix, accessed via `import.meta.env` |

---

## Environment Configuration

```bash
# frontend/.env.local (gitignored)
VITE_API_URL=http://localhost:8000/api/v1
```

```typescript
// Access in code:
const apiUrl = import.meta.env.VITE_API_URL;
```

---

## Anti-Patterns

| ❌ Avoid | ✅ Instead | Why |
|----------|-----------|-----|
| `fetch()` inside component | Call `webhookApi.ts` functions | Single source of truth for API |
| Class components | Functional + hooks | Modern React standard |
| `any` type | Proper TypeScript types from `types/api.ts` | Type safety |
| Redux for simple state | `useState` | KISS — no need for global state |
| WebSockets initially | Polling every 2s | Simpler, works for MVP |
| `return null` on loading | Show a loading indicator | Prevents blank flash; users see feedback |
| Optimistic clear on API error | Only clear state on success | If the backend fails, local state must stay in sync |
| Unguarded `setInterval` polls | Use `AbortController` per tick | Prevents stale responses piling up when backend is slow |
| `[...arr].reverse()` in render | `useMemo(() => [...arr].reverse(), [arr])` | Avoids unnecessary array allocation every render |

---

## Running the Frontend

| Task | Command |
|------|---------|
| Install deps | `cd frontend && npm install` |
| Dev server | `npm run dev` |
| Build | `npm run build` |
| Type check | `npm run typecheck` |
| Lint | `npm run lint` |
| Test (watch) | `npm run test` |
| Test (CI / one-shot) | `npx vitest run` |
| Test + coverage | `npm run test:coverage` |

**Testing stack**: Vitest 3 + React Testing Library + jsdom. Setup file: `src/setupTests.ts` (extends `@testing-library/jest-dom/vitest`).

**Fake timer pattern** for polling tests — only fake `setInterval` so RTL's `waitFor`/`findBy*` still work:
```tsx
beforeEach(() => vi.useFakeTimers({ toFake: ["setInterval", "clearInterval"] }));
afterEach(() => { vi.clearAllTimers(); vi.useRealTimers(); });

// Advance a poll tick and flush async state update:
await act(async () => { vi.advanceTimersByTime(2001); });
```

---

## Quick Reference

| Need | Location |
|------|----------|
| All API calls | `frontend/src/api/webhookApi.ts` |
| TypeScript types | `frontend/src/types/api.ts` |
| Route setup | `frontend/src/App.tsx` |
| Session page | `frontend/src/pages/SessionPage.tsx` |
| Request display | `frontend/src/components/RequestGrid.tsx` |
| Env config | `frontend/.env.local` |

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

export async function getRequests(sessionId: string): Promise<WebhookRequest[]> {
  const res = await fetch(`${BASE_URL}/sessions/${sessionId}/requests`);
  if (!res.ok) throw new Error(`Failed to fetch requests: ${res.status}`);
  return res.json();
}

export async function clearRequests(sessionId: string): Promise<void> {
  const res = await fetch(`${BASE_URL}/sessions/${sessionId}/requests`, { method: "DELETE" });
  if (!res.ok) throw new Error(`Failed to clear requests: ${res.status}`);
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
import { useParams } from "react-router-dom";
import { getRequests, clearRequests } from "../api/webhookApi";
import { RequestGrid } from "../components/RequestGrid";
import type { WebhookRequest } from "../types/api";

export function SessionPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const [requests, setRequests] = useState<WebhookRequest[]>([]);
  const [error, setError] = useState<string | null>(null);

  // Poll for new requests every 2 seconds — simple and works without WebSockets
  useEffect(() => {
    if (!sessionId) return;
    const poll = setInterval(async () => {
      try {
        setRequests(await getRequests(sessionId));
      } catch (e) {
        setError("Failed to load requests");
      }
    }, 2000);
    return () => clearInterval(poll);  // Cleanup on unmount
  }, [sessionId]);

  const handleClear = async () => {
    await clearRequests(sessionId!);
    setRequests([]);
  };

  if (error) return <div>Error: {error}</div>;
  return <RequestGrid requests={requests} onClear={handleClear} />;
}
```

---

## Component Pattern

```tsx
// frontend/src/components/RequestGrid.tsx
import type { WebhookRequest } from "../types/api";

interface Props {
  requests: WebhookRequest[];
  onClear: () => void;
}

// Functional component with typed props — no class components
export function RequestGrid({ requests, onClear }: Props) {
  return (
    <div>
      <button onClick={onClear}>Clear</button>
      {/* Newest first */}
      <div style={{ overflowY: "auto", maxHeight: "80vh" }}>
        {[...requests].reverse().map((req) => (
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

---

## Running the Frontend

| Task | Command |
|------|---------|
| Install deps | `cd frontend && npm install` |
| Dev server | `npm run dev` |
| Build | `npm run build` |
| Type check | `npm run typecheck` |
| Lint | `npm run lint` |
| Test | `npm run test` |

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

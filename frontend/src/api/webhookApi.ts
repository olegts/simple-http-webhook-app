// Typed API client — all backend calls go through here, never call fetch directly in components.
import type { Session, WebhookRequest } from "../types/api";

const BASE_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api/v1";

export async function createSession(): Promise<Session> {
  const res = await fetch(`${BASE_URL}/sessions`, { method: "POST" });
  if (!res.ok) throw new Error(`Failed to create session: ${res.status}`);
  return res.json() as Promise<Session>;
}

export async function getSession(id: string): Promise<Session> {
  const res = await fetch(`${BASE_URL}/sessions/${id}`);
  if (!res.ok) throw new Error(`Failed to get session: ${res.status}`);
  return res.json() as Promise<Session>;
}

export async function getRequests(
  sessionId: string,
  signal?: AbortSignal,
): Promise<WebhookRequest[]> {
  const res = await fetch(`${BASE_URL}/sessions/${sessionId}/requests`, { signal });
  if (!res.ok) throw new Error(`Failed to fetch requests: ${res.status}`);
  return res.json() as Promise<WebhookRequest[]>;
}

export async function clearRequests(sessionId: string): Promise<void> {
  const res = await fetch(`${BASE_URL}/sessions/${sessionId}/requests`, {
    method: "DELETE",
  });
  if (!res.ok) throw new Error(`Failed to clear requests: ${res.status}`);
}

export async function deleteSession(sessionId: string): Promise<void> {
  const res = await fetch(`${BASE_URL}/sessions/${sessionId}`, {
    method: "DELETE",
  });
  if (!res.ok) throw new Error(`Failed to delete session: ${res.status}`);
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

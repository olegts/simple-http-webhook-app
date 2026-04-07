import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { getSession, getRequests, clearRequests } from "../api/webhookApi";
import { SessionHeader } from "../components/SessionHeader";
import { RequestSender } from "../components/RequestSender";
import { RequestGrid } from "../components/RequestGrid";
import type { Session, WebhookRequest } from "../types/api";
import styles from "./SessionPage.module.css";

export function SessionPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();
  const [session, setSession] = useState<Session | null>(null);
  const [requests, setRequests] = useState<WebhookRequest[]>([]);
  const [clearError, setClearError] = useState<string | null>(null);

  // Load initial session data; redirect to home on 404
  useEffect(() => {
    if (!sessionId) return;
    getSession(sessionId)
      .then(setSession)
      .catch(() => navigate("/"));
  }, [sessionId, navigate]);

  // Poll for new requests every 2s — abort the previous in-flight request on each tick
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
          // Stop polling when session is gone (404)
          clearInterval(poll);
          navigate("/");
        });
    }, 2000);
    return () => {
      clearInterval(poll);
      controller.abort();
    };
  }, [sessionId, navigate]);

  const handleClear = async () => {
    if (!sessionId) return;
    try {
      await clearRequests(sessionId);
      setRequests([]);
      setClearError(null);
    } catch {
      setClearError("Failed to clear requests. Please try again.");
    }
  };

  if (!session) return <div className={styles.loading}>Loading…</div>;

  return (
    <div className={styles.page}>
      {clearError && <p className={styles.error}>{clearError}</p>}
      <SessionHeader session={session} requestCount={requests.length} />
      <div className={styles.content}>
        <RequestSender webhookUrl={session.url} />
        <RequestGrid requests={requests} onClear={handleClear} />
      </div>
    </div>
  );
}

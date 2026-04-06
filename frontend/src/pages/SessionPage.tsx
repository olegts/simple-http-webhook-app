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

  // Load initial session data; redirect to home on 404
  useEffect(() => {
    if (!sessionId) return;
    getSession(sessionId)
      .then(setSession)
      .catch(() => navigate("/"));
  }, [sessionId, navigate]);

  // Poll for new requests every 2s — simple and works without WebSockets
  useEffect(() => {
    if (!sessionId) return;
    const poll = setInterval(() => {
      getRequests(sessionId)
        .then(setRequests)
        .catch(() => {
          // Stop polling on session gone (404)
          clearInterval(poll);
          navigate("/");
        });
    }, 2000);
    return () => clearInterval(poll);
  }, [sessionId, navigate]);

  const handleClear = async () => {
    if (!sessionId) return;
    await clearRequests(sessionId);
    setRequests([]);
  };

  if (!session) return null;

  return (
    <div className={styles.page}>
      <SessionHeader session={session} requestCount={requests.length} />
      <div className={styles.content}>
        <RequestSender webhookUrl={session.url} />
        <RequestGrid requests={requests} onClear={handleClear} />
      </div>
    </div>
  );
}

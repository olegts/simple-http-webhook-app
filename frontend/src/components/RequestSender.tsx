import { useState } from "react";
import styles from "./RequestSender.module.css";

interface Props {
  webhookUrl: string;
}

// Sends a test HTTP request directly to the webhook URL (bypasses the API client —
// we want it to hit the webhook endpoint, not the management API).
export function RequestSender({ webhookUrl }: Props) {
  const [method, setMethod] = useState("POST");
  const [contentType, setContentType] = useState("application/json");
  const [body, setBody] = useState('{"test": 1}');
  const [sending, setSending] = useState(false);
  const [status, setStatus] = useState<string | null>(null);

  const handleSend = async () => {
    setSending(true);
    setStatus(null);
    try {
      // Use a relative URL (path only) so the request goes through the Vite proxy
      // (dev) or nginx (prod) — avoids CORS preflight entirely.
      const relativeUrl = new URL(webhookUrl).pathname;
      const res = await fetch(relativeUrl, {
        method,
        headers: contentType ? { "Content-Type": contentType } : {},
        // GET/HEAD don't have a body
        body: method !== "GET" && method !== "HEAD" ? body || undefined : undefined,
      });
      setStatus(`Sent — ${res.status} ${res.statusText}`);
    } catch {
      setStatus("Failed to send request");
    } finally {
      setSending(false);
    }
  };

  return (
    <div className={styles.sender}>
      <h2 className={styles.title}>Send Test Request</h2>
      <div className={styles.row}>
        <select
          className={styles.method}
          value={method}
          onChange={(e) => setMethod(e.target.value)}
        >
          {["GET", "POST", "PUT", "PATCH", "DELETE"].map((m) => (
            <option key={m}>{m}</option>
          ))}
        </select>
        <input
          className={styles.contentType}
          type="text"
          placeholder="Content-Type"
          value={contentType}
          onChange={(e) => setContentType(e.target.value)}
        />
      </div>
      <textarea
        className={styles.body}
        rows={4}
        placeholder="Request body (optional)"
        value={body}
        onChange={(e) => setBody(e.target.value)}
      />
      <div className={styles.footer}>
        <button
          className={styles.sendButton}
          onClick={handleSend}
          disabled={sending}
        >
          {sending ? "Sending…" : "Send"}
        </button>
        {status && <span className={styles.status}>{status}</span>}
      </div>
    </div>
  );
}

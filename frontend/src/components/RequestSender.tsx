import { useState } from "react";
import { sendTestRequest } from "../api/webhookApi";
import styles from "./RequestSender.module.css";

interface Props {
  webhookUrl: string;
}

export function RequestSender({ webhookUrl }: Props) {
  const [contentType, setContentType] = useState("application/json");
  const [body, setBody] = useState('{"test": 1}');
  const [sending, setSending] = useState(false);
  const [status, setStatus] = useState<string | null>(null);

  const handleSend = async () => {
    setSending(true);
    setStatus(null);
    try {
      const res = await sendTestRequest(webhookUrl, contentType, body);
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

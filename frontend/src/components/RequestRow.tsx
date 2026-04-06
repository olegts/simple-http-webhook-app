import { useState } from "react";
import type { WebhookRequest } from "../types/api";
import styles from "./RequestRow.module.css";

interface Props {
  request: WebhookRequest;
}

// Returns a CSS class name for the method badge based on HTTP method
function methodClass(method: string): string {
  const map: Record<string, string> = {
    GET: styles.get,
    POST: styles.post,
    PUT: styles.put,
    PATCH: styles.patch,
    DELETE: styles.delete,
  };
  return map[method.toUpperCase()] ?? styles.other;
}

function formatTimestamp(iso: string): string {
  return new Date(iso).toLocaleTimeString(undefined, {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export function RequestRow({ request }: Props) {
  const [expanded, setExpanded] = useState(false);

  // Pretty-print body: use body_json when available, else raw body string
  const bodyDisplay =
    request.body_json != null
      ? JSON.stringify(request.body_json, null, 2)
      : request.body;

  return (
    <div className={styles.row}>
      <button
        className={styles.summary}
        onClick={() => setExpanded((v) => !v)}
        aria-expanded={expanded}
      >
        <span className={`${styles.method} ${methodClass(request.method)}`}>
          {request.method}
        </span>
        <span className={styles.timestamp}>
          {formatTimestamp(request.received_at)}
        </span>
        {request.content_type && (
          <span className={styles.contentType}>{request.content_type}</span>
        )}
        <span className={styles.chevron}>{expanded ? "▲" : "▼"}</span>
      </button>

      {expanded && (
        <div className={styles.detail}>
          <section className={styles.section}>
            <h4 className={styles.sectionTitle}>Headers</h4>
            <table className={styles.table}>
              <tbody>
                {Object.entries(request.headers).map(([key, val]) => (
                  <tr key={key}>
                    <td className={styles.headerKey}>{key}</td>
                    <td className={styles.headerVal}>{val}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          {bodyDisplay && (
            <section className={styles.section}>
              <h4 className={styles.sectionTitle}>Body</h4>
              <pre className={styles.body}>{bodyDisplay}</pre>
            </section>
          )}
        </div>
      )}
    </div>
  );
}

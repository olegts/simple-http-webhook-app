import { useMemo } from "react";
import type { WebhookRequest } from "../types/api";
import { RequestRow } from "./RequestRow";
import styles from "./RequestGrid.module.css";

interface Props {
  requests: WebhookRequest[];
  onClear: () => void;
}

export function RequestGrid({ requests, onClear }: Props) {
  // Avoid re-creating the reversed array on every render
  const reversed = useMemo(() => [...requests].reverse(), [requests]);

  return (
    <div className={styles.grid}>
      <div className={styles.header}>
        <h2 className={styles.title}>Recorded Requests</h2>
        {requests.length > 0 && (
          <button className={styles.clearButton} onClick={onClear}>
            Clear All
          </button>
        )}
      </div>

      {requests.length === 0 ? (
        <div className={styles.empty}>
          <span className={styles.pulse} />
          Waiting for requests…
        </div>
      ) : (
        <div className={styles.list}>
          {/* Newest first */}
          {reversed.map((req) => (
            <RequestRow key={req.id} request={req} />
          ))}
        </div>
      )}
    </div>
  );
}

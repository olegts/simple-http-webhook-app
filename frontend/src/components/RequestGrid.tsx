import type { WebhookRequest } from "../types/api";
import { RequestRow } from "./RequestRow";
import styles from "./RequestGrid.module.css";

interface Props {
  requests: WebhookRequest[];
  onClear: () => void;
}

export function RequestGrid({ requests, onClear }: Props) {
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
          {[...requests].reverse().map((req) => (
            <RequestRow key={req.id} request={req} />
          ))}
        </div>
      )}
    </div>
  );
}

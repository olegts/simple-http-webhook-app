import { useState } from "react";
import type { Session } from "../types/api";
import styles from "./SessionHeader.module.css";

interface Props {
  session: Session;
  requestCount: number;
}

export function SessionHeader({ session, requestCount }: Props) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(session.url);
    setCopied(true);
    // Reset "Copied!" feedback after 2s
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <header className={styles.header}>
      <div className={styles.inner}>
        <div className={styles.top}>
          <span className={styles.appName}>Webhook Inspector</span>
          <span className={styles.badge}>{requestCount} requests</span>
        </div>
        <div className={styles.urlRow}>
          <code className={styles.url}>{session.url}</code>
          <button className={styles.copyButton} onClick={handleCopy}>
            {copied ? "Copied!" : "Copy URL"}
          </button>
        </div>
      </div>
    </header>
  );
}

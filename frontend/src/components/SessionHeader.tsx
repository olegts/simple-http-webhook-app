import { useState, useEffect, useRef } from "react";
import type { Session } from "../types/api";
import styles from "./SessionHeader.module.css";

interface Props {
  session: Session;
  requestCount: number;
}

export function SessionHeader({ session, requestCount }: Props) {
  const [copied, setCopied] = useState(false);
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Clear any pending reset timer on unmount to prevent state updates on dead component
  useEffect(() => {
    return () => {
      if (timeoutRef.current !== null) clearTimeout(timeoutRef.current);
    };
  }, []);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(session.url);
    setCopied(true);
    if (timeoutRef.current !== null) clearTimeout(timeoutRef.current);
    // Reset "Copied!" feedback after 2s
    timeoutRef.current = setTimeout(() => setCopied(false), 2000);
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

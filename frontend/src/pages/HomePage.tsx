import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { createSession } from "../api/webhookApi";
import styles from "./HomePage.module.css";

export function HomePage() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleCreate = async () => {
    setLoading(true);
    setError(null);
    try {
      const session = await createSession();
      navigate(`/${session.id}`);
    } catch {
      setError("Failed to create session. Is the backend running?");
      setLoading(false);
    }
  };

  return (
    <div className={styles.page}>
      <div className={styles.hero}>
        <h1 className={styles.title}>Webhook Inspector</h1>
        <p className={styles.tagline}>
          Instantly capture and inspect HTTP webhook requests
        </p>
        <button
          className={styles.createButton}
          onClick={handleCreate}
          disabled={loading}
        >
          {loading ? "Creating…" : "Create New Session"}
        </button>
        {error && <p className={styles.error}>{error}</p>}
      </div>
    </div>
  );
}

import { useEffect, useState } from "react";
import { Session, client } from "../api/client";

export default function AdminPage({ session }: { session: Session }) {
  const [data, setData] = useState<any | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (session.role !== "admin") {
      setError("Admin only");
      return;
    }
    client
      .evaluations(session.token)
      .then(setData)
      .catch((e) => setError(e.message));
  }, [session]);

  if (error) return <section className="panel" style={{ color: "var(--danger)" }}>{error}</section>;
  if (!data) return <section className="panel muted">Loading evaluation summary…</section>;

  return (
    <section className="panel">
      <h2 style={{ marginTop: 0, fontFamily: "var(--serif)", fontWeight: 400 }}>
        Evaluation dashboard
      </h2>
      <div className="stat-row">
        <div className="stat">
          <strong>{data.total_cases}</strong>
          Cases
        </div>
        <div className="stat">
          <strong>{data.passed}</strong>
          Passed
        </div>
        <div className="stat">
          <strong>{data.failed}</strong>
          Failed
        </div>
      </div>
      <p className="muted">{data.notes}</p>
    </section>
  );
}

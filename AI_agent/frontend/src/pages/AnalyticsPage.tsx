import { useEffect, useMemo, useState } from "react";
import { Session, client } from "../api/client";

export default function AnalyticsPage({ session }: { session: Session }) {
  const [data, setData] = useState<any | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    client
      .metrics(session.token)
      .then(setData)
      .catch((e) => setError(e.message));
  }, [session.token]);

  const byDate = useMemo(() => {
    if (!data) return [];
    const map = new Map<string, number>();
    for (const row of data.daily_series || []) {
      map.set(row.date, (map.get(row.date) || 0) + row.purchase_count);
    }
    return [...map.entries()].sort((a, b) => a[0].localeCompare(b[0])).slice(-14);
  }, [data]);

  const max = Math.max(1, ...byDate.map(([, v]) => v));

  if (error) {
    return <section className="panel" style={{ color: "var(--danger)" }}>{error}</section>;
  }
  if (!data) {
    return <section className="panel muted">Loading metrics…</section>;
  }

  return (
    <section className="panel">
      <h2 style={{ marginTop: 0, fontFamily: "var(--serif)", fontWeight: 400 }}>
        Roaming analytics
      </h2>
      <p className="muted">Previous calendar month aggregates from purchase facts</p>
      <div className="stat-row">
        <div className="stat">
          <strong>{data.last_month_roaming_purchases}</strong>
          Packages sold
        </div>
        <div className="stat">
          <strong>{data.last_month_unique_customers}</strong>
          Unique customers
        </div>
        <div className="stat">
          <strong>€{Number(data.last_month_revenue).toFixed(2)}</strong>
          Revenue
        </div>
      </div>
      <h3 style={{ fontFamily: "var(--serif)", fontWeight: 400 }}>Recent daily purchase counts</h3>
      <div className="bar-chart">
        {byDate.map(([day, count]) => (
          <div className="bar-row" key={day}>
            <span>{day.slice(5)}</span>
            <div className="bar">
              <span style={{ width: `${(count / max) * 100}%` }} />
            </div>
            <span>{count}</span>
          </div>
        ))}
      </div>
    </section>
  );
}

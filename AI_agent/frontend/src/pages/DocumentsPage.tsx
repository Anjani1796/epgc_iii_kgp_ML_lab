import { useEffect, useState } from "react";
import { Session, client } from "../api/client";

export default function DocumentsPage({ session }: { session: Session }) {
  const [docs, setDocs] = useState<any[]>([]);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  async function refresh() {
    setDocs(await client.documents(session.token));
  }

  useEffect(() => {
    refresh().catch((e) => setError(e.message));
  }, [session.token]);

  async function onUpload(file: File | null) {
    if (!file) return;
    setMsg("");
    setError("");
    try {
      const res = await client.upload(session.token, file);
      setMsg(`Uploaded job ${res.job_id} → ${res.status}`);
      await refresh();
    } catch (e: any) {
      setError(e.message);
    }
  }

  return (
    <section className="panel">
      <div style={{ display: "flex", justifyContent: "space-between", gap: "1rem", flexWrap: "wrap" }}>
        <div>
          <h2 style={{ margin: 0, fontFamily: "var(--serif)", fontWeight: 400 }}>Document library</h2>
          <p className="muted">Authorized documents and ingestion status</p>
        </div>
        {(session.role === "admin" || session.role === "analyst") && (
          <label className="primary-btn" style={{ cursor: "pointer" }}>
            Upload
            <input
              type="file"
              hidden
              onChange={(e) => onUpload(e.target.files?.[0] || null)}
            />
          </label>
        )}
      </div>
      {msg && <p style={{ color: "var(--accent)" }}>{msg}</p>}
      {error && <p style={{ color: "var(--danger)" }}>{error}</p>}
      {docs.length === 0 ? (
        <div className="empty">No documents visible for this role.</div>
      ) : (
        <table className="table">
          <thead>
            <tr>
              <th>Document</th>
              <th>Version</th>
              <th>Status</th>
              <th>Access</th>
              <th>Country</th>
            </tr>
          </thead>
          <tbody>
            {docs.map((d) => (
              <tr key={`${d.document_id}-${d.version}`}>
                <td>{d.file_name}</td>
                <td>{d.version}</td>
                <td>{d.status}</td>
                <td>{d.access_group}</td>
                <td>{d.country || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}

import { FormEvent, useState } from "react";
import { client, saveSession, Session } from "../api/client";

export default function LoginPage({ onLogin }: { onLogin: (s: Session) => void }) {
  const [username, setUsername] = useState("analyst");
  const [password, setPassword] = useState("AnalystDemo!234");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await client.login(username, password);
      const session = {
        token: res.access_token,
        username: res.username,
        role: res.role,
      };
      saveSession(session);
      onLogin(session);
    } catch (err: any) {
      setError(err.message || "Login failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="hero-login">
      <div className="panel">
        <h1>AcmeTel Knowledge</h1>
        <p>
          Local enterprise RAG demo with citations, analytics, and eligibility checks.
          Generation defaults to <em>extractive</em> mode — not generative.
        </p>
        <form className="form-stack" onSubmit={submit}>
          <label>
            Username
            <input value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" />
          </label>
          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
            />
          </label>
          {error && <div style={{ color: "var(--danger)" }}>{error}</div>}
          <button className="primary-btn" disabled={loading}>
            {loading ? "Signing in…" : "Sign in"}
          </button>
        </form>
        <p className="muted" style={{ marginTop: "1rem", fontSize: "0.85rem" }}>
          Demo accounts: admin / analyst / employee (passwords in .env.example)
        </p>
      </div>
    </div>
  );
}

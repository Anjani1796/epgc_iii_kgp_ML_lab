import { FormEvent, useState } from "react";
import { Session, client } from "../api/client";

type Msg = {
  role: "user" | "assistant";
  text: string;
  status?: string;
  route?: string[];
  citations?: any[];
  evidence?: any[];
  trace_id?: string;
  mode?: string;
};

const SAMPLES = [
  "What is the EU roaming allowance for the Premium plan sold in Germany?",
  "How much does Premium cost?",
  "How many roaming packages were sold last month?",
  "Is synthetic customer C101 eligible for roaming?",
  "What is the company's annual profit?",
];

export default function ChatPage({ session }: { session: Session }) {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [expanded, setExpanded] = useState<string | null>(null);

  async function ask(q: string) {
    setError("");
    setLoading(true);
    setMessages((m) => [...m, { role: "user", text: q }]);
    try {
      const res = await client.chat(session.token, q);
      setMessages((m) => [
        ...m,
        {
          role: "assistant",
          text: res.answer,
          status: res.status,
          route: res.route,
          citations: res.citations,
          evidence: res.evidence,
          trace_id: res.trace_id,
          mode: res.mode,
        },
      ]);
    } catch (err: any) {
      setError(err.message || "Chat failed");
      setMessages((m) => [
        ...m,
        { role: "assistant", text: "Request failed.", status: "error" },
      ]);
    } finally {
      setLoading(false);
    }
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    const q = question.trim();
    if (!q) return;
    setQuestion("");
    await ask(q);
  }

  async function rate(traceId: string, rating: number) {
    await client.feedback(session.token, traceId, rating);
  }

  return (
    <div className="grid-2">
      <section className="panel">
        <div className="meta">
          Ask product, policy, analytics, or eligibility questions
          {loading && <span className="status-pill">thinking…</span>}
        </div>
        <div className="chat-log">
          {messages.length === 0 && (
            <div className="empty">No messages yet. Try a sample question →</div>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`bubble ${m.role}`}>
              <div className="meta">
                {m.role === "user" ? "You" : "Assistant"}
                {m.status && (
                  <span className={`status-pill ${m.status}`}>{m.status}</span>
                )}
                {m.mode && <span className="status-pill">{m.mode}</span>}
                {m.route && m.route.length > 0 && (
                  <span className="status-pill">route: {m.route.join("+")}</span>
                )}
              </div>
              <div style={{ whiteSpace: "pre-wrap" }}>{m.text}</div>
              {m.citations && m.citations.length > 0 && (
                <div className="citations">
                  {m.citations.map((c) => (
                    <div key={c.chunk_id} className="citation">
                      <strong>
                        {c.title} · {c.page_or_section} · {c.version}
                      </strong>
                      <div>{c.excerpt}</div>
                    </div>
                  ))}
                </div>
              )}
              {m.evidence && m.evidence.length > 0 && (
                <div style={{ marginTop: "0.6rem" }}>
                  <button
                    className="ghost-btn"
                    onClick={() =>
                      setExpanded(expanded === m.trace_id ? null : m.trace_id || null)
                    }
                  >
                    {expanded === m.trace_id ? "Hide evidence" : "Show retrieved evidence"}
                  </button>
                  {expanded === m.trace_id && (
                    <div className="citations">
                      {m.evidence.map((e) => (
                        <div key={e.chunk_id} className="citation">
                          [{e.citation_id}] {e.chunk_text.slice(0, 240)}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
              {m.trace_id && m.role === "assistant" && (
                <div style={{ marginTop: "0.6rem", display: "flex", gap: "0.4rem" }}>
                  <button className="ghost-btn" onClick={() => rate(m.trace_id!, 5)}>
                    Helpful
                  </button>
                  <button className="ghost-btn" onClick={() => rate(m.trace_id!, 2)}>
                    Needs work
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
        {error && <div style={{ color: "var(--danger)", marginTop: "0.5rem" }}>{error}</div>}
        <form className="composer" onSubmit={onSubmit}>
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask about roaming, pricing, sales, or eligibility…"
            disabled={loading}
          />
          <button className="primary-btn" disabled={loading}>
            Send
          </button>
        </form>
      </section>
      <aside className="panel">
        <h3 style={{ marginTop: 0, fontFamily: "var(--serif)", fontWeight: 400 }}>
          Sample questions
        </h3>
        <div style={{ display: "grid", gap: "0.55rem" }}>
          {SAMPLES.map((s) => (
            <button key={s} className="ghost-btn" style={{ textAlign: "left" }} onClick={() => ask(s)}>
              {s}
            </button>
          ))}
        </div>
      </aside>
    </div>
  );
}

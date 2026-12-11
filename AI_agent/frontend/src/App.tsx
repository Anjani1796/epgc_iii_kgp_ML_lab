import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { useMemo, useState } from "react";
import { clearSession, loadSession, Session } from "./api/client";
import LoginPage from "./pages/LoginPage";
import ChatPage from "./pages/ChatPage";
import DocumentsPage from "./pages/DocumentsPage";
import AnalyticsPage from "./pages/AnalyticsPage";
import AdminPage from "./pages/AdminPage";

function Shell({
  session,
  onLogout,
  children,
}: {
  session: Session;
  onLogout: () => void;
  children: React.ReactNode;
}) {
  const loc = useLocation();
  const links = useMemo(() => {
    const base = [
      { to: "/", label: "Chat" },
      { to: "/documents", label: "Documents" },
    ];
    if (session.role === "admin" || session.role === "analyst") {
      base.push({ to: "/analytics", label: "Analytics" });
    }
    if (session.role === "admin") {
      base.push({ to: "/admin", label: "Admin" });
    }
    return base;
  }, [session.role]);

  return (
    <div className="app-shell">
      <header className="topnav">
        <div className="brand">
          AcmeTel <span>Knowledge</span>
        </div>
        <nav className="nav-links">
          {links.map((l) => (
            <Link key={l.to} to={l.to} className={loc.pathname === l.to ? "active" : ""}>
              {l.label}
            </Link>
          ))}
          <span className="chip">
            {session.username} · {session.role}
          </span>
          <button className="ghost-btn" onClick={onLogout}>
            Sign out
          </button>
        </nav>
      </header>
      {children}
    </div>
  );
}

export default function App() {
  const [session, setSession] = useState<Session | null>(() => loadSession());

  if (!session) {
    return <LoginPage onLogin={setSession} />;
  }

  return (
    <Shell
      session={session}
      onLogout={() => {
        clearSession();
        setSession(null);
      }}
    >
      <Routes>
        <Route path="/" element={<ChatPage session={session} />} />
        <Route path="/documents" element={<DocumentsPage session={session} />} />
        <Route path="/analytics" element={<AnalyticsPage session={session} />} />
        <Route path="/admin" element={<AdminPage session={session} />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Shell>
  );
}

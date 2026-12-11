const TOKEN_KEY = "acmetel_token";
const USER_KEY = "acmetel_user";

export type Session = { token: string; username: string; role: string };

export function loadSession(): Session | null {
  const token = localStorage.getItem(TOKEN_KEY);
  const raw = localStorage.getItem(USER_KEY);
  if (!token || !raw) return null;
  return { token, ...JSON.parse(raw) };
}

export function saveSession(session: Session) {
  localStorage.setItem(TOKEN_KEY, session.token);
  localStorage.setItem(
    USER_KEY,
    JSON.stringify({ username: session.username, role: session.role })
  );
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

async function api<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers = new Headers(options.headers || {});
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (!(options.body instanceof FormData) && !headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }
  const res = await fetch(path, { ...options, headers });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(detail || res.statusText);
  }
  return res.json();
}

export const client = {
  login: (username: string, password: string) =>
    api<{ access_token: string; username: string; role: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  chat: (token: string, question: string) =>
    api<any>("/chat", { method: "POST", body: JSON.stringify({ question }) }, token),
  documents: (token: string) => api<any[]>("/documents", {}, token),
  upload: (token: string, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return api<any>("/documents", { method: "POST", body: fd }, token);
  },
  metrics: (token: string) => api<any>("/metrics", {}, token),
  feedback: (token: string, trace_id: string, rating: number, comment?: string) =>
    api<any>(
      "/feedback",
      {
        method: "POST",
        body: JSON.stringify({ trace_id, rating, comment }),
      },
      token
    ),
  evaluations: (token: string) => api<any>("/admin/evaluations", {}, token),
};

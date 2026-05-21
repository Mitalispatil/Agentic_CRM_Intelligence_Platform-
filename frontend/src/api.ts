const API = "";

export async function fetchJson<T>(path: string): Promise<T> {
  const res = await fetch(`${API}${path}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.message || res.statusText);
  }
  return res.json();
}

export async function postJson<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${API}${path}`, {
    method: "POST",
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export type EmailRow = {
  id: number;
  sender: string;
  subject: string;
  body_preview: string;
  timestamp: string;
  sentiment_score: number | null;
  category: string | null;
  urgency: string | null;
  requires_human: boolean | null;
  status: string;
  confidence: number | null;
};

export type DashboardStats = {
  total: number;
  pending_human: number;
  replied: number;
  auto_replied: number;
  escalated: number;
  critical: number;
  spam: number;
};

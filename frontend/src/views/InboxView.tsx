import { useEffect, useState } from "react";
import { EmailRow, fetchJson } from "../api";

const TABS = ["all", "needs_human", "auto_replied", "escalated", "spam"] as const;

function sentimentClass(score: number | null) {
  if (score == null) return "";
  if (score > 0.2) return "sent-pos";
  if (score < -0.2) return "sent-neg";
  return "sent-mix";
}

function urgencyBadge(u: string | null) {
  if (!u) return null;
  const c = u.toLowerCase();
  return <span className={`badge ${c}`}>{u}</span>;
}

export default function InboxView({ onSelect }: { onSelect: (row: EmailRow) => void }) {
  const [tab, setTab] = useState<(typeof TABS)[number]>("all");
  const [search, setSearch] = useState("");
  const [emails, setEmails] = useState<EmailRow[]>([]);

  useEffect(() => {
    const q = new URLSearchParams({ tab });
    if (search) q.set("search", search);
    fetchJson<EmailRow[]>(`/emails?${q}`).then(setEmails);
  }, [tab, search]);

  return (
    <div>
      <h1>Mission Control Inbox</h1>
      <div className="tabs">
        {TABS.map((t) => (
          <button key={t} className={tab === t ? "active" : ""} onClick={() => setTab(t)}>
            {t.replace("_", " ")}
          </button>
        ))}
      </div>
      <input
        type="search"
        placeholder="Search subject & body..."
        value={search}
        onChange={(e) => setSearch(e.target.value)}
      />
      <table>
        <thead>
          <tr>
            <th>Sender</th>
            <th>Subject</th>
            <th>Category</th>
            <th>Urgency</th>
            <th>Sentiment</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {emails.map((e) => (
            <tr key={e.id} onClick={() => onSelect(e)}>
              <td>{e.sender}</td>
              <td>{e.subject}</td>
              <td>{e.category || "—"}</td>
              <td>{urgencyBadge(e.urgency)}</td>
              <td className={sentimentClass(e.sentiment_score)}>
                {e.sentiment_score?.toFixed(2) ?? "—"}
              </td>
              <td>{e.status}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {emails.length === 0 && <p>No emails yet. Start the email stream from the sidebar.</p>}
    </div>
  );
}

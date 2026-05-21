import { useEffect, useState } from "react";
import { fetchJson, postJson } from "../api";

type ThreadData = {
  contact: {
    email: string;
    name: string | null;
    status: string;
    account_value: number;
    churn_risk_score: number;
  };
  threads: Array<{
    thread_id: string;
    subject: string;
    emails: Array<{
      id: number;
      subject: string;
      body: string;
      timestamp: string;
      sentiment_score: number | null;
      category: string | null;
      urgency: string | null;
      raw_entities: Record<string, string[]> | null;
      classification: Record<string, unknown> | null;
      actions: Array<{
        id: number;
        action_type: string;
        proposed_content: string | null;
        agent_reasoning_log: unknown;
        is_approved: boolean;
      }>;
    }>;
  }>;
};

function highlightEntities(
  text: string,
  entities: Record<string, string[]> | null,
) {
  if (!entities) return text;
  const all = Object.values(entities).flat();
  let out = text;
  for (const ent of all) {
    if (ent)
      out = out.replace(
        new RegExp(ent.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "g"),
        `<span class="entity">${ent}</span>`,
      );
  }
  return out;
}

export default function ThreadView({
  sender,
  onBack,
}: {
  sender: string;
  onBack: () => void;
}) {
  const [data, setData] = useState<ThreadData | null>(null);
  const [selectedEmailId, setSelectedEmailId] = useState<number | null>(null);

  useEffect(() => {
    fetchJson<ThreadData>(`/threads/${encodeURIComponent(sender)}`).then(
      setData,
    );
  }, [sender]);

  if (!data) return <p>Loading thread...</p>;

  const allEmails = data.threads.flatMap((t) => t.emails);
  const selected =
    allEmails.find((e) => e.id === selectedEmailId) ||
    allEmails[allEmails.length - 1];
  const draft = selected?.actions?.find((a) => a.action_type === "Auto-Reply");

  const approveDraft = async () => {
    if (!draft) return;
    await postJson(`/drafts/${draft.id}/approve`);
    fetchJson<ThreadData>(`/threads/${encodeURIComponent(sender)}`).then(
      setData,
    );
  };

  return (
    <div>
      <button className="action" onClick={onBack}>
        ← Back to Inbox
      </button>
      <h1>Thread Workspace — {sender}</h1>
      <div className="workspace">
        <div className="panel">
          <h3>Email Content</h3>
          {selected && (
            <>
              <p>
                <strong>{selected.subject}</strong>
              </p>
              <div
                dangerouslySetInnerHTML={{
                  __html: highlightEntities(
                    selected.body,
                    selected.raw_entities,
                  ),
                }}
              />
              <div style={{ marginTop: "1rem" }}>
                <button
                  className="action"
                  onClick={approveDraft}
                  disabled={!draft}
                >
                  Approve & Send
                </button>
                <button className="action danger">Escalate</button>
              </div>
            </>
          )}
        </div>
        <div className="panel">
          <h3>Thread Timeline</h3>
          {allEmails.map((e) => (
            <div
              key={e.id}
              className="timeline-item"
              style={{
                cursor: "pointer",
                opacity: selected?.id === e.id ? 1 : 0.7,
              }}
              onClick={() => setSelectedEmailId(e.id)}
            >
              <small>{new Date(e.timestamp).toLocaleString()}</small>
              <div>{e.subject}</div>
              <span
                className={
                  e.sentiment_score != null && e.sentiment_score < 0
                    ? "sent-neg"
                    : "sent-pos"
                }
              >
                {e.sentiment_score?.toFixed(2)}
              </span>
              <span className="badge medium">{e.category}</span>
            </div>
          ))}
        </div>
        <div className="panel">
          <h3>Contact Profile</h3>
          <p>
            <strong>{data.contact.name || data.contact.email}</strong>
          </p>
          <p>Status: {data.contact.status}</p>
          <p>Account value: ${data.contact.account_value.toLocaleString()}</p>
          <p>Churn risk: {(data.contact.churn_risk_score * 100).toFixed(0)}%</p>
          <h4>Agent / Classification</h4>
          {selected?.classification && (
            <pre style={{ fontSize: "0.75rem", overflow: "auto" }}>
              {JSON.stringify(selected.classification, null, 2)}
            </pre>
          )}
          {draft && (
            <div>
              <h4>Draft Reply</h4>
              <p style={{ fontSize: "0.85rem" }}>{draft.proposed_content}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

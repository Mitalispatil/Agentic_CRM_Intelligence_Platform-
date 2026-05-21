import { useEffect, useState } from "react";
import { DashboardStats, EmailRow, fetchJson, postJson } from "./api";
import AnalyticsView from "./views/AnalyticsView";
import InboxView from "./views/InboxView";
import ThreadView from "./views/ThreadView";

type View = "inbox" | "thread" | "analytics";

export default function App() {
  const [view, setView] = useState<View>("inbox");
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [selectedSender, setSelectedSender] = useState<string | null>(null);
  const [streamStatus, setStreamStatus] = useState<string>("");

  const loadStats = () => fetchJson<DashboardStats>("/dashboard/stats").then(setStats);

  useEffect(() => {
    loadStats();
    const id = setInterval(loadStats, 5000);
    return () => clearInterval(id);
  }, []);

  const startStream = async () => {
    const r = await postJson<{ message: string }>("/api/stream/start?emails_per_sec=2");
    setStreamStatus(r.message);
  };

  return (
    <div className="app">
      <nav className="sidebar">
        <h2 style={{ fontSize: "1rem", marginTop: 0 }}>CRM Intel</h2>
        <button className={view === "inbox" ? "active" : ""} onClick={() => setView("inbox")}>
          Mission Control
        </button>
        <button
          className={view === "thread" ? "active" : ""}
          onClick={() => setView("thread")}
          disabled={!selectedSender}
        >
          Thread Workspace
        </button>
        <button className={view === "analytics" ? "active" : ""} onClick={() => setView("analytics")}>
          Analytics
        </button>
        <hr style={{ borderColor: "#2a3142" }} />
        <button onClick={startStream}>Start Email Stream</button>
        {streamStatus && <small>{streamStatus}</small>}
        {stats && (
          <div style={{ marginTop: "1rem", fontSize: "0.8rem", color: "#889" }}>
            <div>Pending: {stats.pending_human}</div>
            <div>Critical: {stats.critical}</div>
          </div>
        )}
      </nav>
      <main className="main">
        {view === "inbox" && (
          <InboxView
            onSelect={(row: EmailRow) => {
              setSelectedSender(row.sender);
              setView("thread");
            }}
          />
        )}
        {view === "thread" && selectedSender && (
          <ThreadView sender={selectedSender} onBack={() => setView("inbox")} />
        )}
        {view === "analytics" && <AnalyticsView />}
      </main>
    </div>
  );
}

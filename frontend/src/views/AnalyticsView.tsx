import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  Cell,
} from "recharts";
import { fetchJson } from "../api";

const COLORS = ["#3b82f6", "#ef4444", "#22c55e", "#eab308", "#a855f7", "#64748b"];

export default function AnalyticsView() {
  const [trend, setTrend] = useState<{ points: { date: string; sentiment_score: number }[] } | null>(null);
  const [breakdown, setBreakdown] = useState<Record<string, number>>({});
  const [heatmap, setHeatmap] = useState<{ hour: string; count: number }[]>([]);
  const [agentPerf, setAgentPerf] = useState<Record<string, number>>({});

  useEffect(() => {
    fetchJson("/analytics/sentiment-trend?days=30").then(setTrend);
    fetchJson<{ breakdown: Record<string, number> }>("/analytics/category-breakdown?days=30").then((r) =>
      setBreakdown(r.breakdown)
    );
    fetchJson<{ heatmap: { hour: string; count: number }[] }>("/analytics/response-heatmap").then((r) =>
      setHeatmap(r.heatmap)
    );
    fetchJson<Record<string, number>>("/analytics/agent-performance").then(setAgentPerf);
  }, []);

  const pieData = Object.entries(breakdown).map(([name, value]) => ({ name, value }));

  return (
    <div>
      <h1>Analytics Dashboard</h1>
      <div className="stats">
        <div className="stat-card">
          <span>Auto-reply rate</span>
          <strong>{((agentPerf.auto_reply_rate || 0) * 100).toFixed(0)}%</strong>
        </div>
        <div className="stat-card">
          <span>Escalation rate</span>
          <strong>{((agentPerf.escalation_rate || 0) * 100).toFixed(0)}%</strong>
        </div>
        <div className="stat-card">
          <span>Avg confidence</span>
          <strong>{(agentPerf.average_confidence || 0).toFixed(2)}</strong>
        </div>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.5rem" }}>
        <div className="panel" style={{ maxHeight: "none" }}>
          <h3>Sentiment Trend (global)</h3>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={trend?.points || []}>
              <CartesianGrid stroke="#2a3142" />
              <XAxis dataKey="date" tick={{ fontSize: 10 }} />
              <YAxis domain={[-1, 1]} />
              <Tooltip />
              <Line type="monotone" dataKey="sentiment_score" stroke="#3b82f6" dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <div className="panel" style={{ maxHeight: "none" }}>
          <h3>Category Breakdown</h3>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={pieData} dataKey="value" nameKey="name" outerRadius={80} label>
                {pieData.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>
        <div className="panel" style={{ maxHeight: "none" }}>
          <h3>Response Time Heatmap (by hour)</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={heatmap}>
              <CartesianGrid stroke="#2a3142" />
              <XAxis dataKey="hour" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="count" fill="#22c55e" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}

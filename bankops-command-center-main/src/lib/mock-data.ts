export const kpis = [
  { label: "Total Transactions Today", value: "184,392", delta: "+4.2%", trend: "up" },
  { label: "Flagged Anomalies", value: "1,284", delta: "+12.8%", trend: "up" },
  { label: "Reports Generated", value: "342", delta: "+1.4%", trend: "up" },
  { label: "Pipeline Uptime", value: "99.98%", delta: "0.00%", trend: "flat" },
];

export const txVolume = [
  { day: "Mon", volume: 142000 },
  { day: "Tue", volume: 158000 },
  { day: "Wed", volume: 171000 },
  { day: "Thu", volume: 165000 },
  { day: "Fri", volume: 188000 },
  { day: "Sat", volume: 121000 },
  { day: "Sun", volume: 184392 },
];

export const anomaliesByCategory = [
  { category: "Large Tx", count: 412 },
  { category: "Duplicates", count: 318 },
  { category: "Threshold Breach", count: 287 },
  { category: "Velocity", count: 154 },
  { category: "Geo Mismatch", count: 113 },
];

export const pipelineSteps = [
  { name: "Ingestion", status: "ok" as const },
  { name: "Validation", status: "ok" as const },
  { name: "Anomaly Detection", status: "warn" as const },
  { name: "Reporting", status: "ok" as const },
  { name: "Notification", status: "ok" as const },
];

const accounts = ["ACCT-1042", "ACCT-2381", "ACCT-7723", "ACCT-9012", "ACCT-5566", "ACCT-3344"];
const types = ["Wire", "ACH", "Card", "Internal", "FX"];
const statuses = ["Normal", "Flagged", "Review"] as const;
const severities = ["Low", "Medium", "High"] as const;

export type Tx = {
  id: string;
  date: string;
  account: string;
  amount: number;
  type: string;
  status: typeof statuses[number];
  severity: typeof severities[number];
};

// Fixed reference date so SSR and client generate identical HTML (no hydration mismatch)
const REF = new Date("2026-05-13T12:00:00Z").getTime();

export const transactions: Tx[] = Array.from({ length: 64 }).map((_, i) => {
  const status = statuses[i % 3 === 0 ? (i % 7 === 0 ? 1 : 2) : 0];
  const severity = status === "Normal" ? "Low" : severities[(i % 3)];
  return {
    id: `TX-${(100000 + i).toString()}`,
    date: new Date(REF - i * 3_600_000).toISOString(),
    account: accounts[i % accounts.length],
    amount: Math.round(((i * 7919 + 13337) % 95000 + 500) * 100) / 100,
    type: types[i % types.length],
    status,
    severity: severity as Tx["severity"],
  };
});

export const anomalyScatter = Array.from({ length: 80 }).map((_, i) => ({
  x: (i * 31) % 100,
  y: (i * 71) % 100,
  z: (i * 17) % 50 + 10,
  id: `AN-${i}`,
}));

export const flaggedTx = transactions.filter((t) => t.status !== "Normal").slice(0, 12).map((t, i) => ({
  ...t,
  score: Math.round((60 + i * 3.3) * 10) / 10,
  reason: ["Amount > 50k", "Duplicate within 60s", "Velocity anomaly", "Geo mismatch"][i % 4],
}));

export const riskCounts = { low: 482, medium: 218, high: 94 };

export const mlFlaggedTx = transactions.filter((t) => t.status !== "Normal").slice(0, 12).map((t, i) => ({
  ...t,
  score: Math.round((52 + (i * 3.7)) * 10) / 10,
  reason: ["Isolation Forest outlier", "Autoencoder deviation", "Clustering outlier", "LSTM sequence anomaly"][i % 4],
}));

export const mlAnomalyScatter = Array.from({ length: 80 }).map((_, i) => ({
  x: Math.round(((i * 37) % 100)),
  y: Math.round(((i * 53) % 100)),
  z: Math.round(((i * 13) % 50) + 10),
  id: `ML-${i}`,
}));

export type Notification = {
  id: string;
  type: "high" | "medium" | "low";
  message: string;
  time: string;
  read: boolean;
};

export const notifications: Notification[] = [
  { id: "N-1", type: "high", message: "TX-100063: Amount > $50k threshold breached", time: "2m ago", read: false },
  { id: "N-2", type: "high", message: "Duplicate cluster detected: TX-100021 / TX-100028", time: "8m ago", read: false },
  { id: "N-3", type: "medium", message: "Velocity anomaly in ACCT-7723 — 5 rapid txs in 60s", time: "15m ago", read: false },
  { id: "N-4", type: "high", message: "FX threshold exceeded in 3 Wire transactions", time: "32m ago", read: false },
  { id: "N-5", type: "medium", message: "ML model flagged 4 new geo mismatch events", time: "1h ago", read: true },
  { id: "N-6", type: "low", message: "Daily Anomaly Digest sent to 12 recipients", time: "2h ago", read: true },
  { id: "N-7", type: "low", message: "Pipeline v1.4.2 health check: all systems OK", time: "3h ago", read: true },
];

export const reports = Array.from({ length: 9 }).map((_, i) => ({
  id: `RPT-${2000 + i}`,
  name: ["Daily Anomaly Digest", "Weekly Compliance", "Pipeline Health", "Threshold Breach", "Audit Trail", "FX Summary"][i % 6],
  timestamp: new Date(REF - i * 86400000).toISOString(),
  recipients: ["ops@bank.io", "compliance@bank.io", "ciso@bank.io"].slice(0, (i % 3) + 1),
  status: (["Sent", "Pending", "Failed"] as const)[i % 3],
}));

export const versions = [
  { version: "v1.4.2", date: "2026-05-10", author: "M. Patel", description: "ML scoring model upgraded to v3 with improved precision.", status: "Stable" as const },
  { version: "v1.4.0", date: "2026-04-22", author: "S. Kim", description: "Added Slack alerting and recipient groups.", status: "Stable" as const },
  { version: "v1.3.1", date: "2026-04-01", author: "L. Garcia", description: "Hotfix for ingestion timeout edge case.", status: "Stable" as const },
  { version: "v1.3.0", date: "2026-03-15", author: "M. Patel", description: "Pipeline health monitoring and uptime SLA tracking.", status: "Stable" as const },
  { version: "v1.2.0", date: "2026-02-08", author: "T. Nakamura", description: "Rule engine refactor; legacy YAML rules retired.", status: "Deprecated" as const },
  { version: "v2.0.0-beta", date: "2026-05-01", author: "Platform Team", description: "Streaming-first architecture preview.", status: "In Progress" as const },
];

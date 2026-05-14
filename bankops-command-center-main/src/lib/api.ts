/**
 * API client — calls the FastAPI backend via Vite proxy (/api → localhost:8000).
 * Every function falls back to returning null on any error so the
 * React routes can fall back to mock data when the backend is offline.
 */

const BASE = "http://localhost:8000";

async function get<T>(path: string): Promise<T | null> {
  try {
    const res = await fetch(`${BASE}${path}`, { signal: AbortSignal.timeout(3000) });
    if (!res.ok) return null;
    return res.json() as Promise<T>;
  } catch {
    return null;
  }
}

async function post<T>(path: string): Promise<T | null> {
  try {
    const res = await fetch(`${BASE}${path}`, {
      method: "POST",
      signal: AbortSignal.timeout(5000),
    });
    if (!res.ok) return null;
    return res.json() as Promise<T>;
  } catch {
    return null;
  }
}

// ── Types (mirror what FastAPI returns) ───────────────────────────────────────

export type ApiKpi = {
  label: string;
  value: string;
  delta: string;
  trend: "up" | "down" | "flat";
};

export type ApiTx = {
  id: string;
  timestamp: string;
  account_id: string;
  amount: number;
  tx_type: string;
  description: string;
  status: "Normal" | "Flagged" | "Review";
  severity: "Low" | "Medium" | "High";
};

export type ApiTransactionsPage = {
  total: number;
  page: number;
  pages: number;
  data: ApiTx[];
};

export type ApiFlaggedTx = {
  id: string;
  tx_id: string;
  timestamp: string;
  account_id: string;
  amount: number;
  tx_type: string;
  score: number;
  reason: string;
  severity: string;
  detection_method: string;
};

export type ApiAnomalies = {
  flagged: ApiFlaggedTx[];
  scatter: { x: number; y: number; z: number; id: string }[];
  risk: { low: number; medium: number; high: number };
};

export type ApiPipelineStage = {
  name: string;
  status: "ok" | "warn" | "error";
};

export type ApiReport = {
  id: string;
  name: string;
  timestamp: string;
  recipients: string[];
  status: "Sent" | "Pending" | "Failed" | "Generated";
  file_path?: string;
};

export type ApiVersion = {
  version: string;
  date: string;
  author: string;
  description: string;
  status: "Stable" | "In Progress" | "Deprecated";
};

export type ApiCategory = { category: string; count: number };

// ── API calls ─────────────────────────────────────────────────────────────────

export const api = {
  kpis:               () => get<ApiKpi[]>("/api/kpis"),
  transactions:       (params: string) => get<ApiTransactionsPage>(`/api/transactions?${params}`),
  anomalies:          (method: string) => get<ApiAnomalies>(`/api/anomalies?method=${method}`),
  anomalyCategories:  () => get<ApiCategory[]>("/api/anomaly-categories"),
  pipelineHealth:     () => get<ApiPipelineStage[]>("/api/pipeline-health"),
  reports:            () => get<ApiReport[]>("/api/reports"),
  versions:           () => get<ApiVersion[]>("/api/versions"),
  triggerPipeline:    () => post<{ status: string }>("/api/pipeline/run"),
  generateReport:     () => post<{ status: string }>("/api/reports/generate"),
  downloadReport:     (id: string) => `${BASE}/api/reports/${id}/download`,
};

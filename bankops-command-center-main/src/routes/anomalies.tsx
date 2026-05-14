import { createFileRoute } from "@tanstack/react-router";
import { useState, useEffect, useCallback } from "react";
import {
  ScatterChart, Scatter, XAxis, YAxis, ZAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, PieChart, Pie, Cell,
} from "recharts";
import { PageHeader } from "@/components/layout/PageHeader";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/anomalies")({ component: AnomaliesPage });

type FlaggedTx = {
  tx_id: string;
  account_id: string;
  amount: number;
  tx_type: string;
  score: number;
  reason: string;
  severity: string;
  detection_method: string;
  timestamp: string;
};

function AnomaliesPage() {
  const [mode, setMode] = useState<"rules" | "ml">("rules");
  const [flagged, setFlagged] = useState<FlaggedTx[]>([]);
  const [scatter, setScatter] = useState<{ x: number; y: number; z: number }[]>([]);
  const [risk, setRisk] = useState({ low: 0, medium: 0, high: 0 });
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    const res = await api.anomalies(mode);
    if (res) {
      setFlagged(res.flagged as unknown as FlaggedTx[]);
      setScatter(res.scatter);
      setRisk(res.risk);
    }
    setLoading(false);
  }, [mode]);

  useEffect(() => { load(); }, [load]);

  const donut = [
    { name: "Low",    value: risk.low,    color: "var(--success)"     },
    { name: "Medium", value: risk.medium, color: "var(--warning)"     },
    { name: "High",   value: risk.high,   color: "var(--destructive)" },
  ];
  const total = donut.reduce((a, b) => a + b.value, 0);

  return (
    <div>
      <PageHeader
        title="Anomaly Detection"
        subtitle="Flagged transactions from the latest pipeline run."
        actions={
          <div className="inline-flex rounded-md border border-border bg-card p-0.5">
            {(["rules", "ml"] as const).map((m) => (
              <button key={m} onClick={() => setMode(m)}
                className={cn("px-3 py-1.5 text-xs rounded-sm transition-colors",
                  mode === m ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-foreground")}>
                {m === "rules" ? "Rule-Based" : "ML-Detected"}
              </button>
            ))}
          </div>
        }
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="rounded-xl border border-border bg-card">
          <div className="p-5 border-b border-border">
            <h2 className="font-semibold">Flagged Transactions</h2>
            <p className="text-xs text-muted-foreground">
              {mode === "rules" ? "Rule engine · threshold & pattern checks" : "ML model · Isolation Forest"} · top severity
            </p>
          </div>
          <ul className="divide-y divide-border max-h-[480px] overflow-y-auto">
            {loading && <li className="p-8 text-center text-sm text-muted-foreground">Loading...</li>}
            {!loading && flagged.length === 0 && (
              <li className="p-8 text-center text-sm text-muted-foreground">
                No flagged transactions yet. Run the pipeline.
              </li>
            )}
            {!loading && flagged.map((t) => (
              <li key={t.tx_id} className="p-4 flex items-center gap-3 hover:bg-secondary/30">
                <div className={cn("size-10 rounded-md grid place-items-center text-sm font-semibold",
                  t.score > 85 ? "bg-destructive/15 text-destructive"
                  : t.score > 70 ? "bg-warning/15 text-warning"
                  : "bg-primary/15 text-primary")}>
                  {Math.round(t.score)}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs">{t.tx_id}</span>
                    <span className="text-xs text-muted-foreground">· {t.account_id}</span>
                  </div>
                  <div className="text-xs text-muted-foreground truncate">{t.reason}</div>
                </div>
                <div className="text-right">
                  <div className="font-mono text-sm">${t.amount.toLocaleString()}</div>
                  <div className="text-[11px] text-muted-foreground">{t.tx_type}</div>
                </div>
              </li>
            ))}
          </ul>
        </div>

        <div className="rounded-xl border border-border bg-card p-5">
          <h2 className="font-semibold">Anomaly Score Distribution</h2>
          <p className="text-xs text-muted-foreground mb-4">Amount bucket vs. transaction hour</p>
          <div className="h-[440px]">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart>
                <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" />
                <XAxis type="number" dataKey="x" name="Amount mod" stroke="var(--muted-foreground)" fontSize={12} />
                <YAxis type="number" dataKey="y" name="Hour" stroke="var(--muted-foreground)" fontSize={12} />
                <ZAxis type="number" dataKey="z" range={[40, 200]} />
                <Tooltip cursor={{ strokeDasharray: "3 3" }}
                  contentStyle={{ background: "var(--popover)", border: "1px solid var(--border)", borderRadius: 8 }} />
                <Scatter data={scatter} fill={mode === "rules" ? "var(--primary)" : "var(--warning)"} fillOpacity={0.7} />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card p-5 mt-4">
        <div className="mb-4">
          <h2 className="font-semibold">Risk Summary</h2>
          <p className="text-xs text-muted-foreground">
            {total.toLocaleString()} flagged events · {mode === "ml" ? "ML model" : "rule engine"}
          </p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-center">
          <div className="md:col-span-1 h-56">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={donut} dataKey="value" innerRadius={55} outerRadius={85} paddingAngle={3} stroke="none">
                  {donut.map((d) => <Cell key={d.name} fill={d.color} />)}
                </Pie>
                <Tooltip contentStyle={{ background: "var(--popover)", border: "1px solid var(--border)", borderRadius: 8 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="md:col-span-2 grid grid-cols-3 gap-3">
            {donut.map((d) => (
              <div key={d.name} className="rounded-lg border border-border bg-secondary/30 p-4">
                <div className="flex items-center gap-2">
                  <span className="size-2.5 rounded-full" style={{ background: d.color }} />
                  <span className="text-xs text-muted-foreground">{d.name} risk</span>
                </div>
                <div className="mt-2 text-2xl font-semibold">{d.value.toLocaleString()}</div>
                <div className="text-[11px] text-muted-foreground">
                  {total > 0 ? ((d.value / total) * 100).toFixed(1) : "0.0"}% of total
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

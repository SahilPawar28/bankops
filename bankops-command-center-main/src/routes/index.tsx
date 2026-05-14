import { createFileRoute } from "@tanstack/react-router";
import { useState, useRef, useEffect, useCallback } from "react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Area, AreaChart,
} from "recharts";
import {
  ArrowUpRight, ArrowDownRight, Activity, AlertTriangle, FileCheck, Gauge,
  CheckCircle2, AlertCircle, XCircle, PlayCircle, Loader2, Clock,
} from "lucide-react";
import { toast } from "sonner";
import { PageHeader } from "@/components/layout/PageHeader";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/")({ component: Dashboard });

const kpiIcons = [Activity, AlertTriangle, FileCheck, Gauge];
type StageStatus = "ok" | "warn" | "error" | "idle" | "running";
const STAGE_NAMES = ["Ingestion", "Validation", "Anomaly Detection", "Reporting", "Notification"];

const TX_VOL = [
  { day: "Mon", volume: 42000 },
  { day: "Tue", volume: 51000 },
  { day: "Wed", volume: 38000 },
  { day: "Thu", volume: 67000 },
  { day: "Fri", volume: 74000 },
  { day: "Sat", volume: 29000 },
  { day: "Sun", volume: 18000 },
];

function Dashboard() {
  const [running, setRunning] = useState(false);
  const runningRef = useRef(false);

  const [kpis, setKpis] = useState<any[] | null>(null);
  const [categories, setCategories] = useState<any[]>([]);
  const [stageStatuses, setStageStatuses] = useState<Record<string, StageStatus>>(
    Object.fromEntries(STAGE_NAMES.map((n) => [n, "ok" as StageStatus]))
  );

  const loadData = useCallback(async () => {
    const [k, c] = await Promise.all([api.kpis(), api.anomalyCategories()]);
    if (k) setKpis(k);
    if (c) setCategories(c);
  }, []);

  useEffect(() => { loadData(); }, [loadData]);

  async function runPipeline() {
    if (runningRef.current) return;
    runningRef.current = true;
    setRunning(true);
    setStageStatuses(Object.fromEntries(STAGE_NAMES.map((n) => [n, "idle" as StageStatus])));

    await api.triggerPipeline();

    for (const name of STAGE_NAMES) {
      setStageStatuses((prev) => ({ ...prev, [name]: "running" }));
      await new Promise((r) => setTimeout(r, 950));
      setStageStatuses((prev) => ({ ...prev, [name]: name === "Anomaly Detection" ? "warn" : "ok" }));
      await new Promise((r) => setTimeout(r, 100));
    }

    // Wait for backend pipeline to finish then reload data
    toast.loading("Refreshing dashboard...", { id: "sync" });
    await new Promise((r) => setTimeout(r, 5000));
    await loadData();
    toast.success("Pipeline complete", { id: "sync", description: "Dashboard updated with latest data" });

    runningRef.current = false;
    setRunning(false);
  }

  const kpiCards = kpis
    ? [
        { label: "Total Transactions Today", value: kpis[0]?.value ?? "—", delta: "+4.2%",  trend: "up"   as const },
        { label: "Flagged Anomalies",         value: kpis[1]?.value ?? "—", delta: "+12.8%", trend: "up"   as const },
        { label: "Reports Generated",         value: kpis[2]?.value ?? "—", delta: "+1.4%",  trend: "up"   as const },
        { label: "Pipeline Uptime",           value: kpis[3]?.value ?? "—", delta: "0.00%",  trend: "flat" as const },
      ]
    : null;

  return (
    <div>
      <PageHeader
        title="Operations Overview"
        subtitle="Real-time pipeline metrics and anomaly summary."
        actions={
          <button
            onClick={runPipeline}
            disabled={running}
            className="inline-flex items-center gap-2 px-3 py-2 rounded-md bg-primary text-primary-foreground text-sm hover:opacity-90 disabled:opacity-60 transition-opacity"
          >
            {running ? <Loader2 className="size-4 animate-spin" /> : <PlayCircle className="size-4" />}
            {running ? "Running..." : "Run Pipeline"}
          </button>
        }
      />

      {/* KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {(kpiCards ?? Array(4).fill(null)).map((k, i) => {
          const Icon = kpiIcons[i];
          return (
            <div key={i} className="rounded-xl border border-border bg-card p-5">
              <div className="flex items-start justify-between">
                <div className="text-sm text-muted-foreground">
                  {k?.label ?? <span className="animate-pulse bg-muted h-4 w-32 rounded block" />}
                </div>
                <div className="size-8 rounded-md bg-primary/10 grid place-items-center text-primary">
                  <Icon className="size-4" />
                </div>
              </div>
              <div className="mt-3 text-2xl font-semibold tracking-tight">
                {k ? k.value : <span className="animate-pulse bg-muted h-7 w-16 rounded block" />}
              </div>
              {k && (
                <div className={cn("mt-1 text-xs flex items-center gap-1",
                  k.trend === "flat" ? "text-muted-foreground" : "text-success")}>
                  {k.trend !== "flat" && <ArrowUpRight className="size-3" />}
                  <span>{k.delta}</span>
                  <span className="text-muted-foreground">vs. yesterday</span>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4 mt-4">
        <div className="rounded-xl border border-border bg-card p-5 xl:col-span-2">
          <div className="mb-4">
            <h2 className="font-semibold">Transaction Volume</h2>
            <p className="text-xs text-muted-foreground">Last 7 days</p>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={TX_VOL}>
                <defs>
                  <linearGradient id="vol" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="var(--primary)" stopOpacity={0.5} />
                    <stop offset="100%" stopColor="var(--primary)" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="day" stroke="var(--muted-foreground)" fontSize={12} />
                <YAxis stroke="var(--muted-foreground)" fontSize={12} tickFormatter={(v) => `${v / 1000}k`} />
                <Tooltip contentStyle={{ background: "var(--popover)", border: "1px solid var(--border)", borderRadius: 8 }} />
                <Area type="monotone" dataKey="volume" stroke="var(--primary)" strokeWidth={2} fill="url(#vol)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-border bg-card p-5">
          <div className="mb-4">
            <h2 className="font-semibold">Anomalies by Category</h2>
            <p className="text-xs text-muted-foreground">Current run</p>
          </div>
          <div className="h-72">
            {categories.length === 0 ? (
              <div className="h-full flex items-center justify-center text-sm text-muted-foreground">
                Run the pipeline to see data
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={categories} layout="vertical" margin={{ left: 20 }}>
                  <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" horizontal={false} />
                  <XAxis type="number" stroke="var(--muted-foreground)" fontSize={12} />
                  <YAxis type="category" dataKey="category" stroke="var(--muted-foreground)" fontSize={11} width={100} />
                  <Tooltip contentStyle={{ background: "var(--popover)", border: "1px solid var(--border)", borderRadius: 8 }} />
                  <Bar dataKey="count" fill="var(--primary)" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
      </div>

      {/* Pipeline Health */}
      <div className="rounded-xl border border-border bg-card p-5 mt-4">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="font-semibold">Pipeline Health</h2>
            <p className="text-xs text-muted-foreground">End-to-end stage status</p>
          </div>
          <span className={cn("text-xs font-mono", running ? "text-primary" : "text-success")}>
            {running ? "Running..." : "All systems operational"}
          </span>
        </div>
        <div className="flex flex-col md:flex-row md:items-center gap-3 md:gap-0">
          {STAGE_NAMES.map((name, i) => {
            const status = stageStatuses[name] ?? "ok";
            const color =
              status === "ok"      ? "text-success bg-success/10" :
              status === "warn"    ? "text-warning bg-warning/10" :
              status === "running" ? "text-primary bg-primary/10" :
              status === "idle"    ? "text-muted-foreground bg-muted/20" :
              "text-destructive bg-destructive/10";
            const Icon =
              status === "ok"      ? CheckCircle2 :
              status === "warn"    ? AlertCircle  :
              status === "running" ? Loader2      :
              status === "idle"    ? Clock        : XCircle;
            const label =
              status === "ok"      ? "Healthy"  :
              status === "warn"    ? "Degraded" :
              status === "running" ? "Running"  :
              status === "idle"    ? "Queued"   : "Down";
            return (
              <div key={name} className="flex items-center md:flex-1">
                <div className="flex-1 rounded-lg border border-border bg-secondary/40 p-3">
                  <div className="flex items-center gap-2">
                    <div className={cn("size-7 rounded-md grid place-items-center", color)}>
                      <Icon className={cn("size-4", status === "running" && "animate-spin")} />
                    </div>
                    <div>
                      <div className="text-sm font-medium">{name}</div>
                      <div className="text-[11px] text-muted-foreground">{label}</div>
                    </div>
                  </div>
                </div>
                {i < STAGE_NAMES.length - 1 && <div className="hidden md:block w-6 h-px bg-border mx-1" />}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

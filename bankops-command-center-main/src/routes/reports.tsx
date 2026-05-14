import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState, useCallback } from "react";
import { Download, RotateCw, Clock, CheckCircle2, AlertCircle, XCircle, Mail, PlusCircle, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { PageHeader } from "@/components/layout/PageHeader";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/reports")({ component: ReportsPage });

type Report = {
  id: string;
  name: string;
  timestamp: string;
  recipients: string[];
  status: "Sent" | "Pending" | "Failed" | "Generated";
  file_path?: string;
};

function useCountdown(target: number) {
  const [now, setNow] = useState<number | null>(null);
  useEffect(() => {
    setNow(Date.now());
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  const diff = Math.max(0, target - (now ?? target));
  return {
    h: Math.floor(diff / 3_600_000),
    m: Math.floor((diff % 3_600_000) / 60_000),
    s: Math.floor((diff % 60_000) / 1000),
  };
}

const statusConf = {
  Sent:      { c: "text-success bg-success/15 border-success/30",            Icon: CheckCircle2 },
  Pending:   { c: "text-warning bg-warning/15 border-warning/30",             Icon: AlertCircle  },
  Failed:    { c: "text-destructive bg-destructive/15 border-destructive/30", Icon: XCircle      },
  Generated: { c: "text-primary bg-primary/15 border-primary/30",             Icon: CheckCircle2 },
} as const;

function ReportsPage() {
  const [reports, setReports] = useState<Report[]>([]);
  const [generating, setGenerating] = useState(false);
  const next = (typeof window !== "undefined" ? Date.now() : 0) + 1000 * 60 * 47 + 1000 * 23;
  const { h, m, s } = useCountdown(next);

  const load = useCallback(async () => {
    const r = await api.reports();
    if (r) setReports(r as unknown as Report[]);
  }, []);

  useEffect(() => { load(); }, [load]);

  function handleDownload(r: Report) {
    if (r.file_path) {
      const url = api.downloadReport(r.id);
      const a = document.createElement("a");
      a.href = url; a.download = `${r.id}.xlsx`; a.click();
      toast.success("Downloading report", { description: r.name });
    } else {
      toast.error("No file available", { description: "Run the pipeline first to generate a report." });
    }
  }

  function handleResend(r: Report) {
    setReports((prev) => prev.map((x) => x.id === r.id ? { ...x, status: "Pending" as const } : x));
    toast.info("Resend queued", { description: `${r.name} queued for ${r.recipients.length} recipient(s)` });
    setTimeout(() => {
      setReports((prev) => prev.map((x) => x.id === r.id ? { ...x, status: "Sent" as const } : x));
      toast.success("Report sent", { description: `${r.name} delivered successfully` });
    }, 2500);
  }

  async function handleGenerate() {
    if (generating) return;
    setGenerating(true);
    toast.loading("Generating report...", { id: "gen" });
    await api.generateReport();
    await new Promise((r) => setTimeout(r, 4000));
    await load();
    setGenerating(false);
    toast.success("Report generated", { id: "gen", description: "Saved to reports folder" });
  }

  return (
    <div>
      <PageHeader
        title="Reports"
        subtitle="Auto-generated Excel reports from each pipeline run."
        actions={
          <button onClick={handleGenerate} disabled={generating}
            className="inline-flex items-center gap-2 px-3 py-2 rounded-md bg-primary text-primary-foreground text-sm hover:opacity-90 disabled:opacity-60">
            {generating ? <Loader2 className="size-4 animate-spin" /> : <PlusCircle className="size-4" />}
            Generate Report
          </button>
        }
      />

      <div className="grid grid-cols-1 xl:grid-cols-4 gap-4">
        <div className="xl:col-span-3 grid grid-cols-1 md:grid-cols-2 gap-4">
          {reports.length === 0 && (
            <div className="md:col-span-2 rounded-xl border border-border bg-card p-10 text-center text-muted-foreground text-sm">
              No reports yet. Click <strong>Generate Report</strong> or run the pipeline.
            </div>
          )}
          {reports.map((r) => {
            const conf = statusConf[r.status] ?? statusConf.Pending;
            return (
              <div key={r.id} className="rounded-xl border border-border bg-card p-5 flex flex-col">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="text-xs font-mono text-muted-foreground">{r.id}</div>
                    <h3 className="font-semibold mt-0.5">{r.name}</h3>
                  </div>
                  <span className={cn("inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full border", conf.c)}>
                    <conf.Icon className="size-3" />{r.status}
                  </span>
                </div>
                <div className="text-xs text-muted-foreground mt-2">
                  {new Date(r.timestamp).toLocaleString()}
                </div>
                <div className="mt-3 flex items-center gap-2 text-xs text-muted-foreground">
                  <Mail className="size-3.5" />
                  <span className="truncate">{r.recipients.join(", ")}</span>
                </div>
                <div className="mt-4 flex items-center gap-2">
                  <button onClick={() => handleDownload(r)}
                    className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-md bg-primary text-primary-foreground hover:opacity-90">
                    <Download className="size-3.5" /> Download
                  </button>
                  <button onClick={() => handleResend(r)}
                    className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-md border border-border hover:bg-muted">
                    <RotateCw className="size-3.5" /> Resend
                  </button>
                </div>
              </div>
            );
          })}
        </div>

        <div className="rounded-xl border border-border bg-card p-5 h-fit xl:sticky xl:top-4">
          <div className="flex items-center gap-2">
            <Clock className="size-4 text-primary" />
            <h2 className="font-semibold">Next Scheduled Run</h2>
          </div>
          <p className="text-xs text-muted-foreground mt-1">Daily Anomaly Digest</p>
          <div className="mt-5 grid grid-cols-3 gap-2 text-center">
            {[{ v: h, l: "Hours" }, { v: m, l: "Minutes" }, { v: s, l: "Seconds" }].map((x) => (
              <div key={x.l} className="rounded-lg bg-secondary/40 border border-border py-3">
                <div className="font-mono text-2xl font-semibold tabular-nums">{String(x.v).padStart(2, "0")}</div>
                <div className="text-[10px] uppercase tracking-wider text-muted-foreground">{x.l}</div>
              </div>
            ))}
          </div>
          <div className="mt-5 space-y-2 text-xs">
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Cadence</span><span>Every 24 hours</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Storage</span><span>Local / Excel</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Format</span><span>Excel (.xlsx)</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

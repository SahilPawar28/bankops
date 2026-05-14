import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useMemo, useState, useCallback } from "react";
import { Search, ChevronLeft, ChevronRight, ArrowUpDown, Download, RefreshCw } from "lucide-react";
import { toast } from "sonner";
import { PageHeader } from "@/components/layout/PageHeader";
import { cn } from "@/lib/utils";

type Tx = {
  id: string;
  timestamp: string;
  account_id: string;
  amount: number;
  tx_type: string;
  description: string;
  status: "Normal" | "Flagged" | "Review";
  severity: "Low" | "Medium" | "High";
};

export const Route = createFileRoute("/transactions")({ component: TransactionsPage });

function StatusBadge({ status }: { status: Tx["status"] }) {
  const map = {
    Normal:  "bg-success/15 text-success border-success/30",
    Flagged: "bg-destructive/15 text-destructive border-destructive/30",
    Review:  "bg-warning/15 text-warning border-warning/30",
  } as const;
  return (
    <span className={cn("inline-flex items-center px-2 py-0.5 rounded-full text-xs border", map[status])}>
      {status}
    </span>
  );
}

function SeverityBadge({ s }: { s: Tx["severity"] }) {
  const map = { Low: "text-muted-foreground", Medium: "text-warning", High: "text-destructive" };
  return <span className={cn("text-xs font-medium", map[s])}>{s}</span>;
}

function exportCSV(rows: Tx[]) {
  const headers = ["Transaction ID", "Date", "Account", "Amount", "Type", "Status", "Severity"];
  const lines = rows.map((t) =>
    [t.id, new Date(t.timestamp).toLocaleString(), t.account_id, t.amount.toFixed(2), t.tx_type, t.status, t.severity]
      .map((v) => `"${v}"`).join(",")
  );
  const blob = new Blob([[headers.join(","), ...lines].join("\n")], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a"); a.href = url; a.download = "bankops-transactions.csv"; a.click();
  URL.revokeObjectURL(url);
}

const PAGE = 10;

function TransactionsPage() {
  const [q, setQ]           = useState("");
  const [status, setStatus] = useState<"all" | Tx["status"]>("all");
  const [minAmt, setMinAmt] = useState("");
  const [page, setPage]     = useState(1);
  const [sortDesc, setSortDesc] = useState(true);

  const [allTx, setAllTx]   = useState<Tx[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError]   = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(false);
    // Retry up to 5 times with 2s delay (backend may still be starting up)
    for (let attempt = 0; attempt < 5; attempt++) {
      try {
        const res = await fetch(
          "http://localhost:8000/api/transactions?page=1&limit=500&status=all&sort_desc=true",
          { signal: AbortSignal.timeout(8000) }
        );
        if (!res.ok) throw new Error();
        const json = await res.json();
        setAllTx(json.data ?? []);
        setError(false);
        setLoading(false);
        return;
      } catch {
        if (attempt < 4) {
          await new Promise((r) => setTimeout(r, 2000));
        }
      }
    }
    setError(true);
    setLoading(false);
  }, []);

  useEffect(() => { load(); }, [load]);

  const filtered = useMemo(() => {
    let r = allTx.filter((t) => {
      if (status !== "all" && t.status !== status) return false;
      if (minAmt && t.amount < Number(minAmt)) return false;
      if (q && !`${t.id} ${t.account_id} ${t.tx_type}`.toLowerCase().includes(q.toLowerCase())) return false;
      return true;
    });
    r = [...r].sort((a, b) => sortDesc ? b.amount - a.amount : a.amount - b.amount);
    return r;
  }, [allTx, q, status, minAmt, sortDesc]);

  const pages = Math.max(1, Math.ceil(filtered.length / PAGE));
  const slice = filtered.slice((page - 1) * PAGE, page * PAGE);

  return (
    <div>
      <PageHeader
        title="Transactions"
        subtitle="Live transaction feed from the pipeline database."
        actions={
          <div className="flex items-center gap-2">
            <button
              onClick={load}
              disabled={loading}
              className="inline-flex items-center gap-2 px-3 py-2 rounded-md border border-border bg-card text-sm hover:bg-muted disabled:opacity-60"
            >
              <RefreshCw className={cn("size-4", loading && "animate-spin")} /> Refresh
            </button>
            <button
              onClick={() => {
                exportCSV(filtered);
                toast.success("CSV exported", { description: `${filtered.length} transactions downloaded` });
              }}
              className="inline-flex items-center gap-2 px-3 py-2 rounded-md border border-border bg-card text-sm hover:bg-muted"
            >
              <Download className="size-4" /> Export CSV
            </button>
          </div>
        }
      />

      <div className="rounded-xl border border-border bg-card">
        <div className="p-4 flex flex-col lg:flex-row gap-3 border-b border-border">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 size-4 text-muted-foreground" />
            <input
              value={q}
              onChange={(e) => { setQ(e.target.value); setPage(1); }}
              placeholder="Search by ID, account, or type…"
              className="w-full pl-9 pr-3 py-2 rounded-md bg-input border border-border text-sm outline-none focus:border-primary"
            />
          </div>
          <select
            value={status}
            onChange={(e) => { setStatus(e.target.value as typeof status); setPage(1); }}
            className="px-3 py-2 rounded-md bg-input border border-border text-sm outline-none"
          >
            <option value="all">All statuses</option>
            <option value="Normal">Normal</option>
            <option value="Flagged">Flagged</option>
            <option value="Review">Review</option>
          </select>
          <input
            type="number" value={minAmt}
            onChange={(e) => { setMinAmt(e.target.value); setPage(1); }}
            placeholder="Min amount"
            className="px-3 py-2 rounded-md bg-input border border-border text-sm outline-none w-full lg:w-40"
          />
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-xs uppercase tracking-wider text-muted-foreground bg-secondary/40">
              <tr>
                <th className="text-left px-4 py-3">Transaction ID</th>
                <th className="text-left px-4 py-3">Date</th>
                <th className="text-left px-4 py-3">Account</th>
                <th className="text-right px-4 py-3">
                  <button onClick={() => setSortDesc((v) => !v)} className="inline-flex items-center gap-1 hover:text-foreground">
                    Amount <ArrowUpDown className="size-3" />
                  </button>
                </th>
                <th className="text-left px-4 py-3">Type</th>
                <th className="text-left px-4 py-3">Status</th>
                <th className="text-left px-4 py-3">Severity</th>
              </tr>
            </thead>
            <tbody>
              {loading && (
                <tr><td colSpan={7} className="px-4 py-12 text-center text-muted-foreground text-xs">Loading transactions...</td></tr>
              )}
              {!loading && error && (
                <tr><td colSpan={7} className="px-4 py-12 text-center text-destructive text-sm">
                  Could not reach backend. Is it running on port 8000?
                </td></tr>
              )}
              {!loading && !error && allTx.length === 0 && (
                <tr><td colSpan={7} className="px-4 py-12 text-center text-muted-foreground">No transactions yet. Run the pipeline to ingest data.</td></tr>
              )}
              {!loading && !error && slice.map((t) => (
                <tr key={t.id} className="border-t border-border hover:bg-secondary/30">
                  <td className="px-4 py-3 font-mono text-xs">{t.id}</td>
                  <td className="px-4 py-3 text-muted-foreground">{new Date(t.timestamp).toLocaleString()}</td>
                  <td className="px-4 py-3">{t.account_id}</td>
                  <td className="px-4 py-3 text-right font-mono">${t.amount.toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
                  <td className="px-4 py-3">{t.tx_type}</td>
                  <td className="px-4 py-3"><StatusBadge status={t.status} /></td>
                  <td className="px-4 py-3"><SeverityBadge s={t.severity} /></td>
                </tr>
              ))}
              {!loading && !error && allTx.length > 0 && slice.length === 0 && (
                <tr><td colSpan={7} className="px-4 py-12 text-center text-muted-foreground">No transactions match your filters.</td></tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="p-4 flex items-center justify-between border-t border-border text-sm">
          <div className="text-muted-foreground">{filtered.length} results</div>
          <div className="flex items-center gap-2">
            <button onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page === 1}
              className="p-1.5 rounded-md border border-border hover:bg-muted disabled:opacity-50">
              <ChevronLeft className="size-4" />
            </button>
            <span className="text-muted-foreground">Page {page} of {pages}</span>
            <button onClick={() => setPage((p) => Math.min(pages, p + 1))} disabled={page === pages}
              className="p-1.5 rounded-md border border-border hover:bg-muted disabled:opacity-50">
              <ChevronRight className="size-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

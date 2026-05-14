/**
 * After the Python pipeline runs, fetch results from the API
 * and write a small, curated set to Firestore.
 *
 * We deliberately skip syncing the full transactions collection —
 * the Transactions page reads directly from the API instead.
 * This keeps total Firestore writes under ~40 docs per sync.
 */
import { db } from "./firebase";
import { doc, setDoc, writeBatch, collection } from "firebase/firestore";

const BASE = "http://localhost:8000";

async function get<T>(path: string): Promise<T | null> {
  try {
    const res = await fetch(`${BASE}${path}`, { signal: AbortSignal.timeout(10000) });
    if (!res.ok) return null;
    return res.json();
  } catch {
    return null;
  }
}

export async function syncToFirestore(): Promise<void> {
  console.log("[sync] Starting fast Firestore sync...");

  // 1 — KPIs (1 doc)
  const kpis = await get<any[]>("/api/kpis");
  if (kpis) {
    await setDoc(doc(db, "kpis", "current"), {
      total_transactions: parseInt(kpis[0]?.value?.replace(/,/g, "") ?? "0"),
      flagged_anomalies:  parseInt(kpis[1]?.value?.replace(/,/g, "") ?? "0"),
      reports_generated:  parseInt(kpis[2]?.value ?? "0"),
      last_run_status:    "ok",
    });
    console.log("[sync] KPIs written");
  }

  // 2 — Anomaly categories (≤ 8 docs, one batch)
  const cats = await get<{ category: string; count: number }[]>("/api/anomaly-categories");
  if (cats?.length) {
    const batch = writeBatch(db);
    for (const c of cats.slice(0, 8)) {
      batch.set(doc(collection(db, "anomaly_categories"), c.category), c);
    }
    await batch.commit();
    console.log("[sync] Anomaly categories written");
  }

  // 3 — Pipeline health (1 doc)
  const health = await get<{ name: string; status: string }[]>("/api/pipeline-health");
  if (health?.length) {
    await setDoc(
      doc(db, "pipeline_health", "current"),
      Object.fromEntries(health.map((s) => [s.name, s.status]))
    );
    console.log("[sync] Pipeline health written");
  }

  // 4 — Top 24 flagged transactions, both methods combined (1 batch, ≤ 24 docs)
  const rulesRes = await get<{ flagged: any[] }>("/api/anomalies?method=rules");
  const mlRes    = await get<{ flagged: any[] }>("/api/anomalies?method=ml");

  const allFlagged = [
    ...(rulesRes?.flagged ?? []),
    ...(mlRes?.flagged    ?? []),
  ]
    .sort((a, b) => (b.score ?? 0) - (a.score ?? 0))
    .slice(0, 24);

  if (allFlagged.length) {
    const batch = writeBatch(db);
    const seen = new Set<string>();
    for (const f of allFlagged) {
      const docId = `${f.tx_id ?? f.id}-${f.detection_method ?? "r"}`;
      if (seen.has(docId)) continue;
      seen.add(docId);
      batch.set(doc(collection(db, "flagged_transactions"), docId), {
        id:               docId,
        tx_id:            String(f.tx_id ?? f.id),
        timestamp:        String(f.timestamp ?? ""),
        account_id:       String(f.account_id ?? ""),
        amount:           Number(f.amount ?? 0),
        tx_type:          String(f.tx_type ?? ""),
        score:            Number(f.score ?? 0),
        reason:           String(f.reason ?? ""),
        severity:         String(f.severity ?? "Low"),
        detection_method: String(f.detection_method ?? "rules"),
      });
    }
    await batch.commit();
    console.log(`[sync] ${seen.size} top flagged transactions written`);
  }

  // 5 — Reports (≤ 5 docs, one batch)
  const reports = await get<any[]>("/api/reports");
  if (reports?.length) {
    const batch = writeBatch(db);
    for (const r of reports.slice(0, 5)) {
      batch.set(doc(collection(db, "reports"), r.id), {
        id:           r.id,
        name:         r.name,
        generated_at: r.timestamp ?? r.generated_at ?? new Date().toISOString(),
        recipients:   Array.isArray(r.recipients) ? r.recipients : [],
        status:       r.status ?? "Generated",
        storage_url:  r.storage_url ?? "",
        file_path:    r.file_path ?? "",
      });
    }
    await batch.commit();
    console.log("[sync] Reports written");
  }

  console.log("[sync] Firestore sync complete — ~35 docs total");
}

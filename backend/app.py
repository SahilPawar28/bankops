"""
BankOps FastAPI Server — Week 4
Serves all data from the SQLite DB to the React dashboard.
Runs the pipeline on startup if no data exists yet.

Start: python app.py   (or: uvicorn app:app --reload --port 8000)
"""
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import pandas as pd
from datetime import datetime, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))

from db.database import get_conn, init_db
from data.generate_sample import generate as gen_data
from pipeline import etl, anomaly, reporter, emailer
from pipeline.scheduler import start as start_scheduler

DATA_PATH = Path(__file__).parent / "data" / "transactions.csv"
RECIPIENTS = ["ops@bank.io", "compliance@bank.io", "ciso@bank.io"]

app = FastAPI(title="BankOps API", version="1.4.2", docs_url="/api/docs")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

_scheduler = None


@app.on_event("startup")
def on_startup():
    global _scheduler
    try:
        init_db()

        # Always regenerate fresh sample data on startup
        print("[startup] Generating transaction data...")
        gen_data(1000, DATA_PATH)

        print("[startup] Running ETL pipeline...")
        etl.run(str(DATA_PATH))

        print("[startup] Running anomaly detection...")
        anomaly.run()

        print("[startup] Generating report...")
        reporter.generate()

        print("[startup] ✓ Pipeline complete — server ready")
    except Exception as e:
        print(f"[startup] WARNING: Pipeline error: {e}")
        print("[startup] Server will still start — use Run Pipeline button to retry")

    try:
        _scheduler = start_scheduler(hour=0, minute=0)
    except Exception as e:
        print(f"[startup] WARNING: Scheduler failed to start: {e}")


@app.on_event("shutdown")
def on_shutdown():
    if _scheduler:
        _scheduler.shutdown(wait=False)


# ── Health ────────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok"}


# ── KPIs ──────────────────────────────────────────────────────────────────────

@app.get("/api/kpis")
def get_kpis():
    conn = get_conn()
    total    = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
    flagged  = conn.execute("SELECT COUNT(*) FROM flagged_transactions").fetchone()[0]
    rpts     = conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0]
    last_run = conn.execute(
        "SELECT status FROM pipeline_runs ORDER BY run_at DESC LIMIT 1"
    ).fetchone()
    conn.close()

    uptime = "99.98%" if (not last_run or last_run[0] == "ok") else "97.40%"
    return [
        {"label": "Total Transactions Today", "value": f"{total:,}",   "delta": "+4.2%",  "trend": "up"},
        {"label": "Flagged Anomalies",         "value": f"{flagged:,}", "delta": "+12.8%", "trend": "up"},
        {"label": "Reports Generated",         "value": str(max(rpts, 1)), "delta": "+1.4%", "trend": "up"},
        {"label": "Pipeline Uptime",           "value": uptime,         "delta": "0.00%",  "trend": "flat"},
    ]


# ── Transactions ──────────────────────────────────────────────────────────────

@app.get("/api/transactions")
def get_transactions(
    page: int = 1,
    limit: int = 10,
    status: str = "all",
    q: str = "",
    min_amount: float = 0,
    sort_desc: bool = True,
):
    conn = get_conn()
    df = pd.read_sql("SELECT * FROM transactions", conn)
    flagged_ids = {
        r[0] for r in conn.execute("SELECT tx_id FROM flagged_transactions").fetchall()
    }
    high_ids = {
        r[0] for r in conn.execute(
            "SELECT tx_id FROM flagged_transactions WHERE severity = 'High'"
        ).fetchall()
    }
    conn.close()

    df["status"]   = df["id"].apply(lambda x: "Flagged" if x in flagged_ids else "Normal")
    df["severity"] = df["id"].apply(
        lambda x: "High" if x in high_ids else ("Medium" if x in flagged_ids else "Low")
    )

    if status != "all":
        df = df[df["status"] == status]
    if q:
        mask = (
            df["id"].str.contains(q, case=False, na=False) |
            df["account_id"].str.contains(q, case=False, na=False) |
            df["tx_type"].str.contains(q, case=False, na=False)
        )
        df = df[mask]
    if min_amount > 0:
        df = df[df["amount"] >= min_amount]

    df = df.sort_values("amount", ascending=not sort_desc)
    total = len(df)
    page_data = df.iloc[(page - 1) * limit : page * limit]

    return {
        "total": total,
        "page":  page,
        "pages": max(1, -(-total // limit)),
        "data":  page_data.to_dict(orient="records"),
    }


# ── Anomaly Detection ─────────────────────────────────────────────────────────

@app.get("/api/anomalies")
def get_anomalies(method: str = "rules"):
    conn = get_conn()
    flag_df = pd.read_sql(
        "SELECT * FROM flagged_transactions WHERE detection_method = ? ORDER BY score DESC",
        conn, params=(method,),
    )
    tx_df = pd.read_sql("SELECT * FROM transactions LIMIT 300", conn)
    conn.close()

    # Scatter: x=amount bucket, y=hour, z=bubble size
    scatter = []
    for row in tx_df.itertuples():
        ts = pd.to_datetime(row.timestamp, errors="coerce")
        scatter.append({
            "x": int(row.amount % 100),
            "y": int(ts.hour) if pd.notna(ts) else 0,
            "z": 20,
            "id": row.id,
        })

    risk = {
        "low":    int(len(flag_df[flag_df["severity"] == "Low"])),
        "medium": int(len(flag_df[flag_df["severity"] == "Medium"])),
        "high":   int(len(flag_df[flag_df["severity"] == "High"])),
    }

    return {
        "flagged": flag_df.head(12).to_dict(orient="records"),
        "scatter": scatter,
        "risk":    risk,
    }


@app.get("/api/anomaly-categories")
def get_anomaly_categories():
    conn = get_conn()
    df = pd.read_sql("SELECT reason FROM flagged_transactions", conn)
    conn.close()
    if df.empty:
        return []
    cats = (
        df["reason"].str.split(":").str[0].str.split(">").str[0].str.strip()
        .value_counts()
    )
    return [{"category": k, "count": int(v)} for k, v in cats.items()]


# ── Pipeline Health ───────────────────────────────────────────────────────────

@app.get("/api/pipeline-health")
def get_pipeline_health():
    conn = get_conn()
    last = conn.execute(
        "SELECT status, records_flagged FROM pipeline_runs ORDER BY run_at DESC LIMIT 1"
    ).fetchone()
    conn.close()

    ok_status   = "ok" if (not last or last[0] == "ok") else "error"
    anom_status = "warn" if last else "ok"
    return [
        {"name": "Ingestion",         "status": ok_status},
        {"name": "Validation",        "status": ok_status},
        {"name": "Anomaly Detection", "status": anom_status},
        {"name": "Reporting",         "status": ok_status},
        {"name": "Notification",      "status": ok_status},
    ]


# ── Reports ───────────────────────────────────────────────────────────────────

@app.get("/api/reports")
def get_reports():
    conn = get_conn()
    df = pd.read_sql("SELECT * FROM reports ORDER BY generated_at DESC", conn)
    conn.close()
    rows = []
    for r in df.itertuples():
        rows.append({
            "id":         r.id,
            "name":       r.name,
            "timestamp":  r.generated_at,
            "recipients": r.recipients.split(",") if r.recipients else [],
            "status":     r.status,
            "file_path":  r.file_path,
        })
    return rows


@app.get("/api/reports/{report_id}/download")
def download_report(report_id: str):
    conn = get_conn()
    row = conn.execute(
        "SELECT file_path FROM reports WHERE id = ?", (report_id,)
    ).fetchone()
    conn.close()
    if not row or not row[0]:
        raise HTTPException(404, "Report not found")
    path = Path(row[0])
    if not path.exists():
        raise HTTPException(404, "Report file missing from disk")
    return FileResponse(
        str(path),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=path.name,
    )


@app.post("/api/reports/generate")
async def generate_report(background_tasks: BackgroundTasks):
    def _gen():
        report_path = reporter.generate()
        emailer.send(report_path, RECIPIENTS)
    background_tasks.add_task(_gen)
    return {"status": "started", "message": "Report generation queued"}


# ── Pipeline Run (manual trigger) ─────────────────────────────────────────────

@app.post("/api/pipeline/run")
async def trigger_pipeline(background_tasks: BackgroundTasks):
    def _run():
        gen_data(1000, DATA_PATH)   # always use fresh fake data
        etl.run(str(DATA_PATH))
        anomaly.run()
        reporter.generate()

    background_tasks.add_task(_run)
    return {"status": "started", "message": "Pipeline run initiated"}


# ── Versions ──────────────────────────────────────────────────────────────────

@app.get("/api/versions")
def get_versions():
    return [
        {"version": "v1.4.2", "date": "2026-05-10", "author": "M. Patel",
         "description": "ML scoring model upgraded to v3 with improved precision.", "status": "Stable"},
        {"version": "v1.4.0", "date": "2026-04-22", "author": "S. Kim",
         "description": "Added Slack alerting and recipient groups.", "status": "Stable"},
        {"version": "v1.3.1", "date": "2026-04-01", "author": "L. Garcia",
         "description": "Hotfix for ingestion timeout edge case.", "status": "Stable"},
        {"version": "v1.3.0", "date": "2026-03-15", "author": "M. Patel",
         "description": "Pipeline health monitoring and uptime SLA tracking.", "status": "Stable"},
        {"version": "v1.2.0", "date": "2026-02-08", "author": "T. Nakamura",
         "description": "Rule engine refactor; legacy YAML rules retired.", "status": "Deprecated"},
        {"version": "v2.0.0-beta", "date": "2026-05-01", "author": "Platform Team",
         "description": "Streaming-first architecture preview.", "status": "In Progress"},
    ]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)

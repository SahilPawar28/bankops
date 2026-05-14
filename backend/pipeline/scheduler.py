"""
APScheduler — Week 3
Runs the full pipeline daily at midnight (configurable).
Also exposed as start() so app.py can launch it on startup.
"""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from db.database import init_db
from data.generate_sample import generate as gen_data
from pipeline import etl, anomaly, reporter, emailer

DATA_PATH  = Path(__file__).parent.parent / "data" / "transactions.csv"
RECIPIENTS = ["ops@bank.io", "compliance@bank.io", "ciso@bank.io"]


def run_full_pipeline() -> str:
    """Execute all pipeline stages end-to-end."""
    print("\n── BankOps Pipeline Run Started ──")

    init_db()

    if not DATA_PATH.exists():
        print("[scheduler] No CSV found — generating sample data...")
        gen_data(1000, DATA_PATH)

    print("[scheduler] Stage 1 — ETL")
    etl_result = etl.run(str(DATA_PATH))
    print(f"             ✓ {etl_result['records_ingested']} records loaded in {etl_result['duration_ms']}ms")

    print("[scheduler] Stage 2 — Anomaly Detection")
    anom_result = anomaly.run()
    print(f"             ✓ {anom_result['flagged']} anomalies flagged")

    print("[scheduler] Stage 3 — Report Generation")
    report_path = reporter.generate()
    print(f"             ✓ {report_path}")

    print("[scheduler] Stage 4 — Email Dispatch")
    email_result = emailer.send(report_path, RECIPIENTS)
    print(f"             ✓ {email_result['status']}")

    print("── Pipeline Run Complete ──\n")
    return report_path


def start(hour: int = 0, minute: int = 0) -> BackgroundScheduler:
    """Start the background scheduler. Call once at app startup."""
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(
        run_full_pipeline,
        CronTrigger(hour=hour, minute=minute),
        id="daily_pipeline",
        name="Daily BankOps Pipeline",
        replace_existing=True,
    )
    scheduler.start()
    print(f"[scheduler] Started — daily pipeline at {hour:02d}:{minute:02d} UTC")
    return scheduler


if __name__ == "__main__":
    # Run once immediately (for testing)
    run_full_pipeline()

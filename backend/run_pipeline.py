#!/usr/bin/env python
"""
CLI entry point — run the full BankOps pipeline once.

Usage:
    python run_pipeline.py              # full pipeline (ETL + anomaly + report)
    python run_pipeline.py --regen      # regenerate sample CSV before running
    python run_pipeline.py --method ml  # anomaly detection mode: rules | ml | both
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from db.database import init_db
from data.generate_sample import generate as gen_data
from pipeline import etl, anomaly, reporter, emailer

DATA_PATH  = Path(__file__).parent / "data" / "transactions.csv"
RECIPIENTS = ["ops@bank.io", "compliance@bank.io"]


def main():
    parser = argparse.ArgumentParser(description="BankOps Pipeline Runner")
    parser.add_argument("--regen",  action="store_true", help="Regenerate sample CSV")
    parser.add_argument("--method", default="both",
                        choices=["rules", "ml", "both"],
                        help="Anomaly detection method")
    args = parser.parse_args()

    print("=" * 50)
    print("  BankOps Automation Pipeline")
    print("=" * 50)

    print("\n[1/5] Initialising database...")
    init_db()
    print("      OK bankops.db ready")

    print("\n[2/5] Data ingestion...")
    if args.regen or not DATA_PATH.exists():
        print("      Generating 1,000 sample transactions...")
        gen_data(1000, DATA_PATH)
    else:
        print(f"      Using existing CSV: {DATA_PATH}")

    print("\n[3/5] ETL pipeline...")
    etl_result = etl.run(str(DATA_PATH))
    if etl_result["status"] == "error":
        print(f"      FAIL ETL failed: {etl_result['error']}")
        sys.exit(1)
    print(f"      OK {etl_result['records_ingested']:,} records loaded in {etl_result['duration_ms']}ms")

    print(f"\n[4/5] Anomaly detection (method={args.method})...")
    anom_result = anomaly.run(method=args.method)
    print(f"      OK {anom_result['flagged']:,} anomalies flagged")

    print("\n[5/5] Generating Excel report...")
    report_path = reporter.generate()
    print(f"      OK {report_path}")

    print("\n[opt] Sending email...")
    email_result = emailer.send(report_path, RECIPIENTS)
    if email_result["status"] == "skipped":
        print("      SKIP  Skipped (set SMTP_USER + SMTP_PASS env vars to enable)")
    elif email_result["status"] == "sent":
        print(f"      OK Sent to {email_result['recipients']}")
    else:
        print(f"      FAIL Failed: {email_result.get('error')}")

    print("\n" + "=" * 50)
    print("  Pipeline complete!")
    print("  Start the API server: python app.py")
    print("=" * 50 + "\n")


if __name__ == "__main__":
    main()

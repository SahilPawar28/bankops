"""
ETL Pipeline — Week 1
- Load transaction CSV
- Validate required columns, types, value ranges
- Clean: strip whitespace, drop nulls, coerce numeric
- Load into SQLite transactions table
- Log every run with timestamps, counts, errors
"""
import pandas as pd
from datetime import datetime, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from db.database import get_conn

VALID_TYPES = {"Wire", "ACH", "Card", "Internal", "FX"}
REQUIRED_COLS = {"id", "timestamp", "account_id", "amount", "tx_type"}


def _validate(df: pd.DataFrame) -> pd.DataFrame:
    missing = REQUIRED_COLS - set(df.columns)
    if missing:
        raise ValueError(f"CSV missing required columns: {missing}")

    before = len(df)
    df = df.dropna(subset=list(REQUIRED_COLS))

    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df = df[df["amount"].notna() & (df["amount"] > 0)]

    df["tx_type"] = df["tx_type"].str.strip()
    df = df[df["tx_type"].isin(VALID_TYPES)]

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df = df[df["timestamp"].notna()]
    df["timestamp"] = df["timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%S")

    df["id"] = df["id"].astype(str).str.strip()
    df["account_id"] = df["account_id"].astype(str).str.strip()
    df["description"] = df.get("description", pd.Series("", index=df.index)).fillna("").astype(str)

    dropped = before - len(df)
    if dropped:
        print(f"[etl] Dropped {dropped} invalid rows during validation")

    return df


def run(csv_path: str) -> dict:
    start = datetime.now(timezone.utc)
    log = {
        "status": "ok",
        "records_ingested": 0,
        "records_flagged": 0,
        "error": None,
        "duration_ms": 0,
    }

    try:
        print(f"[etl] Reading {csv_path}")
        df = pd.read_csv(csv_path)
        print(f"[etl] Loaded {len(df)} rows — validating...")

        df = _validate(df)
        df["ingested_at"] = datetime.now(timezone.utc).isoformat()

        conn = get_conn()
        df.to_sql("transactions", conn, if_exists="replace", index=False)
        conn.commit()
        conn.close()

        log["records_ingested"] = len(df)
        print(f"[etl] Loaded {len(df)} rows into SQLite")

    except Exception as exc:
        log["status"] = "error"
        log["error"] = str(exc)
        print(f"[etl] ERROR: {exc}")

    elapsed = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)
    log["duration_ms"] = elapsed

    # Persist run log
    conn = get_conn()
    conn.execute(
        """INSERT INTO pipeline_runs
           (run_at, status, records_ingested, records_flagged, duration_ms, error)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            start.isoformat(),
            log["status"],
            log["records_ingested"],
            log["records_flagged"],
            elapsed,
            log["error"],
        ),
    )
    conn.commit()
    conn.close()

    print(f"[etl] Done in {elapsed}ms — status={log['status']}")
    return log

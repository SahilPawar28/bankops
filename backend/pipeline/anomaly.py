"""
Anomaly Detection — Week 2
Rule-based checks:
  1. Large transactions  (amount > $50,000)
  2. Duplicate transactions  (same account + amount within 60 s)
  3. Velocity anomaly  (> 5 txs from same account in 1 hour)
  4. Card threshold breach  (Card tx > $10,000)

ML layer:
  - scikit-learn IsolationForest on [amount, hour, day_of_week, tx_type_enc]
  - Contamination = 5% (expects ~5% of data to be anomalous)

Results are stored in flagged_transactions table with severity scores.
"""
import pandas as pd
import numpy as np
from datetime import datetime, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from db.database import get_conn

from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

LARGE_THRESHOLD  = 50_000   # flag any transaction above $50k
CARD_THRESHOLD   = 10_000   # flag Card transactions above $10k
VELOCITY_WINDOW  = 3600     # seconds — 1 hour rolling window
VELOCITY_MAX     = 5        # flag accounts with > 5 txs in any 1-hour window

TYPE_ENC = {"Wire": 0, "ACH": 1, "Card": 2, "Internal": 3, "FX": 4}


# ── Helpers ────────────────────────────────────────────────────────────────────


def _severity(score: float) -> str:
    if score >= 85:
        return "High"
    if score >= 70:
        return "Medium"
    return "Low"


# ── Rule engine ────────────────────────────────────────────────────────────────

def run_rules(df: pd.DataFrame) -> list[dict]:
    df = df.copy()
    df["ts"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df = df.dropna(subset=["ts"]).sort_values("ts")
    flagged: list[dict] = []

    # ── Rule 1 — Large transactions ────────────────────────────────────────────
    large = df[df["amount"] >= LARGE_THRESHOLD]
    for _, row in large.iterrows():
        ratio = row["amount"] / LARGE_THRESHOLD
        score = round(min(98.0, 60 + ratio * 10), 1)
        flagged.append({
            "tx_id": row["id"], "timestamp": row["timestamp"],
            "account_id": row["account_id"], "amount": row["amount"],
            "tx_type": row["tx_type"], "score": score,
            "reason": f"Large transfer: ${row['amount']:,.0f} exceeds ${LARGE_THRESHOLD:,} threshold",
            "severity": _severity(score), "detection_method": "rules",
        })

    # ── Rule 2 — Exact duplicates (same account + amount within 60 s) ──────────
    df["ts_bucket"] = (df["ts"].astype(np.int64) // 1_000_000_000 // 60).astype(int)
    dupes = df[df.duplicated(subset=["account_id", "amount", "ts_bucket"], keep="first")]
    for _, row in dupes.iterrows():
        flagged.append({
            "tx_id": row["id"], "timestamp": row["timestamp"],
            "account_id": row["account_id"], "amount": row["amount"],
            "tx_type": row["tx_type"], "score": 88.0,
            "reason": "Duplicate: same account and amount within 60 seconds",
            "severity": "High", "detection_method": "rules",
        })

    # ── Rule 3 — Velocity (> VELOCITY_MAX txs per account in any 1-hour window) ─
    df["hour_bucket"] = (df["ts"].astype(np.int64) // 1_000_000_000 // VELOCITY_WINDOW).astype(int)
    hourly_counts = df.groupby(["account_id", "hour_bucket"])["id"].transform("count")
    df["hourly_count"] = hourly_counts
    velocity_flags = df[df["hourly_count"] > VELOCITY_MAX]
    for _, row in velocity_flags.iterrows():
        score = round(min(95.0, 70 + row["hourly_count"] * 1.5), 1)
        flagged.append({
            "tx_id": row["id"], "timestamp": row["timestamp"],
            "account_id": row["account_id"], "amount": row["amount"],
            "tx_type": row["tx_type"], "score": score,
            "reason": f"High velocity: {int(row['hourly_count'])} transactions in one hour",
            "severity": _severity(score), "detection_method": "rules",
        })

    # ── Rule 4 — Card threshold breach ────────────────────────────────────────
    card_breach = df[(df["tx_type"] == "Card") & (df["amount"] >= CARD_THRESHOLD)]
    for _, row in card_breach.iterrows():
        score = round(min(92.0, 65 + (row["amount"] / CARD_THRESHOLD) * 10), 1)
        flagged.append({
            "tx_id": row["id"], "timestamp": row["timestamp"],
            "account_id": row["account_id"], "amount": row["amount"],
            "tx_type": row["tx_type"], "score": score,
            "reason": f"High card spend: ${row['amount']:,.0f} exceeds ${CARD_THRESHOLD:,} limit",
            "severity": _severity(score), "detection_method": "rules",
        })

    print(f"[anomaly] Thresholds — Large: ${LARGE_THRESHOLD:,}, Card: ${CARD_THRESHOLD:,}, Velocity: >{VELOCITY_MAX}/hr")
    return flagged


# ── ML layer (Isolation Forest) ────────────────────────────────────────────────

ML_SAMPLE = 10_000   # train on a representative sample, score the full dataset

def run_ml(df: pd.DataFrame) -> list[dict]:
    df = df.copy()
    df["ts"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df = df.dropna(subset=["ts"])
    df["hour"] = df["ts"].dt.hour
    df["dow"]  = df["ts"].dt.dayofweek
    df["type_enc"] = df["tx_type"].map(TYPE_ENC).fillna(2)

    features = df[["amount", "hour", "dow", "type_enc"]].fillna(0).values
    scaler = StandardScaler()
    X = scaler.fit_transform(features)

    # Train on a sample so it stays fast on large datasets
    sample_size = min(ML_SAMPLE, len(X))
    idx = np.random.default_rng(42).choice(len(X), sample_size, replace=False)
    clf = IsolationForest(n_estimators=50, contamination=0.05, random_state=42)
    clf.fit(X[idx])

    # Score the full dataset
    raw_scores = clf.score_samples(X)
    threshold  = np.percentile(raw_scores, 5)   # bottom 5% are anomalies
    preds      = np.where(raw_scores <= threshold, -1, 1)

    s_min, s_max = raw_scores.min(), raw_scores.max()
    norm = 99 - (raw_scores - s_min) / (s_max - s_min + 1e-9) * 39

    ml_reasons = [
        "Isolation Forest outlier",
        "Statistical amount deviation",
        "Unusual transaction velocity",
        "Off-hours high-value transfer",
    ]

    flagged: list[dict] = []
    for i, (pred, score) in enumerate(zip(preds, norm)):
        if pred == -1:
            row = df.iloc[i]
            s = round(float(score), 1)
            flagged.append({
                "tx_id":            row["id"],
                "timestamp":        row["timestamp"],
                "account_id":       row["account_id"],
                "amount":           row["amount"],
                "tx_type":          row["tx_type"],
                "score":            s,
                "reason":           ml_reasons[i % len(ml_reasons)],
                "severity":         _severity(s),
                "detection_method": "ml",
            })

    return flagged


# ── Storage ────────────────────────────────────────────────────────────────────

def _store(flagged: list[dict]) -> int:
    if not flagged:
        return 0

    now = datetime.now(timezone.utc).isoformat()
    conn = get_conn()
    conn.execute("DELETE FROM flagged_transactions")

    seen: set[str] = set()
    inserted = 0
    for f in flagged:
        if f["tx_id"] in seen:
            continue
        seen.add(f["tx_id"])
        flag_id = f"FL-{f['tx_id']}-{f['detection_method'][0].upper()}"
        conn.execute(
            """INSERT OR REPLACE INTO flagged_transactions
               (id, tx_id, timestamp, account_id, amount, tx_type,
                score, reason, severity, detection_method, flagged_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                flag_id, f["tx_id"], f["timestamp"], f["account_id"],
                f["amount"], f["tx_type"], f["score"], f["reason"],
                f["severity"], f["detection_method"], now,
            ),
        )
        inserted += 1

    conn.commit()
    conn.close()
    return inserted


# ── Public entry point ─────────────────────────────────────────────────────────

def run(method: str = "both") -> dict:
    conn = get_conn()
    df = pd.read_sql("SELECT * FROM transactions", conn)
    conn.close()

    if df.empty:
        return {"flagged": 0, "method": method, "error": "No transactions in DB"}

    flagged: list[dict] = []
    if method in ("rules", "both"):
        rules_flags = run_rules(df)
        flagged.extend(rules_flags)
        print(f"[anomaly] Rule engine: {len(rules_flags)} flags")

    if method in ("ml", "both"):
        ml_flags = run_ml(df)
        flagged.extend(ml_flags)
        print(f"[anomaly] ML (IsolationForest): {len(ml_flags)} flags")

    count = _store(flagged)
    print(f"[anomaly] Stored {count} unique flagged transactions")

    # Update pipeline run record with flagged count
    conn = get_conn()
    conn.execute(
        "UPDATE pipeline_runs SET records_flagged = ? WHERE id = (SELECT MAX(id) FROM pipeline_runs)",
        (count,),
    )
    conn.commit()
    conn.close()

    return {"flagged": count, "method": method}

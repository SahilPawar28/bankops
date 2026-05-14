"""
Generate a deterministic 1000-row transaction CSV.
No random — same output every run so tests and demos are stable.
"""
import csv
from datetime import datetime, timedelta
from pathlib import Path

ACCOUNTS = [
    "ACCT-1042", "ACCT-2381", "ACCT-7723", "ACCT-9012",
    "ACCT-5566", "ACCT-3344", "ACCT-8821", "ACCT-4490",
    "ACCT-6617", "ACCT-2200",
]
TYPES = ["Wire", "ACH", "Card", "Internal", "FX"]
DESCRIPTIONS = [
    "Payroll disbursement",
    "Vendor payment",
    "International transfer",
    "Internal reconciliation",
    "FX conversion",
    "Customer refund",
    "Trade settlement",
    "Utility payment",
    "Subscription charge",
    "Wire transfer",
]

# Fixed base time — deterministic, no datetime.now()
BASE_TIME = datetime(2026, 5, 13, 12, 0, 0)


def _amount(i: int) -> float:
    """Deterministic amount with injected suspicious cases."""
    if i % 20 == 0:
        # Large transaction (>$50k) — will be flagged by rules
        return round(50_000 + (i * 337) % 50_000, 2)
    if i % 15 == 0:
        # Duplicate-like amount — same value repeats for same account
        return round(1_000 + (i * 127) % 5_000, 2)
    # Normal
    return round(200 + (i * 491) % 15_000, 2)


def generate(n: int = 1000, output_path: Path | None = None) -> str:
    if output_path is None:
        output_path = Path(__file__).parent / "transactions.csv"

    rows = []
    for i in range(n):
        ts = BASE_TIME - timedelta(minutes=i * 30)
        account = ACCOUNTS[i % len(ACCOUNTS)]
        tx_type = TYPES[i % len(TYPES)]
        amount = _amount(i)

        # Inject velocity cluster: 6 rapid txs from ACCT-7723 around i=300
        if 300 <= i <= 305:
            account = "ACCT-7723"
            ts = BASE_TIME - timedelta(hours=150, minutes=i - 300)

        rows.append({
            "id": f"TX-{100000 + i}",
            "timestamp": ts.isoformat(),
            "account_id": account,
            "amount": amount,
            "tx_type": tx_type,
            "description": DESCRIPTIONS[i % len(DESCRIPTIONS)],
        })

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["id", "timestamp", "account_id", "amount", "tx_type", "description"],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"[generate] {n} transactions → {output_path}")
    return str(output_path)


if __name__ == "__main__":
    generate()

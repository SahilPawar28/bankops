"""
Converts bank.xlsx (Indian bank statement format) to transactions.csv
for the BankOps pipeline.

Usage:
    python convert_bank_xlsx.py --input bank.xlsx
    python convert_bank_xlsx.py --input bank.xlsx --output transactions.csv
"""
import argparse
import re
import pandas as pd
from pathlib import Path

# ── Transaction type inference from narration ──────────────────────────────────
RULES = [
    (r"NEFT|RTGS|WIRE|SWIFT|IMPS",              "Wire"),
    (r"ACH|ECS|NACH|MANDATE|SI\b|STANDING",     "ACH"),
    (r"POS|ATM|CARD|UPI\s*CARD|DEBIT CARD",     "Card"),
    (r"UPI|IMPS|TRANSFER|TRF|SELF|INTERNAL|CLG","Internal"),
    (r"FOREX|FX|USD|EUR|GBP|JPY|CURRENCY",      "FX"),
]

def infer_type(narration: str) -> str:
    n = str(narration).upper()
    for pattern, tx_type in RULES:
        if re.search(pattern, n):
            return tx_type
    return "ACH"   # safe default for unrecognised narrations


def clean_amount(val) -> float:
    """Parse amounts like '1,23,456.78' or '  12345.00  ' safely."""
    if pd.isna(val):
        return 0.0
    s = str(val).replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return 0.0


def convert(input_path: str, output_path: str) -> None:
    print(f"Reading {input_path} ...")
    df = pd.read_excel(input_path, sheet_name="Sheet1", dtype=str)

    # Normalise column names (strip spaces, uppercase)
    df.columns = [c.strip().upper() for c in df.columns]
    print(f"Columns found: {list(df.columns)}")
    print(f"Total rows: {len(df)}")

    # Drop completely empty rows
    df = df.dropna(how="all")

    # ── Build output dataframe ────────────────────────────────────────────────

    # ID — prefer CHQ.NO., else generate
    def make_id(row, idx):
        chq = str(row.get("CHQ.NO.", "")).strip()
        if chq and chq not in ("nan", "0", ""):
            return f"CHQ-{chq}"
        return f"TX-{idx:07d}"

    # Timestamp — parse DATE column
    dates = pd.to_datetime(df["DATE"], dayfirst=False, errors="coerce")
    # fallback: try VALUE DATE
    vdates = pd.to_datetime(df.get("VALUE DATE", pd.Series(dtype=str)), dayfirst=False, errors="coerce")
    timestamps = dates.fillna(vdates)

    # Amount — withdrawal or deposit, whichever is non-zero
    withdrawals = df["WITHDRAWAL AMT"].apply(clean_amount)
    deposits    = df["DEPOSIT AMT"].apply(clean_amount)
    amounts     = withdrawals.where(withdrawals > 0, deposits)

    # Account ID
    account_ids = df["ACCOUNT NO"].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)

    # Transaction type from narration
    narrations  = df["TRANSACTION DETAILS"].fillna("").astype(str)
    tx_types    = narrations.apply(infer_type)

    out = pd.DataFrame({
        "id":          [make_id(df.iloc[i], i) for i in range(len(df))],
        "timestamp":   timestamps.dt.strftime("%Y-%m-%dT%H:%M:%S").fillna("2024-01-01T00:00:00"),
        "account_id":  account_ids,
        "amount":      amounts,
        "tx_type":     tx_types,
        "description": narrations,
    })

    # Drop rows where amount is 0 or account_id is blank/nan
    before = len(out)
    out = out[(out["amount"] > 0) & (out["account_id"].str.len() > 0) & (out["account_id"] != "nan")]
    print(f"Dropped {before - len(out)} rows with zero amount or missing account")

    # Drop rows with unparseable timestamps
    bad_ts = out["timestamp"].str.startswith("NaT") | out["timestamp"].isna()
    out = out[~bad_ts]

    out.to_csv(output_path, index=False)
    print(f"\nDone. {len(out):,} transactions saved to {output_path}")
    print(f"\nTransaction type breakdown:")
    print(out["tx_type"].value_counts().to_string())
    print(f"\nAmount stats:")
    print(out["amount"].describe().round(2).to_string())
    print(f"\nUnique accounts: {out['account_id'].nunique()}")
    print(f"\nDate range: {out['timestamp'].min()} → {out['timestamp'].max()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input",  default="bank.xlsx",       help="Path to bank.xlsx")
    parser.add_argument("--output", default="transactions.csv", help="Output CSV path")
    args = parser.parse_args()

    input_path  = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        # Try looking in same directory as this script
        script_dir = Path(__file__).parent
        input_path = script_dir / args.input
        output_path = script_dir / args.output

    if not input_path.exists():
        print(f"ERROR: Could not find {args.input}")
        print(f"Place bank.xlsx in: {Path(__file__).parent}")
        exit(1)

    convert(str(input_path), str(output_path))

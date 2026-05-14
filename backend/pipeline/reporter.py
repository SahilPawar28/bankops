"""
Reporting Engine — Week 3
Auto-generates a multi-sheet Excel report with:
  Sheet 1 — Summary KPIs + bar chart of anomaly categories
  Sheet 2 — Flagged transactions (colour-coded by severity)
  Sheet 3 — All transactions (sample)
  Sheet 4 — Pipeline run history

Saves the file to reports/ and logs it in the DB.
"""
import re
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import BarChart, Reference
from datetime import datetime, timezone
from pathlib import Path
import sys

# Characters Excel/openpyxl refuses to store
_ILLEGAL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f�]")

sys.path.insert(0, str(Path(__file__).parent.parent))
from db.database import get_conn

REPORTS_DIR = Path(__file__).parent.parent / "reports"


def _clean(v):
    """Ensure a value is safe for openpyxl (no bytes, no NaT, no numpy types, no illegal chars)."""
    if isinstance(v, bytes):
        v = v.decode("utf-8", errors="replace")
    if v is None or (isinstance(v, float) and v != v):  # NaN check
        return ""
    if isinstance(v, str):
        return _ILLEGAL_RE.sub("", v)
    try:
        import numpy as np
        if isinstance(v, (np.integer,)):
            return int(v)
        if isinstance(v, (np.floating,)):
            return float(v)
    except ImportError:
        pass
    return v

# Colour palette
HDR_FILL   = PatternFill("solid", fgColor="1E3A5F")
HDR_FONT   = Font(bold=True, color="FFFFFF", size=10)
ALT_FILL   = PatternFill("solid", fgColor="EFF3FB")
SEV_COLORS = {
    "High":   PatternFill("solid", fgColor="FFDDD9"),
    "Medium": PatternFill("solid", fgColor="FFF3CD"),
    "Low":    PatternFill("solid", fgColor="D4EDDA"),
}
THIN = Side(style="thin", color="CCCCCC")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def _header_row(ws, row: int, labels: list[str]) -> None:
    for col, label in enumerate(labels, start=1):
        c = ws.cell(row=row, column=col)
        c.value = label
        c.fill = HDR_FILL
        c.font = HDR_FONT
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = BORDER


def _set_col_widths(ws, widths: list[int]) -> None:
    for i, w in enumerate(widths, start=1):
        from openpyxl.utils import get_column_letter
        ws.column_dimensions[get_column_letter(i)].width = w


def generate() -> str:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    conn = get_conn()
    tx_df    = pd.read_sql("SELECT * FROM transactions LIMIT 500", conn)
    flag_df  = pd.read_sql("SELECT * FROM flagged_transactions ORDER BY score DESC", conn)
    runs_df  = pd.read_sql("SELECT * FROM pipeline_runs ORDER BY run_at DESC LIMIT 20", conn)
    conn.close()

    wb = Workbook()

    # ── Sheet 1: Summary ──────────────────────────────────────────────────────
    ws = wb.active
    ws.title = "Summary"
    ws.sheet_view.showGridLines = False

    ws["A1"] = "BankOps — Anomaly Detection Report"
    ws["A1"].font = Font(bold=True, size=16, color="1E3A5F")
    ws["A2"] = f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}"
    ws["A2"].font = Font(italic=True, color="888888", size=10)
    ws.merge_cells("A1:D1")
    ws.merge_cells("A2:D2")
    ws.row_dimensions[1].height = 26
    ws.row_dimensions[3].height = 6

    kpi_labels = ["Metric", "Value"]
    _header_row(ws, 4, kpi_labels)
    _set_col_widths(ws, [30, 14, 2, 20, 14])

    high = len(flag_df[flag_df["severity"] == "High"])    if len(flag_df) else 0
    med  = len(flag_df[flag_df["severity"] == "Medium"])  if len(flag_df) else 0
    low  = len(flag_df[flag_df["severity"] == "Low"])     if len(flag_df) else 0
    rule = len(flag_df[flag_df["detection_method"] == "rules"]) if len(flag_df) else 0
    ml   = len(flag_df[flag_df["detection_method"] == "ml"])    if len(flag_df) else 0

    kpis = [
        ("Total Transactions Processed", len(tx_df)),
        ("Total Flagged Anomalies",       len(flag_df)),
        ("High Severity",                 high),
        ("Medium Severity",               med),
        ("Low Severity",                  low),
        ("Rule-Based Detections",         rule),
        ("ML-Based Detections",           ml),
        ("Pipeline Runs (last 20)",       len(runs_df)),
    ]
    for r, (k, v) in enumerate(kpis, start=5):
        ws.cell(r, 1).value = k
        ws.cell(r, 2).value = v
        ws.cell(r, 2).alignment = Alignment(horizontal="center")
        if r % 2 == 0:
            ws.cell(r, 1).fill = ALT_FILL
            ws.cell(r, 2).fill = ALT_FILL
        for c in (1, 2):
            ws.cell(r, c).border = BORDER

    # Bar chart — anomalies by category
    if not flag_df.empty:
        cats = (
            flag_df["reason"]
            .str.split(":").str[0]
            .str.split(">").str[0]
            .str.strip()
            .value_counts()
            .head(8)
        )
        _header_row(ws, 4, ["Category", "Count"], )
        # Write to cols D-E starting row 4
        ws["D4"].value = "Category"
        ws["E4"].value = "Count"
        ws["D4"].fill = HDR_FILL; ws["D4"].font = HDR_FONT
        ws["E4"].fill = HDR_FILL; ws["E4"].font = HDR_FONT

        for r, (cat, cnt) in enumerate(cats.items(), start=5):
            ws.cell(r, 4).value = cat
            ws.cell(r, 5).value = int(cnt)

        chart = BarChart()
        chart.title = "Anomalies by Category"
        chart.style = 10
        chart.y_axis.title = "Count"
        chart.x_axis.title = "Category"
        chart.height = 12
        chart.width = 18
        data = Reference(ws, min_col=5, min_row=4, max_row=4 + len(cats))
        cats_ref = Reference(ws, min_col=4, min_row=5, max_row=4 + len(cats))
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats_ref)
        ws.add_chart(chart, "D14")

    # ── Sheet 2: Flagged Transactions ─────────────────────────────────────────
    ws2 = wb.create_sheet("Flagged Transactions")
    ws2.sheet_view.showGridLines = False
    hdrs2 = ["TX ID", "Timestamp", "Account", "Amount ($)", "Type", "Score", "Reason", "Severity", "Method"]
    _header_row(ws2, 1, hdrs2)
    _set_col_widths(ws2, [14, 22, 14, 13, 10, 8, 38, 10, 10])

    for r, row in enumerate(flag_df.itertuples(), start=2):
        fill = SEV_COLORS.get(str(row.severity), PatternFill())
        vals = [
            row.tx_id, row.timestamp, row.account_id,
            row.amount, row.tx_type, row.score,
            row.reason, row.severity, row.detection_method,
        ]
        for c, v in enumerate(vals, start=1):
            cell = ws2.cell(r, c)
            cell.value = _clean(v)
            cell.fill = fill
            cell.border = BORDER
            if c == 4:
                cell.number_format = "#,##0.00"
            if c == 6:
                cell.number_format = "0.0"

    # ── Sheet 3: All Transactions ─────────────────────────────────────────────
    ws3 = wb.create_sheet("All Transactions")
    ws3.sheet_view.showGridLines = False
    hdrs3 = ["TX ID", "Timestamp", "Account", "Amount ($)", "Type", "Description"]
    _header_row(ws3, 1, hdrs3)
    _set_col_widths(ws3, [14, 22, 14, 13, 10, 30])

    for r, row in enumerate(tx_df.itertuples(), start=2):
        vals = [row.id, row.timestamp, row.account_id, row.amount, row.tx_type,
                getattr(row, "description", "")]
        for c, v in enumerate(vals, start=1):
            cell = ws3.cell(r, c)
            cell.value = _clean(v)
            cell.border = BORDER
            if r % 2 == 0:
                cell.fill = ALT_FILL
            if c == 4:
                cell.number_format = "#,##0.00"

    # ── Sheet 4: Pipeline Runs ────────────────────────────────────────────────
    ws4 = wb.create_sheet("Pipeline Runs")
    ws4.sheet_view.showGridLines = False
    hdrs4 = ["Run At", "Status", "Records Ingested", "Records Flagged", "Duration (ms)", "Error"]
    _header_row(ws4, 1, hdrs4)
    _set_col_widths(ws4, [24, 10, 18, 16, 14, 40])

    status_fills = {
        "ok":    PatternFill("solid", fgColor="D4EDDA"),
        "error": PatternFill("solid", fgColor="FFDDD9"),
    }
    for r, row in enumerate(runs_df.itertuples(), start=2):
        fill = status_fills.get(str(row.status), PatternFill())
        vals = [row.run_at, row.status, row.records_ingested,
                row.records_flagged, row.duration_ms, row.error or ""]
        for c, v in enumerate(vals, start=1):
            cell = ws4.cell(r, c)
            cell.value = _clean(v)
            cell.fill = fill
            cell.border = BORDER

    # ── Save ──────────────────────────────────────────────────────────────────
    ts_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    file_path = REPORTS_DIR / f"bankops_report_{ts_str}.xlsx"
    wb.save(file_path)

    # Log in DB
    conn = get_conn()
    conn.execute(
        """INSERT INTO reports (id, name, generated_at, file_path, recipients, status)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            f"RPT-{ts_str}",
            "Daily Anomaly Report",
            datetime.now(timezone.utc).isoformat(),
            str(file_path),
            "ops@bank.io,compliance@bank.io,ciso@bank.io",
            "Generated",
        ),
    )
    conn.commit()
    conn.close()

    print(f"[reporter] Saved -> {file_path}")
    # Firestore report metadata is synced by the frontend after pipeline completes.
    return str(file_path)

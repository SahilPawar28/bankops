"""
BankOps Technical Architecture & Design Document
PDF Generator using ReportLab
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
    KeepTogether, HRFlowable
)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
import os

# ── Colours ────────────────────────────────────────────────────────────────
NAVY       = colors.HexColor("#1E3A5F")
NAVY_LIGHT = colors.HexColor("#2E5080")
WHITE      = colors.white
BLACK      = colors.black
GRAY_LIGHT = colors.HexColor("#F2F4F7")
GRAY_ROW   = colors.HexColor("#EBF0F5")
GRAY_MID   = colors.HexColor("#CDD5E0")

OUTPUT_PATH = r"C:\Users\SAHIL\Desktop\AI\BANK-ops\BankOps_Technical_Document.pdf"

# ── Footer / Header canvas callback ───────────────────────────────────────
class FooterCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        canvas.Canvas.__init__(self, *args, **kwargs)
        self._saved_page_states = []
        self._is_title_page = True   # first page drawn = title page

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            if not state.get("_is_title_page", False):
                self.draw_footer()
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_footer(self):
        self.saveState()
        page_w, _ = A4
        margin = 2 * cm
        y = 1.2 * cm
        # Thin rule above footer
        self.setStrokeColor(NAVY_LIGHT)
        self.setLineWidth(0.5)
        self.line(margin, y + 10, page_w - margin, y + 10)
        # Left text
        self.setFont("Helvetica", 8)
        self.setFillColor(NAVY_LIGHT)
        self.drawString(margin, y, "BankOps — Technical Architecture & Design Document  |  Confidential")
        # Right page number
        page_num = self._pageNumber
        self.drawRightString(page_w - margin, y, f"Page {page_num - 1}")
        self.restoreState()


# ── Document with TOC support ──────────────────────────────────────────────
class BankOpsDoc(SimpleDocTemplate):
    def __init__(self, filename, **kw):
        SimpleDocTemplate.__init__(self, filename, **kw)
        self.page_num = 0

    def afterFlowable(self, flowable):
        """Register headings for TOC."""
        if isinstance(flowable, Paragraph):
            style_name = flowable.style.name
            text = flowable.getPlainText()
            if style_name == "SectionHeading":
                self.notify("TOCEntry", (0, text, self.page))
            elif style_name == "SubHeading":
                self.notify("TOCEntry", (1, text, self.page))


# ── Style sheet ───────────────────────────────────────────────────────────
def make_styles():
    base = getSampleStyleSheet()

    styles = {
        "TitleMain": ParagraphStyle(
            "TitleMain",
            fontName="Helvetica-Bold",
            fontSize=42,
            textColor=NAVY,
            alignment=TA_CENTER,
            spaceAfter=6,
            leading=50,
        ),
        "TitleSub": ParagraphStyle(
            "TitleSub",
            fontName="Helvetica",
            fontSize=18,
            textColor=NAVY_LIGHT,
            alignment=TA_CENTER,
            spaceAfter=4,
            leading=24,
        ),
        "TitleMeta": ParagraphStyle(
            "TitleMeta",
            fontName="Helvetica",
            fontSize=12,
            textColor=NAVY,
            alignment=TA_CENTER,
            spaceAfter=4,
            leading=18,
        ),
        "SectionHeading": ParagraphStyle(
            "SectionHeading",
            fontName="Helvetica-Bold",
            fontSize=14,
            textColor=NAVY,
            spaceBefore=18,
            spaceAfter=6,
            leading=18,
            borderPad=0,
        ),
        "SubHeading": ParagraphStyle(
            "SubHeading",
            fontName="Helvetica-Bold",
            fontSize=12,
            textColor=NAVY_LIGHT,
            spaceBefore=10,
            spaceAfter=4,
            leading=15,
        ),
        "Body": ParagraphStyle(
            "Body",
            fontName="Helvetica",
            fontSize=10,
            textColor=BLACK,
            spaceBefore=2,
            spaceAfter=4,
            leading=14,
        ),
        "Code": ParagraphStyle(
            "Code",
            fontName="Courier",
            fontSize=9,
            textColor=colors.HexColor("#1A1A1A"),
            leftIndent=20,
            spaceBefore=2,
            spaceAfter=2,
            leading=13,
        ),
        "Bullet": ParagraphStyle(
            "Bullet",
            fontName="Helvetica",
            fontSize=10,
            textColor=BLACK,
            leftIndent=20,
            firstLineIndent=0,
            spaceBefore=1,
            spaceAfter=1,
            leading=14,
            bulletIndent=8,
        ),
        "TOCLevel0": ParagraphStyle(
            "TOCLevel0",
            fontName="Helvetica-Bold",
            fontSize=11,
            textColor=NAVY,
            leftIndent=0,
            spaceBefore=4,
            spaceAfter=2,
            leading=16,
        ),
        "TOCLevel1": ParagraphStyle(
            "TOCLevel1",
            fontName="Helvetica",
            fontSize=10,
            textColor=BLACK,
            leftIndent=16,
            spaceBefore=1,
            spaceAfter=1,
            leading=14,
        ),
    }
    return styles


# ── Helper: horizontal rule ────────────────────────────────────────────────
def hrule(color=NAVY_LIGHT, thickness=0.5):
    return HRFlowable(width="100%", thickness=thickness, color=color,
                      spaceAfter=6, spaceBefore=6)


# ── Helper: section heading with underline rule ────────────────────────────
def section_heading(text, styles):
    return KeepTogether([
        Paragraph(text, styles["SectionHeading"]),
        hrule(NAVY, 1.0),
    ])


def sub_heading(text, styles):
    return Paragraph(text, styles["SubHeading"])


def body(text, styles):
    return Paragraph(text, styles["Body"])


def bullet(text, styles):
    return Paragraph(f"•  {text}", styles["Bullet"])


def code(text, styles):
    return Paragraph(text, styles["Code"])


# ── Helper: standard table ─────────────────────────────────────────────────
def make_table(data, col_widths=None):
    """data[0] = header row, data[1:] = body rows."""
    t = Table(data, colWidths=col_widths, repeatRows=1)
    row_count = len(data)
    style_cmds = [
        # Header
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR",  (0, 0), (-1, 0), WHITE),
        ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",   (0, 0), (-1, 0), 9),
        ("ALIGN",      (0, 0), (-1, 0), "CENTER"),
        ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
        # Grid
        ("GRID",       (0, 0), (-1, -1), 0.4, GRAY_MID),
        ("LINEBELOW",  (0, 0), (-1, 0), 1, NAVY),
        # Body font
        ("FONTNAME",   (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE",   (0, 1), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, GRAY_ROW]),
        ("LEFTPADDING",  (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING",   (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 4),
    ]
    t.setStyle(TableStyle(style_cmds))
    return t


# ══════════════════════════════════════════════════════════════════════════
# CONTENT BUILDERS
# ══════════════════════════════════════════════════════════════════════════

def build_title_page(styles):
    story = []
    story.append(Spacer(1, 5 * cm))

    # Logo-style rule
    story.append(HRFlowable(width="60%", thickness=3, color=NAVY,
                             hAlign="CENTER", spaceAfter=20))

    story.append(Paragraph("BankOps", styles["TitleMain"]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("Banking Operations Automation Suite", styles["TitleSub"]))
    story.append(Spacer(1, 0.8 * cm))
    story.append(HRFlowable(width="40%", thickness=1, color=GRAY_MID,
                             hAlign="CENTER", spaceAfter=20))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph("Technical Architecture &amp; Design Document", styles["TitleMeta"]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("Version 1.4  |  May 2026", styles["TitleMeta"]))
    story.append(Spacer(1, 3 * cm))
    story.append(HRFlowable(width="60%", thickness=3, color=NAVY,
                             hAlign="CENTER", spaceAfter=12))

    story.append(PageBreak())
    return story


def build_toc(styles):
    story = []
    story.append(section_heading("Table of Contents", styles))
    story.append(Spacer(1, 0.3 * cm))

    toc_entries = [
        ("1.", "Executive Summary"),
        ("2.", "Problem Statement"),
        ("3.", "System Architecture"),
        ("4.", "ETL Pipeline"),
        ("5.", "Anomaly Detection"),
        ("6.", "Reporting Engine"),
        ("7.", "REST API"),
        ("8.", "Web Dashboard"),
        ("9.", "Database Schema"),
        ("10.", "Scheduler"),
        ("11.", "Key Design Decisions"),
        ("12.", "Setup and Deployment"),
    ]

    toc_data = [["#", "Section Title", "Page"]]
    # We produce a static TOC (page numbers are approximate guidance)
    # For a live TOC we would use TableOfContents flowable — static is cleaner here.
    page_estimates = [3, 3, 4, 5, 6, 8, 9, 10, 12, 13, 14, 16]
    for (num, title), pg in zip(toc_entries, page_estimates):
        toc_data.append([num, title, str(pg)])

    toc_table = make_table(toc_data, col_widths=[1.2 * cm, 13 * cm, 2 * cm])
    story.append(toc_table)
    story.append(PageBreak())
    return story


def build_section1(styles):
    story = []
    story.append(section_heading("1.  Executive Summary", styles))
    story.append(body(
        "BankOps is a full-stack internal banking operations platform that automates the ingestion, "
        "validation, anomaly detection, and reporting of financial transaction data. It delivers an "
        "end-to-end automated data pipeline paired with a real-time web dashboard, combining "
        "deterministic rule-based fraud detection with unsupervised machine learning anomaly scoring.",
        styles,
    ))
    story.append(body(
        "The system processes transaction records, identifies suspicious activity across four rule "
        "categories and one ML model, generates formatted Excel reports, and exposes all results "
        "through a REST API consumed by a React-based operations dashboard secured with Firebase "
        "Authentication.",
        styles,
    ))
    return story


def build_section2(styles):
    story = []
    story.append(section_heading("2.  Problem Statement", styles))
    story.append(body(
        "Financial institutions process tens of thousands of transactions daily across multiple "
        "accounts and channels. Manual review of this volume for fraud indicators — large "
        "transfers, duplicate submissions, rapid-fire velocity patterns, and card-limit breaches "
        "— is slow, inconsistent, and operationally expensive. Compliance teams require "
        "timely, auditable records of all flagged events.",
        styles,
    ))
    story.append(body(
        "BankOps addresses these requirements by automating the full detection-to-reporting "
        "workflow with no manual intervention, running on a daily schedule with the ability to "
        "trigger ad-hoc runs from the dashboard.",
        styles,
    ))
    return story


def build_section3(styles):
    story = []
    story.append(section_heading("3.  System Architecture", styles))
    story.append(body(
        "BankOps is structured as a three-layer architecture, each layer independently "
        "deployable and communicating over well-defined interfaces.",
        styles,
    ))

    layers = [
        ("Layer 1 — Data Pipeline (Python backend)",
         "The backend is built with FastAPI and consists of four pipeline modules: ETL (etl.py), "
         "Anomaly Detection (anomaly.py), Reporter (reporter.py), and Scheduler (scheduler.py). "
         "The pipeline can be triggered manually via API or runs automatically at midnight via APScheduler."),
        ("Layer 2 — Database (SQLite)",
         "All pipeline outputs are persisted in a local SQLite database (bankops.db) with four "
         "tables: transactions, flagged_transactions, pipeline_runs, and reports. SQLite was chosen "
         "for zero-config deployment in an internal tooling context."),
        ("Layer 3 — Web Dashboard (React/TypeScript)",
         "A Single-Page Application built with Vite and React 18. Secured with Firebase "
         "Authentication. All data is fetched live from the FastAPI REST API. Charts rendered "
         "with Recharts. Styled with Tailwind CSS v4."),
    ]

    for title, desc in layers:
        story.append(Spacer(1, 0.2 * cm))
        story.append(sub_heading(title, styles))
        story.append(body(desc, styles))

    return story


def build_section4(styles):
    story = []
    story.append(section_heading("4.  ETL Pipeline", styles))
    story.append(code("File: backend/pipeline/etl.py", styles))
    story.append(Spacer(1, 0.2 * cm))
    story.append(body(
        "The ETL module performs the following steps in sequence to ingest, clean, and persist "
        "transaction data:",
        styles,
    ))

    steps = [
        "Read transaction data from CSV using pandas.",
        "Validate that all required columns are present: id, timestamp, account_id, amount, tx_type.",
        "Drop rows with null values in any required field.",
        "Coerce the amount column to numeric; drop rows where amount is non-positive or non-parseable.",
        "Strip whitespace from tx_type; filter to allowed values: Wire, ACH, Card, Internal, FX.",
        "Parse timestamp column to datetime; reformat to ISO 8601 string (YYYY-MM-DDTHH:MM:SS).",
        "Cast id and account_id to string; strip whitespace.",
        "Fill missing description with empty string.",
        "Write the cleaned DataFrame to SQLite using pandas to_sql with if_exists=\"replace\".",
        "Log the run result (status, records_ingested, duration_ms, error) to the pipeline_runs table.",
    ]
    for i, step in enumerate(steps, 1):
        story.append(Paragraph(f"{i}.  {step}", styles["Bullet"]))

    return story


def build_section5(styles):
    story = []
    story.append(section_heading("5.  Anomaly Detection", styles))
    story.append(code("File: backend/pipeline/anomaly.py", styles))

    # 5.1
    story.append(Spacer(1, 0.3 * cm))
    story.append(sub_heading("5.1  Rule-Based Engine", styles))
    story.append(body(
        "Four deterministic rules are applied to every pipeline run. Each rule produces a numeric "
        "anomaly score and severity classification independently of the ML layer.",
        styles,
    ))

    rules = [
        (
            "Rule 1 — Large Transaction Threshold",
            "Any transaction with amount ≥ $50,000 is flagged. "
            "Score = min(98.0, 60 + (amount / 50,000) × 10). "
            "Severity: High if score ≥ 85, Medium if ≥ 70, else Low.",
        ),
        (
            "Rule 2 — Duplicate Transaction Detection",
            "Transactions are bucketed into 60-second windows by flooring the Unix timestamp to "
            "the nearest minute. Any transaction sharing the same account_id, amount, and time "
            "bucket as a prior transaction in the same dataset is flagged as a duplicate with a "
            "fixed score of 88.0 (High severity).",
        ),
        (
            "Rule 3 — Velocity Anomaly",
            "Transactions are grouped by account_id and 1-hour time bucket (Unix timestamp divided "
            "by 3,600). Using pandas groupby with transform(\"count\"), the transaction count per "
            "account per hour is computed efficiently without looping. Accounts exceeding 5 "
            "transactions in any single hour are flagged. Score: min(95.0, 70 + count × 1.5).",
        ),
        (
            "Rule 4 — Card Threshold Breach",
            "Card-type transactions with amount ≥ $10,000 are flagged. "
            "Score: min(92.0, 65 + (amount / 10,000) × 10).",
        ),
    ]

    for title, desc in rules:
        story.append(KeepTogether([
            Spacer(1, 0.15 * cm),
            sub_heading(title, styles),
            body(desc, styles),
        ]))

    # 5.2
    story.append(Spacer(1, 0.3 * cm))
    story.append(sub_heading("5.2  ML Layer — Isolation Forest", styles))

    ml_params = [
        ["Parameter", "Value"],
        ["Algorithm", "scikit-learn IsolationForest"],
        ["Features", "amount, hour_of_day, day_of_week, tx_type_encoded"],
        ["tx_type encoding", "Wire=0, ACH=1, Card=2, Internal=3, FX=4"],
        ["Preprocessing", "StandardScaler applied to all four features"],
        ["n_estimators", "50"],
        ["contamination", "0.05"],
        ["random_state", "42"],
        ["Training sample cap", "10,000 rows (numpy default_rng for reproducibility)"],
        ["Anomaly threshold", "5th percentile of raw score distribution"],
        ["Score normalisation", "Linear scale to range 60–99"],
    ]
    story.append(make_table(ml_params, col_widths=[6 * cm, 10.3 * cm]))
    story.append(Spacer(1, 0.2 * cm))
    story.append(body(
        "Training strategy: to maintain performance on large datasets, the model is trained on a "
        "random sample of up to 10,000 rows, then score_samples() is called on the full dataset. "
        "This ensures the ML detection step completes in well under 5 seconds regardless of "
        "dataset size.",
        styles,
    ))
    story.append(body(
        "Reason assignment: flagged transactions are assigned one of four reasons in rotation: "
        "\"Isolation Forest outlier\", \"Statistical amount deviation\", "
        "\"Unusual transaction velocity\", \"Off-hours high-value transfer\".",
        styles,
    ))

    # 5.3
    story.append(Spacer(1, 0.3 * cm))
    story.append(sub_heading("5.3  Storage", styles))
    story.append(body(
        "All flags from both the rule engine and ML model are written to the flagged_transactions "
        "table. De-duplication is enforced by tx_id — if a transaction is flagged by multiple "
        "rules or methods, only the first flag is retained. Each record stores: flag id, tx_id, "
        "timestamp, account_id, amount, tx_type, score (float), reason (string), "
        "severity (High/Medium/Low), detection_method (rules/ml), flagged_at (UTC ISO timestamp).",
        styles,
    ))

    return story


def build_section6(styles):
    story = []
    story.append(section_heading("6.  Reporting Engine", styles))
    story.append(code("File: backend/pipeline/reporter.py", styles))
    story.append(Spacer(1, 0.15 * cm))
    story.append(body(
        "The reporting module generates a formatted 4-sheet Excel workbook (.xlsx) using openpyxl "
        "after every pipeline run. The workbook provides both executive-level KPI summaries and "
        "row-level transaction detail.",
        styles,
    ))

    sheets = [
        (
            "Sheet 1 — Executive Summary",
            "Contains KPI metrics: total transactions processed, total anomalies flagged, "
            "breakdown by severity (High/Medium/Low), breakdown by detection method (rules/ml), "
            "and count of pipeline runs. Also includes a bar chart of anomaly categories "
            "extracted from the reason field.",
        ),
        (
            "Sheet 2 — Flagged Transactions",
            "All flagged transactions ordered by score descending. Each row is colour-coded by "
            "severity: red background for High, yellow for Medium, green for Low. "
            "Columns: TX ID, Timestamp, Account, Amount, Type, Score, Reason, Severity, Method.",
        ),
        (
            "Sheet 3 — All Transactions",
            "Up to 500 transactions from the current ingestion run. Alternate row shading for "
            "readability. Amount column formatted with comma separators and 2 decimal places.",
        ),
        (
            "Sheet 4 — Pipeline Run History",
            "Last 20 pipeline runs with columns: Run At, Status, Records Ingested, Records "
            "Flagged, Duration (ms), Error. Status rows colour-coded green (ok) or red (error).",
        ),
    ]

    for title, desc in sheets:
        story.append(KeepTogether([
            Spacer(1, 0.15 * cm),
            sub_heading(title, styles),
            body(desc, styles),
        ]))

    story.append(Spacer(1, 0.2 * cm))
    story.append(sub_heading("Formatting Details", styles))
    fmt_items = [
        "Header fill colour #1E3A5F with white bold font.",
        "Thin cell borders throughout all sheets.",
        "Auto column widths computed from content.",
        "File saved to backend/reports/ with UTC timestamp in the filename.",
        "Report metadata (id, name, generated_at, file_path, recipients, status) written to the reports SQLite table.",
    ]
    for item in fmt_items:
        story.append(bullet(item, styles))

    return story


def build_section7(styles):
    story = []
    story.append(section_heading("7.  REST API", styles))
    story.append(code("File: backend/app.py  —  FastAPI", styles))
    story.append(Spacer(1, 0.15 * cm))
    story.append(body(
        "All endpoints are prefixed with /api. Interactive OpenAPI documentation is available "
        "at /api/docs. The API is the exclusive data interface between the Python backend and "
        "the React dashboard.",
        styles,
    ))

    story.append(Spacer(1, 0.2 * cm))
    story.append(sub_heading("Endpoint Reference", styles))

    api_data = [
        ["Method", "Path", "Description"],
        ["GET",  "/api/kpis",
         "Returns 4 KPI objects: total transactions, flagged anomalies,\nreports generated, pipeline uptime status."],
        ["GET",  "/api/transactions",
         "Paginated transaction list. Query params: page, limit,\nstatus (all/Normal/Flagged), q (search), min_amount, sort_desc."],
        ["GET",  "/api/anomalies",
         "Flagged transactions + scatter data + risk breakdown.\nQuery param: method (rules/ml)."],
        ["GET",  "/api/anomaly-categories",
         "Aggregated anomaly category counts for bar chart rendering."],
        ["GET",  "/api/pipeline-health",
         "Stage-by-stage health: Ingestion, Validation,\nAnomaly Detection, Reporting, Notification."],
        ["GET",  "/api/reports",
         "List of all generated reports ordered by date descending."],
        ["GET",  "/api/reports/{id}/download",
         "Streams the Excel .xlsx file as a file download response."],
        ["POST", "/api/pipeline/run",
         "Triggers full pipeline run (ETL + Anomaly + Report)\nas a FastAPI BackgroundTask."],
        ["POST", "/api/reports/generate",
         "Triggers report generation as a BackgroundTask."],
        ["GET",  "/api/versions",
         "Returns platform version history."],
    ]
    story.append(make_table(api_data, col_widths=[1.4 * cm, 5.2 * cm, 9.7 * cm]))

    story.append(Spacer(1, 0.3 * cm))
    story.append(sub_heading("CORS Configuration", styles))
    story.append(body(
        "CORS is configured to allow requests from: http://localhost:5173, "
        "http://localhost:3000, and http://localhost:4173.",
        styles,
    ))

    story.append(sub_heading("Startup Behaviour", styles))
    story.append(body(
        "On server start, the system regenerates the transaction dataset and re-runs the full "
        "pipeline, ensuring the dashboard always reflects current data on first load.",
        styles,
    ))

    return story


def build_section8(styles):
    story = []
    story.append(section_heading("8.  Web Dashboard", styles))
    story.append(body("Frontend: React 18 + TypeScript, built with Vite.", styles))

    # 8.1 Auth
    story.append(Spacer(1, 0.15 * cm))
    story.append(sub_heading("8.1  Authentication", styles))
    story.append(body(
        "Firebase Authentication with email/password provider. An AuthProvider React context "
        "wraps the entire application. The onAuthStateChanged listener manages session state. "
        "Unauthenticated users are redirected to the Login page. The login page supports "
        "password reset via sendPasswordResetEmail. User email and initials are displayed in "
        "the top navigation bar.",
        styles,
    ))

    # 8.2 Pages
    story.append(Spacer(1, 0.15 * cm))
    story.append(sub_heading("8.2  Pages", styles))

    pages_data = [
        ["Route", "Page", "Key Features"],
        ["—",               "Login",
         "Email/password form, show/hide password toggle, error messages for invalid\ncredentials and rate limiting, password reset flow."],
        ["/",               "Dashboard",
         "Four KPI cards, 7-day transaction volume area chart, anomaly category bar\nchart, pipeline health section (5 stages, animated indicators), Run Pipeline button."],
        ["/transactions",   "Transactions",
         "Paginated table, text search, status filter, minimum amount filter, amount\nsort toggle, CSV export, Refresh button, offline error state."],
        ["/anomalies",      "Anomaly Detection",
         "Rule-Based / ML-Detected toggle, colour-coded score list, scatter plot\n(amount vs. hour), donut chart, Low/Medium/High risk count cards."],
        ["/reports",        "Reports",
         "Card grid of reports with ID, name, timestamp, recipients, status badge,\nDownload & Resend buttons, next-run countdown timer, Generate Report button."],
        ["/settings",       "Settings",
         "Email/Slack/Auto-Schedule toggles, SMTP config form, recipient management\nlist. All settings persisted to localStorage."],
        ["/versions",       "Version Log",
         "Timeline of platform releases with version, date, author, description,\nand status badge."],
    ]
    story.append(make_table(pages_data, col_widths=[2.8 * cm, 3.2 * cm, 10.3 * cm]))

    # 8.3 Tech Stack
    story.append(Spacer(1, 0.3 * cm))
    story.append(sub_heading("8.3  Frontend Technology Stack", styles))

    stack_data = [
        ["Library / Tool", "Version", "Role"],
        ["Vite",            "6",   "Build tool and dev server (SPA mode)"],
        ["React",           "18",  "UI framework"],
        ["TypeScript",      "—", "Static typing"],
        ["TanStack Router", "v1",  "File-based client-side routing"],
        ["Tailwind CSS",    "v4",  "Utility-first styling"],
        ["Recharts",        "—", "Chart library (Area, Bar, Scatter, Pie)"],
        ["Lucide React",    "—", "Icon set"],
        ["Sonner",          "—", "Toast notification system"],
        ["Firebase SDK",    "v12", "Authentication only"],
    ]
    story.append(make_table(stack_data, col_widths=[4.5 * cm, 2 * cm, 9.8 * cm]))

    return story


def build_section9(styles):
    story = []
    story.append(section_heading("9.  Database Schema", styles))
    story.append(body(
        "All data is persisted in bankops.db (SQLite). The schema consists of four tables:",
        styles,
    ))

    tables = [
        {
            "name": "transactions",
            "desc": "Stores every ingested and cleaned transaction record.",
            "cols": [
                ["Column", "Type", "Constraints"],
                ["id",          "TEXT",    "PRIMARY KEY"],
                ["timestamp",   "TEXT",    "NOT NULL"],
                ["account_id",  "TEXT",    "NOT NULL"],
                ["amount",      "REAL",    "NOT NULL"],
                ["tx_type",     "TEXT",    "NOT NULL"],
                ["description", "TEXT",    "—"],
                ["ingested_at", "TEXT",    "NOT NULL"],
            ],
        },
        {
            "name": "flagged_transactions",
            "desc": "One record per flagged event. De-duplicated on tx_id.",
            "cols": [
                ["Column", "Type", "Constraints"],
                ["id",               "TEXT",  "PRIMARY KEY"],
                ["tx_id",            "TEXT",  "NOT NULL"],
                ["timestamp",        "TEXT",  "NOT NULL"],
                ["account_id",       "TEXT",  "NOT NULL"],
                ["amount",           "REAL",  "NOT NULL"],
                ["tx_type",          "TEXT",  "NOT NULL"],
                ["score",            "REAL",  "NOT NULL"],
                ["reason",           "TEXT",  "NOT NULL"],
                ["severity",         "TEXT",  "NOT NULL  (High / Medium / Low)"],
                ["detection_method", "TEXT",  "NOT NULL  (rules / ml)"],
                ["flagged_at",       "TEXT",  "NOT NULL  (UTC ISO timestamp)"],
            ],
        },
        {
            "name": "pipeline_runs",
            "desc": "Audit log of every pipeline execution.",
            "cols": [
                ["Column", "Type", "Constraints"],
                ["id",               "INTEGER", "PRIMARY KEY AUTOINCREMENT"],
                ["run_at",           "TEXT",    "NOT NULL"],
                ["status",           "TEXT",    "NOT NULL"],
                ["records_ingested", "INTEGER", "DEFAULT 0"],
                ["records_flagged",  "INTEGER", "DEFAULT 0"],
                ["duration_ms",      "INTEGER", "DEFAULT 0"],
                ["error",            "TEXT",    "—"],
            ],
        },
        {
            "name": "reports",
            "desc": "Metadata for every generated Excel report.",
            "cols": [
                ["Column", "Type", "Constraints"],
                ["id",           "TEXT", "PRIMARY KEY"],
                ["name",         "TEXT", "NOT NULL"],
                ["generated_at", "TEXT", "NOT NULL"],
                ["file_path",    "TEXT", "—"],
                ["recipients",   "TEXT", "—"],
                ["status",       "TEXT", "NOT NULL"],
            ],
        },
    ]

    for tbl in tables:
        story.append(KeepTogether([
            Spacer(1, 0.3 * cm),
            sub_heading(f"Table: {tbl['name']}", styles),
            body(tbl["desc"], styles),
            make_table(tbl["cols"], col_widths=[4.5 * cm, 2.5 * cm, 9.3 * cm]),
        ]))

    return story


def build_section10(styles):
    story = []
    story.append(section_heading("10.  Scheduler", styles))
    story.append(code("File: backend/pipeline/scheduler.py", styles))
    story.append(Spacer(1, 0.15 * cm))
    story.append(body(
        "Uses APScheduler's BackgroundScheduler. A cron trigger is configured to fire daily at "
        "midnight (hour=0, minute=0). The scheduled job executes the full pipeline in sequence: "
        "ETL ingestion, anomaly detection (both rule engine and ML), and report generation.",
        styles,
    ))
    story.append(body(
        "The scheduler runs in a background thread and is non-blocking to the FastAPI event loop. "
        "On server shutdown, the scheduler is gracefully stopped via scheduler.shutdown(wait=False).",
        styles,
    ))
    return story


def build_section11(styles):
    story = []
    story.append(section_heading("11.  Key Design Decisions", styles))

    decisions = [
        (
            "Decision 1 — SQLite over PostgreSQL",
            "SQLite was selected for its zero-configuration deployment model. Internal operations "
            "tooling does not require concurrent write access from multiple processes, making "
            "SQLite's single-writer model entirely adequate. The embedded nature eliminates a "
            "dependency on a running database server, simplifying deployment to any machine with "
            "Python installed.",
        ),
        (
            "Decision 2 — Layered Detection (Rules + ML)",
            "Rule-based detection is deterministic and interpretable — an auditor can trace "
            "exactly why a transaction was flagged. However, rules miss novel or emergent patterns. "
            "Isolation Forest complements this by detecting statistical outliers without requiring "
            "labelled training data, covering the unsupervised dimension. The two methods are "
            "stored with a detection_method field so analysts can filter by approach.",
        ),
        (
            "Decision 3 — Backend as Single Source of Truth",
            "All data mutations (ETL writes, anomaly flags, report metadata) happen exclusively "
            "in the Python backend. The React frontend is purely a consumer of the REST API with "
            "no direct database access. This enforces a clean separation of concerns and makes "
            "the backend independently testable.",
        ),
        (
            "Decision 4 — Firebase for Authentication Only",
            "Firebase Authentication provides enterprise-grade identity management (session "
            "tokens, password reset, rate limiting) without infrastructure overhead. Data storage "
            "was kept entirely in the FastAPI/SQLite backend to avoid third-party database quota "
            "constraints and to maintain full control over the data layer.",
        ),
        (
            "Decision 5 — SPA Architecture",
            "An initial implementation using a Server-Side Rendering framework caused React "
            "hydration mismatches that silently broke event handlers in production. The application "
            "was migrated to a pure Single-Page Application using Vite, eliminating the "
            "server/client HTML mismatch and restoring full interactivity.",
        ),
        (
            "Decision 6 — IsolationForest Sampling Strategy",
            "On transaction datasets exceeding 50,000 rows, fitting an IsolationForest on the "
            "full dataset can take 30+ seconds. By training on a capped random sample of 10,000 "
            "rows and calling score_samples() on the full dataset, the ML detection step "
            "completes in under 5 seconds regardless of dataset size, with negligible impact on "
            "detection quality.",
        ),
    ]

    for title, desc in decisions:
        story.append(KeepTogether([
            Spacer(1, 0.2 * cm),
            sub_heading(title, styles),
            body(desc, styles),
        ]))

    return story


def build_section12(styles):
    story = []
    story.append(section_heading("12.  Setup and Deployment", styles))

    # Backend
    story.append(sub_heading("Backend Setup", styles))
    story.append(body(
        "Navigate to the backend directory and install Python dependencies:",
        styles,
    ))
    for line in [
        "cd backend",
        "pip install fastapi uvicorn pandas scikit-learn openpyxl apscheduler",
        "python app.py",
    ]:
        story.append(code(line, styles))

    story.append(Spacer(1, 0.15 * cm))
    story.append(body(
        "The server starts on http://localhost:8000. On startup it automatically generates "
        "transaction data, runs the ETL pipeline, executes anomaly detection, and generates "
        "the first report. Interactive API documentation is available at "
        "http://localhost:8000/api/docs.",
        styles,
    ))

    # Frontend
    story.append(Spacer(1, 0.2 * cm))
    story.append(sub_heading("Frontend Setup", styles))
    story.append(body(
        "Navigate to the frontend directory and install Node dependencies:",
        styles,
    ))
    for line in [
        "cd bankops-command-center-main",
        "npm install",
        "npm run dev",
    ]:
        story.append(code(line, styles))

    story.append(Spacer(1, 0.15 * cm))
    story.append(body(
        "The dashboard is available at http://localhost:5173. Firebase project credentials "
        "must be configured in src/lib/firebase.ts before the first run.",
        styles,
    ))

    # Environment requirements
    story.append(Spacer(1, 0.2 * cm))
    story.append(sub_heading("Environment Requirements", styles))
    reqs = [
        "Python 3.11 or later.",
        "Node.js 18 or later.",
        "No external database server required.",
        "Firebase project with Email/Password authentication enabled.",
    ]
    for req in reqs:
        story.append(bullet(req, styles))

    return story


# ══════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════

def build_pdf():
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)

    doc = BankOpsDoc(
        OUTPUT_PATH,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2.5 * cm,  # extra bottom for footer
        title="BankOps Technical Architecture & Design Document",
        author="BankOps Engineering",
        subject="Technical Architecture & Design Document v1.4",
    )

    styles = make_styles()
    story = []

    # ── Title page (marked so footer is skipped) ──────────────────────────
    story += build_title_page(styles)

    # ── Table of Contents ─────────────────────────────────────────────────
    story += build_toc(styles)

    # ── Sections ──────────────────────────────────────────────────────────
    story += build_section1(styles)
    story.append(Spacer(1, 0.4 * cm))
    story += build_section2(styles)
    story.append(Spacer(1, 0.4 * cm))
    story += build_section3(styles)
    story.append(PageBreak())

    story += build_section4(styles)
    story.append(Spacer(1, 0.4 * cm))
    story += build_section5(styles)
    story.append(PageBreak())

    story += build_section6(styles)
    story.append(Spacer(1, 0.4 * cm))
    story += build_section7(styles)
    story.append(PageBreak())

    story += build_section8(styles)
    story.append(PageBreak())

    story += build_section9(styles)
    story.append(PageBreak())

    story += build_section10(styles)
    story.append(Spacer(1, 0.4 * cm))
    story += build_section11(styles)
    story.append(PageBreak())

    story += build_section12(styles)

    # ── Build with footer canvas ──────────────────────────────────────────
    # We mark state manually: title page = page 1 (no footer)
    def on_page(canvas_obj, doc_obj):
        # page 1 is title — skip footer
        if canvas_obj._pageNumber > 1:
            page_w, _ = A4
            margin = 2 * cm
            y = 1.2 * cm
            canvas_obj.saveState()
            canvas_obj.setStrokeColor(NAVY_LIGHT)
            canvas_obj.setLineWidth(0.5)
            canvas_obj.line(margin, y + 10, page_w - margin, y + 10)
            canvas_obj.setFont("Helvetica", 8)
            canvas_obj.setFillColor(NAVY_LIGHT)
            canvas_obj.drawString(
                margin, y,
                "BankOps — Technical Architecture & Design Document  |  Confidential"
            )
            canvas_obj.drawRightString(
                page_w - margin, y,
                f"Page {canvas_obj._pageNumber - 1}"
            )
            canvas_obj.restoreState()

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(f"PDF generated successfully: {OUTPUT_PATH}")


if __name__ == "__main__":
    build_pdf()

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "bankops.db"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=30000")
    return conn


def init_db() -> None:
    conn = get_conn()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id          TEXT PRIMARY KEY,
            timestamp   TEXT NOT NULL,
            account_id  TEXT NOT NULL,
            amount      REAL NOT NULL,
            tx_type     TEXT NOT NULL,
            description TEXT,
            ingested_at TEXT NOT NULL
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS flagged_transactions (
            id               TEXT PRIMARY KEY,
            tx_id            TEXT NOT NULL,
            timestamp        TEXT NOT NULL,
            account_id       TEXT NOT NULL,
            amount           REAL NOT NULL,
            tx_type          TEXT NOT NULL,
            score            REAL NOT NULL,
            reason           TEXT NOT NULL,
            severity         TEXT NOT NULL,
            detection_method TEXT NOT NULL,
            flagged_at       TEXT NOT NULL
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS pipeline_runs (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            run_at           TEXT NOT NULL,
            status           TEXT NOT NULL,
            records_ingested INTEGER DEFAULT 0,
            records_flagged  INTEGER DEFAULT 0,
            duration_ms      INTEGER DEFAULT 0,
            error            TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id           TEXT PRIMARY KEY,
            name         TEXT NOT NULL,
            generated_at TEXT NOT NULL,
            file_path    TEXT,
            recipients   TEXT,
            status       TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()

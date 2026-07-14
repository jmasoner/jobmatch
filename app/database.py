import json
import sqlite3
from datetime import datetime, timezone
from typing import Any

from .config import DB_PATH


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                job_title TEXT,
                company TEXT,
                jd_text TEXT NOT NULL,
                match_score INTEGER,
                match_json TEXT NOT NULL,
                suggestions_json TEXT NOT NULL,
                notes TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                company TEXT NOT NULL,
                job_title TEXT NOT NULL,
                application_url TEXT,
                jd_text TEXT,
                analysis_id INTEGER,
                baseline_score INTEGER,
                tailored_score INTEGER,
                status TEXT NOT NULL DEFAULT 'draft',
                applied_at TEXT,
                last_email_at TEXT,
                notes TEXT,
                resume_file TEXT,
                expected_ote TEXT,
                priority INTEGER DEFAULT 0,
                hiring_manager_name TEXT,
                hiring_manager_email TEXT,
                hiring_manager_linkedin TEXT,
                rejection_reason TEXT,
                postmortem_json TEXT,
                FOREIGN KEY (analysis_id) REFERENCES analyses(id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS email_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_id INTEGER,
                subject TEXT,
                sender TEXT,
                received_at TEXT,
                classification TEXT,
                body_snippet TEXT,
                raw_message_id TEXT,
                FOREIGN KEY (application_id) REFERENCES applications(id)
            )
        """)


def save_analysis(
    jd_text: str,
    match_data: dict[str, Any],
    suggestions_data: dict[str, Any],
    job_title: str | None = None,
    company: str | None = None,
    notes: str | None = None,
) -> int:
    with _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO analyses
            (created_at, job_title, company, jd_text, match_score, match_json, suggestions_json, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                job_title,
                company,
                jd_text,
                match_data.get("score"),
                json.dumps(match_data),
                json.dumps(suggestions_data),
                notes,
            ),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_analyses(limit: int = 20) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT id, created_at, job_title, company, match_score
            FROM analyses ORDER BY id DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_analysis(analysis_id: int) -> dict[str, Any] | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
    if not row:
        return None
    data = dict(row)
    data["match_json"] = json.loads(data["match_json"])
    data["suggestions_json"] = json.loads(data["suggestions_json"])
    return data
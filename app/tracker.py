import json
import re
from datetime import datetime, timezone
from typing import Any

from .database import _connect

STATUSES = (
    "draft",
    "applied",
    "verification_pending",
    "acknowledged",
    "screening",
    "interview",
    "offer",
    "rejected",
    "withdrawn",
    "ghosted",
)


def _normalize_company(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (name or "").lower())


def find_application(company: str, job_title: str | None = None) -> dict[str, Any] | None:
    norm = _normalize_company(company)
    if not norm:
        return None
    for app in list_applications(200):
        if _normalize_company(app.get("company", "")) != norm:
            continue
        if job_title and app.get("job_title", "").lower() != job_title.lower():
            continue
        return get_application(app["id"])
    return None


def upsert_application(
    *,
    company: str,
    job_title: str,
    application_url: str | None = None,
    jd_text: str | None = None,
    analysis_id: int | None = None,
    baseline_score: int | None = None,
    tailored_score: int | None = None,
    status: str = "draft",
    notes: str | None = None,
    resume_file: str | None = None,
    expected_ote: str | None = None,
) -> int:
    existing = find_application(company, job_title)
    if existing:
        updates: dict[str, Any] = {}
        if application_url:
            updates["application_url"] = application_url
        if tailored_score is not None:
            updates["tailored_score"] = tailored_score
        if baseline_score is not None:
            updates["baseline_score"] = baseline_score
        if status:
            updates["status"] = status
        if notes:
            updates["notes"] = notes
        if resume_file:
            updates["resume_file"] = resume_file
        if expected_ote:
            updates["expected_ote"] = expected_ote
        if updates:
            update_application(existing["id"], **updates)
        return existing["id"]

    return create_application(
        company=company,
        job_title=job_title,
        application_url=application_url,
        jd_text=jd_text,
        analysis_id=analysis_id,
        baseline_score=baseline_score,
        tailored_score=tailored_score,
        status=status,
        notes=notes,
        resume_file=resume_file,
        expected_ote=expected_ote,
    )


def create_application(
    *,
    company: str,
    job_title: str,
    application_url: str | None = None,
    jd_text: str | None = None,
    analysis_id: int | None = None,
    baseline_score: int | None = None,
    tailored_score: int | None = None,
    status: str = "draft",
    notes: str | None = None,
    resume_file: str | None = None,
    expected_ote: str | None = None,
) -> int:
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO applications (
                created_at, updated_at, company, job_title, application_url,
                jd_text, analysis_id, baseline_score, tailored_score, status,
                applied_at, notes, resume_file, expected_ote
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                now, now, company, job_title, application_url, jd_text,
                analysis_id, baseline_score, tailored_score, status,
                now if status in ("applied", "verification_pending") else None,
                notes, resume_file, expected_ote,
            ),
        )
        conn.commit()
        return int(cur.lastrowid)


def update_application(app_id: int, **fields: Any) -> bool:
    allowed = {
        "status", "notes", "tailored_score", "baseline_score", "hiring_manager_name",
        "hiring_manager_email", "hiring_manager_linkedin", "applied_at", "last_email_at",
        "rejection_reason", "postmortem_json", "expected_ote", "priority",
        "application_url", "resume_file",
    }
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return False
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    if updates.get("status") == "applied" and "applied_at" not in updates:
        updates["applied_at"] = updates["updated_at"]
    cols = ", ".join(f"{k} = ?" for k in updates)
    with _connect() as conn:
        conn.execute(
            f"UPDATE applications SET {cols} WHERE id = ?",
            (*updates.values(), app_id),
        )
        conn.commit()
    return True


def get_application(app_id: int) -> dict[str, Any] | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()
    if not row:
        return None
    data = dict(row)
    if data.get("postmortem_json"):
        data["postmortem_json"] = json.loads(data["postmortem_json"])
    return data


def list_applications(limit: int = 50) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT id, created_at, updated_at, company, job_title, status,
                   baseline_score, tailored_score, applied_at, last_email_at,
                   application_url, expected_ote, priority
            FROM applications ORDER BY updated_at DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def pipeline_summary() -> dict[str, Any]:
    apps = list_applications(200)
    by_status: dict[str, int] = {}
    for a in apps:
        by_status[a["status"]] = by_status.get(a["status"], 0) + 1
    active = sum(
        by_status.get(s, 0)
        for s in ("applied", "acknowledged", "screening", "interview", "verification_pending")
    )
    return {
        "total": len(apps),
        "active": active,
        "offers": by_status.get("offer", 0),
        "rejections": by_status.get("rejected", 0),
        "ghosted": by_status.get("ghosted", 0),
        "by_status": by_status,
    }


def list_email_events(limit: int = 30) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT e.*, a.company, a.job_title
            FROM email_events e
            LEFT JOIN applications a ON a.id = e.application_id
            ORDER BY e.id DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def log_email_event(
    application_id: int | None,
    subject: str,
    sender: str,
    received_at: str,
    classification: str,
    body_snippet: str,
    raw_message_id: str | None = None,
) -> int:
    with _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO email_events
            (application_id, subject, sender, received_at, classification, body_snippet, raw_message_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (application_id, subject, sender, received_at, classification, body_snippet[:2000], raw_message_id),
        )
        conn.commit()
        return int(cur.lastrowid)
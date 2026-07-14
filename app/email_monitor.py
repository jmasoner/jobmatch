"""Read job-related email via IMAP and classify responses."""
from __future__ import annotations

import email
import imaplib
import json
import re
from datetime import datetime, timedelta, timezone
from email.header import decode_header
from typing import Any

from .config import DATA_DIR
from .tracker import get_application, log_email_event, list_applications, update_application

CONFIG_PATH = DATA_DIR / "email_config.json"

IGNORE_SENDER_DOMAINS = (
    "fieldnation.com",
    "elegantthemes.com",
    "felina.com",
    "elvisandkresse.com",
    "lowes.com",
    "theladders.com",
    "jobscan.co",
    "mailchimp.com",
    "constantcontact.com",
)

IGNORE_SUBJECT_PATTERNS = (
    r"^new work:",
    r"work order \d+",
    r"field nation verification",
    r"newsletter",
    r"weekly:",
    r"unsubscribe",
    r"% off",
    r"new jobs posted",
)

CLASSIFICATION_RULES: list[tuple[str, list[str]]] = [
    ("rejected", [
        r"not moving forward", r"unfortunately", r"will not be proceeding",
        r"decided to pursue other", r"not selected", r"other candidates",
        r"position has been filled", r"regret to inform",
    ]),
    ("interview", [
        r"schedule.{0,40}interview", r"speak with you", r"phone screen",
        r"invite you to (?:an |a )?interview", r"interview with", r"meet with the team",
    ]),
    ("offer", [r"offer letter", r"pleased to offer", r"extend an offer"]),
    ("acknowledged", [
        r"thank you for (?:taking the time to )?apply",
        r"received your application",
        r"application has been received",
        r"thanks for your interest",
    ]),
    ("screening", [
        r"assessment", r"take-home", r"questionnaire",
        r"completed your application",
        r"security code for your application",
    ]),
]

_CODE_STOPWORDS = frozenset({
    "overflow", "security", "resubmit", "greenhou", "recruiti",
    "followin", "linkedin", "facebook", "twitter", "unsubscr",
})


def load_email_config() -> dict[str, Any] | None:
    if not CONFIG_PATH.exists():
        return None
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)


def _decode_header_value(value: str | None) -> str:
    if not value:
        return ""
    parts = decode_header(value)
    out = []
    for chunk, enc in parts:
        if isinstance(chunk, bytes):
            out.append(chunk.decode(enc or "utf-8", errors="replace"))
        else:
            out.append(chunk)
    return "".join(out)


def _extract_body(msg: email.message.Message) -> str:
    chunks: list[str] = []
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            if ctype not in ("text/plain", "text/html"):
                continue
            payload = part.get_payload(decode=True)
            if payload:
                chunks.append(payload.decode(errors="replace"))
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            chunks.append(payload.decode(errors="replace"))
    return "\n".join(chunks)


def _should_ignore(sender: str, subject: str) -> bool:
    sender_l = sender.lower()
    subject_l = subject.lower()
    if any(domain in sender_l for domain in IGNORE_SENDER_DOMAINS):
        return True
    return any(re.search(pat, subject_l, re.I) for pat in IGNORE_SUBJECT_PATTERNS)


def classify_email(subject: str, body: str, sender: str = "") -> str:
    if _should_ignore(sender, subject):
        return "other"

    text = f"{subject}\n{body}".lower()
    sender_l = sender.lower()

    if "greenhouse-mail" in sender_l or "no-reply@us.greenhouse" in sender_l:
        if re.search(r"security code", subject, re.I):
            return "screening"
        if re.search(r"thank you for|application has been received", text, re.I):
            return "acknowledged"

    for label, patterns in CLASSIFICATION_RULES:
        for pat in patterns:
            if re.search(pat, text, re.I):
                return label

    ats_markers = (
        r"greenhouse-mail", r"greenhouse\.io", r"jobs\.lever\.co",
        r"myworkdayjobs", r"icims\.com", r"taleo\.net",
    )
    if any(re.search(pat, text, re.I) for pat in ats_markers):
        return "job_related"
    if any(re.search(pat, sender_l, re.I) for pat in ats_markers):
        return "job_related"

    return "other"


def _normalize_company(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", name.lower())


def _match_application(subject: str, body: str, sender: str) -> int | None:
    apps = list_applications(100)
    hay = f"{subject} {body} {sender}".lower()
    best_id: int | None = None
    best_len = 0
    for app in apps:
        company = (app.get("company") or "").strip()
        if not company:
            continue
        norm = _normalize_company(company)
        if len(norm) < 3:
            continue
        if norm in _normalize_company(hay) or company.lower() in hay:
            if len(norm) > best_len:
                best_len = len(norm)
                best_id = app["id"]
        title = (app.get("job_title") or "").lower()
        if title and len(title) > 8 and title[:24] in hay:
            return app["id"]
    return best_id


def _connect_imap(cfg: dict[str, Any]) -> imaplib.IMAP4_SSL:
    imaplib._MAXLINE = 10_000_000
    host = cfg.get("imap_host", "imap.gmail.com")
    mail = imaplib.IMAP4_SSL(host)
    mail.login(cfg["email"], cfg["app_password"].replace(" ", ""))
    mail.select(cfg.get("mailbox", "INBOX"))
    return mail


def fetch_greenhouse_code(company: str = "", days_back: int = 3) -> dict[str, Any]:
    """Return latest 8-char Greenhouse verification code from inbox."""
    cfg = load_email_config()
    if not cfg:
        return {"ok": False, "error": "Email not configured"}

    since = (datetime.now() - timedelta(days=days_back)).strftime("%d-%b-%Y")
    company_term = company.strip()

    try:
        mail = _connect_imap(cfg)
        if company_term:
            status, data = mail.uid(
                "search", None,
                f'(SINCE {since} FROM "greenhouse" SUBJECT "{company_term}")',
            )
        else:
            status, data = mail.uid(
                "search", None,
                f'(SINCE {since} FROM "greenhouse" SUBJECT "Security code")',
            )
        ids = data[0].split() if status == "OK" and data and data[0] else []

        latest: dict[str, Any] | None = None
        for uid in reversed(ids):
            st, msg_data = mail.uid("fetch", uid, "(RFC822)")
            if st != "OK":
                continue
            msg = email.message_from_bytes(msg_data[0][1])
            subject = _decode_header_value(msg.get("Subject"))
            body = _extract_body(msg)
            codes = [
                c for c in re.findall(r"\b[A-Za-z0-9]{8}\b", body)
                if c.lower() not in _CODE_STOPWORDS
            ]
            if codes:
                latest = {
                    "code": codes[0],
                    "subject": subject,
                    "date": msg.get("Date", ""),
                    "uid": uid.decode() if isinstance(uid, bytes) else str(uid),
                }
                break

        mail.logout()
        if latest:
            return {"ok": True, **latest}
        return {"ok": False, "error": f"No Greenhouse code found in last {days_back} days"}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def scan_inbox(days_back: int = 14, max_messages: int = 80) -> dict[str, Any]:
    cfg = load_email_config()
    if not cfg:
        return {
            "ok": False,
            "error": f"Email not configured. Copy data/email_config.example.json to {CONFIG_PATH.name} and add credentials.",
            "processed": 0,
        }

    processed = 0
    matched = 0
    results: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    try:
        mail = _connect_imap(cfg)
        since = (datetime.now() - timedelta(days=days_back)).strftime("%d-%b-%Y")
        search_criteria = f"(SINCE {since})"
        status, data = mail.uid("search", None, search_criteria)
        if status != "OK" or not data[0]:
            status, data = mail.search(None, search_criteria)
        if status != "OK":
            return {"ok": False, "error": "IMAP search failed", "processed": 0}

        ids = data[0].split()
        for msg_id in reversed(ids[-max_messages:]):
            msg_key = msg_id.decode() if isinstance(msg_id, bytes) else str(msg_id)
            status, msg_data = mail.uid("fetch", msg_id, "(RFC822)")
            if status != "OK":
                status, msg_data = mail.fetch(msg_id, "(RFC822)")
            if status != "OK":
                continue

            msg = email.message_from_bytes(msg_data[0][1])
            subject = _decode_header_value(msg.get("Subject"))
            sender = _decode_header_value(msg.get("From"))
            date_hdr = msg.get("Date", "")
            body = _extract_body(msg)

            classification = classify_email(subject, body, sender)
            if classification == "other":
                continue

            if msg_key in seen_ids:
                continue
            seen_ids.add(msg_key)

            app_id = _match_application(subject, body, sender)
            event_id = log_email_event(
                application_id=app_id,
                subject=subject,
                sender=sender,
                received_at=date_hdr or datetime.now(timezone.utc).isoformat(),
                classification=classification,
                body_snippet=body[:500],
                raw_message_id=msg_key,
            )

            if app_id and classification in ("rejected", "interview", "offer", "acknowledged", "screening"):
                status_map = {
                    "rejected": "rejected",
                    "interview": "interview",
                    "offer": "offer",
                    "acknowledged": "acknowledged",
                    "screening": "screening",
                }
                new_status = status_map[classification]
                priority = {
                    "draft": 0, "applied": 1, "verification_pending": 2, "screening": 3,
                    "acknowledged": 4, "interview": 5, "offer": 6, "rejected": 7,
                    "withdrawn": 0, "ghosted": 0,
                }
                current = get_application(app_id)
                cur_status = (current or {}).get("status", "draft")
                if priority.get(new_status, 0) >= priority.get(cur_status, 0):
                    update_application(
                        app_id,
                        status=new_status,
                        last_email_at=datetime.now(timezone.utc).isoformat(),
                        rejection_reason=body[:1000] if classification == "rejected" else None,
                    )
                    matched += 1

            results.append({
                "event_id": event_id,
                "application_id": app_id,
                "classification": classification,
                "subject": subject,
                "sender": sender,
            })
            processed += 1

        mail.logout()
    except Exception as exc:
        return {"ok": False, "error": str(exc), "processed": processed, "results": results}

    return {"ok": True, "processed": processed, "matched": matched, "results": results}
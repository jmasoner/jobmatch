"""ATS detection and browser-assist launchers (Phase 2)."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .config import BASE_DIR
from .export import EXPORTS_DIR, build_export_basename

SCRIPTS_DIR = BASE_DIR / "scripts"
GREENHOUSE_SCRIPT = SCRIPTS_DIR / "greenhouse_apply.py"


def detect_ats(url: str) -> dict[str, Any]:
    url = (url or "").strip()
    if not url:
        return {"ats": "unknown", "supported": False, "assist": None}

    host = urlparse(url).netloc.lower()
    path = urlparse(url).path.lower()

    if "greenhouse.io" in host or "boards.greenhouse.io" in host:
        slug = ""
        m = re.search(r"/([^/]+)/jobs/", path)
        if m:
            slug = m.group(1)
        return {
            "ats": "greenhouse",
            "supported": True,
            "assist": "greenhouse_fill",
            "employer_slug": slug,
            "url": url,
        }
    if "jobs.lever.co" in host:
        return {"ats": "lever", "supported": False, "assist": None, "url": url, "note": "Lever auto-fill planned"}
    if "myworkdayjobs.com" in host or "wd5.myworkdayjobs.com" in host:
        return {"ats": "workday", "supported": False, "assist": None, "url": url, "note": "Workday auto-fill planned"}
    if "ashbyhq.com" in host:
        return {
            "ats": "ashby",
            "supported": False,
            "assist": None,
            "url": url,
            "note": "Ashby — open apply page and upload your package (auto-fill planned).",
        }

    return {"ats": "unknown", "supported": False, "assist": None, "url": url}


def find_export_resume(company: str | None = None, job_title: str | None = None) -> Path | None:
    if company or job_title:
        basename = build_export_basename(company, job_title)
        for ext in (".pdf", ".docx"):
            path = EXPORTS_DIR / f"{basename}{ext}"
            if path.exists():
                return path

    patterns = ["*.pdf", "*.docx"]
    hits: list[Path] = []
    for pat in patterns:
        hits.extend(EXPORTS_DIR.glob(pat))
    hits = [p for p in hits if "Cover_Letter" not in p.name and "application" not in p.name.lower()]
    if not hits:
        return None
    return max(hits, key=lambda p: p.stat().st_mtime)


def launch_greenhouse_fill(
    url: str,
    *,
    submit: bool = False,
    verification_code: str = "",
    headless: bool = False,
    company: str | None = None,
    job_title: str | None = None,
) -> dict[str, Any]:
    if not GREENHOUSE_SCRIPT.exists():
        return {"ok": False, "error": "greenhouse_apply.py not found"}

    resume = find_export_resume(company, job_title)
    if not resume:
        return {"ok": False, "error": "No exported resume in exports/. Build application package first."}

    python = sys.executable
    cmd = [
        python,
        str(GREENHOUSE_SCRIPT),
        "--url", url,
        "--resume", str(resume),
    ]
    if submit:
        cmd.append("--submit")
    if headless:
        cmd.append("--headless")
    if verification_code:
        cmd.extend(["--verification-code", verification_code.strip()])

    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(BASE_DIR),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        return {
            "ok": True,
            "pid": proc.pid,
            "message": "Greenhouse browser assist launched. Complete or verify the form in the opened browser window.",
            "resume": resume.name,
            "submit": submit,
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
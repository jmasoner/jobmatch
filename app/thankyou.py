"""Thank-you note drafts and hiring manager outreach (draft only — user sends)."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from docx import Document
from docx.shared import Pt

from .config import BASE_DIR
from .profile import load_profile
from .tracker import get_application

EXPORTS = BASE_DIR / "exports"


def research_prompts(company: str, job_title: str) -> dict[str, Any]:
    """Manual research checklist — automated LinkedIn scraping needs API/auth."""
    return {
        "company": company,
        "job_title": job_title,
        "search_steps": [
            f"LinkedIn: search '{company}' + '{job_title}' + 'hiring manager'",
            f"LinkedIn: search '{company}' + 'VP Sales' OR 'CRO' OR 'Head of Sales'",
            f"Company site: {company} leadership / about page",
            "Greenhouse/Lever posting: check if recruiter name is in confirmation email",
        ],
        "note": "Store hiring manager name/LinkedIn in the application tracker when found.",
    }


def build_thank_you_letter(
    application_id: int,
    *,
    hiring_manager_name: str | None = None,
    tone: str = "post_application",
    interview_highlight: str | None = None,
) -> tuple[str, Path]:
    app = get_application(application_id)
    if not app:
        raise ValueError("Application not found")

    profile = load_profile()
    contact = profile["contact"]
    company = app.get("company") or "the company"
    role = app.get("job_title") or "the role"
    name = contact["name"]["value"]
    hm = hiring_manager_name or "Hiring Team"

    if tone == "post_interview":
        opening = f"Thank you for the opportunity to interview for the {role} position at {company}."
        middle = interview_highlight or (
            "I enjoyed our conversation about enterprise account growth, cybersecurity solution sales, "
            "and how my background exceeding quota in complex B2B environments could support your team."
        )
    else:
        opening = f"Thank you for considering my application for the {role} role at {company}."
        middle = (
            "I applied because the role aligns closely with my track record in enterprise SaaS and "
            "cybersecurity sales — including Presidents Club recognition, $309M closed vs $6M quota, "
            "and leadership across banking, government, and distributed enterprise accounts. "
            "I would welcome the chance to discuss how I can contribute to your Northwest growth goals."
        )

    body = (
        f"Dear {hm},\n\n"
        f"{opening}\n\n"
        f"{middle}\n\n"
        f"I am enthusiastic about {company}'s mission and would value the opportunity "
        "to bring my enterprise sales discipline and technical fluency to your team.\n\n"
        "Thank you again for your time and consideration.\n\n"
        f"Best regards,\n{name}\n"
        f"{contact['email']['value']}\n"
        f"{contact['phone']['value']}"
    )

    safe = f"{name.replace(' ', '_')}_{company.replace(' ', '_')[:20]}_Thank_You.docx"
    path = EXPORTS / safe.replace("/", "_")
    doc = Document()
    for para in body.split("\n\n"):
        p = doc.add_paragraph(para)
        for run in p.runs:
            run.font.size = Pt(11)
    doc.save(path)
    return body, path
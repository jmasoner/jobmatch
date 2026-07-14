"""Post-mortem analysis when an application is rejected or stalls."""
from __future__ import annotations

import json
from typing import Any

from .matcher import analyze_job_description
from .profile import load_profile
from .tracker import get_application, update_application


def build_postmortem(
    application_id: int,
    rejection_email: str | None = None,
) -> dict[str, Any]:
    app = get_application(application_id)
    if not app:
        raise ValueError("Application not found")

    profile = load_profile()
    jd = app.get("jd_text") or ""
    baseline = app.get("baseline_score")
    tailored = app.get("tailored_score")

    match = analyze_job_description(jd) if jd else None
    missing = match.missing[:12] if match else []
    partial = match.partial[:8] if match else []

    inferred_gaps: list[str] = []
    jd_lower = jd.lower()
    if "pentest" in jd_lower or "offensive security" in jd_lower:
        inferred_gaps.append(
            "Role emphasizes offensive security/pentesting — your profile is enterprise cyber SALES, not pentest delivery. Target seller roles, not practitioner roles."
        )
    if tailored and tailored < 85:
        inferred_gaps.append(f"Tailored match score was {tailored}% — below your 85% target; resume may have been under-aligned.")
    if missing:
        inferred_gaps.append(f"Keyword gaps at apply time: {', '.join(missing[:8])}")

    email_insight = None
    if rejection_email:
        low = rejection_email.lower()
        if "experience" in low:
            email_insight = "Employer cited experience fit (generic)."
        elif "other candidates" in low:
            email_insight = "Standard 'other candidates' rejection — rarely specific; focus on volume + better targeting."
        else:
            email_insight = "No specific feedback in rejection text — typical for enterprise ATS."

    actions: list[str] = [
        "Prioritize Enterprise Sales / Account Director roles in SaaS, cybersecurity, UCaaS — not niche practitioner roles unless you have direct experience.",
        "Only apply when tailored score ≥ 85% after accept-all + rescore.",
        "Lead with quota metrics ($309M/$6M, 5× monthly, Presidents Club 16×) for sales-led JDs.",
    ]
    if "ciso" in jd_lower or "appsec" in jd_lower:
        actions.append(
            "For CISO/AppSec buyer roles: emphasize cybersecurity solution SALES to security leaders — do not imply hands-on pentesting."
        )
    if missing:
        actions.append(
            f"For similar roles, edit summary/bullets to honestly include: {', '.join(missing[:5])}"
        )

    report = {
        "application_id": application_id,
        "company": app.get("company"),
        "job_title": app.get("job_title"),
        "status": app.get("status"),
        "scores": {"baseline": baseline, "tailored": tailored},
        "inferred_gaps": inferred_gaps,
        "missing_keywords": missing,
        "partial_keywords": partial,
        "email_insight": email_insight,
        "recommended_actions": actions,
        "honest_limit": (
            "Employers rarely share real rejection reasons. This report infers from JD fit, "
            "your scores, and email wording — not from insider feedback."
        ),
    }

    update_application(application_id, postmortem_json=json.dumps(report))
    return report
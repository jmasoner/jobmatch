import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

from .config import BASE_DIR
from .draft import apply_accepted_changes
from .profile import load_profile

EXPORTS_DIR = BASE_DIR / "exports"


def _safe_filename_part(text: str) -> str:
    cleaned = re.sub(r"[^\w\s-]", "", text or "")
    cleaned = re.sub(r"\s+", "_", cleaned.strip())
    return cleaned[:60] or "Resume"


def build_export_basename(company: str | None, job_title: str | None) -> str:
    profile = load_profile()
    name = profile["contact"]["name"]["value"].replace(" ", "_")
    parts = [name]
    if company:
        parts.append(_safe_filename_part(company))
    if job_title:
        parts.append(_safe_filename_part(job_title))
    return "_".join(parts)


def _add_heading(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    run = p.add_run(text.upper())
    run.bold = True
    run.font.size = Pt(11)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)


def _add_body(doc: Document, text: str) -> None:
    p = doc.add_paragraph(text)
    p.paragraph_format.space_after = Pt(6)
    for run in p.runs:
        run.font.size = Pt(10.5)


def _add_bullet(doc: Document, text: str) -> None:
    p = doc.add_paragraph(text, style="List Bullet")
    p.paragraph_format.space_after = Pt(2)
    for run in p.runs:
        run.font.size = Pt(10.5)


def build_docx(
    accepted: list[dict[str, Any]],
    company: str | None = None,
    job_title: str | None = None,
) -> Path:
    profile = load_profile()
    draft = apply_accepted_changes(profile, accepted)
    contact = profile.get("contact", {})

    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    basename = build_export_basename(company, job_title)
    docx_path = EXPORTS_DIR / f"{basename}.docx"

    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.6)
    section.bottom_margin = Inches(0.6)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)

    name_p = doc.add_paragraph()
    name_run = name_p.add_run(contact.get("name", {}).get("value", ""))
    name_run.bold = True
    name_run.font.size = Pt(16)
    name_p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    for key in ("email", "phone", "location"):
        val = contact.get(key, {}).get("value", "")
        if val:
            p = doc.add_paragraph(val)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                run.font.size = Pt(10)

    if job_title:
        sub = doc.add_paragraph(job_title)
        sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in sub.runs:
            run.italic = True
            run.font.size = Pt(10.5)

    _add_body(doc, draft["summary"])

    if draft["highlights"]:
        _add_heading(doc, "Career Highlights")
        for item in draft["highlights"]:
            _add_bullet(doc, item)

    _add_heading(doc, "Experience")
    for role in draft["roles"]:
        bullets = [b for b in role.get("bullets", []) if b]
        if not bullets:
            continue
        dates = ""
        if role.get("start"):
            end = role.get("end", "Present")
            if end == "present":
                end = "Present"
            dates = f"{role['start']} – {end}"
        title_line = f"{role.get('title', '')} | {role.get('company', '')}"
        if role.get("location"):
            title_line += f" | {role['location']}"
        tp = doc.add_paragraph()
        tr = tp.add_run(title_line)
        tr.bold = True
        tr.font.size = Pt(10.5)
        if dates:
            dp = doc.add_paragraph(dates)
            for run in dp.runs:
                run.italic = True
                run.font.size = Pt(9.5)
        for bullet in bullets:
            _add_bullet(doc, bullet)

    _add_heading(doc, "Education")
    for edu in draft["education"]:
        inst = doc.add_paragraph(edu.get("institution", ""))
        for run in inst.runs:
            run.bold = True
            run.font.size = Pt(10.5)
        _add_body(doc, edu.get("degree", ""))

    if profile.get("certifications"):
        _add_heading(doc, "Certifications")
        _add_body(doc, "; ".join(profile["certifications"]))

    doc.save(docx_path)
    return docx_path


def build_pdf(docx_path: Path) -> Path | None:
    pdf_path = docx_path.with_suffix(".pdf")
    try:
        from docx2pdf import convert
        convert(str(docx_path), str(pdf_path))
        if pdf_path.exists():
            return pdf_path
    except Exception:
        return None
    return None


def build_cover_letter(
    accepted: list[dict[str, Any]],
    company: str | None,
    job_title: str | None,
    jd_excerpt: str = "",
) -> Path:
    profile = load_profile()
    contact = profile.get("contact", {})
    draft = apply_accepted_changes(profile, accepted)
    basename = build_export_basename(company, job_title)
    path = EXPORTS_DIR / f"{basename}_Cover_Letter.docx"

    company_name = company or "your organization"
    role_name = job_title or "the role"

    doc = Document()
    today = datetime.now().strftime("%B %d, %Y")
    _add_body(doc, today)
    doc.add_paragraph()
    _add_body(doc, f"Re: {role_name}")
    doc.add_paragraph()
    _add_body(
        doc,
        f"Dear Hiring Team at {company_name},\n\n"
        f"I am applying for the {role_name} position. "
        f"{draft['summary'][:500].strip()}\n\n"
        "My background spans engineering, product and project leadership, and enterprise "
        "sales — with consistent quota over-attainment and deep experience selling "
        "cybersecurity, SaaS, cloud, and managed solutions to enterprise accounts.\n\n"
        "I would welcome the opportunity to discuss how my track record sourcing, advancing, "
        "and closing complex deals can support your growth goals.\n\n"
        "Sincerely,\n"
        f"{contact.get('name', {}).get('value', '')}\n"
        f"{contact.get('email', {}).get('value', '')}\n"
        f"{contact.get('phone', {}).get('value', '')}",
    )
    doc.save(path)
    return path


def build_application_package(
    accepted: list[dict[str, Any]],
    company: str | None,
    job_title: str | None,
    application_url: str | None = None,
    tailored_score: int | None = None,
) -> dict[str, Any]:
    profile = load_profile()
    contact = profile.get("contact", {})
    docx_path = build_docx(accepted, company, job_title)
    pdf_path = build_pdf(docx_path)
    cover_path = build_cover_letter(accepted, company, job_title)

    basename = build_export_basename(company, job_title)
    zip_path = EXPORTS_DIR / f"{basename}_Application_Package.zip"

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "candidate": {
            "name": contact.get("name", {}).get("value"),
            "email": contact.get("email", {}).get("value"),
            "phone": contact.get("phone", {}).get("value"),
            "location": contact.get("location", {}).get("value"),
        },
        "job": {"company": company, "title": job_title, "application_url": application_url},
        "tailored_score": tailored_score,
        "files": {
            "resume_docx": docx_path.name,
            "resume_pdf": pdf_path.name if pdf_path else None,
            "cover_letter_docx": cover_path.name,
        },
        "next_steps": [
            "Upload resume PDF or DOCX to the employer application page.",
            "Upload or paste the cover letter if requested.",
            "For Greenhouse URLs: use Browser Assist in JobMatch to auto-fill the form.",
            "Review every field before submitting — custom questions vary by employer.",
        ],
    }

    import json
    manifest_path = EXPORTS_DIR / f"{basename}_application.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(docx_path, docx_path.name)
        zf.write(cover_path, cover_path.name)
        zf.write(manifest_path, manifest_path.name)
        if pdf_path and pdf_path.exists():
            zf.write(pdf_path, pdf_path.name)

    return {
        "docx_path": str(docx_path),
        "pdf_path": str(pdf_path) if pdf_path else None,
        "cover_letter_path": str(cover_path),
        "zip_path": str(zip_path),
        "manifest": manifest,
        "basename": basename,
    }
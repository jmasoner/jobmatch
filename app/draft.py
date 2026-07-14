from typing import Any

from .profile import load_profile
from .validator import validate_tailored_text


def _role_map(profile: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {r["id"]: r for r in profile.get("roles", [])}


def apply_accepted_changes(
    profile: dict[str, Any],
    accepted: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build tailored resume structure from master profile + user-accepted edits."""
    roles = profile.get("roles", [])
    role_bullets: dict[str, list[str]] = {
        r["id"]: list(r.get("bullets_canonical", [])) for r in roles
    }
    summary = profile.get("summary_canonical", "")
    highlights: list[str] = []

    for item in accepted:
        section = item.get("section")
        text = (item.get("text") or "").strip()
        if not text or section == "gaps":
            continue
        if section == "summary":
            summary = text
        elif section == "highlight":
            highlights.append(text)
        elif section == "experience":
            role_id = item.get("role_id")
            original = item.get("original", "")
            if role_id and role_id in role_bullets:
                bullets = role_bullets[role_id]
                if original and original in bullets:
                    idx = bullets.index(original)
                    bullets[idx] = text
                elif bullets:
                    bullets[0] = text
                else:
                    bullets.append(text)

    return {
        "summary": summary,
        "highlights": highlights,
        "roles": [
            {
                "id": r["id"],
                "company": r.get("company"),
                "title": r.get("title"),
                "location": r.get("location"),
                "start": r.get("start"),
                "end": r.get("end"),
                "bullets": role_bullets.get(r["id"], []),
            }
            for r in roles
        ],
        "education": profile.get("education", []),
        "certifications": profile.get("certifications", []),
    }


def tailored_corpus(profile: dict[str, Any], accepted: list[dict[str, Any]]) -> str:
    draft = apply_accepted_changes(profile, accepted)
    parts: list[str] = [draft["summary"], *draft["highlights"]]
    for role in draft["roles"]:
        parts.append(f"{role.get('title', '')} {role.get('company', '')}")
        parts.extend(role.get("bullets", []))
    for edu in draft["education"]:
        parts.append(f"{edu.get('institution', '')} {edu.get('degree', '')}")
    parts.extend(profile.get("skills", {}).get("canonical", []))
    parts.extend(profile.get("certifications", []))
    return " ".join(p for p in parts if p)


def format_draft_preview(
    profile: dict[str, Any],
    accepted: list[dict[str, Any]],
) -> tuple[str, dict[str, Any]]:
    draft = apply_accepted_changes(profile, accepted)
    lines: list[str] = []

    contact = profile.get("contact", {})
    lines.append(contact.get("name", {}).get("value", ""))
    lines.append(contact.get("email", {}).get("value", ""))
    lines.append(contact.get("phone", {}).get("value", ""))
    lines.append(contact.get("location", {}).get("value", ""))
    lines.append("")
    lines.append("SUMMARY")
    lines.append(draft["summary"])
    lines.append("")

    if draft["highlights"]:
        lines.append("CAREER HIGHLIGHTS")
        for h in draft["highlights"]:
            lines.append(f"• {h}")
        lines.append("")

    lines.append("EXPERIENCE")
    for role in draft["roles"]:
        if not any(role.get("bullets")):
            continue
        dates = ""
        if role.get("start"):
            dates = f"{role['start']} – {role.get('end', 'Present')}"
        lines.append(f"{role.get('title', '')} | {role.get('company', '')} | {dates}")
        for bullet in role.get("bullets", []):
            lines.append(f"• {bullet}")
        lines.append("")

    lines.append("EDUCATION")
    for edu in draft["education"]:
        lines.append(edu.get("institution", ""))
        lines.append(edu.get("degree", ""))
    lines.append("")

    validation = validate_tailored_text(tailored_corpus(profile, accepted))
    return "\n".join(lines).strip(), validation
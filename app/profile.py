import json
import re
from functools import lru_cache
from typing import Any

from .config import PROFILE_PATH


@lru_cache(maxsize=1)
def load_profile() -> dict[str, Any]:
    with open(PROFILE_PATH, encoding="utf-8") as f:
        return json.load(f)


def profile_text_corpus(profile: dict[str, Any]) -> str:
    parts: list[str] = [profile.get("summary_canonical", "")]
    for edu in profile.get("education", []):
        parts.append(f"{edu.get('institution', '')} {edu.get('degree', '')}")
    for role in profile.get("roles", []):
        parts.append(f"{role.get('title', '')} {role.get('company', '')}")
        parts.extend(role.get("bullets_canonical", []))
    for ach in profile.get("verified_achievements", []):
        parts.append(ach.get("description", ""))
        parts.extend(ach.get("export_phrases", []))
    parts.extend(profile.get("skills", {}).get("canonical", []))
    parts.extend(profile.get("certifications", []))
    return " ".join(p for p in parts if p).lower()


def locked_entities(profile: dict[str, Any]) -> dict[str, list[str]]:
    education = [
        edu["institution"]
        for edu in profile.get("education", [])
        if edu.get("institution")
    ]
    forbidden = []
    for edu in profile.get("education", []):
        forbidden.extend(edu.get("forbidden_substitutions", []))
    companies = [r["company"] for r in profile.get("roles", []) if r.get("company")]
    return {
        "education": education,
        "forbidden_education": [f for f in forbidden if f != "any institution not listed here"],
        "companies": companies,
    }


def achievement_by_tags(profile: dict[str, Any], tags: set[str]) -> list[dict[str, Any]]:
    scored = []
    for ach in profile.get("verified_achievements", []):
        ach_tags = set(ach.get("tags", []))
        overlap = len(tags & ach_tags)
        if overlap:
            scored.append((overlap, ach))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [a for _, a in scored]
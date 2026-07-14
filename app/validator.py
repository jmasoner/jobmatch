import re
from typing import Any

from .profile import load_profile, locked_entities


def validate_tailored_text(text: str) -> dict[str, Any]:
    profile = load_profile()
    entities = locked_entities(profile)
    violations: list[str] = []
    warnings: list[str] = []

    for forbidden in entities["forbidden_education"]:
        if forbidden.lower() in text.lower():
            violations.append(f"Forbidden education reference: {forbidden}")

    text_lower = text.lower()
    for edu in entities["education"]:
        if edu.lower() not in text_lower:
            continue

    suspicious_schools = ["mit", "stanford", "harvard", "yale", "caltech", "berkeley"]
    for school in suspicious_schools:
        if school in text_lower and not any(school in e.lower() for e in entities["education"]):
            violations.append(f"Unverified education institution: {school}")

    dollar_amounts = re.findall(r"\$[\d,]+[kKmM]?(?:\+)?", text)
    known_amounts = set()
    for ach in profile.get("verified_achievements", []):
        metrics = ach.get("metrics", {})
        for val in metrics.values():
            if isinstance(val, (int, float)) and val >= 1000:
                known_amounts.add(val)

    for amount in dollar_amounts:
        digits = re.sub(r"[^\d]", "", amount)
        if digits and len(digits) >= 5:
            num = int(digits)
            if not any(abs(num - k) / max(k, 1) < 0.15 for k in known_amounts):
                warnings.append(f"Unverified large dollar amount in text: {amount}")

    return {
        "valid": len(violations) == 0,
        "violations": violations,
        "warnings": warnings,
    }
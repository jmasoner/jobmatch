import json
from typing import Any

import httpx

from .config import OLLAMA_MODEL, OLLAMA_URL
from .matcher import MatchResult
from .profile import load_profile
from .validator import validate_tailored_text

ROLE_ORDER = {
    "cybersecurity_enterprise": [
        "role_abundant_iot", "role_teksetra", "role_bullseye", "role_fourg",
        "role_ai_kinetic", "role_earthlink", "role_newedge", "role_bmi",
    ],
    "sales_leadership": [
        "role_abundant_iot", "role_ai_kinetic", "role_teksetra", "role_fourg",
        "role_bullseye", "role_earthlink", "role_newedge", "role_bmi",
    ],
    "channel": [
        "role_teksetra", "role_bullseye", "role_abundant_iot", "role_ai_kinetic",
        "role_fourg", "role_earthlink", "role_newedge", "role_bmi",
    ],
    "product_pm": [
        "role_newedge", "role_abundant_iot", "role_teksetra", "role_fourg",
        "role_bullseye", "role_earthlink", "role_ai_kinetic", "role_bmi",
    ],
    "engineering": [
        "role_bmi", "role_newedge", "role_fourg", "role_abundant_iot",
        "role_teksetra", "role_earthlink", "role_bullseye", "role_ai_kinetic",
    ],
}


def _strengthen_bullet(bullet: str, missing_terms: list[str], emphasis: str = "") -> str:
    strengthened = bullet.strip()
    if not strengthened.endswith("."):
        strengthened += "."
    replacements = [
        ("Led ", "Directed "),
        ("Helped ", "Drove "),
        ("Supported ", "Accelerated "),
        ("Developed ", "Designed and deployed "),
        ("Built ", "Built and scaled "),
    ]
    for old, new in replacements:
        if strengthened.startswith(old):
            strengthened = new + strengthened[len(old):]
            break
    if emphasis == "cybersecurity_enterprise":
        if "cybersecurity" not in strengthened.lower() and any(
            k in strengthened.lower() for k in ("security", "network", "managed", "cloud", "saas")
        ):
            strengthened = strengthened.rstrip(".") + (
                ", supporting enterprise security and SaaS solution sales to technical buyers."
            )
    return strengthened


def _achievement_bullet(ach: dict[str, Any]) -> str | None:
    if ach.get("export_phrases"):
        return ach["export_phrases"][0]
    desc = ach.get("description", "")
    metrics = ach.get("metrics", {})
    company = ach.get("company", "")
    if ach["id"] == "quota_monthly_peak":
        q = metrics.get("quota_monthly_usd", 0)
        a = metrics.get("actual_monthly_usd", 0)
        ratio = metrics.get("attainment_ratio", 0)
        return (
            f"Exceeded monthly sales quota by {ratio:.0f}x at {company}, "
            f"delivering ${a // 1000}K/month against a ${q // 1000}K assigned quota."
        )
    if "growth_percent" in metrics:
        return f"Drove {metrics['growth_percent']}% growth — {desc}."
    if "contract_value_usd" in metrics:
        m = metrics["contract_value_usd"]
        return f"Negotiated and closed ${m // 1_000_000}M+ in enterprise contracts — {desc}."
    if company:
        return f"{desc} ({company})."
    return desc or None


def generate_suggestions(
    jd_text: str,
    match: MatchResult,
    use_llm: bool = False,
) -> dict[str, Any]:
    profile = load_profile()
    order = ROLE_ORDER.get(match.emphasis, ROLE_ORDER["sales_leadership"])
    roles_by_id = {r["id"]: r for r in profile.get("roles", [])}

    summary_variants = {
        "cybersecurity_enterprise": (
            "Enterprise Account Director and sales leader with 22+ years selling SaaS, "
            "cybersecurity, cloud, UCaaS, and managed solutions to enterprise accounts. "
            "Engages C-level, security, and engineering buyers in complex, multi-stakeholder "
            "deals across banking, government, SLED, and distributed enterprises. "
            "Proven record exceeding sales targets — $309M closed vs $6M quota, Presidents Club "
            "16x, and 5x monthly quota attainment. Combines strategic account planning with "
            "tactical execution, rigorous pipeline hygiene, and partner-led growth."
        ),
        "sales_leadership": (
            f"{profile.get('summary_canonical', '')} "
            "Known for quota excellence including 5x monthly attainment and Presidents Club recognition."
        ),
        "channel": (
            f"{profile.get('summary_canonical', '')} "
            "Deep channel and banking/financial institution expertise with national program leadership."
        ),
        "product_pm": (
            f"{profile['career_arc']['summary']}. "
            "Combines engineering credibility with product, project, and revenue leadership."
        ),
        "engineering": (
            f"{profile['career_arc']['summary']}. "
            "Built networks, ISPs, and enterprise infrastructure before leading national sales organizations."
        ),
    }

    suggestions: list[dict[str, Any]] = []
    used_achievements: set[str] = set()
    sug_idx = 0

    def add_suggestion(**kwargs: Any) -> None:
        nonlocal sug_idx
        acceptable = kwargs.pop("acceptable", kwargs.get("section") != "gaps")
        suggestions.append({
            "id": f"sug_{sug_idx}",
            "acceptable": acceptable,
            **kwargs,
        })
        sug_idx += 1

    add_suggestion(
        section="summary",
        original=profile.get("summary_canonical", ""),
        suggested=summary_variants.get(match.emphasis, profile.get("summary_canonical", "")),
        reason=f"Emphasis adjusted for {match.emphasis.replace('_', ' ')} role",
        achievement_ids=[],
    )

    for ach in match.relevant_achievements:
        if ach["id"] in used_achievements:
            continue
        bullet = _achievement_bullet(ach)
        if bullet:
            add_suggestion(
                section="highlight",
                role_id=ach.get("role_id"),
                original=ach.get("description", ""),
                suggested=bullet,
                reason="Verified achievement matched to JD priorities",
                achievement_ids=[ach["id"]],
            )
            used_achievements.add(ach["id"])

    cyber_bullet_overrides = {
        "role_abundant_iot": (
            "Lead enterprise account sales across government, SLED, and commercial accounts, "
            "selling cybersecurity, cloud, networking, IoT, and UCaaS. Conduct account research, "
            "prospect net-new logos, and build multi-threaded engagement with security, IT, and "
            "engineering buyers; expanded pipeline from $0 to $830M in two years."
        ),
        "role_teksetra": (
            "Directed national enterprise and channel sales of cybersecurity, managed services, "
            "UCaaS, and SD-WAN to banking and financial institution accounts. Balanced strategic "
            "account planning with tactical execution; maintained forecasting accuracy, pipeline "
            "hygiene, and partner-led pipeline creation."
        ),
        "role_bullseye": (
            "Directed 12 sales professionals selling SaaS, cybersecurity, managed services, and "
            "cloud solutions to enterprise accounts. Exceeded sales targets with 5x monthly quota "
            "attainment ($300K vs $60K); negotiated complex deals and drove 27% revenue growth."
        ),
    }

    for role_id in order[:5]:
        role = roles_by_id.get(role_id)
        if not role:
            continue
        bullets = role.get("bullets_canonical", [])
        if not bullets:
            continue
        top_bullet = bullets[0]
        if match.emphasis == "cybersecurity_enterprise" and role_id in cyber_bullet_overrides:
            suggested = cyber_bullet_overrides[role_id]
        else:
            suggested = _strengthen_bullet(top_bullet, match.missing, match.emphasis)
        add_suggestion(
            section="experience",
            role_id=role_id,
            company=role.get("company"),
            title=role.get("title"),
            original=top_bullet,
            suggested=suggested,
            reason=f"Top bullet prioritized for {match.emphasis.replace('_', ' ')} emphasis",
            achievement_ids=[],
        )

    if match.missing:
        bridge_lines = []
        for term in match.missing[:5]:
            if term in ("mit",):
                continue
            bridge_lines.append(
                f"JD requests '{term}' — consider mirroring this term only if you can defend it in interview."
            )
        if bridge_lines:
            add_suggestion(
                section="gaps",
                original=", ".join(match.missing[:10]),
                suggested=" ".join(bridge_lines),
                reason="Keyword gaps — do not invent; reframe existing experience where honest",
                achievement_ids=[],
                acceptable=False,
            )

    llm_note = None
    if use_llm:
        llm_note = _try_llm_enhance(jd_text, suggestions[:6])

    all_text = " ".join(s["suggested"] for s in suggestions)
    validation = validate_tailored_text(all_text)

    return {
        "suggestions": suggestions,
        "validation": validation,
        "llm_note": llm_note,
        "emphasis": match.emphasis,
    }


def _try_llm_enhance(jd_text: str, suggestions: list[dict[str, Any]]) -> str | None:
    profile = load_profile()
    facts = {
        "education": profile.get("education"),
        "achievements": [
            {
                "id": a["id"],
                "description": a.get("description"),
                "metrics": a.get("metrics"),
                "company": a.get("company"),
            }
            for a in profile.get("verified_achievements", [])
        ],
        "embellishment_rules": profile.get("embellishment_rules"),
    }
    prompt = (
        "You are a resume tailoring assistant. Use ONLY these verified facts. "
        "Do not invent schools, companies, dates, or metrics. "
        f"FACTS: {json.dumps(facts)[:6000]}\n\n"
        f"JOB DESCRIPTION (excerpt): {jd_text[:2000]}\n\n"
        "Write 2-3 improved resume bullets as plain text lines. No markdown."
    )
    try:
        with httpx.Client(timeout=45.0) as client:
            resp = client.post(
                f"{OLLAMA_URL}/api/generate",
                json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("response", "").strip() or None
    except Exception:
        return None
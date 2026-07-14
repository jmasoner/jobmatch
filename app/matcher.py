import re
from dataclasses import dataclass, field
from typing import Any

from .profile import achievement_by_tags, load_profile, profile_text_corpus

JD_NOISE_TERMS = {
    "benefits", "opportunities", "mentorship", "compensation", "equity", "401", "401k",
    "pension", "medical", "dental", "vision", "insurance", "stipends", "wellness",
    "parental", "attractive", "generous", "program", "options", "location", "ladders",
    "overview", "description", "less", "show", "full", "job", "qualifications",
    "responsibilities", "enhance", "collaborative", "commitment", "behavior", "mindset",
    "spirit", "ownership", "proactively", "scale", "building", "learning", "curious",
    "approaches", "evolving", "leverage", "tools", "data", "insights", "effectively",
    "cobalt", "pentesting", "offensive", "security solutions",
}

SEMANTIC_PARTIALS = {
    "cisos": ["c-level", "cybersecurity", "security"],
    "appsec": ["cybersecurity", "security", "application"],
    "saas": ["saas", "managed services", "cloud"],
    "enterprise accounts": ["enterprise", "account"],
    "strategic accounts": ["enterprise", "strategic"],
    "forecasting": ["salesforce", "forecast", "pipeline"],
    "pipeline hygiene": ["pipeline", "six sigma", "process"],
    "territory": ["national", "regional", "channel"],
    "accountability": ["presidents club", "quota", "targets"],
    "automation": ["iot", "ai", "six sigma"],
    "engineering buyers": ["engineering", "sales engineer", "technical"],
    "complex deals": ["enterprise", "closing", "107m", "contracts"],
    "exceeding sales targets": ["quota", "presidents club", "exceeding"],
    "financial services": ["banking", "financial"],
}

STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with",
    "by", "from", "as", "is", "are", "was", "were", "be", "been", "being", "have", "has",
    "had", "do", "does", "did", "will", "would", "could", "should", "may", "might", "must",
    "shall", "can", "need", "our", "your", "their", "this", "that", "these", "those", "it",
    "its", "we", "you", "they", "he", "she", "them", "his", "her", "who", "which", "what",
    "when", "where", "why", "how", "all", "each", "every", "both", "few", "more", "most",
    "other", "some", "such", "no", "nor", "not", "only", "own", "same", "so", "than", "too",
    "very", "just", "also", "into", "over", "after", "before", "between", "through", "during",
    "about", "against", "including", "within", "without", "along", "across", "able", "work",
    "working", "role", "position", "job", "company", "team", "experience", "years", "year",
    "required", "preferred", "qualifications", "responsibilities", "description", "candidate",
    "candidates", "skills", "skill", "ability", "abilities", "strong", "excellent", "proven",
}

SKILL_ALIASES = {
    "ucaas": ["unified communications", "uc", "unified comms"],
    "ccaas": ["contact center", "contact centre"],
    "sd-wan": ["sdwan", "sd wan"],
    "voip": ["voice over ip", "voice"],
    "iot": ["internet of things"],
    "b2b": ["business to business"],
    "meddpicc": ["meddicc", "meddpic"],
    "crm": ["salesforce"],
    "cyber security": ["cybersecurity"],
    "project management": ["pm", "pmp"],
}


@dataclass
class MatchResult:
    score: int
    matched: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    partial: list[str] = field(default_factory=list)
    relevant_achievements: list[dict[str, Any]] = field(default_factory=list)
    emphasis: str = "sales_leadership"


def tokenize(text: str) -> set[str]:
    text = text.lower()
    text = re.sub(r"[^a-z0-9+#/&\-\s]", " ", text)
    tokens = set()
    for raw in text.split():
        word = raw.strip("-/")
        if len(word) < 2 or word in STOPWORDS:
            continue
        tokens.add(word)
    return tokens


def extract_phrases(jd: str) -> list[str]:
    phrases: list[str] = []
    patterns = [
        r"\b(?:salesforce|servicenow|hubspot|zoho)\b",
        r"\b(?:ucaas|ccaas|voip|sd-?wan|mpls|vpn|iot|saas|paas|iaas)\b",
        r"\b(?:cybersecurity|cyber security|appsec|app sec|ciso|cloud|aws|azure|gcp)\b",
        r"\b(?:enterprise account|strategic account|territory plan|pipeline hygiene)\b",
        r"\b(?:managed services|managed it|msp)\b",
        r"\b(?:six sigma|meddpicc|meddicc|sandler)\b",
        r"\b(?:channel sales|enterprise sales|account executive|quota)\b",
        r"\b(?:project management|product management|stakeholder)\b",
        r"\b(?:banking|financial services|fintech|sled|government)\b",
        r"\b(?:managed services|managed it|msp)\b",
        r"\b(?:c-level|executive|director|vice president|vp)\b",
        r"\b(?:networking|telecom|telecommunications|wireless|5g|4g)\b",
        r"\b(?:presidents club|quota attainment|pipeline)\b",
        r"\b(?:f5|fortinet|cisco|vmware|sonicwall)\b",
    ]
    lower = jd.lower()
    for pat in patterns:
        for m in re.finditer(pat, lower, re.I):
            phrase = m.group(0).strip().lower()
            if phrase not in phrases:
                phrases.append(phrase)
    return phrases


def expand_aliases(term: str) -> set[str]:
    variants = {term}
    for key, aliases in SKILL_ALIASES.items():
        if term == key or term in aliases:
            variants.add(key)
            variants.update(aliases)
    return variants


def term_in_corpus(term: str, corpus: str) -> bool:
    for variant in expand_aliases(term):
        if variant in corpus:
            return True
        if " " not in variant and re.search(rf"\b{re.escape(variant)}\b", corpus):
            return True
    return False


def semantic_partial_match(term: str, corpus: str) -> bool:
    hints = SEMANTIC_PARTIALS.get(term.lower(), [])
    return sum(1 for h in hints if h in corpus) >= max(1, len(hints) - 1)


def is_scorable_term(term: str) -> bool:
    norm = term.lower().strip()
    if norm in STOPWORDS or norm in JD_NOISE_TERMS:
        return False
    if len(norm) < 3:
        return False
    if norm.isdigit():
        return False
    return True


def detect_emphasis(jd: str) -> str:
    lower = jd.lower()
    scores = {
        "sales_leadership": len(re.findall(
            r"quota|revenue|sales|account executive|business development|pipeline|closing",
            lower,
        )),
        "channel": len(re.findall(r"channel|partner|reseller|distribution|var\b", lower)),
        "product_pm": len(re.findall(
            r"product manager|project manager|roadmap|stakeholder|delivery|program",
            lower,
        )),
        "engineering": len(re.findall(
            r"engineer|networking|architecture|technical|infrastructure|isp",
            lower,
        )),
    }
    return max(scores, key=scores.get)


def analyze_job_description(
    jd_text: str,
    resume_corpus: str | None = None,
) -> MatchResult:
    profile = load_profile()
    corpus = resume_corpus if resume_corpus is not None else profile_text_corpus(profile)
    corpus = corpus.lower()
    jd_lower = jd_text.lower()

    phrases = extract_phrases(jd_text)
    jd_tokens = tokenize(jd_text)

    priority_terms = [
        "enterprise sales", "enterprise accounts", "strategic accounts", "channel sales",
        "quota", "saas", "cybersecurity", "cloud", "iot", "managed services", "salesforce",
        "six sigma", "meddpicc", "b2b", "banking", "financial services", "sled",
        "pipeline", "forecasting", "pipeline hygiene", "c-level", "ciso", "appsec",
        "complex deals", "exceeding sales targets", "territory", "engineering buyers",
        "aws", "azure", "channel", "partnerships", "account planning", "account research",
        "multi-threaded", "prospecting", "negotiating", "new logos", "lifecycle",
        "accountability", "growth mindset", "collaborative",
    ]

    jd_action_terms = {
        t for t in jd_tokens
        if is_scorable_term(t) and len(t) >= 5
        and t in {
            "accounts", "sourcing", "closing", "research", "stakeholders", "strategic",
            "forecasting", "accuracy", "partnerships", "expansion", "engagement",
            "collaborate", "execution", "planning", "solutions", "organizations",
            "performance", "targets", "hunting", "prospecting", "negotiating",
        }
    }

    score_terms = list(dict.fromkeys([*priority_terms, *phrases, *sorted(jd_action_terms)]))

    gap_candidates = {
        t for t in jd_tokens if is_scorable_term(t) and len(t) >= 5
    } | set(phrases)

    matched: list[str] = []
    missing: list[str] = []
    partial: list[str] = []
    gap_missing: list[str] = []

    def classify_term(norm: str, *, for_score: bool) -> None:
        if term_in_corpus(norm, corpus):
            if norm not in matched:
                matched.append(norm)
        else:
            root = norm.split()[0] if " " in norm else norm
            if (
                semantic_partial_match(norm, corpus)
                or root in corpus
                or any(a in corpus for a in expand_aliases(norm))
            ):
                if norm not in partial:
                    partial.append(norm)
            else:
                bucket = missing if for_score else gap_missing
                if norm not in bucket:
                    bucket.append(norm)

    seen: set[str] = set()
    for term in score_terms:
        norm = term.lower().strip()
        if norm in seen or len(norm) < 2:
            continue
        seen.add(norm)
        classify_term(norm, for_score=True)

    for term in sorted(gap_candidates):
        norm = term.lower().strip()
        if norm in seen or len(norm) < 3:
            continue
        if norm not in matched and norm not in partial and norm not in missing:
            classify_term(norm, for_score=False)

    extra_gaps = [g for g in gap_missing if g not in missing][:15]
    missing_display = sorted(set(missing + extra_gaps))[:25]

    emphasis = detect_emphasis(jd_text)
    tag_map = {
        "sales_leadership": {"sales", "quota", "enterprise", "revenue", "pipeline"},
        "channel": {"channel", "banking", "financial"},
        "product_pm": {"operations", "six_sigma", "process"},
        "engineering": {"engineering", "isp", "network", "m2m"},
    }
    relevant = achievement_by_tags(profile, tag_map.get(emphasis, set()))

    if re.search(r"quota|attainment|president", jd_lower):
        for ach in profile.get("verified_achievements", []):
            if ach["id"] in ("quota_monthly_peak", "presidents_club", "quota_lifetime"):
                if ach not in relevant:
                    relevant.insert(0, ach)

    if re.search(r"bank|financial|fintech", jd_lower):
        for ach in profile.get("verified_achievements", []):
            if "banking" in ach.get("tags", []) or ach.get("company") == "Teksetra":
                if ach not in relevant:
                    relevant.append(ach)

    if re.search(r"cybersecurity|cyber security|appsec|ciso|saas|pentest|offensive", jd_lower):
        emphasis = "cybersecurity_enterprise"
        for ach in profile.get("verified_achievements", []):
            if "cybersecurity" in ach.get("tags", []) or ach.get("company") in (
                "Teksetra", "BullsEye Telecom", "Abundant IOT", "AI Kinetic Business Response",
            ):
                if ach not in relevant:
                    relevant.append(ach)

    total = len(matched) + len(missing) + len(partial)
    if total == 0:
        score = 50
    else:
        score = round(100 * (len(matched) + 0.5 * len(partial)) / total)

    return MatchResult(
        score=min(100, max(0, score)),
        matched=sorted(matched)[:30],
        missing=missing_display,
        partial=sorted(partial)[:15],
        relevant_achievements=relevant[:8],
        emphasis=emphasis,
    )
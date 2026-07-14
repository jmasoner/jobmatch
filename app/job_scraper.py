"""Import job postings from LinkedIn and TheLadders URLs."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from difflib import SequenceMatcher
from html import unescape
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

import httpx
from bs4 import BeautifulSoup

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
HEADERS = {"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"}

ATS_DOMAINS = (
    "greenhouse.io",
    "lever.co",
    "myworkdayjobs.com",
    "ashbyhq.com",
    "smartrecruiters.com",
    "icims.com",
    "jobvite.com",
)


@dataclass
class JobImport:
    source: str
    job_title: str
    company: str
    jd_text: str
    application_url: str
    source_url: str
    location: str = ""
    offsite_apply: bool = False
    apply_note: str = ""
    confidence: str = "high"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _clean_text(text: str) -> str:
    text = unescape(text or "")
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _similar(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def _company_slug(company: str) -> str:
    base = company.split(".")[0]
    slug = re.sub(r"[^a-z0-9]+", "", base.lower())
    return slug or re.sub(r"[^a-z0-9]+", "", company.lower())


def _extract_ats_urls(html: str) -> list[str]:
    urls: list[str] = []
    for m in re.finditer(r"https?://[^\s\"'<>\\]+", html):
        raw = unquote(m.group(0).rstrip(".,;)\\"))
        if any(dom in raw.lower() for dom in ATS_DOMAINS):
            if "licdn.com" not in raw and "static.licdn.com" not in raw:
                urls.append(raw)
    for m in re.finditer(r"https://www\.linkedin\.com/redir/redirect\?url=([^&\"']+)", html):
        urls.append(unquote(m.group(1)))
    seen: set[str] = set()
    out: list[str] = []
    for u in urls:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def _resolve_ashby_apply(company: str, job_title: str) -> str | None:
    slug = _company_slug(company)
    if not slug:
        return None
    board_url = f"https://jobs.ashbyhq.com/{slug}"
    try:
        with httpx.Client(headers=HEADERS, follow_redirects=True, timeout=25.0) as client:
            resp = client.get(board_url)
            if resp.status_code >= 400 or "jobPostings" not in resp.text:
                return None
            html = resp.text
    except Exception:
        return None

    best_url: str | None = None
    best_score = 0.0
    for m in re.finditer(
        r'"id":"([a-f0-9-]{36})".*?"title":"((?:\\.|[^"\\])*)"',
        html,
    ):
        posting_id = m.group(1)
        title = m.group(2).encode("utf-8").decode("unicode_escape")
        score = _similar(job_title, title)
        if score > best_score:
            best_score = score
            best_url = f"{board_url}/{posting_id}"

    if best_url and best_score >= 0.45:
        return best_url
    return None


def _pick_apply_url(
    *,
    source: str,
    job_id: str,
    company: str,
    job_title: str,
    html_pages: list[str],
    offsite: bool,
) -> tuple[str, str, bool]:
    for page in html_pages:
        for url in _extract_ats_urls(page):
            if "/api/" not in url and "app.ashbyhq.com" not in url:
                return url, "External ATS link found on posting page.", offsite

    ashby = _resolve_ashby_apply(company, job_title)
    if ashby:
        return ashby, "Matched role on Ashby job board.", offsite

    canonical = f"https://www.linkedin.com/jobs/view/{job_id}/"
    if offsite:
        return (
            canonical,
            "Offsite apply on LinkedIn — sign in and click Apply, or use the Ashby/careers link if shown.",
            True,
        )
    return canonical, "LinkedIn job posting URL.", False


def parse_linkedin_job_id(url: str) -> str | None:
    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    if qs.get("currentJobId"):
        return qs["currentJobId"][0]

    path = unquote(parsed.path)
    m = re.search(r"/jobs/view/(?:[^/?#]+-)?(\d+)", path, re.I)
    if m:
        return m.group(1)
    return None


def scrape_linkedin(url: str) -> JobImport:
    job_id = parse_linkedin_job_id(url)
    if not job_id:
        raise ValueError("Could not extract LinkedIn job ID from URL")

    guest_url = f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}"
    view_url = f"https://www.linkedin.com/jobs/view/{job_id}/"

    with httpx.Client(headers=HEADERS, follow_redirects=True, timeout=30.0) as client:
        guest_resp = client.get(guest_url)
        view_resp = client.get(view_url)
        if guest_resp.status_code >= 400:
            raise ValueError(f"LinkedIn guest API returned {guest_resp.status_code}")

    guest_html = guest_resp.text
    view_html = view_resp.text
    soup = BeautifulSoup(guest_html, "html.parser")

    title_el = soup.select_one(".top-card-layout__title, .topcard__title")
    company_el = soup.select_one(".topcard__org-name-link, .top-card-layout__company-name")
    location_el = soup.select_one(".topcard__flavor--bullet")
    desc_el = soup.select_one(".description__text, .show-more-less-html__markup")

    job_title = title_el.get_text(strip=True) if title_el else ""
    company = company_el.get_text(strip=True) if company_el else ""
    location = location_el.get_text(strip=True) if location_el else ""
    jd_text = _clean_text(desc_el.get_text("\n", strip=True) if desc_el else "")

    if not job_title and view_html:
        og_title = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', view_html)
        if og_title:
            raw = og_title.group(1)
            job_title = raw.split(" hiring ")[0].strip() if " hiring " in raw else raw

    if not company and job_title:
        m = re.search(r"hiring .+ in .+ \| LinkedIn", view_html)
        if m:
            pass
        og = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', view_html)
        if og and " hiring " in og.group(1):
            company = og.group(1).split(" hiring ", 1)[0].strip()

    if not jd_text and view_html:
        og_desc = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', view_html)
        if og_desc:
            jd_text = _clean_text(og_desc.group(1))

    if not job_title or not company:
        raise ValueError("LinkedIn posting found but title/company could not be parsed")

    if location and location not in jd_text:
        jd_text = f"Location: {location}\n\n{jd_text}".strip()

    offsite = "offsite-apply" in view_html.lower() or "apply-button__offsite" in view_html.lower()
    apply_url, apply_note, offsite_flag = _pick_apply_url(
        source="linkedin",
        job_id=job_id,
        company=company,
        job_title=job_title,
        html_pages=[guest_html, view_html],
        offsite=offsite,
    )

    return JobImport(
        source="linkedin",
        job_title=job_title,
        company=company,
        jd_text=jd_text,
        application_url=apply_url,
        source_url=url,
        location=location,
        offsite_apply=offsite_flag,
        apply_note=apply_note,
        confidence="high" if jd_text and len(jd_text) > 200 else "medium",
    )


def scrape_theladders(url: str) -> JobImport:
    with httpx.Client(headers=HEADERS, follow_redirects=True, timeout=30.0) as client:
        resp = client.get(url)
        if resp.status_code >= 400:
            raise ValueError(f"TheLadders returned {resp.status_code}")

    soup = BeautifulSoup(resp.text, "html.parser")
    job_title = ""
    company = ""
    jd_text = ""
    apply_url = url

    h1 = soup.find("h1")
    if h1:
        job_title = h1.get_text(strip=True)

    for sel in (".company-name", ".job-company", "[data-company]", ".employer-name"):
        el = soup.select_one(sel)
        if el:
            company = el.get_text(strip=True)
            break

    for sel in (".job-description", ".description", "#job-description", "article"):
        el = soup.select_one(sel)
        if el:
            jd_text = _clean_text(el.get_text("\n", strip=True))
            if len(jd_text) > 100:
                break

    for a in soup.find_all("a", href=True):
        href = a["href"]
        text = a.get_text(" ", strip=True).lower()
        if "apply" in text or any(dom in href for dom in ATS_DOMAINS):
            apply_url = href if href.startswith("http") else f"https://www.theladders.com{href}"
            break

    if not job_title:
        og = soup.find("meta", property="og:title")
        if og and og.get("content"):
            job_title = og["content"]

    if not jd_text:
        og = soup.find("meta", property="og:description")
        if og and og.get("content"):
            jd_text = _clean_text(og["content"])

    if not job_title:
        raise ValueError("TheLadders posting found but job title could not be parsed")

    return JobImport(
        source="theladders",
        job_title=job_title,
        company=company or "Unknown",
        jd_text=jd_text,
        application_url=apply_url,
        source_url=url,
        apply_note="Imported from TheLadders.",
        confidence="medium" if jd_text else "low",
    )


def detect_source(url: str) -> str:
    host = urlparse(url).netloc.lower()
    if "linkedin.com" in host:
        return "linkedin"
    if "theladders.com" in host:
        return "theladders"
    return "unknown"


def import_job_payload(
    *,
    job_title: str,
    company: str,
    jd_text: str,
    application_url: str = "",
    source: str = "browser",
    source_url: str = "",
    location: str = "",
    salary_note: str = "",
    apply_note: str = "",
) -> dict[str, Any]:
    job_title = (job_title or "").strip()
    company = (company or "").strip()
    jd_text = _clean_text(jd_text)

    if not job_title:
        raise ValueError("Job title is required")
    if not company:
        raise ValueError("Company is required")

    parts = []
    if location:
        parts.append(f"Location: {location}")
    if salary_note:
        parts.append(f"Compensation: {salary_note}")
    if parts:
        prefix = "\n".join(parts)
        if prefix not in jd_text:
            jd_text = f"{prefix}\n\n{jd_text}".strip()

    if len(jd_text) < 50:
        raise ValueError("Job description too short — open the full job posting and try again.")

    apply_url = (application_url or source_url or "").strip()
    if not apply_url:
        apply_url = source_url or ""

    return JobImport(
        source=source,
        job_title=job_title,
        company=company,
        jd_text=jd_text,
        application_url=apply_url,
        source_url=source_url or apply_url,
        location=location,
        apply_note=apply_note or "Imported from browser extension.",
        confidence="high" if len(jd_text) > 300 else "medium",
    ).to_dict()


def import_job_from_url(url: str) -> dict[str, Any]:
    url = (url or "").strip()
    if not url:
        raise ValueError("URL is required")

    source = detect_source(url)
    if source == "linkedin":
        result = scrape_linkedin(url)
    elif source == "theladders":
        result = scrape_theladders(url)
    else:
        raise ValueError("Unsupported URL. Paste a LinkedIn or TheLadders job link.")

    data = result.to_dict()
    if len(data.get("jd_text", "")) < 50:
        raise ValueError(
            "Job description too short after import. The site may require login — paste the JD manually."
        )
    return data
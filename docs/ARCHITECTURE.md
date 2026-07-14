# Architecture

## System diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        Browser (user)                           │
│  LinkedIn / TheLadders ──► Extension ──► POST /api/import/*     │
│  JobMatch UI (index.html) ──► FastAPI REST                      │
└───────────────────────────────┬─────────────────────────────────┘
                                │
┌───────────────────────────────▼─────────────────────────────────┐
│                     FastAPI (app/main.py)                       │
│  Port 127.0.0.1:8765–8775                                       │
└───┬─────────┬─────────┬─────────┬─────────┬─────────┬───────────┘
    │         │         │         │         │         │
    ▼         ▼         ▼         ▼         ▼         ▼
 matcher   tailor    export   tracker  email_mon  job_scraper
    │         │         │         │         │         │
    ▼         ▼         ▼         ▼         ▼         ▼
 profile   validator  draft    SQLite    IMAP     httpx/BS4
 (JSON)              docx2pdf  jobmatch.db Gmail
```

## Module reference

### `app/main.py`

FastAPI application. Serves HTML templates, static CSS, and JSON API. CORS enabled for browser extension (`chrome-extension://`).

### `app/profile.py`

Loads `master_profile.json`. Builds text corpus for matching. Exposes `locked_entities()` for validation.

### `app/matcher.py`

- Tokenizes JD and resume corpus
- Filters JD noise (benefits, fluff)
- `SEMANTIC_PARTIALS` — partial credit (e.g. "CISOs" ↔ "cybersecurity")
- `SKILL_ALIASES` — UCaaS ↔ unified communications
- Returns `MatchResult`: score, matched, missing, partial, emphasis

### `app/tailor.py`

- `generate_suggestions(jd, match, use_llm)` — rule-based suggestions
- `ROLE_ORDER` per emphasis mode
- Cyber bullet overrides for specific role IDs
- Optional `_try_llm_enhance()` → Ollama (advisory `llm_note` only)

### `app/validator.py`

`validate_tailored_text()` — blocks forbidden education, flags unverified dollar amounts.

### `app/draft.py`

- `tailored_corpus()` — accepted changes → searchable text for rescore
- `format_draft_preview()` — human-readable draft
- `apply_accepted_changes()` — used by export

### `app/export.py`

- `build_docx()` — python-docx resume from accepted changes
- `build_pdf()` — docx2pdf (Windows + Word)
- `build_cover_letter()` — template cover letter
- `build_application_package()` — ZIP + manifest JSON

### `app/job_scraper.py`

- `scrape_linkedin()` — guest API `jobs-guest/jobs/api/jobPosting/{id}`
- `scrape_theladders()` — HTML parse (often 403 server-side; extension uses DOM)
- `import_job_payload()` — browser extension handoff
- Ashby apply URL resolution via company slug

### `app/ats_assist.py`

- `detect_ats(url)` — greenhouse, lever, workday, ashby
- `launch_greenhouse_fill()` — subprocess → `scripts/greenhouse_apply.py`

### `app/email_monitor.py`

- IMAP inbox scan with `SINCE` filter (large inbox safe)
- Classification: rejected, interview, offer, acknowledged, screening
- Ignores Field Nation, newsletters
- `fetch_greenhouse_code()` — 8-char verification codes
- Status priority — won't downgrade acknowledged → screening

### `app/tracker.py`

- SQLite `applications` and `email_events` tables
- `upsert_application()` — dedupe by company + title
- `pipeline_summary()` — active, offers, rejections

### `app/import_store.py`

- `last_import.json` — handoff between extension and UI (`?imported=1`)

### `app/database.py`

SQLite `analyses` table — saved JD analyses with match/suggestion JSON.

## Database schema

### `analyses`

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| created_at | TEXT | ISO UTC |
| job_title, company | TEXT | |
| jd_text | TEXT | |
| match_score | INTEGER | Baseline |
| match_json, suggestions_json | TEXT | Serialized |

### `applications`

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| company, job_title | TEXT | Required |
| status | TEXT | draft, applied, acknowledged, interview, offer, rejected, ... |
| baseline_score, tailored_score | INTEGER | |
| application_url | TEXT | |
| applied_at, last_email_at | TEXT | |
| resume_file, notes | TEXT | |
| rejection_reason, postmortem_json | TEXT | |

### `email_events`

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| application_id | INTEGER FK | Nullable |
| subject, sender, classification | TEXT | |
| body_snippet | TEXT | |

## Data flow: analyze → export

```
jd_text + master_profile
    → matcher.analyze_job_description() → MatchResult
    → tailor.generate_suggestions() → suggestions[]
    → [user accepts] → accepted[]
    → draft.tailored_corpus() → rescore
    → matcher.analyze_job_description(jd, corpus) → new score
    → export.build_application_package(accepted) → DOCX/PDF/ZIP
```

## External integrations

| Service | Protocol | Purpose |
|---------|----------|---------|
| Ollama | HTTP `127.0.0.1:11434` | Optional LLM bullets |
| Gmail IMAP | SSL 993 | Email monitor |
| LinkedIn guest API | HTTPS | Job import |
| Playwright Chromium | Local subprocess | Greenhouse fill |

## Configuration (`app/config.py`)

```python
BASE_DIR, DATA_DIR, PROFILE_PATH, DB_PATH
OLLAMA_URL = "http://127.0.0.1:11434"
OLLAMA_MODEL = "deepseek-r1:7b"
```
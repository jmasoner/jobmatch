# JobMatch

**Personal, local-only job application assistant** — a Jobscan-style workflow you run on your own machine. Match your master resume against job descriptions, review honest tailoring suggestions, rescore to a target range (85–90%), export tailored DOCX/PDF packages, track applications, monitor email for responses, and apply faster with browser assist.

Repository: [https://github.com/jmasoner/jobmatch](https://github.com/jmasoner/jobmatch)

---

## What JobMatch does

| Capability | Description |
|------------|-------------|
| **Analyze & match** | Keyword + semantic scoring of your master profile vs. a job description |
| **Tailor with review** | Section-by-section suggestions you accept, edit, or reject — no blind auto-rewrite |
| **Truth vault** | `master_profile.json` locks employers, dates, education, and verified metrics |
| **Rescore** | Measure tailored resume against the same JD; target **85–90%** before export |
| **Export** | DOCX, PDF (Windows + Word), cover letter, ZIP application package |
| **Import jobs** | Paste LinkedIn/TheLadders URLs or use the **browser extension** |
| **Application tracker** | SQLite-backed pipeline: applied → acknowledged → interview → offer/rejected |
| **Email monitor** | IMAP scan for Greenhouse acknowledgments, rejections, interviews |
| **ATS browser assist** | Greenhouse auto-fill via Playwright (Phase 2) |
| **Optional Ollama** | Local LLM bullet ideas (`deepseek-r1:7b`) — advisory only, not scored |

**Design principle:** Embellish within truth limits. Stronger verbs and JD keyword mirroring are allowed; inventing schools, employers, or metrics is not.

---

## Quick start (Windows)

### Prerequisites

- **Windows 10/11**
- **Python 3.11+** ([python.org](https://www.python.org/downloads/))
- **Microsoft Word** (optional, for PDF export via `docx2pdf`)
- **Google Chrome or Edge** (for browser extension + Greenhouse assist)

### 1. Clone and run

```powershell
git clone https://github.com/jmasoner/jobmatch.git
cd jobmatch

# Create your truth vault from the template
copy data\master_profile.example.json data\master_profile.json
# Edit data\master_profile.json with YOUR verified resume facts

.\run.ps1
```

Open **http://127.0.0.1:8765** (or the next free port 8766–8775).

### 2. First job in 5 minutes

1. **Import** a LinkedIn job URL (or install the browser extension — see [docs/BROWSER_EXTENSION.md](docs/BROWSER_EXTENSION.md))
2. Click **Analyze & Tailor**
3. **Accept** suggestions (or Edit & Accept)
4. **Rescore** — aim for **85%+**
5. **Build application package** — download DOCX/PDF/ZIP
6. Use **Browser assist** for Greenhouse jobs, or open the apply URL manually

### 3. Optional: email monitoring

```powershell
copy data\email_config.example.json data\email_config.json
# Add Gmail app password (not your regular password)
```

Then open **http://127.0.0.1:8765/tracker** → **Scan inbox**.

### 4. Optional: browser extension

```powershell
.\install-extension.ps1
```

Load `browser-extension/` as an unpacked extension in Chrome/Edge. See [docs/BROWSER_EXTENSION.md](docs/BROWSER_EXTENSION.md).

---

## Documentation index

| Document | Contents |
|----------|----------|
| [docs/SETUP.md](docs/SETUP.md) | Full installation, config, ports, troubleshooting |
| [docs/WORKFLOW.md](docs/WORKFLOW.md) | Step-by-step user workflow with screenshots paths |
| [docs/TRUTH_VAULT.md](docs/TRUTH_VAULT.md) | `master_profile.json` schema, embellishment rules |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Modules, data flow, database schema |
| [docs/API.md](docs/API.md) | REST API reference |
| [docs/BROWSER_EXTENSION.md](docs/BROWSER_EXTENSION.md) | Chrome/Edge extension install & behavior |
| [docs/EMAIL_MONITOR.md](docs/EMAIL_MONITOR.md) | IMAP setup, classification, Greenhouse codes |
| [docs/ATS_ASSIST.md](docs/ATS_ASSIST.md) | Greenhouse Playwright automation |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Planned features (Lever, Ashby, Workday) |

---

## Project structure

```
jobmatch/
├── app/                    # FastAPI application
│   ├── main.py             # Routes & server entry
│   ├── matcher.py          # JD ↔ resume scoring
│   ├── tailor.py           # Suggestion generation (+ optional Ollama)
│   ├── validator.py        # Forbidden-fact checks
│   ├── draft.py            # Accepted changes → resume corpus
│   ├── export.py           # DOCX/PDF/ZIP generation
│   ├── job_scraper.py      # LinkedIn & TheLadders import
│   ├── ats_assist.py       # ATS detection & Greenhouse launcher
│   ├── email_monitor.py    # IMAP inbox classifier
│   ├── tracker.py          # Application CRUD
│   ├── database.py         # SQLite analyses table
│   ├── profile.py          # Truth vault loader
│   └── import_store.py     # Extension import handoff
├── browser-extension/      # "Apply via JobMatch" Chrome/Edge extension
├── data/
│   ├── master_profile.json       # YOUR truth vault (gitignored)
│   ├── master_profile.example.json
│   ├── email_config.json         # YOUR IMAP creds (gitignored)
│   └── email_config.example.json
├── exports/                # Generated packages (gitignored)
├── resumes/                # Master resume source files (gitignored)
├── scripts/
│   ├── greenhouse_apply.py # Greenhouse Playwright automation
│   ├── get_greenhouse_code.py
│   └── search_job_email.py
├── templates/              # Jinja2 HTML (index, tracker)
├── static/                 # CSS
├── run.ps1                 # Start server
└── install-extension.ps1   # Extension setup helper
```

---

## Security & privacy

- **Runs locally only** — `127.0.0.1`, no cloud upload of resume or JD
- **Secrets gitignored** — `email_config.json`, `master_profile.json`, `jobmatch.db`
- **Never commit** Gmail app passwords or personal profile data
- **Ollama** (optional) also runs locally; LLM output is advisory and not auto-exported
- Browser extension only talks to `127.0.0.1` — your local JobMatch instance

---

## Requirements

See [requirements.txt](requirements.txt). Key dependencies:

- FastAPI + Uvicorn
- python-docx, docx2pdf (PDF on Windows)
- Playwright (Greenhouse assist)
- BeautifulSoup4 (job import)
- httpx (Ollama, scrapers)

After install, for Greenhouse assist:

```powershell
.\.venv\Scripts\playwright.exe install chromium
```

---

## Typical scores & emphasis modes

The matcher detects role emphasis from JD keywords:

- `sales_leadership` (default)
- `cybersecurity_enterprise`
- `channel`
- `product_pm`
- `engineering`

Cybersecurity JDs get tailored summary/bullet overrides in `tailor.py` — still grounded in your truth vault.

---

## Scripts (CLI)

```powershell
# Greenhouse auto-fill (Cobalt-style employers with custom question IDs)
.\.venv\Scripts\python.exe scripts\greenhouse_apply.py `
  --url "https://job-boards.greenhouse.io/company/jobs/123" `
  --submit --verification-code XXXXXXXX

# Fetch latest Greenhouse verification code from email
.\.venv\Scripts\python.exe scripts\get_greenhouse_code.py

# Search inbox for job-related mail
.\.venv\Scripts\python.exe scripts\search_job_email.py
```

---

## License

MIT — personal use. You are responsible for truthful resume content and compliance with employer/ATS terms of service.

---

## Author

Built for personal job search automation. Fork and replace `master_profile.json` with your own verified career data.
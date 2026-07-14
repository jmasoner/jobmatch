# ATS Browser Assist (Phase 2)

Automates Greenhouse job application forms using Playwright.

## Supported ATS

| ATS | Detect | Auto-fill | Auto-submit |
|-----|--------|-----------|-------------|
| **Greenhouse** | Yes | Yes | Yes (with verification code) |
| **Ashby** | Yes | Planned | No |
| **Lever** | Yes | Planned | No |
| **Workday** | Yes | Planned | No |

## Greenhouse — UI flow

1. Rescore to **85%+** and **Build application package**
2. Enter Greenhouse **Application URL**
3. **Browser assist** panel appears
4. Options:
   - **Auto-fill form** — opens browser, fills fields, attaches resume; you review
   - **Auto-fill & submit** — same + clicks Submit
   - **Fetch verification code** — reads 8-char code from email

## Greenhouse — CLI

```powershell
.\.venv\Scripts\python.exe scripts\greenhouse_apply.py `
  --url "https://job-boards.greenhouse.io/company/jobs/123456" `
  --resume "exports\Your_Resume.pdf" `
  --submit `
  --verification-code XXXXXXXX
```

| Flag | Description |
|------|-------------|
| `--url` | Greenhouse job posting URL (required) |
| `--resume` | Path to PDF/DOCX (default: latest in exports/) |
| `--submit` | Click Submit application |
| `--headless` | Run without visible browser |
| `--verification-code` | 8-char Greenhouse email code |
| `--linkedin` | LinkedIn URL (default from profile) |
| `--ote` | OTE answer for custom questions |

## What gets filled (standard fields)

- First / last name, email, phone
- Country: United States
- Location (react-select, e.g. Milton, Florida)
- Resume file upload

## Custom questions

`greenhouse_apply.py` includes **employer-specific** question IDs (e.g. Cobalt):

- LinkedIn URL
- Cybersecurity sales experience (Yes/No)
- Cyber employers list
- San Francisco willingness
- Location state
- OTE expectations
- Work authorization
- Acknowledgment checkbox

**Adding a new employer:** Inspect the Greenhouse form field IDs and add selectors to `scripts/greenhouse_apply.py`.

## Screenshots

Saved to `exports/`:

- `cobalt_apply_filled.png` — after fill
- `cobalt_apply_submitted.png` — after submit attempt
- `cobalt_apply_needs_code.png` — verification required

## API

```http
POST /api/ats/greenhouse/fill
url=...&company=...&job_title=...&submit=true&verification_code=...
```

Launches subprocess; returns immediately with `pid`.

## Prerequisites

```powershell
.\.venv\Scripts\playwright.exe install chromium
```

Resume must exist in `exports/` (build package first).

## Limitations

- Each employer's Greenhouse form has different custom questions
- Email verification required for many postings — use fetch code or manual entry
- EEO/voluntary disclosure sections may need manual completion
- Offsite apply (LinkedIn → external ATS) requires the external URL in `application_url`
# User Workflow

End-to-end guide for applying to a job with JobMatch.

## Overview

```
Import job → Analyze → Review suggestions → Rescore (85%+) → Export package → Apply → Track email
```

## Step 0: Import the job

### Option A — Browser extension (recommended)

1. Install extension: `.\install-extension.ps1`
2. Start JobMatch: `.\run.ps1`
3. Browse **LinkedIn Jobs** or **TheLadders**
4. Click floating **Apply via JobMatch** (bottom-right)
5. JobMatch opens with form pre-filled

### Option B — Paste URL

1. Copy LinkedIn job URL (search URL with `currentJobId=` or `/jobs/view/...`)
2. Paste into **Import from LinkedIn or TheLadders**
3. Click **Import job**

### Option C — Manual paste

Paste title, company, application URL, and full JD into Step 1 form.

## Step 1: Analyze & Tailor

1. Verify **Job title**, **Company**, **Application URL**
2. Confirm **JD text** is complete (longer = better scoring)
3. Optional: **Enhance with Ollama** (slower, advisory only)
4. Click **Analyze & Tailor**

**Results:**

- **Baseline score** — your master resume vs. this JD
- **Emphasis mode** — e.g. `cybersecurity_enterprise`
- **Matched / missing keywords**
- **Suggestions** by section: summary, highlights, experience, gaps

## Step 2: Review proposed changes

For each suggestion:

| Action | When to use |
|--------|-------------|
| **Accept** | Wording is honest and strong |
| **Edit & Accept** | Mostly good — tweak for your voice or add a JD keyword you can defend |
| **Ignore** | Gap notes (advisory) or suggestions you can't defend in an interview |
| **Accept all** | Bulk accept acceptable suggestions |

**Gap section** is advisory only — flags JD keywords you lack evidence for. Do not invent experience to fill gaps.

**Validation box:**

- Green = no forbidden facts detected in suggestions
- Red = education substitution or unverified claims — fix before export

## Step 3: Rescore tailored resume

1. Click **Rescore tailored resume**
2. Compare **Baseline → Tailored** score and delta
3. Target: **85–90%**

If below 85%:

- Accept more sections
- Edit accepted bullets to naturally include missing keywords (honestly)
- Rescore again

## Step 4: Download & apply

Unlocked at **85%+** tailored score.

1. **Build application package** — creates:
   - `Name_Company_Role.docx` (resume)
   - `Name_Company_Role.pdf` (if Word installed)
   - `Name_Company_Role_Cover_Letter.docx`
   - `Name_Company_Role_Application_Package.zip`
   - `Name_Company_Role_application.json` (manifest)

2. **Browser assist** (Greenhouse URLs):
   - **Auto-fill form** — opens Chromium, fills fields, attaches resume; you review
   - **Auto-fill & submit** — same + submit (enter verification code if prompted)
   - **Fetch verification code** — pulls 8-char code from Gmail

3. **Open application page** — manual apply with downloaded files

## Step 5: Track the application

Open **http://127.0.0.1:8765/tracker**

- Export auto-creates/updates tracker entries
- **Scan inbox** — matches Greenhouse acknowledgments, rejections, interviews
- **Thank-you** — draft post-application note
- **Post-mortem** — analyze rejections

## Decision guide: when to apply

| Tailored score | Recommendation |
|----------------|----------------|
| **85–90%** | Apply — sweet spot |
| **75–84%** | Edit bullets or accept more; or apply if role is high priority |
| **< 75%** | Weak fit — consider skipping unless strategic |

## Urgency mode (personal)

For high-OTE enterprise roles:

- Only export at **85%+**
- Prioritize Director / Account Director / Enterprise Sales
- Run email scan daily during active search
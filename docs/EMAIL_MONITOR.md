# Email Monitor

Reads your job-search inbox via IMAP and classifies messages against tracked applications.

## Setup

See [SETUP.md](SETUP.md). Requires `data/email_config.json` with a Gmail **app password**.

## Usage

1. Open **http://127.0.0.1:8765/tracker**
2. Click **Scan inbox (last 14 days)**
3. Matched emails update application status automatically

API equivalent: `POST /api/email/scan` (30-day window)

## Classification rules

| Class | Triggers | Updates status |
|-------|----------|----------------|
| `acknowledged` | "thank you for applying", "application has been received" | acknowledged |
| `rejected` | "not moving forward", "unfortunately", "other candidates" | rejected |
| `interview` | "schedule interview", "phone screen", "meet with the team" | interview |
| `offer` | "offer letter", "pleased to offer" | offer |
| `screening` | "assessment", "security code for your application" | screening |
| `job_related` | ATS sender domains | logged only |

## Ignored senders (false positive prevention)

- fieldnation.com
- elegantthemes.com, newsletters
- jobscan.co
- theladders.com job alerts (partial)

## Application matching

Matches email to tracker by:

- Company name in subject/body (normalized)
- Job title prefix in subject/body

## Greenhouse-specific

- `no-reply@us.greenhouse-mail.io` + "thank you" → **acknowledged**
- "Security code" subject → **screening** (verification code)

### Fetch verification code

UI: **Fetch verification code from email** (Greenhouse assist panel)

API: `GET /api/ats/greenhouse/code?company=Cobalt`

CLI:

```powershell
.\.venv\Scripts\python.exe scripts\get_greenhouse_code.py
```

Extracts 8-character alphanumeric code from latest Greenhouse email.

## Status priority

Email scan will **not downgrade** status (e.g. acknowledged won't revert to screening when old verification emails are reprocessed).

## Large Gmail inboxes

- Uses `SINCE {date}` IMAP search (not `SEARCH ALL`)
- `imaplib._MAXLINE` raised to 10MB
- Processes most recent N messages (default 80–120)

## CLI debug

```powershell
.\.venv\Scripts\python.exe scripts\search_job_email.py
```

Searches for: greenhouse, cobalt, verification code, thank you for applying.
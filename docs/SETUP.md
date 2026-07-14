# Setup Guide

Complete installation and configuration for JobMatch on Windows.

## Prerequisites

| Requirement | Purpose |
|-------------|---------|
| Python 3.11+ | Application runtime |
| PowerShell | `run.ps1` launcher |
| Microsoft Word | PDF export via `docx2pdf` (optional) |
| Chrome or Edge | Browser extension, Playwright |
| Gmail with 2FA | Email monitor (optional) |

## Installation

```powershell
git clone https://github.com/jmasoner/jobmatch.git
cd jobmatch
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\playwright.exe install chromium
```

Or simply:

```powershell
.\run.ps1
```

`run.ps1` creates the venv, installs dependencies, and starts the server.

## Truth vault setup

1. Copy the example profile:

   ```powershell
   copy data\master_profile.example.json data\master_profile.json
   ```

2. Edit `data/master_profile.json` with facts from **your** master resume:
   - Contact (locked)
   - Education (locked — do not change institutions)
   - `roles[]` with canonical bullets per employer
   - `verified_achievements[]` with locked metrics
   - `embellishment_rules` — customize allowed/forbidden edits

3. Place your source resume in `resumes/` (optional reference; exports use the JSON vault).

See [TRUTH_VAULT.md](TRUTH_VAULT.md) for the full schema.

## Email monitor setup (optional)

1. Enable **2-Step Verification** on your Google account.
2. Create an **App Password**: Google Account → Security → App passwords.
3. Copy config:

   ```powershell
   copy data\email_config.example.json data\email_config.json
   ```

4. Edit `data/email_config.json`:

   ```json
   {
     "email": "you@yourdomain.com",
     "app_password": "xxxx xxxx xxxx xxxx",
     "imap_host": "imap.gmail.com",
     "imap_port": 993,
     "mailbox": "INBOX"
   }
   ```

**Important:** Regular Gmail passwords do not work for IMAP. Use an app password only.

## Ollama setup (optional)

JobMatch can call a local Ollama instance for advisory bullet suggestions.

1. Install [Ollama](https://ollama.com/)
2. Pull the model configured in `app/config.py`:

   ```powershell
   ollama pull deepseek-r1:7b
   ```

3. Check **Enhance with Ollama** in the analyze form.

Ollama output appears in a separate box — it does not change your match score or exports unless you manually copy text into accepted suggestions.

## Starting the server

```powershell
.\run.ps1
```

- Default URL: **http://127.0.0.1:8765**
- If port 8765 is busy, tries **8766–8775**
- Tracker: **http://127.0.0.1:8765/tracker**

## Browser extension

```powershell
.\install-extension.ps1
```

Then in Chrome (`chrome://extensions`) or Edge (`edge://extensions`):

1. Enable **Developer mode**
2. **Load unpacked** → select `browser-extension/`

JobMatch must be running before you click **Apply via JobMatch** on LinkedIn or TheLadders.

## Ports & firewall

JobMatch binds to `127.0.0.1` only — not exposed to your LAN by default. No firewall changes needed for local use.

The browser extension probes ports 8765–8775 to find a running instance.

## Troubleshooting

### Port already in use

`run.ps1` auto-selects the next free port. Check the console for the actual URL.

### PDF export missing

- Requires Microsoft Word installed on Windows
- DOCX export always works; PDF is optional

### LinkedIn import fails

- Ensure the URL contains a job ID (`currentJobId=` or `/jobs/view/12345`)
- Guest API must be reachable (no VPN blocking LinkedIn)

### TheLadders import fails

- TheLadders blocks server-side scraping (403)
- Use the **browser extension** with the job detail panel visible
- Or paste the JD manually

### Email scan returns nothing

- Confirm `email_config.json` uses an **app password**
- Large Gmail inboxes: scanner uses `SINCE` date filter (last 14–30 days)
- Field Nation / newsletters are intentionally ignored

### Greenhouse assist does nothing

```powershell
.\.venv\Scripts\playwright.exe install chromium
```

Build an export package first (resume must exist in `exports/`).

### Extension: "JobMatch is not running"

Start `.\run.ps1` before clicking the extension button.
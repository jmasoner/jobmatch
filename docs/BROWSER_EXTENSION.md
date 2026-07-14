# Browser Extension — JobMatch Apply

Chrome/Edge extension that injects **Apply via JobMatch** on LinkedIn and TheLadders job pages.

## Install

```powershell
cd jobmatch
.\install-extension.ps1
```

### Chrome

1. Open `chrome://extensions`
2. Enable **Developer mode** (top-right)
3. Click **Load unpacked**
4. Select folder: `jobmatch/browser-extension`

### Edge

1. Open `edge://extensions`
2. Enable **Developer mode**
3. **Load unpacked** → `jobmatch/browser-extension`

## Usage

1. **Start JobMatch first:** `.\run.ps1`
2. Browse jobs on LinkedIn or TheLadders
3. Click **Apply via JobMatch** (fixed button, bottom-right)
4. JobMatch tab opens with the form pre-filled
5. Click **Analyze & Tailor** in JobMatch

## Supported sites

| Site | URL pattern | Import method |
|------|-------------|---------------|
| LinkedIn | `https://www.linkedin.com/jobs/*` | Resolves job ID → server scrape via guest API |
| TheLadders | `https://www.theladders.com/*` | DOM extraction (server gets 403) |

## LinkedIn behavior

The content script resolves job ID from:

- `?currentJobId=4385078417` (search results)
- `/jobs/view/4385078417` (direct view)
- Active job card `data-job-id` attribute

Sends canonical URL to `POST /api/import/url`.

## TheLadders behavior

TheLadders blocks server-side HTTP scraping. The extension reads the **visible job detail panel**:

- Job title (h1/h2)
- Company name
- Full description text
- Location / salary metadata
- Apply link if present

**Requirement:** On search pages, **click the job** so the full description is visible before clicking Apply via JobMatch.

## Architecture

```
content-linkedin.js / content-theladders.js
        │
        ▼
content-shared.js (injects button)
        │
        ▼
background.js (service worker)
        │  findJobMatchPort() → 8765–8775
        │  POST /api/import/url or /api/import/payload
        ▼
chrome.tabs.create → http://127.0.0.1:PORT/?imported=1
        │
        ▼
index.html → GET /api/import/latest → fill form
```

## Files

| File | Purpose |
|------|---------|
| `manifest.json` | MV3 permissions, content script matches |
| `background.js` | Port discovery, API calls, tab open |
| `content-shared.js` | Button UI + click handler |
| `content-linkedin.js` | LinkedIn job URL resolution |
| `content-theladders.js` | TheLadders DOM extraction |
| `styles.css` | Floating button styles |
| `make_icons.py` | Generates PNG icons |

## Permissions

- `host_permissions`: `linkedin.com`, `theladders.com`, `127.0.0.1`, `localhost`
- No data sent to any external server — only your local JobMatch

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Button doesn't appear | Refresh page; ensure URL matches `/jobs/*` or `theladders.com` |
| "JobMatch is not running" | Run `.\run.ps1` |
| LinkedIn: "Select a job first" | Click a job in search results before importing |
| TheLadders: description too short | Open full job detail panel |
| Wrong port | Extension auto-probes 8765–8775 |

## Updating

After `git pull`, go to `chrome://extensions` → click **Reload** on JobMatch Apply.
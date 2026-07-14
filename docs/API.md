# REST API Reference

Base URL: `http://127.0.0.1:8765` (or next available port 8766–8775)

All `POST` form endpoints use `application/x-www-form-urlencoded` or `multipart/form-data` unless noted.

## Profile

### `GET /api/profile`

Returns full `master_profile.json` contents.

## Job import

### `POST /api/import/url`

Import from LinkedIn or TheLadders URL.

| Field | Type | Required |
|-------|------|----------|
| url | string | Yes |

**Response:** `job_title`, `company`, `jd_text`, `application_url`, `source`, `location`, `offsite_apply`, `apply_note`, `confidence`

Saves to `data/last_import.json`.

### `POST /api/import/payload`

Import from browser extension DOM extraction (TheLadders).

| Field | Type | Required |
|-------|------|----------|
| job_title | string | Yes |
| company | string | Yes |
| jd_text | string | Yes |
| application_url | string | No |
| source | string | No (default: `browser`) |
| source_url | string | No |
| location | string | No |
| salary_note | string | No |
| apply_note | string | No |

### `GET /api/import/latest`

Returns last import from extension or URL import. Used when UI opens with `?imported=1`.

### `POST /api/import/clear`

Clears `last_import.json`.

## Analyze & tailor

### `POST /api/analyze`

| Field | Type | Required |
|-------|------|----------|
| jd_text | string | Yes (min 50 chars) |
| job_title | string | No |
| company | string | No |
| use_llm | bool | No (default false) |
| save | bool | No (default true) |

**Response:**

```json
{
  "analysis_id": 1,
  "match": { "score", "matched", "missing", "partial", "emphasis", "relevant_achievements" },
  "suggestions": { "suggestions", "validation", "llm_note", "emphasis" }
}
```

### `POST /api/rescore`

| Field | Type | Required |
|-------|------|----------|
| jd_text | string | Yes |
| accepted_json | string | Yes (JSON array) |
| baseline_score | int | No |

**Response:** `match`, `validation`, `draft_preview`, `target`, `delta`, `ready_to_export`

### `GET /api/history`

Last 30 analyses (id, date, title, company, score).

### `GET /api/history/{analysis_id}`

Full saved analysis including `jd_text`.

## Export

### `POST /api/export/package`

Requires tailored score ≥ 85%.

| Field | Type | Required |
|-------|------|----------|
| accepted_json | string | Yes |
| job_title | string | No |
| company | string | No |
| application_url | string | No |
| tailored_score | int | Yes |
| baseline_score | int | No |

**Response:** `basename`, `manifest`, `application_id`, `ats`, `downloads` (URLs), `folder`

### `GET /api/download/{filename}`

Download file from `exports/`. Filename only — no path traversal.

## ATS assist

### `POST /api/ats/detect`

| Field | Type |
|-------|------|
| url | string |

**Response:** `{ "ats": "greenhouse|lever|workday|ashby|unknown", "supported": bool, ... }`

### `POST /api/ats/greenhouse/fill`

Launches Playwright subprocess (non-headless).

| Field | Type |
|-------|------|
| url | string |
| company | string |
| job_title | string |
| submit | string (`true`/`false`) |
| verification_code | string |

### `GET /api/ats/greenhouse/code?company=Cobalt`

Fetches latest Greenhouse 8-char code from IMAP inbox.

## Tracker

### `GET /api/tracker/summary`

Pipeline counts: total, active, offers, rejections, by_status.

### `GET /api/tracker/applications`

List applications (up to 100).

### `GET /api/tracker/applications/{app_id}`

Single application record.

### `POST /api/tracker/applications`

Create or upsert application.

| Field | Type |
|-------|------|
| company, job_title | string (required) |
| application_url, jd_text, status | string |
| baseline_score, tailored_score | int |
| expected_ote, notes | string |

### `PATCH /api/tracker/applications/{app_id}`

JSON body with fields to update.

### `POST /api/tracker/applications/{app_id}/status`

| Field | Type |
|-------|------|
| status | string |
| notes | string |

### `POST /api/tracker/scan-email` / `POST /api/email/scan`

Scan IMAP inbox. Email scan uses 30 days; tracker endpoint uses 14.

**Response:** `{ "ok", "processed", "matched", "results" }`

### `POST /api/tracker/applications/{app_id}/postmortem`

| Field | Type |
|-------|------|
| rejection_email | string (optional) |

### `POST /api/tracker/applications/{app_id}/thank-you`

| Field | Type |
|-------|------|
| hiring_manager_name | string |
| tone | string (`post_application`) |

### `GET /api/tracker/applications/{app_id}/research`

Returns research prompts for hiring manager lookup.

## HTML pages

| Path | Description |
|------|-------------|
| `/` | Main analyze/tailor/export UI |
| `/tracker` | Application tracker + email events |

## Error format

```json
{ "error": "Human-readable message" }
```

HTTP status: 400 validation, 404 not found, 500 server error.
# Truth Vault (`master_profile.json`)

JobMatch treats `data/master_profile.json` as the **single source of truth** for your career. All tailoring, validation, and exports derive from this file.

**This file is gitignored** — never commit your real profile to a public repo.

## Philosophy

| Allowed | Forbidden |
|---------|-----------|
| Stronger action verbs | Changing employer names |
| Reordering bullets for role type | Changing employment dates |
| Mirroring JD keywords when evidence exists | Inventing metrics or awards |
| Surfacing verified achievements | Substituting education institutions |
| Emphasis-specific summary variants | Adding skills with no role evidence |

Rules are also stored in `embellishment_rules` inside the JSON.

## Top-level schema

```json
{
  "meta": { "version", "owner", "source_file", "notes" },
  "contact": { "name", "email", "phone", "location" },
  "summary_canonical": "...",
  "career_arc": { "summary", "phases[]" },
  "education": [ ... ],
  "verified_achievements": [ ... ],
  "roles": [ ... ],
  "skills": { "canonical": [ ... ] },
  "certifications": [ ... ],
  "embellishment_rules": { "allowed", "forbidden" },
  "verified_context": [ ... ],
  "pending_verification": [ ... ]
}
```

## Contact (`contact`)

Each field has `value` and `locked: true`. Used in exports and Greenhouse auto-fill.

## Education (`education[]`)

```json
{
  "id": "edu_wsu",
  "institution": "Washington State University",
  "degree": "BS Electrical Engineering",
  "export_format": "Washington State University\nBS Electrical Engineering",
  "locked": true,
  "verified_by_user": true,
  "forbidden_substitutions": ["MIT", "Stanford"]
}
```

`validator.py` blocks forbidden institution names in tailored text.

## Roles (`roles[]`)

```json
{
  "id": "role_teksetra",
  "company": "Teksetra",
  "title": "National Channel Sales Director",
  "start": "2016-01",
  "end": "2020-12",
  "locked": true,
  "bullets_canonical": [ "..." ]
}
```

- `id` — referenced by tailor emphasis ordering
- `bullets_canonical` — base bullets; tailor may strengthen but not change employer/dates

## Verified achievements (`verified_achievements[]`)

```json
{
  "id": "quota_monthly_peak",
  "description": "Exceeded monthly sales quota by 5x",
  "metrics": {
    "quota_monthly_usd": 60000,
    "actual_monthly_usd": 300000,
    "attainment_ratio": 5.0
  },
  "locked": true,
  "company": "BullsEye Telecom",
  "tags": ["quota", "channel"],
  "export_phrases": [ "Delivered $300K/month against $60K quota (5x)" ]
}
```

Matcher surfaces achievements by `tags` matching JD keywords. Tailor uses `export_phrases` for highlight bullets.

## Skills (`skills.canonical`)

May be reordered per JD. Do not add skills not evidenced in `roles` or `verified_achievements`.

## Emphasis modes (`matcher.py` → `tailor.py`)

| Mode | Triggered by JD keywords | Effect |
|------|--------------------------|--------|
| `sales_leadership` | Default | Standard summary + role order |
| `cybersecurity_enterprise` | security, CISO, MDR, SaaS cyber | Cyber summary overrides, Teksetra/BullsEye bullets |
| `channel` | channel, partner | Channel-first role ordering |
| `product_pm` | product manager, PM | PM-weighted ordering |
| `engineering` | engineer, technical | Engineering-weighted ordering |

## Validation (`validator.py`)

Runs on all suggested text before export:

- Forbidden education substitutions
- Unverified elite schools (MIT, Stanford, etc.)
- Warnings for large dollar amounts not in `verified_achievements`

## Updating your vault

1. Edit `data/master_profile.json`
2. Add new roles/achievements only with facts you can defend in an interview
3. Use `pending_verification[]` for facts you're confirming before export
4. Restart JobMatch (or reload) — no migration needed

## Example file

Copy from `data/master_profile.example.json` to get started.
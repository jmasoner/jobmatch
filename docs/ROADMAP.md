# Roadmap

## Shipped (v1)

- [x] Master profile truth vault
- [x] JD keyword matching + emphasis modes
- [x] Section-by-section tailor with accept/edit workflow
- [x] Rescore with 85–90% export gate
- [x] DOCX / PDF / cover letter / ZIP export
- [x] Application tracker (SQLite)
- [x] Email monitor (IMAP + classification)
- [x] LinkedIn URL import (guest API)
- [x] Browser extension (LinkedIn + TheLadders)
- [x] Greenhouse browser assist (Playwright)
- [x] Greenhouse verification code fetch
- [x] Ashby apply URL resolution (via company board)
- [x] Optional Ollama advisory bullets
- [x] Post-mortem + thank-you drafts

## Phase 2 (in progress)

- [ ] Generic Greenhouse custom question mapping (beyond Cobalt)
- [ ] Ashby auto-fill
- [ ] Lever auto-fill
- [ ] Workday auto-fill
- [ ] Auto-create tracker on Greenhouse submit success
- [ ] Tighter TheLadders DOM selectors (site changes)

## Phase 3 (ideas)

- [ ] Indeed / Glassdoor import
- [ ] Multiple profile support (sales vs PM resume variants)
- [ ] Batch analyze queue (CSV of URLs)
- [ ] Chrome extension publish to Web Store (optional)
- [ ] Linux/macOS PDF export (non-Word path)
- [ ] Interview prep brief from JD + company
- [ ] Salary / OTE tracker per application

## Known limitations

- TheLadders server scrape returns 403 — extension DOM only
- LinkedIn offsite apply URL hidden without login — Ashby board fallback
- Ollama suggestions not merged into scored suggestions
- Greenhouse forms are employer-specific
- PDF export requires Microsoft Word on Windows

## Contributing

This is a personal tool. Fork, replace `master_profile.json`, and adapt `greenhouse_apply.py` question IDs for your target employers.
# CHANGELOG

Format: [Keep a Changelog](https://keepachangelog.com/), versiyalar: [SemVer](https://semver.org/).
**Qo'lda yozilmaydi** (#276): [Unreleased] merge bo'lgan PR sarlavhalaridan yig'iladi —
`python3 scripts/changelog.py --since <sana|teg> --write docs/CHANGELOG.md` (haftalik review). Eski yozuvlar —
`docs/changelogs/` (iteratsiya yakunida yoki fayl 5 KB dan oshganda ko'chiriladi).

## [Unreleased]
### Added
- add design tokens and base component styles (NFR-13, NFR-15) — PR #282
- generate API types from openapi.yaml (NFR, #268) — PR #286
- add dark theme (C palette) and switcher (NFR-13, NFR-15) — PR #289

### Changed
- [NFR-13] UI-01: lecture and login mock-up screens — PR #261
- [LAB-08] I4-16c: Caddy /stlite/ immutable cache (#256) — PR #259
- UI-01 decision — light A, dark C — PR #263
- [AGR-04] Compose: worker, beat, sandbox-launcher va sandbox image (#203) — PR #210
- two-agent process — Claude lead, Gemini executor — PR #264
- simplify process per audit — PR #265
- Gemini runs locally with Docker — PR #270
- Gemini auto-starts and resumes from GitHub state — PR #271
- skip drafts, path-based jobs, cache browsers and Pyodide (#213) — PR #274
- real sandbox chain job in CI (AGR-04, #214) — PR #280
- slim CLAUDE.md, run details to nightly-run and PLAYBOOK (#277) — PR #281
- record local Docker end-to-end grading verification (AGR-01..05) — PR #283
- source project plan from GitHub Milestones and Issues (#267) — PR #284

### Fixed
- make open lab links clickable from topics and home (LAB-07) — PR #288

# CHANGELOG

Format: [Keep a Changelog](https://keepachangelog.com/), versiyalar: [SemVer](https://semver.org/).
**Qo'lda yozilmaydi** (#276): [Unreleased] merge bo'lgan PR sarlavhalaridan yig'iladi —
`python3 scripts/changelog.py --since <sana|teg> --write docs/CHANGELOG.md` (haftalik review). Eski yozuvlar —
`docs/changelogs/` (iteratsiya yakunida yoki fayl 5 KB dan oshganda ko'chiriladi).

## [Unreleased]
### Added
- student presence and live count API (MON-09, MON-10) — PR #645
- lecture progress and per-topic student progress API (CNT-12) — PR #646
- assignment-level default AI mode capped by section (AI-01) — PR #647
- student card and activity feed API for instructors (RPT-06) — PR #648
- single active session during proctored window (AUTH-10) — PR #651
- instructor lab preview as a student (AGR-10) — PR #652
- chat threads with unread, mute, pin and hide-for-me (COM-08) — PR #653
- instructor quiz preview as a student (AGR-10) — PR #654
- strict topic sequence lock on every student endpoint (ACC-13) — PR #665
- XP ledger from server-confirmed events with daily cap (GAM-01) — PR #666
- levels, ML titles and badges (GAM-02, GAM-03) — PR #667
- group leaderboard API and privacy setting (GAM-04, GAM-05, GAM-06, GAM-07) — PR #668
- I6 owner bundle — prod networks, admin IP/CSP, backup encryption, email alerts, stale docs (NFR-08, ADM-04, NFR-17, ARX-09) — PR #670
- isolate prod networks, Redis password, launcher token only in worker (NFR-08) — PR #627
- restrict Django admin by IP and allow blob: images in CSP (NFR-08) — PR #657
- encrypt database backups with age (ADM-04, S-07) — PR #658
- email alerts for 5xx, queue, sandbox and disk (NFR-17, ADM-03) — PR #659

### Changed
- move tutor ask flow from view to service (AI-05) — PR #634
- keep activity test timestamps inside the current week (GRD-02) — PR #638
- order audit log rows in SET-02 test (SET-02) — PR #641
- move cross-app view helpers to sections.access and labs.throttles (ARX-08) — PR #639
- move view helpers out of view modules (ARX-08) — PR #642
- untrack build-fetched Pyodide/stlite binaries and silence fake-token leaks (ARX-10, S-11) — PR #656
- progress and status sync for run 2026-12-16 1/2 (ADM-04, NFR-17) — PR #660
- load test with 100 virtual students — Locust, NFR-04 probe (NFR-01, NFR-04) — PR #663
- sync status dashboard — PR #669
- fix stale app list and remove dead helpers (ARX-09, ARX-11) — PR #655
- progress 2026-12-19 run 2/2 — PR #672

### Fixed
- timestamp sandbox jobs before sending; fake-clock budget tests (AGR-03) — PR #636
- uvicorn keep-alive outlives Caddy upstream idle (NFR-06) — PR #664

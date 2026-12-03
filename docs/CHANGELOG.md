# CHANGELOG

Format: [Keep a Changelog](https://keepachangelog.com/), versiyalar: [SemVer](https://semver.org/).
Faqat joriy davr (≤ 5 KB, audit 2026-12-02). Eski yozuvlar — `docs/changelogs/` (iteratsiya yakunida yoki fayl
5 KB dan oshganda ko'chiriladi). Har PR — bitta qisqa qator (1–2 jumla, talab ID va PR raqami bilan).

## [Unreleased]
### Changed
- CI tejash (#213): draft PR'da CI ishlamaydi; `changes` job'i — PR'da faqat o'zgargan tomon (backend/frontend), CODEMAP tekshiruvi doim; og'ir Pyodide e2e (`content-code`, `labs-content`) faqat kontent/laboratoriya o'zgarganda; Playwright va Pyodide/stlite keshlanadi; `main`ga push — to'liq.
- Jarayon soddalashtirildi (Gemini auditi, 2026-12-02; `needs:owner` o'zgarmadi): skill'lar 47 → 29, agentlar 6 → 3, buyruqlar 6 → 3; CHANGELOG arxivi (`docs/changelogs/2026-11-22_2026-12-02.md`); egasi qarorlari `docs/DECISIONS.md` ga; `PROGRESS.md` ≤ 50 qator; JOURNAL faqat haftalik; PR shabloniga "Tahdid va himoya" bo'limi.

### Added
- AGR-03/04/05 (#214): CI'da `sandbox` job — sandbox va launcher image'lari (GHA kesh), image'ga hujum testlari, har lab/variant yechimi **haqiqiy launcher → sandbox** zanjiri orqali (`check_lab_solutions --launcher`); faqat sandbox/baholash/lab kontenti o'zgarganda.
- Gemini run'i lokal rejimga moslandi (egasining kompyuteri, Docker): `gemini-day-run.md` — lokal smoke, `needs:docker` vazifalari; #269 (I3 uchidan-uchiga Docker'da) #167 dan ajratildi.

### Fixed

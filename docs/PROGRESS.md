# PROGRESS — L1 · MLab holati

> Faqat joriy holat, ≤ 50 qator (audit 2026-12-02). Qarorlar — `docs/DECISIONS.md`, tarix — `docs/CHANGELOG.md`
> va `docs/changelogs/`, kunlik hisobotlar — #4. Holatning yagona manbai — GitHub Issues (label'lar).

## Sog'liq
- Holat: **Yashil** (2026-12-17, run 2/2): main CI yashil (`003faf1`), lokal backend 2141 passed (96%), ochiq
  `alert:red-light` yo'q (main-guard #272/#273/#275 — soxta). Fonda test paytida branch almashtirilmaydi (worktree).

## Hozirgi holat
- Reliz **R1 (MVP)**: I3 va I4 **yopildi** (#167, #233). I5 qoldig'i: #320 (yakun) — `blocked`; #318 yuklama — PR #663.
- Ish tartibi: Claude (tungi, bulut, `agent:claude`) + Gemini (egasining kompyuterida, `agent:gemini`) — `AGENTS.md`.
- **I6 "Pilotdan oldin"** (2026-12-10, egasi bilan; milestone 6, `iter:I6`) — 68 issue, 110 ball (#542–#609).
  Qarorlar — `docs/DECISIONS.md` (2026-12-10), R2 va rad etilgan g'oyalar — `docs/IDEAS.md`.
- SRS v2.2 — merge bo'ldi (PR #541): ACC-13, AGR-10, CNT-12, MON-09–10, COM-07–09, AUTH-10, RPT-06, GAM-01–07.
- **2026-12-16 run 1/2 (4 ball, `needs:owner`):** #549 zaxira `age` (PR #658); #551 email ogohlantirish (PR #659).
- **2026-12-17 run 2/2 (3 ball):** #318 yuklama sinovi — Locust (ADR-0012), 100 talaba lokal: p95 92–100 ms,
  NFR-04 p95 0,06 s (`docs/loadtest/2026-12-17.md`, PR #663); topilma #661 uvicorn keep-alive 150 s (shu PR).
  Server/monoblok/haqiqiy sandbox o'lchovi — #662 (`blocked`, server kerak). #571, #576 — `ready` qilindi (#570 yopilgan).

## Keyingi task
- Claude: #571 ACC-13, #576 GAM-01 (`effort:high`); #548 (`deploy/` — #658/#659/#627 merge bo'lgach); #575 (`blocked` — PR #627).
- Gemini: #604 (lab va test preview API tayyor), #606 (chat API tayyor), #600, #579 mock-up, #598, #631, #593–#595, #583–#589; #581/#582, #601/#602.
- Dispetcher (2026-12-04): run Claude'ning tayyor issue'lari ichidagi **eng yuqori** effort'da; bog'liqlari `blocked`.

## Bloklar (egasining javobi yoki harakati kerak)
- **#579** — mock-up tayyor bo'lgach variant tanlash (lab va monitor).
- **#644 modul kartochkalari (CNT-12):** mavzular modullarga qanday bo'linadi — A `meta.yaml` da `module` (tavsiya),
  B `course.yaml` da `modules` ro'yxati, C avtomatik 4 tadan?
- **#592 apostrof (D-18):** rasmiy `ʻ`/`ʼ` (A) yoki ASCII `'` qoladi (B)? Tavsiya: B pilotgacha, A — R2 da.
- **#572 (AGR-10)** — ikkala subtask merge bo'lgan; yopish huquqi run'da rad etildi — egasi yopadi.
- **PR #655 (#558, `needs:owner`)** — CLAUDE.md §3: mavjud bo'lmagan `integrity` ilovasi ro'yxatdan olinadi.
- **PR #657 (#550, `needs:owner`)** — `/admin` faqat `ADMIN_ALLOWED_CIDRS` dan (default — xususiy tarmoqlar).
- **PR #658 (#549), #659 (#551) — `needs:owner`:** `deploy/backup.sh` (age), `compose.prod.yaml` (EMAIL/ALERT env).
- **PR #627 (#544, `needs:owner`)** — `deploy/compose.prod.yaml`: server `.env` ga **`REDIS_PASSWORD`** (`openssl rand -hex 32`)
  kerak. Keyingi `needs:owner`: #548, #549, #551, #575 (deploy/ yoki CLAUDE.md).
- **#278:** PR'ni egasi ochadi; keyin `AUTO_MERGE_TOKEN`. Auto-merge: **o'chiq** — merge skript bilan.
- Deploy'dan oldin server `.env`: `SANDBOX_LAUNCHER_TOKEN`, `AI_PROVIDER=gemini` + `GEMINI_API_KEY` (#542 dan keyin),
  `ALERT_EMAIL_TO` + `EMAIL_HOST`/`EMAIL_HOST_USER`/`EMAIL_HOST_PASSWORD` (#551), `BACKUP_AGE_RECIPIENT` + `apt install age`
  (#549), `REDIS_PASSWORD` (#544, PR #627).
- Server/LAN pilot sanasi — egasida (LAN profili #575).

## Tezlik va MVP prognozi
> Har yakshanba haftalik review to'ldiradi. Ball: M = 2, S = 1.
| Hafta | Yopilgan ball | Runlar | Qoldiq (taxmin) | MVP prognozi |
| --- | --- | --- | --- | --- |
| 2026-11-22 (boshlang'ich) | 4 (R0-01, R0-02) | 1 interaktiv | ~394 (R0 24 + R1 kodi 240 + kontent 130) | 8–10 hafta (2027 yanvar oxiri – fevral boshi) |
| 2026-11-29 | 129 (77 issue; 23–24-noyabr 95, 25–29-noyabr ~23) | ~31 (tungi 13 + kunduzgi/custom 18) | ~110 (R0 server ~6, I3 qoldig'i ~5, I4 ~45, I5 ~45, kontent ~10) — qayta baholandi | 2026-12-14 … 2026-12-27 (oxirgi 5 kun tezligi ~30–60 ball/hafta) |
| 2026-12-06 | 125 (85 issue: Gemini 73, Claude 23, label'siz ~29; 17 bug — audit) | ~19 (tungi 13 + Gemini kunduzgi 6) | ~89 (ochiq R1 83 + R0 server ~6); Claude navbati ~50 ball | Kod: 2026-12-16 … 2026-12-27 (Claude ~25–35 ball/hafta — cheklovchi); pilot — server/domen'ga bog'liq |
| 2026-12-13 | 116 (79 issue: Claude 65 / 47, Gemini 51 / 32; 12-09 — 0, 12-10 — I6 rejalashtirish) | ~23 (Claude tungi 10 + qo'shimcha 7 + rejalashtirish 1, Gemini kunduzgi 5; 12-09 — run yo'q) | ~90 (I6 86 ball — 49 issue, shundan blocked 19; I5 4); Claude 43 / Gemini 47 | Kod: 2026-12-20 … 2027-01-03 (o'rtacha ~120 ball/hafta, lekin 21 issue egasi/bog'liqlikni kutadi); pilot — server/domen'ga bog'liq |

# PROGRESS — L1 · MLab holati

> Faqat joriy holat, ≤ 50 qator (audit 2026-12-02). Qarorlar — `docs/DECISIONS.md`, tarix — `docs/CHANGELOG.md`
> va `docs/changelogs/`, kunlik hisobotlar — #4. Holatning yagona manbai — GitHub Issues (label'lar).

## Sog'liq
- Holat: **Yashil** (2026-12-13, run 1/2): main CI yashil (`6b8d66f`), lokal backend 1953 passed (96%), ochiq
  `alert:red-light` yo'q (main-guard #272/#273/#275 — soxta). Run davomida topildi: `test_grd_02_activity` dushanba
  00:00–03:00 (Toshkent) da hafta chegarasida yiqiladi (main'da ham) → #637, PR #638 (test tuzatildi, kod to'g'ri).

## Hozirgi holat
- Reliz **R1 (MVP)**: I3 va I4 **yopildi** (#167, #233). I5 qoldig'i: #318 (yuklama), #320 (yakun) — `blocked`.
- Ish tartibi: Claude (tungi, bulut, `agent:claude`) + Gemini (egasining kompyuterida, `agent:gemini`) — `AGENTS.md`.
- **2026-12-10 rejalashtirish (egasi bilan):** yangi iteratsiya **I6 "Pilotdan oldin (audit va egasi talablari)"**
  (milestone 6, `iter:I6`) — **68 issue, 110 ball** (#542–#609): Claude 37 issue / 62 ball, Gemini 31 issue / 48 ball;
  ready 48, blocked 20 (bog'liqlik). Effort: low 34% / medium 31% / high 35% (high — xavfsizlik, auth, migratsiya).
  Qarorlar — `docs/DECISIONS.md` (2026-12-10), R2 va rad etilgan g'oyalar — `docs/IDEAS.md`.
- SRS v2.2 — merge bo'ldi (PR #541): ACC-13, AGR-10, CNT-12, MON-09–10, COM-07–09, AUTH-10, RPT-06, GAM-01–07.
- **2026-12-12 run 2/2 (5 ball):** #561 (PR #623), #560 (PR #624), #562 DRF va parol xabarlari o'zbekcha (PR #625).
- **2026-12-13 run 1/2 (6 ball):** #632 tutor oqimi `apps/tutor/service.py` ga, view faqat HTTP (PR #634);
  #630 beqaror byudjet testlari — asl sabab runner'da: vaqt bolaga **yuborilgandan keyin** o'lchanardi, CPU raqobatida
  `timed_out` (AGR-04 cooldown) yo'qolardi; tuzatildi + soxta soatli testlar, yuklamada 20/20 (PR #636); #637 hafta
  chegarasi testi (PR #638); #640 AuditLog tartibsiz o'qilgan test (PR #641); #556 `_student_context` → `sections.access.approved_membership_topic`, AST qoidasi
  "view boshqa ilova `views` ini import qilmaydi" (shu PR). Davomi — #635 (`member_views` yordamchilari, blocked → #556).

## Keyingi task
- Claude: #635 (#556 dan keyin ready), #569, #570, #568, #572–#574, #563, #557, #558; #575 LAN pilot (`blocked` — PR #627); ops: #548–#551 (`needs:owner`).
- Gemini: #579 mock-up (egasi tanlaydi), #598 (endi ready), #631 (tiplar), #593 mustaqil topshiriq UI (P1), #594 avtosaqlash, #595 sessiya, #583 layout,
  keyin #584–#598. #599 Claude tomonidan #567 bilan birga qilindi.
- Dispetcher (2026-12-04): run Claude'ning tayyor issue'lari ichidagi **eng yuqori** effort'da; bog'liqlari `blocked`.

## Bloklar (egasining javobi yoki harakati kerak)
- **#579** — mock-up tayyor bo'lgach variant tanlash (lab va monitor).
- **#592 apostrof (D-18):** rasmiy `ʻ`/`ʼ` (A) yoki ASCII `'` qoladi (B)? Tavsiya: B pilotgacha, A — R2 da.
- **PR #627 (#544, `needs:owner`)** — `deploy/compose.prod.yaml`: server `.env` ga **`REDIS_PASSWORD`** (`openssl rand -hex 32`)
  kerak. Keyingi `needs:owner`: #548, #549, #550, #551, #558, #575 (deploy/ yoki CLAUDE.md).
- **#278:** PR'ni egasi ochadi; keyin `AUTO_MERGE_TOKEN`. Auto-merge: **o'chiq** — merge skript bilan.
- Deploy'dan oldin server `.env`: `SANDBOX_LAUNCHER_TOKEN`, `AI_PROVIDER=gemini` + `GEMINI_API_KEY` (#542 dan keyin),
  SMTP va `ALERT_EMAIL_TO` (#551), `BACKUP_AGE_RECIPIENT` (#549), `REDIS_PASSWORD` (#544, PR #627).
- Server/LAN pilot sanasi — egasida (LAN profili #575).

## Tezlik va MVP prognozi
> Har yakshanba haftalik review to'ldiradi. Ball: M = 2, S = 1.
| Hafta | Yopilgan ball | Runlar | Qoldiq (taxmin) | MVP prognozi |
| --- | --- | --- | --- | --- |
| 2026-11-22 (boshlang'ich) | 4 (R0-01, R0-02) | 1 interaktiv | ~394 (R0 24 + R1 kodi 240 + kontent 130) | 8–10 hafta (2027 yanvar oxiri – fevral boshi) |
| 2026-11-29 | 129 (77 issue; 23–24-noyabr 95, 25–29-noyabr ~23) | ~31 (tungi 13 + kunduzgi/custom 18) | ~110 (R0 server ~6, I3 qoldig'i ~5, I4 ~45, I5 ~45, kontent ~10) — qayta baholandi | 2026-12-14 … 2026-12-27 (oxirgi 5 kun tezligi ~30–60 ball/hafta) |
| 2026-12-06 | 125 (85 issue: Gemini 73, Claude 23, label'siz ~29; 17 bug — audit) | ~19 (tungi 13 + Gemini kunduzgi 6) | ~89 (ochiq R1 83 + R0 server ~6); Claude navbati ~50 ball | Kod: 2026-12-16 … 2026-12-27 (Claude ~25–35 ball/hafta — cheklovchi); pilot — server/domen'ga bog'liq |
| 2026-12-13 | 116 (79 issue: Claude 65 / 47, Gemini 51 / 32; 12-09 — 0, 12-10 — I6 rejalashtirish) | ~23 (Claude tungi 10 + qo'shimcha 7 + rejalashtirish 1, Gemini kunduzgi 5; 12-09 — run yo'q) | ~90 (I6 86 ball — 49 issue, shundan blocked 19; I5 4); Claude 43 / Gemini 47 | Kod: 2026-12-20 … 2027-01-03 (o'rtacha ~120 ball/hafta, lekin 21 issue egasi/bog'liqlikni kutadi); pilot — server/domen'ga bog'liq |

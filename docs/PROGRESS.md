# PROGRESS — L1 · MLab holati

> Faqat joriy holat, ≤ 50 qator (audit 2026-12-02). Qarorlar — `docs/DECISIONS.md`, tarix — `docs/CHANGELOG.md`
> va `docs/changelogs/`, kunlik hisobotlar — #4. Holatning yagona manbai — GitHub Issues (label'lar).

## Sog'liq
- Holat: **Yashil** (2026-12-22): main CI yashil (`3461711`, PR #743). Lokal, shu kodda: backend 2461 test (96%),
  frontend 624 (93,1%), e2e 108. Yopiq kontent (PR #739): backend 18, yechimlar 225/225, e2e 15 — yashil.
  Ochiq `alert:red-light` yo'q (main-guard #272/#273/#275 — soxta).
  Parallel e2e bitta 4173 portini bo'lishadi — worktree'larda e2e ketma-ket ishga tushirilsin.

## Hozirgi holat
- Reliz **R1 (MVP)**: I3, I4 va I5 **yopildi** (#167, #233, #320). SRS 10 qabul ro'yxati: 13 mezondan 11 ✅, 2 ⏳ (monoblok va
  haqiqiy sandbox yuklamasi — #662); dalillar jadvali — `docs/iterations/I5.md`.
- Ish tartibi: Claude (tungi, bulut, `agent:claude`) + Gemini (egasining kompyuterida, `agent:gemini`) — `AGENTS.md`.
- **I6 "Pilotdan oldin"** (2026-12-10, egasi bilan; milestone 6, `iter:I6`) — 68 issue, 110 ball (#542–#609).
  Qarorlar — `docs/DECISIONS.md` (2026-12-10), R2 va rad etilgan g'oyalar — `docs/IDEAS.md`.
- **Yopiq kontent (ADR-0014):** PR-1 merge bo'ldi (#712); yopiq testlar — sessiyada `check-private.sh` (`nightly-run.md`). 382 fayl hali public'da, keyin PR-2 (`needs:owner`).
- **Duet ma'ruzalari (2026-12-22):** 17 ta yangi ma'ruza, yangi mavzu tartibi, A07 → M09, A14 → M19. 7 mavzuda (M03, M06, M10, M13,
  M18, M20, M22) mos vidjet yo'q — istisno testda. Yangi ma'ruza hali yo'q: M04, M11, M12, M15, M19.
- **I6 holati (2026-12-20 review):** 43 yopildi (67 ball), 36 ochiq (57 ball, 10 blocked); muddat ~12-24 — ulgurilmaydi:
  12-20 gacha Gemini faol emas edi. Review: 8 ta UI issue `agent:claude` ga o'tdi; yangi #673–#676.
- **2026-12-21 run H:** #593 (PR #692), #600 (PR #696). **Run I:** #606 (`/chat`: mute/pin, Enter, drag-drop, PR #691),
  #609 (`/rating`: "Sizning o'rningiz", top-3, davr, ±5, maxfiylik, PR #698); `frontend/node_modules` symlink'i olindi.
- **2026-12-21 run 1/2:** #575 LAN pilot (PR #701, 12-22 da main'da); #702 jurnal modali race (PR #703).
- **2026-12-22 run 2/2:** kod yo'q; bog'liqligi yopilgan #320, #590, #604, #605 `ready` qilindi.
- **2026-12-22, Gemini PR'lari main'da:** #597, #604, #605, #607, #676 (bundle PR #743), #631 (PR #739). Ko'rib chiqishda: chatdan
  nusxalangan o'qituvchi kodi endi `paste_blocked` deb yozilmaydi (muallif rolini server tekshiradi).

## Keyingi task
- Claude: **#320** (I5 yakuni), #724 — `effort:high`; #722, #723, #726 — `medium`; #725 — `low`.
  `needs:owner` + `ready`: #721 (SRS), #727 (sandbox).
- Gemini: `ready` issue yo'q — #729–#733 va #592 `blocked`; navbatni Claude to'ldiradi.

## Bloklar (egasining javobi yoki harakati kerak)
- **#592 apostrof (D-18):** rasmiy `ʻ`/`ʼ` (A) yoki ASCII `'` qoladi (B)? Tavsiya: B pilotgacha, A — R2 da.
- **#572 (AGR-10)** — ikkala subtask merge bo'lgan; yopish huquqi run'da rad etildi — egasi yopadi.
- **#278:** PR'ni egasi ochadi; keyin `AUTO_MERGE_TOKEN`. Auto-merge: **o'chiq** — merge skript bilan.
- Deploy'dan oldin server `.env`: `SANDBOX_LAUNCHER_TOKEN`, `AI_PROVIDER=gemini` + `GEMINI_API_KEY` (#542 dan keyin),
  `ALERT_EMAIL_TO` + `EMAIL_HOST`/`EMAIL_HOST_USER`/`EMAIL_HOST_PASSWORD` (#551), `BACKUP_AGE_RECIPIENT` + `apt install age`
  (#549), `REDIS_PASSWORD` (#544, PR #627).
- Server/LAN pilot sanasi — egasida (LAN profili #575); yopiq repo: PR #1 merge, serverda deploy key (yo'riqnoma, 5-bo'lim).

## Tezlik va MVP prognozi
> Har yakshanba haftalik review to'ldiradi. Ball: M = 2, S = 1.
| Hafta | Yopilgan ball | Runlar | Qoldiq (taxmin) | MVP prognozi |
| --- | --- | --- | --- | --- |
| 2026-11-29 | 129 (77 issue; 23–24-noyabr 95, 25–29-noyabr ~23) | ~31 (tungi 13 + kunduzgi/custom 18) | ~110 (R0 server ~6, I3 qoldig'i ~5, I4 ~45, I5 ~45, kontent ~10) — qayta baholandi | 2026-12-14 … 2026-12-27 (oxirgi 5 kun tezligi ~30–60 ball/hafta) |
| 2026-12-06 | 125 (85 issue: Gemini 73, Claude 23, label'siz ~29; 17 bug — audit) | ~19 (tungi 13 + Gemini kunduzgi 6) | ~89 (ochiq R1 83 + R0 server ~6); Claude navbati ~50 ball | Kod: 2026-12-16 … 2026-12-27 (Claude ~25–35 ball/hafta — cheklovchi); pilot — server/domen'ga bog'liq |
| 2026-12-13 | 116 (79 issue: Claude 65 / 47, Gemini 51 / 32; 12-09 — 0, 12-10 — I6 rejalashtirish) | ~23 (Claude tungi 10 + qo'shimcha 7 + rejalashtirish 1, Gemini kunduzgi 5; 12-09 — run yo'q) | ~90 (I6 86 ball — 49 issue, shundan blocked 19; I5 4); Claude 43 / Gemini 47 | Kod: 2026-12-20 … 2027-01-03 (o'rtacha ~120 ball/hafta, lekin 21 issue egasi/bog'liqlikni kutadi); pilot — server/domen'ga bog'liq |
| 2026-12-20 | 44 (26 issue: Claude 44, Gemini 0) | 12 Claude + 1 review; Gemini 0 (12-13 dan beri) | ~70 (I6 57 + #673–#676 6 + R0 server ~6) | Kod: 2026-12-27 … 2027-01-10 (2 haftalik o'rtacha ~80; Claude yolg'iz ~40–45/hafta); pilot — server/domen'ga bog'liq |

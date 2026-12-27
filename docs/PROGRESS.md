# PROGRESS — L1 · MLab holati

> Faqat joriy holat, ≤ 50 qator (audit 2026-12-02). Qarorlar — `docs/DECISIONS.md`, tarix — `docs/CHANGELOG.md`
> va `docs/changelogs/`, kunlik hisobotlar — #4. Holatning yagona manbai — GitHub Issues (label'lar).

## Sog'liq
- Holat: **Yashil** (2026-12-27, tungi run 1/2): main CI yashil. Lokal: backend 2714 test (96%), frontend 631 (93,2%),
  e2e 109. Haftalik yopiq kontent tekshiruvi yashil (#4, 2026-12-27). Pillow CVE-2026-137940 uchun tuzatilgan versiya hali yo'q.
  Backend testlari e2e yoki Vitest bilan parallel yurgizilsa WebSocket testlari yuklamadan yiqiladi (8 ta, alohida yashil).
  Bulut sessiyasida Docker bor, faqat demon o'chiq: `dockerd` ni fonda ishga tushirish kifoya. Image yig'ishda pip uchun proksi CA kerak.
  Ochiq `alert:red-light` yo'q (main-guard #272/#273/#275 — soxta). Parallel e2e bitta 4173 portini bo'lishadi — ketma-ket yurgizilsin.

## Hozirgi holat
- Reliz **R1 (MVP)**: I3, I4 va I5 **yopildi** (#167, #233, #320). SRS 10 qabul ro'yxati: 13 mezondan 11 ✅, 2 ⏳ (monoblok va
  haqiqiy sandbox yuklamasi — #662); dalillar jadvali — `docs/iterations/I5.md`. Qabul qarori egasida.
- Ish tartibi: Claude (tungi, bulut, `agent:claude`) + Gemini (egasining kompyuterida, `agent:gemini`) — `AGENTS.md`.
- **I6 "Pilotdan oldin"** (`iter:I6`): 2 haftalik muddati tugadi, 128 ball bajarildi, 21 ball ochiq — `docs/iterations/I6.md`.
- **Yopiq kontent (ADR-0014):** PR-1 merge bo'ldi (#712); yopiq testlar — sessiyada `check-private.sh` (`nightly-run.md`).
  382 fayl hali public'da, keyin PR-2 (`needs:owner`). Ustoz eslatmalari (`tutor.yaml`, format — `content/README.md`) hali yozilmagan.
- **Duet ma'ruzalari (2026-12-22):** 17 ta yangi ma'ruza. Yangi ma'ruza hali yo'q: M04, M11, M12, M15, M19. 7 mavzuda (M03, M06,
  M10, M13, M18, M20, M22) mos vidjet yo'q — istisno testda.

## Keyingi task
- Claude: #765 (kod tayyor, yopiq kontent tekshiruvi va merge qoldi), #769 (yopiq repo kerak). Boshqa tayyor Claude issue'si yo'q.
  Qolganlari egasini yoki serverni kutadi: #662, #572, #278, #279; #496 — R2, #41 — R3.
- Gemini: #729 (maslahat UI), #730 (maslahat matnlari), #746 (throttle), #731 (taxmin UI), #733 (ustoz paneli), #768 (chat hook). `blocked`: #732, #592.

## Bloklar (egasining javobi yoki harakati kerak)
- **PR #773 (#765, LAB-13):** `MLab-content-private` ulangan sessiyada `check-private.sh` yurgizilsin, keyin merge.
- **PR #757 (#727, sandbox):** `deploy/compose.prod.yaml` da ikki qator; **PR #748 (SRS v2.3)** — ikkalasini egasi merge qiladi.
- **Gemini navbati (11 ball) 12-22 dan beri turibdi:** Claude olsinmi (A) yoki kutsinmi (B)? Tavsiya: A. `tutor.yaml` uchun issue kerakmi?
- **#732 faol vaqt (MON-11), rozilik matni:** backend tayyor, yig'ish #732 dan keyin boshlanadi. A — rozilik matniga bir gap
  qo'shib, qayta rozilik so'rash; B — mavjud matn yetarli; C — yig'ish pilotdan keyin. Tavsiya: A (yurist yoki o'quv bo'limi bilan).
- **#747:** admin bekor qilgan sertifikat o'qituvchi 90+ ni qayta tasdiqlasa yana beriladi — qolsinmi (A) yoki faqat admin ochsinmi (B)?
  Audit yozuvi qo'shildi. Tavsiya: pilotgacha A.
- **#592 apostrof (D-18):** rasmiy `ʻ`/`ʼ` (A) yoki ASCII `'` qoladi (B)? Tavsiya: B pilotgacha, A — R2 da.
- **#572 (AGR-10)** — ikkala subtask merge bo'lgan; egasi yopadi. **#278:** PR'ni egasi ochadi, keyin `AUTO_MERGE_TOKEN`.
- Deploy'dan oldin server `.env`: `SANDBOX_LAUNCHER_TOKEN`, `AI_PROVIDER=gemini` + `GEMINI_API_KEY`, `ALERT_EMAIL_TO` + `EMAIL_*`
  (#551), `BACKUP_AGE_RECIPIENT` + `apt install age` (#549), `REDIS_PASSWORD` (#544). Deploy'dan keyin `import_content` (AI-11 yechimlari).
- Server/LAN pilot sanasi — egasida (#575); yopiq repo: PR #1 merge, serverda deploy key (yo'riqnoma, 5-bo'lim).

## Tezlik va MVP prognozi
> Har yakshanba haftalik review to'ldiradi. Ball: M = 2, S = 1.
| Hafta | Yopilgan ball | Runlar | Qoldiq (taxmin) | MVP prognozi |
| --- | --- | --- | --- | --- |
| 2026-11-29 | 129 (77 issue; 23–24-noyabr 95, 25–29-noyabr ~23) | ~31 (tungi 13 + kunduzgi/custom 18) | ~110 (R0 server ~6, I3 qoldig'i ~5, I4 ~45, I5 ~45, kontent ~10) — qayta baholandi | 2026-12-14 … 2026-12-27 (oxirgi 5 kun tezligi ~30–60 ball/hafta) |
| 2026-12-06 | 125 (85 issue: Gemini 73, Claude 23, label'siz ~29; 17 bug — audit) | ~19 (tungi 13 + Gemini kunduzgi 6) | ~89 (ochiq R1 83 + R0 server ~6); Claude navbati ~50 ball | Kod: 2026-12-16 … 2026-12-27 (Claude ~25–35 ball/hafta — cheklovchi); pilot — server/domen'ga bog'liq |
| 2026-12-13 | 116 (79 issue: Claude 65 / 47, Gemini 51 / 32; 12-09 — 0, 12-10 — I6 rejalashtirish) | ~23 (Claude tungi 10 + qo'shimcha 7 + rejalashtirish 1, Gemini kunduzgi 5; 12-09 — run yo'q) | ~90 (I6 86 ball — 49 issue, shundan blocked 19; I5 4); Claude 43 / Gemini 47 | Kod: 2026-12-20 … 2027-01-03 (o'rtacha ~120 ball/hafta, lekin 21 issue egasi/bog'liqlikni kutadi); pilot — server/domen'ga bog'liq |
| 2026-12-20 | 44 (26 issue: Claude 44, Gemini 0) | 12 Claude + 1 review; Gemini 0 (12-13 dan beri) | ~70 (I6 57 + #673–#676 6 + R0 server ~6) | Kod: 2026-12-27 … 2027-01-10 (2 haftalik o'rtacha ~80; Claude yolg'iz ~40–45/hafta); pilot — server/domen'ga bog'liq |
| 2026-12-27 | 71 (45 issue: Claude 34 / 22, Gemini 37 / 23); 12-23 dan beri 0 | 13 tungi (oxirgi 6 tasi bo'sh) + 2 qo'shimcha + Gemini kunduzgi 3 | ~30 (I6 25, #278/#279 ~3, server ~1); 18 tayyor | Kod: 2027-01-03 … 2027-01-17 (2 haftalik o'rtacha ~57; 11 ball Gemini'ni kutadi); pilot — server/domen'ga bog'liq |

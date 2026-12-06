# PROGRESS — L1 · MLab holati

> Faqat joriy holat, ≤ 50 qator (audit 2026-12-02). Qarorlar — `docs/DECISIONS.md`, tarix — `docs/CHANGELOG.md`
> va `docs/changelogs/`, kunlik hisobotlar — #4. Holatning yagona manbai — GitHub Issues (label'lar).

## Sog'liq
- Holat: **Yashil** (2026-12-07, tungi run 2/2): main CI yashil (`good-2026-12-07-0009-1257520`), ochiq
  `alert:red-light` yo'q (#272/#273/#275 main-guard — soxta, izohlangan). 7 kunda rad etilgan PR 0. Backend lokal
  1529 passed (≈96%). Tuzatish urinishlari: 0.
- Topilgan tartibga bog'liq test: `test_grd_03_migration_0010_reversible` bazani qotirilgan `0010` ga qaytarardi —
  yangi migratsiya ustuni keyingi testlarda yo'qolardi → leaf'ga qaytaradigan qilindi (PR #478).

## Hozirgi holat
- Reliz **R1 (MVP)**: I3 — yakuni qoldi (#167); I4 — yakuni #233; I5 davom etmoqda.
- Ish tartibi: Claude (tungi, bulut, `agent:claude`) + Gemini (egasining kompyuterida, `agent:gemini`) — `AGENTS.md`.
- Tungi run 2/2 (7-dekabr, effort high): Claude #410 AGR-03 navbat chegaralari (PR #478: `worker_lost`,
  `requeued_at`, timeout zanjiri 80 < 90 < 100 < 110 < 180 s), #414 NFR-08 OpenAPI umumiy Field'lar + shartnoma
  testi (shu PR; `schema.d.ts` qayta yaratildi). Jami 4 ball. Gemini'ning ochiq PR'i yo'q edi.
- CHANGELOG qo'lda yozilmaydi: `scripts/changelog.py` (haftalik review). Reja — GitHub Milestones (#267).

## Keyingi task
- Claude: #416 (NFR-01, medium), #365 (AUTH profil, high), #312 (RPT-03, high), #278 (CI auto-merge, high);
  so'ng #309, #304, #302; #167 (I3 yakuni), #233 (I4 yakuni).
- Gemini: #448 (ready, AI-07), #450 (`status:blocked` → #414 merge bo'lgach `ready`: tiplar endi `schema.d.ts` da
  to'g'ri), #376 (in-progress); qolgani Claude backend'larini kutadi.
- Dispetcher (egasining 2026-12-04 qarori): tungi run Claude'ning tayyor issue'lari ichidagi **eng yuqori** effort'da
  ochiladi; bog'liq issue'lar `status:blocked`. Ulush 50/30/20 — ikkala agent birga.

## Bloklar (egasining javobi yoki harakati kerak)
- Prod AI: `GEMINI_API_KEY` serverga (egasi, ~2026-12-07; Claude yo'riqnoma beradi so'ralganda).
- Server, domen va HTTPS — muddati noma'lum (deploy, smoke, tiklash sinovi shunga bog'liq).
- Sertifikatda universitet logotipi ruxsati (I5 gacha).
- **AI limitlari (AI-05, #230):** SRS'da raqam yo'q — default talabaga 30/kun, platformaga 1000/kun
  (`AI_DAILY_LIMIT_PER_STUDENT`, `AI_DAILY_LIMIT_TOTAL`). Mos keladimi? Tavsiya: pilotda shu, keyin loglarga qarab.
- **Mustaqil topshiriq (#376):** kontentda testlar yo'q; #376 qilinmaguncha tavsiya ball maksimal 75 (sertifikat ≥ 90).

## Tezlik va MVP prognozi
> Har yakshanba haftalik review to'ldiradi. Ball: M = 2, S = 1.
| Hafta | Yopilgan ball | Runlar | Qoldiq (taxmin) | MVP prognozi |
| --- | --- | --- | --- | --- |
| 2026-11-22 (boshlang'ich) | 4 (R0-01, R0-02) | 1 interaktiv | ~394 (R0 24 + R1 kodi 240 + kontent 130) | 8–10 hafta (2027 yanvar oxiri – fevral boshi) |
| 2026-11-29 | 129 (77 issue; 23–24-noyabr 95, 25–29-noyabr ~23) | ~31 (tungi 13 + kunduzgi/custom 18) | ~110 (R0 server ~6, I3 qoldig'i ~5, I4 ~45, I5 ~45, kontent ~10) — qayta baholandi | 2026-12-14 … 2026-12-27 (oxirgi 5 kun tezligi ~30–60 ball/hafta) |
| 2026-12-06 | 125 (85 issue: Gemini 73, Claude 23, label'siz ~29; 17 bug — audit) | ~19 (tungi 13 + Gemini kunduzgi 6) | ~89 (ochiq R1 83 + R0 server ~6); Claude navbati ~50 ball | Kod: 2026-12-16 … 2026-12-27 (Claude ~25–35 ball/hafta — cheklovchi); pilot — server/domen'ga bog'liq |

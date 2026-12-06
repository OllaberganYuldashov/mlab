# PROGRESS — L1 · MLab holati

> Faqat joriy holat, ≤ 50 qator (audit 2026-12-02). Qarorlar — `docs/DECISIONS.md`, tarix — `docs/CHANGELOG.md`
> va `docs/changelogs/`, kunlik hisobotlar — #4. Holatning yagona manbai — GitHub Issues (label'lar).

## Sog'liq
- Holat: **Yashil** (2026-12-06, tungi run 1/2): main CI yashil (`good-2026-12-06-2014-aa2b455` va keyingilar), ochiq
  `alert:red-light` yo'q (#272/#273/#275 main-guard — soxta, izohlangan). 7 kunda rad etilgan PR 0; `type:bug` 32 —
  audit #404 topilmalari (regressiya emas). Backend lokal 1495–1499 passed (≈96%).
- Topilgan "flaky" test: ADM-03 `"8080"` disk baytlarida tasodifan chiqardi → PR #471 (merge). Tuzatish urinishlari: 0.

## Hozirgi holat
- Reliz **R1 (MVP)**: I3 — yakuni qoldi (#167); I4 — yakuni #233; I5 davom etmoqda.
- Ish tartibi: Claude (tungi, bulut, `agent:claude`) + Gemini (egasining kompyuterida, `agent:gemini`) — `AGENTS.md`.
- Tungi run 1/2 (6-dekabr, effort high): Gemini PR'lari #463–#470 ko'rib chiqildi va merge (konfliktlar va kichik
  tuzatishlar Claude'da: #467 umumiy throttle, #470 Pillow aniq bog'liqlik + katta rasm dekodlashdan oldin rad).
  Claude: #440 AGR-03/AGR-07 (PR #472), #436 MON-01 (PR #473), #435 NFR-16 (PR #474), #415 SEC-07 (PR #476),
  #475 NFR-01 async middleware (shu PR; #448 ning old sharti). Jami 5 ball.
- CHANGELOG qo'lda yozilmaydi: `scripts/changelog.py` (haftalik review). Reja — GitHub Milestones (#267).

## Keyingi task
- Claude: #414 (NFR-08 P0, OpenAPI), #410 (AGR-03, navbat retry), #416 (NFR-01); review (high) #437–#439 bajarildi
  (Gemini). So'ng #365, #312, #309, #304, #302, #278; #167; #233 (I4 yakuni).
- Gemini: #448 (`status:blocked` → #475 merge bo'lgach `ready`), #376 (in-progress); qolgani Claude backend'larini kutadi.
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

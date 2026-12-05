# PROGRESS — L1 · MLab holati

> Faqat joriy holat, ≤ 50 qator (audit 2026-12-02). Qarorlar — `docs/DECISIONS.md`, tarix — `docs/CHANGELOG.md`
> va `docs/changelogs/`, kunlik hisobotlar — #4. Holatning yagona manbai — GitHub Issues (label'lar).

## Sog'liq
- Holat: **Yashil** (2026-12-06, haftalik review; butun hafta Yashil, qizil/sariq 0): main CI yashil (3a16912 dan keyin #423–#427 merge), ochiq `alert:red-light`
  yo'q (#272/#273/#275 main-guard — soxta, izohlangan). Audit #404 topilmalari (#409–#421) — yashirin eski nuqsonlar,
  regressiya emas. Backend 1406+ (96,7%) — lokal yashil.
- Oxirgi yashil nuqta: `good-*` teglaridan eng yangisi (`git tag -l 'good-*' | tail -1`).
- Tuzatish urinishlari: 0.

## Hozirgi holat
- Reliz **R1 (MVP)**: I3 — yakuni qoldi (#167); I4 — AI tutor: #229, #231 Gemini'da yopildi, yakuni #233; I5 boshlandi.
- Ish tartibi: Claude (tungi, bulut, `agent:claude`) + Gemini (egasining kompyuterida, Docker bilan, `agent:gemini`) — `AGENTS.md`.
- Tungi run 1/2 (5-dekabr, effort high) — audit #404 tuzatishlari: #409 AGR-05/CNT-06 P0 — urinish savollari nusxasi
  (daraja/import o'zgarsa ham buzilmaydi, migratsiya + backfill; PR #428), #411 AI-04 — boshqa ID/telefon va apostrof
  variantlari (PR #429), #412 AGR-05 — `code_flags` taxalluslari Python sohasi bo'yicha (PR #430), #413 SEC-07 —
  chiqarilgan talaba yoza olmaydi (shu PR). Jami 5 ball. Gemini audit PR'lari #423–#427 dispetcherda ko'rilib merge bo'ldi.
- Haftalik review (2026-12-06): auto-merge PR'lar toza (skip/xfail 0, o'chirilgan test 0, coverage chegarasi o'zgarmagan);
  audit #404 qoldig'i va review → #434–#447, tech-debt #448–#450; #318 effort high → medium. CHANGELOG → `docs/changelogs/`.
- CHANGELOG endi qo'lda yozilmaydi: `scripts/changelog.py` (haftalik review). Reja — GitHub Milestones (#267).

## Keyingi task
- Claude (audit qoldig'i): #414 (NFR-08 P0, OpenAPI), #410 (AGR-03, navbat retry), #415 (SEC-07, LabWork ko'chirish),
  #416 (NFR-01); review (high) #434, #437–#440, #448; (medium) #435, #436. So'ng #376, #302, #303, #312, #365, #367, #354,
  #357, #278; #167; #233 (I4 yakuni).
- Gemini (ready, 12 ball): #441–#447, #449; qolgani Claude backend'larini kutadi (`status:blocked`, bog'liqlik izohda).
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

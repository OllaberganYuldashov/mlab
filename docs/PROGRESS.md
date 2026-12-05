# PROGRESS — L1 · MLab holati

> Faqat joriy holat, ≤ 50 qator (audit 2026-12-02). Qarorlar — `docs/DECISIONS.md`, tarix — `docs/CHANGELOG.md`
> va `docs/changelogs/`, kunlik hisobotlar — #4. Holatning yagona manbai — GitHub Issues (label'lar).

## Sog'liq
- Holat: **Yashil** (2026-12-05, tungi run 2/2): main CI yashil (4bb1101), ochiq `alert:red-light` yo'q (#272/#273/#275 main-guard — soxta, izohlangan). Backend 1304+ (96,8%), frontend 235 (92,9%) — lokal yashil.
- Oxirgi yashil nuqta: `good-*` teglaridan eng yangisi (`git tag -l 'good-*' | tail -1`).
- Tuzatish urinishlari: 0 (PR #375 da ruff E501 — CI'da ushlandi, 1 urinishda tuzatildi; sabab: ruff'dan keyin izoh qo'shilgan).

## Hozirgi holat
- Reliz **R1 (MVP)**: I3 — yakuni qoldi (#167); I4 — AI tutor: #228, #230 yopildi; #229 (Gemini), #231, yakuni #233; I5 boshlandi.
- Ish tartibi: Claude (tungi, bulut, `agent:claude`) + Gemini (egasining kompyuterida, Docker bilan, `agent:gemini`) — `AGENTS.md`.
- Tungi run 2/2 (5-dekabr, effort high): #230 AI-05/AI-06/MON-02 — talabaga va platformaga kunlik AI limiti (Toshkent kuni,
  shartli UPDATE — poyga testi bilan), har murojaat logi, o'qituvchi logi API, plitkada AI soni (PR #375); #301 GRD-01 —
  kurs vaznlari (yig'indisi 100), yakuniy ball xizmati va API (PR #377); #315 ADM-03 — tizim holati API (shu PR). Jami 5 ball.
- CHANGELOG endi qo'lda yozilmaydi: `scripts/changelog.py` (haftalik review). Reja — GitHub Milestones (#267).

## Keyingi task
- Claude (high): #376 (yangi: mustaqil topshiriqni topshirish va avtobaholash — GRD-01 ning 25 bali manbai), #302 (GRD-02,
  #301 dan keyin ochiladi), #303, #312, #365, #367, #278; #167 (medium); so'ng #233 (I4 yakuni).
- Gemini: #229; #231 (#230 yopildi — endi faqat #229 ni kutadi); #316 (#315 dan keyin), #317 (#303 ni kutadi); UI/kontent #346–#363.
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

# PROGRESS — L1 · MLab holati

> Faqat joriy holat, ≤ 50 qator (audit 2026-12-02). Qarorlar — `docs/DECISIONS.md`, tarix — `docs/CHANGELOG.md`
> va `docs/changelogs/`, kunlik hisobotlar — #4. Holatning yagona manbai — GitHub Issues (label'lar).

## Sog'liq
- Holat: **Yashil** (2026-12-04, tungi run 1/2): main CI yashil (af9d33e), ochiq `alert:red-light` yo'q (#272/#273/#275 main-guard — soxta, izohlangan). Backend 1230 (96,9%), frontend 92,9%, e2e 76 — lokal yashil.
- Oxirgi yashil nuqta: `good-*` teglaridan eng yangisi (`git tag -l 'good-*' | tail -1`).
- Tuzatish urinishlari: 0.

## Hozirgi holat
- Reliz **R1 (MVP)**: I3 — yakuni qoldi (#167, #214); I4 — AI tutor (#228 → #229–#231), yakuni #233; UI — #262, #248 (#245–#247 yopildi).
- Ish tartibi: Claude (tungi, bulut, `agent:claude`) + Gemini (egasining kompyuterida, Docker bilan, `agent:gemini`) — `AGENTS.md`.
- Tungi run 1/2 (4-dekabr, effort high): #211 AGR-05 — koddagi hook naqshlari AST bilan aniqlanadi va shubhali
  holatlar panelida ko'rinadi (PR #372); #228 AI-04/AI-07 — `tutor` ilovasi: fake/gemini provayderi, server proksisi
  `POST /api/labs/{code}/tutor`, PII tozalash, cheklangan retry; security-reviewer — HIGH yo'q, MEDIUM/LOW tuzatildi
  (PR #373); #300 ADR-0009 — XlsxWriter va ReportLab (QR — ReportLab vidjeti), PR #374. Jami 5 ball.
- CHANGELOG endi qo'lda yozilmaydi: `scripts/changelog.py` (haftalik review). Reja — GitHub Milestones (#267).

## Keyingi task
- Claude (high): #230 (AI limiti va log — #228 dan keyin ochildi; prod'da AI yoqishdan oldin shart), #167 (#211 yopildi),
  #278, #301, #312, #365, #367; #315 (medium); so'ng #233 (I4 yakuni).
- Gemini: #229 (#228 yopildi — tayyor); #231 #229 va #230 ni kutadi (`status:blocked`); javobni oddiy matn sifatida ko'rsatish.
- I5 va KONTENT issue'larga bo'lindi (2026-12-04, egasining so'rovi — Gemini navbati bo'sh qolgan edi): I5 #300–#320
  (Milestone `I5 — Baholash va qabul`), kontent #321–#332 (`iter:KONTENT`). Hozir tayyor: Claude #300, #301, #312,
  #315; Gemini #319 va #321–#332; qolganlari `status:blocked` (bog'liqlik issue tavsifida).
- Dispetcher (egasining 2026-12-04 qarori): tungi run Claude'ning tayyor issue'lari ichidagi **eng yuqori** effort'da
  ochiladi; bog'liq issue'lar `status:blocked` (#167 ← #211, #230 ← #228). Ulush 50/30/20 — ikkala agent birga.

- Egasining 2026-12-04 UI/kontent so'rovlari — #345–#368: SRS v2.1 (#345, PR #369 — `needs:owner`), Gemini uchun 13 ta
  tayyor task (#346, #348–#353, #355, #356, #358, #359, #361–#363); profil/chat backend (#365, #367, Claude, high) va
  erkin lab/glossariy SRS PR'ini kutadi.

## Bloklar (egasining javobi yoki harakati kerak)
- Server, domen va HTTPS — muddati noma'lum (deploy, smoke, tiklash sinovi shunga bog'liq).
- Sertifikatda universitet logotipi ruxsati (I5 gacha).

## Tezlik va MVP prognozi
> Har yakshanba haftalik review to'ldiradi. Ball: M = 2, S = 1.
| Hafta | Yopilgan ball | Runlar | Qoldiq (taxmin) | MVP prognozi |
| --- | --- | --- | --- | --- |
| 2026-11-22 (boshlang'ich) | 4 (R0-01, R0-02) | 1 interaktiv | ~394 (R0 24 + R1 kodi 240 + kontent 130) | 8–10 hafta (2027 yanvar oxiri – fevral boshi) |
| 2026-11-29 | 129 (77 issue; 23–24-noyabr 95, 25–29-noyabr ~23) | ~31 (tungi 13 + kunduzgi/custom 18) | ~110 (R0 server ~6, I3 qoldig'i ~5, I4 ~45, I5 ~45, kontent ~10) — qayta baholandi | 2026-12-14 … 2026-12-27 (oxirgi 5 kun tezligi ~30–60 ball/hafta) |

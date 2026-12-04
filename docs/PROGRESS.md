# PROGRESS — L1 · MLab holati

> Faqat joriy holat, ≤ 50 qator (audit 2026-12-02). Qarorlar — `docs/DECISIONS.md`, tarix — `docs/CHANGELOG.md`
> va `docs/changelogs/`, kunlik hisobotlar — #4. Holatning yagona manbai — GitHub Issues (label'lar).

## Sog'liq
- Holat: **Yashil** (2026-12-03, tungi run 2/2): main CI yashil, ochiq `alert:red-light` yo'q (#272/#273/#275 main-guard — soxta, izohlangan). Frontend 234 (93,0%), e2e 74 — lokal yashil.
- Oxirgi yashil nuqta: `good-*` teglaridan eng yangisi (`git tag -l 'good-*' | tail -1`).
- Tuzatish urinishlari: 0.

## Hozirgi holat
- Reliz **R1 (MVP)**: I3 — yakuni qoldi (#167, #214); I4 — AI tutor (#228 → #229–#231), yakuni #233; UI — #262, #248 (#245–#247 yopildi).
- Ish tartibi: Claude (tungi, bulut, `agent:claude`) + Gemini (egasining kompyuterida, Docker bilan, `agent:gemini`) — `AGENTS.md`.
- Tungi run 1/2 (3-dekabr): Gemini #282, #283, #284, #286, #288, #289 merge; Claude #276 (PR #292), #285 (PR #293).
- Tungi run 2/2 (effort medium): Gemini #290 (UI-03 e2e mock'lari API shakliga moslandi) va #291 (main bilan konflikt, LAB-07 havolalari saqlandi) — Claude tuzatdi va ikkalasi merge (#246, #247 yopildi). Medium'da olinadigan `agent:claude` issue yo'q.
- CHANGELOG endi qo'lda yozilmaydi: `scripts/changelog.py` (haftalik review). Reja — GitHub Milestones (#267).

## Keyingi task
- Claude (effort:high run kerak): **#211** (egasi A ni tanlagan, 2026-11-30), **#228**, #278; so'ng #167 (#211 dan keyin), #230 (#228 dan keyin), #233.
- Gemini: #229, #231 (#228 dan keyin); UI yakuni #248 — PR #298 merge (UI iteratsiyasi yopildi, 2026-12-04).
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

# PROGRESS — L1 · MLab holati

> Faqat joriy holat, ≤ 50 qator (audit 2026-12-02). Qarorlar — `docs/DECISIONS.md`, tarix — `docs/CHANGELOG.md`
> va `docs/changelogs/`, kunlik hisobotlar — #4. Holatning yagona manbai — GitHub Issues (label'lar).

## Sog'liq
- Holat: **Yashil** (2026-12-08, run 1/2): main CI yashil (`ed5bb4d`), ochiq `alert:red-light` yo'q
  (#272/#273/#275 main-guard — soxta, izohlangan). Audit #538: 1787 test, 3 marta yashil (95.6%). Tuzatish urinishlari: 0.

## Hozirgi holat
- Reliz **R1 (MVP)**: I3 va I4 **yopildi** (#167, #233 — `docs/iterations/I3.md`, `I4.md`). I5 davom etmoqda.
- Ish tartibi: Claude (tungi, bulut, `agent:claude`) + Gemini (egasining kompyuterida, `agent:gemini`) — `AGENTS.md`.
- 8-dekabr run'lari A–G: #490, #365, #312, #416, #302, #304, #309, #313, #306, #307, #308, #492/#494, #489, #493/#495
  — hammasi merge bo'ldi (tafsilot — #4 hisobotlari).
- Run 1/2 (8-dek, medium): ochiq PR yo'q, `status:ready` issue yo'q — kod yozilmadi, faqat holat (0 ball).
- Audit 2026-12-08 (egasi sessiyalari): #535 xavfsizlik, #536 arxitektura, #537 dizayn/UX, #538 backend funksional —
  tuzatish issue'lari hali ochilmagan ("dispetcher sessiya navbatga qo'yadi"). Topilmalar: P0 ARX-01 (prod compose
  `AI_PROVIDER`/`GEMINI_API_KEY` uzatmaydi), P1 ARX-02 (ASGI + `CONN_MAX_AGE`), S-01/S-02, D-01/D-02, F1 (A02 lab ochilmaydi).

## Keyingi task
- Navbat bo'sh: audit #535–#538 (va 4/5, 5/5) topilmalaridan issue'lar ochilishi kerak (dispetcher/egasi).
  Tavsiya tartibi: ARX-01 (P0, `needs:owner` — `deploy/`), F1, ARX-02, S-02, D-01, D-02. Egasida: #278.
- Gemini: tayyor task yo'q.
- Dispetcher (2026-12-04): run Claude'ning tayyor issue'lari ichidagi **eng yuqori** effort'da; bog'liqlari `blocked`.
  Ulush 50/30/20 — ikkala agent birga (yopilish ko'riklari sabab high vaqtincha yuqori).

## Bloklar (egasining javobi yoki harakati kerak)
- **#278:** PR'ni egasi ochadi (Claude'ning `gh api *merge*` taqiqi "merge" so'zli branch uchun PR yaratishni rad etdi;
  havola — #278 izohida). Keyin `AUTO_MERGE_TOKEN` secret'i (fine-grained PAT). Auto-merge: **o'chiq** — merge skript bilan.
- Deploy'dan oldin server `.env`: `SANDBOX_LAUNCHER_TOKEN` (32+ belgi, #490 merge bo'lgan), `AI_PROVIDER=gemini`
  (ARX-01 tuzatilgach). Prod AI: `GEMINI_API_KEY` serverga (egasi, ~2026-12-07; Claude yo'riqnoma beradi so'ralganda).
- Server, domen va HTTPS — muddati noma'lum (deploy, smoke, tiklash sinovi shunga bog'liq).
- **AI limitlari (AI-05, #230):** SRS'da raqam yo'q — default talabaga 30/kun, platformaga 1000/kun
  (`AI_DAILY_LIMIT_PER_STUDENT`, `AI_DAILY_LIMIT_TOTAL`). Mos keladimi? Tavsiya: pilotda shu, keyin loglarga qarab.
- **Runner qoldiq xavfi (#496, R2):** testlar talaba kodi bilan bitta interpretatorda — soxtalashtirish faqat
  aniqlanadi (#211, qaror A). B variantini R1 da olish kerakmi? Tavsiya: R2 (pilotda INT-04 belgisi yetarli).

## Tezlik va MVP prognozi
> Har yakshanba haftalik review to'ldiradi. Ball: M = 2, S = 1.
| Hafta | Yopilgan ball | Runlar | Qoldiq (taxmin) | MVP prognozi |
| --- | --- | --- | --- | --- |
| 2026-11-22 (boshlang'ich) | 4 (R0-01, R0-02) | 1 interaktiv | ~394 (R0 24 + R1 kodi 240 + kontent 130) | 8–10 hafta (2027 yanvar oxiri – fevral boshi) |
| 2026-11-29 | 129 (77 issue; 23–24-noyabr 95, 25–29-noyabr ~23) | ~31 (tungi 13 + kunduzgi/custom 18) | ~110 (R0 server ~6, I3 qoldig'i ~5, I4 ~45, I5 ~45, kontent ~10) — qayta baholandi | 2026-12-14 … 2026-12-27 (oxirgi 5 kun tezligi ~30–60 ball/hafta) |
| 2026-12-06 | 125 (85 issue: Gemini 73, Claude 23, label'siz ~29; 17 bug — audit) | ~19 (tungi 13 + Gemini kunduzgi 6) | ~89 (ochiq R1 83 + R0 server ~6); Claude navbati ~50 ball | Kod: 2026-12-16 … 2026-12-27 (Claude ~25–35 ball/hafta — cheklovchi); pilot — server/domen'ga bog'liq |

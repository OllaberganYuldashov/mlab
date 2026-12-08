# PROGRESS — L1 · MLab holati

> Faqat joriy holat, ≤ 50 qator (audit 2026-12-02). Qarorlar — `docs/DECISIONS.md`, tarix — `docs/CHANGELOG.md`
> va `docs/changelogs/`, kunlik hisobotlar — #4. Holatning yagona manbai — GitHub Issues (label'lar).

## Sog'liq
- Holat: **Yashil** (2026-12-07, tungi run 1/2): main CI yashil (`9ac64ba`, known-good), ochiq `alert:red-light`
  yo'q (#272/#273/#275 main-guard — soxta, izohlangan). 7 kunda rad etilgan PR 0. Backend lokal 1562 passed (95%).
  Tuzatish urinishlari: 0.

## Hozirgi holat
- Reliz **R1 (MVP)**: I3 va I4 **yopildi** (#167, #233 — `docs/iterations/I3.md`, `I4.md`: security-reviewer,
  incident-thinker, matritsa, NFR-04 o'lchovi 60 talaba → 1,47 s). I5 davom etmoqda.
- Ish tartibi: Claude (tungi, bulut, `agent:claude`) + Gemini (egasining kompyuterida, `agent:gemini`) — `AGENTS.md`.
<<<<<<< HEAD
- Tungi run 1/2 (7-dek, high): Gemini PR #483–#486 merge; Claude #167+#233 (PR #497), #487+#488. 4 ball.
- Run A (8-dek, high): #490 → PR #503 (launcher token + `sandbox` tarmog'i), #278 → branch
  `claude/278-actions-auto-merge` (Actions auto-merge). Ikkalasi `needs:owner`; 3 ball.
- Run C (8-dek, medium): #416 (PR #502, sanagichlar ajratildi + CONCURRENTLY indekslar), #302 (PR #506, faollik
  balli — `docs/learn/grading-activity.md`), #304 (PR #509, jurnal API + Excel), #309 (shu PR, `apps/reports`). 8 ball.

## Keyingi task
- Claude (high): #489 (regrade + deep healthz), #491, #492, #493, #495; #365 (AUTH profil), #312 (RPT-03).
  Egasida: #490 (PR #503), #278 (PR ochilmagan — pastda). Medium: #494.
- Gemini: #317, #364, #368 — shu run'da `blocked` → `ready` (bog'liqliklar yopilgan); qolgani Claude backend'larini
  kutadi (#365 → #366, #307 → #308, #313 → #314). #305 (jurnal UI), #310 (PDF), #311 (hisobotlar UI) — Run C
  backend'lari merge bo'lgach `ready`.
=======
- Tungi run 1/2 (7-dek, high): Gemini PR #483–#486 merge; Claude #167+#233 (PR #497), #487+#488 — 4 ball.
- Run A (8-dek, high): #490 → PR #503 (launcher token + `sandbox` tarmog'i), #278 → branch
  `claude/278-actions-auto-merge` (Actions auto-merge). Ikkalasi `needs:owner`; 3 ball.
- Run B (8-dek, high): #365 AUTH-09 profil backend (PR #505, merge) va #312 RPT-03 faollik jurnali (sessiya,
  qurilma, IP, sahifa; 12 oy saqlash) — 4 ball. #366 (profil UI, Gemini) → `ready`.
- CHANGELOG qo'lda yozilmaydi: `scripts/changelog.py` (haftalik review). Reja — GitHub Milestones (#267).

## Keyingi task
- Claude (high): #489 (regrade + deep healthz), #491, #492, #493, #495.
  Egasida: #490 (PR #503), #278 (PR ochilmagan — pastda). Medium: #416, #309, #304, #302, #494.
- Gemini: #317, #364, #366, #368 — `ready`; qolgani Claude backend'larini kutadi (#309 → #310/#311, #304 → #305,
  #307 → #308, #313 → #314). #508 (RPT-03 frontend) — #312 merge'dan keyin.
>>>>>>> origin/main
- Dispetcher (egasining 2026-12-04 qarori): tungi run Claude'ning tayyor issue'lari ichidagi **eng yuqori** effort'da
  ochiladi; bog'liq issue'lar `status:blocked`. Ulush 50/30/20 — ikkala agent birga (yopilish ko'riklari sabab high
  ulushi vaqtincha yuqori: xavfsizlik va sandbox doim high).

## Bloklar (egasining javobi yoki harakati kerak)
- **#490 / PR #503:** merge'dan OLDIN server `.env` ga `SANDBOX_LAUNCHER_TOKEN` (32+ belgi, `secrets.token_urlsafe(32)`),
  aks holda compose to'xtaydi. PR #500 (#489) bilan `sandbox/launcher.py` da kichik konflikt bo'lishi mumkin.
- **#278:** PR'ni egasi ochadi (Claude'ning `gh api *merge*` taqiqi "merge" so'zli branch uchun PR yaratishni rad etdi;
  havola — #278 izohida). Keyin `AUTO_MERGE_TOKEN` secret'i (fine-grained PAT). Auto-merge: **o'chiq** — merge skript bilan.
- Prod AI: `GEMINI_API_KEY` serverga (egasi, ~2026-12-07; Claude yo'riqnoma beradi so'ralganda).
- Server, domen va HTTPS — muddati noma'lum (deploy, smoke, tiklash sinovi shunga bog'liq).
- Sertifikatda universitet logotipi ruxsati (I5 gacha).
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

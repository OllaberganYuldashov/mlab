# PROGRESS — L1 · MLab holati

> Faqat joriy holat, ≤ 50 qator (audit 2026-12-02). Qarorlar — `docs/DECISIONS.md`, tarix — `docs/CHANGELOG.md`
> va `docs/changelogs/`, kunlik hisobotlar — #4. Holatning yagona manbai — GitHub Issues (label'lar).

## Sog'liq
- Holat: **Yashil** (2026-12-08, run E): main CI yashil (`d258d84`), ochiq `alert:red-light` yo'q
  (#272/#273/#275 main-guard — soxta, izohlangan). Backend lokal 1742 passed (95.5%). Tuzatish urinishlari: 0.

## Hozirgi holat
- Reliz **R1 (MVP)**: I3 va I4 **yopildi** (#167, #233 — `docs/iterations/I3.md`, `I4.md`). I5 davom etmoqda.
- Ish tartibi: Claude (tungi, bulut, `agent:claude`) + Gemini (egasining kompyuterida, `agent:gemini`) — `AGENTS.md`.
- Run A (8-dek, high): #490 → PR #503 (launcher token), #278 → branch (Actions auto-merge); `needs:owner`; 3 ball.
- Run B (8-dek, high): #365 AUTH-09 profil backend (PR #505) va #312 RPT-03 faollik jurnali (PR #510) — 4 ball.
- Run C (8-dek, medium): #416 (PR #502, sanagichlar ajratildi + CONCURRENTLY indekslar), #302 (PR #506, faollik
  balli — `docs/learn/grading-activity.md`), #304 (PR #509, jurnal API + Excel), #309 (PR #511, `apps/reports`). 8 ball.
- Run D (8-dek, high): draft #499/#500/#501/#504 main bilan yangilandi (konfliktlar; `audit/0009` → `0011`).
  #313 RPT-05 "Mening ma'lumotlarim" (PR #513), #306 GRD-05 sertifikat (PR #514) — 4 ball. Egasining javobidan
  keyin: #515 MLab logotipi, #521 sertifikat dizayni (URDU + MLab logotiplari, ballsiz).
- Run G (8-dek, high): draft PR #501 (#492 MON-06, #494 COM-04) main bilan yangilandi va skript bilan merge — 2 ball.
- Run E (8-dek, high): #307 GRD-06/07 — ochiq sertifikat tekshirish API + Admin'da bekor qilish (2 ball); #308 → `ready`.
- Sessiyada (8-dek): #308 GRD-05/06/07 frontend — ochiq `/verify/<token>` sahifasi va "Mening ballarim"da sertifikat PDF havolasi (egasining so'rovi bilan Gemini'dan olindi).
- Run F (8-dek, high, qo'shimcha): draft #499, #500 main bilan yangilandi (#500: launcher token #490 bilan
  konflikt hal qilindi, deep healthz tokensiz); testlar yashil; "ready" amali yana rad etildi — egasi bossin.

## Keyingi task
- Claude: draft PR #500, #504, #499 (kod tayyor) — faqat "ready" kerak (pastda). Egasida: #490 (PR #503), #278.
- Gemini: tayyor task yo'q (#308 Claude bajardi).
- Dispetcher (2026-12-04): run Claude'ning tayyor issue'lari ichidagi **eng yuqori** effort'da; bog'liqlari `blocked`.
  Ulush 50/30/20 — ikkala agent birga (yopilish ko'riklari sabab high vaqtincha yuqori).

## Bloklar (egasining javobi yoki harakati kerak)
- **Draft PR #499, #500, #504:** avtonom sessiyada "ready for review" amali ruxsat klassifikatori tomonidan rad
  etiladi (run 2/2 va run D) — egasi "Ready for review" bossin, keyingi run `merge-if-green.sh` bilan merge qiladi.
- **#490 / PR #503:** merge'dan OLDIN server `.env` ga `SANDBOX_LAUNCHER_TOKEN` (32+ belgi, `secrets.token_urlsafe(32)`),
  aks holda compose to'xtaydi. PR #500 (#489) bilan `sandbox/launcher.py` konflikti run F da hal qilingan.
- **#278:** PR'ni egasi ochadi (Claude'ning `gh api *merge*` taqiqi "merge" so'zli branch uchun PR yaratishni rad etdi;
  havola — #278 izohida). Keyin `AUTO_MERGE_TOKEN` secret'i (fine-grained PAT). Auto-merge: **o'chiq** — merge skript bilan.
- Prod AI: `GEMINI_API_KEY` serverga (egasi, ~2026-12-07; Claude yo'riqnoma beradi so'ralganda).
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

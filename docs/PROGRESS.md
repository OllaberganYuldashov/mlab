# PROGRESS — L1 · MLab holati

> Faqat joriy holat, ≤ 50 qator (audit 2026-12-02). Qarorlar — `docs/DECISIONS.md`, tarix — `docs/CHANGELOG.md`
> va `docs/changelogs/`, kunlik hisobotlar — #4. Holatning yagona manbai — GitHub Issues (label'lar).

## Sog'liq
- Holat: **Yashil (Infra eslatma)** (2026-12-08, tungi run 2/2): oxirgi kod CI (`03da2c4`) yashil; main `63e3710`
  (PR #498 merge) da `main-guard` qadamsiz `startup_failure`, `ci` push'da ishga tushmagan — kod sabab emas
  (PR'larda Actions ishlaydi). Lokal backend 1569 passed + codemap. `alert:red-light` yo'q. Urinishlar: 0.

## Hozirgi holat
- Reliz **R1 (MVP)**: I3 va I4 yopilgan (#167, #233). I5 davom etmoqda — I3/I4 ko'rik topilmalari (#489–#495).
- Ish tartibi: Claude (tungi, bulut, `agent:claude`) + Gemini (egasining kompyuterida, `agent:gemini`) — `AGENTS.md`.
- Tungi run 2/2 (8-dekabr, effort high): 3 ta PR tayyor, testlar yashil, lekin **draft** — "ready for review"
  amalini sessiya ruxsat klassifikatori rad etdi, merge bo'lmadi: #499 (#493+#495 AI-04/AI-05), #500 (#489
  AGR-02), shu PR (#492+#494 MON-06/COM-04). Jami 5 ball. #491 — `blocked` (ACC-01 bilan zid, savol issue'da).
- CHANGELOG qo'lda yozilmaydi: `scripts/changelog.py` (haftalik review). Reja — GitHub Milestones (#267).

## Keyingi task
- Avval: #499, #500 va shu PR'ni ready qilib `scripts/merge-if-green.sh` (egasi yoki keyingi run, ruxsat bo'lsa).
- Claude (high): #490 (launcher tarmog'i — `needs:owner`), #365 (AUTH profil), #312 (RPT-03), #278 (CI auto-merge).
  Medium: #416, #309, #304, #302.
- Gemini: #317, #364, #368 (ready); qolgani Claude backend'larini kutadi (#365 → #366, #309 → #310/#311,
  #304 → #305, #307 → #308, #313 → #314).
- Dispetcher (2026-12-04): tungi run Claude tayyor issue'lari ichidagi **eng yuqori** effort'da; ulush 50/30/20.

## Bloklar (egasining javobi yoki harakati kerak)
- Prod AI: `GEMINI_API_KEY` serverga (egasi, ~2026-12-07; Claude yo'riqnoma beradi so'ralganda).
- Server, domen va HTTPS — muddati noma'lum (deploy, smoke, tiklash sinovi shunga bog'liq).
- Sertifikatda universitet logotipi ruxsati (I5 gacha).
- **AI limitlari (AI-05, #230):** SRS'da raqam yo'q — default talabaga 30/kun, platformaga 1000/kun
  (`AI_DAILY_LIMIT_PER_STUDENT`, `AI_DAILY_LIMIT_TOTAL`). Mos keladimi? Tavsiya: pilotda shu, keyin loglarga qarab.
- **#491 (AGR-07):** qabul mezoni "oyna yopiq → mustaqil topshiriq 404" SRS ACC-01 ("mustaqil topshiriq doim
  ochiq") bilan zid. Tavsiya A: ACC-01 saqlanadi, zaxira yo'l faqat mavzu kursda borligini tekshiradi.
- **Draft PR'lar (#499, #500, shu PR):** avtonom sessiyada "ready for review" rad etildi — egasi ready qilsin
  yoki dispetcher sessiyasiga ruxsat bersin (merge baribir faqat skript orqali).
- **Runner qoldiq xavfi (#496, R2):** testlar talaba kodi bilan bitta interpretatorda — soxtalashtirish faqat
  aniqlanadi (#211, qaror A). B variantini R1 da olish kerakmi? Tavsiya: R2 (pilotda INT-04 belgisi yetarli).

## Tezlik va MVP prognozi
> Har yakshanba haftalik review to'ldiradi. Ball: M = 2, S = 1.
| Hafta | Yopilgan ball | Runlar | Qoldiq (taxmin) | MVP prognozi |
| --- | --- | --- | --- | --- |
| 2026-11-22 (boshlang'ich) | 4 (R0-01, R0-02) | 1 interaktiv | ~394 (R0 24 + R1 kodi 240 + kontent 130) | 8–10 hafta (2027 yanvar oxiri – fevral boshi) |
| 2026-11-29 | 129 (77 issue; 23–24-noyabr 95, 25–29-noyabr ~23) | ~31 (tungi 13 + kunduzgi/custom 18) | ~110 (R0 server ~6, I3 qoldig'i ~5, I4 ~45, I5 ~45, kontent ~10) — qayta baholandi | 2026-12-14 … 2026-12-27 (oxirgi 5 kun tezligi ~30–60 ball/hafta) |
| 2026-12-06 | 125 (85 issue: Gemini 73, Claude 23, label'siz ~29; 17 bug — audit) | ~19 (tungi 13 + Gemini kunduzgi 6) | ~89 (ochiq R1 83 + R0 server ~6); Claude navbati ~50 ball | Kod: 2026-12-16 … 2026-12-27 (Claude ~25–35 ball/hafta — cheklovchi); pilot — server/domen'ga bog'liq |

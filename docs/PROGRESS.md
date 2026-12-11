# PROGRESS — L1 · MLab holati

> Faqat joriy holat, ≤ 50 qator (audit 2026-12-02). Qarorlar — `docs/DECISIONS.md`, tarix — `docs/CHANGELOG.md`
> va `docs/changelogs/`, kunlik hisobotlar — #4. Holatning yagona manbai — GitHub Issues (label'lar).

## Sog'liq
- Holat: **Yashil** (2026-12-12, run 2/2): main CI yashil (`4f09a7e`), lokal backend 1666 passed (yiqilgan yagona
  `test_codemap` — run vaqtida qo'shilgan yangi fayl), ochiq `alert:red-light` yo'q (main-guard #272/#273/#275 — soxta).
- Kuzatuv: `test_agr_03_547_budget` dagi 2 ta test faqat parallel og'ir yuklamada (frontend + e2e bilan bir vaqtda)
  yiqildi, alohida 8/8 o'tadi — vaqtga sezgir; CI'da takrorlansa, issue ochiladi.

## Hozirgi holat
- Reliz **R1 (MVP)**: I3 va I4 **yopildi** (#167, #233). I5 qoldig'i: #318 (yuklama), #320 (yakun) — `blocked`.
- Ish tartibi: Claude (tungi, bulut, `agent:claude`) + Gemini (egasining kompyuterida, `agent:gemini`) — `AGENTS.md`.
- **2026-12-10 rejalashtirish (egasi bilan):** yangi iteratsiya **I6 "Pilotdan oldin (audit va egasi talablari)"**
  (milestone 6, `iter:I6`) — **68 issue, 110 ball** (#542–#609): Claude 37 issue / 62 ball, Gemini 31 issue / 48 ball;
  ready 48, blocked 20 (bog'liqlik). Effort: low 34% / medium 31% / high 35% (high — xavfsizlik, auth, migratsiya).
  Qarorlar — `docs/DECISIONS.md` (2026-12-10), R2 va rad etilgan g'oyalar — `docs/IDEAS.md`.
- SRS v2.2 — PR #541 (`needs:owner`): ACC-13, AGR-10, CNT-12, MON-09–10, COM-07–09, AUTH-10, RPT-06, GAM-01–07.
- **2026-12-12 run 2/2 (5 ball):** #561 parallel birinchi tasdiqlash va NUL/surrogat → 400 `invalid_text` (PR #623),
  #560 baho < 90 bo'lsa `certificate_warning` + bekor qilingandan keyin qayta berish, qisman unikal (PR #624),
  #562 DRF va parol xabarlari o'zbekcha — `locale/uz` + `config/po.py` (shu PR).
- **2026-12-11 run 1/2 (5 ball):** #555 IntegrityNote/AuditLog indekslari (PR #620), #547 sandbox umumiy byudjeti
  25 s + ketma-ket vaqt tugashiga 60 s cooldown (PR #621, security-reviewer), #552 tutor kvotasi faqat vaqtinchalik
  xatoda qaytadi + AI murojaatlari 183 kunda tozalanadi (PR #622).

## Keyingi task
- Claude (tavsiya tartibi): #544 tarmoq (S-05, `needs:owner`) va #575 LAN pilot — ikkalasi `deploy/compose.prod.yaml`
  ni o'zgartiradi, PR #611 bilan to'qnashmasligi uchun #611 merge bo'lgach; #567, #565; so'ng egasi talablarining backend'i (#569 presence, #570 progress, #568 talaba kartasi, #567, #572, #573, #574).
- Gemini: #579 mock-up (egasi tanlaydi), #593 mustaqil topshiriq UI (P1), #594 avtosaqlash, #595 sessiya, #583 layout,
  keyin #584–#598.
- Dispetcher (2026-12-04): run Claude'ning tayyor issue'lari ichidagi **eng yuqori** effort'da; bog'liqlari `blocked`.

## Bloklar (egasining javobi yoki harakati kerak)
- **#541 (SRS v2.2)** — egasi ko'rib merge qiladi. **#579** — mock-up tayyor bo'lgach variant tanlash (lab va monitor).
- **#592 apostrof (D-18):** rasmiy `ʻ`/`ʼ` (A) yoki ASCII `'` qoladi (B)? Tavsiya: B pilotgacha, A — R2 da.
- **PR #611 (#542, `needs:owner`)** — `deploy/compose.prod.yaml`: server `.env` ga `AI_PROVIDER=gemini`, `GEMINI_API_KEY`,
  `DOCKER_GID` kerak. Keyingi `needs:owner`: #544, #548, #549, #550, #551, #558, #575 (deploy/ yoki CLAUDE.md).
- **#278:** PR'ni egasi ochadi; keyin `AUTO_MERGE_TOKEN`. Auto-merge: **o'chiq** — merge skript bilan.
- Deploy'dan oldin server `.env`: `SANDBOX_LAUNCHER_TOKEN`, `AI_PROVIDER=gemini` + `GEMINI_API_KEY` (#542 dan keyin),
  SMTP va `ALERT_EMAIL_TO` (#551), `BACKUP_AGE_RECIPIENT` (#549), `REDIS_PASSWORD` (#544).
- Server/LAN pilot sanasi — egasida (LAN profili #575).

## Tezlik va MVP prognozi
> Har yakshanba haftalik review to'ldiradi. Ball: M = 2, S = 1.
| Hafta | Yopilgan ball | Runlar | Qoldiq (taxmin) | MVP prognozi |
| --- | --- | --- | --- | --- |
| 2026-11-22 (boshlang'ich) | 4 (R0-01, R0-02) | 1 interaktiv | ~394 (R0 24 + R1 kodi 240 + kontent 130) | 8–10 hafta (2027 yanvar oxiri – fevral boshi) |
| 2026-11-29 | 129 (77 issue; 23–24-noyabr 95, 25–29-noyabr ~23) | ~31 (tungi 13 + kunduzgi/custom 18) | ~110 (R0 server ~6, I3 qoldig'i ~5, I4 ~45, I5 ~45, kontent ~10) — qayta baholandi | 2026-12-14 … 2026-12-27 (oxirgi 5 kun tezligi ~30–60 ball/hafta) |
| 2026-12-06 | 125 (85 issue: Gemini 73, Claude 23, label'siz ~29; 17 bug — audit) | ~19 (tungi 13 + Gemini kunduzgi 6) | ~89 (ochiq R1 83 + R0 server ~6); Claude navbati ~50 ball | Kod: 2026-12-16 … 2026-12-27 (Claude ~25–35 ball/hafta — cheklovchi); pilot — server/domen'ga bog'liq |

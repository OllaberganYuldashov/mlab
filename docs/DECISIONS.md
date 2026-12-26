# DECISIONS — egasining qarorlari (eng yangisi tepada)

> Audit (2026-12-02) "1 fakt = 1 joy": qarorlar tarixi shu yerda, `docs/PROGRESS.md` da faqat joriy holat.
> Run har safar to'liq o'qimaydi — kerak bo'lganda `Grep` bilan qidiradi. Yangi qaror — shu faylning tepasiga.

## 2026-12-22 (sessiyada)
- **Pilotgacha olinadigan yangi imkoniyatlar (#721, SRS v2.3):** 7 yo'nalishdan faqat LAB-13 (maslahat zinapoyasi), LAB-14 ("avval
  taxmin qil"), AI-10 (ustoz konteksti va yordam darajasi), AI-11 (yechim sizishi), AI-12 ("yuraklar"), MON-11 (faol vaqt) — I6,
  issue'lar #722–#733. Bilim modeli (mastery), missiyalar, reytinglar, Arena — pilotdan keyin.
- **Duet materiallari ajratiladi:** yo'riqnomalar public `docs/duet/` da, test kalitlari va 7 yo'nalish spetsifikatsiyasi — yopiq
  `MLab-content-private` da; aldashga qarshi aniq chegaralar public issue, PR va hujjatga yozilmaydi.
- **Topshirish navbatini qisqartirish tartibi (`docs/duet/02`):** o'lchash → iliq konteynerlar (#727) → talaba bo'yicha alohida
  parametrlar → darhol baholash. Shu tartib 02-yo'riqnomadagi PR tartibidan ustun: 2b birinchi keladi, sandbox yagona hakam qoladi.
- **ADR raqamlari (taklif, #721 bilan tasdiqlanadi):** 0015 — darhol baholash, 0016 — mastery, 0017 — arena. Yopiq
  spetsifikatsiyadagi 0015/0016 shu jadval bo'yicha o'qiladi.
- **Yopiq kontent tekshiruvi GitHub Actions'siz:** private repo uchun billing tuzatilmaydi; `check-private.sh` ni sessiya yuritadi — kontent, baholash,
  sandbox yoki kontent yuklovchisi o'zgargan PR'da merge'dan oldin va haftada bir marta (ADR-0014, `nightly-run.md`).
- **Yopiq kontentni ajratish, 0-bosqich:** yashirin testlar, yechimlar, variantlar va mavzu testlari `MLab-content-private` ga
  ko'chadi, `content/` ustiga overlay qilinadi (ADR-0014). PR-1 — skript va testlar; fayllarni o'chirish va deploy — PR-2, egasi merge qiladi.

## 2026-12-21 (sessiyada)
- **Dizayn mock-up tanlovi (#579):** laboratoriya — **Variant B, 3 panelli IDE** (chapda topshiriq/izohlar/urinishlar,
  markazda notebook, o'ngda yig'iladigan AI tutor) → #580; jonli panel — **Variant B, guruhlangan ro'yxat + doimiy drawer**
  (Diqqat talab · Faol · Qolganlar, o'ngda kod paneli) → #581. Mock-up'lar: `docs/design/lab-variants.html`, `monitor-variants.html`.
- **Modul kartochkalari kerak emas (#644, CNT-12):** ma'ruzalar sahifasida faqat har mavzuning ma'ruza, test va
  laboratoriya holati belgilari qoladi (#601). SRS CNT-12 dagi "modul kartochkalari" iborasini egasi olib tashlaydi.

## 2026-12-10 (sessiyada — rejalashtirish, I6)
- **Hammasi pilotdan oldin** (R2 deb belgilanganlardan tashqari): audit #535–#540 tuzatishlari va quyidagi yangi talablar
  — iteratsiya **I6 "Pilotdan oldin"**, issue'lar #542–#609. SRS o'zgarishlari — PR #541 (v2.2, egasi merge qiladi).
- **Audit savollariga javoblar:**
  1. Server izolyatsiyasi (S-01): **kerak emas** — MLab alohida serverda bo'ladi; gVisor R2 dan keyin (`docs/IDEAS.md`).
     Olinadi: S-05 (ichki tarmoq `internal: true`, Redis paroli; P2 → P1) va S-04 (launcher tokeni faqat worker va launcher'da).
  2. A01/A02 (F1): **A** — har lab o'z mavzusida, importda "bir mavzu — bir lab" tekshiruvi.
  3. Testlarni aldash (S-02): **A** — `code_flags` kuchaytiriladi, runner'da toza builtins nusxasi; #496 R2 da qoladi.
  4. Sertifikat (F3): **A** — baho < 90 ga tushsa o'qituvchiga ogohlantirish, bekor qilish admin qo'lida; bekor qilingandan
     keyin ≥ 90 da yangi raqam bilan qayta beriladi.
  5. Challenge (F8): **A** — SRS'da R1 uchun "faqat matn".
  6. Ogohlantirish kanali (ARX-03): **B** — email.
  7. PG ulanish puli (ARX-02): **A** — Django 5.2 psycopg pool, qisqa ADR.
  8. Dizayn jarayoni: **A** — laboratoriya va jonli panel uchun avval `docs/design/` da 2 variantli statik mock-up (Gemini),
     egasi tanlaydi, keyin quriladi.
- **P2 → P1 ko'tarildi:** #540 F2 (oyna qayta ochilganda avtosaqlash), #535 S-05, #540 F3 (sessiya tugashi → login).
- **"Mening ma'lumotlarim" (RPT-05):** faqat 5 bo'lim — Profil va akkaunt; Guruh va a'zolik; Ballar; Faollik va sessiyalar;
  Sertifikat. **JSON eksport olib tashlanadi.** Huquqiy eslatma: talabaning shaxsga doir ma'lumotlariga kirish huquqi
  sahifa orqali (ko'rish) ta'minlanadi; nusxa kerak bo'lsa o'qituvchi yoki admin orqali so'raladi. Siyosat matni
  universitet yuristi bilan kelishilganda (SRS 7, ochiq savol) shu band ham tekshiriladi. Sertifikat "Mening ballarim"da ham
  turadi (#532 da qilingan — `MyScoresPage` → `MyCertificates`, tekshirildi).
- **O'qituvchi uchun "Talaba kartasi" (RPT-06):** talabaning barcha ma'lumotlari, qachon qaysi sahifaga kirgani va nima
  qilgani, natijalari, AI tutor savollari — faqat o'z guruhi (IDOR testi). Guruh ma'lumotlarini eksport qilish qoladi
  (RPT-01/02 Excel/PDF; yetishmasa to'ldiriladi).
- **Jonli panel (MON-09/10):** har talaba onlayn/oflayn, onlaynlar qaysi sahifada va nima qilyapti; "faqat onlayn" filtri;
  ulanish indikatori (yashil/sariq/qizil) va yuqori panelda "Jonli (N)" chipi.
- **Ma'ruzalar sahifasi (CNT-12):** ma'ruza ko'rilgan/ko'rilmagan, test ishlangan/ishlanmagan, lab topshirilgan/jarayonda/
  boshlanmagan; modul kartochkalari (darslar, lab x/y, foiz).
- **Gamifikatsiya (GAM, yangi SRS bo'limi):** XP faqat server tasdiqlagan hodisalardan, kunlik chegara, rasmiy bahoga
  ta'sir qilmaydi; darajalar va ML unvonlari ("Data Explorer" → "Junior ML Engineer" → "ML Engineer" → "ML Researcher");
  nishonlar; guruh reytingi: "Sizning o'rningiz", top-3, guruh va davr filtri, ±5, nofaollarni yashirish, maxfiylik
  (faqat ko'rinadigan ism, reytingdan yashirinish); yuqori panelda XP va daraja. Model va hisob qoidalari — ADR.
- **Qat'iy ketma-ketlik (ACC-13):** guruh sozlamasi, default o'chiq; ma'ruza → lab → test → keyingi mavzu; qulf backend'da
  (har endpoint) va UI'da (belgi va sabab). SRS ACC-01 ga istisno.
- **O'qituvchi ko'rib chiqish rejimi (AGR-10):** lab va testlarni talaba kabi ishlatadi; natija bahoga, jurnalga, reytingga
  yozilmaydi.
- **Kirish oynalari sozlamasi:** har mavzu uchun bitta "Sozlash" dialogi, kalendar va vaqt tanlagich (Asia/Tashkent);
  "Nazorat rejimi" "Hozir ochish"da ham saqlanadi (bug, #566).
- **Chat (COM-07–09):** talaba uchun alohida "Chat" sahifasi (Telegram uslubi), rasmni sudrab tashlash va Ctrl+V; Enter —
  yuborish, Shift+Enter — yangi qator, o'qilmaganlar, mute, pin, "faqat menda o'chirish"; Python kod bloklari
  (ranglash, "laboratoriyaga nusxalash").
- **Bitta faol sessiya (AUTH-10):** faqat nazorat rejimidagi oyna paytida (kompyuter xonasida joy almashish sabab doim emas).
- **LAN pilot:** egasi o'z kompyuterini lokal tarmoqda server qilib pilot o'tkazishi uchun compose profili va
  `docs/learn/lan-pilot.md` (Windows Docker Desktop + WSL2, NTP majburiy, firewall, kabel, Pyodide oldindan yuklash).
- **R2 ga (issue emas) va rad etilganlar** — `docs/IDEAS.md`.
- **Taqsimot:** backend, xavfsizlik, ekspluatatsiya, migratsiya — Claude; frontend va dizayn — Gemini; aralash ishlar ikki
  issue (frontend backend'ga `blocked`).

## 2026-12-08 (sessiyada)
- **Mustaqil topshiriq ko'rinishi (#491): A** — SRS ACC-01 saqlanadi: mustaqil topshiriq a'zo talabaga doim
  ochiq (kirish oynasi tekshirilmaydi). Zaxira yo'l (`A01` kodi) faqat topshiriq mavzusi talabaning kursida
  bo'lsa ishlaydi — asosiy (mavzu kodi) yo'l bilan bir xil.

## 2026-12-08 (sessiyada, run E hisobotiga javob — #307)
- **Sertifikatni super admin ham bekor qiladi** (GRD-07): Django Admin'da admin va super admin; audit bilan.

## 2026-12-08 (sessiyada, sertifikat dizayni — #521)
- **Universitet logotipi kerak** (oldingi "logotip kerak emas" javobi o'zgardi): sertifikatda chapda URDU logotipi
  (fayl egasidan — `backend/assets/images/urdu-logo.png`), o'ngda MLab logotipi.
- **Sertifikat dizayni boyitildi:** qo'sh ramka va bezaklar, serif sarlavha, muhr, imzo chizig'i, QR izohi.
- **Jami ball sertifikatda ko'rsatilmaydi.** SRS GRD-05 dagi "ball" bandidan voz kechildi — `docs/SRS.md`
  himoyalangan, uni egasi yangilaydi (ball tizimda saqlanadi va talabaning natijalar sahifasida ko'rinadi).

## 2026-12-08 (sessiyada, run D hisobotiga javob)
- **RPT-05 (#313): A** — o'qituvchining halollik izohlari (`IntegrityNote`) talabaning "Mening ma'lumotlarim"
  eksportiga kirmaydi (o'qituvchining ichki ish yozuvi).
- **GRD-05 (#306): A** — ball 90 dan pastga tushirilsa sertifikat avtomatik bekor qilinmaydi; bekor qilish faqat
  qo'lda, sabab bilan (#307).
- **Logotip (#515):** sertifikatda universitet logotipi kerak emas. MLab platformasining o'z logotipi yaratildi
  ("M" — neyron tarmoq grafi, `frontend/public/favicon.svg`); u sayt sarlavhasida, favicon'da va sertifikatda turadi.

## 2026-12-06 (sessiyada)
- **Gemini `effort:high` ham oladi:** Gemini (Antigravity) Opus 5.5 modelida ishlaydi. Claude'ning high tasklarining
  50% i unga o'tkazildi: #303, #354, #357, #367, #376, #434, #437, #438, #439, #448. Claude'da qoldi: xavfsizlik va
  shaxsiy ma'lumot markazidagilar (#306, #307, #312, #313, #365, #410, #440), CI (#278) va iteratsiya yakunlari (#233, #320).
  Gemini shu issue'larda migratsiya yozishi mumkin; `apps/accounts` (auth) va `sandbox/` taqiqi qoladi
  (#438 da faqat audit yozuvi). Har PR'ni Claude `security-discipline`/`migration-safety` bo'yicha ko'radi.

## 2026-12-05 (sessiyada)
- **AI limitlari (#230): A** — talabaga 30/kun, platformaga 1000/kun; pilotdan keyin loglarga qarab `.env` da.
- **Mustaqil topshiriq (#376): A** — avtomatik baholanadi (SRS 8); kontent testlari Gemini'ga (#380–#382).
- **AI prod'da yoqiladi** (`AI_PROVIDER=gemini`): `off`-rejim kerak emas. Egasi `GEMINI_API_KEY`ni ~2 kun ichida
  serverga qo'yadi; so'raganda Claude qadamma-qadam tushuntiradi (kalit chatga yozilmaydi).

## 2026-12-04 (sessiyada)
- Model doim Opus, effort ish murakkabligiga qarab; ulush low/medium/high = 50/30/20 (faqat Yashil holatda).
- Dispetcher tungi run'ni Claude'ning tayyor issue'lari ichidagi **eng yuqori** effort bilan ochadi; bog'liq issue —
  `status:blocked`.
- I5 va kontent issue'larga bo'lindi (#300–#332); UI/kontent so'rovlari — #345–#368; SRS v2.1 (#369) egasi merge qildi.

## 2026-12-02 (sessiyada, kechki)
- **Gemini lokal:** Antigravity'da bulut avtopiloti yo'q — Gemini run'larini egasi o'z kompyuterida (Windows, Docker
  Desktop) qulay vaqtda ishga tushiradi. Afzallik: Docker bor — lokal smoke (`docker compose`), sandbox bilan
  uchidan-uchiga va hujum testlari Gemini'da (`needs:docker` label'i). Prompt: `docs/prompts/gemini-day-run.md`.
- Gemini patch'i (PR #264) egasi tomonidan qo'llandi: `gemini/` branch'lari, `reviewed:claude` sharti, `AGENTS.md`
  himoyalangan. `main-guard` `viaPR` xatosi va `known-good` 3× → 1× tuzatildi (#266). Eski 143 branch o'chirildi.

## 2026-12-02 (sessiyada, davomi)
- **Audit (Gemini, 2026-12-02):** `needs:owner` joyida qoladi. Claude ma'qullagan qismlar joriy qilinadi:
  skill'lar 47 → 29 (CLAUDE.md jadvalidagilar), agentlar 6 → 3, buyruqlar 6 → 3; CHANGELOG arxivi; qarorlar
  `DECISIONS.md` da; PROGRESS qisqa; JOURNAL faqat haftalik; dashboard Artifact'i avtonom run'dan olib tashlangan.
  CI tejash va `main-guard`/`known-good` tuzatishlari — alohida issue'lar (workflow fayllari — egasi merge qiladi).

## 2026-12-02, sessiyada
- **Claude + Gemini (Antigravity):** Claude — boshqaruvchi (rejalash, arxitektura, xavfsizlik, `effort:high`, tungi
  run'lar, Gemini PR'larini ko'rib chiqish va merge, egasiga hisobot); Gemini — ijrochi (`agent:gemini`, oson va o'rta
  ishlar, kunduzgi avtopilot run'lar, hisobot #4 orqali Claude'ga). Ulush: ~50% Gemini, ~30% Claude, ~20% Claude review.
  Muloqot — GitHub. Branch'lar: `claude/...` va `gemini/...`. Haftalik: Gemini ham mustaqil ko'rik va baho yozadi.
  Jarayon — maksimal sodda: hujjatlash bor, mukammallik emas; ustuvorlik — tezroq bitirish, xavfsizlik, tezlik.
  Qoidalar: `AGENTS.md`, promptlar `docs/prompts/gemini-*.md`. 1-qadam: Gemini arxitektura ko'rigi (`gemini-architecture-review.md`).
- **UI-01: A** — yorug' rejim A (sokin akademik); **qorong'i rejim ham bo'ladi — C ("IDE") palitrasi**, foydalanuvchi
  tanlaydi (tizim / yorug' / qorong'i). Yangi task #262 (UI-02b, M); #245 tokenlari ikkala rejimga, #248 ikkala rejimni tekshiradi.

## 2026-12-01, sessiyada
- **UI dizayn — "A":** I4 dan keyin, I5 dan oldin alohida "UI" mini-iteratsiyasi (#244–#248, ~8 ball). Avval
  UI-01: 3 ta mock-up, egasi tanlaydi; keyin dizayn tizimi, laboratoriya va jonli panel, qolgan sahifalar, WCAG AA.
- **Model va effort:** Sonnet emas — doim Opus 5.5, fikrlash darajasi ish murakkabligiga qarab (`effort:low|medium|high`
  label'lari; dispetcher tungi run'ni navbatdagi issue darajasida ochadi). Qoidalar: `docs/prompts/nightly-run.md`.
  Ulush: **low 50% / medium 30% / high 20%** (ochiq issue'lar ballida); xavfsizlik, sandbox, auth, migratsiya,
  AI'ga shaxsiy ma'lumot — doim high. 2026-12-01 holati: 50 / 31 / 19 %.
  Ulush faqat Yashil holatda; Sariq/Qizil'da tuzatish kerakli darajada (odatda high), keyin yana 50/30/20.

## 2026-11-27, sessiyada
- INT-02: noto'g'ri javobda ball **yarmiga** kamayadi (100 → 50, 40 → 20) — PR #195.
- #193: "Ruxsat: A" — Actions tiklandi (repo vaqtincha public; 1-dekabrda yana private).
- GitHub'ga pul to'lanmaydi; bepul limitdan samarali foydalanish — sifat va tezlik pasaymasligi shart (docs/CI-BUDGET.md).
- Har doim o'zbek tilida javob berish.
- Ish tartibi — **gibrid ("C")**: kechasi avtomatik tungi run'lar (har biri yangi sessiyada), kunduzi egasi haftalik
  limit sarfiga qarab 0–2 ta `/kunduzgi-run` sessiyasini boshqaradi (`docs/prompts/day-run.md`; `run:day` label'i).
  Maqsad: MVP kodi ~7–9-dekabr.

## 2026-11-23, sessiyada
- #38 (Hemis ID tasdiqlash): MVP uchun **A** — hozirgi oqim (o'qituvchi I1 da a'zolikni tasdiqlaydi, nizoda admin
  tuzatadi); **R3 da B** — ro'yxat + bir martalik faollashtirish kodi (#41).
- Deploy: R0 dan keyin server tayyor bo'lishini **kutmasdan R1 ga o'tiladi**. R0-15 (Dockerfile, compose.prod,
  Caddyfile) serversiz qilinadi va tekshiriladi; R0-16 dan serverga bog'liq qism (birinchi deploy, haqiqiy
  smoke test, zaxira sinovi) server tayyor bo'lganda R1 orasida bajariladi. R0 shu qism bilan ochiq qoladi.
- Monobloklar (NFR-02 sinov profili): Intel Core i5 10–12-avlod, **8 GB RAM**, Windows 10/11, **Chrome**.
  I2 dagi Pyodide laboratoriyasi shu profilda sinaladi: xotira byudjeti (brauzer tabi ~1–1,5 GB),
  paketlar soni va yuklanish vaqti shunga qarab tanlanadi; Playwright e2e — Chromium.
- Rozilik matni (SRS 7-bo'lim, Claude taklifi) **yurist tomonidan ma'qullandi** — SRS 12-bo'limdagi bu ochiq
  savol yopildi; matn o'zgarmaydi (`PRIVACY_POLICY_VERSION = 2026-11-22`).
- #34: egasi hammasi avtomatlashgan bo'lishini xohlaydi; main-guard tuzatishi egasi tomonidan qo'llanadi
  (himoyalangan fayl). Claude main-guard ogohlantirishlarini o'zi yopmaydi.

## 2026-11-21/22, sessiyada
- Lockout kaliti — Hemis ID + IP (#11 izohi).
- Hemis ID — 12 xonali, faqat raqam (#8 izohi).
- INT-02: tushunish savollari R1 da variantga bog'liq, oldindan tayyorlangan (I3).
- Merge (2026-11-22, "B"): oddiy PR'larni Claude `merge-if-green.sh` bilan merge qiladi; `needs:owner` PR'larni egasi.
  ("A" — hamma merge Claude'da — rad etildi: auto-mode xavfsizlik tekshiruvi o'z-o'zini merge qilishni bloklagan.)
- Run'lar: har tunda 2 ta (23:23 har kuni, 03:23 dush–shan; yakshanba 03:23 — haftalik review). Hajm: ≥ 2 M yoki 4 S.
- Egasi kunlik hisobotni o'qiydi, savollarga javob beradi va `needs:owner` PR'larni merge qiladi.
- Scheduled task'lar "MLab tungi runlar" sessiyasiga (session_016ErEP48sYh335V6WwbWk5T) xabar yuboradi:
  connector'siz trigger yangi sessiyada repo'ga kira olmaydi, shuning uchun doimiy sessiya ishlatiladi.

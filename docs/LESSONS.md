# LESSONS — haftalik retro

> Har hafta (yakshanba review run'ida) yoziladi. Milestone'da shaxsiy skill uchun manba bo'ladi.

## Shablon

### <Hafta: YYYY-MM-DD>
- **Yaxshi ishladi:**
- **Muammo bo'ldi:**
- **Sabab:**
- **Yangi qoida (CLAUDE.md yoki skill'ga):**
- **Limit sarfi va runlar soni:**

### Hafta: 2026-11-22 … 2026-11-29
- **Yaxshi ishladi:** 77 issue yopildi (129 ball): R0 kodi, I1, I2 to'liq, I3 deyarli (20/24). A1–A15 (225 variant)
  va sandbox zanjiri qurildi. Auto-merge PR'larda test o'chirilmagan, skip/xfail qo'shilmagan, coverage chegaralari
  (85%) o'zgarmagan; 852 ta yangi test, o'chirilgan test 0. Talab ID'lari SRS/BACKLOG bilan mos.
- **Muammo bo'ldi:** (1) Actions daqiqalari tugadi — Qizil, ~8 soat merge to'xtadi (#193). (2) Tezlik notekis:
  23–24-noyabr 95 ball (ko'p qo'shimcha kunduzgi run), 25–29-noyabr ~23 ball. (3) Sandbox xavfsizligi bo'yicha
  security-reviewer ikki marta jiddiy kamchilik topdi (#204, #211) — kod yozilgandan keyin. (4) #166 bo'lingach
  status label'siz ochiq qoldi.
- **Sabab:** (1) CI har draft push'da ishlardi, sarf kuzatilmasdi. (2) Kontent va mayda tasklar tugadi, I3 ning
  sandbox qismi chuqurroq; kontekstni qayta o'qish limitni ko'p yedi (sarfning ~65%). (3) Tahdid modeli kod
  yozishdan oldin emas, ko'rikda tuzildi. (4) Bo'lishda asl issue'ni yopish qadami yo'q.
- **Yangi qoida (CLAUDE.md'ga emas — prompt/skill darajasida):** sandbox va kod bajarishga oid task'da kod
  yozishdan oldin qisqa tahdid ro'yxati (talaba nima soxtalashtirishi mumkin) PR tavsifida; issue bo'linganda asl
  issue `not_planned` bilan yopiladi va havola qoldiriladi.
- **Limit sarfi va runlar soni:** ~31 run (tungi 2/kun + kunduzgi/custom 18). 2026-11-27 dan "Limitni tejash"
  qoidalari amalda.

### Hafta: 2026-11-29 … 2026-12-06
- **Yaxshi ishladi:** 85 issue yopildi (125 ball), butun hafta Yashil (qizil/sariq 0). Ikki agentli tartib (12-02 dan)
  ishladi: Gemini 73 ball (UI dizayn tizimi, kontent M01–M22, audit tuzatishlari), qaytarilgan PR 0. Gemini auditi
  (#404) 17 ta yashirin nuqson topdi (P0: OpenAPI, urinish savollari, lab holati). Auto-merge PR'lar toza:
  skip/xfail 0, o'chirilgan test 0 (5 tasi faqat nomi o'zgargan), coverage chegaralari o'zgarmagan.
- **Muammo bo'ldi:** (1) Claude tezligi past (23 ball): high tasklar (migratsiya, xavfsizlik) sekin, Gemini navbati
  12-05 da ikki marta bo'sh qoldi. (2) Audit P0/P1 nuqsonlari bir hafta oldin merge bo'lgan kodda — review'da
  ko'rinmagan (masalan, DRF Field qayta ishlatish OpenAPI'ni buzgan). (3) Effort ulushi high 45% (maqsad 20%).
  (4) pip-audit tashqi CVE sabab bir marta qizil (filelock, #432).
- **Sabab:** (1) Gemini UI/kontentni Claude backend'idan tezroq tugatadi — frontend issue'lari backend'ga bog'liq.
  (2) Shartnoma (OpenAPI) testi yo'q edi; review diff'ga qaraydi, butun tizim invariantlariga emas. (3) SRS v2.1 va
  I5 ning ko'p qismi auth/migratsiya/shaxsiy ma'lumot — qoida bo'yicha high. (4) Tashqi omil.
- **Yangi qoida (prompt darajasida, CLAUDE.md'ga emas):** haftalik review'da Gemini navbatini ≥ 1 hafta ishga
  to'ldirish uchun backend'ga bog'liq bo'lmagan frontend/test/hujjat tasklari birinchi bo'lib ochiladi; Claude
  backend + Gemini frontend juftligida backend issue'si dispetcher navbatida oldinga qo'yiladi.
- **Limit sarfi va runlar soni:** ~19 run (tungi 13 + Gemini kunduzgi 6), limit tufayli to'xtagan run qayd etilmagan.

### Hafta: 2026-12-06 … 2026-12-13
- **Yaxshi ishladi:** 79 issue yopildi (116 ball: Claude 65, Gemini 51) — Claude tezligi o'tgan haftadagi 23 dan
  65 ga ko'tarildi (dispetcher eng yuqori effort bo'yicha, bog'liqlar `blocked`). I5 deyarli yopildi, I6 (68 issue,
  110 ball) egasi bilan rejalashtirildi va 3 kunda 23 ball bajarildi. Auto-merge PR'lar (65 merge) toza: skip/xfail 0,
  o'chirilgan test fayli 0, coverage chegaralari o'zgarmagan; o'chgan 4 test qatori — nomi/parametrlari o'zgargan
  (masalan, `auth-pages.test.tsx` 429 testi `it.each` ga aylangan). Yangi testlar ~470.
- **Muammo bo'ldi:** (1) 12-12 da Sariq: Django 5.2.19 da 7 ta yangi CVE (`pip-audit`) — PR #626 bilan 1-urinishda
  tuzatildi. (2) 12-09 da run ham, yopilgan issue ham yo'q — navbat rejalashtirishni kutdi. (3) Haftalik review boshida
  GitHub API o'qish buyrug'i rad etildi, skript orqali qayta urinish "nazoratni chetlash" deb bloklandi — egasi
  ruxsat bergach davom etdi. (4) `test_agr_03_547_budget` og'ir parallel yuklamada beqaror (#630). (5) Effort
  ulushi high 33% (maqsad 20%); Gemini haftalik ko'rigi #4 ga yozilmagan.
- **Sabab:** (1) Tashqi advisory. (2) I5 tugab, I6 hali ochilmagan edi — navbat bo'shligi. (3) Rad etilgan buyruqni boshqa shaklda
  qayta urinish — noto'g'ri yo'l. (4) Real vaqtga bog'liq byudjet testi CPU raqobatida. (5) I6 — pilotdan oldingi
  xavfsizlik/auth ishlari ko'p; Gemini ko'rigi jadvalga kiritilmagan.
- **Yangi qoida (prompt darajasida):** haftalik review'da GitHub ma'lumoti avval `docs/status/live.json`
  (sync_status.py surati) dan olinadi; rad etilgan buyruq boshqa shaklda (skript, bo'laklab) qayta urinilmaydi —
  hisobotda qoldiriladi. Iteratsiya tugashidan 2 kun oldin keyingi iteratsiya issue'lari tayyor bo'lsin.
- **Limit sarfi va runlar soni:** ~23 run (Claude tungi 10 + qo'shimcha A–G 7 + rejalashtirish 1, Gemini kunduzgi
  5); 12-09 da run yo'q (sababi #4 da qayd etilmagan — limit bo'lishi mumkin).

### Hafta: 2026-12-13 … 2026-12-20
- **Yaxshi ishladi:** 26 issue yopildi (44 ball, hammasi Claude): AUTH-10 bitta sessiya, ACC-13 qat'iy ketma-ketlik,
  GAM-01..07 (XP, darajalar, nishonlar, reyting API), RPT-06 talaba kartasi, COM-08 suhbat holati, AGR-10 preview,
  MON-09/10 onlayn holat, CNT-12 progress API. Egasi 12-18 da 5 ta `needs:owner` PR'ni bitta to'plamda (#670) merge
  qildi. main CI butun hafta yashil (yiqilgan run 0), qizil/sariq holat 0, `good-*` teg 12-19. Auto-merge PR'lar toza:
  skip/xfail 0, coverage chegarasi o'zgarmagan, o'chgan 9 test qatori — qayta nomlangan/kengaytirilgan.
- **Muammo bo'ldi:** (1) Gemini 12-13 dan beri faol emas — PR 0, kunduzgi hisobot 0, haftalik ko'rik yo'q; I6 ning
  49 ochiq bali Gemini navbatida turib qoldi. (2) Claude'ning `ready` navbati 12-19 da bo'sh qoldi (run 2/2 bo'sh).
  (3) Tezlik 116 → 44 ball. (4) Review topilmasi: `chat/threads.py` shaxsiy xabarlarni chegarasiz Python'ga yuklaydi (#673).
  (5) Testlarda `noqa: F811` bir haftada +24 (fixture'lar import bilan ulashiladi, #676).
- **Sabab:** (1) Gemini egasining kompyuterida ishlaydi — egasi band bo'lsa, navbat yuradigan mexanizm yo'q.
  (2) Claude backend'ni tugatdi, qolgan UI qoida bo'yicha Gemini'ga yozilgan edi. (4) COM-08 review'da IDOR
  tekshirilgan, so'rov hajmi (o'sish) emas.
- **Yangi qoida (prompt darajasida, CLAUDE.md'ga emas):** Gemini 3 kun hisobot yozmasa, keyingi Claude run'i
  API'si tayyor `agent:gemini` UI issue'larini izoh bilan `agent:claude` ga o'tkazadi (bu hafta: #582, #593–#595,
  #600, #606, #608, #609). Ro'yxat endpoint'i yozilganda review savoli: "1000 qatorda so'rov qancha qaytaradi?".
- **Limit sarfi va runlar soni:** 12 Claude run (12-13 … 12-19, kuniga 2) + 1 review; Gemini 0. Limit tufayli
  to'xtagan run qayd etilmagan.

### Hafta: 2026-12-20 … 2026-12-27
- **Yaxshi ishladi:** 45 issue yopildi (71 ball: Claude 34, Gemini 37). Gemini 12-21 da qaytdi va ikki kunda navbatini tugatdi;
  Claude uning PR'larini to'plam qilib (#699, #720, #743) merge qildi. I5 yopildi (#320), pilotgacha yangi talablar backend'i
  tayyor (LAB-13, LAB-14, AI-10–12, MON-11). Auto-merge PR'lar toza: skip/xfail 0, coverage chegarasi o'zgarmagan; o'chgan
  backend testlari yopiq repoga ko'chgan (ADR-0014), frontend'dagilari yangi dizayn testlari bilan almashgan.
- **Muammo bo'ldi:** (1) 12-23 dan keyin yopilgan issue yo'q: ketma-ket 6 tungi run bo'sh o'tdi. (2) main CI 12-22 da 3 marta
  qizil: Pillow CVE (`pip-audit`) va ikki marta "CODEMAP eskirmagan"; hammasi o'sha kuni tuzatildi. (3) Review topilmalari:
  chiqishda chatdan olingan kod tozalanmaydi (#764), ochilgan namuna yo'qoladi (#765), izoh va guard mos emas (#766).
- **Sabab:** (1) Claude navbati tugadi, Gemini navbati egasiga berilgan savol javobini kutdi, bo'sh run'lar esa o'zi yangi ish
  topmadi. (2) Tashqi CVE; alohida yashil PR'lar ketma-ket merge bo'lgach `CODEMAP.md` birgalikda eskirdi.
  (3) Tozalash ro'yxati faqat `localStorage` prefiksini biladi, yangi kalit unga qo'shilmagan.
- **Yangi qoida (prompt darajasida, CLAUDE.md'ga emas):** navbat bo'sh bo'lsa, ikkinchi bo'sh run kutmasdan kod ko'rigi yoki
  tech-debt'dan issue ochadi. Bir nechta PR ketma-ket merge bo'lsa, oxirgisidan keyin `scripts/codemap.py` tekshiriladi.
  Brauzer xotirasiga yangi kalit qo'shgan PR'da savol: "chiqishda o'chadimi?".
- **Limit sarfi va runlar soni:** Claude 13 tungi + 2 qo'shimcha + 1 review, Gemini kunduzgi 3. Limit tufayli to'xtagan run
  hisobotlarda qayd etilmagan.

### Post-mortem: 2026-11-26/27 — GitHub Actions daqiqalari tugadi (qizil chiroq, #193)
- **Nima bo'ldi:** 2026-11-26 18:53 UTC dan har Actions job'i 3–4 soniyada qadamsiz `failure` bo'ldi. Ikki
  urinishdan keyin holat Qizil. Merge'lar ~8 soat to'xtadi. Kod sabab emas edi.
- **Sabab:** private repo'ning oylik bepul limiti (2000 daqiqa, $12) 5,5 kunda tugadi — kuniga ~400 daqiqa.
  CI draft PR'ga har push'da ishlardi; har job yuqoriga, butun daqiqagacha yaxlitlanadi.
- **Nega erta sezilmadi:** sog'liq tekshiruvida Actions sarfi yo'q edi; billing API'si Claude'ga ko'rinmaydi.
- **Tiklash:** variant A (oldinga tuzatish) — egasi repo'ni vaqtincha public qildi. Hech narsa yo'qolmadi.
- **Yangi qoida:** run boshida Actions sarfi o'lchanadi (`scripts/actions-usage.sh`), draft PR'da CI ishlamaydi,
  qayta ishga tushirishda faqat yiqilgan job (docs/CI-BUDGET.md). Workflow o'zgarishi egasining tasdig'ini kutmoqda.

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

### Post-mortem: 2026-11-26/27 — GitHub Actions daqiqalari tugadi (qizil chiroq, #193)
- **Nima bo'ldi:** 2026-11-26 18:53 UTC dan har Actions job'i 3–4 soniyada qadamsiz `failure` bo'ldi. Ikki
  urinishdan keyin holat Qizil. Merge'lar ~8 soat to'xtadi. Kod sabab emas edi.
- **Sabab:** private repo'ning oylik bepul limiti (2000 daqiqa, $12) 5,5 kunda tugadi — kuniga ~400 daqiqa.
  CI draft PR'ga har push'da ishlardi; har job yuqoriga, butun daqiqagacha yaxlitlanadi.
- **Nega erta sezilmadi:** sog'liq tekshiruvida Actions sarfi yo'q edi; billing API'si Claude'ga ko'rinmaydi.
- **Tiklash:** variant A (oldinga tuzatish) — egasi repo'ni vaqtincha public qildi. Hech narsa yo'qolmadi.
- **Yangi qoida:** run boshida Actions sarfi o'lchanadi (`scripts/actions-usage.sh`), draft PR'da CI ishlamaydi,
  qayta ishga tushirishda faqat yiqilgan job (docs/CI-BUDGET.md). Workflow o'zgarishi egasining tasdig'ini kutmoqda.

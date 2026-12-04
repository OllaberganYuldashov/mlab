# Sinov darsi yo'riqnomasi va anonim so'rovnoma (SRS 10)

> Issue #319 (`I5-20`). Asos: [`docs/SRS.md`](SRS.md) 10-bo'lim (*MVP qabul mezonlari va sinov strategiyasi*),
> 5-bo'lim (`NFR-01`..`NFR-15`) va 7-bo'lim (*Maxfiylik*). Maqsad: universitet kompyuter xonasida haqiqiy talabalar
> (15–30 kishi) bilan sinov darsini xavfsiz o'tkazish va MVP qabul mezonlarini amalda tasdiqlash.

---

## 1. Darsdan oldingi tayyorgarlik ro'yxati

### T-24 soat (bir kun oldin)
- [ ] **Server sog'ligi:** `/readyz` (`db: ok`, `redis: ok`), Celery `worker`/`beat` va `sandbox-launcher` faol; RAM zaxirasi ≥ 500 MB (`NFR-18`).
- [ ] **HTTPS va domen:** brauzerda sertifikat ogohlantirishisiz ochiladi (`SRS 2.5`).
- [ ] **Kontent:** barcha mavzular (`M01`–`M22`), testlar va `A01`–`A15` topshiriqlari `import_content` orqali yuklangan.
- [ ] **O'qituvchi akkaunti va sinov guruhi:** alohida sinov guruhi (masalan, `ML-Pilot-2026`, sig'imi 30) yaratilgan, `join_enabled: true`, QR-kod proyektorda sinab ko'rilgan.
- [ ] **Kirish oynasi:** tanlangan mavzu (tavsiya: `M01` yoki `M02` + `A01`) dars boshlanishidan oldin **yopiq** turadi — darsda qo'lda "Hozir ochish" sinab ko'riladi (`ACC-03`).
- [ ] **AI va chat sozlamalari:** guruh sozlamalarida chat yoqilgan, AI rejimi dars maqsadiga mos (`guide` yoki `explain`) va bir tugma bilan o'chirish (`SET-02`) tekshirilgan.
- [ ] **Anonim so'rovnoma:** 5-bo'limdagi 10 savollik forma tayyor (qog'oz nusxa yoki anonim onlayn shakl — ism/Hemis ID so'ralmaydi).

### T-30 daqiqa (kompyuter xonasida)
- [ ] Kamida 2–3 ta monoblokda **2 daqiqalik texnik tekshiruv** (2-bo'lim) bajarildi.
- [ ] Proyektor / katta ekranda qo'shilish QR-kodi va havola ko'rinib turibdi.
- [ ] O'qituvchi kompyuterida ikki tab ochiq: `/sections/<id>` (guruh boshqaruvi) va `/sections/<id>/monitor` (jonli panel).
- [ ] Kuzatuvchi (yoki o'qituvchi) yonida **muammo yozish shakli** (4-bo'lim) tayyor.

---

## 2. Monoblokda 2 daqiqalik tekshiruv (`NFR-02`, `NFR-15`, SRS 10)

> SRS 10 qabul mezoni: *"Laboratoriya kompyuter xonasidagi monoblokda 2 daqiqada ishga tushadi"* (`NFR-02`: birinchi ochilish ≤ 120 s, qayta ochilish ≤ 15 s; `NFR-15`: Chrome, Edge yoki Firefox oxirgi 2 versiyasi, ekran ≥ 1280 px).

Darsdan 30 daqiqa oldin kamida **2–3 ta tipik monoblokda** (ayniqsa eng sekin qurilmada) quyidagilarni sekundomer bilan tekshiring:

1. **Brauzer va ekran (15 s):** Chrome/Edge/Firefox versiyasini va ekran kengligi ≥ 1280 px ekanini ko'ring (`Ctrl+0` — masshtab 100%).
2. **Sovuq ochilish (≤ 120 s):** brauzer keshini tozalab (yoki yangi profil/incognito'da) laboratoriyani oching, birinchi Python katagida quyidagini `Shift+Enter` bilan ishga tushiring va tugash vaqtini yozing:
   ```python
   import numpy as np, pandas as pd
   print("OK:", np.__version__, pd.__version__)
   ```
3. **Qayta ochilish (≤ 15 s):** sahifani `F5` bilan yangilang va xuddi shu katakni qayta ishga tushiring.
4. **Interfeys va mavzu:** gorizontal scroll yo'qligini, yorug' va qorong'i rejim (`Tizim / Yorug' / Qorong'i`) to'g'ri ishlashini ko'ring.
5. **Tarmoq va xotira:** brauzer konsolida (`F12 → Console`) qizil xato yo'qligini tekshiring.

| Monoblok # | Brauzer va versiya | Ekran (px) | 1-ochilish (s, ≤120) | Qayta ochilish (s, ≤15) | Konsol xatosi | Holat |
| --- | --- | --- | --- | --- | --- | --- |
| MB-01 | | | | | Yo'q / Bor | OK / Muammo |
| MB-02 | | | | | Yo'q / Bor | OK / Muammo |
| MB-03 | | | | | Yo'q / Bor | OK / Muammo |

> **Chegara:** birinchi ochilish > 120 s bo'lsa yoki Pyodide yuklanmasa, muammoni 4-bo'limga yozing va sinov darsini boshlashdan oldin sababini (tarmoq, proksi, brauzer versiyasi) aniqlang.

---

## 3. Sinov darsi ssenariysi (45–80 daqiqa)

Asosiy format — **80 daqiqalik juftlik** (qavsda — **45 daqiqalik qisqa sinov** uchun vaqtlar).

| Bosqich | 80 daq | 45 daq | Talaba harakati | O'qituvchi / kuzatuvchi tekshiruvi (SRS 10) |
| --- | --- | --- | --- | --- |
| **1. Kirish va guruhga qo'shilish** | 00–10 | 00–07 | QR/havola orqali kiradi, ro'yxatdan o'tadi (`AUTH-01`), rozilik belgilaydi, guruhga so'rov yuboradi | 15–30 so'rov bir vaqtda keladi; ommaviy tasdiqlash (`SEC-04`) silliq ishlaydi; 1 talaba parol tiklashini (`AUTH-04`) sinash mumkin |
| **2. Qadamli ma'ruza** | 10–20 | 07–14 | `M01` (yoki `M02`) ma'ruzasida 3–4 qadamni o'tadi, 1 ta "O'zing sinab ko'r" kodini ishga tushiradi, tezkor savolga javob beradi | Sahifalar tez ochiladi (`NFR-01` ≤ 500 ms), kod brauzerda bajariladi (`CNT-02`) |
| **3. Laboratoriya va jonli panel** | 20–55 | 14–32 | O'qituvchi oynani ochadi (`ACC-03`). Talaba topshiriqni o'qiydi, kod yozadi, **Tekshirish** (`AGR-01`) va **Topshirish** (`AGR-02`) ni bosadi; 2–3 talaba **✋ Yordam so'rash** ni bosadi | Monoblok yuklanishi ≤ 2 daq (`NFR-02`); **≥ 90% talaba yordamsiz kod ishga tushiradi** (`NFR-12`); jonli panelda barcha plitkalar ≤ 5 s da yangilanadi (`NFR-04`); yordam navbati (`MON-04`) va sandbox tekshiruvi ≤ 30 s (`NFR-03`); 1 talaba paste cheklovi va tushunish savolini sinaydi (`INT-01`, `INT-02`) |
| **4. Chat, test va oyna yopilishi** | 55–68 | 32–38 | Guruh chatiga 1 xabar yozadi, o'qituvchi e'lonini ko'radi; qisqa 5 savollik testni (`CNT-06`) yechadi; o'qituvchi oynani yopadi | Chat/e'lon real vaqtda keladi (`COM-01`, `COM-03`); oyna yopilganda oxirgi saqlangan kod yo'qolmaydi (`NFR-07`, `ACC-05`); AI bir tugmada o'chiriladi (`SET-02`) |
| **5. So'rovnoma va yakun** | 68–80 | 38–45 | 5-bo'limdagi 10 savollik anonim so'rovnomani to'ldiradi, qisqa og'zaki fikr bildiradi | So'rovnomalar yig'iladi, kuzatuv jurnali (4-bo'lim) yakunlanadi |

---

## 4. Muammo yozish shakli (kuzatuv jurnali)

> **Maxfiylik qoidasi (`CLAUDE.md` 5.3, SRS 7):** bu jurnalga **hech qachon talabaning FIO, Hemis ID, telefoni yoki shaxsiy kodi yozilmaydi** — faqat kompyuter raqami (`MB-05`) va umumiy rol ko'rsatiladi.

Har bir topilgan noqulaylik yoki xatoni darhol qayd qiling:

| # | Vaqt | Kompyuter / Brauzer | Sahifa (`/labs/M01` ...) | Nima qilindi (qadamlar) | Kutilgan vs haqiqiy natija (va konsol xatosi) | Daraja | GitHub issue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | | | | | | P0 / P1 / P2 | # |
| 2 | | | | | | P0 / P1 / P2 | # |

**Jiddiylik darajalari:**
- **P0 (Bloklovchi):** dars to'xtaydi (kirib bo'lmaydi, kod ishlamaydi, ma'lumot yo'qoladi, xavfsizlik xatosi) — MVP qabulidan oldin majburiy tuzatiladi.
- **P1 (Muhim):** noqulaylik bor, lekin aylanma yo'l bilan davom etsa bo'ladi (sekinlik, tushunarsiz xabar, UI siljishi) — alohida issue ochiladi.
- **P2 (Kichik):** imlo, rang/oraliq, qo'shimcha qulaylik taklifi — backlog'ga yoziladi.

---

## 5. Talabalar uchun anonim so'rovnoma (10 savol)

> **Diqqat:** Ismingizni, familiyangizni yoki Hemis ID raqamingizni **yozmang**. Javoblar faqat platformani yaxshilash uchun umumlashtirilgan holda tahlil qilinadi.

1. **Birinchi marta laboratoriyada Python kodini o'qituvchi yordamisiz ishga tushira oldingizmi?** *(NFR-12)*
   - ( ) Ha, darhol o'zim bajardim
   - ( ) Ha, biroz o'ylab topdim
   - ( ) Yo'q, o'qituvchi yoki do'stim yordam berdi
   - ( ) Umuman ishga tushira olmadim

2. **Laboratoriya sahifasi birinchi marta qancha vaqtda ishga tushdi (taxminan)?** *(NFR-02)*
   - ( ) 30 soniyadan kam
   - ( ) 30 soniya – 1 daqiqa
   - ( ) 1 – 2 daqiqa
   - ( ) 2 daqiqadan ko'p / qotib qoldi

3. **Tizimga kirish, guruhga QR orqali qo'shilish va ma'ruzani ochish qanchalik tushunarli bo'ldi?** *(1 — juda qiyin, 5 — juda oson)*
   - [ 1 ]  [ 2 ]  [ 3 ]  [ 4 ]  [ 5 ]

4. **Laboratoriya interfeysi (topshiriq, kod yozish maydoni, "Tekshirish" va "Topshirish" tugmalari) qanchalik qulay?** *(1 — noqulay, 5 — juda qulay)*
   - [ 1 ]  [ 2 ]  [ 3 ]  [ 4 ]  [ 5 ]

5. **"Tekshirish" (brauzerda) va "Topshirish" (serverda baholash) orasidagi farq sizga tushunarli bo'ldimi?**
   - ( ) Ha, to'liq tushunarli
   - ( ) Qisman tushunarli
   - ( ) Yo'q, adashtirib yubordim

6. **Matnlar, shrift o'lchami va ranglar (yorug' / qorong'i rejim) ekranda o'qishga qulaymidi?** *(NFR-13)*
   - ( ) Ha, juda qulay (qaysi rejim yoqdi: Yorug' / Qorong'i)
   - ( ) O'rtacha (ba'zi joylarda kichik yoki xira)
   - ( ) Yo'q, ko'zni charchatdi

7. **"Topshirish" natijasi yoki xato xabarlari qanchalik tushunarli va tezkor chiqdi?** *(NFR-03)*
   - ( ) Tez va tushunarli
   - ( ) Tushunarli, lekin sekin kutdim
   - ( ) Xato xabarini tushunmadim
   - ( ) Sinab ko'rishga ulgurmadim

8. **Dars davomida texnik muammo (qotish, kod yo'qolishi, xato) bo'ldimi?** *(NFR-06, NFR-07)*
   - ( ) Yo'q, hammasi barqaror ishladi
   - ( ) Kichik uzilish bo'ldi, lekin yozgan kodim saqlanib qoldi
   - ( ) Ha, jiddiy muammo bo'ldi (10-savolda yozib qoldiring)

9. **Platformada eng ko'p nima yoqdi?** *(qisqa ochiq javob)*
   - ___________________________________________________________

10. **Nimani birinchi navbatda yaxshilash yoki o'zgartirish kerak deb o'ylaysiz?** *(qisqa ochiq javob)*
    - ___________________________________________________________

---

## 6. Sinov darsi yakuni va SRS 10 qabul mezonlari

Darsdan so'ng 24 soat ichida natijalarni [`docs/SRS.md`](SRS.md#10-mvp-qabul-mezonlari-va-sinov-strategiyasi) (10-bo'lim) mezonlari bilan solishtiring:

| SRS 10 / NFR mezoni | O'lchov | Sinov natijasi | Holat |
| --- | --- | --- | --- |
| Ro'yxatdan o'tish, rozilik, QR va ommaviy tasdiqlash | 15–30 talaba bir darsda | | [ ] O'tdi / [ ] Tuzatish |
| Kirish oynalari va oyna yopilganda ish saqlanishi (`NFR-07`) | 0 ta kod yo'qolishi | | [ ] O'tdi / [ ] Tuzatish |
| Monoblokda 1-ochilish (`NFR-02`) | ≤ 2 daqiqa (qayta ≤ 15 s) | | [ ] O'tdi / [ ] Tuzatish |
| O'rgatishsiz ishga tushirish (`NFR-12`, 1-savol) | ≥ 90% talaba yordamsiz | | [ ] O'tdi / [ ] Tuzatish |
| Jonli panel va yordam navbati (`NFR-04`) | ≤ 5 s yangilanish, 30 plitka | | [ ] O'tdi / [ ] Tuzatish |
| Server tekshiruvi (`NFR-03`) va tushunish savoli | ≤ 30 s, barcha urinish yakunlandi | | [ ] O'tdi / [ ] Tuzatish |
| P0 bloklovchi xatolar soni | 0 ta | | [ ] O'tdi / [ ] Tuzatish |

**Yakuniy qaror:** Barcha P0 xatolar 0 ta bo'lib, yuqoridagi mezonlar bajarilganda sinov darsi muvaffaqiyatli yopiladi; P1/P2 topilmalari GitHub Issues'ga (shaxsiy ma'lumotsiz) kiritiladi.

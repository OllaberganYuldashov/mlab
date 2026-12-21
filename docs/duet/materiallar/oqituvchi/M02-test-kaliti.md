# M02. Ma'lumotlarga dastlabki ishlov — test banki kaliti (o'qituvchi uchun, public repoga qo'yilmaydi)

Savollar: 25. O'quv natijalari: N1 — bo'sh kataklarni topish, tashlab yuborish yoki to'ldirish; N2 — IQR qoidasi va chetlanuvchi qiymat bilan ishlash; N3 — z-score, min-max va ddof; N4 — one-hot va tartibli kodlash; N5 — ma'lumot sizishi va fit faqat o'qitish qismida.

Bloom darajasi: E — eslash, T — tushunish, Q — qo'llash, A — tahlil.

Bloom taqsimoti: {'E': 4, 'Q': 8, 'T': 8, 'A': 5}.

1. [E, N1] pandas'da har bir ustundagi bo'sh kataklar sonini qaysi ifoda beradi?
   To'g'ri: D) df.isna().sum()
   Izoh: isna().any() faqat True/False qaytaradi; count() bo'sh bo'lmagan kataklarni sanaydi.

2. [Q, N1] s = pd.Series([3, 7, np.nan, 100, 5]). s.fillna(s.median()) bo'sh katakka qaysi sonni qo'yadi?
   To'g'ri: C) 6.0
   Izoh: Ma'lum qiymatlar 3, 5, 7, 100; median (5 + 7) / 2 = 6. 28.75 — o'rtacha, 7.0 — qiymatlarni saralamasdan o'rtadagisini olish.

3. [Q, N1] 1000 qatorli jadvalda A ustunida 30 ta, B ustunida 20 ta bo'sh katak bor, 5 ta qatorda ikkalasi ham bo'sh. df.dropna() dan keyin nechta qator qoladi?
   To'g'ri: C) 955
   Izoh: Bo'shi bor qatorlar 30 + 20 − 5 = 45. 950 — ikkalasi bo'sh qatorlarni ikki marta sanash.

4. [T, N1] Nega chetlanuvchi qiymatlari bor sonli ustundagi bo'shliqlarni median bilan to'ldirish o'rtacha bilan to'ldirishdan xavfsizroq?
   To'g'ri: A) Median bitta juda katta qiymat ta'sirida deyarli siljimaydi
   Izoh: Median o'rtachadan katta ham bo'lishi mumkin; mean ham, median ham bo'sh kataklarni o'tkazib yuboradi.

5. [T, N1] Matnli 'shahar' ustunidagi bo'sh kataklarni to'ldirish uchun odatiy tanlov qaysi?
   To'g'ri: A) Eng ko'p uchraydigan qiymat, ya'ni moda
   Izoh: Matn uchun o'rtacha va median hisoblanmaydi.

6. [A, N1] 20 000 qatorli jadvalda 15 ta qatorda bo'sh katak bor va ular tasodifiy joylashgan. Eng oqilona qaror qaysi?
   To'g'ri: B) Bu qatorlarni dropna bilan tashlab yuborish
   Izoh: Yo'qotish 0.075%, natijaga deyarli ta'sir qilmaydi. 0 qo'yish ma'lumotga mavjud bo'lmagan qiymat qo'shadi.

7. [E, N2] IQR qoidasida qiymat qachon shubhali (chetlanuvchi) hisoblanadi?
   To'g'ri: B) Q1 − 1.5·IQR dan kichik yoki Q3 + 1.5·IQR dan katta bo'lsa
   Izoh: Q1 dan kichik qiymatlar har doim 25% bo'ladi, ular chetlanuvchi emas.

8. [Q, N2] Ustunda Q1 = 20, Q3 = 30. IQR qoidasi bo'yicha qaysi qiymat shubhali?
   To'g'ri: C) 4
   Izoh: IQR = 10, chegaralar 20 − 15 = 5 va 30 + 15 = 45. Faqat 4 tashqarida, 44 chegaraga yaqin, lekin ichida.

9. [T, N2] Bo'y ustunida 1750 sm qiymati topildi, qolganlari 150–200 sm oralig'ida. Bu qiymat bilan qanday yo'l tutish to'g'ri?
   To'g'ri: D) Kiritish xatosi deb tuzatish yoki bo'sh deb belgilash
   Izoh: Masshtablash xato qiymatni tuzatmaydi, faqat boshqa shkalaga o'tkazadi.

10. [A, N2] Kredit karta to'lovlari jadvalida firibgarlikni aniqlash kerak. IQR qoidasi 40 ta juda katta to'lovni belgiladi. Ularni darhol o'chirish nega xato?
   To'g'ri: B) Bu to'lovlar aynan qidirilayotgan signal bo'lishi mumkin
   Izoh: IQR g'ayrioddiylikni ko'rsatadi, xatoni emas; qaror masala mazmuniga bog'liq.

11. [T, N2] Eng kichik kvadratlar chizig'iga bitta juda yuqori nuqta qo'shildi. Chiziq bilan nima bo'ladi?
   To'g'ri: A) Chiziq shu nuqta tomonga og'adi
   Izoh: Kvadrat xato katta og'ishni qattiq jazolaydi, shuning uchun chiziq uni kamaytirishga intiladi; qiyalik ham o'zgaradi.

12. [E, N3] pandas Series uchun s.std() sukut bo'yicha qaysi formulani ishlatadi?
   To'g'ri: A) ddof=1, ya'ni (n − 1) ga bo'ladi
   Izoh: Bo'luvchi n − ddof; np.std va StandardScaler esa ddof=0 ishlatadi.

13. [Q, N3] s = pd.Series([2, 4, 6]). s.std() natijasi qancha?
   To'g'ri: C) 2.0
   Izoh: Kvadratlar yig'indisi 8, 8 / 2 = 4, √4 = 2. 1.633 — ddof=0 natijasi, 4.0 va 2.667 — ildiz olinmagan dispersiyalar.

14. [Q, N3] Ustun o'rtachasi 60, standart og'ishi 8. x = 80 ning z-score qiymati qancha?
   To'g'ri: B) 2.5
   Izoh: (80 − 60) / 8 = 2.5. 20 — bo'lish unutilgan, 0.4 — teskari bo'lish.

15. [Q, N3] Ustunda min = 10, max = 60. x = 30 ning min-max qiymati qancha?
   To'g'ri: D) 0.4
   Izoh: (30 − 10) / (60 − 10) = 20 / 50 = 0.4. 0.5 — x / max, 0.6 — (60 − 30) / 50.

16. [T, N3] Ustun z-score bilan standartlashtirildi. Natija ustunining o'rtachasi va standart og'ishi (ddof=0) qanday bo'ladi?
   To'g'ri: C) 0 va 1
   Izoh: Min-max natijasi [0, 1] oralig'ida bo'ladi, lekin o'rtachasi 0.5 bo'lishi shart emas.

17. [Q, N3] Talaba z-score ni (x − x.mean()) / x.std() deb yozdi va natijani StandardScaler bilan solishtirdi. np.allclose nima qaytaradi va nega?
   To'g'ri: B) False, chunki x.std() ddof=1 bilan hisoblaydi
   Izoh: ddof=1 bilan farq kichik ma'lumotda sezilarli (8 qiymatda 2.0 va 1.871), allclose bunday farqni teng demaydi.

18. [A, N3] Ustunda qiymatlar 10–60 oralig'ida, bitta xato qiymat esa 5000. Shu holda min-max qilinsa, eng katta muammo nima?
   To'g'ri: D) Oddiy qiymatlar 0 atrofidagi tor oraliqqa siqiladi
   Izoh: Maksimum 5000 bo'lgani uchun 60 ham taxminan 0.01 ga aylanadi.

19. [T, N4] Tartibsiz toifalarni ('olma', 'banan', 'uzum') 1, 2, 3 deb raqamlash nega xavfli?
   To'g'ri: D) Model toifalar orasida yo'q tartib va masofani o'rganishi mumkin
   Izoh: Ustunlar sonini oshirish one-hot ning xususiyati, raqamlashniki emas.

20. [Q, N4] 'rang' ustunida 4 xil qiymat bor: qizil, sariq, yashil, ko'k. pd.get_dummies(df['rang'], prefix='rang') nechta ustun qaytaradi va ular qanday nomlanadi?
   To'g'ri: C) 4 ta, rang_qizil kabi nomlar bilan
   Izoh: Har toifaga bitta ustun, nom prefix_qiymat ko'rinishida.

21. [T, N4] One-hot kodlangan jadvalning har bir qatorida nechta ustun 1 (True) bo'ladi?
   To'g'ri: B) Aynan bitta
   Izoh: Qator faqat o'z toifasining ustunida 1 oladi; kod.sum(axis=1) buni tekshiradi.

22. [A, N4] 'ta'lim darajasi' ustunida maktab, kollej, bakalavr, magistr qiymatlari bor. Qaysi kodlash mazmunga ko'proq mos?
   To'g'ri: D) Tartibli kodlash, chunki darajalarda tabiiy tartib bor
   Izoh: Alifbo tartibi (bakalavr, kollej, maktab, magistr) haqiqiy tartibni buzadi.

23. [T, N5] Ma'lumot sizishiga yo'l qo'ymaydigan to'g'ri tartib qaysi?
   To'g'ri: A) Bo'lish, scaler.fit(X_train), so'ng ikkala qismga transform
   Izoh: Alohida fit_transform da test o'z shkalasi bilan o'lchanadi va o'qitishdagidan boshqa shkalaga tushadi.

24. [A, N5] To'g'ri qilingan standartlashtirishdan keyin test qismidagi z o'rtachasi −0.19 chiqdi. Bu haqda nima deyish mumkin?
   To'g'ri: A) Bu normal holat, test o'qitish shkalasida o'lchangan
   Izoh: Aynan 0 faqat fit qilingan (o'qitish) qismda bo'ladi.

25. [E, N5] ColumnTransformer da OneHotEncoder(handle_unknown='ignore') nima qiladi?
   To'g'ri: A) Testda yangi toifa uchrasa, xato bermay barcha ustunlarga 0 qo'yadi
   Izoh: Ustunlar soni fit paytida qotib qoladi, shuning uchun yangi ustun ochilmaydi.

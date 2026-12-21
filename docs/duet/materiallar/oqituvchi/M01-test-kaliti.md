# M01. ML asoslari — test banki kaliti (o'qituvchi uchun, public repoga qo'yilmaydi)

Savollar: 25. O'quv natijalari: N1 — ML va an'anaviy dasturlash farqini tushuntirish; N2 — masala turini aniqlash; N3 — obyekt, belgi va nishonni ko'rsatish; N4 — pandas'da o'rtacha, median, filtr; N5 — tayanch model, MSE va test to'plami.

Bloom darajasi: E — eslash, T — tushunish, Q — qo'llash, A — tahlil.

Bloom taqsimoti: {'E': 3, 'T': 9, 'Q': 10, 'A': 3}.

1. [E, N1] Tom Mitchell ta'rifidagi T, P, E uchligida E harfi nimani bildiradi?
   To'g'ri: D) Dastur o'rganadigan tajriba, masalan belgilangan misollar arxivi
   Izoh: T — vazifa, P — o'lchov. Parametrlar soni ta'rifga kirmaydi.

2. [T, N1] Mashinali o'qitishda nima kiradi va nima chiqadi?
   To'g'ri: C) Ma'lumot va javoblar kiradi, model chiqadi
   Izoh: Birinchi distraktor an'anaviy dasturlash sxemasi — eng ko'p chalkashtiriladigan javob.

3. [T, N1] Qaysi masalani an'anaviy dastur bilan yechish ML dan ma'qulroq?
   To'g'ri: C) Yil kabisa yilmi yoki yo'qligini aniqlash
   Izoh: Kabisa yil qoidasi aniq va o'zgarmaydi. Qolganlarida qoidani qo'lda yozib bo'lmaydi.

4. [Q, N2] Ertangi havo haroratini (°C) o'tgan kunlar ma'lumoti asosida bashorat qilish qaysi masala?
   To'g'ri: B) Nazoratli o'qitish, regressiya
   Izoh: O'tgan kunlarning haqiqiy harorati ma'lum (nazoratli), javob uzluksiz son (regressiya).

5. [Q, N2] Telefon kamerasi rasmda odam yuzi bor yoki yo'qligini aniqlaydi. Model belgilangan rasmlarda o'qitilgan. Bu qaysi masala?
   To'g'ri: A) Nazoratli o'qitish, tasniflash
   Izoh: Javob ikki toifadan biri (bor yoki yo'q), belgilangan misollar bor.

6. [Q, N2] Do'kon mijozlarini oldindan berilgan guruhlarsiz, faqat xarid odatlariga qarab o'xshash guruhlarga ajratmoqchi. Bu qaysi masala?
   To'g'ri: C) Nazoratsiz o'qitish, klasterlash
   Izoh: To'g'ri guruhlar ma'lum emas, demak nazoratsiz. Tasniflash uchun belgilangan sinflar kerak bo'lardi.

7. [Q, N2] Ombor roboti har bir yukni to'g'ri joyga eltganda ball oladi, devorga urilganda ball yo'qotadi va shu tajribadan harakatini yaxshilaydi. Bu qaysi o'qitish?
   To'g'ri: A) Mustahkamlovchi o'qitish
   Izoh: To'g'ri javoblar jadvali yo'q, faqat mukofot va jarima bor.

8. [A, N2] "Mijoz keyingi oyda nechta buyurtma beradi?" degan savol qaysi masala va nega?
   To'g'ri: A) Regressiya, chunki javob tartibli miqdor
   Izoh: Javobning butun son ekani tasniflash degani emas. Hal qiluvchisi — qiymatlar orasida tartib va masofa borligi.

9. [E, N3] Kursdagi jadval ko'rinishidagi datasetlarda bitta qator nimani bildiradi?
   To'g'ri: D) Bitta obyektni, masalan bitta bemorni
   Izoh: Ustun — belgi, qator — obyekt.

10. [Q, N3] Talabaning yakuniy imtihon balini bashorat qilish kerak. Qaysi ajratish to'g'ri?
   To'g'ri: A) X: davomat, oraliq nazorat bali; y: yakuniy imtihon bali
   Izoh: Nishon — topilishi kerak bo'lgan ustun. Ism va guruh raqami bilim haqida ma'lumot bermaydi, ular ID.

11. [T, N3] Bir ustun bir masalada belgi, boshqasida nishon bo'lishi mumkin. Buni nima belgilaydi?
   To'g'ri: B) Biz qo'ygan savol: qaysi qiymatni topmoqchi ekanimiz
   Izoh: Masalan, wine'da alcohol ustuni bir masalada belgi, boshqasida nishon.

12. [Q, N4] pd.Series([2, 4, 4, 100]).median() nimani qaytaradi?
   To'g'ri: D) 4.0
   Izoh: Saralangan qator 2, 4, 4, 100; o'rtadagi ikki son 4 va 4, median 4.0. 27.5 — o'rtacha qiymat.

13. [Q, N4] pd.Series([2, 4, 4, 100]).mean() nimani qaytaradi?
   To'g'ri: A) 27.5
   Izoh: (2 + 4 + 4 + 100) / 4 = 27.5. 4.0 — median.

14. [T, N4] Qaysi holatda median o'rtacha qiymatdan ko'ra "odatdagi" qiymatni yaxshiroq ko'rsatadi?
   To'g'ri: B) Ustunda juda katta chetlanuvchi qiymatlar bo'lsa
   Izoh: O'rtacha chetki qiymatlarga tortiladi, median esa tartibdagi o'rtani oladi.

15. [Q, N4] a ustuni 10 dan 20 gacha (chegaralar ham kiradi) bo'lgan qatorlarni qoldiradigan to'g'ri kod qaysi?
   To'g'ri: A) df[(df["a"] >= 10) & (df["a"] <= 20)]
   Izoh: and — ValueError; qavssiz & — amallar tartibi xatosi; > va < chegaradagi qiymatlarni tashlab yuboradi.

16. [T, N4] Filtrdan keyin clean.reset_index(drop=True) chaqirishdan maqsad nima?
   To'g'ri: B) Qatorlarni 0 dan boshlab qayta raqamlash
   Izoh: drop=True eski indeksni yangi ustun sifatida saqlamaslikni bildiradi.

17. [Q, N4] df da 50 qator bor. Filtrdan keyin clean da 46 qator qoldi. removed = len(df) - len(clean) qiymati nechaga teng?
   To'g'ri: D) 4
   Izoh: Olib tashlangan qatorlar soni — oldingi va keyingi uzunliklar farqi.

18. [E, N5] MSE (o'rtacha kvadrat xato) qanday hisoblanadi?
   To'g'ri: D) Farqlar kvadratlarining o'rtachasi olinadi
   Izoh: Ishorali farqlar o'rtachasi (1-distraktor) musbat va manfiy xatolarni bir-biriga yo'qotadi.

19. [Q, N5] Haqiqiy qiymatlar y = [3, 5], bashorat ŷ = [4, 4]. MSE nechaga teng?
   To'g'ri: A) 1.0
   Izoh: ((3 − 4)² + (5 − 4)²) / 2 = 1.0. 0.0 — kvadratsiz ishorali farqlar o'rtachasi.

20. [T, N5] Nega MSE da farqlarning o'zi emas, kvadrati olinadi?
   To'g'ri: B) Ishorali xatolar bir-birini yo'qotmasin, katta xato og'irroq bo'lsin
   Izoh: MSE 0..1 oralig'ida bo'lishi shart emas, u nishon birligining kvadratida o'lchanadi.

21. [T, N5] Murakkab modeldan oldin tayanch model (masalan, hamma uchun o'rtacha narx) qurishdan maqsad nima?
   To'g'ri: C) Keyingi modellarni solishtirish uchun o'lchov chizig'i olish
   Izoh: Tayanch model — o'lchov chizig'i, maqsad emas.

22. [A, N5] Tayanch model test MSE = 121.7, siz qurgan chiziqli model test MSE = 130.4. To'g'ri xulosa qaysi?
   To'g'ri: D) Model tayanchdan yomon, qayerdadir xato bor
   Izoh: MSE kichik bo'lgani yaxshi. Tayanchdan yomon model — xato belgisi.

23. [T, N5] Ma'lumotdan test to'plamini ajratib qo'yishning asosiy sababi nima?
   To'g'ri: B) Ko'rilmagan misollarda sifatni xolis baholash
   Izoh: Umumlashtirishni o'lchash — test to'plamining yagona vazifasi.

24. [A, N5] Talaba modelni test natijasiga qarab 20 marta qayta sozlab, test R² = 0.98 oldi. Bu baho haqida nima deyish mumkin?
   To'g'ri: C) Baho optimistik, test to'plami tanlovga aralashgan
   Izoh: Test to'plamiga qarab tanlash uni yashirincha o'qitishga aylantiradi.

25. [T, N5] train_test_split(..., random_state=0) dagi random_state nima uchun beriladi?
   To'g'ri: C) Bo'linish takrorlanadigan bo'lishi uchun
   Izoh: random_state natijani o'zgartirmaydi, faqat takrorlanuvchan qiladi.

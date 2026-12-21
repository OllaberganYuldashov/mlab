# M06. Cross-validation — test banki kaliti (o'qituvchi uchun, public repoga qo'yilmaydi)

Savollar: 24. O'quv natijalari: N1 — bitta bo'linish bahosining ishonchsizligini tushuntirish; N2 — k-fold natijasini hisoblash va izohlash; N3 — mos bo'lish sxemasini tanlash; N4 — pipeline bilan ma'lumot sizishini oldini olish; N5 — GridSearchCV va modellarni adolatli solishtirish.

Bloom darajasi: E — eslash, T — tushunish, Q — qo'llash, A — tahlil.

Bloom taqsimoti: {'T': 8, 'A': 6, 'E': 3, 'Q': 7}.

1. [T, N1] Bir xil model faqat random_state o'zgartirilganda testda 0.92 dan 1.00 gacha aniqlik berdi. Bu nimani ko'rsatadi?
   To'g'ri: D) Bitta bo'linish bahosi tasodifga kuchli bog'liq
   Izoh: Model o'zgarmagan, faqat testga tushgan qatorlar o'zgargan.

2. [A, N1] A modeli random_state=3 bilan 0.944, B modeli random_state=7 bilan 0.972 aniqlik oldi. To'g'ri xulosa qaysi?
   To'g'ri: D) Bu natijalar asosida B yaxshiroq deb bo'lmaydi
   Izoh: Turli bo'linishlarda olingan bitta-bitta baholarni solishtirib bo'lmaydi; tebranish farqdan katta bo'lishi mumkin.

3. [E, N2] k-fold cross-validation da har bir misol tekshiruv bo'lagida necha marta qatnashadi?
   To'g'ri: C) Aynan bir marta
   Izoh: k − 1 marta — o'qitishda qatnashish soni.

4. [Q, N2] 300 qatorli datasetda 10-fold CV o'tkaziladi. Har tajribada model nechta qatorda o'qitiladi?
   To'g'ri: A) 270
   Izoh: Bir bo'lak 300 / 10 = 30 qator tekshiruvga ketadi.

5. [Q, N2] 5 ta bo'lak bahosi: 0.90, 0.85, 0.95, 0.90, 0.80. Natijani qanday yozish to'g'ri?
   To'g'ri: D) 0.88 ± 0.05
   Izoh: O'rtacha 0.88, standart og'ish ≈ 0.05. 0.15 — eng katta va eng kichik farqi (diapazon).

6. [T, N2] Natijadagi standart og'ish (± qismi) nimani ko'rsatadi?
   To'g'ri: B) Bahoning bo'laklar orasidagi tebranishini
   Izoh: Kichik standart og'ish — barqaror baho.

7. [T, N2] k ni 5 dan 20 ga oshirishning asosiy kamchiligi nima?
   To'g'ri: A) Hisob vaqti taxminan 4 barobar ortadi
   Izoh: k oshsa har model ko'proq ma'lumotda o'qitiladi, lekin modellar soni ortadi.

8. [Q, N2] cross_val_score(model, X, y, cv=cv) nimani qaytaradi?
   To'g'ri: C) Har bo'lak uchun bittadan baho massivini
   Izoh: O'rtacha uchun .mean() alohida chaqiriladi; bashoratlar cross_val_predict da.

9. [A, N3] iris jadvali sinflar bo'yicha tartiblangan. KFold(n_splits=3) bilan aralashtirmasdan CV qilinsa nima bo'ladi?
   To'g'ri: B) Aniqlik har bo'lakda nolga yaqin chiqadi
   Izoh: Darsdagi tajribada aynan [0, 0, 0] chiqdi.

10. [T, N3] StratifiedKFold oddiy KFold dan nimasi bilan farq qiladi?
   To'g'ri: A) Har bo'lakda sinflar ulushini saqlaydi
   Izoh: Stratifikatsiya tasniflash uchun, ayniqsa nomutanosib sinflarda.

11. [Q, N3] Do'konning kunlik savdosini keyingi haftaga bashorat qilish modeli baholanmoqda. Qaysi sxema to'g'ri?
   To'g'ri: C) TimeSeriesSplit
   Izoh: Aralashtirilgan bo'lishda model kelajakdagi kunlar bilan o'tmishni bashorat qiladi — sizish.

12. [Q, N3] Har bir talabadan 10 tadan topshiriq yig'ilgan, model topshiriq bo'yicha ko'chirmachilikni aniqlaydi. Qaysi sxema to'g'ri?
   To'g'ri: A) GroupKFold, guruh — talaba
   Izoh: Bir talabaning ishlari o'qitishga ham, tekshiruvga ham tushsa, model talabaning uslubini taniydi.

13. [T, N3] Tasniflash modeli uchun cross_val_score(model, X, y, cv=5) qaysi bo'lishdan foydalanadi?
   To'g'ri: A) StratifiedKFold, aralashtirmasdan
   Izoh: cv ga son berilganda aralashtirish yo'q; kerak bo'lsa cv obyektini o'zingiz yaratasiz.

14. [E, N4] Ma'lumot sizishi (data leakage) nima?
   To'g'ri: C) Tekshiruv yoki test axborotining o'qitishga kirishi
   Izoh: Natija — haqiqatdan yuqori baho.

15. [A, N4] Tasodifiy 5000 ta belgidan avval butun ma'lumot bo'yicha 20 tasi tanlanib, keyin CV qilindi va 0.85 aniqlik chiqdi. Haqiqiy kutiladigan aniqlik taxminan qancha?
   To'g'ri: C) 0.5 atrofida
   Izoh: Belgilar ham, sinflar ham tasodifiy. 0.85 — tanlov tekshiruv qatorlarini ko'rgani tufayli.

16. [Q, N4] Masshtablashni CV da to'g'ri bajarish uchun qaysi kod to'g'ri?
   To'g'ri: B) cross_val_score(make_pipeline(StandardScaler(), model), X, y, cv=cv)
   Izoh: Pipeline har tajribada scaler'ni faqat o'qitish bo'lagida o'qitadi.

17. [T, N4] Nega pipeline CV dagi sizishni oldini oladi?
   To'g'ri: D) Ishlov berish har tajribada faqat o'qitish qismida o'rganiladi
   Izoh: Aralashtirish cv obyektining vazifasi.

18. [E, N5] GridSearchCV qaysi giperparametrni "eng yaxshi" deb tanlaydi?
   To'g'ri: C) CV bo'laklaridagi o'rtacha natijasi eng yuqori bo'lganini
   Izoh: best_score_ — aynan shu o'rtacha.

19. [Q, N5] Pipeline make_pipeline(StandardScaler(), SVC()) bo'lsa, SVC ning C parametri param_grid da qanday yoziladi?
   To'g'ri: A) svc__C
   Izoh: Qadam nomi kichik harfda, keyin ikkita pastki chiziq.

20. [T, N5] GridSearchCV(refit=True) tugagach qidiruv.predict(X_new) qaysi model bilan bashorat qiladi?
   To'g'ri: B) Eng yaxshi parametrlar bilan qayta o'qitilgan model
   Izoh: refit standart holatda True.

21. [A, N5] Talaba GridSearchCV ni butun X, y ga qo'lladi va best_score_ ni "yakuniy test natijasi" deb hisobotga yozdi. Asosiy kamchilik nima?
   To'g'ri: B) Bu baho tanlovda ishlatilgan, mustaqil emas
   Izoh: Tanlovda ishlatilgan baho biroz optimistik; yakuniy baho uchun alohida test to'plami kerak.

22. [T, N5] Ikki modelni solishtirishda nega bitta cv obyektidan foydalanish kerak?
   To'g'ri: D) Modellar aynan bir xil bo'laklarda baholansin
   Izoh: Shunda natijalarni bo'lakma-bo'lak solishtirish mumkin.

23. [A, N5] 5-fold CV natijalari: A model 0.912 ± 0.040, B model 0.918 ± 0.045. Eng asosli xulosa qaysi?
   To'g'ri: B) G'olibni aniq aytib bo'lmaydi
   Izoh: 0.006 farq ±0.04 tarqalish oldida sezilarsiz.

24. [A, N5] Musbat sinf 20% bo'lgan masalada A va B model aniqligi 0.88 va 0.94, F1 esa 0.67 va 0.83. Kam uchraydigan sinf muhim bo'lsa, qaysi metrika farqni yaxshiroq ko'rsatadi?
   To'g'ri: D) F1, chunki u musbat sinf xatolarini ko'radi
   Izoh: Nomutanosib sinflarda aniqlik ko'pchilik sinf tomonidan "ko'tariladi".

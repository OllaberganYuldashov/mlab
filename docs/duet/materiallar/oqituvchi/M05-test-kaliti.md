# M05. Overfitting va regulyarizatsiya — test banki kaliti (o'qituvchi uchun, public repoga qo'yilmaydi)

Savollar: 25. O'quv natijalari: N1 — underfitting, overfitting va muvozanatni aniqlash; N2 — bias va variance bog'liqligini tushuntirish; N3 — giperparametrni tekshiruv to'plamida tanlash; N4 — Ridge va Lasso farqi; N5 — masshtablash va ma'lumot sizishi.

Bloom darajasi: E — eslash, T — tushunish, Q — qo'llash, A — tahlil.

Bloom taqsimoti: {'E': 5, 'Q': 7, 'T': 9, 'A': 4}.

1. [E, N1] Overfitting qaysi belgi bilan tavsiflanadi?
   To'g'ri: C) O'qitish xatosi kichik, test xatosi ancha katta
   Izoh: Ikki katta xato — underfitting; ikki kichik yaqin xato — muvozanat.

2. [Q, N1] Model natijalari: o'qitish R² = 0.99, test R² = 0.41. Eng to'g'ri tashxis qaysi?
   To'g'ri: A) Overfitting
   Izoh: Katta farq — o'qitish ma'lumotini yodlab olish belgisi.

3. [Q, N1] Model natijalari: o'qitish MSE = 0.45, test MSE = 0.47, nishon 0..1 oralig'ida. Eng to'g'ri tashxis qaysi?
   To'g'ri: D) Underfitting
   Izoh: Xatolar yaqin, lekin juda katta: model hatto o'qitish ma'lumotini tushuntira olmayapti.

4. [T, N1] Faqat "o'qitishda R² = 0.99" degan ma'lumot model haqida nimani aytadi?
   To'g'ri: A) Faqat o'qitish ma'lumotini yaxshi eslab qolganini
   Izoh: Tashxis uchun ikkinchi son (test yoki tekshiruv xatosi) kerak.

5. [T, N1] 15 ta o'qitish nuqtasiga 12-darajali polinom moslandi. Nega u testda 3-darajali polinomdan ancha yomon ishladi?
   To'g'ri: A) 13 ta parametr har bir shovqinli nuqtaga egilib o'tishga yetarli
   Izoh: Parametrlar soni nuqtalar soniga yaqinlashsa, model shovqinni yodlay oladi.

6. [E, N2] Bias (siljish) nimani bildiradi?
   To'g'ri: D) Model tuzilishining o'zidan kelib chiqadigan tizimli xatoni
   Izoh: Birinchi distraktor — variance ta'rifi.

7. [E, N2] Variance (dispersiya) yuqori bo'lgan model qanday xatti-harakat qiladi?
   To'g'ri: A) O'qitish ma'lumotidagi kichik o'zgarishga keskin javob beradi
   Izoh: Ikkinchi va uchinchi distraktor yuqori bias belgilari.

8. [T, N2] Model murakkabligi oshirilganda bias va variance odatda qanday o'zgaradi?
   To'g'ri: B) Bias kamayadi, variance ortadi
   Izoh: Bu bias-variance murosasining mohiyati.

9. [T, N2] Murakkablik bo'yicha test xatosi grafigi odatda qanday shaklda bo'ladi?
   To'g'ri: D) U shaklida: avval tushadi, keyin yana ko'tariladi
   Izoh: Doim tushib boradigani o'qitish xatosi.

10. [A, N2] Datasetga yana 10 barobar ko'p misol qo'shildi, model esa o'zgarmadi. Variance ga nima bo'ladi?
   To'g'ri: B) Odatda kamayadi
   Izoh: Ko'proq ma'lumot variance'ni kamaytiradi, bias'ga deyarli ta'sir qilmaydi.

11. [E, N3] Giperparametr nima?
   To'g'ri: A) O'qitishdan oldin beriladigan sozlama
   Izoh: Polinom darajasi va alpha — giperparametr; coef_ — parametr.

12. [T, N3] Uchta to'plamdan qaysi biri giperparametrni tanlash uchun ishlatiladi?
   To'g'ri: C) Tekshiruv to'plami
   Izoh: O'qitish xatosi murakkab modelni doim afzal ko'radi, test esa yakuniy baho uchun qulflangan.

13. [A, N3] Talaba alpha ni test to'plamidagi R² bo'yicha tanladi va hisobotga o'sha R² ni yozdi. Asosiy muammo nima?
   To'g'ri: C) Hisobotdagi R² optimistik bo'lib qoladi
   Izoh: O'qitish R² bo'yicha tanlash ham xato: u eng kichik alpha ni afzal ko'radi.

14. [Q, N3] Tekshiruv MSE: daraja 2 — 0.31, daraja 4 — 0.11, daraja 8 — 0.28. min(val_xato, key=val_xato.get) qaysi darajani qaytaradi?
   To'g'ri: B) 4
   Izoh: min lug'at kalitini qaytaradi, qiymatini emas.

15. [T, N3] Tekshiruv to'plami kichik bo'lsa giperparametr tanlashda qanday muammo yuzaga keladi?
   To'g'ri: C) Tanlov tasodifiy bo'linishga bog'liq bo'lib qoladi
   Izoh: Bu muammoni keyinroq cross-validation hal qiladi.

16. [E, N4] Ridge (L2) regulyarizatsiyasida yo'qotishga qanday jarima qo'shiladi?
   To'g'ri: B) α · Σ wⱼ²
   Izoh: Σ |wⱼ| — Lasso jarimasi.

17. [Q, N4] MSE = 0.12, og'irliklar w = (0.5, 0.4), α = 0.1. Ridge bo'yicha jami yo'qotish nechaga teng?
   To'g'ri: D) 0.161
   Izoh: 0.12 + 0.1 · (0.25 + 0.16) = 0.161. 0.21 — kvadratsiz modullar yig'indisi (Lasso).

18. [Q, N4] MSE = 0.10, w = (3, −3), α = 0.1. Lasso bo'yicha jami yo'qotish nechaga teng?
   To'g'ri: B) 0.70
   Izoh: 0.10 + 0.1 · (3 + 3) = 0.70. 1.90 — Ridge jarimasi bilan.

19. [T, N4] Ridge va Lasso orasidagi asosiy amaliy farq qaysi?
   To'g'ri: C) Lasso og'irliklarni aynan nolga tushira oladi
   Izoh: Ikkalasi ham og'irliklarni kichraytiradi va ikkalasi uchun masshtablash kerak.

20. [T, N4] alpha juda katta qilib olinsa Ridge modeli bilan nima bo'ladi?
   To'g'ri: D) Model underfittingga tushadi
   Izoh: Oddiy regressiyaga alpha = 0 da aylanadi.

21. [A, N4] 500 ta belgidan faqat 20 tasi muhim deb gumon qilinadi va model tushunarli bo'lishi kerak. Qaysi tanlov ma'qul?
   To'g'ri: C) Lasso, chunki u belgi tanlaydi
   Izoh: Ridge odatda belgilarni nolga tushirmaydi; Lasso'da belgi sonining cheklovi yo'q.

22. [A, N4] alpha 1 dan 20 ga oshirilganda Lasso'da nol og'irliklar 4 tadan 8 taga oshdi, test R² esa 0.92 dan 0.70 ga tushdi. Sababi nima?
   To'g'ri: D) Jarima haddan oshib, muhim belgilar ham o'chdi
   Izoh: Bu underfitting tomonga o'tish.

23. [T, N5] Nega Ridge yoki Lasso'dan oldin belgilar standartlashtiriladi?
   To'g'ri: B) Jarima barcha ustunlarga teng ta'sir qilishi uchun
   Izoh: Katta birlikdagi ustun kichik og'irlik bilan jarimadan qochadi.

24. [Q, N5] Ma'lumot sizishiga yo'l qo'ymaydigan to'g'ri tartib qaysi?
   To'g'ri: A) Bo'lish, scaler.fit(X_train), keyin ikkala qismga transform
   Izoh: Oxirgi distraktor ham xato: test o'z statistikasi bilan masshtablanib, o'qitishdagidan boshqa shkalaga tushadi.

25. [Q, N5] Lasso o'qitilganda ConvergenceWarning chiqdi. Birinchi navbatda nima qilish to'g'ri?
   To'g'ri: A) max_iter ni oshirish va masshtabni tekshirish
   Izoh: Ogohlantirish optimallashtirish oxirigacha yetmaganini bildiradi.

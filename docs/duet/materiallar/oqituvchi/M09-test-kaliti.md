# M09. Qarorlar daraxti — test banki kaliti (o'qituvchi uchun, public repoga qo'yilmaydi)

Savollar: 24. O'quv natijalari: N1 — daraxt tuzilishi va qoidalar bo'yicha bashorat; N2 — Gini, entropiya va bo'linish yutug'ini hisoblash; N3 — masshtablash daraxtga kerak emasligi, k-NN ga kerakligi; N4 — chuqurlik, get_depth() va overfitting; N5 — beqarorlik, belgilar muhimligi va Random Forest.

Bloom darajasi: E — eslash, T — tushunish, Q — qo'llash, A — tahlil.

Bloom taqsimoti: {'E': 4, 'Q': 7, 'T': 7, 'A': 6}.

1. [E, N1] Qarorlar daraxtida barg (leaf) nima?
   To'g'ri: D) Savol berilmaydigan, bashorat qaytaradigan oxirgi tugun
   Izoh: Birinchi distraktor ildiz ta'rifi.

2. [Q, N1] Daraxt qoidalari: petal_width <= 0.80 bo'lsa setosa; aks holda petal_width <= 1.75 bo'lsa versicolor, aks holda virginica. Gulda petal_length = 5.1, petal_width = 1.9. Bashorat qaysi?
   To'g'ri: C) virginica
   Izoh: 1.9 > 0.80 va 1.9 > 1.75. petal_length ishlatilmaydi, bu daraxt uchun odatiy hol.

3. [Q, N1] Misol tushgan bargda 30 ta versicolor va 10 ta virginica bor (setosa yo'q). predict_proba qaysi qatorni qaytaradi (tartib setosa, versicolor, virginica)?
   To'g'ri: B) [0, 0.75, 0.25]
   Izoh: Ehtimol — bargdagi sinflar ulushi. [0, 1, 0] — predict natijasining bir-issiq ko'rinishi, ehtimol emas.

4. [T, N1] max_depth=2 bilan o'qitilgan daraxtda 4 emas, 3 ta barg chiqdi. Eng ehtimolli sabab qaysi?
   To'g'ri: A) Bir tarmoq 1-qavatdayoq sof bo'lib, bo'linish to'xtadi
   Izoh: Sof tugunni bo'lishdan nopoklik kamaymaydi, daraxt u yerda to'xtaydi.

5. [E, N1] O'qitilgan daraxtning haqiqiy chuqurligini qaysi metod qaytaradi?
   To'g'ri: C) get_depth()
   Izoh: max_depth — berilgan yuqori chegara, get_n_leaves() — barglar soni.

6. [Q, N2] Tugunda 7 ta A va 3 ta B sinf misoli bor. Gini nopokligi nechaga teng?
   To'g'ri: A) 0.42
   Izoh: 1 − (0.49 + 0.09) = 0.42. 0.58 — kvadratlar yig'indisi; 0.21 — 0.7 · 0.3.

7. [Q, N2] Tugunda 3 ta A va 1 ta B misol bor. Entropiya (bitlarda) taxminan nechaga teng?
   To'g'ri: B) 0.811
   Izoh: 0.75 · log₂(4/3) + 0.25 · log₂4 = 0.311 + 0.5 = 0.811. 0.375 — shu tugunning Gini qiymati; 1.000 — teng aralash tugun.

8. [T, N2] Uch sinfli tugunda Gini nopokligi qachon eng katta bo'ladi?
   To'g'ri: B) Uch sinf teng ulushda bo'lganda, qiymati 0.667
   Izoh: 1 − 3 · (1/3)² = 0.667. Gini hech qachon 1 ga yetmaydi; 1.585 — uch sinfli teng tugunning entropiyasi.

9. [Q, N2] 100 misolli tugun 30 va 70 misolli bolalarga bo'lindi. Bolalarning Gini qiymati 0.2 va 0.4. Vaznli Gini nechaga teng?
   To'g'ri: B) 0.34
   Izoh: 0.3 · 0.2 + 0.7 · 0.4 = 0.34. 0.30 — vaznsiz o'rtacha; 0.26 — vaznlar almashtirib qo'yilgan.

10. [T, N2] Daraxt bitta tugunda qaysi bo'linishni tanlaydi?
   To'g'ri: D) Bolalarning vaznli nopokligini eng ko'p kamaytiradiganini
   Izoh: Yutuq = ota nopokligi − vaznli nopoklik; eng kattasi tanlanadi.

11. [Q, N2] Belgining tugundagi takrorlanmas qiymatlari 2.0, 2.4 va 3.0. scikit-learn qaysi chegaralarni sinab ko'radi?
   To'g'ri: D) 2.2 va 2.7
   Izoh: Chegaralar qo'shni qiymatlarning o'rtasidan olinadi.

12. [A, N2] random_state berilmagan daraxt iris da bir safar ildizda petal_width, boshqa safar petal_length ni tanladi. Buning sababi nima?
   To'g'ri: C) Ikki bo'linish bir xil yutuq beradi, teng holat tasodifan hal qilinadi
   Izoh: Ikkala belgi ham setosa ni aynan ajratadi; yutuq teng.

13. [T, N3] Nega StandardScaler qarorlar daraxtining bashoratlarini o'zgartirmaydi?
   To'g'ri: A) Daraxt faqat qiymatlar tartibiga qaraydi, masshtablash esa tartibni saqlaydi
   Izoh: Chiziqli o'suvchi o'zgartirish har bir chegara savolida xuddi o'sha misollarni ajratadi.

14. [Q, N3] Bitta belgi 1000 ga ko'paytirildi, qolganlari o'zgarmadi. Daraxtning shu belgi bo'yicha 0.35 bo'lgan chegarasi qanday bo'ladi?
   To'g'ri: D) 350 bo'ladi, bo'linish o'zgarmaydi
   Izoh: Chegara qiymatlar bilan birga cho'ziladi, misollar guruhi o'sha-o'sha.

15. [A, N3] Masshtablanmagan ma'lumotda k-NN 0.49, daraxt 0.92 aniqlik berdi. Masshtablashdan keyin k-NN 0.95 ga ko'tarildi. Eng to'g'ri izoh qaysi?
   To'g'ri: C) Katta birlikdagi ustun masofani egallab olgan edi, masshtablash buni tuzatdi
   Izoh: k-NN masofaga tayanadi; daraxt natijasi masshtablashdan keyin aynan o'zgarmaydi.

16. [E, N4] min_samples_leaf=20 parametri nimani anglatadi?
   To'g'ri: C) Har bir bargda kamida 20 ta o'qitish misoli bo'lishi kerak
   Izoh: Barglar soni max_leaf_nodes, chuqurlik max_depth bilan cheklanadi.

17. [T, N4] Cheklanmagan daraxt o'qitish to'plamida deyarli har doim 1.0 aniqlik beradi. Nega?
   To'g'ri: B) U barglar sof bo'lguncha bo'linib, har bir misolni ajratib oladi
   Izoh: Bir xil belgili, lekin turli sinfli misollar bo'lmasa, sof barglarga doim yetiladi.

18. [A, N4] max_depth bo'yicha natijalar: 1 — o'qitish 0.80, CV 0.80; 3 — 0.89 va 0.88; 10 — 1.00 va 0.84. Qaysi tashxis to'g'ri?
   To'g'ri: A) 1 — underfitting, 3 — muvozanat, 10 — overfitting
   Izoh: Ikkala son past — underfitting; o'qitish o'sib CV tushsa — overfitting.

19. [A, N4] breast_cancer da chuqurlik 3 dan cheklanmagangacha 5-fold CV 0.916–0.917 oralig'ida qoldi. Qaysi xulosa to'g'ri?
   To'g'ri: D) Chuqur daraxt bu yerda yutuq bermaydi, teng natijada sayozrog'i afzal
   Izoh: Sonlar deyarli bir xil; tushunarlilik va barqarorlik uchun sayoz daraxt tanlanadi.

20. [T, N5] Bitta daraxtning beqarorligi nimada namoyon bo'ladi?
   To'g'ri: D) Ma'lumot ozgina o'zgarsa, ildiz savoli va butun tuzilma o'zgarishi mumkin
   Izoh: Beqarorlik — yuqori variance; masshtablash daraxtga ta'sir qilmaydi.

21. [E, N5] feature_importances_ qiymatlari haqida qaysi gap to'g'ri?
   To'g'ri: A) Ular manfiy emas va yig'indisi 1 ga teng
   Izoh: Har belgi barcha bo'linishlardagi nopoklik kamayishining ulushi.

22. [A, N5] O'zaro kuchli bog'liq ikki belgi bor. Daraxt birinchisiga 0.80, ikkinchisiga 0.02 muhimlik berdi. Eng to'g'ri talqin qaysi?
   To'g'ri: A) Daraxt ulardan birini tanlagan, ikkinchisining kichik muhimligi uni foydasiz degani emas
   Izoh: Bog'liq belgilar orasida daraxt deyarli tasodifan bittasini oladi.

23. [T, N5] Random Forest bitta daraxtga qaraganda barqarorroq ishlashining asosiy sababi nima?
   To'g'ri: B) Turli tasodifiy nusxa va belgilarda o'qitilgan daraxtlar ovozi birlashtiriladi
   Izoh: Bagging va tasodifiy belgilar variance ni kamaytiradi.

24. [A, N5] Shifokorlar qaror sxemasini qog'ozda ko'rib tekshirmoqchi. Qaysi model ma'qul?
   To'g'ri: C) Sayoz bitta qarorlar daraxti
   Izoh: O'rmonni bitta qoidalar ro'yxati sifatida o'qib bo'lmaydi; k-NN qoida bermaydi.

# M08. k eng yaqin qo'shni (k-NN) — test banki kaliti (o'qituvchi uchun, public repoga qo'yilmaydi)

Savollar: 25. O'quv natijalari: N1 — masofa va ovozni qo'lda hisoblab k-NN bashoratini aytish; N2 — masshtablash zarurligi va uni to'g'ri qo'llash; N3 — k bilan overfitting va underfitting bog'liqligi; N4 — k ni tekshiruv to'plamida tanlash va bitta bo'linish beqarorligi; N5 — k-NN chegaralari: o'lchov la'nati, keraksiz belgilar, tezlik.

Bloom darajasi: E — eslash, T — tushunish, Q — qo'llash, A — tahlil.

Bloom taqsimoti: {'E': 4, 'Q': 7, 'T': 8, 'A': 6}.

1. [E, N1] KNeighborsClassifier da fit chaqirilganda asosan nima sodir bo'ladi?
   To'g'ri: C) Ma'lumot saqlab qo'yiladi, hisob bashoratda bajariladi
   Izoh: k-NN dangasa o'rganuvchi: fit ma'lumotni eslab qoladi. Ikkinchi distraktor boshqa algoritmning (markazlarga asoslangan) g'oyasi.

2. [E, N1] KNeighborsClassifier sukut bo'yicha qo'shnilarni qaysi masofa bilan topadi?
   To'g'ri: B) Evklid masofasi
   Izoh: Sukut bo'yicha Minkowski masofasi p = 2 bilan, ya'ni Evklid. Manxetten metric="manhattan" bilan yoqiladi.

3. [E, N1] Ikki sinfli masalada k ni ko'pincha toq son qilib olishning sababi nima?
   To'g'ri: C) Qo'shnilar ovozi teng bo'lib qolmasligi uchun
   Izoh: Juft k da ovoz 1:1, 2:2 bo'lishi mumkin. Kutubxona xato bermaydi, classes_ tartibidagi birinchi sinfni oladi.

4. [Q, N1] (1, 2) va (4, 6) nuqtalar orasidagi Evklid masofasi nechaga teng?
   To'g'ri: D) 5
   Izoh: √(3² + 4²) = 5. 7 — Manxetten masofasi, 25 — ildizdan oldingi qiymat, 4 — faqat ikkinchi koordinata farqi.

5. [Q, N1] (1, 1) va (4, 7) nuqtalar orasidagi Manxetten masofasi nechaga teng?
   To'g'ri: B) 9
   Izoh: |3| + |6| = 9. 6.71 — Evklid masofasi (√45), 45 — kvadratlar yig'indisi, 3 — faqat birinchi koordinata farqi.

6. [Q, N1] k = 5 da yangi nuqtaning qo'shnilari sinflari A, B, B, A, B. Ustunlar tartibi (A, B) bo'lsa, predict_proba nimani qaytaradi?
   To'g'ri: B) [0.4, 0.6]
   Izoh: k-NN ehtimoli ovozlar ulushi: A — 2/5, B — 3/5. Birinchi distraktor ustunlar tartibini teskari o'qish, oxirgisi ulush emas, son.

7. [Q, N1] O'qitish nuqtalari: (4, 3) — B, (2, 2) — A, (1, 2) — A, (6, 5) — B. Yangi nuqta (3, 3). k = 1 va k = 3 da bashorat qanday?
   To'g'ri: B) k = 1 da B, k = 3 da A
   Izoh: Masofalar 1 (B), 1.414 (A), 2.236 (A), 3.606 (B). Eng yaqini B, uchtasi ichida A ko'pchilik.

8. [T, N1] k-NN klassifikatorining predict_proba qiymati qanday hosil bo'ladi?
   To'g'ri: B) Eng yaqin k ta qo'shni ichidagi har bir sinf ulushi sifatida
   Izoh: Sigmoid — logistik regressiya mexanizmi. k-NN shunchaki ovozlarni sanaydi va k ga bo'ladi.

9. [T, N2] Nega k-NN dan oldin belgilarni standartlashtirish shart?
   To'g'ri: C) Katta birlikdagi belgi masofani boshqarib, qolganlarini yashiradi
   Izoh: Masofa sonlarning kattaligiga qaraydi. Kutubxona masshtablanmagan ma'lumotni ham qabul qiladi, xato bermaydi.

10. [Q, N2] Mijoz (40 yosh, 6000 ming so'm). R = (42, 7000), S = (25, 6100). Har belgini tarqalishiga (yosh 10, daromad 1000) bo'lgach, qaysi biri yaqinroq?
   To'g'ri: A) R, masofa taxminan 1.02
   Izoh: Masshtablangan: R — √(0.2² + 1²) ≈ 1.02, S — √(1.5² + 0.1²) ≈ 1.50. Xom masofalarda (1000.0 va 101.1) S yaqinroq ko'rinadi.

11. [T, N2] Test qismiga scaler.fit_transform qo'llash nega xato?
   To'g'ri: C) Test o'z o'rtachasi bilan o'zgarib, boshqa o'lchovga o'tadi
   Izoh: Testga faqat transform qo'llanadi: o'qitishdan olingan o'rtacha va standart og'ish bilan.

12. [A, N2] Wine ma'lumotida masshtablashsiz 4 belgili k-NN va faqat proline bilan qurilgan k-NN 54 ta test qatorining 52 tasida bir xil javob berdi. Bundan qanday xulosa chiqadi?
   To'g'ri: C) Masshtablashsiz model amalda faqat proline ga qarayapti
   Izoh: proline ning tarqalishi yuzlab birlik, qolganlari birlar atrofida. Masshtablashdan keyin aniqlik 0.685 dan 0.963 ga ko'tarildi, ya'ni qolgan belgilar foydali edi.

13. [A, N2] Uch sinfli ma'lumotda k-NN X_train_s da o'qitildi va test aniqligi 0.33 chiqdi. Tekshirganda score ga X_test berilgani ma'lum bo'ldi. Asosiy sabab nima?
   To'g'ri: A) Test qismiga transform qo'llanmagan
   Izoh: 0.33 — uch sinfda tasodifiy taxmin darajasi. Scaler ni faqat o'qitishda o'qitish to'g'ri, lekin testga ham transform qo'llash shart.

14. [T, N3] Takroriy qatorlar bo'lmasa, k = 1 da k-NN ning o'qitish to'plamidagi aniqligi qancha bo'ladi?
   To'g'ri: D) 1.0
   Izoh: O'qitish nuqtasining eng yaqin qo'shnisi o'zi (masofa 0), shuning uchun har doim to'g'ri. Bu raqam sifat haqida hech narsa aytmaydi.

15. [T, N3] k-NN da k oshirilsa, model murakkabligi va qaror chegarasi qanday o'zgaradi?
   To'g'ri: A) Murakkablik kamayadi, chegara silliqlashadi
   Izoh: k kichik — har nuqta o'z orolchasiga ega (overfitting), k katta — chegara silliq (underfitting xavfi).

16. [T, N3] O'qitish to'plamida 150 ta nuqta bor va k = 150 olindi. Model qanday bashorat qiladi?
   To'g'ri: D) Har qanday yangi nuqtaga o'qitishdagi ko'pchilik sinfni aytadi
   Izoh: Hamma nuqta har doim qo'shni, demak ovoz natijasi doim bir xil. Bu eng kuchli underfitting.

17. [A, N3] k = 101, o'qitish to'plamida 150 nuqta. O'qitish aniqligi 0.74, tekshiruv aniqligi 0.84; k = 25 da esa ular 0.89 va 0.93 edi. Tashxis va keyingi qadam qaysi?
   To'g'ri: A) Underfitting, k ni kamaytirish kerak
   Izoh: Ikkala aniqlik ham past, model haddan tashqari silliq. k-NN da murakkablikni oshirish uchun k kamaytiriladi.

18. [T, N4] k qiymatini qaysi to'plamdagi natija bo'yicha tanlash kerak?
   To'g'ri: A) Tekshiruv to'plami
   Izoh: O'qitish aniqligi bo'yicha har doim k = 1 yutadi. Test esa faqat yakuniy baho uchun qulflangan.

19. [Q, N4] val = {1: 0.83, 5: 0.92, 9: 0.93, 15: 0.93}. max(val, key=val.get) nimani qaytaradi?
   To'g'ri: D) 9
   Izoh: max kalitni qaytaradi, qiymatni emas. Teng qiymatlar orasida birinchi uchragan kalit olinadi.

20. [Q, N4] 300 nuqta avval test_size=0.25 bilan, so'ng qolgan qismi test_size=0.33 bilan bo'lindi. O'qitish, tekshiruv va test qismlarida nechtadan nuqta bo'ladi?
   To'g'ri: D) 150 / 75 / 75
   Izoh: Test 300 · 0.25 = 75. Qolgan 225 ning 0.33 qismi 74.25, kutubxona tekshiruv uchun yuqoriga yaxlitlaydi: 75. O'qitishga 150 qoladi.

21. [A, N4] Talaba k ni test aniqligi eng katta bo'lgan qiymat bo'yicha tanladi va hisobotga o'sha test aniqligini yozdi. Asosiy muammo nima?
   To'g'ri: A) Hisobotdagi aniqlik optimistik, chunki test tanlovga aralashdi
   Izoh: O'qitish aniqligi bo'yicha tanlash ham xato: u doim k = 1 ni tanlaydi. To'g'ri yo'l — tekshiruv to'plami.

22. [A, N4] Bir xil ma'lumotda tekshiruv qismini ajratadigan random_state ni 6 marta almashtirildi va 6 xil eng yaxshi k chiqdi (3 dan 19 gacha). Bundan qaysi xulosa to'g'ri?
   To'g'ri: B) Kichik tekshiruv to'plamida tanlov bo'linishga ko'p bog'liq, ishonchliroq baho kerak
   Izoh: Eng qulay bo'linishni tanlash yana tasodifga tayanish. Qotirilgan random_state takrorlanuvchanlik beradi, ishonchlilik emas. Yechim — cross-validation.

23. [E, N5] O'lchov la'nati (curse of dimensionality) k-NN uchun nimani anglatadi?
   To'g'ri: A) Juda ko'p o'lchamda nuqtalar bir-biridan deyarli bir xil uzoqlikda bo'lib qoladi
   Izoh: 1000 o'lchamli tasodifiy nuqtalarda eng yaqin va eng uzoq masofa nisbati 0.89 ga yetdi: "eng yaqin qo'shni" ma'nosini yo'qotadi.

24. [T, N5] Million qatorli datasetda k-NN ning asosiy amaliy kamchiligi nima?
   To'g'ri: C) Har bir bashorat uchun barcha o'qitish nuqtalarigacha masofa hisoblanadi
   Izoh: fit tez (faqat saqlash), predict sekin. Ikkinchi va uchinchi distraktorlar noto'g'ri: k-NN istalgancha sinf bilan ishlaydi.

25. [A, N5] 2 belgili ma'lumotga 2 ta tasodifiy ustun qo'shildi va masshtablangan k-NN aniqligi 0.878 dan 0.789 ga tushdi. Eng to'g'ri izoh qaysi?
   To'g'ri: D) Tasodifiy ustunlar masofaga teng qo'shilib, haqiqiy qo'shnilarni yashirdi
   Izoh: k-NN belgilarga og'irlik o'rganmaydi. Keraksiz ustunlarni olib tashlash yoki o'lchamni kamaytirish yordam beradi.

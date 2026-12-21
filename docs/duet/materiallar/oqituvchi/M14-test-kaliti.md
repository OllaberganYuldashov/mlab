# M14. Bosh komponentlar tahlili (PCA) — test banki kaliti (o'qituvchi uchun, public repoga qo'yilmaydi)

Savollar: 25. O'quv natijalari: N1 — PCA g'oyasi va proyeksiya dispersiyasini hisoblash; N2 — standartlashtirish zarurati; N3 — komponentlar sonini tanlash (95% qoidasi, svd_solver); N4 — PCA ni pipeline ichida tasniflash bilan qo'llash; N5 — tiklash xatosi va PCA chegaralari.

Bloom darajasi: E — eslash, T — tushunish, Q — qo'llash, A — tahlil.

Bloom taqsimoti: {'E': 4, 'Q': 8, 'T': 8, 'A': 5}.

1. [E, N1] PCA birinchi bosh komponentni (PC1) qanday tanlaydi?
   To'g'ri: A) Proyeksiyalar dispersiyasi eng katta bo'ladigan yo'nalish sifatida
   Izoh: PCA nishonga qaramaydi va asl ustunni emas, yangi yo'nalishni tanlaydi.

2. [E, N1] Ikkinchi bosh komponent (PC2) qaysi shartni bajaradi?
   To'g'ri: D) PC1 ga perpendikulyar yo'nalishlar ichida dispersiyasi eng katta
   Izoh: Komponentlar o'zaro perpendikulyar va dispersiya kamayish tartibida.

3. [Q, N1] Uchta nuqta (−1, −2), (0, 0), (1, 2) bitta to'g'ri chiziqda yotadi. explained_variance_ratio_[0] nechaga teng?
   To'g'ri: B) 1.0
   Izoh: Barcha nuqtalar bitta yo'nalishda, PC1 hamma dispersiyani oladi. 0.8 — faqat y o'qi (4 / 5), 0.2 — faqat x o'qi (1 / 5).

4. [Q, N1] 13 ta belgili ma'lumotga PCA(n_components=3).fit(X) qo'llandi. pca.components_ ning shakli qanday?
   To'g'ri: B) (3, 13)
   Izoh: Har qator bitta komponent yo'nalishi, uzunligi belgilar soniga teng. (len(X), 3) — transform natijasining shakli.

5. [T, N1] Barcha komponentlar saqlanganda (n_components berilmaganda) komponentlar dispersiyalari yig'indisi haqida nima deyish mumkin?
   To'g'ri: D) Asl belgilar dispersiyalari yig'indisiga teng
   Izoh: PCA axborotni qayta taqsimlaydi. 1 ga explained_variance_ratio_ yig'indisi teng. Belgilar soniga faqat standartlangan ma'lumotda taxminan teng bo'ladi.

6. [A, N1] Ikki kompyuterda PC1 [0.85, 0.53] va [−0.85, −0.53] chiqdi. Bu qanday izohlanadi?
   To'g'ri: C) Bu bir xil o'q, yo'nalish ishorasi ixtiyoriy
   Izoh: v va −v bir xil chiziqni aniqlaydi, proyeksiyalar faqat ishorasi bilan farq qiladi.

7. [T, N1] "PCA(n_components=2) eng muhim 2 ta asl ustunni tanlaydi" degan gap nega noto'g'ri?
   To'g'ri: C) PCA asl ustunlarni emas, ularning aralashmasidan yangi o'qlar quradi
   Izoh: Asl ustunlarni tanlash belgi tanlash (masalan, Lasso) vazifasi.

8. [T, N2] Nega turli birlikdagi belgilarda PCA dan oldin standartlashtirish kerak?
   To'g'ri: A) Aks holda katta birlikdagi belgi dispersiyani egallab, PC1 ni o'ziga buradi
   Izoh: Misolda so'mdagi maosh standartlashsiz PC1 ning deyarli 100% ini egalladi.

9. [A, N2] Masshtabsiz ma'lumotda PCA ulushlari [0.999, 0.001, 0.000]. Birinchi navbatda nimani tekshirasiz?
   To'g'ri: A) Ustunlar dispersiyalarini: bittasi boshqalardan juda katta emasmi
   Izoh: Bunday ulush odatda o'lchov birligi belgisi. Standartlashdan keyin manzara o'zgaradi.

10. [T, N2] Qaysi holatda PCA dan oldin standartlashtirish majburiy emas?
   To'g'ri: B) Barcha belgilar bir xil birlikda bo'lsa, masalan rasm piksellari
   Izoh: Bir xil birlikdagi belgilarning dispersiyalari solishtirsa bo'ladigan miqdorlar.

11. [Q, N3] explained_variance_ratio_ = [0.45, 0.25, 0.15, 0.08, 0.04, 0.03]. 95% qoidasi bo'yicha nechta komponent olinadi?
   To'g'ri: A) 5
   Izoh: Yig'ma: 0.45, 0.70, 0.85, 0.93, 0.97, 1.00. 0.95 ga birinchi bo'lib 5-komponent yetadi; 4 da 0.93 qoladi.

12. [Q, N3] yigma = np.array([0.60, 0.85, 0.92, 0.99]) bo'lsa, int(np.argmax(yigma >= 0.9)) + 1 nimani qaytaradi?
   To'g'ri: B) 3
   Izoh: Birinchi True indeksi 2 (0.92), +1 bilan 3. 2 javobi +1 ni unutish xatosi.

13. [T, N3] PCA(n_components=0.95, svd_solver="full") nimani bildiradi?
   To'g'ri: A) Dispersiyaning kamida 95% ini saqlaydigan eng kam komponentlar olinadi
   Izoh: Kasr qiymat dispersiya ulushi chegarasi. Tanlangan son n_components_ da.

14. [Q, N3] pca = PCA(n_components=0.95, svd_solver="full").fit(X) dan keyin tanlangan komponentlar soni qayerda?
   To'g'ri: B) pca.n_components_
   Izoh: n_components parametri 0.95 bo'lib qoladi. components_.shape[1] belgilar soni.

15. [T, N3] Avtomatik baholanadigan topshiriqda PCA nega svd_solver="full" bilan beriladi?
   To'g'ri: C) Hisob aniq va takrorlanadigan bo'lishi uchun
   Izoh: "auto" versiyaga qarab usul tanlaydi, "randomized" taqribiy va tasodifga bog'liq.

16. [E, N3] svd_solver="randomized" ning xususiyati qaysi?
   To'g'ri: A) Katta ma'lumot uchun tez, lekin taqribiy va tasodifga tayanadi
   Izoh: Takrorlanish uchun random_state kerak.

17. [Q, N3] PCA(n_components=0.95, svd_solver="randomized").fit(X) chaqirilsa nima bo'ladi?
   To'g'ri: D) Xato chiqadi, bu usulda n_components butun son bo'lishi kerak
   Izoh: Kasr chegara "full" bilan ishlaydi.

18. [T, N4] Nega PCA modelga pipeline ichida ulanadi?
   To'g'ri: C) PCA ham ma'lumotdan o'rganadi, u faqat o'qitish qismida o'qitilishi kerak
   Izoh: PCA o'rtacha va yo'nalishlarni o'rganadi. Butun ma'lumotda o'qitilsa, test qismi sizib o'tadi.

19. [A, N4] Talaba PCA ni butun X da o'qitib, keyin ma'lumotni train/test ga bo'ldi va 0.95 aniqlik oldi. Bahoga qanday qarash kerak?
   To'g'ri: D) Biroz optimistik, PCA test qatorlarini ham ko'rgan
   Izoh: Nishonga qaramasa ham, PCA test qismining tuzilishidan o'rgangan. Bu sizish.

20. [A, N4] Test aniqligi: 1 komponent 0.63, 6 komponent 0.99, PCA siz (40 belgi) 0.97. Eng asosli xulosa qaysi?
   To'g'ri: D) Foydali axborot taxminan 6 ta yo'nalishda, qolganlari asosan takror va shovqin
   Izoh: Juda kam komponent axborotni yo'qotadi, ko'paytirilsa natija PCA siz modelga yaqinlashadi.

21. [Q, N4] PCA va logistik regressiya uchun qaysi pipeline to'g'ri tartibda?
   To'g'ri: D) make_pipeline(StandardScaler(), PCA(n_components=5), LogisticRegression())
   Izoh: Avval masshtab, keyin PCA (masshtabga sezgir), oxirida model.

22. [T, N5] pca.inverse_transform(pca.transform(X)) nima qaytaradi?
   To'g'ri: C) Asl o'lchovdagi, faqat saqlangan komponentlardan tiklangan yaqinlashuvni
   Izoh: Tashlangan komponentlar qaytmaydi, farq tiklash xatosi.

23. [Q, N5] PCA barcha komponentlar bilan (n_components berilmasdan) o'qitildi. Tiklash xatosi qancha bo'ladi?
   To'g'ri: C) Taxminan 0
   Izoh: Hech bir komponent tashlanmagan, tiklash to'liq (faqat yaxlitlash xatosi qoladi).

24. [A, N5] PC1 dispersiyaning 98.6% ini saqladi, lekin faqat PC1 bilan aniqlik 0.96 dan 0.57 ga tushdi. Sabab nima?
   To'g'ri: B) Sinf axboroti kichik dispersiyali yo'nalishda qolib ketgan
   Izoh: Ko'p dispersiya saqlanishi foydali axborot saqlanganini kafolatlamaydi.

25. [E, N5] Ma'lumot spiral shaklidagi egri sirtda yotsa, PCA nega yaxshi ishlamaydi?
   To'g'ri: A) PCA faqat chiziqli proyeksiyalar quradi
   Izoh: Yangi o'qlar asl belgilarning chiziqli kombinatsiyasi.

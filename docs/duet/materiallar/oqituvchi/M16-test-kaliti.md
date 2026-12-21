# M16. Perseptron va MLP — test banki kaliti (o'qituvchi uchun, public repoga qo'yilmaydi)

Savollar: 25. O'quv natijalari: N1 — neyron chiqishini qo'lda hisoblash; N2 — perseptron qoidasi va XOR muammosi; N3 — nochiziqli faollashtirish zarurati; N4 — coefs_, intercepts_ va parametrlar soni; N5 — MLPClassifier ni pipeline'da o'qitish va arxitekturalarni solishtirish.

Bloom darajasi: E — eslash, T — tushunish, Q — qo'llash, A — tahlil.

Bloom taqsimoti: {'E': 4, 'Q': 8, 'T': 8, 'A': 5}.

1. [E, N1] Sun'iy neyron chiqishi qanday hisoblanadi?
   To'g'ri: D) a = f(w·x + b)
   Izoh: Avval chiziqli qism z = w·x + b, so'ng faollashtirish f.

2. [Q, N1] Neyronda w = (0.5, 1.5), b = 0.2, kirish x = (2, −1). Chiziqli qism z nechaga teng?
   To'g'ri: A) −0.3
   Izoh: 1 − 1.5 + 0.2 = −0.3. 0.3 — ishora xatosi; −0.5 — siljish unutilgan; 2.7 — manfiy kirish ishorasi tashlab yuborilgan.

3. [Q, N1] Neyronda w = (1, −2), b = 0.5, kirish x = (1, 1), faollashtirish ReLU. Chiqish nechaga teng?
   To'g'ri: C) 0
   Izoh: z = −0.5, ReLU manfiyni nolga aylantiradi. −0.5 — faollashtirish qo'llanmagan.

4. [T, N1] Logistik regressiya neyron tarmoq nuqtai nazaridan nimaga teng?
   To'g'ri: A) Sigmoid faollashtirishli bitta neyronga
   Izoh: z = w·x + b va sigmoid — bitta neyronning o'zi.

5. [E, N2] Perseptron xato qilganda og'irliklar qaysi qoida bilan yangilanadi?
   To'g'ri: B) w ← w + η · (y − ŷ) · x
   Izoh: Oxirgi distraktor eski og'irlikni unutadi; ikkinchisi xatoni emas, bashoratni ishlatadi.

6. [Q, N2] Perseptronda w = (0, 0), b = 0, η = 0.1. Misol x = (1, 1), y = 1, bashorat ŷ = 0. Yangilanishdan keyin w va b qanday bo'ladi?
   To'g'ri: D) w = (0.1, 0.1), b = 0.1
   Izoh: Xato y − ŷ = 1; w ga 0.1 · 1 · (1, 1), b ga 0.1 qo'shiladi. Oxirgi distraktor η ni unutgan.

7. [T, N2] Perseptron x = (0, 0) misolida xato qildi. Yangilanishda nima o'zgaradi?
   To'g'ri: A) Faqat siljish b
   Izoh: Og'irlik qo'shimchasi η · (y − ŷ) · x, x = 0 bo'lgani uchun nol; b esa η · (y − ŷ) ga o'zgaradi.

8. [T, N2] Bitta perseptron XOR ni nega xatosiz o'rgana olmaydi?
   To'g'ri: C) XOR sinflarini bitta to'g'ri chiziq ajrata olmaydi
   Izoh: Perseptron chegarasi to'g'ri chiziq; AND ham to'rtta misoldan o'rganiladi.

9. [A, N2] Talaba perseptronni XOR da 1000 davr o'qitdi, xatolar soni har davrda 4 ta bo'lib qoldi. Eng to'g'ri qaror qaysi?
   To'g'ri: B) Kamida bitta yashirin qatlamli tarmoqqa o'tish
   Izoh: Muammo model tuzilishida, o'qitish sozlamasida emas.

10. [T, N2] XOR ni yechadigan qo'lda qurilgan tarmoqda yashirin neyronlar OR va AND ni hisoblaydi. Bu yashirin qatlam nima qildi?
   To'g'ri: D) Nuqtalarni sinflari chiziqli ajraladigan koordinatalarga o'tkazdi
   Izoh: (0, 1) va (1, 0) ikkalasi (1, 0) ga tushadi, yangi fazoda chiziq bilan ajraladi.

11. [E, N3] ReLU funksiyasi qanday aniqlanadi?
   To'g'ri: C) max(0, z)
   Izoh: Birinchi distraktor — sigmoid.

12. [T, N3] Uch qatlamli tarmoqning barcha qatlamlaridan faollashtirish olib tashlandi. Tarmoq nimaga teng bo'ladi?
   To'g'ri: A) Bitta chiziqli modelga
   Izoh: (xW₁ + b₁)W₂ + b₂ = x(W₁W₂) + (b₁W₂ + b₂): yana chiziqli.

13. [T, N3] Pog'onali funksiya zamonaviy tarmoqlarda nega ishlatilmaydi?
   To'g'ri: D) Hosilasi deyarli hamma joyda nol, gradient tushish ishlamaydi
   Izoh: Pog'onali funksiya chiziqli emas, lekin gradienti foydasiz.

14. [Q, N3] z = 2 bo'lsa, sigmoid, tanh va ReLU chiqishlari taxminan qanday?
   To'g'ri: D) 0.881, 0.964, 2
   Izoh: Birinchi distraktor sigmoid va tanh ni almashtirgan; 0.5, 0 — z = 0 dagi qiymatlar.

15. [Q, N4] 4 belgili, 3 sinfli masalada 5 neyronli bitta yashirin qatlamli MLP nechta parametrga ega?
   To'g'ri: A) 43
   Izoh: (4·5 + 5) + (5·3 + 3) = 25 + 18. 35 — siljishsiz; 31 — chiqishda bitta neyron (ikki sinf kabi); 40 — chiqish siljishlari unutilgan.

16. [Q, N4] 8 belgili ikki sinfli masalada hidden_layer_sizes=(6,) bo'lgan MLP nechta parametrga ega?
   To'g'ri: B) 61
   Izoh: 8·6 + 6 + 6·1 + 1 = 61. 68 — chiqishda 2 neyron; 54 — siljishsiz; 60 — chiqish siljishi unutilgan.

17. [Q, N4] 10 belgili, 3 sinfli ma'lumotda hidden_layer_sizes=(4,) tarmoqda mlp.coefs_[1].shape nimaga teng?
   To'g'ri: C) (4, 3)
   Izoh: coefs_[1] yashirin → chiqish: (n_in, n_out). (10, 4) — coefs_[0]; (4,) — intercepts_[0].

18. [T, N4] MLPClassifier da mlp.intercepts_ ro'yxati nimani saqlaydi?
   To'g'ri: C) Har qatlam juftligi uchun siljishlar vektorini
   Izoh: Og'irliklar — coefs_, yo'qotishlar — loss_curve_.

19. [Q, N4] Pipeline ichidagi MLP ning barcha parametrlari sonini qaysi kod to'g'ri hisoblaydi?
   To'g'ri: B) sum(W.size for W in mlp.coefs_) + sum(b.size for b in mlp.intercepts_)
   Izoh: len — massivlar soni, size — har massivdagi sonlar soni; siljishlarni ham qo'shish kerak.

20. [A, N4] 12 belgili ikki sinfli ma'lumotda hidden_layer_sizes=(5,) tarmoq uchun talaba parametrlarni qo'lda 77 deb hisobladi, kod esa 71 chiqardi. Xato qayerda?
   To'g'ri: B) Ikki sinfda chiqish qatlamida bitta neyron bo'ladi
   Izoh: 12·5 + 5 + 5·1 + 1 = 71; talaba chiqishga 2 neyron olgan: 60 + 5 + 10 + 2 = 77.

21. [E, N5] MLPClassifier(hidden_layer_sizes=(64, 32)) qanday tarmoq yaratadi?
   To'g'ri: A) Ikki yashirin qatlam, 64 va 32 neyron
   Izoh: Kortejdagi har son bitta yashirin qatlamdagi neyronlar soni.

22. [T, N5] Nega MLPClassifier dan oldin StandardScaler pipeline ichida qo'yiladi?
   To'g'ri: B) Gradient tushish tezroq va barqarorroq yaqinlashadi
   Izoh: Turli shkaladagi belgilar gradient tushishni sekinlashtiradi; pipeline esa sizishni oldini oladi.

23. [A, N5] MLP o'qitish aniqligi 1.000, test aniqligi 0.90. Overfittingni kamaytirish uchun qaysi o'zgartirish eng mos?
   To'g'ri: A) alpha ni oshirib, L2 jarimani kuchaytirish
   Izoh: alpha og'irliklarni kichraytiradi; qolgan uchtasi modelni o'qitish ma'lumotiga yanada moslaydi yoki o'qitishni buzadi.

24. [A, N5] (32,) tarmoq: o'qitish 1.000, test 0.980. (32, 32) tarmoq: o'qitish 1.000, test 0.969. Eng asosli xulosa qaysi?
   To'g'ri: D) Ikkinchi qatlam foyda bermadi, kichik farqni umumlashtirib bo'lmaydi
   Izoh: Farq bitta bo'linish tasodifiga ham bog'liq; o'qitish 1.000 underfitting emas.

25. [A, N5] MLP o'qitilganda ConvergenceWarning chiqdi, n_iter_ = max_iter = 200. Eng to'g'ri birinchi qadam qaysi?
   To'g'ri: C) max_iter ni oshirish va masshtablash qilinganini tekshirish
   Izoh: Optimallashtirish oxirigacha yetmagan; masshtabsiz ma'lumot ham sekin yaqinlashishga sabab.

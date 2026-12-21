# M20. Rekurrent neyron tarmoqlar (RNN) — test banki kaliti (o'qituvchi uchun, public repoga qo'yilmaydi)

Savollar: 25. O'quv natijalari: N1 — ketma-ketlik masalasini sxemaga ajratish; N2 — sirpanuvchi oyna va vaqt tartibida bo'lish; N3 — RNN qadamini hisoblash va parametrlar soni; N4 — BPTT da gradientning so'nishi va portlashi; N5 — gradient kesish va oddiy RNN cheklovlari.

Bloom darajasi: E — eslash, T — tushunish, Q — qo'llash, A — tahlil.

Bloom taqsimoti: {'E': 5, 'T': 8, 'Q': 7, 'A': 5}.

1. [E, N1] Ingliz tilidagi jumlani o'zbek tiliga tarjima qilish qaysi ketma-ketlik sxemasiga kiradi?
   To'g'ri: A) Kodlovchi va dekodlovchi (encoder–decoder)
   Izoh: Kirish va chiqish uzunligi har xil bo'lishi mumkin; sinxron sxemada har so'zga aynan bitta javob bo'lardi.

2. [T, N1] Jumladagi har bir so'z uchun uning so'z turkumini (ot, fe'l, sifat) aniqlash qaysi sxema?
   To'g'ri: A) Ko'pdan-ko'pga, sinxron
   Izoh: Har kirish elementiga aynan bitta chiqish mos keladi.

3. [T, N1] Nega oddiy MLP o'zgaruvchan uzunlikdagi jumlalarni o'qishga noqulay?
   To'g'ri: C) Uning kirish qatlami qat'iy uzunlikdagi vektor kutadi
   Izoh: Oyna yoki to'ldirish (padding) bilan uzunlikni majburan tenglash kerak bo'ladi.

4. [Q, N2] Qator [1, 2, 3, 4, 5] va k = 2. Sirpanuvchi oynada y = qator[k:] nimaga teng?
   To'g'ri: A) [3, 4, 5]
   Izoh: Nishon har oynadan keyingi qiymat; birinchi k ta qiymat faqat belgi bo'ladi.

5. [Q, N2] 100 ta qiymatli qatordan k = 10 oyna bilan jadval yasaldi. X matritsasining shakli qanday?
   To'g'ri: A) (90, 10)
   Izoh: Misollar soni n − k = 90, ustunlar soni k = 10. (91, 10) oxirgi oynani nishonsiz qoldirgan.

6. [T, N2] Vaqt qatoridan yasalgan oynalarni train_test_split bilan tasodifiy bo'lsak nima bo'ladi?
   To'g'ri: D) Kelajakdagi qiymatlar o'qitishga tushib, baho optimistik chiqadi
   Izoh: Qo'shni oynalar deyarli bir xil qiymatlardan iborat; aralashtirilsa test oynasining "qo'shnisi" o'qitishda bo'ladi.

7. [E, N2] Vaqt qatorida naive (sodda) tayanch bashorat qanday quriladi?
   To'g'ri: A) Keyingi qiymat oxirgi kuzatilgan qiymatga teng deb olinadi
   Izoh: O'rtacha ham tayanch bo'lishi mumkin, lekin naive bashorat aynan oxirgi qiymat.

8. [A, N2] Vaqt qatorida MLP test MAE = 0.15, naive tayanch MAE = 0.12 chiqdi. To'g'ri xulosa qaysi?
   To'g'ri: C) Model hozircha foydasiz, uni tayanchdan yaxshilash kerak
   Izoh: Model eng sodda qoidadan yomon bo'lsa, uni ishlatishga asos yo'q; trend yoki oyna uzunligini tekshirish kerak.

9. [A, N2] Talaba oynalarni aralashtirib bo'lganda MAE 0.05, vaqt tartibida bo'lganda 0.12 oldi. Hisobotga qaysi biri yoziladi va nega?
   To'g'ri: C) 0.12, chunki u real ishdagidek faqat o'tmishdan bashorat qiladi
   Izoh: Aralashtirilgan bo'lishda kelajak o'qitishga sizgan, shuning uchun 0.05 optimistik.

10. [E, N3] RNN da yashirin holat h nima vazifani bajaradi?
   To'g'ri: C) Shu paytgacha o'qilgan elementlarning qisqacha mazmunini saqlaydi
   Izoh: hₜ oldingi hₜ₋₁ va joriy xₜ dan hisoblanadi, shuning uchun o'tmishni o'zida jamlaydi.

11. [Q, N3] Skalyar RNN da wₓ = 0.5, wₕ = 0.8, b = 0, h₀ = 0, birinchi kirish x₁ = 2. h₁ = tanh(z) nechaga teng?
   To'g'ri: B) 0.762
   Izoh: z = 0.5·2 = 1, tanh(1) ≈ 0.762. 1.000 — z ning o'zi, 0.964 — tanh(2), ya'ni wₓ unutilgan.

12. [Q, N3] Skalyar RNN da wₓ = 1, wₕ = 0.5, b = 0, h₀ = 0. Kirish 0, keyin 2. Ikkinchi qadamdagi z qancha?
   To'g'ri: D) 2.0
   Izoh: h₁ = tanh(0) = 0, shuning uchun z₂ = 1·2 + 0.5·0 = 2.

13. [T, N3] Nega bitta RNN 5 so'zli va 50 so'zli jumlani bir xil parametrlar bilan o'qiy oladi?
   To'g'ri: D) Wₓ, Wₕ va b barcha vaqt qadamlarida bir xil ishlatiladi
   Izoh: Bu CNN dagi filtr og'irliklarini bo'lishishning vaqt bo'yicha o'xshashi.

14. [Q, N3] RNN qatlamida kirish d = 4, yashirin holat n = 8. Qatlamda nechta parametr bor?
   To'g'ri: B) 104
   Izoh: n·(d + n + 1) = 8·13 = 104. 96 — bias unutilgan, 136 — d o'rniga n olingan, 40 — Wₕ unutilgan.

15. [T, N3] RNN qatlamida d = 10, n = 20. Ketma-ketlik uzunligi 50 dan 100 ga oshirilsa, parametrlar soni qanday o'zgaradi?
   To'g'ri: B) 620 ligicha qoladi
   Izoh: 20·(10 + 20 + 1) = 620; uzunlik parametrlarga ta'sir qilmaydi.

16. [E, N4] BPTT (Backpropagation Through Time) nima?
   To'g'ri: C) RNN ni vaqt bo'ylab yoyib, oddiy teskari tarqalishni qo'llash
   Izoh: Yoyilgan tarmoqda og'irliklar bo'lishilgan, ularning gradienti qadamlar hissalari yig'indisi.

17. [T, N4] Skalyar RNN da bitta qadam orqaga o'tganda gradient qaysi ko'paytuvchiga ko'payadi?
   To'g'ri: B) wₕ · (1 − hₜ²)
   Izoh: hₜ = tanh(...) bo'lgani uchun ∂hₜ/∂hₜ₋₁ = wₕ · tanh' = wₕ · (1 − hₜ²).

18. [Q, N4] Kirishlar nol va h doim 0 bo'lib qolgan skalyar RNN da wₕ = 0.9. 10 qadam orqaga ∂h₁₀/∂h₀ taxminan nechaga teng?
   To'g'ri: D) 0.35
   Izoh: h = 0 da tanh hosilasi 1, ko'paytuvchi 0.9; 0.9¹⁰ ≈ 0.349. 9.0 — qo'shish, 0.09 — ko'paytuvchini o'nga bo'lish.

19. [T, N4] Gradient vaqt bo'ylab so'nishi amalda nimaga olib keladi?
   To'g'ri: D) Model uzoq o'tmishdagi kirishlar bilan bog'liqlikni deyarli o'rganmaydi
   Izoh: NaN — portlash belgisi. So'nish faqat uzoq bog'liqliklarga ta'sir qiladi, yaqin kontekst o'rganiladi.

20. [A, N4] Skalyar RNN da wₕ = 1.5 bo'lganda gradient 5 qadamda 7.5 marta o'sdi, 50 qadamda esa 10⁻¹⁵ gacha so'ndi. Asosiy sabab nima?
   To'g'ri: A) h birga yaqinlashib, tanh to'yindi va uning hosilasi kichraydi
   Izoh: Ko'paytuvchi wₕ·(1 − h²); h ≈ 0.886 da 1.5·0.21 ≈ 0.32 < 1.

21. [E, N5] Gradient kesish (gradient clipping) nima qiladi?
   To'g'ri: C) Gradient normasi chegaradan oshsa, yo'nalishini saqlab uzunligini chegaragacha kichraytiradi
   Izoh: Uchinchi distraktor — kesilgan BPTT g'oyasi, gradient kesish emas.

22. [Q, N5] Gradient g = (6, 8), chegara c = 2. Norma bo'yicha kesishdan keyin g qanday bo'ladi?
   To'g'ri: B) (1.2, 1.6)
   Izoh: ‖g‖ = 10, ko'paytuvchi 2/10 = 0.2. (2, 2) — har elementni alohida kesish, (0.6, 0.8) — birlik uzunlikka keltirish.

23. [T, N5] Nega gradient kesish yo'qolayotgan gradient muammosini hal qilmaydi?
   To'g'ri: B) U faqat katta gradientni kichraytiradi, kichigini kattalashtirmaydi
   Izoh: So'ngan gradientda uzoqdagi kirish haqida axborot qolmagan, uni chegaralash bilan tiklab bo'lmaydi.

24. [A, N5] RNN yo'qotishi o'qitish davomida tekis tushib borib, bir qadamda keskin sakradi va NaN bo'ldi. Eng to'g'ri birinchi chora qaysi?
   To'g'ri: A) Gradient kesishni yoqish va o'rganish tezligini kamaytirish
   Izoh: Keskin sakrash va NaN — gradient portlashi; chiziqli aktivatsiya holatni chegaralamaydi.

25. [A, N5] RNN sharhdagi oxirgi 10 so'zga yaxshi javob beradi, lekin 40 so'z oldin kelgan inkorni hisobga olmaydi. Qaysi o'zgarish eng ko'p yordam beradi?
   To'g'ri: D) Oddiy RNN o'rniga darvozali arxitektura (LSTM yoki GRU) ishlatish
   Izoh: Bu yo'qolayotgan gradient belgisi; kesish uni hal qilmaydi, qisqa BPTT esa yomonlashtiradi.

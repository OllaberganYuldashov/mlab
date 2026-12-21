# M18. CNN, 1-qism: konvolyutsiya — test banki kaliti (o'qituvchi uchun, public repoga qo'yilmaydi)

Savollar: 25. O'quv natijalari: N1 — tasvirni matritsa sifatida tasvirlash va jadvaldan tasvirga o'tkazish; N2 — konvolyutsiyani qo'lda hisoblash va correlate2d bilan tekshirish; N3 — chiqish o'lchamini hisoblash (padding, stride); N4 — ReLU ni np.maximum bilan qo'llash; N5 — og'irliklarni bo'lishish, parametrlar soni va o'rganiladigan filtrlar.

Bloom darajasi: E — eslash, T — tushunish, Q — qo'llash, A — tahlil.

Bloom taqsimoti: {'E': 4, 'Q': 8, 'T': 8, 'A': 5}.

1. [E, N1] digits datasetidagi bitta tasvir kompyuterda qanday saqlanadi?
   To'g'ri: B) 8×8 o'lchamli, 0 dan 16 gacha yorqinlik sonlari matritsasi
   Izoh: digits kulrang: bitta kanal, yorqinlik 0–16.

2. [Q, N1] digits jadvalida 5-qator, 1-ustundagi piksel qaysi ustunda turadi?
   To'g'ri: A) p41
   Izoh: 8 · 5 + 1. p13 — qator va ustun almashgan; p51 — 10 ga ko'paytirilgan.

3. [Q, N1] df.drop(columns=["digit"]).to_numpy().reshape(-1, 8, 8) natijasining shakli qanday? Jadvalda 1797 qator bor.
   To'g'ri: D) (1797, 8, 8)
   Izoh: -1 qolgan o'lchamni hisoblaydi; (1797, 65) — drop dan oldingi jadval.

4. [T, N1] MLP ga piksellarni hammasi uchun bir xil tartibda aralashtirib bersak, nega uning aniqligi deyarli o'zgarmaydi?
   To'g'ri: B) MLP piksellarning qo'shnichiligidan foydalanmaydi
   Izoh: To'liq bog'langan qatlam uchun ustunlar tartibi ahamiyatsiz; konvolyutsiya esa qo'shni piksellar munosabatini ishlatadi.

5. [E, N2] Konvolyutsiya qatlamida filtr har joyda qanday hisob bajaradi?
   To'g'ri: B) Ustma-ust tushgan sonlarni juft-juft ko'paytirib, yig'adi
   Izoh: Eng kattasini olish — max pooling; @ matritsa ko'paytmasi boshqa amal.

6. [Q, N2] Tasvir bo'lagi [[1, 2, 0], [0, 3, 1], [2, 0, 1]], filtr [[0, 1, 0], [1, −4, 1], [0, 1, 0]]. correlate2d shu joyda qanday son beradi?
   To'g'ri: A) −9
   Izoh: 2 + 0 − 12 + 1 + 0 = −9. −12 — faqat markaz; 3 — faqat qo'shnilar.

7. [T, N2] Filtr [[−1, 2, −1], [−1, 2, −1], [−1, 2, −1]] qiymatlari yig'indisi 0. Barcha piksellari 7 ga teng bir tekis tasvirda u qanday javob beradi?
   To'g'ri: C) Hamma joyda 0
   Izoh: 7 · (−3 + 6 − 3) = 0: yig'indisi nol filtr bir tekis sohaga javob bermaydi, faqat o'zgarishlarga javob beradi.

8. [T, N2] CNN dagi hisobga scipy.signal ning qaysi funksiyasi mos keladi va nega?
   To'g'ri: D) correlate2d, chunki CNN filtrni aylantirmaydi
   Izoh: convolve2d filtrni aylantiradi; natijalar faqat simmetrik filtrda mos tushadi.

9. [A, N2] Talaba correlate2d o'rniga convolve2d ishlatdi, lekin natija o'zgarmadi. Uning filtri haqida nima deyish mumkin?
   To'g'ri: A) Filtr 180° aylantirishga nisbatan simmetrik
   Izoh: convolve2d filtrni aylantiradi; aylantirilgan filtr o'ziga teng bo'lsa, natija bir xil.

10. [A, N2] Vertikal chiziq filtri [[−1, 2, −1], ...] bilan olingan xaritaning 1-ustunida katta musbat qiymatlar chiqdi (mode="valid"). Tasvirning qaysi ustunida tik chiziq bor?
   To'g'ri: C) 2-ustunida
   Izoh: valid rejimda xaritaning j-ustuni filtr markazi tasvirning j + 1-ustuniga tushgan holat.

11. [E, N3] Chiqish o'lchami formulasi qaysi? (N — kirish, K — filtr, p — padding, s — stride)
   To'g'ri: C) ⌊(N + 2p − K) / s⌋ + 1
   Izoh: Padding ikki tomonga qo'shiladi, filtr o'lchami ayiriladi, stride ga bo'linadi.

12. [Q, N3] 10×10 tasvirga 3×3 filtr mode="valid" bilan qo'llandi. Xarita o'lchami qanday?
   To'g'ri: D) 8×8
   Izoh: 10 − 3 + 1. 10×10 — same, 12×12 — full, 7×7 da +1 unutilgan.

13. [Q, N3] 32×32 tasvirga 3×3 filtr padding 0, stride 2 bilan qo'llandi. Xarita o'lchami qanday?
   To'g'ri: A) 15×15
   Izoh: ⌊29 / 2⌋ + 1 = 15. 30×30 — stride 1; 16×16 — 32 / 2.

14. [T, N3] 3×3 filtrda padding 1 olinsa, chiqish nega kirish bilan bir xil o'lchamda qoladi?
   To'g'ri: A) Ramka ikki tomondan 2 piksel qo'shadi, filtr esa 2 piksel kichraytiradi
   Izoh: N + 2 − 3 + 1 = N.

15. [T, N3] Stride 2 bilan konvolyutsiya stride 1 dagidan qanday farq qiladi?
   To'g'ri: B) Filtr har qadamda 2 piksel suriladi, xarita taxminan 2 barobar kichik
   Izoh: Stride 2 natijasi stride 1 xaritasidan har ikkinchi qator va ustunni olish bilan bir xil.

16. [A, N3] Talaba correlate2d(img, K) ni mode ko'rsatmasdan chaqirdi va 8×8 tasvirdan 10×10 xarita oldi. Sabab nima?
   To'g'ri: D) Sukut bo'yicha rejim "full"
   Izoh: full rejim N + K − 1 = 10 beradi; same 8×8 qaytarardi.

17. [E, N4] NumPy da ReLU ni xarita x ga qaysi ifoda to'g'ri qo'llaydi?
   To'g'ri: C) np.maximum(x, 0)
   Izoh: np.max(x, 0) ikkinchi argumentni o'q deb oladi; abs manfiyni musbatga aylantiradi, nolga emas.

18. [Q, N4] Xarita x = [[3, −2], [−1, 5]]. np.maximum(x, 0) nimani qaytaradi?
   To'g'ri: D) [[3, 0], [0, 5]]
   Izoh: [3, 5] — np.max(x, 0); [[3, 2], [1, 5]] — np.abs.

19. [A, N4] Talaba fmap = np.max(correlate2d(img, K, mode="valid"), 0) yozdi va keyingi qadamda o'lcham xatosi oldi. Nega?
   To'g'ri: D) np.max ustun maksimumlarini olib, (6,) shaklli massiv qaytardi
   Izoh: np.max(x, 0) o'q bo'yicha maksimum; elementma-element ReLU uchun np.maximum kerak.

20. [T, N4] Konvolyutsiyadan keyin ReLU nima uchun qo'llanadi?
   To'g'ri: A) Naqsh topilmagan joylarni nolga tushiradi va nochiziqlilik qo'shadi
   Izoh: O'lchamni kichraytirish — pooling vazifasi.

21. [T, N5] Og'irliklarni bo'lishish (weight sharing) nimani bildiradi?
   To'g'ri: C) Bitta filtr tasvirning hamma joyida bir xil og'irliklar bilan ishlaydi
   Izoh: Shuning uchun parametrlar soni tasvir o'lchamiga bog'liq emas.

22. [Q, N5] 32×32 kulrang tasvirga 8 ta 5×5 filtrli konvolyutsiya qatlami qo'llandi. Qatlamda nechta parametr bor?
   To'g'ri: B) 208
   Izoh: 8 · (25 + 1). 200 — siljishsiz; tasvir o'lchami parametrlar soniga ta'sir qilmaydi.

23. [Q, N5] RGB tasvirga 3 ta 5×5 filtrli konvolyutsiya qatlami qo'llandi. Qatlamda nechta parametr bor?
   To'g'ri: A) 228
   Izoh: Har filtr 5·5·3 + 1 = 76, jami 228. 78 — kanallar hisobga olinmagan (3 · 26); 225 — siljishsiz.

24. [T, N5] Tasvirdagi chiziq bir piksel o'ngga siljisa, konvolyutsiya xaritasi bilan nima bo'ladi?
   To'g'ri: C) Javob ham bir piksel o'ngga siljiydi, qiymatlari saqlanadi
   Izoh: Bir xil filtr hamma joyda ishlaydi, shuning uchun javob naqsh bilan birga siljiydi.

25. [A, N5] O'qitilgan CNN ning birinchi qatlam filtrlari qirra detektorlariga o'xshab qoldi. Bu qanday tushuntiriladi?
   To'g'ri: B) Backpropagation qirra detektorlarini foydali deb o'rgangan
   Izoh: Filtrlar tasodifiy boshlanib, gradient bilan o'rganiladi; qirralar tasniflash uchun foydali naqsh.

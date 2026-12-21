# M21. LSTM va GRU — test banki kaliti (o'qituvchi uchun, public repoga qo'yilmaydi)

Savollar: 25. O'quv natijalari: N1 — LSTM hujayra holati va darvozalarining vazifasi; N2 — LSTM va GRU qadamini qo'lda hisoblash; N3 — unutish darvozasi va gradientning uzoq yo'li; N4 — RNN, GRU va LSTM parametrlari soni; N5 — masalaga mos arxitekturani tanlash.

Bloom darajasi: E — eslash, T — tushunish, Q — qo'llash, A — tahlil.

Bloom taqsimoti: {'E': 4, 'T': 9, 'Q': 7, 'A': 5}.

1. [E, N1] LSTM da oddiy RNN ga qo'shimcha ravishda qaysi holat vektori bor?
   To'g'ri: C) Hujayra holati c (cell state)
   Izoh: r — GRU dagi darvoza, holat emas.

2. [E, N1] LSTM da nechta darvoza bor?
   To'g'ri: C) Uchta: unutish, kirish va chiqish
   Izoh: Nomzod c̃ to'rtinchi chiziqli blok, lekin u darvoza emas (tanh, sigmoid emas). Ikki darvoza — GRU.

3. [T, N1] Nega LSTM darvozalarida sigmoid, nomzod xotirada esa tanh ishlatiladi?
   To'g'ri: C) Darvoza 0..1 ulushni, nomzod esa ishorasi bor axborotni ifodalaydi
   Izoh: Darvoza "qancha o'tkazish" ni bildiradi; nomzod xotirani oshirishi ham, kamaytirishi ham kerak.

4. [T, N1] LSTM da yangi so'z muhim emas, eski kontekst esa to'liq saqlanishi kerak. Darvozalar qanday bo'lishi kerak?
   To'g'ri: C) f ≈ 1, i ≈ 0
   Izoh: f eski xotirani saqlaydi, i yangisini yozadi.

5. [T, N1] LSTM da hₜ va cₜ qiymatlari oralig'i haqida qaysi gap to'g'ri?
   To'g'ri: C) hₜ har doim (−1, 1) ichida, cₜ esa bu oraliqdan chiqishi mumkin
   Izoh: hₜ = oₜ·tanh(cₜ), |oₜ| < 1. cₜ esa yig'indi, masalan 0.88·0.8 + 0.73·0.76 = 1.26.

6. [Q, N2] LSTM qadamida f = 0.5, i = 0.5, c̃ = 0.6, oldingi c = 0.4. Yangi c nechaga teng?
   To'g'ri: A) 0.5
   Izoh: c = 0.5·0.4 + 0.5·0.6 = 0.2 + 0.3. 0.3 — faqat yangi qism, 0.2 — faqat eski qism, 1.0 — darvozalarsiz yig'indi.

7. [Q, N2] LSTM qadamida cₜ = 0 va oₜ = 0.9 chiqdi. hₜ nechaga teng?
   To'g'ri: A) 0
   Izoh: hₜ = oₜ·tanh(cₜ) = 0.9·tanh(0) = 0. tanh(0.9) javobi formulani tanh(o·c) emas, tanh(o) deb o'qigan.

8. [Q, N2] LSTM da hₜ₋₁ = 0, xₜ = 1, unutish darvozasi f = σ(2x − 2). f qiymati nechaga teng?
   To'g'ri: D) 0.5
   Izoh: z = 2·1 − 2 = 0, σ(0) = 0.5. 0 javobi z ning o'zi, 0.88 — σ(2).

9. [Q, N2] GRU da hₜ = (1 − z)·hₜ₋₁ + z·h̃ₜ. z = 0.5, hₜ₋₁ = 0.4, h̃ₜ = 0.8 bo'lsa, hₜ nechaga teng?
   To'g'ri: B) 0.6
   Izoh: 0.5·0.4 + 0.5·0.8 = 0.6. 0.4 — z = 0, 0.8 — z = 1 holati, 1.2 — darvozasiz yig'indi.

10. [T, N2] GRU formulasi hₜ = (1 − z)·hₜ₋₁ + z·h̃ₜ. z = 0 bo'lganda nima bo'ladi?
   To'g'ri: A) Holat o'zgarmaydi, hₜ = hₜ₋₁
   Izoh: To'liq almashtirish z = 1 da, teng o'rtacha z = 0.5 da.

11. [E, N2] GRU dagi qayta o'rnatish darvozasi r nimani boshqaradi?
   To'g'ri: A) Nomzod holatni hisoblashda o'tmishning qancha qismi ishlatilishini
   Izoh: Ikkinchi distraktor — yangilash darvozasi z; birinchisi — LSTM ning chiqish darvozasi.

12. [T, N3] LSTM da cₜ dan cₜ₋₁ ga to'g'ridan-to'g'ri yo'lda gradient nimaga ko'payadi?
   To'g'ri: B) Unutish darvozasi qiymati fₜ ga
   Izoh: cₜ = fₜ·cₜ₋₁ + iₜ·c̃ₜ dan ∂cₜ/∂cₜ₋₁ = fₜ (asosiy yo'l). Birinchi distraktor — oddiy RNN ko'paytuvchisi.

13. [Q, N3] Unutish darvozasi 10 qadam davomida doim f = 0.9 bo'lib, yangi axborot yozilmadi. Dastlabki xotiraning qancha ulushi qoladi?
   To'g'ri: D) Taxminan 0.35
   Izoh: 0.9¹⁰ ≈ 0.349. 0.09 — 0.9 ni o'nga bo'lish, 0.90 — bir qadamlik ulush.

14. [T, N3] Nega LSTM unutish darvozasining biasi o'qitish boshida 1 ga teng qilib qo'yiladi?
   To'g'ri: D) Boshida f ≈ 0.73 bo'lib, xotira va gradient saqlanadi, o'qitish yengillashadi
   Izoh: σ(1) ≈ 0.73, tarmoq "eslab qolish" holatidan boshlaydi; bias keyin o'qitish bilan o'zgaradi.

15. [A, N3] LSTM tahlili shuni ko'rsatdi: unutish darvozasi barcha qadamlarda f ≈ 1. Model uzun matnda qaysi ishni yomon bajarishi kutiladi?
   To'g'ri: A) Mavzu o'zgarganda eski, endi keraksiz kontekstni tozalash
   Izoh: f ≈ 1 xotirani saqlaydi, lekin hech narsani o'chirmaydi; unutish ham foydali qobiliyat.

16. [A, N3] Bitta impuls 30 qadamdan keyin oddiy RNN da 3%, LSTM hujayra holatida 58% saqlandi. Bu farqning asosiy sababi qaysi?
   To'g'ri: A) LSTM da xotira qo'shish yo'li bo'ylab, faqat f ga ko'payib o'tadi
   Izoh: Parametrlar soni o'zi xotira bermaydi; nolli kirishda i·c̃ = 0, faqat f·c qoladi.

17. [E, N4] Kirish o'lchovi d, yashirin holat n bo'lsa, bitta chiziqli blok (bitta bias vektori bilan) nechta parametrga ega?
   To'g'ri: D) n·(d + n + 1)
   Izoh: n·d kirish og'irliklari, n·n rekurrent og'irliklar, n bias. n·(d + 1) da Wₕ unutilgan.

18. [Q, N4] GRU qatlamida d = 4, n = 8 (har blokda bitta bias vektori). Parametrlar soni nechta?
   To'g'ri: C) 312
   Izoh: Bitta blok 8·13 = 104, GRU da 3 blok. 416 — LSTM, 288 — biassiz hisob.

19. [Q, N4] LSTM qatlamida d = 6, n = 10 (har blokda bitta bias vektori). Parametrlar soni nechta?
   To'g'ri: D) 680
   Izoh: Bitta blok 10·17 = 170, LSTM da 4 blok. 510 — GRU, 640 — biassiz.

20. [T, N4] Bir xil d va n da GRU parametrlari LSTM parametrlarining qancha qismini tashkil qiladi?
   To'g'ri: D) 75%
   Izoh: GRU 3 blok, LSTM 4 blok: 3/4. 25% — farq, ulush emas.

21. [A, N4] Formulaga ko'ra LSTM qatlami (d = 1, n = 2) 32 ta parametrga ega bo'lishi kerak, PyTorch esa 40 deb ko'rsatdi. Sababi nima?
   To'g'ri: A) PyTorch har blokda ikkita bias vektorini saqlaydi
   Izoh: 4·2·(1 + 2 + 2) = 40: har blokda qo'shimcha 2 ta bias, jami 8 ta ortiqcha.

22. [T, N5] Nega ikki yo'nalishli (bidirectional) LSTM keyingi soatdagi elektr yuklamasini real vaqtda bashorat qilishga yaramaydi?
   To'g'ri: B) U ketma-ketlikni oxiridan ham o'qiydi, ya'ni hali kelmagan qiymatlarga muhtoj
   Izoh: Ikki yo'nalishli tarmoq butun ketma-ketlik oldindan ma'lum bo'lgan masalalar uchun: matnni tasniflash, teglash.

23. [A, N5] Sizda 2 000 ta qisqa jumladan iborat dataset bor. LSTM o'qitishda 0.98, tekshiruvda 0.71 aniqlik berdi. Birinchi navbatdagi qadam qaysi?
   To'g'ri: B) GRU yoki kichikroq yashirin o'lcham bilan sinab, tekshiruvda solishtirish
   Izoh: Katta farq — overfitting; parametrlarni kamaytirish kerak, oshirish emas. Tekshiruvni o'qitishga qo'shish bahoni buzadi.

24. [A, N5] Kunlik savdo qatori uchun jamoa darhol ikki qatlamli LSTM qurmoqchi. Eng to'g'ri birinchi qadam qaysi?
   To'g'ri: B) Naive bashorat va oyna bilan MLP tayanchlarini o'lchash
   Izoh: Murakkab model sodda tayanchdan aniq yaxshi bo'lsagina ma'noli; ikki yo'nalishli tarmoq bashoratga yaramaydi.

25. [T, N5] Juda uzun hujjatlar va katta korpusda Transformer odatda LSTM dan kuchliroq. Asosiy sabablardan biri qaysi?
   To'g'ri: B) Qadamlarni parallel hisoblaydi va uzoq so'zlarni to'g'ridan-to'g'ri bog'laydi
   Izoh: LSTM qadamlarni ketma-ket hisoblaydi va uzoq bog'liqlik baribir ko'p qadamdan o'tadi.

# M17. Teskari tarqalish (backpropagation) — test banki kaliti (o'qituvchi uchun, public repoga qo'yilmaydi)

Savollar: 25. O'quv natijalari: N1 — gradient tushish va o'rganish tezligi; N2 — zanjir qoidasi bilan gradientni qo'lda hisoblash; N3 — analitik gradientni sonli hosila bilan tekshirish; N4 — oldinga va orqaga o'tishni matritsa ko'rinishida yozish; N5 — mini-batch, davr va yo'qolayotgan gradient bo'yicha tashxis.

Bloom darajasi: E — eslash, T — tushunish, Q — qo'llash, A — tahlil.

Bloom taqsimoti: {'E': 4, 'Q': 8, 'T': 8, 'A': 5}.

1. [E, N1] Gradient tushishda og'irlik qaysi qoida bilan yangilanadi?
   To'g'ri: C) w ← w − η · ∂L/∂w
   Izoh: Gradientga teskari tomonga qadam; plyus ishorasi yo'qotishni oshiradi.

2. [Q, N1] f(w) = (w − 3)², w = 0, η = 0.1. Bitta gradient tushish qadamidan keyin w nechaga teng?
   To'g'ri: A) 0.6
   Izoh: Gradient −6, w = 0 − 0.1 · (−6). −0.6 — ishora xatosi; 0.3 — hosiladagi 2 unutilgan.

3. [T, N1] f(w) = (w − 3)² uchun η = 0.9 tanlandi. 25 qadamda w qanday harakat qiladi?
   To'g'ri: D) Minimumdan sakrab o'tib, tebranib unga yaqinlashadi
   Izoh: Masofa har qadamda 1 − 2η = −0.8 ga ko'payadi: ishora almashadi, moduli kamayadi.

4. [A, N1] loss_curve_ birinchi 200 davrda deyarli to'g'ri chiziq bo'ylab juda sekin tushmoqda, sakrashlar yo'q. Birinchi navbatda nima qilish ma'qul?
   To'g'ri: A) O'rganish tezligini oshirib ko'rish
   Izoh: Sekin, bir tekis tushish kichik η belgisi; sakrash esa katta η belgisi.

5. [T, N1] Backpropagation va optimizator vazifalari qanday taqsimlangan?
   To'g'ri: A) Backpropagation gradientni hisoblaydi, optimizator og'irlikni yangilaydi
   Izoh: Gradient — backprop natijasi; uni ishlatib qadam tashlash — SGD yoki Adam ishi.

6. [E, N2] Zanjir w → z → a → L uchun zanjir qoidasi qaysi?
   To'g'ri: B) ∂L/∂w = ∂L/∂a · ∂a/∂z · ∂z/∂w
   Izoh: Mahalliy hosilalar ko'paytiriladi, qo'shilmaydi; ikkinchi distraktorda zanjir tartibi buzilgan.

7. [E, N2] Sigmoid hosilasini chiqish a = σ(z) orqali qanday yozish mumkin?
   To'g'ri: A) a · (1 − a)
   Izoh: 1 − a² — tanh hosilasi.

8. [Q, N2] Sigmoidli neyronda a = 0.8, y = 1, x = 0.5, yo'qotish L = (a − y)². ∂L/∂w nechaga teng?
   To'g'ri: D) −0.032
   Izoh: 2 · (−0.2) · 0.16 · 0.5. −0.064 — x unutilgan; −0.2 — sigmoid hosilasi unutilgan; 0.032 — ishora xatosi.

9. [Q, N2] Sigmoidli neyronda a = 0.5, y = 1, x = 2, L = (a − y)². ∂L/∂b nechaga teng?
   To'g'ri: C) −0.25
   Izoh: ∂z/∂b = 1: 2 · (−0.5) · 0.25 · 1. −0.5 — x bilan ko'paytirilgan (bu ∂L/∂w); −1.0 — sigmoid hosilasi unutilgan.

10. [Q, N2] Tarmoq x → h = tanh(w₁x) → ŷ = w₂h, L = ½(ŷ − y)². ŷ − y = −0.1, h = 0.5. ∂L/∂w₂ nechaga teng?
   To'g'ri: D) −0.05
   Izoh: ∂L/∂w₂ = (ŷ − y) · h. −0.075 — tanh hosilasi (1 − h²) ham qo'shilgan, u w₂ gradientida yo'q.

11. [T, N2] ∂L/∂w₁ = (ŷ − y) · w₂ · (1 − h²) · x formulasida w₂ nega qatnashadi?
   To'g'ri: D) Xato yashirin neyronga w₂ orqali qaytadi
   Izoh: ŷ = w₂h, shuning uchun ∂ŷ/∂h = w₂: yashirin neyronning chiqishga ta'siri w₂ ga bog'liq.

12. [A, N2] Talaba ikki qatlamli tarmoqda avval w₂ ni yangiladi, so'ng ∂L/∂w₁ ni yangi w₂ bilan hisobladi. Bu qanday xato?
   To'g'ri: C) w₁ gradienti eski og'irliklarga mos emas
   Izoh: Barcha gradientlar bitta oldinga o'tishdagi qiymatlar bilan hisoblanadi, keyin birdaniga yangilanadi.

13. [E, N3] w bo'yicha markaziy sonli hosila qanday hisoblanadi?
   To'g'ri: B) (L(w + ε) − L(w − ε)) / (2ε)
   Izoh: Bir tomonlama ayirmada maxraj ε bo'ladi; ayirma ε ga bo'linmasa hosila chiqmaydi.

14. [T, N3] Sonli hosila nega o'qitishda emas, faqat gradientni tekshirishda ishlatiladi?
   To'g'ri: C) Har og'irlik uchun alohida oldinga o'tish kerak, bu juda sekin
   Izoh: Millionlab og'irlikda millionlab oldinga o'tish kerak; backprop esa bitta orqaga o'tishda hammasini beradi.

15. [A, N3] Analitik gradient 0.42, sonli hosila −0.42 chiqdi. Eng ehtimolli sabab qaysi?
   To'g'ri: A) Analitik formulada ishora xatosi bor
   Izoh: Modul bir xil, ishora teskari — odatda (a − y) o'rniga (y − a) yozilgan. η gradientga ta'sir qilmaydi.

16. [Q, N4] X shakli (4, 2), W1 shakli (2, 3). Orqaga o'tishda d_W1 = X.T @ d_z1 qanday shaklda bo'ladi?
   To'g'ri: B) (2, 3)
   Izoh: Gradient o'z og'irligi bilan bir xil shaklda; (4, 3) — d_z1 ning shakli.

17. [Q, N4] Yashirin qatlam h shakli (4, 3), chiqish gradienti d_z2 shakli (4, 1). W2 gradienti qaysi ifoda bilan hisoblanadi?
   To'g'ri: A) h.T @ d_z2
   Izoh: (3, 4) @ (4, 1) = (3, 1), W2 shakli. h @ d_z2.T (4, 4) beradi.

18. [T, N4] Sigmoid chiqish va log-loss birga ishlatilganda chiqish neyronining chiziqli qismi bo'yicha gradient nimaga teng?
   To'g'ri: C) p − y
   Izoh: Sigmoid hosilasi log-loss hosilasidagi maxraj bilan qisqaradi; birinchi distraktor MSE va sigmoid juftligidan.

19. [T, N4] Siljish gradienti d_b1 nega d_z1.sum(axis=0) bilan hisoblanadi?
   To'g'ri: B) Siljish har bir misolga qo'shilgan, hissalar yig'iladi
   Izoh: axis=0 misollar bo'yicha yig'adi; natija shakli (3,) — b1 bilan bir xil.

20. [T, N4] Orqaga o'tishda oldinga o'tishdagi h va z qiymatlari nega saqlanadi?
   To'g'ri: B) Mahalliy hosilalar shu qiymatlarga bog'liq
   Izoh: Masalan, tanh hosilasi 1 − h², sigmoidniki a(1 − a).

21. [Q, N5] 60000 misolli datasetda batch o'lchami 128 bilan 5 davr o'qitildi. Nechta og'irlik yangilanishi bo'ldi?
   To'g'ri: D) 2345
   Izoh: Bir davrda 468 ta to'liq batch va bitta qoldiq: 469 · 5. 2340 — qoldiq batch unutilgan; 300000 — misollar soni · davrlar.

22. [T, N5] Bir xil 20 davrda mini-batch (32) to'liq batch'dan nega yaqinroq natijaga keldi?
   To'g'ri: C) Bir davrda ancha ko'p yangilanish bajarildi
   Izoh: 1000 misolda: to'liq batch — 20, mini-batch — 640 yangilanish. Mini-batch gradienti shovqinliroq, aniqroq emas.

23. [Q, N5] Sigmoid hosilasining eng katta qiymati 0.25. 5 qatlamda bu ko'paytuvchilar ko'paytmasi eng ko'pi bilan nechaga teng?
   To'g'ri: D) ≈ 0.00098
   Izoh: 0.25⁵ = 0.000977. 1.25 — ko'paytirish o'rniga qo'shilgan; 0.0156 — faqat uchta ko'paytuvchi olingan; 0.25 — bitta qatlam.

24. [A, N5] 20 qatlamli sigmoidli tarmoqda oxirgi qatlamlar o'rganmoqda, birinchi qatlamlar og'irliklari deyarli o'zgarmayapti. Eng to'g'ri chora qaysi?
   To'g'ri: B) Yashirin qatlamlarda ReLU ga o'tish
   Izoh: Bu yo'qolayotgan gradient; η ni kamaytirish uni yanada sekinlashtiradi.

25. [A, N5] O'qitish davomida yo'qotish birdan nan ga aylandi, undan oldin og'irliklar juda kattalashgan. Eng to'g'ri tashxis qaysi?
   To'g'ri: A) Portlayotgan gradient
   Izoh: Gradient ko'paytuvchilari 1 dan katta bo'lsa, qadamlar ulkanlashadi; chora — η ni kamaytirish, gradient kesish.

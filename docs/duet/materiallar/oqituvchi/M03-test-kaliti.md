# M03. Vizualizatsiya va EDA — test banki kaliti (o'qituvchi uchun, public repoga qo'yilmaydi)

Savollar: 25. O'quv natijalari: N1 — describe va value_counts natijasidan xulosa chiqarish; N2 — groupby bilan guruhlar bo'yicha statistika; N3 — fig, ax uslubida gistogramma, nuqtali va quti diagrammasi; N4 — Pirson korrelyatsiyasi va eng kuchli bog'liqlikni topish; N5 — korrelyatsiya va sabab, nochiziqli bog'liqlik.

Bloom darajasi: E — eslash, T — tushunish, Q — qo'llash, A — tahlil.

Bloom taqsimoti: {'E': 4, 'T': 8, 'A': 6, 'Q': 7}.

1. [E, N1] df.describe() natijasidagi '50%' satri nimani bildiradi?
   To'g'ri: D) Ustun medianasini
   Izoh: 50% — qiymatlarning yarmi undan kichik bo'lgan son, ya'ni median.

2. [T, N1] describe() da bir ustun uchun mean = 46.2, 50% = 31.0. Taqsimot haqida qaysi xulosa to'g'ri?
   To'g'ri: B) O'ng tomonda katta qiymatlar dumi bor
   Izoh: Katta qiymatlar o'rtachani yuqoriga tortadi; medianadan kattalar aynan yarmi, demak 46.2 dan kattalar yarmidan kam.

3. [T, N1] describe() natijasidagi std qiymati pandas'da qaysi formula bilan hisoblanadi?
   To'g'ri: C) ddof=1, ya'ni (n − 1) ga bo'lib
   Izoh: 2-mavzudagi kabi pandas sukut bo'yicha ddof=1 ishlatadi.

4. [A, N1] value_counts() natijasi: sog'lom — 950, kasal — 50. Bu ma'lumot bilan ishlashda nimaga e'tibor berish kerak?
   To'g'ri: C) Sinflar nomutanosib, metrikani tanlashda ehtiyot bo'lish kerak
   Izoh: Kichik sinf ko'pincha eng muhim sinf bo'ladi; uni o'chirish masalaning mazmunini yo'qotadi.

5. [Q, N1] describe() natijasida 'yosh' ustunining min = −3. Birinchi navbatda nima qilish kerak?
   To'g'ri: D) Bu qiymat qayerdan kelganini tekshirish
   Izoh: Mantiqsiz qiymat kiritish xatosi bo'lishi mumkin; masshtablash uni tuzatmaydi.

6. [E, N2] groupby ning ishlash tartibi qaysi?
   To'g'ri: B) Guruhlarga ajratish, har guruhga amal qo'llash, natijalarni birlashtirish
   Izoh: Bu split-apply-combine deb ataladi.

7. [Q, N2] g = ['A', 'B', 'A', 'B', 'A'], v = [4, 10, 8, 20, 6]. df.groupby('g')['v'].mean() natijasi qanday?
   To'g'ri: D) A — 6.0, B — 15.0
   Izoh: A: (4 + 8 + 6) / 3 = 6; B: (10 + 20) / 2 = 15. 18 va 30 — yig'indilar, 9.6 — umumiy o'rtacha.

8. [T, N2] df.groupby('tur')['narx'].mean() natijasi qanday obyekt?
   To'g'ri: A) Indeksi tur nomlari bo'lgan Series
   Izoh: Guruh nomlari indeksga aylanadi.

9. [Q, N2] o = df.groupby('filial')['tushum'].mean(). Eng yuqori o'rtacha tushumli filial nomini qaysi ifoda beradi?
   To'g'ri: A) o.idxmax()
   Izoh: max() qiymatni qaytaradi; o.index[0] alifbo bo'yicha birinchisi; o'sish bo'yicha saralashda birinchi eng kichigi.

10. [A, N2] Viloyatlar bo'yicha o'rtacha daromadda bitta viloyat birinchi o'rinda chiqdi, lekin unda atigi 2 ta kuzatuv bor. Qanday yo'l tutish to'g'ri?
   To'g'ri: A) Guruh hajmini count bilan ko'rsatib, xulosani ehtiyotkor qilish
   Izoh: Ikki kuzatuvga asoslangan o'rtacha tasodifga juda bog'liq; yig'indi esa kichik guruhni boshqa tomonga buzadi.

11. [E, N3] fig, ax = plt.subplots() da ax nimani bildiradi?
   To'g'ri: A) O'qlari bilan bitta grafik maydonini
   Izoh: fig — butun rasm, ax — undagi bitta grafik.

12. [Q, N3] fig, ax = plt.subplots() dan keyin gistogramma o'qlariga nom qo'yishning to'g'ri usuli qaysi?
   To'g'ri: B) ax.set_xlabel(...) va ax.set_ylabel(...)
   Izoh: Axes obyektida metodlar set_ bilan boshlanadi; plt.xlabel funksiya uslubida ishlaydi.

13. [T, N3] Gistogrammada bins juda kichik (masalan, 3) qilib olinsa nima bo'ladi?
   To'g'ri: B) Taqsimotning muhim tafsilotlari, masalan ikkinchi cho'qqi, yashirinadi
   Izoh: Shovqinli grafik — juda ko'p bins belgisi.

14. [A, N3] Kafega tashriflar gistogrammasida 13 va 19 soat atrofida ikki cho'qqi bor, o'rtacha vaqt esa 15.4. Qaysi xulosa to'g'ri?
   To'g'ri: D) O'rtacha odatiy vaqtni bildirmaydi, mijozlar ikki guruhga bo'lingan
   Izoh: Ikki cho'qqili taqsimotda o'rtacha vodiyga tushishi mumkin.

15. [T, N3] Quti diagrammasida qutining pastki va yuqori chetlari nimani ko'rsatadi?
   To'g'ri: C) Q1 va Q3 kvartillarni
   Izoh: 1.5·IQR chegaralari mo'ylovlar uchun ishlatiladi, quti esa Q1–Q3.

16. [Q, N3] fig, axes = plt.subplots(2, 3) dan keyin nechta grafik maydoni yaratiladi va axes qanday shaklda?
   To'g'ri: B) 6 ta, axes shakli (2, 3)
   Izoh: Birinchi son qatorlar, ikkinchisi ustunlar soni.

17. [E, N4] Pirson korrelyatsiyasi r = −0.9 nimani bildiradi?
   To'g'ri: A) Kuchli chiziqli bog'liqlik, biri oshsa ikkinchisi kamayadi
   Izoh: Kuch |r| bilan, yo'nalish ishora bilan aniqlanadi.

18. [Q, N4] Nuqtalar (1, 2), (2, 1), (3, 3). Pirson r qancha?
   To'g'ri: A) 0.5
   Izoh: x̄ = ȳ = 2; ko'paytmalar yig'indisi 1; kvadratlar yig'indilari 2 va 2; r = 1 / √4 = 0.5.

19. [Q, N4] y bilan korrelyatsiyalar a = 0.41, b = −0.83, c = 0.67. Mutlaq qiymat bo'yicha eng kuchli bog'langan ustun qaysi?
   To'g'ri: A) b
   Izoh: |−0.83| eng katta. y ning o'zi bilan r = 1, lekin u 'boshqa' ustun emas.

20. [A, N4] Talaba s = df.corr()['y'] dan keyin s.abs().idxmax() ni hisobladi va har doim 'y' javobini oldi. Sababi nima?
   To'g'ri: D) Ustunning o'zi bilan r = 1 olib tashlanmagan
   Izoh: s.drop('y') qilish kerak edi.

21. [T, N4] Nega korrelyatsiya jadvalini hisoblashdan oldin matnli ustunlarni chiqarib tashlash kerak?
   To'g'ri: C) Pirson r faqat sonli qiymatlar uchun aniqlangan
   Izoh: Yangi pandas versiyalari matnli ustunli jadvalga corr() qo'llansa xato beradi.

22. [T, N5] Muzqaymoq savdosi va suvga cho'kish hodisalari orasida r = 0.82. Bunga eng to'g'ri izoh qaysi?
   To'g'ri: C) Ikkalasini ham issiq havo oshiradi
   Izoh: Chalkashtiruvchi omil — harorat; harorat qotirilganda r 0.09 ga tushdi.

23. [T, N5] x = −3 dan 3 gacha, y = x². Pirson r nimaga yaqin bo'ladi?
   To'g'ri: C) 0 ga
   Izoh: Pirson r faqat chiziqli bog'liqlikni o'lchaydi; parabolaning ikki yarmi bir-birini muvozanatlaydi.

24. [A, N5] Ikki belgi orasida r = 0.02. 'Bu belgilar bog'liq emas' deyishdan oldin nima qilish kerak?
   To'g'ri: D) Nuqtali diagrammada nochiziqli bog'liqlik bor-yo'qligini ko'rish
   Izoh: Standartlashtirish r ni o'zgartirmaydi: r shkalaga bog'liq emas.

25. [A, N5] Harorat 30–33 °C bo'lgan kunlar alohida olinganda muzqaymoq va cho'kish orasidagi r 0.82 dan 0.09 ga tushdi. Bu nimani ko'rsatadi?
   To'g'ri: B) Bog'liqlikni asosan harorat yaratgan
   Izoh: Uchinchi omil qotirilganda bog'liqlik deyarli yo'qolsa, u shu omil orqali bo'lgan.

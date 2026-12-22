# MLab: ma'ruza va test standarti hamda AI uchun prompt

Bu hujjat M01, M05 va M06 namunalari asosida yozilgan. Qolgan mavzular shu standart bo'yicha tayyorlanadi: Claude ham, Gemini ham bir xil natija berishi uchun prompt ham shu yerda.

## 1. Ma'ruza tuzilmasi (lecture.md)

Har ma'ruza 9–10 qadamdan iborat (`## ` bilan boshlanadi), birinchi qatori `# Mavzu nomi`.

1. **Bu mavzuda nimani o'rganamiz.** Hayotiy misol bilan motivatsiya (2–4 gap). 4–5 ta o'quv natijasi, har biri Bloom fe'li bilan ("tushuntirasiz", "hisoblaysiz", "tanlaysiz", "asoslaysiz"). "Oldingi bilim" qatori (qaysi mavzular). "Shu mavzuga bog'langan amaliy topshiriq" qatori (lab kodi va nomi) yoki "Bu mavzuga alohida topshiriq yo'q, u Axx ga tayyorlaydi".
2–8. **Asosiy qadamlar.** Har birida: tushuncha → sezgi (oddiy misol) → kamida bitta mavzuda qo'lda hisoblangan misol → kod (`python try`) → "Kod izohi" → "Kutilayotgan natija" (aniq sonlar bilan) → kerak bo'lsa "Ko'p uchraydigan xatolar". Kod oldidan "Ishga tushirishdan oldin taxmin qiling: ..." savoli (bashorat qilish o'rganishni kuchaytiradi).
9. **Amaliy topshiriqqa ko'prik.** Lab qismlari ro'yxati: har qism qaysi qadamga tayanadi va nimani tekshiradi. "Boshlashdan oldin o'zingizni tekshiring" — 3–4 savol. Yechim kodi **yozilmaydi**.
10. **Xulosa va o'z-o'zini tekshirish.** 5–6 asosiy fikr, 3 ta ochiq savol, "Keyingi mavzu" bilan bog'lovchi gap, manbalar (kitob nomi, nashr, bob yoki bo'lim).

Har qadamda ko'pi bilan bitta `quiz` bloki (formativ, baholanmaydi), jami 4–6 ta. Har biri tushunishni tekshiradi (ta'rifni emas) va `explain` maydoni noto'g'ri javoblar nega noto'g'ri ekanini ham aytadi.

## 2. Platformaning texnik cheklovlari (buzilsa import xato beradi yoki noto'g'ri ko'rinadi)

- `## ` dan oldin `#` sarlavhadan boshqa matn bo'lmaydi. Bir qadamda bittadan ortiq `quiz` bo'lmaydi.
- Markdown renderer **jadval va LaTeX ni qo'llab-quvvatlamaydi**. Formulalar oddiy matn va Unicode bilan: `MSE = (1/n) · Σ (yᵢ − ŷᵢ)²`. Jadval o'rniga raqamlangan ro'yxat.
- `quiz` va `visual` bloklari YAML: matnda `: ` (ikki nuqta va bo'shliq) bo'lsa yoki qiymat `"` bilan boshlansa, YAML buziladi. Bunday joyda vergul ishlating yoki gapni qayta tuzing.
- Vidjetlar faqat: `line-fit`, `knn`, `kmeans-steps`, `pca-project`, `tree-depth`, `neuron`, `gradient-descent`, `poly-fit`, `decision-boundary`. Vidjet mavzuga mos kelmasa, qo'yilmaydi (M15 dagi `tree-depth` kabi zo'rlab qo'yilgan vidjet chalg'itadi).
- Glossariy havolasi `[[ko'rinadigan matn|slug]]`, `slug` faqat `content/glossary.yaml` dagilar.
- Apostrof repodagidek oddiy `'` (glossariy mosligi uchun). Butun repo `o‘`, `g‘`, `ʼ` ga o'tkazilsa, bu alohida bitta o'zgarish bilan qilinadi.
- Kod faqat sandbox'dagi paketlar bilan: numpy, pandas, scikit-learn, scipy, matplotlib. Seaborn serverda yo'q.
- Har bir "Kutilayotgan natija" kodni haqiqatan ishga tushirib olingan sonlar bilan yoziladi. Taxminiy so'zlar ("~0.95+", "sezilarli pasayadi") faqat son bilan birga.

## 3. Yechimlarni himoya qilish

- Ma'ruza kodi lab topshirig'ini to'liq yechib bermasligi kerak: boshqa dataset yoki ustun, sun'iy ma'lumot (`make_regression`, `make_classification`) yoki boshqa model bilan ko'rsatiladi.
- Test kalitlari (`ANSWER:` qatorlari) va o'qituvchi kalitlari public repoga qo'yilmaydi. Hozir `quiz.aiken` va variantlardagi `questions` javoblari GitHub'da ochiq: repo yopilmaguncha yoki kontent alohida yopiq joyga ko'chirilmaguncha yangi banklarni repoga qo'shmaslik tavsiya etiladi.

## 4. Test banki standarti (quiz.aiken)

- Har mavzuga 24–25 savol (platforma har urinishda 10 tasini tasodifiy oladi, 3 urinishda takror kam bo'ladi).
- Har savolda aynan 4 variant. To'g'ri javob o'rni A, B, C, D bo'yicha teng taqsimlanadi.
- To'g'ri javob eng uzun variant bo'lgan savollar 30% dan oshmaydi (hozirgi bankda 74%, namunalarda 20%).
- Bloom taqsimoti taxminan: eslash 15%, tushunish 35%, qo'llash (hisoblash, kod natijasini aytish, to'g'ri kodni tanlash) 30%, tahlil (vaziyatga tashxis qo'yish, xulosa chiqarish) 20%.
- Distraktorlar talabalarning haqiqiy xatolaridan olinadi: chalkashtiriladigan formula, teskari ta'rif, yarim to'g'ri fikr. "Accuracy manfiy bo'lishi mumkin" kabi bir qarashda tashlab yuboriladigan variantlar yozilmaydi.
- "Hammasi to'g'ri", "Hech biri" variantlari va inkor ("qaysi biri NOTO'G'RI") ishlatilmaydi.
- Hisoblash savollaridagi sonlar kod bilan tekshiriladi. Kalit fayl har savol uchun Bloom darajasi, o'quv natijasi va izohni saqlaydi (o'qituvchi uchun).

## 5. Tekshiruv ro'yxati (topshirishdan oldin)

1. Ma'ruzadagi barcha `python try` bloklari xatosiz ishladi va natijalar "Kutilayotgan natija" bilan mos.
2. Ma'ruza mavzular tartibida o'zidan keyin o'rgatiladigan tushunchaga tayanmaydi (masalan, CV mavzusidan oldin `cross_val_score` ishlatilmaydi).
3. Bog'langan labdagi har bir funksiya yoki tushuncha shu ma'ruzada yoki undan oldingilarda o'rgatilgan.
4. Testda kalitlar muvozanati va uzunlik ishorasi talabga javob beradi.
5. Matn ovoz chiqarib o'qilganda tabiiy eshitiladi: shablon iboralar, takror va "inglizchadan tarjima" ohangi yo'q.

## 6. AI uchun prompt (Claude va Gemini uchun bir xil)

Quyidagi promptni `{...}` joylarini to'ldirib yuboring. Unga hozirgi `lecture.md`, `quiz.aiken`, bog'langan labning `assignment.yaml` faylini (variantlar va yashirin testlarsiz) hamda shu hujjatning 1–5-bo'limlarini ilova qiling.

```text
Sen Machine Learning fanini o'zbek tilida o'qitadigan tajribali o'qituvchi va metodistsan. MLab platformasi uchun {KOD} "{MAVZU}" ma'ruzasini va test bankini qayta yozasan.

Kontekst:
- Kurs tartibi: {TARTIB, masalan: M01, M02, M03, M04, M05, M07, M11, M08, M06, M09, ...}. Bu mavzu {N}-o'rinda. Undan oldingi mavzular: {RO'YXAT}. Keyingi mavzu: {KEYINGI}.
- Bog'langan amaliy topshiriq: {LAB KODI va NOMI}; uning sharti ilova qilingan.
- Ilova qilingan "standart" hujjatining 1–5-bo'limlari majburiy talablar.

Vazifa:
1. Hozirgi ma'ruzani o'qib, uning kuchli joylarini saqla, xatolarini tuzat. Avval qisqa ro'yxat ber: nimani saqlaysan, nimani o'zgartirasan va nega.
2. Ma'ruzani standartning 1-bo'limidagi tuzilmada yoz (9–10 qadam). Faqat oldingi mavzularda o'rgatilgan tushunchalarga tayan; yangi tushunchani birinchi marta ishlatganda tushuntir.
3. Kamida bitta qo'lda hisoblangan misol ber. Har bir kod blokidan keyin "Kutilayotgan natija" ga aniq sonlarni yoz va qaysi sonlarni kodni ishga tushirib tekshirish kerakligini alohida belgilab qo'y (men tekshiraman).
4. "Amaliy topshiriqqa ko'prik" qadamida lab qismlarini ma'ruza qadamlariga bog'la, lekin yechim kodini yozma. Ma'ruzadagi kod lab variantlaridagi dataset va ustunlarni aynan takrorlamasin.
5. 24 ta test savoli yoz (Aiken formatida, har birida 4 variant), standartning 4-bo'limiga rioya qil. Har savol ostida alohida ro'yxatda: Bloom darajasi (E, T, Q, A), o'quv natijasi raqami va noto'g'ri variantlar qaysi xatodan kelib chiqqanini yoz.
6. Manbalar ro'yxatida faqat haqiqatan mavjud va tekshirsa bo'ladigan manbalarni ber: kitob muallifi, nomi, nashri, bob yoki bo'lim. Ishonching komil bo'lmasa, manbani yozma.

Til va uslub:
- Adabiy o'zbek tili, lotin yozuvi, apostrof oddiy ' belgisi. Atamalar birinchi marta qavs ichida inglizcha bilan beriladi.
- Gaplar qisqa va aniq, talabaga "siz" deb murojaat. Shablon iboralar ("Shuni ta'kidlash joizki", "Xulosa qilib aytganda"), bir xil gap boshlanishlari va ortiqcha sifatlardan qoch.
- Matn tajribali o'qituvchi auditoriyada tushuntirayotgandek o'qilsin.

Natija formati: avval o'zgarishlar ro'yxati, so'ng to'liq lecture.md bitta kod blokida, so'ng quiz.aiken bitta kod blokida, so'ng savollar kaliti.
```

### Ikkinchi AI bilan tekshirish uchun prompt

Bir model yozganini ikkinchisi tekshirsa sifat ancha oshadi (masalan, Gemini yozadi, Claude tekshiradi yoki aksincha).

```text
Sen tajribali ML o'qituvchisi va qat'iy taqrizchisan. Ilova qilingan {KOD} ma'ruzasi va test bankini standart hujjati bo'yicha tekshir.

Quyidagilarni alohida-alohida, qator raqami yoki savol raqami bilan yoz:
1. Ilmiy xatolar va noaniqliklar (formula, ta'rif, kod natijasi haqidagi da'vo).
2. Oldingi mavzularda o'rgatilmagan, lekin ishlatilgan tushunchalar.
3. Platforma cheklovlarining buzilishi (jadval, LaTeX, YAML, vidjet, glossariy).
4. Lab yechimini ochib qo'yadigan joylar.
5. Test savollari: bir nechta to'g'ri javobi bor yoki to'g'ri javobi yo'q savollar, uzunlik yoki grammatik ishora beradigan variantlar, osongina tashlab yuboriladigan distraktorlar, Bloom taqsimoti.
6. Til: imlo xatolari, tarjima ohangi, takrorlanuvchi shablon iboralar.

Har topilmaga aniq tuzatish taklif qil. Topilma bo'lmasa, "topilmadi" deb yoz, umumiy maqtov yozma.
```

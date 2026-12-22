# ML asoslari

## Bu mavzuda nimani o'rganamiz

Bank kredit so'ragan mijozga "ha" yoki "yo'q" deyishdan oldin minglab avvalgi mijozlarning tarixiga qaraydi. Onlayn do'kon sizga keyingi mahsulotni tavsiya qilganda o'xshash xaridorlarning tanlovidan foydalanadi. Ikkala holda ham qaror qo'lda yozilgan qoidadan emas, **ma'lumotdan** chiqadi. Bu fanning butun mazmuni shu: kompyuter tajribadan qanday o'rganadi va biz bu o'rganishga qanday ishonch hosil qilamiz.

Mavzu oxirida siz quyidagilarni bajara olasiz:

1. An'anaviy dasturlash va mashinali o'qitishning farqini misol bilan **tushuntirasiz**.
2. Berilgan masalani nazoratli (regressiya yoki tasniflash), nazoratsiz yoki mustahkamlovchi o'qitishga **ajratasiz**.
3. Jadvaldagi obyekt, belgi (`X`) va nishon (`y`) ni **ko'rsatasiz**.
4. `pandas` da ustunning o'rtachasi va medianasini **hisoblaysiz**, shart bo'yicha qatorlarni **filtrlaysiz**.
5. Tayanch model va o'rtacha kvadrat xato (MSE) yordamida model sifatini **baholaysiz** hamda nega test to'plami alohida turishini **asoslaysiz**.

**Oldingi bilim:** Python asoslari (ro'yxat, `for`, funksiya), maktab matematikasidagi o'rtacha qiymat va to'g'ri chiziq tenglamasi.

**Shu mavzuga bog'langan amaliy topshiriq:** A01 "Pandas va NumPy: yuklash va tozalash". 5-qadamdagi `pandas` amallari aynan shu topshiriq uchun tayyorgarlik.

## An'anaviy dasturlash va mashinali o'qitish

An'anaviy dasturda muhandis qoidani o'zi yozadi: *qoidalar + ma'lumot → javob*. Haroratni Selsiydan Farengeytga o'tkazish uchun formula ma'lum, shuning uchun bitta qator kod yetarli. Endi "bu xat spammi?" degan savolni olaylik. Spam yozuvchilar har hafta yangi so'z va hiyla o'ylab topadi, shuning uchun hamma holatni `if/else` bilan yozib chiqish mumkin emas.

[[Mashinali o'qitish|machine-learning]] (Machine Learning, ML) sxemani teskari aylantiradi: *ma'lumot + javoblar → qoidalar*. Biz tizimga minglab "spam" va "spam emas" deb belgilangan xatlarni beramiz, algoritm esa ularni ajratadigan qonuniyatni o'zi topadi. Topilgan qonuniyat [[model]] deyiladi. Spamning yangi turi paydo bo'lsa, dasturni qayta yozmaymiz, modelni yangi misollar bilan qayta o'qitamiz.

Tom Mitchellning mashhur ta'rifi buni aniq qilib beradi: agar dastur **T** vazifasidagi ishi **P** o'lchovi bo'yicha **E** tajribadan keyin yaxshilansa, u o'rganmoqda deyiladi. Spam filtri uchun T — xatni ajratish, P — to'g'ri ajratilgan xatlar ulushi, E — belgilangan xatlar arxivi. Shu uchtasini aniq ayta olmasangiz, masala hali ML uchun to'liq qo'yilmagan.

```quiz
question: Qaysi masalani hal qilishda mashinali o'qitish an'anaviy dasturlashdan foydaliroq?
options:
  - Kvadrat tenglama ildizlarini topish
  - Bank o'tkazmasining firibgarlik ekanini aniqlash
  - Kilometrni milga o'tkazish
  - Ro'yxatni alifbo bo'yicha saralash
answer: B
explain: Firibgarlik belgilari oldindan ma'lum emas va doim o'zgaradi, ularni misollardan o'rganish kerak. Qolgan uchta masalaning aniq algoritmi yoki formulasi bor.
```

## O'qitish turlari

Masalaning turi ma'lumotda to'g'ri javob bor-yo'qligiga qarab aniqlanadi.

- [[Nazoratli o'qitish|supervised-learning]] (supervised learning): har misolning to'g'ri javobi ma'lum. Javob son bo'lsa (uy narxi, ertangi harorat) — [[regressiya|regression]], toifa bo'lsa (spam yoki yo'q, kasal yoki sog') — [[tasniflash|classification]].
- [[Nazoratsiz o'qitish|unsupervised-learning]] (unsupervised learning): javoblar yo'q, algoritm ma'lumotning ichki tuzilishini qidiradi. Masalan, xaridorlarni xatti-harakatiga ko'ra guruhlash ([[klasterlash|clustering]]) yoki ko'p ustunli jadvalni ixchamlashtirish.
- **Mustahkamlovchi o'qitish** (reinforcement learning): agent muhitda harakat qiladi va har qadami uchun mukofot yoki jarima oladi. O'yin o'ynaydigan dasturlar va robotlarni boshqarish shu yo'l bilan o'rgatiladi.

Turni aniqlashda eng ko'p uchraydigan xato — javobning **ko'rinishiga** qarash. "Mijoz keyingi oyda necha marta xarid qiladi?" degan savolda javob butun son, lekin u tartibli miqdor, shuning uchun bu regressiya. "Mijoz ketadimi yoki qoladimi?" degan savolda esa javob ikki toifadan biri, bu tasniflash. Bu kursning birinchi yarmi nazoratli o'qitishga, ikkinchi yarmining bir qismi nazoratsiz o'qitishga bag'ishlangan.

```quiz
question: Telekom kompaniyasi har bir abonent keyingi oyda xizmatdan voz kechadimi yoki yo'qmi, shuni bilmoqchi. O'tgan yillar tarixida kim ketgani ma'lum. Bu qaysi masala?
options:
  - Nazoratsiz o'qitish, klasterlash
  - Nazoratli o'qitish, regressiya
  - Nazoratli o'qitish, tasniflash
  - Mustahkamlovchi o'qitish
answer: C
explain: Tarixda to'g'ri javob bor (ketdi yoki qoldi), demak nazoratli. Javob ikki toifadan biri, shuning uchun tasniflash.
```

## Ma'lumot tili: obyekt, belgi va nishon

Kursdagi deyarli barcha [[datasetlar|dataset]] jadval ko'rinishida bo'ladi. Jadvalning har bir **qatori** — bitta obyekt (bitta gul, bitta bemor, bitta uy). Har bir **ustuni** — obyektning bitta xususiyati.

- [[Belgi|feature]] (feature, `X`) — modelga kiradigan ustunlar. Uy narxi masalasida maydon, xonalar soni va qavat.
- [[Nishon|label]] (target, `y`) — model topishi kerak bo'lgan ustun. Uy narxi masalasida narxning o'zi.

Bir ustun bir masalada belgi, boshqasida nishon bo'lishi mumkin. Qaysi ustun nishon ekanini ma'lumot emas, siz qo'ygan **savol** belgilaydi. Platformadagi datasetni `mlab.load` bilan yuklab, uning tuzilishini ko'raylik. Ishga tushirishdan oldin taxmin qiling: `iris` jadvalida nechta belgi bor?

```python try
import mlab

df = mlab.load("iris")
belgilar = [ustun for ustun in df.columns if ustun != "species"]
print("Jadval o'lchami (qator, ustun):", df.shape)
print("Belgilar (X):", belgilar)
print("Nishon (y) sinflari:", sorted(df["species"].unique()))
```

**Kod izohi:**
- `mlab.load("iris")` datasetni `pandas.DataFrame` jadvali sifatida qaytaradi.
- `df.shape` jadval o'lchamini `(qatorlar, ustunlar)` ko'rinishida beradi.
- Ro'yxat generatori `species` dan boshqa barcha ustunlarni belgi sifatida yig'adi.
- **Kutilayotgan natija:** `(150, 5)`, to'rtta belgi (`sepal_length`, `sepal_width`, `petal_length`, `petal_width`) va uchta sinf (`setosa`, `versicolor`, `virginica`).

```quiz
question: Uy narxini bashorat qilish masalasida "uyning narxi" ustuni nima hisoblanadi?
options:
  - Belgi (X)
  - Nishon (y)
  - Obyekt
  - Model parametri
answer: B
explain: Model aynan narxni topishi kerak, shuning uchun u nishon. Maydon va xonalar soni esa belgilar.
```

## Pandas bilan ilk qadamlar: statistika va filtr

Model qurishdan oldin ma'lumotni ko'rish va tozalash kerak. Buning uchun `pandas` kutubxonasining [[DataFrame|dataframe]] (jadval) va [[Series|series]] (bitta ustun) tuzilmalaridan foydalanamiz. Bu qadamdagi to'rt amal A01 topshirig'ining asosi: qatorlarni sanash, o'rtacha va median, shart bo'yicha filtr, indeksni qayta tartiblash.

**O'rtacha yoki median?** Sakkiz xodimning oylik maoshi (mln so'm): 4.5, 6.0, 48.0, 5.0, 9.0, 6.5, 8.0, 7.5. O'rtacha qiymat 11.81 chiqadi, lekin sakkiz kishidan yettitasi 9 dan kam oladi. Bitta 48 lik qiymat o'rtachani tortib ketdi. [[Median|median]] esa saralangan qatorning o'rtasini oladi: 6.5 va 7.5 ning o'rtasi, ya'ni 7.0. Median [[chetlanuvchi qiymatlarga|outlier]] sezgir emas, shuning uchun "odatdagi xodim qancha oladi?" degan savolga u yaxshiroq javob beradi.

**Shart bo'yicha filtr.** `df[shart]` yozuvi shart rost bo'lgan qatorlarni qoldiradi. Ikki shartni birlashtirishda `and` emas, `&` ishlatiladi va har bir shart qavsga olinadi. Filtrdan keyin qatorlarning eski raqamlari (indeks) saqlanib qoladi, ularni 0 dan qayta raqamlash uchun `reset_index(drop=True)` chaqiriladi.

```python try
import pandas as pd

xodimlar = pd.DataFrame({
    "ism": ["Aziz", "Bekzod", "Dilnoza", "Eldor", "Feruza", "G'ayrat", "Hulkar", "Ilhom"],
    "maosh": [4.5, 6.0, 48.0, 5.0, 9.0, 6.5, 8.0, 7.5],
})
print("Qatorlar soni:", len(xodimlar))
print("O'rtacha:", round(float(xodimlar["maosh"].mean()), 2), "| median:", float(xodimlar["maosh"].median()))

shart = (xodimlar["maosh"] >= 4.0) & (xodimlar["maosh"] <= 20.0)
filtrlangan = xodimlar[shart]
print("Filtrdan keyingi indeks:", filtrlangan.index.tolist())
toza = filtrlangan.reset_index(drop=True)
print("reset_index dan keyin:", toza.index.tolist())
print("Olib tashlangan qatorlar:", len(xodimlar) - len(toza))
```

**Kod izohi:**
- `xodimlar["maosh"]` bitta ustunni `Series` sifatida oladi, `.mean()` va `.median()` uning o'rtachasi va medianasini qaytaradi. `float(...)` natijani oddiy Python soniga aylantiradi.
- `(... >= 4.0) & (... <= 20.0)` har qator uchun `True` yoki `False` dan iborat niqob (mask) yasaydi. Chegaralar `>=` va `<=` bilan berilgani uchun aynan 4.0 va 20.0 ga teng qiymatlar ham qoladi.
- `filtrlangan.index` da 2-raqam yo'q, chunki Dilnozaning qatori olib tashlangan. `reset_index(drop=True)` raqamlarni 0, 1, 2, ... qilib qayta beradi, eski indeksni esa yangi ustun qilib qo'shmaydi.
- **Kutilayotgan natija:** 8 qator; o'rtacha `11.81`, median `7.0`; filtrdan keyin indeks `[0, 1, 3, 4, 5, 6, 7]`, so'ng `[0, 1, 2, 3, 4, 5, 6]`; 1 ta qator olib tashlangan.

**Ko'p uchraydigan xatolar:** `xodimlar["maosh"] >= 4 and xodimlar["maosh"] <= 20` deb yozish `ValueError` beradi, chunki `and` butun ustunni bitta `True`/`False` ga aylantira olmaydi. Qavslarsiz `xodimlar["maosh"] >= 4 & xodimlar["maosh"] <= 20` ham xato beradi: Python avval `4 & xodimlar["maosh"]` ni hisoblashga urinadi, chunki `&` amali `>=` dan oldin bajariladi. Xato xabari ko'rsangiz, avval qavslarni tekshiring.

```quiz
question: Filtr bajarilgandan keyin (df = df[df["x"] > 0]) df.index qanday bo'ladi?
options:
  - Har doim 0 dan boshlab ketma-ket raqamlar
  - Qolgan qatorlarning eski raqamlari, oralarida bo'shliqlar bo'lishi mumkin
  - Indeks butunlay o'chib ketadi
  - Indeks x ustunining qiymatlariga teng bo'ladi
answer: B
explain: Filtr qatorlarni tanlaydi, lekin ularning raqamini o'zgartirmaydi. Ketma-ket raqam kerak bo'lsa reset_index(drop=True) chaqiriladi.
```

## Tayanch model va xatoni o'lchash

Murakkab algoritmga o'tishdan oldin har doim juda sodda **tayanch model** (baseline) quriladi. Uy narxi masalasida eng sodda [[bashorat|inference]] — barcha ma'lum narxlarning o'rtachasini aytish. Bu model uy haqida hech narsaga qaramaydi, lekin u o'lchov chizig'i bo'lib xizmat qiladi: keyingi murakkab model undan yaxshi bo'lmasa, demak qayerdadir xato bor.

Model qanchalik yaxshi ekanini bitta son bilan ifodalash uchun [[o'rtacha kvadrat xato|mse]] (MSE) ishlatiladi: har bir misolda haqiqiy qiymat va bashorat farqi kvadratga oshiriladi, so'ng o'rtachasi olinadi.

**MSE = (1/n) · Σ (yᵢ − ŷᵢ)²**, bu yerda yᵢ — haqiqiy qiymat, ŷᵢ — bashorat, n — misollar soni.

**Qo'lda hisoblaymiz.** To'rtta uy narxi (ming dollar): 120, 135, 150, 128. O'rtacha: (120 + 135 + 150 + 128) / 4 = 133.25. Farqlar: −13.25, 1.75, 16.75, −5.25. Kvadratlari: 175.56, 3.06, 280.56, 27.56. Yig'indisi 486.75, uni 4 ga bo'lsak MSE = 121.69. Kvadratga oshirish ikki ishni qiladi: manfiy va musbat xatolar bir-birini yo'qotmaydi, katta xatolar esa kichiklaridan ancha og'irroq jazolanadi.

```python try
narxlar = [120, 135, 150, 128]
bashorat = sum(narxlar) / len(narxlar)
mse = sum((y - bashorat) ** 2 for y in narxlar) / len(narxlar)
print(f"Tayanch bashorat: {bashorat:.2f}")
print(f"Tayanch model MSE: {mse:.2f}")
```

**Kod izohi:**
- `sum(narxlar) / len(narxlar)` barcha narxlar uchun bitta doimiy bashoratni beradi.
- Generator ifodasi har bir narx uchun kvadrat xatoni hisoblaydi, oxirgi bo'lish esa o'rtachani oladi.
- **Kutilayotgan natija:** `133.25` va `121.69` — qo'lda hisoblaganimiz bilan bir xil.

## Model qanday o'rganadi

Tayanch model 40 m² li uyga ham, 160 m² li uyga ham bir xil narx aytadi. Maydonni hisobga olish uchun chiziqli modelni olamiz: ŷ = w · x + b. Bu yerda w (qiyalik) maydon 1 m² ga oshganda narx qanchaga o'zgarishini, b (siljish) esa boshlang'ich darajani bildiradi.

w va b ning eng yaxshi qiymatlari oldindan noma'lum. Har bir tanlovning qanchalik yomonligini [[yo'qotish funksiyasi|loss-function]] o'lchaydi, bizda bu MSE. Modelning "o'rganishi" sehr emas: bu MSE eng kichik bo'ladigan w va b juftligini qidirish. Qanday qidirilishini 4-mavzuda (Regressiya) batafsil ko'ramiz.

**Nimaga e'tibor bering:** avval `w` ni o'zgartiring, keyin `b` ni. Qaysi slayder chiziqning burchagini, qaysisi balandligini o'zgartiradi? Chiziq nuqtalardan uzoqlashganda MSE qanchalik tez o'sadi? Oxirida "Eng yaxshi chiziq" tugmasini bosib, o'z natijangiz bilan solishtiring.

```visual
widget: line-fit
title: Uy maydoni (x) va narxi (y)
```

```quiz
question: Slayderlar bilan w va b ni tanlaganingizda MSE 350 dan 40 ga tushdi. Bu nimani bildiradi?
options:
  - Chiziq nuqtalarga avvalgidan yaqinroq o'tmoqda
  - Model overfitting holatiga tushdi
  - Endi chiziq barcha nuqtalardan aniq o'tadi
  - MSE kichrayishi model yomonlashganini bildiradi
answer: A
explain: MSE bashorat va haqiqiy qiymat orasidagi o'rtacha kvadrat farq. U kamaygani chiziq nuqtalarga yaqinlashganini bildiradi, lekin barcha nuqtadan aniq o'tishini emas (MSE 0 emas).
```

## Umumlashtirish: nega test to'plami alohida turadi

Modelning asl maqsadi ko'rgan misollarni yodlash emas, hali ko'rmagan misollarda to'g'ri ishlash, ya'ni **umumlashtirish**. Modelni o'zi o'rgangan ma'lumotda tekshirish imtihon savollarini oldindan ko'rgan talabani baholashga o'xshaydi: baho yuqori chiqadi, lekin bilim haqida hech narsa demaydi.

Shuning uchun mavjud ma'lumot ikkiga bo'linadi. Model [[o'qitish to'plamida|train-set]] (odatda 70–80%) qonuniyatni o'rganadi. [[Test to'plami|test-set]] (20–30%) esa oxirigacha yopiq turadi va faqat yakuniy baho uchun bir marta ochiladi. `random_state` bo'linishni takrorlanadigan qiladi: kod har safar bir xil qatorlarni testga ajratadi, shuning uchun natijani boshqalar ham tekshira oladi.

```python try
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

maydon = np.array([[45], [60], [75], [90], [105], [120], [135], [150]])
narx = np.array([52, 68, 81, 97, 110, 126, 141, 155])
x_tr, x_te, y_tr, y_te = train_test_split(maydon, narx, test_size=0.25, random_state=0)
model = LinearRegression().fit(x_tr, y_tr)
print("Test uylarining haqiqiy narxi:", y_te)
print("Model bashorati:", model.predict(x_te).round(1))
print("Test R²:", round(model.score(x_te, y_te), 4))
```

**Kod izohi:**
- `maydon` ikki o'lchovli massiv (8 qator, 1 ustun), chunki scikit-learn belgilarni har doim jadval shaklida kutadi.
- `train_test_split(..., test_size=0.25, random_state=0)` 8 ta uydan 2 tasini testga ajratadi.
- `LinearRegression().fit(x_tr, y_tr)` faqat o'qitish qismidan `w` va `b` ni topadi.
- `model.score` regressiyada [[R²|r2-score]] ni qaytaradi: 1 ga qanchalik yaqin bo'lsa, model shunchalik yaxshi.
- **Kutilayotgan natija:** haqiqiy narxlar `[141 81]`, bashorat `[140.3 81.8]`, test R² `0.9994`.

Haqiqiy ML loyihasi shu tartibda boradi: masala aniq qo'yiladi (T, P, E), ma'lumot yig'iladi va tozalanadi, tayanch model quriladi, so'ng murakkabroq modellar test to'plamida xolis solishtiriladi. Tajribada ma'lumot sifati algoritmni tanlashdan ko'ra ko'proq natija beradi.

```quiz
question: Talaba modelini sozlash uchun test to'plamidagi natijaga qarab 20 marta o'zgartirdi va oxirida test R² = 0.98 oldi. Bu baho haqida nima deyish mumkin?
options:
  - Baho ishonchli, chunki test to'plami ishlatilgan
  - Baho haddan tashqari optimistik, chunki test to'plami tanlovga aralashdi
  - R² har doim 0.98 dan oshmagani uchun baho to'g'ri
  - Test to'plami kichik bo'lsa bu muammo emas
answer: B
explain: Test to'plamiga qarab qayta-qayta sozlash uni yashirincha o'qitishga qo'shadi. Endi u "ko'rilmagan" ma'lumot emas, baho esa haqiqatdan yuqori chiqadi. Bu muammoning to'g'ri yechimini 5-mavzudagi tekshiruv to'plami va keyinchalik cross-validation beradi.
```

## Amaliy topshiriqqa ko'prik: A01

A01 topshirig'ida sizga bitta dataset va bitta ustun beriladi. Topshiriq uch qismdan iborat va har biri shu mavzuning bitta qadamiga tayanadi:

1. **Yuklash va qatorlar soni** — "Ma'lumot tili" va "Pandas bilan ilk qadamlar" qadamlari: `mlab.load`, `len`.
2. **O'rtacha va median** — "Pandas bilan ilk qadamlar": `.mean()`, `.median()`, natijani `float(...)` bilan oddiy songa aylantirish.
3. **Chegaradan tashqarini olib tashlash** — "Pandas bilan ilk qadamlar": ikki shartli niqob, `reset_index(drop=True)`, olib tashlangan qatorlar soni.

Boshlashdan oldin o'zingizni tekshiring:

- Chegaralar "ichida qoladi" deyilgan bo'lsa, `>` va `<` emas, `>=` va `<=` kerakligini tushunasizmi?
- O'rtacha va median sizning ustuningizda bir-biridan qanchalik farq qiladi? Katta farq chetlanuvchi qiymatlar borligidan darak beradi.
- Olib tashlangan qatorlar sonini qo'lda emas, filtrdan oldingi va keyingi uzunliklar farqi orqali hisoblayapsizmi?

Ko'rinadigan testlar o'zgaruvchilar to'g'ri nomlangan va turini tekshiradi, yakuniy ball esa sizning natijangiz mustaqil hisoblangan javob bilan solishtirilgandan keyin beriladi. Kodni topshirgandan so'ng ikkita savol sizning kodingiz haqida so'raladi, shuning uchun har bir qatorni nega yozganingizni tushunib yozing.

## Xulosa va o'z-o'zini tekshirish

**Asosiy fikrlar:**

- ML qoidani ma'lumot va javoblardan o'rganadi. Masalani qo'yishda T, P va E ni aniq ayta olish kerak.
- Javob ma'lum bo'lsa nazoratli o'qitish (son — regressiya, toifa — tasniflash), noma'lum bo'lsa nazoratsiz o'qitish.
- Qator — obyekt, belgi — modelga kiradigan ustun, nishon — topilishi kerak bo'lgan ustun.
- Median chetlanuvchi qiymatlarga o'rtachadan ko'ra chidamliroq. Filtrda `&` va qavslar ishlatiladi.
- Har qanday model avval tayanch model bilan solishtiriladi va faqat test to'plamida xolis baholanadi.

**O'zingizni tekshiring (javobni yozib ko'ring):**

1. Siz yashaydigan shahardagi bitta muammoni ML masalasi sifatida qo'ying: T, P va E nima bo'ladi? Masala qaysi turga kiradi?
2. Nega MSE da farqlarning o'zi emas, kvadrati olinadi? Ikkita sabab keltiring.
3. Oylik maoshlar ustunida o'rtacha 12, median 7 chiqdi. Bu ma'lumot haqida nima deydi?

**Manbalar:**

- G. James, D. Witten, T. Hastie, R. Tibshirani. *An Introduction to Statistical Learning*, 2-nashr, Springer, 2021 — 2-bob.
- A. Géron. *Hands-On Machine Learning with Scikit-Learn, Keras and TensorFlow*, 3-nashr, O'Reilly, 2022 — 1–2-boblar.
- T. Mitchell. *Machine Learning*, McGraw-Hill, 1997 — 1-bob (T, P, E ta'rifi).
- W. McKinney. *Python for Data Analysis*, 3-nashr, O'Reilly, 2022 — 5-bob (pandas).
- Google, *Machine Learning Crash Course*: "Framing" va "Generalization" bo'limlari.

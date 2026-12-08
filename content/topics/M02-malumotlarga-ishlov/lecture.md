# Ma'lumotlarga dastlabki ishlov

## Nega tozalash kerak?

Haqiqiy ma'lumotlar bazalari, sensor yozuvlari va so'rovnomalar deyarli hech qachon "toza" holda kelmaydi: ayrim katakchalar bo'sh qoladi, ba'zi ustunlarda sonlar bilan matn aralashgan bo'ladi, o'lchov birliklari esa keskin farq qiladi. Mashinali o'qitish modellari esa faqat sonli matritsalar bilan ishlaydi va kirishdagi xatoni haqiqiy qonuniyat deb o'rganib olishi mumkin.

Amaliyotda "axlat kirsa, axlat chiqadi" (garbage in, garbage out) qoidasi qat'iy amal qiladi. Shuning uchun ML muhandislari ish vaqtining katta qismini — ko'pincha 60–70 foizini — aynan ma'lumotni tekshirish, tozalash va modelga mos shaklga keltirishga sarflaydi. Yaxshi tayyorlangan ma'lumot oddiy modelga ham yuqori aniqlik beradi.

## Pandas bilan tanishuv

Python'da jadval ko'rinishidagi ma'lumotlar bilan ishlashning asosiy vositasi — **pandas** kutubxonasi. Uning markaziy tuzilmasi [[DataFrame|dataframe]] bo'lib, u ustunlari nomlangan va har bir ustuni o'z ma'lumot turiga ega bo'lgan ikki o'lchovli jadvaldir. Har bir alohida ustun esa bir o'lchovli [[Series|series]] obyekti sifatida qaraladi.

Yangi [[dataset]] qo'lingizga tushganda darhol model o'qitishga shoshilmang: avval `shape` orqali qator va ustunlar sonini, `dtypes` orqali qaysi ustun sonli va qaysi biri matnli ekanini, `head()` orqali esa dastlabki beshta qatorni ko'zdan kechiring. Quyidagi kodda `iris` jadvalini yuklab, uning tuzilishini tekshirib ko'ring:

```python try
import mlab
df = mlab.load("iris")
print("O'lchami (qator, ustun):", df.shape)
print("Ustun turlari:\n", df.dtypes)
df.head()
```

**Kod izohi:**
- `mlab.load("iris")` — datasetni `DataFrame` shaklida yuklaydi.
- `df.shape` — `(qatorlar_soni, ustunlar_soni)` kortejini qaytaradi.
- `df.dtypes` — har bir ustunning ma'lumot turini (`float64`, `object` va h.k.) ko'rsatadi.
- `df.head()` — jadvalning birinchi 5 ta qatorini ko'rib chiqish uchun qaytaradi.
- **Kutilayotgan natija:** `(150, 5)` o'lcham, 4 ta `float64` va 1 ta matn ustuni hamda ilk 5 qator chiqadi.

## Yetishmayotgan qiymatlar

Jadvaldagi bo'sh katakchalar pandas'da [[NaN|missing-value]] (Not a Number) ko'rinishida saqlanadi. Ko'pchilik scikit-learn modellari `NaN` qiymatni uchratishi bilan xato berib to'xtaydi. Shuning uchun avval `df.isna().sum()` bilan har bir ustunda nechta bo'sh joy borligini aniqlaymiz.

Bo'sh qiymatlar bilan kurashishning ikki asosiy yo'li bor: qatorlarni tashlab yuborish (`dropna`) yoki o'rnini to'ldirish (`fillna`). Agar bo'sh qatorlar juda kam bo'lsa, tashlab yuborish xavfsiz; aks holda qimmatli ma'lumot yo'qoladi. Sonli ustunlarni o'rtacha (`mean`) yoki [[median]] bilan, kategorik (matnli) ustunlarni esa eng ko'p uchraydigan qiymat (**moda**) bilan to'ldirish odatiy yechimdir.

```python try
import numpy as np
import pandas as pd
t = pd.DataFrame({"yosh": [21, np.nan, 23, 22, 95], "ball": [80, 75, np.nan, 90, 85]})
print("Bo'shlar soni:\n", t.isna().sum())
print("\nBo'sh qatorlarsiz:\n", t.dropna())
print("\nMedian bilan to'ldirilgan:\n", t.fillna(t.median()))
```

**Kod izohi:**
- `pd.DataFrame(...)` — lug'atdan ikki ustunli jadval yaratadi; `np.nan` yetishmayotgan qiymatni bildiradi.
- `t.isna().sum()` — har ustundagi bo'sh (`NaN`) kataklar sonini hisoblab `Series` qaytaradi.
- `t.dropna()` — kamida bitta `NaN` bor qatorlarni olib tashlab yangi jadval qaytaradi.
- `t.fillna(t.median())` — har ustundagi bo'sh joyni shu ustunning medianasi bilan to'ldiradi (`95` chetlanuvchi qiymat medianani buzmaydi).
- **Kutilayotgan natija:** har ustunda 1 tadan bo'sh katak, `dropna()` dan keyin 3 qator, `fillna()` da esa `yosh=22.5` va `ball=82.5` bilan to'ldirilgan 5 qator chiqadi.

## O'rtacha yoki median?

Sonli ustundagi bo'sh qiymatni to'ldirishda ko'pchilik darhol o'rtacha (`mean`) ni tanlaydi, lekin bu har doim ham to'g'ri emas. Yuqoridagi kichik jadvalga e'tibor bering: talabalarning yoshi `21, 22, 23` atrofida, ammo tasodifiy xato tufayli bitta `95` qiymati tushib qolgan. Bu bitta chetlanuvchi son o'rtachani keskin yuqoriga tortib yuboradi.

**Median** (tartiblangan qatorning o'rtadagi qiymati) esa bunday chetlanuvchi sonlarga deyarli sezgir emas. Shuning uchun taqsimoti qiyshiq yoki chetlanuvchi qiymatlari bor ustunlarda median bilan to'ldirish ancha ishonchli natija beradi. Muhim eslatma: to'ldirish qiymatini faqat o'qitish to'plamidan hisoblab, test to'plamiga ham aynan o'sha qiymatni qo'llash kerak.

```quiz
question: Ustundagi bo'sh qiymatlarni median bilan to'ldirish qachon o'rtacha (mean) dan yaxshiroq?
options:
  - Ustunda chetlanuvchi (juda katta yoki kichik) qiymatlar bo'lsa
  - Ustun matn bo'lsa
  - Hech qachon
answer: A
explain: Median chetlanuvchi qiymatlarga sezgir emas, o'rtacha esa ular tomon siljiydi.
```

## Kategorik belgilar

Jadvalda `"setosa"`, `"versicolor"` yoki `"Toshkent"`, `"Samarqand"` kabi matnli toifalar ko'p uchraydi. Ularni oddiygina `1, 2, 3` deb raqamlab qo'yish xavfli: model `3 > 1` deb noto'g'ri tartib va masofa munosabatini o'ylab topishi mumkin (agar toifalarda tabiiy tartib bo'lmasa).

Tartibsiz kategoriyalar uchun [[one-hot kodlash|one-hot-encoding]] qo'llanadi: har bir toifa uchun alohida `0` yoki `1` qiymatli ustun yaratiladi. Agar toifalarda tabiiy tartib bo'lsa (masalan, "past", "o'rta", "yuqori"), u holda tartibli kodlash (`OrdinalEncoder`) mos keladi. Quyida `pd.get_dummies` bilan one-hot kodlash qanday ishlashini ko'ring:

```python try
import mlab
import pandas as pd
df = mlab.load("iris")
sinf = pd.get_dummies(df["species"], prefix="tur", dtype=int)
print(sinf.iloc[[0, 60, 120]])
```

**Kod izohi:**
- `pd.get_dummies(df["species"], prefix="tur", dtype=int)` — kategorial ustunni har bir sinf uchun alohida `0/1` ustunlarga (one-hot encoding) aylantiradi; `prefix` ustun nomiga `"tur_"` qo'shadi.
- `sinf.iloc[[0, 60, 120]]` — uchta turli sinfga tegishli qatorlarni indeks raqami bo'yicha ajratib qaytaradi.
- **Kutilayotgan natija:** 3 qator × 3 ustun (`tur_setosa`, `tur_versicolor`, `tur_virginica`) — har qatorda aynan bitta `1` va ikkita `0` ko'rinadi.

## Belgilarni masshtablash

Ko'p jadvalda [[belgilar|feature]] mutlaqo turlicha birliklarda keladi: masalan, uy maydoni 30 dan 200 gacha, xonalar soni esa 1 dan 5 gacha. Masofaga yoki gradientga tayanadigan algoritmlar ([[k-NN|knn]], [[SVM|svm]], [[logistik regressiya|logistic-regression]], neyron tarmoqlar) katta sonli ustunga ko'proq "vazn" berib yuboradi, natijada kichik diapazondagi muhim belgi e'tiborsiz qoladi.

Eng ko'p qo'llanadigan ikki usul: [[standartlash|standardization]] (`StandardScaler`) har ustundan o'rtachani ayirib [[standart og'ishga|standard-deviation]] bo'ladi (natijada o'rtacha `0`, standart og'ish `1`), [[Min-Max normallash|normalization]] esa qiymatlarni `[0, 1]` oralig'iga siqadi. [[Qarorlar daraxti|decision-tree]] kabi modellarga masshtablash shart emas, lekin masofali modellarda u aniqlikni keskin oshiradi.

```python try
import mlab
from sklearn.preprocessing import StandardScaler
df = mlab.load("iris")
sonlar = df.drop(columns="species")
standart = StandardScaler().fit_transform(sonlar)
print("O'rtachalar:", standart.mean(axis=0).round(2))
print("Standart og'ishlar:", standart.std(axis=0).round(2))
```

**Kod izohi:**
- `df.drop(columns="species")` — matnli nishon ustunini olib tashlab faqat raqamli belgilar jadvalini qaytaradi.
- `StandardScaler().fit_transform(sonlar)` — har ustundan o'rtachani ayirib standart og'ishga bo'ladi va NumPy 2D massivini qaytaradi.
- `mean(axis=0)` va `std(axis=0)` — ustunlar bo'yicha yangi o'rtacha va standart og'ishni tekshiradi.
- **Kutilayotgan natija:** barcha 4 ustun uchun o'rtacha `0.0` va standart og'ish `1.0` chiqadi.

## Chetlanuvchi qiymatlar (outlier)

[[Chetlanuvchi qiymat (outlier)|outlier]] — qolgan kuzatuvlardan keskin farq qiladigan nuqta. Uni aniqlashning keng tarqalgan statistik usuli — **IQR (kvartillararo oraliq)** qoidasi: `IQR = Q3 - Q1`. Agar qiymat `Q1 - 1.5·IQR` dan kichik yoki `Q3 + 1.5·IQR` dan katta bo'lsa, u shubhali deb belgilanadi.

Biroq chetlanuvchini ko'rishi bilanoq o'chirib tashlash xato bo'lishi mumkin. Avval sababini tekshiring: bu kiritishdagi imlo xatosimi (masalan, inson bo'yi 1750 sm) yoki haqiqiy, o'ta muhim hodisami (masalan, bankdagi firibgarlik tranzaksiyasi)? Birinchi holatda tuzatiladi yoki o'chiriladi, ikkinchisida esa aynan shu nuqta biz qidirayotgan signal bo'ladi.

```python try
import mlab
df = mlab.load("iris")
s = df["sepal_width"]
q1, q3 = s.quantile(0.25), s.quantile(0.75)
iqr = q3 - q1
chegara_past, chegara_yuqori = q1 - 1.5 * iqr, q3 + 1.5 * iqr
shubhali = s[(s < chegara_past) | (s > chegara_yuqori)]
print(f"IQR oraliq: [{chegara_past:.2f}, {chegara_yuqori:.2f}]")
print("Shubhali qiymatlar soni:", len(shubhali), "| qiymatlar:", list(shubhali.values))
```

**Kod izohi:**
- `s.quantile(0.25)` va `s.quantile(0.75)` — 1-kvartil (`Q1`) va 3-kvartil (`Q3`) qiymatlarini hisoblaydi; `iqr = Q3 - Q1` kvartillararo kenglikni beradi.
- `q1 - 1.5 * iqr` va `q3 + 1.5 * iqr` — normal qiymatlar uchun pastki va yuqori chegarani belgilaydi.
- `s[(s < ...) | (s > ...)]` — mantiqiy "yoki" (`|`) filtri bilan chegaradan tashqaridagi qiymatlarni ajratib qaytaradi.
- **Kutilayotgan natija:** `[2.05, 4.05]` oralig'idan tashqaridagi 4 ta chetlanuvchi qiymat (`4.4`, `4.1`, `4.2`, `2.0`) chop etiladi.

## Interaktiv tajriba: chetki qiymat (outlier) modelga ta'siri

Ma'lumotni tozalamasdan modelga uzatsak, bitta keskin chetki qiymat (outlier) butun modelni og'dirib yuborishi mumkin. Quyidagi nuqtalar orasida bitta keskin yuqori nuqta (`[5, 16]`) bor.

**Nimaga e'tibor bering:** "Eng yaxshi chiziq" tugmasini bosganingizda bitta chetki nuqta chiziqni asosiy nuqtalardan qanday yuqoriga tortib ketishini va MSE qanchalik kattalashishini kuzating.

```visual
widget: line-fit
title: Chetki qiymatning (outlier) chiziqqa ta'siri
points:
  - [1, 2.0]
  - [2, 4.1]
  - [3, 5.9]
  - [4, 8.0]
  - [5, 16.0]
  - [6, 12.1]
```

```quiz
question: Bitta keskin chetki qiymat (outlier) eng kichik kvadratlar chizig'iga qanday ta'sir qiladi?
options:
  - Hech qanday ta'sir qilmaydi
  - Chiziqni o'ziga tortib, qolgan nuqtalardagi bashorat aniqligini pasaytiradi
  - Har doim MSE ni nolga tushiradi
answer: B
explain: Kvadrat xato katta og'ishlarga juda sezgir, shuning uchun tozalanmagan outlier chiziq qiyaligini buzadi.
```

## Tozalash zanjiri va ma'lumot sizishi

Amaliy loyihada barcha dastlabki ishlov berish qadamlari (bo'sh qiymatlarni to'ldirish, one-hot kodlash, standartlash) test to'plamiga alohida emas, balki `scikit-learn` ning [[Pipeline|pipeline]] mexanizmi ichida bajariladi. Buning sababi oddiy: agar `StandardScaler` butun datasetda o'qitilsa, test to'plamining o'rtacha va standart og'ishi o'qitish jarayoniga "sizib" o'tadi ([[data leakage|data-leakage]]).

Natijada modelning test bahosi haqiqatdan yuqoriroq va aldovchi ko'rinadi, lekin real hayotdagi yangi ma'lumotlarda aniqligi kutilmaganda pasayib ketadi. `Pipeline` har bir tozalash va masshtablash qadamini faqat o'qitish ma'lumotida o'rganib, test ma'lumotiga aynan o'sha tayyor parametrlarni xavfsiz qo'llaydi.

```quiz
question: Tartibsiz matnli kategoriyalarni ("olma", "banan", "uzum") sonlarga o'tkazishda nega 1, 2, 3 o'rniga one-hot kodlash afzal?
options:
  - One-hot kodlash fayl hajmini kichraytiradi
  - 1, 2, 3 raqamlari mavjud bo'lmagan tartib va masofani bildirib qo'ymasligi uchun
  - Pandas matn ustunlarini faqat one-hot bilan o'qiydi
answer: B
explain: Tartibsiz toifalarga 1, 2, 3 berilsa, model "uzum > olma" kabi noto'g'ri matematik tartibni o'rganishi mumkin.
```

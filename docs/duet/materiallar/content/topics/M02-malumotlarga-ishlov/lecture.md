# Ma'lumotlarga dastlabki ishlov

## Bu mavzuda nimani o'rganamiz

Ko'chmas mulk agentligi sizga kvartiralar jadvalini berdi. Bir qatorda maydon yozilmagan, boshqasida tuman nomi tushib qolgan, uchinchisida esa 110 m² o'rniga 1100 m² kiritilgan. Model bu jadvalni "boricha" qabul qilmaydi: bo'sh katakda xato beradi, matnni son sifatida o'qiy olmaydi, 1100 ni esa haqiqiy kvartira deb o'rganadi. Bu mavzu ma'lumotni modelga tayyorlashning asosiy qadamlari haqida.

Mavzu oxirida siz quyidagilarni bajara olasiz:

1. Jadvaldagi bo'sh kataklarni **topasiz** va ularni tashlab yuborish yoki to'ldirish orasida **tanlov qilasiz**.
2. IQR qoidasi bilan chetlanuvchi qiymatni **aniqlaysiz** va u bilan nima qilish kerakligini **asoslaysiz**.
3. Z-score va min-max masshtablashni qo'lda va kodda **hisoblaysiz**, `ddof` parametri natijani qanday o'zgartirishini **tushuntirasiz**.
4. Tartibsiz toifalarni one-hot, tartiblilarini esa tartibli kodlash bilan **sonlarga aylantirasiz**.
5. Ishlov berish parametrlarini faqat o'qitish qismidan o'rganib, ma'lumot sizishiga **yo'l qo'ymaysiz**.

**Oldingi bilim:** 1-mavzu (DataFrame va Series, `.mean()` va `.median()`, shart bo'yicha filtr, o'qitish va test to'plamlari, `train_test_split`).

**Shu mavzuga bog'langan amaliy topshiriq:** A02 "Standartlashtirish va kategorial kodlash".

## Ma'lumot bilan birinchi tanishuv

Yangi jadval qo'lingizga tushganda modelga shoshilmang. Avval uchta savolga javob toping: jadval qanchalik katta, qaysi ustunlar sonli va qaysilari matnli, bo'sh kataklar qayerda?

[[DataFrame|dataframe]] da bo'sh katak [[NaN|missing-value]] (Not a Number) bilan belgilanadi. Matnli ustunda ham bo'sh katak `NaN` yoki `None` bo'lib ko'rinadi. `isna()` har bir katak uchun "bo'shmi?" degan savolga `True` yoki `False` qaytaradi, `.sum()` esa har ustundagi `True` larni sanaydi.

Butun mavzu davomida bitta kichik jadval bilan ishlaymiz: 8 ta kvartira, ularning maydoni (m²), xonalar soni, tumani va narxi (ming dollar). Jadvalga ataylab uchta muammo kiritilgan.

Ishga tushirishdan oldin taxmin qiling: nechta qatorda kamida bitta bo'sh katak bor?

```python try
import numpy as np
import pandas as pd

kv = pd.DataFrame({
    "maydon": [45, 62, 80, np.nan, 55, 1100, 70, 95],
    "xonalar": [1, 2, 3, 2, np.nan, 4, 2, 3],
    "tuman": ["Chilonzor", "Yunusobod", "Chilonzor", "Sergeli", "Yunusobod", None, "Sergeli", "Yunusobod"],
    "narx": [38, 55, 70, 41, 47, 96, 52, 83],
})
print("O'lcham:", kv.shape)
print("Sonli ustunlar:", kv.select_dtypes("number").columns.tolist())
print("Bo'sh kataklar:", kv.isna().sum().to_dict())
print("Bo'shi bor qatorlar:", int(kv.isna().any(axis=1).sum()))
```

**Kod izohi:**
- `np.nan` sonli ustundagi, `None` matnli ustundagi bo'sh katakni yaratadi. pandas ikkalasini ham bo'sh deb taniydi.
- `select_dtypes("number")` faqat sonli ustunlarni qoldiradi. `tuman` matnli bo'lgani uchun ro'yxatga kirmaydi.
- `kv.isna().any(axis=1)` har qator uchun "kamida bitta bo'sh katak bormi?" degan savolga javob beradi. `axis=1` amal qator bo'ylab bajarilishini bildiradi.
- **Kutilayotgan natija:** o'lcham `(8, 4)`; sonli ustunlar `['maydon', 'xonalar', 'narx']`; bo'sh kataklar `{'maydon': 1, 'xonalar': 1, 'tuman': 1, 'narx': 0}`; bo'shi bor qatorlar `3`.

Uchinchi muammo, ya'ni 1100 m² li "kvartira", bu kodda ko'rinmadi. Bo'sh katakni `isna()` topadi, noto'g'ri kiritilgan sonni esa faqat statistika va mantiq topadi. Unga 4-qadamda qaytamiz.

## Yetishmayotgan qiymatlar

Bo'sh kataklar bilan ishlashning ikki yo'li bor.

- **Tashlab yuborish** (`dropna`): bo'shi bor qator butunlay o'chiriladi. Bo'sh qatorlar juda kam bo'lsa va ma'lumot ko'p bo'lsa, bu xavfsiz. Bizning jadvalda esa 8 qatordan 3 tasi ketadi, ya'ni ma'lumotning 37% i.
- **To'ldirish** (`fillna`): bo'sh katak o'rniga mos qiymat qo'yiladi. Sonli ustun uchun o'rtacha yoki [[median]], matnli ustun uchun eng ko'p uchraydigan qiymat, ya'ni moda (mode).

**Qo'lda hisoblaymiz.** `maydon` ustunidagi ma'lum qiymatlar: 45, 62, 80, 55, 1100, 70, 95. O'rtacha: 1507 / 7 = 215.3 m². Saralangan qator: 45, 55, 62, **70**, 80, 95, 1100, demak median 70 m². Bo'sh katakka 215 m² qo'ysak, jadvalda yo'q "saroy" paydo bo'ladi. Median esa bitta noto'g'ri qiymatga deyarli sezgir emas, shuning uchun bu yerda u to'g'ri tanlov.

```python try
import numpy as np
import pandas as pd

kv = pd.DataFrame({
    "maydon": [45, 62, 80, np.nan, 55, 1100, 70, 95],
    "xonalar": [1, 2, 3, 2, np.nan, 4, 2, 3],
    "tuman": ["Chilonzor", "Yunusobod", "Chilonzor", "Sergeli", "Yunusobod", None, "Sergeli", "Yunusobod"],
    "narx": [38, 55, 70, 41, 47, 96, 52, 83],
})
print("dropna dan keyin qatorlar:", len(kv.dropna()))
print(f"maydon: o'rtacha {kv['maydon'].mean():.1f}, median {kv['maydon'].median():.1f}")

toza = kv.copy()
toza["maydon"] = toza["maydon"].fillna(toza["maydon"].median())
toza["xonalar"] = toza["xonalar"].fillna(toza["xonalar"].median())
toza["tuman"] = toza["tuman"].fillna(toza["tuman"].mode()[0])
print("To'ldirilgan qiymatlar:", toza.loc[3, "maydon"], toza.loc[4, "xonalar"], toza.loc[5, "tuman"])
print("Qolgan bo'shlar:", int(toza.isna().sum().sum()))
```

**Kod izohi:**
- `kv.copy()` jadvalning alohida nusxasini oladi. Asl `kv` o'zgarmay qoladi va keyin solishtirish mumkin bo'ladi.
- `.mean()` va `.median()` bo'sh kataklarni o'zi o'tkazib yuboradi, shuning uchun o'rtacha 7 ta qiymatdan hisoblanadi.
- `.mode()` eng ko'p uchragan qiymatlarni Series ko'rinishida qaytaradi (bir nechta bo'lishi mumkin), `[0]` ulardan birinchisini oladi.
- `.sum().sum()` avval har ustun bo'yicha, keyin ustunlar bo'yicha qo'shadi, natijada butun jadvaldagi bo'sh kataklar soni chiqadi.
- **Kutilayotgan natija:** `dropna` dan keyin `5` qator; o'rtacha `215.3`, median `70.0`; to'ldirilgan qiymatlar `70.0`, `2.0` va `Yunusobod` (u 3 marta uchragan); qolgan bo'shlar `0`.

**Ko'p uchraydigan xatolar:** `toza["maydon"].fillna(...)` ni natijasini o'zgaruvchiga yozmasdan chaqirish. `fillna` yangi Series qaytaradi va asl ustunni o'zgartirmaydi. Ikkinchi xato: to'ldirish qiymatini butun jadvaldan hisoblash. Haqiqiy loyihada median faqat o'qitish qismidan olinadi, bu haqda 8-qadamda gaplashamiz.

```quiz
question: Maosh ustunida bir nechta juda katta qiymat bor va 5% kataklar bo'sh. Bo'shliqlarni nima bilan to'ldirgan ma'qul?
options:
  - Ustun o'rtachasi bilan, chunki u barcha qiymatlarni hisobga oladi
  - Ustun medianasi bilan
  - Nol bilan, chunki maosh noma'lum
  - Eng ko'p uchraydigan tuman nomi bilan
answer: B
explain: Katta qiymatlar o'rtachani yuqoriga tortadi, median esa ularga deyarli sezgir emas. Nol bilan to'ldirish ma'lumotga yo'q maoshni qo'shadi, moda esa matnli ustun uchun.
```

## Chetlanuvchi qiymatlar va IQR qoidasi

[[Chetlanuvchi qiymat|outlier]] (outlier) qolgan kuzatuvlardan keskin farq qiladigan nuqta. Uni aniqlashning keng tarqalgan usuli IQR (kvartillararo oraliq) qoidasi:

- Q1 — qiymatlarning 25% i undan kichik bo'lgan son, Q3 — 75% i undan kichik bo'lgan son.
- IQR = Q3 − Q1.
- Qiymat `Q1 − 1.5 · IQR` dan kichik yoki `Q3 + 1.5 · IQR` dan katta bo'lsa, u shubhali hisoblanadi.

**Qo'lda hisoblaymiz.** Saralangan maydonlar: 45, 55, 62, 70, 80, 95, 1100. pandas kvartilni qo'shni qiymatlar orasida chiziqli hisoblaydi: Q1 = 55 va 62 ning o'rtasi = 58.5, Q3 = 80 va 95 ning o'rtasi = 87.5. IQR = 29. Chegaralar: 58.5 − 43.5 = 15 va 87.5 + 43.5 = 131. 1100 bu oraliqdan ancha tashqarida.

Shubhali qiymatni ko'rgan zahoti o'chirmang, avval sababini o'ylang. 1100 m² li ikki xonali kvartira deyarli aniq kiritishdagi xato, uni tuzatish yoki bo'sh deb belgilash kerak. Bank tranzaksiyalaridagi g'ayrioddiy katta to'lov esa firibgarlik bo'lishi mumkin. U holda aynan shu nuqta siz qidirayotgan signal va uni o'chirish butun ishni buzadi.

```python try
import numpy as np
import pandas as pd

maydon = pd.Series([45, 62, 80, np.nan, 55, 1100, 70, 95])
q1, q3 = maydon.quantile(0.25), maydon.quantile(0.75)
iqr = q3 - q1
past, yuqori = q1 - 1.5 * iqr, q3 + 1.5 * iqr
print(f"Q1 = {q1}, Q3 = {q3}, IQR = {iqr}")
print(f"Normal oraliq: [{past}, {yuqori}]")
shubhali = (maydon < past) | (maydon > yuqori)
print("Shubhali qatorlar:", maydon[shubhali].index.tolist(), "| qiymat:", maydon[shubhali].tolist())

tuzatilgan = maydon.mask(shubhali)
print(f"O'rtacha: oldin {maydon.mean():.1f}, keyin {tuzatilgan.mean():.1f}")
```

**Kod izohi:**
- `quantile(0.25)` va `quantile(0.75)` Q1 va Q3 ni hisoblaydi, bo'sh katakni hisobga olmaydi.
- `|` belgisi "yoki" ma'nosini beradi. 1-mavzudagi `&` kabi, har bir shart qavsga olinadi.
- `maydon.mask(shubhali)` shart rost bo'lgan joylarni `NaN` ga almashtiradi. Endi bu katakni oldingi qadamdagidek to'ldirish mumkin.
- **Kutilayotgan natija:** `Q1 = 58.5, Q3 = 87.5, IQR = 29.0`; oraliq `[15.0, 131.0]`; shubhali qator `[5]`, qiymat `[1100.0]`; o'rtacha `215.3` dan `67.8` ga tushadi.

Chetlanuvchi qiymat modelga qanday ta'sir qilishini ko'raylik. Quyidagi 6 ta nuqtadan beshtasi deyarli bitta to'g'ri chiziqda yotadi, 5-nuqta esa (16) yuqoriga "sakragan". Bu nuqtasiz eng yaxshi chiziq qiyaligi taxminan 2.0, u bilan esa 2.5 ga yaqin.

**Nimaga e'tibor bering:** avval slayderlar bilan chiziqni beshta "oddiy" nuqtaga moslang va MSE ni yozib oling. Keyin "Eng yaxshi chiziq" tugmasini bosing. Chiziq qaysi tomonga og'di? Oddiy nuqtalarning qaysi birlarida xato kattalashdi?

```visual
widget: line-fit
title: Bitta chetlanuvchi nuqtaning chiziqqa ta'siri
points:
  - [1, 2.0]
  - [2, 4.1]
  - [3, 5.9]
  - [4, 8.0]
  - [5, 16.0]
  - [6, 12.1]
```

```quiz
question: Kredit karta tranzaksiyalari jadvalida IQR qoidasi 40 ta g'ayrioddiy katta to'lovni belgiladi. Vazifa firibgarlikni aniqlash. Ular bilan nima qilish to'g'ri?
options:
  - IQR ularni belgilagani uchun darhol o'chirish
  - Median bilan almashtirib, taqsimotni tekislash
  - Avval tekshirish, chunki ular aynan qidirilayotgan firibgarlik bo'lishi mumkin
  - Ularni o'zgartirmasdan, faqat min-max bilan masshtablash
answer: C
explain: IQR faqat "g'ayrioddiy" deydi, "xato" demaydi. Bu vazifada g'ayrioddiy to'lovlar eng qimmatli signal, ularni o'chirish yoki tekislash modelni firibgarlikni ko'rmaydigan qiladi.
```

## Z-score standartlashtirish va ddof

Belgilar turli birliklarda keladi: maydon o'nlab m², xonalar soni esa 1 dan 4 gacha. Keyingi mavzularda ko'radigan k-NN kabi masofaga tayanadigan modellar va gradient tushish bilan o'qitiladigan modellar katta sonli ustunga ko'proq e'tibor beradi. Shuning uchun belgilar bir xil shkalaga keltiriladi.

[[Standartlashtirish|standardization]] (z-score) har bir qiymatdan ustun o'rtachasini ayirib, [[standart og'ishga|standard-deviation]] bo'ladi:

**z = (x − o'rtacha) / standart og'ish**

Natijada ustun o'rtachasi 0, standart og'ishi 1 bo'ladi. z = 2 degani "bu qiymat o'rtachadan ikki standart og'ish yuqori".

**Standart og'ishning ikki xil formulasi bor.** Avval har bir qiymatning o'rtachadan farqi kvadratga oshirilib yig'iladi. Keyin bu yig'indi yoki n ga, yoki (n − 1) ga bo'linadi va ildiz olinadi. `ddof` (delta degrees of freedom) parametri shuni boshqaradi: bo'luvchi `n − ddof`.

- `ddof=0`: n ga bo'linadi. Bu jadvalning o'zi uchun standart og'ish. `np.std()` va scikit-learn'dagi `StandardScaler` shuni ishlatadi.
- `ddof=1`: (n − 1) ga bo'linadi. Bu kichik tanlanma orqali butun bosh to'plamning standart og'ishini baholash uchun statistikada ishlatiladi. **pandas'dagi `.std()` sukut bo'yicha `ddof=1` ni ishlatadi.**

**Qo'lda hisoblaymiz.** 8 talabaning o'n ballik tizimdagi bahosi: 2, 4, 4, 4, 5, 5, 7, 9. O'rtacha 40 / 8 = 5. Farqlar kvadratlari: 9, 1, 1, 1, 0, 0, 4, 16, yig'indisi 32.

- `ddof=0`: 32 / 8 = 4, standart og'ish √4 = **2**.
- `ddof=1`: 32 / 7 = 4.571, standart og'ish **2.138**.

`ddof=0` bilan 9 balli talabaning z-score qiymati (9 − 5) / 2 = 2.0, 2 balli talabaniki (2 − 5) / 2 = −1.5.

Ishga tushirishdan oldin taxmin qiling: `baho.std()` qaysi sonni chiqaradi, 2 nimi yoki 2.138 ni?

```python try
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

baho = pd.Series([2, 4, 4, 4, 5, 5, 7, 9], name="baho")
print("pandas .std():", round(baho.std(), 3))
print("pandas .std(ddof=0):", baho.std(ddof=0))
print("numpy np.std():", np.std(baho.to_numpy()))

z = (baho - baho.mean()) / baho.std(ddof=0)
print("z:", z.round(2).tolist())
print("z o'rtachasi:", round(z.mean(), 6), "| z std(ddof=0):", z.std(ddof=0))

sk = StandardScaler().fit_transform(baho.to_frame())
print("StandardScaler bilan bir xilmi:", np.allclose(sk[:, 0], z))
```

**Kod izohi:**
- `(baho - baho.mean()) / baho.std(ddof=0)` formulani to'g'ridan-to'g'ri yozadi. pandas ayirish va bo'lishni har bir qiymatga alohida qo'llaydi, natija ham Series.
- `baho.to_frame()` Series ni bir ustunli DataFrame ga aylantiradi, chunki `StandardScaler` jadval (2 o'lchamli) kutadi. U NumPy massiv qaytaradi, `sk[:, 0]` uning birinchi ustuni.
- `np.allclose(a, b)` ikki massiv kasr sonlardagi juda kichik yaxlitlash farqlarini hisobga olmaganda tengmi, shuni tekshiradi. Kasr sonlarni `==` bilan solishtirish ishonchsiz.
- **Kutilayotgan natija:** `.std()` → `2.138`, `.std(ddof=0)` → `2.0`, `np.std()` → `2.0`; z qiymatlari `[-1.5, -0.5, -0.5, -0.5, 0.0, 0.0, 1.0, 2.0]`; o'rtacha `0.0`, standart og'ish `1.0`; `StandardScaler` bilan bir xilmi → `True`.

**Ko'p uchraydigan xatolar:** z-score ni `(x - x.mean()) / x.std()` deb yozish. pandas `ddof=1` ni ishlatgani uchun natija `StandardScaler` dan biroz farq qiladi: bizning misolda 9 balli talaba uchun 2.0 emas, 1.871 chiqadi. Ma'lumot katta bo'lsa farq kichrayadi, lekin yo'qolmaydi. Shartda `ddof=0` deyilgan bo'lsa, uni aniq yozing.

```quiz
question: s = pd.Series([2, 4, 4, 4, 5, 5, 7, 9]) uchun s.std() nechani qaytaradi?
options:
  - 2.0, chunki pandas jadvalning o'zi uchun standart og'ishni hisoblaydi
  - 2.138, chunki pandas sukut bo'yicha ddof=1 bilan (n − 1) ga bo'ladi
  - 4.0, chunki .std() dispersiyani qaytaradi
  - 4.571, chunki ddof=1 bilan dispersiya shunga teng
answer: B
explain: Kvadratlar yig'indisi 32, pandas uni 7 ga bo'ladi va ildiz oladi, natija 2.138. 2.0 np.std() yoki ddof=0 natijasi, 4.0 va 4.571 esa ildiz olinmagan dispersiyalar.
```

## Min-max masshtablash va to'g'ri usulni tanlash

[[Min-max normallash|normalization]] qiymatlarni [0, 1] oralig'iga joylaydi:

**x' = (x − min) / (max − min)**

Eng kichik qiymat 0 ga, eng kattasi 1 ga aylanadi, qolganlari orada mutanosib joylashadi. Masalan, maydonlar 45 dan 95 gacha bo'lsa, 80 m² li kvartira (80 − 45) / (95 − 45) = 35 / 50 = 0.7 ga aylanadi.

Min-max ning zaif joyi bor: u faqat ikki qiymatga, minimum va maksimumga tayanadi. Bitta chetlanuvchi qiymat maksimumni egallab olsa, qolgan barcha qiymatlar 0 atrofidagi tor oraliqqa siqilib qoladi. Quyidagi kodda 3-qadamda to'ldirilgan, lekin 1100 hali tuzatilmagan maydon ustunini masshtablaymiz.

Ishga tushirishdan oldin taxmin qiling: 1100 tuzatilmasa, oddiy kvartiralarning min-max qiymatlari qaysi oraliqqa tushadi?

```python try
import pandas as pd

maydon = pd.Series([45, 62, 80, 70, 55, 1100, 70, 95])
mm = (maydon - maydon.min()) / (maydon.max() - maydon.min())
print("Min-max:", mm.round(3).tolist())
print("Oddiy kvartiralar oralig'i:", round(mm.drop(5).min(), 3), "-", round(mm.drop(5).max(), 3))

tuzatilgan = maydon.drop(5)
mm2 = (tuzatilgan - tuzatilgan.min()) / (tuzatilgan.max() - tuzatilgan.min())
print("Chetlanuvchisiz:", mm2.round(3).tolist())
```

**Kod izohi:**
- `maydon.min()` va `maydon.max()` bitta sonni qaytaradi, pandas esa formulani har bir qiymatga qo'llaydi.
- `mm.drop(5)` 5-indeksli qatorni (1100) olib tashlaydi va qolganlarining oralig'ini ko'rsatadi.
- **Kutilayotgan natija:** birinchi holatda oddiy 7 ta kvartira `0.0` dan `0.047` gacha bo'lgan tor oraliqqa siqilgan, 1100 esa `1.0`. Chetlanuvchisiz holatda qiymatlar `[0.0, 0.34, 0.7, 0.5, 0.2, 0.5, 1.0]`, ya'ni butun oraliq bo'ylab tarqalgan.

**Qaysi birini tanlash kerak?**

1. Chetlanuvchi qiymatlar bo'lishi mumkin bo'lsa yoki model o'rtacha 0 atrofidagi ma'lumotni yaxshi ko'rsa (chiziqli modellar, keyinroq SVM va neyron tarmoqlar), odatda z-score.
2. Natija aniq chegarada bo'lishi kerak bo'lsa (masalan, rasm piksellari 0..255 dan 0..1 ga), min-max.
3. Qaysi usul bo'lmasin, avval chetlanuvchi qiymatlar bilan ishlang. Masshtablash xato qiymatni tuzatmaydi, faqat uning ta'sirini boshqa ko'rinishga keltiradi.

[[Qarorlar daraxti|decision-tree]] kabi modellar belgilarni "x < chegara" ko'rinishidagi savollar bilan ajratadi, shuning uchun ularga masshtablash ta'sir qilmaydi. Buni qarorlar daraxti mavzusida ko'rasiz.

```quiz
question: Ustundagi qiymatlar 10 dan 60 gacha, bitta xato qiymat esa 5000. Min-max masshtablashdan keyin oddiy qiymatlar qanday ko'rinadi?
options:
  - 0 dan 1 gacha teng tarqaladi, chunki min-max har doim shunday qiladi
  - Hammasi 0 ga juda yaqin tor oraliqqa siqiladi
  - Manfiy va musbat qiymatlarga ajraladi, o'rtachasi 0 bo'ladi
  - Xato qiymat avtomatik 1 dan katta bo'lib qoladi va qolganlari o'zgarmaydi
answer: B
explain: Maksimum 5000 bo'lgani uchun 60 ham (60 − 10) / 4990 ≈ 0.01 ga aylanadi. O'rtachasi 0 bo'lishi z-score xususiyati, min-max esa maksimumni aynan 1 qiladi.
```

## Kategorik belgilarni kodlash

Model faqat sonlar bilan ishlaydi, `tuman` ustunida esa "Chilonzor", "Sergeli", "Yunusobod" yozilgan. Ularni shunchaki 1, 2, 3 deb raqamlasak, model "Yunusobod Chilonzordan uch barobar katta" yoki "Sergeli Chilonzor va Yunusobodning o'rtasida" degan ma'nosiz munosabatni o'rganishi mumkin.

**Tartibsiz toifalar** uchun [[one-hot kodlash|one-hot-encoding]] ishlatiladi: har bir toifaga alohida ustun ochiladi, qator o'z toifasining ustunida 1 (True), qolganlarida 0 (False) oladi. Masalan, Chilonzordagi kvartira uchun `tuman_Chilonzor = 1`, `tuman_Sergeli = 0`, `tuman_Yunusobod = 0`.

**Tartibli toifalar** ("yomon", "o'rta", "yaxshi" holat) uchun tabiiy tartibni saqlaydigan sonlar beriladi: 0, 1, 2. Bu yerda raqamlar ma'noga ega, chunki "yaxshi" haqiqatan "o'rta" dan yuqori.

pandas'da one-hot uchun `pd.get_dummies` bor. `prefix` parametri yangi ustun nomlarining boshiga qo'yiladi, nomlar `prefix_qiymat` ko'rinishida chiqadi.

```python try
import pandas as pd

kv = pd.DataFrame({
    "tuman": ["Chilonzor", "Yunusobod", "Chilonzor", "Sergeli", "Yunusobod"],
    "holat": ["o'rta", "yaxshi", "yomon", "o'rta", "yaxshi"],
})
kod = pd.get_dummies(kv["tuman"], prefix="tuman")
print("Ustunlar:", kod.columns.tolist())
print("Birinchi qator:", kod.iloc[0].tolist())
print("Har qatordagi birlar soni:", kod.sum(axis=1).tolist())
print("int ko'rinishda:", pd.get_dummies(kv["tuman"], prefix="tuman", dtype=int).iloc[0].tolist())

tartib = {"yomon": 0, "o'rta": 1, "yaxshi": 2}
print("Tartibli kodlash:", kv["holat"].map(tartib).tolist())
```

**Kod izohi:**
- `pd.get_dummies(kv["tuman"], prefix="tuman")` uchta ustun yaratadi. Ustunlar toifalarning alifbo tartibida joylashadi.
- Sukut bo'yicha qiymatlar `True`/`False`. `dtype=int` berilsa, `1`/`0` bo'ladi. Hisoblashda `True` 1 ga, `False` 0 ga teng, shuning uchun `kod.sum(axis=1)` har qatordagi "birlar"ni sanay oladi.
- `kv["holat"].map(tartib)` har bir qiymatni lug'atdagi mos son bilan almashtiradi. Lug'atda yo'q qiymat `NaN` bo'lib qoladi.
- **Kutilayotgan natija:** ustunlar `['tuman_Chilonzor', 'tuman_Sergeli', 'tuman_Yunusobod']`; birinchi qator `[True, False, False]`; har qatorda aynan bitta 1, ya'ni `[1, 1, 1, 1, 1]`; `dtype=int` bilan `[1, 0, 0]`; tartibli kodlash `[1, 2, 0, 1, 2]`.

**Ko'p uchraydigan xatolar:** butun jadvalni `pd.get_dummies(df)` ga berib yuborish. U holda sonli ustunlar o'zgarmaydi, lekin barcha matnli ustunlar, jumladan nishon ham, kodlanib ketishi mumkin. Faqat kerakli ustunni bering. Toifalari juda ko'p ustun (masalan, 5000 xil ko'cha nomi) 5000 ta yangi ustun hosil qiladi, bunday holatda boshqa usullar kerak bo'ladi.

## Ma'lumot sizishi: fit faqat o'qitish qismida

Shu paytgacha median, o'rtacha, standart og'ish, min va max ni butun jadvaldan hisobladik. Haqiqiy loyihada bu xato. 1-mavzudagi qoidani eslang: test to'plami model ko'rmagan ma'lumotni ifodalaydi. Agar standartlashtirish uchun o'rtachani test qatorlarini ham qo'shib hisoblasak, test haqidagi ma'lumot o'qitishga "sizib" o'tadi. Bu [[ma'lumot sizishi|data-leakage]] (data leakage) deyiladi. Uning natijasi: test bahosi haqiqatdan yuqori chiqadi va model real ishga tushgach kutilganidan yomon ishlaydi.

To'g'ri tartib:

1. Ma'lumotni o'qitish va test qismlariga bo'ling.
2. Ishlov beruvchini (`StandardScaler`, `OneHotEncoder` va h.k.) faqat o'qitish qismida `fit` qiling. U o'rtacha, standart og'ish yoki toifalar ro'yxatini shu yerdan o'rganadi.
3. O'rganilgan parametrlar bilan ikkala qismni `transform` qiling.

Bir nechta ustunga turli ishlov berish uchun scikit-learn'da `ColumnTransformer` bor: unga "qaysi ustunlarga qaysi ishlov" ro'yxati beriladi. `OneHotEncoder` esa `pd.get_dummies` ning scikit-learn'dagi o'xshashi, farqi shundaki, u toifalar ro'yxatini `fit` paytida eslab qoladi va testga ham aynan o'sha ustunlarni beradi.

```python try
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler

rng = np.random.default_rng(2)
n = 40
kv = pd.DataFrame({
    "maydon": rng.uniform(35, 120, n).round(),
    "xonalar": rng.integers(1, 5, n),
    "tuman": rng.choice(["Chilonzor", "Sergeli", "Yunusobod"], n),
})
X_tr, X_te = train_test_split(kv, test_size=0.25, random_state=0)

scaler = StandardScaler().fit(X_tr[["maydon"]])
print("scaler o'rgangan o'rtacha:", scaler.mean_.round(2), "| butun jadval o'rtachasi:", round(kv["maydon"].mean(), 2))
tr_z = scaler.transform(X_tr[["maydon"]])
te_z = scaler.transform(X_te[["maydon"]])
print(f"z o'rtachasi: o'qitishda {tr_z.mean():.2f}, testda {te_z.mean():.2f}")

ct = ColumnTransformer([
    ("son", StandardScaler(), ["maydon", "xonalar"]),
    ("toifa", OneHotEncoder(handle_unknown="ignore"), ["tuman"]),
])
ct.fit(X_tr)
print("O'qitish matritsasi:", ct.transform(X_tr).shape, "| test matritsasi:", ct.transform(X_te).shape)
print("Ustun nomlari:", ct.get_feature_names_out().tolist())
```

**Kod izohi:**
- `train_test_split(kv, ...)` jadvalning o'zini ikkiga bo'ladi. Bu yerda nishon yo'q, shuning uchun faqat ikki qism qaytadi.
- `scaler.mean_` scaler `fit` paytida o'rgangan o'rtacha. U 30 ta o'qitish qatoridan olingan va butun 40 qatorli jadval o'rtachasidan farq qiladi.
- Testdagi z o'rtachasi aynan 0 emas. Bu xato emas, aksincha to'g'ri belgi: test o'qitishdagi shkala bilan o'lchanmoqda.
- `ColumnTransformer` ga uchlik ro'yxati beriladi: qadam nomi, ishlov beruvchi va ustunlar. `handle_unknown="ignore"` testda o'qitishda ko'rilmagan tuman uchrasa, xato bermay hamma ustunlarga 0 qo'yadi.
- **Kutilayotgan natija:** scaler o'rtachasi `[79.1]`, butun jadvalniki `78.1`; z o'rtachasi o'qitishda `0.00`, testda `-0.19`; matritsalar `(30, 5)` va `(10, 5)`: 2 ta sonli ustun va 3 ta tuman ustuni; nomlar `son__maydon`, `son__xonalar`, `toifa__tuman_Chilonzor`, `toifa__tuman_Sergeli`, `toifa__tuman_Yunusobod`.

Ishlov beruvchi va modelni bitta obyektga birlashtirish uchun `make_pipeline` ishlatiladi: `make_pipeline(StandardScaler(), model)`. [[Pipeline|pipeline]] `fit` qilinganda har qadam faqat o'qitish ma'lumotidan o'rganadi, `predict` da esa o'rganilgan parametrlarni qo'llaydi. Buni 5-mavzuda keng ishlatamiz.

```quiz
question: Talaba avval StandardScaler().fit_transform(X) qildi, keyin X ni o'qitish va test qismlariga bo'ldi. Bu yerda nima noto'g'ri?
options:
  - Hech narsa, natija bo'linishdan keyin qilingan bilan bir xil
  - Standartlashtirish faqat test qismiga qo'llanishi kerak edi
  - Har bir qismni alohida fit_transform qilish kerak edi
  - Scaler parametrlariga test qatorlari ham ta'sir qildi
answer: D
explain: O'rtacha va standart og'ish test qatorlarini ham qo'shib hisoblandi, bu ma'lumot sizishi. Har qismni alohida fit_transform qilish ham xato, chunki test o'z shkalasi bilan o'lchanib qoladi.
```

## Amaliy topshiriqqa ko'prik: A02

A02 da sizga dataset, bitta sonli ustun va bitta kategorik ustun beriladi. Topshiriq uch qismdan iborat:

1. **Z-score** — "Z-score standartlashtirish va ddof" qadami. Formulani pandas Series ustida yozasiz va shartda aytilgan `ddof` ni aniq ko'rsatasiz. Natija Series bo'lib qolishi va uzunligi jadval bilan bir xil bo'lishi kerak.
2. **Min-max** — "Min-max masshtablash" qadami. Formula, `.min()` va `.max()`.
3. **One-hot** — "Kategorik belgilarni kodlash" qadami. `pd.get_dummies` va `prefix` parametri, ustun nomlari `prefix_qiymat` ko'rinishida.

Qo'shimcha (challenge) qismi "Z-score" qadamidagi `StandardScaler` va `np.allclose` taqqoslashiga, mustaqil ish esa "Ma'lumot sizishi" qadamidagi `ColumnTransformer` ga tayanadi.

Boshlashdan oldin o'zingizni tekshiring:

- Sizning ustuningizda `.std()` va `.std(ddof=0)` farqi qancha? Nega ular teng emas?
- Z-score natijasining o'rtachasi va `ddof=0` bilan standart og'ishi qanday bo'lishi kerak? O'zingiz tekshirib ko'ring.
- Min-max natijasining eng kichik va eng katta qiymati qancha bo'lishi kerak?
- `get_dummies` natijasining har bir qatorida nechta `True` bo'lishi kerak? Buni `.sum(axis=1)` bilan tekshiring.

Ko'rinadigan testlar o'zgaruvchi nomlari va turini tekshiradi, yakuniy ball esa natijangiz mustaqil hisoblangan javob bilan solishtirilgach beriladi. Topshirgandan so'ng kodingiz haqida ikkita savol beriladi, shuning uchun `ddof` ni nega aynan shunday tanlaganingizni tushuntira oling.

## Xulosa va o'z-o'zini tekshirish

**Asosiy fikrlar:**

- Modelga o'tishdan oldin jadval o'lchami, ustun turlari va bo'sh kataklar tekshiriladi.
- Bo'shliqlar tashlab yuboriladi yoki to'ldiriladi. Chetlanuvchi qiymatlari bor sonli ustunda median, matnli ustunda moda xavfsizroq.
- IQR qoidasi shubhali qiymatni topadi, lekin u bilan nima qilishni masala mazmuni hal qiladi.
- Z-score o'rtachani 0, standart og'ishni 1 qiladi. pandas `.std()` sukut bo'yicha `ddof=1`, NumPy va `StandardScaler` esa `ddof=0` ishlatadi.
- Min-max [0, 1] oralig'iga keltiradi, lekin chetlanuvchi qiymatga juda sezgir.
- Tartibsiz toifalar one-hot bilan, tartiblilari tartibni saqlaydigan sonlar bilan kodlanadi.
- Har qanday ishlov beruvchi faqat o'qitish qismida `fit` qilinadi, aks holda ma'lumot sizishi yuz beradi.

**O'zingizni tekshiring:**

1. Jadvalda 10 000 qator va 12 ta bo'sh katak bor. `dropna` yoki `fillna`? Agar 10 000 qatordan 4 000 tasida bo'sh katak bo'lsa-chi?
2. Hamkasbingiz `(x - x.mean()) / x.std()` bilan hisoblagan z-score `StandardScaler` natijasidan biroz farq qildi. Sababini bir gap bilan tushuntiring.
3. "Shahar" ustunida 3 ta qiymat, "ta'lim darajasi" ustunida esa "maktab", "kollej", "bakalavr", "magistr" bor. Har biriga qaysi kodlashni tanlaysiz va nega?

**Keyingi mavzu:** vizualizatsiya va EDA. Tozalangan jadvalni grafiklar, guruhlash va korrelyatsiya orqali "o'qishni" o'rganamiz. Bu qadamda topilgan qonuniyatlar keyin qaysi belgilar va qaysi modelni tanlashni belgilaydi.

**Manbalar:**

- W. McKinney. *Python for Data Analysis*, 3-nashr, O'Reilly, 2022 — 7-bob ("Data Cleaning and Preparation").
- A. Géron. *Hands-On Machine Learning with Scikit-Learn, Keras and TensorFlow*, 3-nashr, O'Reilly, 2022 — 2-bob ("Prepare the Data for Machine Learning Algorithms").
- scikit-learn hujjati: "Preprocessing data" (6.3-bo'lim) va "Common pitfalls and recommended practices" (ma'lumot sizishi).
- pandas hujjati: `DataFrame.std` (`ddof` parametri), `get_dummies`.

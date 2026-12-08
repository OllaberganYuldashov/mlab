# Logistik regressiya

## Tasniflash masalasi

Nishon ustuni uzluksiz son emas, balki chekli toifalar (sinflar) bo'lganda biz [[tasniflash (classification)|classification]] masalasini yechamiz: xat spammi yoki oddiy, kredit qaytariladimi yoki yo'q, o'sma xavflimi yoki xavfsiz. Agar bu masalaga oddiy [[chiziqli regressiyani|linear-regression]] qo'llasak, chiqish `-5` yoki `+12` kabi qiymatlar berib, ehtimol ma'nosini yo'qotadi.

[[Logistik regressiya|logistic-regression]] nomida "regressiya" so'zi bo'lsa-da, aslida eng mashhur va ishonchli **tasniflash** modelidir. U avval belgilarning chiziqli kombinatsiyasini `z = w·x + b` hisoblaydi, so'ng uni `0` va `1` oralig'idagi sinfga tegishlilik **ehtimoliga** aylantiradi.

## Sigmoid funksiyasi

Chiziqli ifoda `z = w·x + b` cheksiz manfiydan cheksiz musbatgacha istalgan qiymat olishi mumkin. Uni aniq `(0, 1)` ehtimol oralig'iga siqish uchun [[sigmoid]] (logistik) funksiya qo'llanadi: `σ(z) = 1 / (1 + e⁻ᶻ)`.

Sigmoidning xossalari juda qulay: `z = 0` bo'lganda `σ(0) = 0.5`; `z` katta musbat bo'lsa qiymat `1` ga yaqinlashadi; `z` katta manfiy bo'lsa `0` ga yaqinlashadi. Shuning uchun chiziqli modelning `w·x + b = 0` tenglamasi ikki sinfni ajratuvchi [[qaror chegarasini|decision-boundary]] hosil qiladi.

```python try
import numpy as np
import matplotlib.pyplot as plt

z = np.linspace(-8, 8, 200)
s = 1 / (1 + np.exp(-z))
plt.plot(z, s, color="#1d4e89", linewidth=2)
plt.axhline(0.5, color="gray", linestyle="--")
plt.axvline(0.0, color="gray", linestyle=":")
plt.xlabel("z = w·x + b")
plt.ylabel("σ(z) — 1-sinf ehtimoli")
plt.title("Sigmoid funksiyasi: 0.5 dan katta — 1-sinf")
```

**Kod izohi:**
- `np.linspace(-8, 8, 200)` — `-8` dan `+8` gacha teng oraliqli 200 ta son massivini qaytaradi.
- `1 / (1 + np.exp(-z))` — har bir `z` qiymatini `(0, 1)` oralig'idagi ehtimolga o'tkazuvchi sigmoid funksiyasini vektor tarzda hisoblaydi.
- `plt.axhline(0.5, ...)` va `plt.axvline(0.0, ...)` — `z = 0` da ehtimol aynan `0.5` bo'lishini ko'rsatuvchi yordamchi chiziqlarni qo'shadi.
- **Kutilayotgan natija:** 0 dan 1 gacha silliq ko'tariluvchi S-simon sigmoid grafigi chiziladi.

## Yo'qotish funksiyasi: Log-Loss

Chiziqli regressiyada [[MSE|mse]] ishlatdik, lekin logistik regressiyada sigmoid sabab MSE qavariq bo'lmay qoladi va optimallashtirish qiyinlashadi. Buning o'rniga [[yo'qotish funksiyasi|loss-function]] sifatida **binaar kross-entropiya (log-loss)** qo'llanadi: `L = -[y·log(p) + (1 - y)·log(1 - p)]`.

Log-loss ning mantiqi juda kuchli: agar haqiqiy sinf `y = 1` bo'lib, model `p = 0.98` desa, jarima deyarli nol; lekin model `p = 0.01` deb ishonch bilan xato qilsa, `-log(0.01)` juda katta jarima beradi. Shuning uchun logistik regressiya nafaqat to'g'ri sinfni topishga, balki yaxshi kalibrlangan ehtimol berishga ham intiladi.

```quiz
question: Logistik regressiya natijasi 0.8 chiqdi. Bu nimani bildiradi?
options:
  - Obyekt 1-sinfga tegishli bo'lish ehtimoli 0.8 (80%)
  - Model aniqligi 80%
  - Nishon qiymati 0.8
answer: A
explain: Sigmoid chiqishi — sinfga tegishlilik ehtimoli.
```

## Modelni o'qitish va standartlash

Amaliyotda ko'krak bezi o'smasini aniqlash (`breast_cancer`) datasetida 30 ta har xil o'lchov birligidagi sonli belgi bor. Logistik regressiya ichki optimizator va L2 [[regulyarizatsiya|regularization]] (`C` parametri) bilan ishlagani uchun belgilarni `StandardScaler` bilan [[standartlash|standardization]] ham o'qitish tezligini, ham optimizator yaqinlashish barqarorligini keskin oshiradi.

`C` parametri regulyarizatsiya kuchiga teskari ishlaydi: `C` kichik bo'lsa regulyarizatsiya kuchli (og'irliklar kichrayadi, model soddaroq), `C` katta bo'lsa regulyarizatsiya kuchsiz. Quyidagi kodda `Pipeline` orqali modelni o'qitib, o'qitish va test to'plamidagi aniqliklarni taqqoslab ko'ring:

```python try
import mlab
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

df = mlab.load("breast_cancer")
X, y = df.drop(columns="diagnosis"), df["diagnosis"]
x_tr, x_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, stratify=y, random_state=0)
model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(x_tr, y_tr)
print("O'qitish aniqligi:", round(model.score(x_tr, y_tr), 3))
print("Test aniqligi:", round(model.score(x_te, y_te), 3))
```

**Kod izohi:**
- `mlab.load("breast_cancer")` — ikki sinfli tibbiy diagnostika datasetini yuklaydi; `"diagnosis"` nishon ustuni.
- `train_test_split(..., stratify=y)` — `benign` va `malignant` ulushini o'qitish hamda test qismlarida bir xil saqlaydi.
- `make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))` — belgilarni standartlab, optimizatsiya yaqinlashishi uchun yetarli iteratsiya (`1000`) bilan logistik regressiyani o'qitadi.
- `model.score(...)` — to'g'ri tasniflangan misollar ulushini ([[accuracy]]) qaytaradi.
- **Kutilayotgan natija:** o'qitish va test aniqliklari bir-biriga yaqin (`~0.96–0.98`) chiqadi.

## Ehtimol va qaror chegarasi (threshold)

`model.predict(X)` sukut bo'yicha `0.5` chegarasidan foydalanadi: ehtimol `≥ 0.5` bo'lsa 1-sinf, aks holda 0-sinf beriladi. Lekin real hayotdagi masalalarda barcha xatolar bir xil narxda emas! Tibbiyotda xavfli o'smani "xavfsiz" deb o'tkazib yuborish xatosi qo'shimcha tekshiruvga yuborish xatosidan ancha og'irroq va xavfliroq.

Shuning uchun `predict_proba` yordamida har bir obyektning sinf ehtimolini olib, [[qaror chegarasini|threshold]] soha talabiga moslab tanlash mumkin. Chegarani `0.5` dan `0.3` ga tushirsak, xavfli holatlar ko'proq ushlanadi ([[recall]] oshadi), ammo buning evaziga soxta signallar (false positive) soni ham ko'payadi.

```python try
import mlab
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

df = mlab.load("breast_cancer")
X, y = df.drop(columns="diagnosis"), df["diagnosis"]
x_tr, x_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, stratify=y, random_state=0)
model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(x_tr, y_tr)
ehtimol = model.predict_proba(x_te)
sinflar = list(model.classes_)
p_xavfli = ehtimol[:, sinflar.index("malignant")]
jami_xavfli = int((y_te == "malignant").sum())
for chegara in (0.7, 0.5, 0.3):
    topildi = int(((p_xavfli >= chegara) & (y_te == "malignant")).sum())
    soxta = int(((p_xavfli >= chegara) & (y_te != "malignant")).sum())
    print(f"chegara {chegara} | topildi: {topildi}/{jami_xavfli} | soxta signal: {soxta}")
```

**Kod izohi:**
- `model.predict_proba(x_te)` — har test misoli uchun barcha sinflar ehtimollaridan iborat 2D massivni qaytaradi (qatorlar yig'indisi `1`).
- `model.classes_` — ustunlar qaysi sinfga tegishli ekanini ko'rsatadi; `sinflar.index("malignant")` xavfli sinf ustuni indeksini topadi.
- `p_xavfli >= chegara` — ehtimolni tanlangan chegara (`0.7`, `0.5`, `0.3`) bilan solishtirib mantiqiy qaror massivini hosil qiladi.
- `topildi` (True Positive) va `soxta` (False Positive) — chegara pasayganda sezgirlik va yolg'on signallar qanday o'zgarishini sanaydi.
- **Kutilayotgan natija:** chegara `0.7` dan `0.3` ga tushgani sari topilgan xavfli holatlar ko'payishi, ammo soxta signallar ham oshishi mumkinligi ko'rinadi.

## Ko'p sinfli tasniflash (Softmax)

Logistik regressiya faqat ikkita sinf bilan cheklanib qolmaydi. Sinflar uchta va undan ko'p bo'lganda (masalan, `iris` dagi uch gul turi yoki 0–9 qo'lyozma raqamlar) sigmoid funksiyasi o'rniga uning ko'p sinfli umumlashmasi — [[softmax]] funksiyasi ishlatiladi: u har bir sinf uchun musbat ehtimol hisoblaydi va barcha sinflar ehtimollari yig'indisi har qator bo'yicha aynan `1` ga teng bo'ladi.

`scikit-learn` dagi `LogisticRegression` ko'p sinfli nishon ustunini o'zi avtomatik taniydi. Quyidagi misolda uchta gul turi uchun model qanday ehtimollar taqsimotini qaytarishini ko'rib chiqing:

```python try
import mlab
from sklearn.linear_model import LogisticRegression

iris = mlab.load("iris")
X_i, y_i = iris.drop(columns="species"), iris["species"]
m = LogisticRegression(max_iter=1000).fit(X_i, y_i)
namunalar = X_i.iloc[[0, 60, 120]]
print("Sinflar tartibi:", list(m.classes_))
print("Bashorat:", list(m.predict(namunalar)))
print("Ehtimollar:\n", m.predict_proba(namunalar).round(3))
```

**Kod izohi:**
- `LogisticRegression(max_iter=1000).fit(X_i, y_i)` — 3 ta sinf bo'lganda ko'p sinfli (Softmax) logistik regressiyani avtomatik o'qitadi.
- `X_i.iloc[[0, 60, 120]]` — uchta sinfdan bittadan namunani ajratib oladi.
- `m.predict(namunalar)` — eng katta ehtimolli sinf nomlarini, `m.predict_proba(namunalar)` esa har sinf uchun ehtimollar jadvalini qaytaradi.
- **Kutilayotgan natija:** uchta namuna mos ravishda 3 xil sinfga ajratiladi va har qatorning ehtimollar yig'indisi `1.0` bo'ladi.

## Interaktiv tajriba: C regulyarizatsiyasi va qaror chegarasi (threshold)

Logistik regressiya har bir nuqta uchun sinf ehtimolini hisoblaydi. `C` regulyarizatsiya kuchini, `threshold` (chegara) esa qaysi ehtimoldan boshlab `1` sinf deb e'lon qilishni belgilaydi.

**Nimaga e'tibor bering:** `threshold` ni `0.5` dan yuqoriga (`0.7–0.8`) va pastga (`0.2–0.3`) surganingizda ajratuvchi chiziq qay tomonga siljishini hamda aniqlik/xatolar qanday o'zgarishini kuzating.

```visual
widget: decision-boundary
title: "Logistik regressiya: C va threshold"
seed: 11
```

```quiz
question: Logistik regressiyada qaror chegarasini (threshold) 0.5 dan 0.8 ga ko'tarsak nima bo'ladi?
options:
  - Model faqat juda ishonchli (ehtimoli >= 0.8) holatlarnigina ijobiy sinf deb belgilaydi
  - Hamma nuqtalar ijobiy sinfga o'tadi
  - Ajratuvchi chegara umuman siljimaydi
answer: A
explain: Chegara ko'tarilganda ijobiy sinf uchun talab kuchayadi — noto'g'ri ijobiy (FP) kamayadi, ammo ayrim haqiqiy ijobiylar (FN) o'tkazib yuborilishi mumkin.
```

## Afzallik va chegaralari

Logistik regressiya ko'plab sanoat tizimlarida (bank skoringi, tibbiy skrining, reklama bosilish ehtimoli) birinchi tayanch model sifatida qo'llanadi: u juda tez o'qitiladi, yaxshi ehtimol beradi va koeffitsiyentlar ishorasi orqali har bir belgi xavfni oshiradimi yoki kamaytiradimi — tushuntirish oson.

Asosiy cheklovi shundaki, uning qaror chegarasi **chiziqli** (tekislik). Agar sinflar halqa yoki yarim oy shaklida murakkab joylashgan bo'lsa, oddiy logistik regressiya yetarli bo'lmaydi — unda polinomial belgilar qo'shish yoki k-NN, daraxt va SVM kabi nochiziqli modellarga o'tish kerak.

```quiz
question: Tasniflash chegarasini 0.5 dan 0.3 ga pasaytirganda odatda nima o'zgaradi?
options:
  - Ko'proq haqiqiy musbat holatlar topiladi, lekin soxta signallar ham ko'payadi
  - Kamroq obyekt 1-sinf deb belgilanadi va soxta signallar yo'qoladi
  - Model ehtimollari o'zi o'zgarib ketadi
answer: A
explain: Pastki chegara 1-sinfga kiritishni osonlashtiradi — recall oshadi, ammo FP (soxta signal) ham ortishi mumkin.
```

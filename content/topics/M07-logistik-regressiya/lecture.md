# Logistik regressiya

## Bu mavzuda nimani o'rganamiz

Bank kredit so'rovini ko'rib chiqayotganda faqat "ha" yoki "yo'q" deyish kamlik qiladi. "Bu mijoz qarzni qaytarmasligi ehtimoli 3%" degan javob ancha foydaliroq: unga qarab foizni belgilash, kafil so'rash yoki rad etish mumkin. Logistik regressiya aynan shunday ishlaydi: u sinfni emas, avval sinf **ehtimolini** beradi. Bu model bank skoringi, tibbiy skrining va spam filtrlarida hanuz birinchi sinab ko'riladigan model.

Mavzu oxirida siz quyidagilarni bajara olasiz:

1. Nega tasniflashda chiziqli regressiya yaramasligini **tushuntirasiz** va sigmoid hamda log-loss qiymatlarini qo'lda **hisoblaysiz**.
2. `stratify`, `StandardScaler` va `LogisticRegression` bilan modelni to'g'ri **o'qitasiz** hamda og'irliklar ishorasini **izohlaysiz**.
3. `predict_proba` natijasidan har qatorning ishonchini va eng ishonchsiz bashoratni **topasiz**, ko'p sinfda softmax qanday ishlashini **tushuntirasiz**.
4. `C` parametrini 5-mavzudagi `alpha` bilan **bog'laysiz** va uni tekshiruv to'plamida **tanlaysiz**.
5. Chegara (threshold) o'zgarganda bashoratlar qanday o'zgarishini **tahlil qilasiz**.

**Oldingi bilim:** 4-mavzu (chiziqli regressiya, gradient tushish), 5-mavzu (overfitting, tekshiruv to'plami, `alpha` bilan regulyarizatsiya), 2-mavzu (standartlashtirish, ma'lumot sizishi).

**Shu mavzuga bog'langan amaliy topshiriq:** A06 "Logistik regressiya".

## Tasniflash: nega chiziqli regressiya yaramaydi

[[Tasniflash|classification]] masalasida nishon son emas, toifa: o'sma xavfli yoki xavfsiz, xat spam yoki oddiy, talaba imtihondan o'tdi yoki yo'q. Ikki sinfni 0 va 1 deb belgilab, 4-mavzudagi [[chiziqli regressiyani|linear-regression]] qo'llash mumkindek tuyuladi. Muammo shundaki, to'g'ri chiziq 0 va 1 oralig'ida qolmaydi.

Misol: talabalar necha soat tayyorlangani va imtihondan o'tgan-o'tmagani. Ishga tushirishdan oldin taxmin qiling: 12 soat tayyorlangan talaba uchun chiziqli regressiya qanday "ehtimol" beradi?

```python try
import numpy as np
from sklearn.linear_model import LinearRegression, LogisticRegression

rng = np.random.default_rng(1)
soat = rng.uniform(0, 10, 40).reshape(-1, 1)
otdi = (soat[:, 0] + rng.normal(0, 1.5, 40) > 5).astype(int)
print("O'tganlar soni:", otdi.sum(), "/", len(otdi))

chiziqli = LinearRegression().fit(soat, otdi)
logistik = LogisticRegression().fit(soat, otdi)
yangi = np.array([[0], [5], [12]])
print("Chiziqli regressiya:", chiziqli.predict(yangi).round(2))
print("Logistik regressiya:", logistik.predict_proba(yangi)[:, 1].round(3))
print("Bashorat qilingan sinf:", logistik.predict(yangi))
```

**Kod izohi:**
- `otdi` nishoni: tayyorgarlik soati va tasodifiy shovqin yig'indisi 5 dan katta bo'lsa 1, aks holda 0. `.astype(int)` mantiqiy qiymatni 0 va 1 ga aylantiradi.
- `LogisticRegression().fit(...)` xuddi `LinearRegression` kabi o'qitiladi. `predict_proba(...)[:, 1]` 1-sinf ehtimolini, `predict` esa sinfning o'zini beradi.
- **Kutilayotgan natija:** 40 talabadan 20 tasi o'tgan. Chiziqli regressiya `[-0.19 0.5 1.46]`, logistik regressiya `[0.002 0.539 1.]`, sinflar `[0 1 1]`.

Manfiy "ehtimol" (−0.19) va 1 dan katta "ehtimol" (1.46) ma'nosiz. [[Logistik regressiya|logistic-regression]] nomida "regressiya" so'zi bo'lsa ham, u tasniflash modeli: chiziqli ifodani hisoblaydi, so'ng uni 0 va 1 oralig'iga siqadi.

```quiz
question: Ikki sinfli masalaga (0 va 1) chiziqli regressiya qo'llandi va bitta obyekt uchun 1.46 chiqdi. Bu natijaning asosiy muammosi nima?
options:
  - 1.46 ni ehtimol deb talqin qilib bo'lmaydi, ehtimol 0 va 1 oralig'ida bo'lishi kerak
  - Chiziqli regressiya hech qachon 1 dan katta qiymat bermaydi, demak kodda xato bor
  - Natija to'g'ri, bu obyekt 146% ehtimol bilan 1-sinfga tegishli
  - Muammo yo'q, faqat belgilarni standartlashtirish kerak
answer: A
explain: To'g'ri chiziq cheksiz davom etadi, shuning uchun uning qiymati 0..1 dan chiqib ketadi. Standartlashtirish bu muammoni hal qilmaydi, faqat qiymatlarni boshqa joyga suradi.
```

## Sigmoid: chiziqdan ehtimolga

Logistik regressiya ikki bosqichda ishlaydi. Avval chiziqli ifoda hisoblanadi: **z = w₁x₁ + w₂x₂ + ... + b**. `z` istalgan son bo'lishi mumkin. So'ng u [[sigmoid]] funksiyasidan o'tkaziladi:

**σ(z) = 1 / (1 + e⁻ᶻ)**

Sigmoid har qanday sonni 0 va 1 orasiga joylaydi. `z` katta musbat bo'lsa natija 1 ga, katta manfiy bo'lsa 0 ga yaqin, `z = 0` da esa aynan 0.5.

**Qo'lda hisoblaymiz** (e ≈ 2.718):

- z = 0: σ = 1 / (1 + 1) = 0.5
- z = 2: e⁻² ≈ 0.135, σ = 1 / 1.135 ≈ 0.881
- z = −2: e² ≈ 7.389, σ = 1 / 8.389 ≈ 0.119

E'tibor bering: σ(2) + σ(−2) = 1. Sigmoid 0.5 atrofida simmetrik.

`z` ning o'z ma'nosi ham bor. p / (1 − p) nisbati **imkoniyatlar nisbati** (odds) deyiladi: p = 0.8 bo'lsa, odds = 4, ya'ni "4 ga 1". Sigmoidni teskari yechsak, **p / (1 − p) = eᶻ** chiqadi. Demak, `z` — imkoniyatlar nisbatining logarifmi (log-odds). Bu og'irliklarni talqin qilishda kerak bo'ladi: belgi bir birlikka oshsa, `z` `w` ga oshadi, odds esa eʷ marta ortadi.

```python try
import matplotlib.pyplot as plt
import numpy as np

def sigmoid(z):
    return 1 / (1 + np.exp(-z))

for z in (-4, -2, 0, 2, 4):
    p = sigmoid(z)
    print(f"z = {z:>2} | σ(z) = {p:.3f} | p / (1 − p) = {p / (1 - p):.3f}")

z = np.linspace(-8, 8, 200)
plt.plot(z, sigmoid(z), linewidth=2)
plt.axhline(0.5, color="gray", linestyle="--")
plt.axvline(0, color="gray", linestyle=":")
plt.xlabel("z = w·x + b")
plt.ylabel("σ(z), 1-sinf ehtimoli")
plt.title("Sigmoid funksiyasi")
```

**Kod izohi:**
- `sigmoid(z)` formulani to'g'ridan-to'g'ri yozadi. `np.exp` massiv bilan ham ishlaydi, shuning uchun bitta son ham, 200 ta son ham berish mumkin.
- `p / (1 - p)` imkoniyatlar nisbati. U eᶻ ga teng chiqishi kerak.
- Grafikda uzuq chiziq p = 0.5 darajasini, nuqtali chiziq z = 0 ni ko'rsatadi.
- **Kutilayotgan natija:** σ qiymatlari `0.018`, `0.119`, `0.500`, `0.881`, `0.982`; odds `0.018`, `0.135`, `1.000`, `7.389`, `54.598` (bular e⁻⁴, e⁻², e⁰, e², e⁴). Grafikda S shaklidagi egri chiziq.

## Log-loss: ishonchli xato qimmatga tushadi

Modelni o'qitish uchun [[yo'qotish funksiyasi|loss-function]] kerak. 4-mavzudagi [[MSE|mse]] o'rniga logistik regressiya **log-loss** (binar kross-entropiya) ishlatadi:

**L = −[y · ln(p) + (1 − y) · ln(1 − p)]**

Bu yerda `p` — 1-sinf ehtimoli. y = 1 bo'lsa formuladan faqat −ln(p) qoladi, y = 0 bo'lsa faqat −ln(1 − p).

**Qo'lda hisoblaymiz.** Haqiqiy sinf y = 1:

- Model p = 0.9 dedi: L = −ln(0.9) ≈ 0.105. Kichik jarima.
- Model p = 0.6 dedi: L = −ln(0.6) ≈ 0.511.
- Model p = 0.1 dedi: L = −ln(0.1) ≈ 2.303. Model ishonch bilan xato qildi, jarima 22 baravar katta.

`p` nolga yaqinlashgan sari −ln(p) cheksizlikka intiladi. Log-loss "bilmayman" degan modelni yengil, "ishonch bilan xato" qilgan modelni og'ir jazolaydi. MSE da esa eng yomon holatda ham jarima 1 dan oshmaydi. Yana bir sabab: sigmoid bilan birga MSE ning yo'qotish yuzasi qavariq bo'lmay qoladi va gradient tushish mahalliy chuqurchalarda tiqilishi mumkin, log-loss da esa yuza qavariq.

```python try
import numpy as np
from sklearn.metrics import log_loss

y = np.array([1, 1, 1, 0])
p = np.array([0.9, 0.6, 0.1, 0.2])
har_biri = -(y * np.log(p) + (1 - y) * np.log(1 - p))
print("Har bir misol jarimasi:", har_biri.round(3))
print(f"O'rtacha (qo'lda): {har_biri.mean():.3f} | sklearn log_loss: {log_loss(y, p):.3f}")
print("Shu misollarda kvadrat xato:", ((y - p) ** 2).round(3))
```

**Kod izohi:**
- `har_biri` formulani to'rtta misolga birdaniga qo'llaydi. Oxirgi misolda y = 0, shuning uchun jarima −ln(1 − 0.2) ga teng.
- `log_loss(y, p)` sklearn dagi tayyor funksiya, u jarimalarning o'rtachasini qaytaradi.
- **Kutilayotgan natija:** jarimalar `[0.105 0.511 2.303 0.223]`, o'rtacha `0.785` (qo'lda ham, `log_loss` da ham). Kvadrat xatolar `[0.01 0.16 0.81 0.04]`.

Uchinchi misolni ikki ustunda solishtiring: kvadrat xato 0.81, log-loss 2.303. Ishonch bilan xato qilgan model log-loss da ancha qattiqroq jazolanadi. Shuning uchun logistik regressiya nafaqat sinfni to'g'ri topishga, balki asosli ehtimol berishga ham o'rganadi.

```quiz
question: Haqiqiy sinf y = 1. Qaysi bashorat eng katta log-loss jarimasini oladi?
options:
  - p = 0.95
  - p = 0.55
  - p = 0.45
  - p = 0.02
answer: D
explain: Jarima −ln(p). p qancha kichik bo'lsa, jarima shuncha katta, −ln(0.02) ≈ 3.91, −ln(0.45) ≈ 0.80. Model 1-sinfni deyarli inkor etgan, ya'ni ishonch bilan xato qilgan.
```

## Modelni o'qitish: stratify, masshtablash va og'irliklar

Endi haqiqiy ma'lumot. `breast_cancer` jadvalidan uchta belgini olamiz: o'smaning eng katta radiusi (`worst_radius`), teksturasi (`worst_texture`) va botiq nuqtalari (`worst_concave_points`). Nishon — `diagnosis` (`benign` yoki `malignant`).

Uchta yangi tafsilot bor.

**Stratifikatsiya.** `train_test_split(..., stratify=y)` sinflar ulushini o'qitish va test qismlarida butun ma'lumotdagidek saqlaydi. Usiz tasodifan testga bir sinf kamroq tushishi mumkin. Ayniqsa kichik datasetda va kam uchraydigan sinfda bu muhim.

**Masshtablash.** Logistik regressiya sukut bo'yicha og'irliklarga jarima qo'shadi (keyingi qadamlarda), optimizator esa gradientga tayanadi. 5-mavzudagi kabi `StandardScaler` faqat o'qitish qismida o'qitiladi.

**Og'irliklar.** O'qitilgan model `coef_` (har belgi uchun `w`) va `intercept_` (`b`) atributlarini saqlaydi. Belgilar standartlashtirilgani uchun og'irliklarni bir-biri bilan solishtirish mumkin: belgi bir standart og'ishga oshsa, log-odds `w` ga oshadi.

```python try
import mlab
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

df = mlab.load("breast_cancer")
belgilar = ["worst_radius", "worst_texture", "worst_concave_points"]
X, y = df[belgilar], df["diagnosis"]
print("Butun ma'lumotda malignant ulushi:", round((y == "malignant").mean(), 3))
for nom, s in (("stratifikatsiyasiz", None), ("stratify=y", y)):
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=4, stratify=s)
    print(f"{nom:<18} | o'qitish: {(y_tr == 'malignant').mean():.3f} | test: {(y_te == 'malignant').mean():.3f}")

scaler = StandardScaler().fit(X_tr)
X_tr_s, X_te_s = scaler.transform(X_tr), scaler.transform(X_te)
model = LogisticRegression(max_iter=1000).fit(X_tr_s, y_tr)
print("Sinflar tartibi:", list(model.classes_))
print("Og'irliklar:", model.coef_.round(2), "| ozod had:", model.intercept_.round(2))
print(f"O'qitish aniqligi: {model.score(X_tr_s, y_tr):.3f} | test aniqligi: {model.score(X_te_s, y_te):.3f}")
print(f"accuracy_score bilan: {accuracy_score(y_te, model.predict(X_te_s)):.3f}")

z = X_te_s[0] @ model.coef_[0] + model.intercept_[0]
print(f"1-test qatori: z = {z:.3f} | σ(z) = {1 / (1 + np.exp(-z)):.3f} | predict_proba: {model.predict_proba(X_te_s[:1])[0].round(3)}")
```

**Kod izohi:**
- Birinchi tsikl bir xil `random_state` bilan ikki marta bo'ladi: stratifikatsiyasiz va `stratify=y` bilan. Tsikldan keyin `X_tr`, `X_te` ikkinchi (stratifikatsiyali) bo'linishdan qoladi.
- `model.classes_` sinflar tartibi. `predict_proba` ustunlari aynan shu tartibda: 0-ustun `benign`, 1-ustun `malignant`. Matnli sinflar alifbo bo'yicha saralanadi.
- `model.score` va `accuracy_score(y_te, model.predict(X_te_s))` bir xil narsani — [[aniqlikni|accuracy]], ya'ni to'g'ri javoblar ulushini hisoblaydi.
- Oxirgi qatorda birinchi test qatori uchun `z = x · w + b` qo'lda hisoblanadi (`@` — skalyar ko'paytma) va sigmoidga beriladi. Natija `predict_proba` ning 1-ustuniga teng bo'lishi kerak.
- **Kutilayotgan natija:** butun ma'lumotda `malignant` ulushi `0.373`; stratifikatsiyasiz `0.385` va `0.336`, `stratify=y` bilan `0.373` va `0.371`. Sinflar `['benign', 'malignant']`, og'irliklar `[[3.68 0.95 2.26]]`, ozod had `[-1.]`. Aniqlik o'qitishda `0.977`, testda `0.944`, `accuracy_score` ham `0.944`. Birinchi test qatori: `z = -3.109`, `σ(z) = 0.043`, `predict_proba` `[0.957 0.043]`.

**Og'irliklarni o'qiymiz.** Uchala og'irlik musbat: radius, tekstura va botiq nuqtalar oshgani sari xavfli o'sma ehtimoli oshadi. `worst_radius` bir standart og'ishga oshsa, odds e³·⁶⁸ ≈ 39.6 marta, `worst_texture` uchun esa e⁰·⁹⁵ ≈ 2.6 marta ortadi. Bunday talqin logistik regressiyani shifokor yoki bank xodimiga tushuntirishni osonlashtiradi.

**Ko'p uchraydigan xatolar:** `predict_proba(X)[:, 1]` ni har doim "musbat sinf" deb o'ylash. 1-ustun `classes_` dagi ikkinchi sinf. Sinflar `"ha"` va `"yo'q"` bo'lsa, alifbo tartibida `"ha"` birinchi turadi va 1-ustun `"yo'q"` ehtimoli bo'ladi.

```quiz
question: Standartlashtirilgan belgilarda o'qitilgan logistik regressiyada bir belgining og'irligi −1.2 chiqdi. Bu nimani bildiradi?
options:
  - Belgi bir standart og'ishga oshsa, 1-sinf imkoniyatlar nisbati taxminan e^1.2 marta kamayadi
  - Belgi bir birlikka oshsa, 1-sinf ehtimoli aynan 1.2 ga kamayadi
  - Bu belgi modelga zarar keltiradi va uni olib tashlash kerak
  - Belgi va nishon orasida hech qanday bog'liqlik yo'q
answer: A
explain: Og'irlik log-odds ga ta'sir qiladi, ehtimolga bevosita emas. Manfiy og'irlik belgi oshganda 1-sinf ehtimoli kamayishini bildiradi. Bu foydali ma'lumot, zarar emas. Ehtimol 1.2 ga kamayishi mumkin emas, u 0..1 oralig'ida.
```

## Ko'p sinf: softmax va predict_proba

Sinflar uchta va undan ko'p bo'lsa, model har bir sinf uchun o'z chiziqli ifodasini hisoblaydi: z₁, z₂, ..., zₖ. So'ng ular [[softmax]] funksiyasi bilan ehtimollarga aylantiriladi:

**pⱼ = eᶻʲ / (eᶻ¹ + eᶻ² + ... + eᶻᵏ)**

Barcha ehtimollar musbat va ularning yig'indisi 1 ga teng. Ikki sinfda softmax sigmoidga aylanadi.

**Qo'lda hisoblaymiz.** Uch sinf, z = (2, 1, 0). e² ≈ 7.389, e¹ ≈ 2.718, e⁰ = 1, yig'indi ≈ 11.107. Ehtimollar: 7.389 / 11.107 ≈ 0.665, 2.718 / 11.107 ≈ 0.245, 1 / 11.107 ≈ 0.090. `predict` eng katta ehtimolli sinfni, ya'ni birinchisini qaytaradi.

`predict_proba` natijasidan ikki foydali son olinadi:

- Har qatorning **eng katta ehtimoli** — model o'z javobiga qanchalik ishonadi. `proba.max(axis=1)` har qator bo'yicha maksimumni beradi.
- **Eng ishonchsiz bashorat** — eng katta ehtimoli eng kichik bo'lgan qator. `argmin()` eng kichik qiymatning o'rnini (0 dan) qaytaradi.

Qo'lda yozilgan raqamlar (`digits`) ma'lumotida tekshiramiz: 8×8 piksel, 64 ta belgi, 10 ta sinf (0 dan 9 gacha).

```python try
import mlab
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

df = mlab.load("digits")
X, y = df.drop(columns="digit"), df["digit"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=0, stratify=y)
scaler = StandardScaler().fit(X_tr)
X_tr_s, X_te_s = scaler.transform(X_tr), scaler.transform(X_te)
model = LogisticRegression(max_iter=1000).fit(X_tr_s, y_tr)
print(f"Test aniqligi: {model.score(X_te_s, y_te):.3f}")

proba = model.predict_proba(X_te_s)
print("proba shakli:", proba.shape, "| birinchi qator yig'indisi:", round(proba[0].sum(), 6))
ishonch = proba.max(axis=1)
print(f"O'rtacha ishonch: {ishonch.mean():.3f}")
i = int(ishonch.argmin())
top2 = np.argsort(proba[i])[::-1][:2]
print(f"Eng ishonchsiz qator: {i} | haqiqiy: {y_te.iloc[i]} | bashorat: {model.predict(X_te_s)[i]}")
print("Eng katta ikki ehtimol:", [(int(model.classes_[j]), round(float(proba[i, j]), 3)) for j in top2])
```

**Kod izohi:**
- `LogisticRegression` nishonda 10 ta sinf borligini o'zi aniqlaydi va softmax bilan o'qitiladi. Kod ikki sinfli holatdagidan farq qilmaydi.
- `proba.shape` — `(test qatorlari, sinflar)`. Har qator yig'indisi 1.
- `ishonch.argmin()` test massividagi **o'rinni** qaytaradi. Shu o'rindagi haqiqiy javobni olish uchun `y_te.iloc[i]` yoziladi: `y_te[i]` esa jadvaldagi asl indeks bo'yicha qidiradi va boshqa qatorni berishi mumkin.
- `np.argsort(...)[::-1][:2]` ehtimollarni kamayish tartibida saralab, eng kattasi ikkitasining ustun raqamini oladi. `model.classes_[j]` ustun raqamini sinf nomiga aylantiradi.
- **Kutilayotgan natija:** test aniqligi `0.969`; `proba` shakli `(450, 10)`, qator yig'indisi `1.0`; o'rtacha ishonch `0.954`. Eng ishonchsiz qator `209`: haqiqiy raqam `8`, bashorat `8`, eng katta ikki ehtimol `8` uchun `0.32` va `5` uchun `0.275`.

Model o'rtacha 95% ishonch bilan javob bergan va aniqligi 97%. Eng ishonchsiz holatda u 8 va 5 orasida ikkilangan: ikkalasining ehtimoli 0.3 atrofida. Bunday qatorlar amalda odamga qayta tekshirishga yuboriladi.

```quiz
question: Uch sinfli model bitta qator uchun predict_proba natijasini [0.2, 0.5, 0.3] berdi, classes_ esa ['a', 'b', 'c']. predict nimani qaytaradi va shu qatorning ishonchi qancha?
options:
  - Sinf b, ishonch 0.5
  - Sinf c, ishonch 0.3, chunki oxirgi ustun eng muhim
  - Sinf a, ishonch 0.2, chunki birinchi ustun asosiy sinf
  - Sinf b, ishonch 1.0, chunki ehtimollar yig'indisi 1
answer: A
explain: predict eng katta ehtimolli ustunni oladi (0.5) va uni classes_ orqali nomga aylantiradi. Ishonch — o'sha eng katta ehtimolning o'zi, proba.max(axis=1).
```

## C parametri: 5-mavzudagi alpha ning teskarisi

5-mavzuda [[regulyarizatsiyani|regularization]] ko'rdik: jami yo'qotish = xato + α · jarima(w). `α` katta bo'lsa og'irliklar kichrayadi va model soddalashadi. `LogisticRegression` da ham shunday jarima bor, u sukut bo'yicha yoqilgan (L2, ya'ni [[Ridge|ridge]] kabi). Faqat uning kuchi `C` bilan beriladi va `C` jarimaga **teskari**:

**C ≈ 1 / α**

- `C` kichik (0.001) → jarima kuchli → og'irliklar nolga yaqin → underfitting xavfi.
- `C` katta (100) → jarima kuchsiz → og'irliklar katta → overfitting xavfi.

**Qo'lda bog'laymiz:** `C = 0.01` taxminan `α = 100` ga, `C = 100` esa `α = 0.01` ga mos. Sukut bo'yicha `C = 1`, ya'ni model doim biroz regulyarizatsiya qilingan. Yangi scikit-learn versiyalarida (1.10 dan boshlab) `LogisticRegression` ga to'g'ridan-to'g'ri `alpha` parametri qo'shilgan va `alpha = 1/C` bir xil natija beradi. Platformadagi versiya va A06 topshirig'i `C` dan foydalanadi.

Optimal `C` ni 5-mavzudagi kabi tekshiruv to'plamida tanlaymiz. Tajriba uchun sun'iy ma'lumot: 60 ta belgidan faqat 5 tasi foydali, qolgani shovqin. Bunday ma'lumotda regulyarizatsiya ayniqsa muhim.

Ishga tushirishdan oldin taxmin qiling: `C` oshgani sari o'qitish aniqligi qanday o'zgaradi? Tekshiruv aniqligi-chi?

```python try
import numpy as np
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

X, y = make_classification(n_samples=300, n_features=60, n_informative=5, n_redundant=0,
                           flip_y=0.05, random_state=5)
X_q, X_test, y_q, y_test = train_test_split(X, y, test_size=0.25, random_state=0, stratify=y)
X_tr, X_val, y_tr, y_val = train_test_split(X_q, y_q, test_size=0.33, random_state=0, stratify=y_q)
scaler = StandardScaler().fit(X_tr)
X_tr_s, X_val_s = scaler.transform(X_tr), scaler.transform(X_val)

val_aniqlik = {}
for C in (0.001, 0.01, 0.1, 1, 10, 100):
    m = LogisticRegression(C=C, max_iter=1000).fit(X_tr_s, y_tr)
    val_aniqlik[C] = m.score(X_val_s, y_val)
    print(f"C = {C:<5} | eng katta |w|: {np.abs(m.coef_).max():5.2f} | o'qitish: {m.score(X_tr_s, y_tr):.3f} | tekshiruv: {val_aniqlik[C]:.3f}")
eng_yaxshi = max(val_aniqlik, key=val_aniqlik.get)

scaler_q = StandardScaler().fit(X_q)
yakuniy = LogisticRegression(C=eng_yaxshi, max_iter=1000).fit(scaler_q.transform(X_q), y_q)
print(f"Tanlangan C: {eng_yaxshi} | yakuniy test aniqligi: {yakuniy.score(scaler_q.transform(X_test), y_test):.3f}")
```

**Kod izohi:**
- `make_classification(..., n_informative=5, flip_y=0.05)` sun'iy tasniflash ma'lumoti: 5 ta foydali belgi, qolgan 55 tasi shovqin, javoblarning 5% tasodifan almashtirilgan.
- Har bir `C` uchun model o'qitish qismida o'qitiladi, aniqlik tekshiruv qismida o'lchanadi va lug'atga yoziladi. `m.coef_` dan eng katta og'irlik moduli olinadi.
- G'olib `C` topilgach, scaler va model o'qitish va tekshiruv qismlari birgalikda (`X_q`) qayta o'qitiladi va test bir marta ochiladi.
- **Kutilayotgan natija:** eng katta og'irlik `0.04` dan `4.98` gacha o'sadi; o'qitish aniqligi `0.780` dan `0.973` gacha o'sadi; tekshiruv aniqligi `0.720`, `0.800`, `0.813`, `0.760`, `0.720`, `0.707` (U shaklining teskarisi). Tanlangan `C = 0.1`, yakuniy test aniqligi `0.787`.

Bu 5-mavzudagi manzaraning o'zi, faqat o'q teskari: u yerda `α` oshganda og'irliklar kichrayardi, bu yerda `C` kamayganda. `C = 100` da model o'qitishda 97% ga yetdi, lekin tekshiruvda eng yomon natijani berdi — shovqinli belgilarga moslashib qoldi.

Tekshiruv to'plamida bor-yo'g'i 75 ta qator bor. Boshqa bo'linishda boshqa `C` tanlanishi mumkin. Bu muammoni keyinroq, cross-validation mavzusida hal qilamiz.

```quiz
question: Logistik regressiyada o'qitish aniqligi 1.000, tekshiruv aniqligi 0.68. C ni qaysi tomonga o'zgartirib ko'rish kerak?
options:
  - C ni oshirish, chunki model hali yetarlicha o'rganmagan
  - C ni kamaytirish, chunki bu overfitting va kuchliroq jarima kerak
  - C ni o'zgartirmasdan max_iter ni oshirish
  - C ni nolga tenglashtirib, regulyarizatsiyani butunlay o'chirish
answer: B
explain: Katta oraliq overfitting belgisi. Jarimani kuchaytirish uchun C kamaytiriladi, chunki C alpha ga teskari. C ni oshirish jarimani yanada kuchsizlantiradi.
```

## Qaror chegarasi va threshold

`predict` sukut bo'yicha qoidani ishlatadi: **p ≥ 0.5 bo'lsa 1-sinf**. p = 0.5 aynan z = 0 da bo'lgani uchun ikki sinfni ajratuvchi [[qaror chegarasi|decision-boundary]] — **w₁x₁ + w₂x₂ + b = 0** tenglamasi. Ikki belgida bu to'g'ri chiziq, ko'p belgida tekislik. Shuning uchun logistik regressiya **chiziqli** klassifikator: sinflar halqa yoki yarim oy shaklida joylashgan bo'lsa, u bitta to'g'ri chiziq bilan ularni ajrata olmaydi.

0.5 majburiy emas. [[Chegarani|threshold]] (threshold) `t` deb belgilasak, qoida **p ≥ t** bo'ladi. Sigmoidni teskari yechib, bu **z ≥ ln(t / (1 − t))** ekanini topamiz.

**Qo'lda hisoblaymiz:**

- t = 0.5: ln(1) = 0, chegara z = 0.
- t = 0.7: ln(0.7 / 0.3) = ln(2.333) ≈ 0.847. Model 1-sinf deyishi uchun z kamida 0.847 bo'lishi kerak, chiziq 1-sinf tomonga suriladi.
- t = 0.3: ln(0.3 / 0.7) ≈ −0.847. Chiziq teskari tomonga suriladi, ko'proq obyekt 1-sinf bo'ladi.

Model o'zgarmaydi, og'irliklar o'sha-o'sha. Faqat chiziq parallel ko'chadi.

```python try
import matplotlib.pyplot as plt
import numpy as np
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression

X, y = make_classification(n_samples=200, n_features=2, n_informative=2, n_redundant=0,
                           class_sep=0.8, random_state=3)
model = LogisticRegression().fit(X, y)
w1, w2 = model.coef_[0]
print(f"Qaror chegarasi: {w1:.2f}·x₁ + {w2:.2f}·x₂ + {model.intercept_[0]:.2f} = 0")

p = model.predict_proba(X)[:, 1]
for t in (0.3, 0.5, 0.7):
    musbat = p >= t
    print(f"chegara {t} | musbat deyilgan: {musbat.sum():>3} | shundan haqiqatan 1: {(musbat & (y == 1)).sum():>3} | "
          f"o'tkazib yuborilgan 1 lar: {(~musbat & (y == 1)).sum():>2}")

xx, yy = np.meshgrid(np.linspace(X[:, 0].min() - 1, X[:, 0].max() + 1, 200),
                     np.linspace(X[:, 1].min() - 1, X[:, 1].max() + 1, 200))
panjara = np.c_[xx.ravel(), yy.ravel()]
pp = model.predict_proba(panjara)[:, 1].reshape(xx.shape)
fig, ax = plt.subplots()
ax.contourf(xx, yy, pp, levels=20, cmap="RdBu_r", alpha=0.4)
ax.contour(xx, yy, pp, levels=[0.3, 0.5, 0.7], colors=["green", "black", "purple"])
ax.scatter(X[:, 0], X[:, 1], c=y, cmap="RdBu_r", edgecolor="k", s=20)
ax.set_xlabel("x₁")
ax.set_ylabel("x₂")
ax.set_title("Chegaralar 0.3 (yashil), 0.5 (qora), 0.7 (binafsha)")
```

**Kod izohi:**
- Ikki belgili sun'iy ma'lumot: grafikda to'liq ko'rinadi. `class_sep=0.8` sinflarni bir-biriga biroz kiritib qo'yadi.
- `musbat = p >= t` har qator uchun `True`/`False` niqob. `(musbat & (y == 1)).sum()` haqiqatan 1 bo'lganlarini, `(~musbat & (y == 1)).sum()` esa 1 bo'lsa ham "0" deyilganlarni sanaydi (`~` — inkor).
- `np.meshgrid` tekislikni 200×200 nuqtali panjara bilan qoplaydi. `np.c_[xx.ravel(), yy.ravel()]` uni ikki ustunli jadvalga aylantiradi, model har bir panjara nuqtasi uchun ehtimol hisoblaydi.
- `contourf` ehtimolni rang bilan bo'yaydi, `contour(..., levels=[0.3, 0.5, 0.7])` esa uchta chegara chizig'ini chizadi. `scatter` nuqtalarni haqiqiy sinf rangida ko'rsatadi.
- **Kutilayotgan natija:** chegara tenglamasi `0.87·x₁ + 3.22·x₂ + 0.25 = 0`. Chegara 0.3 da 114 ta obyekt musbat deyiladi (94 tasi haqiqatan 1, 6 ta 1 o'tkazib yuborilgan), 0.5 da 99 (90, 10), 0.7 da 85 (83, 17). Grafikda uchta parallel chiziq.

Raqamlarni o'qing. Chegara 0.3 ga tushganda kamroq 1 o'tkazib yuborildi (6 ta), lekin 114 − 94 = 20 ta 0 ham "1" deb e'lon qilindi. Chegara 0.7 da soxta signal atigi 2 ta, ammo 17 ta haqiqiy 1 o'tkazib yuborildi. Qaysi chegara yaxshi? Bu xatolarning **narxiga** bog'liq: saraton skriningida o'tkazib yuborilgan bemor qimmatroq, spam filtrida esa muhim xatning spamga tushishi. Bu ikki xil xatoni sanash va solishtirish uchun maxsus metrikalar kerak — keyingi mavzuning asosiy savoli.

**Nimaga e'tibor bering:** vidjetda avval `C` ni o'zgartiring — chiziq og'adi, chunki og'irliklar o'zgaradi. Keyin chegarani 0.5 dan 0.8 ga va 0.2 ga suring — chiziq og'maydi, parallel ko'chadi. Ostidagi aniqlik, precision va recall qanday o'zgaradi? Oxirgi ikkisini keyingi mavzuda batafsil o'rganamiz.

```visual
widget: decision-boundary
title: C va chegara o'zgarganda qaror chizig'i
seed: 11
```

```quiz
question: Logistik regressiyada chegara 0.5 dan 0.7 ga ko'tarildi. Model va qaror chizig'iga nima bo'ladi?
options:
  - Og'irliklar qayta hisoblanadi va chiziq og'adi
  - Og'irliklar o'zgarmaydi, chiziq 1-sinf tomonga parallel suriladi va kamroq obyekt 1 deyiladi
  - Og'irliklar o'zgarmaydi, chiziq 0-sinf tomonga suriladi va ko'proq obyekt 1 deyiladi
  - Hech narsa o'zgarmaydi, chegara faqat predict_proba natijasiga ta'sir qiladi
answer: B
explain: Chegara o'qitishga ta'sir qilmaydi, u faqat ehtimolni sinfga aylantirish qoidasini o'zgartiradi. p ≥ 0.7 sharti z ≥ 0.847 ga teng, ya'ni chiziq 1-sinf tomonga ko'chadi. predict_proba esa umuman o'zgarmaydi.
```

## Amaliy topshiriqqa ko'prik: A06

A06 da sizga dataset (ikki yoki uch sinfli), sinf ustuni, `C` qiymati va `random_state` beriladi. Topshiriqning har qismi shu mavzuning qadamlariga tayanadi:

1. **Model va aniqlik** — "Modelni o'qitish" qadami: `stratify`, `StandardScaler` faqat o'qitish qismida, `LogisticRegression(C=..., max_iter=1000)`, `score`. `C` nima qilishini "C parametri" qadamidan bilasiz.
2. **Ehtimolliklar** — "Ko'p sinf" qadami: `predict_proba`, har qator bo'yicha `max(axis=1)` va uning o'rtachasi. Natijani `float(...)` bilan oddiy songa aylantirish shartda ko'rsatilgan.
3. **Eng ishonchsiz bashorat** — o'sha qadam: `argmin` test massividagi o'rinni beradi. Bashorat qilingan sinfni shu o'rin bo'yicha `predict` natijasidan oling.
4. **Qo'shimcha topshiriq** — bir nechta `C` ni sinab, aniqliklarni lug'atga yozish. "C parametri" qadamidagi lug'at va `max(..., key=...)` usuli. Topshiriqda aniqlik testda o'lchanadi, bu tajriba uchun. Haqiqiy loyihada `C` tekshiruv to'plamida tanlanadi.
5. **Mustaqil topshiriq** — chegaralar va qaror chizig'i grafigi. "Qaror chegarasi va threshold" qadamidagi niqob, `meshgrid`, `contourf` va `scatter` shu yerda kerak. Ikki sinfni ajratishda `df[ustun].isin(ro'yxat)` ishlatiladi: u qiymati ro'yxatda bor qatorlarda `True` beradi.

Boshlashdan oldin o'zingizni tekshiring:

- `scaler.fit` ni qaysi qismda chaqirasiz? `X_test` ga qaysi metod qo'llanadi?
- `iris` da `predict_proba` natijasi nechta ustunli bo'ladi va ustunlar tartibini qayerdan bilasiz?
- `argmin` qaytargan son jadvaldagi asl indeksmi yoki test massividagi o'rinmi?
- `C = 0.01` va `C = 100` modellaridan qaysi birining eng katta ehtimollari o'rtachasi (`confidence`) kichikroq bo'lishini kutasiz? Nega?

Topshirgandan so'ng savollar sizning `C` qiymatingiz va eng ishonchsiz qatoringiz haqida bo'lishi mumkin: u qator nega ishonchsiz ekanini ehtimollarga qarab tushuntira oling.

## Xulosa va o'z-o'zini tekshirish

**Asosiy fikrlar:**

- Logistik regressiya z = w·x + b ni hisoblaydi va sigmoid bilan 0..1 oralig'idagi ehtimolga aylantiradi. `z` — log-odds, og'irlik esa belgi oshganda log-odds qancha o'zgarishini ko'rsatadi.
- Log-loss ishonch bilan qilingan xatoni og'ir jazolaydi, shuning uchun model asosli ehtimol berishga o'rganadi.
- Ko'p sinfda softmax ishlatiladi. `predict_proba` ustunlari `classes_` tartibida, har qator yig'indisi 1. `max(axis=1)` ishonchni, `argmin` eng ishonchsiz qatorning o'rnini beradi.
- `C` jarimaga teskari (C ≈ 1/α): kichik `C` — kuchli regulyarizatsiya. `C` tekshiruv to'plamida tanlanadi.
- Qaror chegarasi chiziqli. Threshold o'qitishni o'zgartirmaydi, faqat chiziqni parallel suradi va ikki xil xato orasidagi muvozanatni o'zgartiradi.

**O'zingizni tekshiring:**

1. Model bitta bemor uchun p = 0.51, boshqasi uchun p = 0.99 berdi. Ikkalasi ham `malignant` deb tasniflandi. Shifokor uchun bu ikki holat bir xilmi? `predict` va `predict_proba` farqini shu misolda tushuntiring.
2. Do'stingiz `C = 1000` bilan o'qitilgan model o'qitishda 100% aniqlikka erishdi deb maqtanmoqda. Unga qanday ikki savol berasiz?
3. Nega threshold ni o'zgartirish modelni qayta o'qitishni talab qilmaydi?

**Keyingi mavzu:** model sifati metrikalari. Threshold misolida ko'rgan ikki xil xatoni — o'tkazib yuborilgan musbat va soxta signalni — confusion matrix bilan sanaymiz, precision, recall, F1 va ROC-AUC bilan o'lchaymiz va chegarani asosli tanlaymiz.

**Manbalar:**

- G. James va boshq. *An Introduction to Statistical Learning*, 2-nashr, Springer, 2021 — 4.2–4.3-bo'limlar (nega chiziqli regressiya emas, logistik regressiya), 4.3.5 (ko'p sinfli logistik regressiya).
- T. Hastie, R. Tibshirani, J. Friedman. *The Elements of Statistical Learning*, 2-nashr, Springer, 2009 — 4.4-bo'lim (Logistic Regression).
- A. Géron. *Hands-On Machine Learning*, 3-nashr, O'Reilly, 2022 — 4-bob ("Logistic Regression", "Softmax Regression").
- scikit-learn hujjati: "Linear Models" — "Logistic regression" bo'limi; `LogisticRegression` API sahifasi.

# Overfitting va regulyarizatsiya

## Yod olish va tushunish

Mashinali o'qitishdagi eng muhim muammolardan biri — modelning yangi ma'lumotga umumlashtira olishi. [[Overfitting|overfitting]] (ortiqcha moslashish) deganda model [[o'qitish to'plamidagi|train-set]] asosiy qonuniyat bilan birga tasodifiy shovqinni ham "yodlab olishi" tushuniladi: natijada o'qitish xatosi deyarli nolga tushadi, lekin [[test to'plamida|test-set]] xato keskin oshib ketadi.

Buning teskarisi — [[underfitting]] (yetarli moslashmaslik). Bunda model haddan tashqari sodda bo'lgani uchun hatto o'qitish ma'lumotidagi asosiy bog'liqlikni ham tuta olmaydi va ham o'qitish, ham test to'plamida yomon natija ko'rsatadi. Haqiqiy muhandisning vazifasi aynan shu ikki chetki holat orasidagi oltin muvozanatni topishdir.

## Polinom darajasi bilan tajriba

Overfitting qanday paydo bo'lishini ko'z bilan ko'rishning eng yaxshi usuli — egri qonuniyatga turli darajadagi [[polinomial modellarni|polynomial-regression]] moslashdir. Pastdagi tajribada sinus to'lqiniga kichik shovqin qo'shamiz va unga 1-, 3- hamda 12-darajali polinomlarni o'qitamiz.

Natijalarni diqqat bilan taqqoslang: 1-darajali to'g'ri chiziq egri shaklni ko'ra olmaydi (underfitting), 12-darajali egri esa har bir shovqinli nuqtadan o'tishga urinib, oraliqlarda keskin tebranadi (overfitting — o'qitish xatosi juda kichik, test xatosi esa katta). 3-darajali model haqiqiy qonuniyatga eng yaqin muvozanatni beradi.

```python try
import numpy as np
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures

rng = np.random.default_rng(1)
x = np.sort(rng.uniform(0, 1, 30)).reshape(-1, 1)
y = np.sin(2 * np.pi * x[:, 0]) + rng.normal(0, 0.2, 30)
x_test = np.sort(rng.uniform(0, 1, 30)).reshape(-1, 1)
y_test = np.sin(2 * np.pi * x_test[:, 0]) + rng.normal(0, 0.2, 30)

grid = np.linspace(0, 1, 200).reshape(-1, 1)
plt.scatter(x, y, s=16, color="black", label="o'qitish")
for daraja in (1, 3, 12):
    m = make_pipeline(PolynomialFeatures(daraja), LinearRegression()).fit(x, y)
    print(f"{daraja}-daraja | o'qitish MSE: {mean_squared_error(y, m.predict(x)):.3f} | test MSE: {mean_squared_error(y_test, m.predict(x_test)):.3f}")
    plt.plot(grid, m.predict(grid), label=f"daraja {daraja}")
plt.ylim(-2, 2)
plt.legend()
```

**Kod izohi:**
- `PolynomialFeatures(daraja)` — kirish `x` dan $x^1, x^2, \dots, x^{\text{daraja}}$ daraja belgilarini yaratadi.
- `make_pipeline(PolynomialFeatures(daraja), LinearRegression()).fit(x, y)` — belgilarni yaratish va chiziqli regressiya o'qitishni bitta zanjirga birlashtiradi.
- `mean_squared_error(y, m.predict(x))` — o'qitish va alohida `x_test` to'plamidagi MSE xatosini solishtirish uchun hisoblaydi.
- `np.linspace(0, 1, 200)` — egri chiziqlarni silliq chizish uchun 200 ta tekis nuqta hosil qiladi.
- **Kutilayotgan natija:** 1-daraja underfitting (ikkalasi ham katta xato), 3-daraja eng muvozanatli, 12-daraja esa overfitting (o'qitish xatosi kichik, test xatosi keskin katta) ekani grafik va sonlarda ko'rinadi.

```quiz
question: O'qitish xatosi juda kichik, test xatosi esa katta. Bu qaysi holat?
options:
  - Underfitting
  - Overfitting
  - Model ideal
answer: B
explain: Model o'qitish to'plamini yod olgan, yangi ma'lumotga umumlashtira olmayapti.
```

## Bias va variance muvozanati

Model xatosini ikki tarkibiy qism orqali tushunish oson: [[bias (siljish) va variance (dispersiya)|bias-variance]]. Yuqori bias — model juda sodda bo'lgani uchun tizimli ravishda xato qilishi (underfitting). Yuqori variance — o'qitish to'plamidagi bir nechta nuqta o'zgarsa ham model keskin o'zgarib ketishi (overfitting).

Model murakkabligini (masalan, polinom darajasini yoki daraxt chuqurligini) oshirganimiz sayin bias kamayadi, ammo variance ortib boradi. Umumiy test xatosi esa U-shaklidagi egri bo'ylab o'zgaradi: avval tushadi, eng yaxshi muvozanat nuqtasiga yetadi, keyin yana ko'tariladi. Maqsad — aynan test xatosi eng past bo'lgan murakkablikni tanlashdir.

## Regulyarizatsiya g'oyasi

Murakkab model shovqinga moslashganda uning `w` koeffitsiyentlari ko'pincha juda katta (minglab, millionlab) musbat va manfiy qiymatlar olib, bir-birini nozik muvozanatlab turadi. [[Regulyarizatsiya|regularization]] bu hodisani jilovlash uchun xato funksiyasiga katta koeffitsiyentlar uchun qo'shimcha "jarima" qo'shadi: `Jami xato = MSE + jarima(w)`. Endi algoritm faqat o'qitish nuqtalariga yaqinlashishni emas, balki og'irliklarni ham ixcham ushlashni o'rganadi.

Jarima kuchi `alpha` (`α`) [[giperparametri|hyperparameter]] bilan boshqariladi. `alpha = 0` bo'lsa oddiy regulyarizatsiyasiz model qoladi; `alpha` oshgan sari koeffitsiyentlar kichrayadi va egri chiziq soddaroq, silliqroq ko'rinish oladi. Juda katta `alpha` esa hamma koeffitsiyentni nolga yaqinlashtirib, underfitting keltirib chiqarishi mumkin.

## Ridge (L2) regulyarizatsiyasi

[[Ridge|ridge]] (L2 regulyarizatsiya) xato funksiyasiga koeffitsiyentlar kvadratlari yig'indisini qo'shadi: `α · Σwⱼ²`. Kvadrat jarima ayniqsa juda katta koeffitsiyentlarni qattiq qisqartiradi, bir-biri bilan kuchli korrelyatsiyalangan belgilar orasida og'irlikni tekis taqsimlaydi, lekin ularni kamdan-kam hollarda aynan nolga aylantiradi. Shu sababli hamma belgilar qisman foydali bo'lganda Ridge juda barqaror natija beradi.

Quyidagi kodda 12-darajali murakkab polinomga to'rtta turli `alpha` qiymati bilan `Ridge` qo'llaymiz. E'tibor bering: to'g'ri tanlangan `alpha` yuqori darajali modeldagi shovqinga moslashishni sezilarli darajada kamaytiradi va test MSE ni keskin yaxshilaydi:

```python try
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures

rng = np.random.default_rng(1)
x = np.sort(rng.uniform(0, 1, 30)).reshape(-1, 1)
y = np.sin(2 * np.pi * x[:, 0]) + rng.normal(0, 0.2, 30)
x_test = np.sort(rng.uniform(0, 1, 30)).reshape(-1, 1)
y_test = np.sin(2 * np.pi * x_test[:, 0]) + rng.normal(0, 0.2, 30)

for alpha in (0.0001, 0.01, 0.1, 1.0):
    m = make_pipeline(PolynomialFeatures(12), Ridge(alpha=alpha)).fit(x, y)
    print(f"alpha = {alpha:<6} | test MSE: {mean_squared_error(y_test, m.predict(x_test)):.3f}")
```

**Kod izohi:**
- `Ridge(alpha=alpha)` — yo'qotish funksiyasiga L2 jarima ($\alpha \sum w_i^2$) qo'shadigan chiziqli regressiya modeli; `alpha` jarima kuchini boshqaradi.
- `make_pipeline(PolynomialFeatures(12), Ridge(alpha=alpha)).fit(x, y)` — 12-darajali polinomni har bir `alpha` qiymatida o'qitadi.
- `mean_squared_error(y_test, m.predict(x_test))` — regulyarizatsiya test xatosini qanchalik pasaytirganini baholaydi.
- **Kutilayotgan natija:** `alpha` juda kichik bo'lganda overfitting saqlanadi, o'rtacha `alpha` (`0.01–0.1`) da test MSE sezilarli pasayadi, juda katta `alpha` da esa model soddalashib xato yana oshadi.

## Lasso (L1) va belgi tanlash

[[Lasso|lasso]] (L1 regulyarizatsiya) esa jarima sifatida koeffitsiyentlar modullari yig'indisini qo'shadi: `α · Σ|wⱼ|`. L1 ning ajoyib xususiyati shundaki, u foydasiz yoki kuchsiz belgilarning koeffitsiyentlarini shunchaki kichraytirib qolmay, **aynan 0 ga** tenglashtiradi.

Shu tariqa Lasso bir vaqtning o'zida ham overfittingni kamaytiradi, ham avtomatik **belgi tanlash (feature selection)** bajaradi. Muhim eslatma: Ridge va Lasso dan oldin belgilarni `StandardScaler` bilan [[standartlash|standardization]] shart, aks holda jarima har xil birlikdagi ustunlarga noteng ta'sir qiladi. Quyidagi kodda `wine` datasetida Lasso nechta belgini nolga tushirishini kuzating:

```python try
import mlab
from sklearn.linear_model import Lasso
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

wine = mlab.load("wine")
X = wine.drop(columns=["alcohol", "cultivar"])
y = wine["alcohol"]
for alpha in (0.01, 0.1, 0.3):
    pipe = make_pipeline(StandardScaler(), Lasso(alpha=alpha, max_iter=5000)).fit(X, y)
    coef = pipe.named_steps["lasso"].coef_
    faol = int((coef != 0).sum())
    print(f"alpha = {alpha:<4} | faol belgilar: {faol}/{len(coef)}")
```

**Kod izohi:**
- `StandardScaler()` — L1 jarima barcha belgilarga adolatli ta'sir qilishi uchun ularni bir xil masshtabga keltiradi.
- `Lasso(alpha=alpha, max_iter=5000)` — L1 regulyarizatsiyali regressiya; muhim bo'lmagan belgilarning og'irligini aynan `0` ga tushiradi.
- `pipe.named_steps["lasso"].coef_` — zanjir ichidagi `Lasso` qadamidan o'rganilgan og'irliklar massivini oladi.
- `int((coef != 0).sum())` — nolga teng bo'lmagan (faol qolgan) belgilar sonini sanaydi.
- **Kutilayotgan natija:** `alpha` oshgani sari faol belgilar soni bosqichma-bosqich kamayib boradi.

## Interaktiv tajriba: polinom darajasi va overfitting

Model murakkabligi (polinom darajasi) oshgani sari u o'qitish nuqtalariga tobora yaqinroq o'tadi, ammo ma'lum chegaradan keyin haqiqiy qonuniyat o'rniga shovqinni yodlab oladi.

**Nimaga e'tibor bering:** darajani `1` dan `9` gacha oshirib boring — `1` da ikkala xato ham yuqori (**underfitting**), o'rtacha darajada (`2–3`) test MSE minimal, yuqori darajada (`7–9`) esa o'qitish MSE pasaysa ham test MSE keskin oshib ketishini (**overfitting**) kuzating.

```visual
widget: poly-fit
title: Polinom darajasi — o'qitish va test MSE
seed: 7
max_degree: 9
```

```quiz
question: Polinom darajasi haddan tashqari oshirilganda o'qitish MSE va test MSE qanday o'zgaradi?
options:
  - Ikkalasi ham birdek nolga tushadi
  - O'qitish MSE pasayadi, ammo test MSE keskin oshib ketadi (overfitting)
  - O'qitish MSE oshadi, test MSE pasayadi
answer: B
explain: Juda murakkab polinom o'qitish nuqtalaridagi shovqinni ham yodlab oladi va yangi (test) nuqtalarda katta xato qiladi.
```

## Overfittingga qarshi amaliy choralar

Regulyarizatsiya — overfittingga qarshi yagona qurol emas. Amaliyotda quyidagi to'rtta chora eng katta samara beradi:
1. **Ko'proq sifatli o'qitish ma'lumoti** yig'ish (shovqin ta'siri o'rtachalanib yo'qoladi).
2. **Modelni soddalashtirish** — ortiqcha belgilarni olib tashlash, polinom darajasi yoki daraxt chuqurligini cheklash.
3. **Ridge / Lasso regulyarizatsiyasi** — `alpha` ni [[cross-validation]] bilan tanlash.
4. [[Ansambl usullari|ensemble]] (masalan, [[Random Forest|random-forest]]) — bir nechta model natijasini birlashtirish orqali dispersiyani kamaytirish.

Keyingi mavzuda aynan `alpha` kabi giperparametrlarni xatosiz tanlash usuli — cross-validation'ni batafsil o'rganamiz.

```quiz
question: Qaysi regulyarizatsiya usuli keraksiz belgilarning koeffitsiyentlarini aynan 0 ga tushirib, belgi tanlash vazifasini ham bajaradi?
options:
  - Ridge (L2)
  - Lasso (L1)
  - Regulyarizatsiyasiz oddiy regressiya
answer: B
explain: L1 jarimasi (α·Σ|w|) kuchsiz belgilarning og'irliklarini aynan 0 ga tenglashtiradi.
```

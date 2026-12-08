# Regressiya

## Regressiya masalasi

[[Nishon|label]] (`y`) sinf emas, balki uzluksiz son qiymat bo'lganda bu masala [[regressiya|regression]] deb ataladi. Hayotiy misollar ko'p: kvartira narxini maydoni va joylashuvidan bashorat qilish, ertangi energiya sarfini hisoblash, hosildorlikni ob-havo ma'lumotlaridan taxmin qilish yoki talabaning yakuniy balini oraliq natijalardan baholash.

Eng sodda va muhim regressiya modeli — [[chiziqli regressiya|linear-regression]]: `y = w·x + b`. Bu yerda `w` (qiyalik) `x` belgisi bir birlikka oshganda `y` o'rtacha qanchaga o'zgarishini bildiradi, `b` ([[siljish|bias]] yoki intercept) esa `x = 0` bo'lganda chiziq `y` o'qini qayerda kesishini ko'rsatadi. Chiziqli model sodda ko'rinsa-da, talqin qilish osonligi va tezligi tufayli ko'plab amaliy loyihalarda asosiy tayanch model sifatida ishlatiladi.

## Chiziqni qo'lda tanlash va xato

Nuqtalar buluti orasidan eng mos to'g'ri chiziqni qanday tanlaymiz? Har bir nuqta uchun haqiqiy qiymat `yᵢ` va chiziq bashorati `ŷᵢ` orasidagi farq **qoldiq (xato)** deyiladi: `eᵢ = yᵢ - ŷᵢ`. Ayrim xatolar musbat, ayrimlari manfiy bo'lgani uchun ularni shunchaki qo'shsak, bir-birini yo'qotib qo'yadi.

Shuning uchun xatolarning kvadratini olib o'rtachasini hisoblaymiz — bu [[MSE (o'rtacha kvadrat xato)|mse]]: `MSE = (1/n) · Σ(yᵢ - ŷᵢ)²`. Kvadratga oshirish ikki foyda beradi: hamma xatolar musbat bo'ladi va katta xatolar kichiklariga qaraganda ko'proq jazolanadi. **Nimaga e'tibor bering:** `w` va `b` slayderlarini o'zgartirganda qaysi parametr chiziqning burchagini, qaysi biri esa balandligini siljitishini va MSE minimumiga qanday yaqinlashishini kuzating.

```visual
widget: line-fit
title: Chiziqni nuqtalarga moslash
points:
  - [1, 2.1]
  - [2, 3.9]
  - [3, 6.2]
  - [4, 7.8]
  - [5, 10.1]
  - [6, 12.2]
```

```quiz
question: Chiziqli regressiyada w (qiyalik) slayderini o'zgartirish grafikda nimani o'zgartiradi?
options:
  - Chiziqning og'ish burchagini
  - Nuqtalarning joylashuvini
  - Faqat o'qlar nomini
answer: A
explain: y = w·x + b tenglamasida w chiziqning qiyaligini (burchagini), b esa y-o'qi bo'yicha yuqoriga-pastga siljishini boshqaradi.
```

## Gradient tushish: xato minimumini topish

Katta ma'lumotlarda analitik formula o'rniga ko'pincha [[gradient tushish (Gradient Descent)|gradient-descent]] ishlatiladi: model boshlang'ich nuqtadan [[yo'qotish funksiyasi|loss-function]] kamayadigan yo'nalishda qadamma-qadam pastga tushadi. Har qadamning kattaligini [[o'rganish tezligi|learning-rate]] (`lr`) belgilaydi.

**Nimaga e'tibor bering:** avval kichik (`0.05`) va o'rtacha (`0.25`) o'rganish tezligida nuqta minimumga qanday silliq tushishini, so'ng juda katta `lr` (masalan `1.0` dan yuqori) qo'yganda nuqta minimumdan sakrab uzoqlashib ketishini kuzating.

```visual
widget: gradient-descent
title: Gradient tushish va o'rganish tezligi
start_x: -3.0
lr: 0.2
steps: 15
```

```quiz
question: Gradient tushishda o'rganish tezligi (lr) haddan tashqari katta tanlansa nima sodir bo'ladi?
options:
  - Nuqta doimo birinchi qadamda aniq minimumga tushadi
  - Qadamlar minimumdan oshib sakraydi va yo'qotish hatto oshib ketishi mumkin
  - O'rganish tezligi natijaga ta'sir qilmaydi
answer: B
explain: Juda katta qadam minimum chuqurligidan o'tib ketadi, natijada jarayon tebranadi yoki uzoqlashadi.
```

## Eng kichik kvadratlar usuli

Qo'lda slayder surish bitta belgida tushunish uchun qiziqarli, lekin o'nlab belgi va minglab qator bo'lganda buning amaliy iloji yo'q. Chiziqli regressiyada MSE ni minimal qiladigan `w` va `b` parametrlarini topishning aniq analitik matematik formulasi bor — bu **eng kichik kvadratlar usuli (OLS)** deyiladi. `scikit-learn` kutubxonasidagi `LinearRegression` sinfi shu hisobni bir satr kodda bajaradi.

Model o'qitilgach, topilgan qiyaliklar `model.coef_` atributida, siljish esa `model.intercept_` atributida saqlanadi. Quyidagi kodda sun'iy uy narxlari misolida model haqiqiy qonuniyatni (`w = 2.5`, `b = 40`) shovqin ostida qanchalik aniq tiklay olishini tekshirib ko'ring:

```python try
import numpy as np
from sklearn.linear_model import LinearRegression

rng = np.random.default_rng(0)
x = rng.uniform(30, 150, 60).reshape(-1, 1)
y = 2.5 * x[:, 0] + 40 + rng.normal(0, 15, 60)
model = LinearRegression().fit(x, y)
print("Topilgan w =", model.coef_[0].round(2), "| b =", round(model.intercept_, 2))
print("100 m² uy narxi bashorati:", model.predict([[100]]).round(1))
```

**Kod izohi:**
- `np.random.default_rng(0)` — bir xil natija beruvchi tasodifiy sonlar generatorini yaratadi.
- `rng.uniform(30, 150, 60).reshape(-1, 1)` — `30..150` oralig'ida 60 ta maydon qiymatini `(60, 1)` matritsaga o'giradi; `rng.normal(0, 15, 60)` esa haqiqiy chiziqqa normal shovqin qo'shadi.
- `LinearRegression().fit(x, y)` — eng kichik kvadratlar usuli bilan `coef_` (`w`) va `intercept_` (`b`) parametrlarini topadi.
- `model.predict([[100]])` — 100 m² uy uchun bashorat massivini qaytaradi.
- **Kutilayotgan natija:** asl `w=2.5, b=40` ga yaqin koeffitsiyentlar va taxminan `290` atrofidagi bashorat chop etiladi.

## Regressiya sifatini baholash

Modelni o'qitgach, uning qanchalik yaxshi ishlashini test to'plamida raqamli metrikalar bilan baholaymiz:

- [[MAE (o'rtacha absolyut xato)|mae]]: xatolar modullarining o'rtachasi — tushunish eng oson va chetlanuvchilarga kamroq sezgir.
- MSE va [[RMSE|rmse]]: RMSE = `√MSE` bo'lib, nishon bilan bir xil o'lchov birligida (masalan, million so'm yoki gradus) chiqadi va katta xatolarni qattiqroq jazolaydi.
- [[R² (determinatsiya koeffitsiyenti)|r2-score]]: model nishon o'zgaruvchanligining qancha ulushini tushuntirishini ko'rsatadi. `1` — mukammal moslik, `0` — doim o'rtacha qiymatni aytadigan sodda model darajasi, manfiy qiymat esa o'rtachadan ham yomon natija.

```python try
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

rng = np.random.default_rng(0)
x = rng.uniform(30, 150, 60).reshape(-1, 1)
y = 2.5 * x[:, 0] + 40 + rng.normal(0, 15, 60)
x_tr, x_te, y_tr, y_te = train_test_split(x, y, test_size=0.25, random_state=0)
m = LinearRegression().fit(x_tr, y_tr)
bashorat = m.predict(x_te)
print("MAE:", round(mean_absolute_error(y_te, bashorat), 2))
print("RMSE:", round(np.sqrt(mean_squared_error(y_te, bashorat)), 2))
print("R²:", round(r2_score(y_te, bashorat), 3))
```

**Kod izohi:**
- `train_test_split(..., test_size=0.25, random_state=0)` — 60 ta nuqtaning 15 tasini test, 45 tasini o'qitish to'plamiga ajratadi.
- `mean_absolute_error(y_te, bashorat)` — o'rtacha mutlaq xatoni (`MAE`), `np.sqrt(mean_squared_error(...))` — ildiz o'rtacha kvadrat xatoni (`RMSE`) hisoblaydi.
- `r2_score(y_te, bashorat)` — model ma'lumotdagi o'zgaruvchanlikning qancha ulushini tushuntirganini (`R²`) qaytaradi.
- **Kutilayotgan natija:** `MAE` va `RMSE` shovqin darajasi (`~15`) atrofida, `R²` esa `0.95` dan yuqori chiqadi.

```quiz
question: Test to'plamida R² = 0 chiqdi. Bu nimani anglatadi?
options:
  - Model mukammal
  - Model har doim o'rtacha qiymatni aytgandek yaxshi — foydasi yo'q
  - Model har doim noto'g'ri belgi bilan bashorat qiladi
answer: B
explain: R² = 0 — model nishonning o'rtachasini bashorat qilishdan yaxshi emas.
```

## Ko'p belgili regressiya

Real masalalarda nishon odatda bitta emas, bir nechta belgiga bog'liq bo'ladi. Masalan, uy narxi faqat maydonga emas, xonalar soni, qavat va ta'mir holatiga ham bog'liq. Bunday hollarda model ko'p belgili chiziqli ko'rinish oladi: `y = w₁x₁ + w₂x₂ + … + wₖxₖ + b`.

Har bir `wⱼ` koeffitsiyent qolgan barcha belgilar o'zgarmas qolganda `xⱼ` bir birlikka oshsa `y` qanchaga o'zgarishini bildiradi. E'tibor bering: belgilar turli birliklarda bo'lsa, koeffitsiyentlarni to'g'ridan-to'g'ri solishtirib "qaysi belgi muhimroq" deb bo'lmaydi — avval standartlash kerak. Quyida `wine` datasetida uchta belgidan spirt darajasini bashorat qilamiz:

```python try
import mlab
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

wine = mlab.load("wine")
X = wine[["color_intensity", "proline", "total_phenols"]]
y = wine["alcohol"]
x_tr, x_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=0)
m = LinearRegression().fit(x_tr, y_tr)
print("Koeffitsiyentlar:", dict(zip(X.columns, m.coef_.round(4))))
print("O'qitish R²:", round(m.score(x_tr, y_tr), 3), "| Test R²:", round(m.score(x_te, y_te), 3))
```

**Kod izohi:**
- `wine[["color_intensity", "proline", "total_phenols"]]` — 3 ta belgi ustunidan ko'p o'lchovli `X` jadvalini tuzadi; `y` esa `alcohol` nishoni.
- `LinearRegression().fit(x_tr, y_tr)` — har bir belgi uchun alohida og'irlik (`m.coef_`) o'rganadi.
- `dict(zip(X.columns, m.coef_.round(4)))` — har bir belgi nomini uning koeffitsiyenti bilan lug'atga birlashtiradi.
- `m.score(...)` — o'qitish va test to'plamidagi $R^2$ qiymatlarini qaytaradi.
- **Kutilayotgan natija:** uchta belgining og'irliklari hamda o'qitish va test $R^2$ ko'rsatkichlari (`~0.5–0.6` atrofida) chop etiladi.

## Qoldiqlar tahlili

Yaxshi chiziqli model faqat yuqori `R²` bilan emas, balki **qoldiqlar (residuals)** ko'rinishi bilan ham tekshiriladi. Qoldiq — bu `y - ŷ`. Agar haqiqiy bog'liqlik chiziqli bo'lsa, qoldiqlar nol atrofida hech qanday aniq naqshsiz, tasodifiy bulut kabi tarqalishi kerak.

Agar qoldiqlar grafikda egri yoy (masalan, U-shakl) hosil qilsa, demak ma'lumotda chiziqli bo'lmagan bog'liqlik bor va oddiy to'g'ri chiziq yetarli emas. Agar nuqtalar bir tomonda zich, ikkinchi tomonda keng yoyilgan bo'lsa, xato kattaligi o'zgarib bormoqda. Quyidagi grafikda model qoldiqlarini ko'zdan kechiring:

```python try
import matplotlib.pyplot as plt
import mlab
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

wine = mlab.load("wine")
X = wine[["color_intensity", "proline", "total_phenols"]]
y = wine["alcohol"]
x_tr, x_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=0)
m = LinearRegression().fit(x_tr, y_tr)
pred = m.predict(x_te)
qoldiq = y_te - pred
plt.scatter(pred, qoldiq, color="#3a6ea5", s=22)
plt.axhline(0, color="gray", linestyle="--")
plt.xlabel("Bashorat qilingan spirt darajasi")
plt.ylabel("Qoldiq (haqiqiy - bashorat)")
plt.title("Test to'plamida qoldiqlar taqsimoti")
```

**Kod izohi:**
- `qoldiq = y_te - pred` — har test misoli uchun haqiqiy qiymat va bashorat orasidagi xatoni (qoldiqni) hisoblaydi.
- `plt.scatter(pred, qoldiq, ...)` — gorizontal o'qqa bashoratni, vertikal o'qqa esa qoldiqni chizadi.
- `plt.axhline(0, color="gray", linestyle="--")` — nol xato chizig'ini qo'shadi (ideal holatda nuqtalar shu chiziq atrofida tekis sochiladi).
- **Kutilayotgan natija:** nol chizig'ining yuqori va pastida tarqalgan qoldiqlar nuqtali grafigi chiqadi.

## Chiziqli regressiya chegaralari

Chiziqli regressiya bir nechta muhim farazlarga tayanadi: kirish va chiqish orasida chiziqli aloqa borligi, katta chetlanuvchi nuqtalar chiziqni o'ziga tortib ketmasligi hamda belgilar bir-birini aynan takrorlamasligi (**multikollinearlik** yo'qligi). Agar ikki belgi deyarli bir xil ma'lumot bersa, koeffitsiyentlar beqaror bo'lib qoladi.

Ma'lumot egri chiziq bo'ylab joylashgan bo'lsa, belgilardan darajali hadlar (`x²`, `x³`) qo'shish — ya'ni [[polinomial regressiya|polynomial-regression]] yordam beradi. Lekin daraja haddan tashqari oshib ketsa, model shovqinni yodlab olishi mumkin. Keyingi mavzuda aynan shu [[overfitting]] muammosi va [[regulyarizatsiyani|regularization]] o'rganamiz.

```quiz
question: Qoldiqlar (residuals) grafigida nuqtalar tasodifiy tarqalish o'rniga aniq egri U-shakl hosil qilsa, bu nimadan darak beradi?
options:
  - Model ma'lumotga mukammal mos kelgan
  - Ma'lumotda chiziqli bo'lmagan bog'liqlik bor va oddiy to'g'ri chiziq yetarli emas
  - Test to'plamida nuqtalar juda ko'p
answer: B
explain: Yaxshi chiziqli modelda qoldiqlar 0 atrofida naqshsiz tarqaladi; egri naqsh nochiziqli bog'liqlikni ko'rsatadi.
```

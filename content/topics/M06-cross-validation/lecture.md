# Cross-validation

## Bitta bo'linish nega yetarli emas?

Model sifatini tekshirish uchun odatda ma'lumotni bitta `train_test_split` bilan [[o'qitish|train-set]] va [[test|test-set]] qismlariga bo'lamiz. Lekin bu yondashuvda muhim zaiflik bor: qaysi misollar testga tushishi tasodifga (`random_state`) bog'liq. Agar test to'plamiga tasodifan "oson" misollar tushsa, aniqlik haqiqatdan balandroq chiqadi; "qiyin" va chegaraviy misollar tushsa — sezilarli darajada pastroq ko'rinadi.

Ayniqsa yuzlab qatorli kichik va o'rta datasetlarda bitta bo'linish natijasi 5–10 foizgacha tebranishi mumkin, shuning uchun bitta tasodifiy son asosida qaysi model yaxshiroq deb qaror chiqarish xavflidir. Quyidagi kodda `iris` datasetini besh xil `random_state` bilan bo'lib, aniqlik qanchalik o'zgarishini o'zingiz ko'ring:

```python try
import mlab
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier

df = mlab.load("iris")
X, y = df.drop(columns="species"), df["species"]
for seed in range(5):
    x_tr, x_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=seed)
    aniqlik = KNeighborsClassifier(15).fit(x_tr, y_tr).score(x_te, y_te)
    print(f"seed = {seed} | test aniqligi: {aniqlik:.3f}")
```

**Kod izohi:**
- `range(5)` — `random_state` qiymatini `0` dan `4` gacha o'zgartirib 5 xil tasodifiy bo'linishni sinaydi.
- `train_test_split(X, y, test_size=0.2, random_state=seed)` — ma'lumotning 20% ini testga ajratadi.
- `KNeighborsClassifier(15).fit(x_tr, y_tr).score(x_te, y_te)` — `k=15` li k-NN modelini o'qitib test aniqligini (`0..1`) qaytaradi.
- **Kutilayotgan natija:** bitta modelning o'zi turli bo'linishlarda turlicha aniqlik berishi (bitta split ishonchsiz ekani) ko'rinadi.

## k-fold cross-validation qanday ishlaydi?

Tasodifiy "omad" ta'sirini kamaytirish uchun [[k-fold cross-validation|cross-validation]] (k-bo'lakli kesishgan tekshiruv) qo'llanadi. Ma'lumot teng `k` ta bo'lakka (fold) ajratiladi. Keyin `k` marta tajriba o'tkaziladi: har safar bitta bo'lak [[tekshiruv (validation)|validation-set]] uchun olib qo'yiladi, qolgan `k - 1` bo'lakda esa model o'qitiladi.

Shunday qilib har bir misol aynan bir marta tekshiruv to'plamida qatnashadi. Yakuniy sifat bitta son emas, balki `k` ta bahoning o'rtachasi ± [[standart og'ishi|standard-deviation]] sifatida beriladi. Odatda `k = 5` yoki `k = 10` tanlanadi: hisob vaqti ham maqbul, baho ham barqaror bo'ladi.

```python try
import mlab
from sklearn.model_selection import cross_val_score
from sklearn.neighbors import KNeighborsClassifier

df = mlab.load("iris")
X, y = df.drop(columns="species"), df["species"]
baholar = cross_val_score(KNeighborsClassifier(15), X, y, cv=5)
print("5 ta bo'lak baholari:", baholar.round(3))
print(f"O'rtacha: {baholar.mean():.3f} ± {baholar.std():.3f}")
```

**Kod izohi:**
- `cross_val_score(KNeighborsClassifier(15), X, y, cv=5)` — ma'lumotni 5 ta teng bo'lakka bo'lib, har bir bo'lakni navbat bilan tekshiruvga olib 5 ta aniqlik bahosidan iborat NumPy massivini qaytaradi.
- `baholar.mean()` va `baholar.std()` — 5 ta bahoning o'rtacha qiymati hamda tarqalishini (barqarorligini) hisoblaydi.
- **Kutilayotgan natija:** 5 ta alohida bo'lak aniqligi va ularning umumiy `o'rtacha ± std` ko'rsatkichi (`~0.967`) chop etiladi.

## Stratifikatsiya (Stratified k-fold)

Oddiy k-fold ma'lumotni ketma-ket yoki tasodifiy bo'laklarga ajratsa, ayrim bo'lakda biror sinf juda kam yoki umuman bo'lmay qolishi mumkin (ayniqsa [[sinflar nomutanosib|class-imbalance]] bo'lganda). Masalan, `iris` jadvali sinflar bo'yicha tartiblangan: uni aralashtirmasdan 3 bo'lakka bo'lsak, har bo'lakka faqat bitta gul turi tushadi!

**Stratified k-fold** har bir bo'lakda sinflar ulushi butun datasetdagidek bir xil saqlanishini kafolatlaydi. Yaxshi yangilik: `scikit-learn` dagi `cross_val_score` va `GridSearchCV` tasniflash modellari uchun `cv=5` berilganda avtomatik ravishda **StratifiedKFold** dan foydalanadi. Regressiyada esa oddiy `KFold` ishlatiladi.

## O'qitish, tekshiruv va test uchligi

Ko'p yangi boshlovchilar qiladigan jiddiy xato — model parametrlarini (masalan, `k` yoki `alpha` ni) test to'plamidagi natijaga qarab tanlashdir. Agar test to'plami tanlov jarayonida qatnashsa, u endi "ko'rmagan" ma'lumot bo'lmay qoladi va yakuniy baho haqiqatdan haddan tashqari optimistik chiqadi.

To'g'ri muhandislik yondashuvi: avval butun ma'lumotdan **yakuniy test to'plamini** alohida qulflab olib qo'yamiz (masalan, 20–25%). Qolgan o'qitish qismida esa cross-validation yordamida modellarni xolis solishtiramiz va giperparametrlarni tanlaymiz. Eng oxirida faqat g'olib modelni o'sha tegilmagan test to'plamida bir marta baholaymiz.

```quiz
question: Giperparametrni (masalan, k) qaysi ma'lumot bo'yicha tanlash to'g'ri?
options:
  - Test to'plamidagi natija bo'yicha
  - O'qitish to'plamidagi cross-validation bo'yicha
  - Butun datasetdagi aniqlik bo'yicha
answer: B
explain: Test to'plami faqat yakuniy baho uchun; u tanlovga aralashsa, baho haddan tashqari optimistik bo'ladi.
```

## Giperparametr tanlash: GridSearchCV

**Parametrlar** (masalan, chiziqli regressiyadagi `w` va `b`) o'qitish paytida ma'lumotdan avtomatik hisoblab topiladi. [[Giperparametrlar|hyperparameter]] (masalan, k-NN dagi `n_neighbors`, Ridge dagi `alpha`, daraxtdagi `max_depth`) esa o'qitishdan oldin dasturchi tomonidan beriladigan tashqi sozlamalardir.

[[GridSearchCV|grid-search]] berilgan barcha giperparametr variantlarini cross-validation orqali birma-bir sinab chiqadi va eng yuqori o'rtacha CV bahosini bergan kombinatsiyani tanlaydi (parametrlar juda ko'p bo'lganda [[Random Search|random-search]] — `RandomizedSearchCV` tezroq ishlaydi). So'ng u `refit=True` (standart holat) tufayli eng yaxshi parametrlar bilan modelni butun o'qitish to'plamida qayta o'qitib, darhol bashoratga tayyor holda qaytaradi.

```python try
import mlab
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.neighbors import KNeighborsClassifier

df = mlab.load("iris")
X, y = df.drop(columns="species"), df["species"]
x_tr, x_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, stratify=y, random_state=0)
qidiruv = GridSearchCV(KNeighborsClassifier(), {"n_neighbors": [1, 3, 5, 9, 15, 25]}, cv=5).fit(x_tr, y_tr)
print("Eng yaxshi k:", qidiruv.best_params_, "| CV aniqlik:", round(qidiruv.best_score_, 3))
print("Yakuniy test aniqligi:", round(qidiruv.score(x_te, y_te), 3))
```

**Kod izohi:**
- `train_test_split(..., stratify=y)` — har ikki to'plamda sinflar nisbatini saqlab qolgan holda yakuniy test qismini ajratadi.
- `GridSearchCV(KNeighborsClassifier(), {"n_neighbors": [...]}, cv=5)` — berilgan har bir `k` qiymatini faqat o'qitish qismida 5-fold CV bilan sinab, eng yaxshisini tanlaydi.
- `qidiruv.best_params_` va `qidiruv.best_score_` — eng yuqori CV natija bergan giperparametr va uning o'rtacha bahosini qaytaradi.
- `qidiruv.score(x_te, y_te)` — eng yaxshi modelni ilgari ko'rilmagan test to'plamida yakuniy baholaydi.
- **Kutilayotgan natija:** tanlangan eng yaxshi `n_neighbors`, CV aniqligi va unga yaqin yakuniy test aniqligi chiqadi.

## Ma'lumot sizishi (data leakage) va Pipeline

Cross-validation bilan ishlashda eng keng tarqalgan va sezilmas yashirin xato — [[ma'lumot sizishi (data leakage)|data-leakage]]. Agar siz `StandardScaler().fit_transform(X)` yoki bo'sh qiymatlarni to'ldirishni `cross_val_score` dan oldin butun `X` ustida bajarsangiz, tekshiruv bo'lagining o'rtachasi va standart og'ishi o'qitish qismiga aralashib ketadi va baho sun'iy ravishda oshadi.

Buning yagona ishonchli yechimi — barcha ishlov berish qadamlari va modelni bitta [[Pipeline|pipeline]] ichiga joylashtirishdir. Shunda `cross_val_score` har bir bo'lakda `StandardScaler` ni faqat o'sha bo'lakning o'qitish qismida o'qitib, tekshiruv qismiga faqat `transform` qo'llaydi.

```python try
import mlab
from sklearn.model_selection import cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

wine = mlab.load("wine")
Xw, yw = wine.drop(columns="cultivar"), wine["cultivar"]
pipe = make_pipeline(StandardScaler(), KNeighborsClassifier(9))
print("Pipeline bilan 5-fold CV:", round(cross_val_score(pipe, Xw, yw, cv=5).mean(), 3))
```

**Kod izohi:**
- `make_pipeline(StandardScaler(), KNeighborsClassifier(9))` — standartlashtirish va k-NN modelini bitta obyektga birlashtiradi.
- `cross_val_score(pipe, Xw, yw, cv=5)` — har bir fold ichida `StandardScaler` ni faqat o'qitish bo'lagida `fit` qilib, tekshiruv bo'lagiga `transform` qo'llaydi (ma'lumot sizishini oldini oladi).
- `.mean()` — 5 ta fold bo'yicha o'rtacha aniqlikni qaytaradi.
- **Kutilayotgan natija:** `wine` datasetida `0.95` dan yuqori halol CV aniqligi chop etiladi.

## Interaktiv tajriba: nima uchun faqat o'qitish xatosiga ishonib bo'lmaydi?

Cross-validation giperparametrlarni (masalan, model murakkabligini) faqat o'qitish natijasiga emas, balki model ko'rmagan tekshiruv qismidagi xatoga qarab tanlash imkonini beradi.

**Nimaga e'tibor bering:** slayderni surib, faqat o'qitish MSE ga qarasangiz eng katta daraja eng yaxshi ko'rinishini, ammo test/tekshiruv MSE eng kichik bo'ladigan daraja ancha sodda ekanini solishtiring.

```visual
widget: poly-fit
title: O'qitish xatosi va tekshiruv xatosi farqi
seed: 21
max_degree: 8
```

```quiz
question: Model giperparametrini tanlashda qaysi ko'rsatkichga tayanish to'g'ri?
options:
  - Faqat o'qitish to'plamidagi eng kichik xatoga
  - Cross-validation (tekshiruv bo'laklari) bo'yicha o'rtacha natijaga
  - Eng ko'p parametrli modelga
answer: B
explain: O'qitish xatosi murakkab modellarda har doim kichrayadi; haqiqiy umumlashtirish qobiliyatini faqat tekshiruv/CV baholaydi.
```

## Qaysi CV turini qachon tanlash kerak?

Har bir ma'lumot turi o'ziga mos tekshiruv sxemasini talab qiladi, aks holda yashirin ma'lumot sizishi yuzaga kelishi mumkin:
- **Tasniflash:** `StratifiedKFold(5)` yoki `10` — har bo'lakda sinflar nisbatini aniq saqlaydi.
- **Regressiya:** oddiy `KFold(5, shuffle=True, random_state=0)` — tartiblangan jadvalda bo'laklar bir xil taqsimlanishi uchun `shuffle=True` berish juda muhim.
- **Vaqt qatorlari:** kelajak ma'lumoti o'tmishni bashorat qilishga sizmasligi uchun qatorlarni aralashtirib bo'lmaydi — `TimeSeriesSplit` ishlatiladi.
- **Guruhli ma'lumot (masalan, bitta bemorning bir nechta tahlili):** bir bemor ham o'qitishda, ham testda qatnashmasligi uchun `GroupKFold` tanlanadi.

```quiz
question: StandardScaler ni cross_val_score dan oldin butun datasetda o'qitib olsak, qanday muammo yuz beradi?
options:
  - Test (tekshiruv) bo'lagi statistikasi o'qitishga sizib o'tadi (data leakage)
  - Model umuman ishga tushmaydi
  - Sinflar soni kamayib ketadi
answer: A
explain: Ma'lumot sizishining oldini olish uchun StandardScaler albatta Pipeline ichida bo'lishi kerak.
```

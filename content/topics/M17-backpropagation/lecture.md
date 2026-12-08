# Teskari tarqalish (backpropagation)

## Gradient tushish: tog'dan pastga tushish

Neyron tarmoqni o'qitish — [[yo'qotish funksiyasi|loss-function]] `L` (masalan, [[MSE|mse]] yoki kross-entropiya) eng kichik bo'ladigan [[og'irliklarni|weight]] topish jarayonidir. Buni qalin tumanda tog' cho'qqisidan vodiyga tushishga o'xshatish mumkin: atrofni uzoqdan ko'rmaysiz, lekin oyog'ingiz ostidagi nishablik ([[gradient]] `∂L/∂w`) qaysi tomonga ko'tarilishini sezib, aynan unga **teskari yo'nalishda** qadam tashlaysiz.

Har bir og'irlik quyidagi qoida bilan yangilanadi: `w ← w - η · ∂L/∂w`. Bu yerda `η` (eta) — [[o'rganish tezligi (learning rate)|learning-rate]] bo'lib, har bir qadamning uzunligini belgilaydi. Quyidagi kodda `f(w) = (w - 3)²` funksiyasining minimumi `w = 3` ni [[gradient tushish|gradient-descent]] bilan topib ko'ring:

```python try
import numpy as np

w, eta = 0.0, 0.1
for qadam in range(1, 26):
    grad = 2 * (w - 3)
    w -= eta * grad
    if qadam in (1, 5, 10, 25):
        print(f"{qadam:2d}-qadam | w = {w:.4f} | f(w) = {(w - 3) ** 2:.5f}")
```

**Kod izohi:**
- `grad = 2 * (w - 3)` — $f(w) = (w - 3)^2$ funksiyasining hosilasini (eng tez o'sish yo'nalishini) hisoblaydi.
- `w -= eta * grad` — gradientga qarshi yo'nalishda `eta = 0.1` qadam tashlab `w` ni minimum (`3`) tomon yangilaydi.
- `if qadam in (1, 5, 10, 25)` — tanlangan qadamlarda `w` va yo'qotish qiymatini chop etadi.
- **Kutilayotgan natija:** 25-qadamga kelib `w` `~2.989` ga, xato `f(w)` esa deyarli `0` ga tushadi.

## Zanjir qoidasi va teskari tarqalish

Ko'p qatlamli tarmoqda minglab og'irlik bor — har bir og'irlikning oxirgi xatoga ta'sirini qanday hisoblaymiz? Tarmoq aslida murakkab funksiyalar zanjiri: `x → z = w·x + b → a = σ(z) → L`. Matematik tahlildagi **zanjir qoidasi (chain rule)** bo'yicha hosila bo'laklarga ajraladi: `∂L/∂w = (∂L/∂a) · (∂a/∂z) · (∂z/∂w)`.

[[Backpropagation (teskari tarqalish)|backpropagation]] ikki fazadan iborat: avval **oldinga o'tish (forward pass)** da kirishdan chiqishgacha bashorat va xato hisoblanadi; so'ng **orqaga o'tish (backward pass)** da xato gradienti chiqish qatlamidan boshlab birinchi qatlamgacha uzatiladi. Har qatlam keyingisidan kelgan gradientni olib, o'z lokal hosilasiga ko'paytiradi — shu tufayli millionlab og'irlik gradienti bitta o'tishda tezkor hisoblanadi.

## Kichik tarmoqni qo'lda o'qitish

Backpropagation "qora quti" emasligiga amalda ishonch hosil qilish uchun hech qanday chuqur o'qitish kutubxonasidan foydalanmasdan, atigi 15 qator NumPy kodida `2 → 3 → 1` arxitekturali neyron tarmoqni noldan yozamiz va unga **XOR** masalasini o'rgatamiz. Kodda har bir muhim bosqich yaqqol ajralib turibdi: avval oldinga hisob (`h`, `out`), keyin chiqish va yashirin qatlam gradientlari (`d_out`, `d_h`), oxirida esa og'irlik va siljishlarni gradientga teskari yo'nalishda yangilash:

```python try
import numpy as np

rng = np.random.default_rng(0)
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=float)
y = np.array([[0], [1], [1], [0]], dtype=float)
W1, b1 = rng.normal(0, 1, (2, 3)), np.zeros(3)
W2, b2 = rng.normal(0, 1, (3, 1)), np.zeros(1)
sigmoid = lambda z: 1 / (1 + np.exp(-z))

for epoch in range(4000):
    h = np.tanh(X @ W1 + b1)
    out = sigmoid(h @ W2 + b2)
    d_out = (out - y) * out * (1 - out)
    d_h = (d_out @ W2.T) * (1 - h ** 2)
    W2 -= 0.5 * h.T @ d_out
    b2 -= 0.5 * d_out.sum(axis=0)
    W1 -= 0.5 * X.T @ d_h
    b1 -= 0.5 * d_h.sum(axis=0)

print("Haqiqiy XOR: ", y.ravel().tolist())
print("Tarmoq javobi:", out.ravel().round(2).tolist())
```

**Kod izohi:**
- `W1, b1` va `W2, b2` — 2→3→1 arxitekturali ikki qatlamli neyron tarmoq og'irliklarini tasodifiy qiymatlar bilan ishga tushiradi.
- Oldinga o'tish (`h = np.tanh(...)`, `out = sigmoid(...)`) — kirishdan yashirin qatlam va yakuniy chiqish ehtimolini hisoblaydi.
- Teskari tarqalish (`d_out`, `d_h`) — zanjir qoidasi bilan chiqish va yashirin qatlam gradientlarini topadi; `W2`, `b2`, `W1`, `b1` shu gradientlar bo'yicha yangilanadi.
- **Kutilayotgan natija:** 4000 davrdan keyin tarmoq javobi `[0.0, 1.0, 1.0, 0.0]` ga juda yaqin (`~[0.01, 0.99, 0.99, 0.01]`) chiqadi.

## O'rganish tezligi (learning rate) ta'siri

O'rganish tezligi `η` — neyron tarmoqlardagi eng sezgir [[giperparametrdir|hyperparameter]]. Agar `η` juda kichik tanlansa, tarmoq juda mayda qadamlar tashlab, o'qitish nihoyatda sekinlashadi va ko'p vaqt yo'qotiladi. Agar `η` juda katta bo'lsa, har qadam minimum nuqtasidan nariga sakrab o'tib ketadi va yo'qotish funksiyasi pasayish o'rniga keskin o'sib (tarqalib) ketishi mumkin.

Quyidagi kichik tajribada uchta har xil `η` (`0.01`, `0.1`, `1.05`) bilan 25 qadamda `w` qayerga borib qolishini solishtiring:

```python try
for eta in (0.01, 0.1, 1.05):
    w = 0.0
    for _ in range(25):
        w -= eta * 2 * (w - 3)
    print(f"eta = {eta:<4} → w = {w:8.3f} | xato = {(w - 3) ** 2:.4f}")
```

**Kod izohi:**
- `for eta in (0.01, 0.1, 1.05)` — juda kichik, muvozanatli va haddan tashqari katta o'rganish tezliklarini 25 qadamda solishtiradi.
- `w -= eta * 2 * (w - 3)` — har qadamda $(w - 3)^2$ bo'yicha gradient tushish yangilashini bajaradi.
- **Kutilayotgan natija:** `eta=0.01` juda sekin siljiydi, `eta=0.1` aniq `3.0` ga yaqinlashadi, `eta=1.05` esa tebranib uzoqlashib ketadi (divergensiya).

```quiz
question: O'rganish tezligi juda katta bo'lsa, odatda nima kuzatiladi?
options:
  - Yo'qotish sakraydi yoki o'sib ketadi
  - O'qitish juda sekin, lekin barqaror
  - Hech narsa o'zgarmaydi
answer: A
explain: Har qadam minimumdan o'tib ketadi va gradient tushish yaqinlashmaydi.
```

## Mini-batch va zamonaviy optimizatorlar

Millionlab misoldan iborat datasetda bitta qadam uchun barcha ma'lumot bo'yicha gradient hisoblash (**Batch GD**) juda sekin. Aksincha, bitta misoldan yangilash (**SGD**) juda shovqinli. Amaliyotda oltin o'rta — [[Mini-batch|batch]] SGD ishlatiladi: ma'lumot 32, 64 yoki 128 talik kichik bo'laklarga bo'linadi va har bo'lakdan keyin og'irliklar yangilanadi.

Oddiy gradient tushish o'rniga ko'pincha **Momentum** (oldingi qadam tezligini eslab qolish) va **Adam** (har bir parametr uchun o'rganish tezligini avtomatik moslashtiruvchi optimizator) qo'llanadi — `scikit-learn` dagi `MLPClassifier` da ham sukut bo'yicha `solver="adam"` ishlaydi.

## Yo'qolayotgan va portlayotgan gradient

Chuqur tarmoqlarda backpropagation ko'p qatlamlarning hosilalarini ketma-ket ko'paytiradi. [[Sigmoid|sigmoid]] funksiyasining maksimal hosilasi atigi `0.25` ga teng (`z = 0` da). Agar 10 qatlamli tarmoqda `0.25` ni o'n marta ko'paytirsangiz, natija `0.000001` dan ham kichiklashib ketadi!

Bu **yo'qolayotgan gradient (vanishing gradient)** muammosi deyiladi: chiqishga yaqin qatlamlar o'rganadi, lekin kirishga yaqin boshlang'ich qatlamlar deyarli qimirlamaydi. Teskarisi — katta og'irliklar ko'payib ketsa, **portlayotgan gradient (exploding gradient)** yuz beradi va sonlar `NaN` ga aylanadi.

## Interaktiv tajriba: gradient tushish va o'rganish tezligi (lr)

Backpropagation har bir og'irlik bo'yicha gradientni hisoblab beradi, optimizator esa shu gradientning teskari yo'nalishida `lr` (o'rganish tezligi) qadami bilan og'irlikni yangilaydi.

**Nimaga e'tibor bering:** `lr` ni juda kichik (`0.02`), o'rtacha (`0.25`) va juda katta (`1.05`) qilib sinab ko'ring — kichik `lr` da qadamlar sekin yurishini, katta `lr` da esa nuqta minimumdan sakrab chiqib ketishini (portlash) kuzating.

```visual
widget: gradient-descent
title: "Backpropagation qadami: learning rate ta'siri"
start_x: -3.2
lr: 0.25
steps: 15
```

```quiz
question: O'rganish tezligi (learning rate) juda kichik tanlansa (masalan, 0.0001) o'qitishda nima kuzatiladi?
options:
  - Tarmoq juda sekin o'rganadi va minimumga yetish uchun ko'p qadam (epoxa) kerak bo'ladi
  - Yo'qotish darhol cheksizlikka sakraydi
  - Gradientlar hisoblanmay qoladi
answer: A
explain: Juda kichik qadam yo'nalishni to'g'ri saqlaydi, lekin minimumga juda sekin yaqinlashadi.
```

## Zamonaviy yechimlar

Chuqur neyron tarmoqlarni barqaror o'qitish uchun bugungi kunda to'rtta asosiy texnika birgalikda ishlatiladi:
1. [[ReLU|relu]] [[faollashtirish funksiyasi|activation-function]]: musbat qismda hosilasi aynan `1` bo'lgani uchun gradientni so'ndirmaydi.
2. **To'g'ri initsializatsiya (He / Xavier):** boshlang'ich og'irliklar dispersiyasini qatlam o'lchamiga moslab olish.
3. **Batch Normalization:** har qatlam kirishlarini barqaror diapazonda ushlab turish.
4. **Qoldiq ulanishlar (ResNet) va gradient kesish (gradient clipping):** gradientning bevosita oqib o'tishini ta'minlash.

Keyingi mavzuda tasvirlar bilan ishlash uchun maxsus yaratilgan [[svertkali neyron tarmoqlar (CNN)|cnn]] bilan tanishamiz.

```quiz
question: Nega chuqur neyron tarmoqlarda yashirin qatlamlar uchun sigmoid o'rniga ReLU afzal ko'riladi?
options:
  - ReLU musbat qiymatlarda hosilasi 1 bo'lib, yo'qolayotgan gradient muammosini kamaytiradi
  - ReLU chiqishi har doim 0 va 1 oralig'ida ehtimol beradi
  - ReLU da og'irliklarni yangilash shart emas
answer: A
explain: Sigmoid hosilasi ≤ 0.25 bo'lib ko'p qatlamda nolga intiladi; ReLU da esa z > 0 uchun hosila 1.
```

# Perseptron va ko'p qatlamli perseptron (MLP)

## Sun'iy neyron qanday ishlaydi?

Chuquq o'qitish (Deep Learning) ning eng kichik qurilish g'ishti — [[sun'iy neyron|neuron]]. U miyadagi biologik neyrondan ilhomlangan juda sodda matematik birlikdir: bir nechta kirish signallarini (`x₁, x₂, …`) har birining o'z [[og'irligi|weight]] (`w₁, w₂, …`) ga ko'paytirib qo'shadi, unga [[siljish|bias]] (`b`) qo'shadi va natijani [[faollashtirish funksiyasi|activation-function]] `f` dan o'tkazadi: `a = f(w·x + b)`.

Eng dastlabki sun'iy neyron modeli [[perseptron|perceptron]] (1958, Frank Rozenblatt) bo'lib, unda `f` oddiy pog'onali (step) funksiya: agar `w·x + b > 0` bo'lsa `1`, aks holda `0` chiqaradi. Geometrik jihatdan bitta perseptron tekislikni ikki qismga ajratuvchi to'g'ri chiziqdir.

## Perseptronning o'rganish qoidasi

Perseptron o'z og'irliklarini xatolar orqali tuzatib boradi. Har bir o'qitish misoli `(x, y)` uchun bashorat `ŷ` hisoblanadi. Agar bashorat to'g'ri bo'lsa (`y - ŷ = 0`), og'irliklar o'zgarmaydi; agar xato bo'lsa, og'irliklar to'g'ri javob tomon kichik `η` ([[o'rganish tezligi|learning-rate]]) qadam bilan suriladi: `w ← w + η·(y - ŷ)·x`, `b ← b + η·(y - ŷ)`.

Quyidagi kodda oddiy perseptron mantiqiy **AND** funksiyasini bir necha [[epoch]] ichida qanday o'rganishini o'zingiz ishga tushirib ko'ring:

```python try
import numpy as np

X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])
y_and = np.array([0, 0, 0, 1])
w, b, eta = np.zeros(2), 0.0, 0.1
for epoch in range(10):
    for xi, yi in zip(X, y_and):
        pred = int(w @ xi + b > 0)
        w += eta * (yi - pred) * xi
        b += eta * (yi - pred)
print("O'rganilgan w =", w.round(2), "| b =", round(b, 2))
print("AND bashorati:", [int(w @ xi + b > 0) for xi in X])
```

**Kod izohi:**
- `X` va `y_and` — mantiqiy `AND` jadvalining 4 ta kirish juftligi va haqiqiy chiqishini (`[0, 0, 0, 1]`) belgilaydi.
- `w @ xi + b > 0` — og'irliklar (`w`) va kirish (`xi`) skalyar ko'paytmasiga siljish (`b`) qo'shib qadam funksiyasi orqali `0` yoki `1` bashorat beradi.
- `w += eta * (yi - pred) * xi` — perseptron xato qilganda og'irlik va siljishni o'rganish tezligi `eta = 0.1` bo'yicha tuzatadi.
- **Kutilayotgan natija:** 10 davr (epoch) ichida ijobiy `w` va manfiy `b` topilib, `AND` jadvalining barcha 4 ta qiymati `[0, 0, 0, 1]` to'g'ri chiqadi.

## XOR muammosi — chiziqli chegaraning kuchi yetmaydi

Perseptron **AND** va **OR** kabi chiziqli ajraladigan masalalarni oson yechadi. Lekin 1969-yilda Minskiy va Papert bitta perseptron eng oddiy **XOR** (`[0, 1, 1, 0]`) funksiyasini ham hech qachon yecha olmasligini isbotladi.

Buning geometrik sababi oddiy: `(0,0)` va `(1,1)` nuqtalar `0` sinfida, `(0,1)` va `(1,0)` nuqtalar esa `1` sinfida — ularni tekislikda bitta to'g'ri chiziq bilan ajratib bo'lmaydi. Bu muammoni hal qilish uchun kirish va chiqish orasiga oraliq **yashirin qatlam (hidden layer)** qo'shish kerak bo'ldi — shu tariqa [[ko'p qatlamli perseptron (MLP)|mlp]] dunyoga keldi.

## Faollashtirish funksiyalari va MLP

**MLP (Multi-Layer Perceptron)** — ketma-ket ulangan neyron qatlamlari: kirish qatlami → bir yoki bir nechta yashirin qatlam → chiqish qatlami. Har bir yashirin qatlamda **chiziqli bo'lmagan faollashtirish funksiyasi** bo'lishi shart, aks holda o'nta chiziqli qatlamni birlashtirsangiz ham matematik jihatdan bitta chiziqli modelga teng bo'lib qoladi.

Amaliyotda eng ko'p ishlatiladigan uchta faollashtirish funksiyasi:
- [[ReLU|relu]]: `max(0, z)` — zamonaviy tarmoqlarda eng mashhur, tez va gradient yo'qolishini kamaytiradi.
- [[Sigmoid|sigmoid]]: `1 / (1 + e⁻ᶻ)` — `(0, 1)` oralig'i (ko'pincha ikki sinfli chiqish qatlamida).
- **tanh:** `(-1, 1)` oralig'i, nol atrofida simmetrik.

```quiz
question: Nega yashirin qatlamlarda chiziqli bo'lmagan faollashtirish funksiyasi kerak?
options:
  - Busiz ko'p qatlamli tarmoq bitta chiziqli modelga teng bo'lib qoladi
  - Tezroq hisoblash uchun
  - Og'irliklarni musbat saqlash uchun
answer: A
explain: Chiziqli funksiyalarning kompozitsiyasi yana chiziqli funksiya bo'ladi; nochiziqliksiz XOR kabi masalalar yechilmaydi.
```

## MLP bilan XOR ni yechish

Yashirin qatlam kirish ma'lumotini yangi, chiziqli bo'lmagan fazoga o'tkazadi — u yerda esa XOR ning to'rtta nuqtasi bitta to'g'ri chiziq bilan oson ajraladi! `scikit-learn` dagi `MLPClassifier` da `hidden_layer_sizes=(4,)` deb yozish bitta 4 neyronli yashirin qatlam yaratishni bildiradi; kichik datasetlarda `solver="lbfgs"` juda tez va aniq yaqinlashadi. Quyida MLP ning XOR masalasini 100% aniq yechishini ko'ring:

```python try
import numpy as np
from sklearn.neural_network import MLPClassifier

X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])
y_xor = np.array([0, 1, 1, 0])
mlp = MLPClassifier(hidden_layer_sizes=(4,), activation="tanh", solver="lbfgs", random_state=1, max_iter=1000)
mlp.fit(X, y_xor)
print("Haqiqiy XOR:", list(y_xor))
print("MLP bashorat:", list(mlp.predict(X)))
```

**Kod izohi:**
- `MLPClassifier(hidden_layer_sizes=(4,), activation="tanh", solver="lbfgs", ...)` — 4 ta neyronli bitta yashirin qatlam va no-chiziqli `tanh` aktivatsiyali ko'p qatlamli perseptronni tuzadi (`lbfgs` kichik datasetda tez yaqinlashadi).
- `mlp.fit(X, y_xor)` — bitta to'g'ri chiziq bilan ajralmaydigan `XOR` funksiyasini yashirin qatlam yordamida o'rganadi.
- `mlp.predict(X)` — o'qitilgan tarmoq bashoratlarini qaytaradi.
- **Kutilayotgan natija:** MLP bashorati haqiqiy `[0, 1, 1, 0]` bilan 100% mos tushadi.

## Qo'lyozma raqamlarni tanish

Endi haqiqiyroq amaliy vazifani ko'raylik: `digits` datasetidagi 8×8 pikselli (64 ta sonli belgi) qo'lyozma raqamlarni (0 dan 9 gacha, jami 10 sinf) tanish. Neyron tarmoqlar [[gradient tushish|gradient-descent]] bilan o'qitilgani uchun kirish belgilarini `Pipeline` ichida `StandardScaler` bilan standartlash ham o'qitish tezligini, ham yakuniy aniqlikni sezilarli oshiradi.

Quyidagi kodda 64 neyronli bitta yashirin qatlamli MLP quramiz va o'qitish jarayonida yo'qotish funksiyasi (`loss_curve_`) boshidan oxirigacha qanday pasayib borishini kuzatamiz:

```python try
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

digits = load_digits()
x_tr, x_te, y_tr, y_te = train_test_split(digits.data, digits.target, test_size=0.25, stratify=digits.target, random_state=0)
pipe = make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(64,), max_iter=300, random_state=0))
pipe.fit(x_tr, y_tr)
mlp = pipe.named_steps["mlpclassifier"]
print("Test aniqligi:", round(pipe.score(x_te, y_te), 3))
print("Iteratsiyalar:", mlp.n_iter_, "| Boshlang'ich loss:", round(mlp.loss_curve_[0], 3), "→ Oxirgi:", round(mlp.loss_curve_[-1], 3))
```

**Kod izohi:**
- `make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(64,), max_iter=300, ...))` — 64 pikselli raqam tasvirlarini standartlab, 64 neyronli yashirin qatlamga ega neyron tarmoqni o'qitadi.
- `pipe.named_steps["mlpclassifier"]` — zanjir ichidagi `MLPClassifier` obyektiga murojaat qiladi.
- `mlp.n_iter_` va `mlp.loss_curve_` — nechta davr o'qitilganini va yo'qotish funksiyasi boshidan oxirigacha qanday pasayganini qaytaradi.
- **Kutilayotgan natija:** test aniqligi `~0.97+`, yo'qotish esa `~2.0` dan `0.01` atrofida keskin pasaygani ko'rinadi.

## Interaktiv tajriba: bitta sun'iy neyron (og'irlik, bias va aktivatsiya)

Har bir neyron ikki bosqich bajaradi: avval kirishni chiziqli o'zgartiradi (`z = w·x + b`), keyin esa unga nochiziq aktivatsiya funksiyasini (ReLU, Sigmoid yoki Tanh) qo'llaydi.

**Nimaga e'tibor bering:** `w` (og'irlik) qiyalik va ishorani, `b` (bias) egri chiziqni chapga-o'ngga siljitishini, aktivatsiyani almashtirganda esa chiqish shakli (masalan, ReLU da manfiy qism 0 bo'lishi, Sigmoid da `0..1` oralig'i) qanday o'zgarishini kuzating.

```visual
widget: neuron
title: "Bitta neyron: w, b va aktivatsiya funksiyasi"
```

```quiz
question: Neyronda ReLU aktivatsiya funksiyasi tanlanganda z = w·x + b manfiy bo'lsa, neyron chiqishi nechaga teng bo'ladi?
options:
  - -1 ga
  - 0 ga
  - +1 ga
answer: B
explain: ReLU(z) = max(0, z) — barcha manfiy qiymatlarni nolga tushiradi, musbatlarni esa o'zgarishsiz o'tkazadi.
```

## MLP ning parametrlar soni va overfitting

Neyron tarmoqlarda parametrlar soni juda tez o'sadi: 64 kirish, 64 yashirin neyron va 10 chiqishli oddiy MLP ning o'zida `64×64 + 64 + 64×10 + 10 = 4 810` ta og'irlik bor! Qatlamlar va neyronlar haddan tashqari ko'paytirilsa, kichik datasetlarda tarmoq tez [[overfitting]] bo'ladi.

Shuning uchun `MLPClassifier` da L2 [[regulyarizatsiya|regularization]] (`alpha`), `early_stopping=True` (tekshiruv xatosi yaxshilanmasa to'xtash) va mos arxitektura tanlash muhim. Keyingi mavzuda esa MLP barcha shu minglab og'irliklarni qanday o'rganishi — [[teskari tarqalish (backpropagation)|backpropagation]] mexanizmini ichidan ko'rib chiqamiz.

```quiz
question: MLPClassifier(hidden_layer_sizes=(64, 32)) yozuvi qanday tarmoq arxitekturasini yaratadi?
options:
  - 64 kirish va 32 chiqish qatlamini
  - Birinchisida 64 ta, ikkinchisida 32 ta neyron bo'lgan ikkita yashirin qatlamni
  - Jami 96 ta test misolini
answer: B
explain: hidden_layer_sizes kortejidagi har bir son bitta yashirin qatlamdagi neyronlar sonini belgilaydi.
```

# Perseptron va ko'p qatlamli perseptron (MLP)

## Bu mavzuda nimani o'rganamiz

Logistik regressiya ikki sinfni to'g'ri chiziq bilan ajratadi. Ko'p masalada bunday chiziq yo'q: qo'lyozma raqamda "7" ni "1" dan ajratadigan qoida piksellarning murakkab birikmasiga bog'liq. Neyron tarmoq bu muammoni oddiy g'oya bilan hal qiladi: ko'plab sodda hisoblash birliklarini qatlam-qatlam ulaydi. Har bir birlik logistik regressiyaga o'xshaydi, ularning birikmasi esa egri chegaralarni ham chiza oladi.

Mavzu oxirida siz quyidagilarni bajara olasiz:

1. Sun'iy neyron chiqishini berilgan og'irlik, siljish va faollashtirish funksiyasi bo'yicha qo'lda **hisoblaysiz**.
2. Perseptronning o'rganish qoidasini **tushuntirasiz** va nega u XOR masalasini yecha olmasligini **asoslaysiz**.
3. Yashirin qatlamlarda chiziqli bo'lmagan faollashtirish funksiyasi nega shartligini **izohlaysiz**.
4. MLP arxitekturasi bo'yicha `coefs_` va `intercepts_` massivlarining shaklini va parametrlar sonini **hisoblaysiz**.
5. `MLPClassifier` ni pipeline ichida o'qitib, kengroq va chuqurroq tarmoqlarni test aniqligi bo'yicha **solishtirasiz**.

**Oldingi bilim:** 4-mavzu (gradient tushish), 5-mavzu (standartlashtirish, L2 regulyarizatsiya va `alpha`, pipeline'dan `m[-1]` bilan qadam olish), 7-mavzu (logistik regressiya, sigmoid, softmax).

**Shu mavzuga bog'langan amaliy topshiriq:** A13 "Ko'p qatlamli neyron to'r (MLP)". 7- va 8-qadamlar aynan shu topshiriq uchun tayyorgarlik.

## Sun'iy neyron

[[Sun'iy neyron|neuron]] bir nechta kirish sonini oladi va bitta son chiqaradi. Buni ikki bosqichda qiladi:

1. **Chiziqli qism:** har bir kirish `xᵢ` o'z [[og'irligi|weight]] `wᵢ` ga ko'paytiriladi, natijalar qo'shiladi va [[siljish|bias]] `b` qo'shiladi: `z = w₁x₁ + w₂x₂ + ... + b`.
2. **Faollashtirish:** `z` [[faollashtirish funksiyasi|activation-function]] `f` dan o'tadi: `a = f(z)`.

Bu tuzilma sizga tanish. 7-mavzudagi logistik regressiya aynan bitta neyron: chiziqli qism `z = w·x + b`, faollashtirish esa [[sigmoid]]. Neyron tarmoqdagi yangilik neyronning o'zida emas, ularni qanday ulashda.

**Qo'lda hisoblaymiz.** Kirish `x = (2, −1)`, og'irliklar `w = (0.5, 1.5)`, siljish `b = 0.2`.

- Chiziqli qism: z = 0.5 · 2 + 1.5 · (−1) + 0.2 = 1 − 1.5 + 0.2 = **−0.3**
- Pog'onali funksiya (z > 0 bo'lsa 1, aks holda 0): **0**
- Sigmoid: 1 / (1 + e^0.3) = **0.426**
- [[ReLU|relu]], ya'ni max(0, z): **0**
- tanh(−0.3) = **−0.291**

Bir xil `z` turli funksiyadan o'tib, turli chiqish beradi. Sigmoid chiqishi doim 0 va 1 orasida, tanh −1 va 1 orasida, ReLU esa manfiy `z` ni nolga aylantirib, musbatini o'zgarishsiz o'tkazadi.

**Nimaga e'tibor bering:** vidjetda avval `w` ni o'zgartiring: chiziq qiyaligi va yo'nalishi o'zgaradi. Keyin `b` ni o'zgartiring: egri chiziq chapga yoki o'ngga suriladi. ReLU tanlanganda `b` ni manfiy qilsangiz, neyron faqat katta kirishlarda "yonadi".

```visual
widget: neuron
title: Bitta neyron, og'irlik, siljish va faollashtirish
```

```quiz
question: Neyronda w = (1, −2), b = 0.5, kirish x = (1, 1). ReLU faollashtirishida chiqish nechaga teng?
options:
  - −0.5
  - "0"
  - "0.5"
  - "1.5"
answer: B
explain: z = 1 − 2 + 0.5 = −0.5. ReLU manfiy sonni nolga aylantiradi. −0.5 bu z ning o'zi, faollashtirish qo'llanmagan. 1.5 esa ishoralarni adashtirishdan chiqadi.
```

## Perseptron qanday o'rganadi

[[Perseptron|perceptron]] (Frank Rozenblatt, 1958) eng birinchi o'rganadigan neyron modeli. Unda faollashtirish pog'onali funksiya: `z > 0` bo'lsa 1, aks holda 0. O'rganish qoidasi juda sodda. Har bir misol `(x, y)` uchun bashorat `ŷ` hisoblanadi:

- bashorat to'g'ri bo'lsa (`y − ŷ = 0`), hech narsa o'zgarmaydi;
- xato bo'lsa, og'irliklar to'g'ri javob tomon suriladi: `w ← w + η · (y − ŷ) · x`, `b ← b + η · (y − ŷ)`.

Bu yerda `η` (eta) — [[o'rganish tezligi|learning-rate]]. Barcha misollarni bir marta ko'rib chiqish bitta [[epoch]] (davr) deyiladi.

**Qo'lda hisoblaymiz.** Mantiqiy AND: faqat `(1, 1)` da javob 1. Boshlanishida `w = (0, 0)`, `b = 0`, `η = 0.1`.

1. `(0, 0)`, `(0, 1)`, `(1, 0)` uchun z = 0, bashorat 0, javob ham 0. O'zgarish yo'q.
2. `(1, 1)` uchun z = 0, bashorat 0, javob esa 1. Xato `y − ŷ = 1`, shuning uchun w = (0, 0) + 0.1 · 1 · (1, 1) = (0.1, 0.1), b = 0.1.
3. Ikkinchi davr boshida `(0, 0)` uchun z = 0.1 > 0, bashorat 1, javob 0. Xato −1: `x = (0, 0)` bo'lgani uchun `w` o'zgarmaydi, `b` esa 0.0 ga tushadi.

Ko'rinib turibdiki, og'irlik faqat o'sha misolda nolga teng bo'lmagan kirishlar bo'yicha o'zgaradi.

Ishga tushirishdan oldin taxmin qiling: perseptron AND ni nechanchi davrda xatosiz o'rganadi?

```python try
import numpy as np

X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])
y_and = np.array([0, 0, 0, 1])
w, b, eta = np.zeros(2), 0.0, 0.1
for davr in range(1, 9):
    xatolar = 0
    for xi, yi in zip(X, y_and):
        pred = int(w @ xi + b > 0)
        w = w + eta * (yi - pred) * xi
        b = b + eta * (yi - pred)
        xatolar += int(pred != yi)
    print(f"{davr}-davr | xatolar: {xatolar} | w = {w.round(2)} | b = {b:.1f}")
print("AND bashorati:", [int(w @ xi + b > 0) for xi in X])
```

**Kod izohi:**
- `w @ xi + b > 0` chiziqli qismni hisoblab, pog'onali funksiyani qo'llaydi. `int(...)` mantiqiy qiymatni 0 yoki 1 ga aylantiradi.
- Ichki tsikl bitta davr: to'rtta misol navbat bilan ko'riladi va xato bo'lsa og'irlik darhol yangilanadi.
- `xatolar` shu davrda nechta noto'g'ri bashorat bo'lganini sanaydi.
- **Kutilayotgan natija:** xatolar soni davrlar bo'yicha `1, 3, 3, 2, 1, 0, 0, 0`. 6-davrdan boshlab xato yo'q, yakuniy `w = [0.2 0.1]`, `b = -0.2`, bashorat `[0, 0, 0, 1]`.

Natijani tekshirib ko'ring: `(1, 1)` uchun z = 0.2 + 0.1 − 0.2 = 0.1 > 0, `(1, 0)` uchun z = 0.2 − 0.2 = 0, bu 0 dan katta emas. Perseptron AND ni ajratadigan to'g'ri chiziqni topdi.

## XOR muammosi va yashirin qatlam

XOR da `(0, 1)` va `(1, 0)` javobi 1, `(0, 0)` va `(1, 1)` javobi 0. Tekislikda bu to'rt nuqtani chizing: bir sinf nuqtalari kvadratning qarama-qarshi burchaklarida turadi. Ularni bitta to'g'ri chiziq bilan ajratib bo'lmaydi. Bitta perseptron esa aynan to'g'ri chiziq chizadi, shuning uchun XOR ni hech qachon xatosiz o'rgana olmaydi. Buni 1969-yilda M. Minskiy va S. Papert qat'iy ko'rsatgan. Oldingi qadamdagi kodda `y_and` o'rniga `[0, 1, 1, 0]` qo'yib, davrlarni 20 tagacha oshirib ko'ring: 3-davrdan boshlab har davrda 4 ta xato bo'ladi, og'irliklar esa aylanib bir joyga qaytaveradi.

Chiqish yo'li — kirish va chiqish orasiga **yashirin qatlam** (hidden layer) qo'yish. XOR ni ikki oddiy masalaga bo'lamiz: "kamida bittasi 1" (OR) va "ikkalasi ham 1" (AND). XOR = OR, lekin AND emas.

**Qo'lda quramiz.** Yashirin qatlamda ikki pog'onali neyron:

- h₁ = step(x₁ + x₂ − 0.5) — OR
- h₂ = step(x₁ + x₂ − 1.5) — AND

Chiqish neyroni: ŷ = step(h₁ − h₂ − 0.5).

1. `(0, 0)`: h₁ = 0, h₂ = 0, ŷ = step(−0.5) = **0**
2. `(0, 1)`: h₁ = 1, h₂ = 0, ŷ = step(0.5) = **1**
3. `(1, 0)`: h₁ = 1, h₂ = 0, ŷ = step(0.5) = **1**
4. `(1, 1)`: h₁ = 1, h₂ = 1, ŷ = step(−0.5) = **0**

Yashirin qatlam nuqtalarni yangi koordinatalarga o'tkazdi: `(0, 1)` va `(1, 0)` ikkalasi `(1, 0)` nuqtasiga tushdi. Yangi koordinatalarda sinflar to'g'ri chiziq bilan ajraladi. Ko'p qatlamli tarmoqning butun kuchi shunda: har qatlam ma'lumotni keyingi qatlam uchun qulayroq ko'rinishga keltiradi.

```python try
import numpy as np

X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])
step = lambda z: (z > 0).astype(int)
h = step(X @ np.array([[1, 1], [1, 1]]) + np.array([-0.5, -1.5]))
out = step(h @ np.array([1, -1]) - 0.5)
print("Yashirin qatlam (h1, h2):", h.tolist())
print("Tarmoq chiqishi:", out.tolist())
```

**Kod izohi:**
- `X @ np.array([[1, 1], [1, 1]])` to'rt misolning har biri uchun ikki yashirin neyronning chiziqli qismini birdaniga hisoblaydi: matritsaning har ustuni bitta neyronning og'irliklari.
- `+ np.array([-0.5, -1.5])` har neyronga o'z siljishini qo'shadi, `step` esa pog'onali faollashtirish.
- **Kutilayotgan natija:** yashirin qatlam `[[0, 0], [1, 0], [1, 0], [1, 1]]`, tarmoq chiqishi `[0, 1, 1, 0]`, ya'ni XOR.

Bu og'irliklarni biz o'ylab topdik. Haqiqiy tarmoqda ular ma'lumotdan o'rganiladi. Qanday qilib — keyingi mavzu (backpropagation) javobi.

```quiz
question: Bitta perseptron XOR ni nega o'rgana olmaydi?
options:
  - O'rganish tezligi juda kichik tanlangan
  - Ikki sinf nuqtalarini bitta to'g'ri chiziq bilan ajratib bo'lmaydi
  - To'rtta misol o'qitish uchun yetarli emas
  - Pog'onali funksiyaning hosilasi nolga teng
answer: B
explain: Perseptron chegarasi doim to'g'ri chiziq, XOR esa chiziqli ajralmaydi. Davrlar sonini yoki eta ni o'zgartirish yordam bermaydi. Misollar soni ham sabab emas, AND ham shu to'rtta misolda o'rganildi.
```

## Nega nochiziqli faollashtirish shart

Pog'onali funksiyaning kamchiligi bor: uning hosilasi deyarli hamma joyda nol, shuning uchun uni gradient tushish bilan o'qitib bo'lmaydi. Zamonaviy tarmoqlarda silliq yoki deyarli silliq funksiyalar ishlatiladi:

- **ReLU:** max(0, z). Hisoblash arzon, yashirin qatlamlarda eng ko'p ishlatiladi. `MLPClassifier` da sukut bo'yicha shu.
- **Sigmoid:** 1 / (1 + e⁻ᶻ), qiymatlari (0, 1). Ikki sinfli chiqishda ehtimol beradi.
- **tanh:** qiymatlari (−1, 1), nol atrofida simmetrik.

z = −2, 0, 2 uchun: sigmoid `0.119, 0.5, 0.881`; tanh `−0.964, 0, 0.964`; ReLU `0, 0, 2`.

Endi asosiy savol: faollashtirish funksiyasini umuman olib tashlasak nima bo'ladi? Ikki chiziqli qatlam `ŷ = (x·W₁ + b₁)·W₂ + b₂`. Qavslarni ochsak: `ŷ = x·(W₁W₂) + (b₁W₂ + b₂)`. Bu yana bitta chiziqli qatlam, faqat og'irligi `W₁W₂`. O'nta chiziqli qatlam ham bitta chiziqli modelga teng, XOR ni ham yecha olmaydi.

Ishga tushirishdan oldin taxmin qiling: ikki qatlamli chiziqli tarmoq va bitta `W₁W₂` og'irlikli qatlam bir xil natija beradimi? O'rtaga ReLU qo'yilsa-chi?

```python try
import numpy as np

rng = np.random.default_rng(0)
W1, b1 = rng.normal(size=(2, 3)), rng.normal(size=3)
W2, b2 = rng.normal(size=(3, 1)), rng.normal(size=1)
x = rng.normal(size=(5, 2))

ikki_qatlam = (x @ W1 + b1) @ W2 + b2
bitta_qatlam = x @ (W1 @ W2) + (b1 @ W2 + b2)
relu_bilan = np.maximum(x @ W1 + b1, 0) @ W2 + b2
print("Chiziqli ikki qatlam = bitta qatlam:", np.allclose(ikki_qatlam, bitta_qatlam))
print("ReLU bilan ham tengmi:", np.allclose(relu_bilan, bitta_qatlam))
```

**Kod izohi:**
- `W1` (2×3) kirishdan uchta yashirin neyronga, `W2` (3×1) yashirin qatlamdan bitta chiqishga og'irliklar.
- `np.allclose` ikki massiv yaxlitlash xatosigacha tengligini tekshiradi.
- `np.maximum(..., 0)` — ReLU, har elementni 0 bilan solishtirib kattasini oladi.
- **Kutilayotgan natija:** birinchi qatorda `True`, ikkinchisida `False`. Nochiziqlilik qo'shilgach, tarmoq bitta chiziqli modelga qisqarmaydi.

```quiz
question: Uch qatlamli tarmoqning barcha qatlamlarida faollashtirish funksiyasi olib tashlandi. Bu tarmoq nimaga teng?
options:
  - Uch barobar kuchliroq chiziqli bo'lmagan modelga
  - Bitta chiziqli modelga
  - Pog'onali funksiyali perseptronga
  - Qaror daraxtiga
answer: B
explain: Chiziqli funksiyalar ketma-ketligi yana chiziqli funksiya, og'irliklar bitta matritsaga ko'paytirilib birlashadi. Qatlamlar soni chiziqli bo'lmaganlik qo'shmaydi.
```

## MLP tuzilishi va parametrlar soni

[[Ko'p qatlamli perseptron|mlp]] (Multi-Layer Perceptron, MLP) — qatlamlar ketma-ketligi: kirish qatlami → bir yoki bir nechta yashirin qatlam → chiqish qatlami. Har neyron oldingi qatlamning **barcha** neyronlari bilan ulangan, shuning uchun bunday qatlam to'liq bog'langan (fully connected) qatlam deyiladi.

Qatlamlar orasidagi ulanishlarni matritsa bilan yozish qulay. Oldingi qatlamda `n_in` neyron, keyingisida `n_out` neyron bo'lsa:

- og'irliklar matritsasi shakli `(n_in, n_out)`, unda `n_in · n_out` ta son;
- siljishlar vektori shakli `(n_out,)`, unda `n_out` ta son.

**Parametrlar soni = Σ (n_in · n_out + n_out)**, yig'indi barcha qo'shni qatlam juftlari bo'yicha olinadi.

**Qo'lda hisoblaymiz: 4–5–3 tarmoq.** 4 ta belgi, 5 neyronli bitta yashirin qatlam, 3 sinf.

1. Kirish → yashirin: og'irliklar 4 · 5 = 20, siljishlar 5. Jami 25.
2. Yashirin → chiqish: og'irliklar 5 · 3 = 15, siljishlar 3. Jami 18.
3. Hammasi: 25 + 18 = **43** parametr.

Chiqish qatlamidagi neyronlar soni sinflar soniga bog'liq va bu yerda bitta tuzoq bor. Sinflar 3 va undan ko'p bo'lsa, chiqishda har sinfga bitta neyron va [[softmax]] ishlatiladi. Sinflar 2 ta bo'lsa, chiqishda **bitta** neyron va sigmoid yetarli: ikkinchi sinf ehtimoli 1 − p. Masalan, 8 belgili ikki sinfli masalada 6 neyronli yashirin qatlam bilan: 8 · 6 + 6 + 6 · 1 + 1 = **61** parametr.

Yashirin qatlam ikkita bo'lsa, oraliq juftlik qo'shiladi. 4–5–5–3 tarmoqda: (4 · 5 + 5) + (5 · 5 + 5) + (5 · 3 + 3) = 25 + 30 + 18 = **73**.

**Ko'p uchraydigan xatolar:**
- Siljishlarni unutish: 4–5–3 uchun 20 + 15 = 35 deb hisoblash.
- Ikki sinfli masalada chiqishga 2 neyron qo'yish.
- Kirish qatlamini ham "qatlam" deb, unga og'irlik qo'shish. Kirish qatlamida hisoblash yo'q, u faqat belgilarni uzatadi.

```quiz
question: 10 belgili ma'lumotda 3 sinf bor. Tarmoqda bitta yashirin qatlam, unda 4 neyron. Parametrlar soni nechta?
options:
  - "52"
  - "49"
  - "59"
  - "44"
answer: C
explain: (10 · 4 + 4) + (4 · 3 + 3) = 44 + 15 = 59. 52 siljishlarsiz hisob (40 + 12). 49 chiqishda bitta neyron olishdan chiqadi, bu faqat ikki sinfda to'g'ri. 44 esa faqat birinchi juftlik.
```

## coefs_ va intercepts_: o'qitilgan tarmoq ichiga qarash

scikit-learn dagi `MLPClassifier` o'qitilgach, barcha og'irliklarni ikki ro'yxatda saqlaydi:

- `coefs_` — og'irlik matritsalari ro'yxati. `coefs_[0]` kirish → 1-yashirin qatlam, `coefs_[1]` keyingi juftlik va hokazo.
- `intercepts_` — xuddi shu tartibdagi siljish vektorlari ro'yxati.

Ro'yxat uzunligi qatlamlar orasidagi juftliklar soniga teng: bitta yashirin qatlamda 2 ta. Har massivning `.size` atributi undagi sonlar sonini beradi, `.shape` esa shaklini.

Model pipeline ichida bo'lsa, unga 5-mavzudagidek indeks bilan murojaat qilinadi: `model[0]` birinchi qadam (`StandardScaler`), `model[-1]` oxirgi qadam (`MLPClassifier`).

Quyida 4 belgili, 3 sinfli sun'iy ma'lumotda 4–5–3 tarmoqni o'qitamiz. So'ng yashirin qatlamni o'zimiz qo'lda hisoblab, `predict_proba` bilan solishtiramiz.

Ishga tushirishdan oldin taxmin qiling: `coefs_[1]` qanday shaklda bo'ladi va parametrlar soni oldingi qadamdagi hisobga mos keladimi?

```python try
import numpy as np
from sklearn.datasets import make_classification
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = make_classification(n_samples=300, n_features=4, n_informative=3, n_redundant=0, n_classes=3, random_state=0)
model = make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(5,), max_iter=2000, random_state=0)).fit(X, y)
mlp = model[-1]
for i, (W, b) in enumerate(zip(mlp.coefs_, mlp.intercepts_)):
    print(f"{i}-juftlik: coefs_ {W.shape}, intercepts_ {b.shape}")
n = sum(W.size for W in mlp.coefs_) + sum(b.size for b in mlp.intercepts_)
print("Parametrlar soni:", n, "| chiqish faollashtirishi:", mlp.out_activation_)

x3 = model[0].transform(X[:3])
h = np.maximum(x3 @ mlp.coefs_[0] + mlp.intercepts_[0], 0)
z = h @ mlp.coefs_[1] + mlp.intercepts_[1]
p = np.exp(z) / np.exp(z).sum(axis=1, keepdims=True)
print("Qo'lda:", np.round(p, 3).tolist())
print("predict_proba:", np.round(model.predict_proba(X[:3]), 3).tolist())
```

**Kod izohi:**
- `zip(mlp.coefs_, mlp.intercepts_)` har juftlikning og'irlik matritsasi va siljish vektorini birga beradi.
- `sum(W.size for W in mlp.coefs_)` barcha og'irliklar soni, ikkinchi yig'indi esa barcha siljishlar soni.
- `model[0].transform(X[:3])` dastlabki uchta misolni pipeline'dagi `StandardScaler` bilan masshtablaydi. Tarmoq o'qitishda masshtablangan ma'lumot ko'rgan, shuning uchun qo'lda hisobda ham shu kerak.
- `np.maximum(..., 0)` yashirin qatlamdagi ReLU, keyingi qator chiqish qatlamining chiziqli qismi, oxirgisi softmax.
- **Kutilayotgan natija:** `0-juftlik: coefs_ (4, 5), intercepts_ (5,)`, `1-juftlik: coefs_ (5, 3), intercepts_ (3,)`, parametrlar soni `43`, chiqish faollashtirishi `softmax`. Qo'lda hisoblangan ehtimollar `predict_proba` bilan bir xil: `[0.003, 0.015, 0.982]`, `[0.883, 0.111, 0.007]`, `[0.982, 0.018, 0.001]`.

Demak, `predict_proba` sehr emas: u bir necha matritsa ko'paytmasi, ReLU va softmax. Bu hisob tarmoqning **oldinga o'tishi** (forward pass) deyiladi.

## Raqamlarni tanish: kengroq va chuqurroq tarmoq

Endi haqiqiy ma'lumot: `digits` datasetida 8×8 piksellik qo'lyozma raqamlar, 64 ta ustun (`p0` ... `p63`) va nishon `digit` (0–9). Neyron tarmoq gradient tushish bilan o'qitiladi, shuning uchun belgilar avval standartlashtiriladi: turli shkaladagi belgilar gradient tushishni sekinlashtiradi. `StandardScaler` pipeline ichida bo'lgani uchun faqat o'qitish qismida o'rganadi.

`MLPClassifier` ning muhim parametrlari:

- `hidden_layer_sizes=(32,)` — bitta yashirin qatlam, 32 neyron. `(32, 32)` — ikki yashirin qatlam, har birida 32 neyron.
- `alpha` — 5-mavzudagi Ridge kabi L2 jarima kuchi. Katta `alpha` og'irliklarni kichraytirib, overfittingni kamaytiradi.
- `max_iter` — eng ko'p necha davr o'qitish. O'qitish undan oldin to'xtasa, haqiqiy davrlar soni `n_iter_` da.
- `loss_curve_` — har davrdagi yo'qotish (log-loss) qiymatlari ro'yxati.

Ishga tushirishdan oldin taxmin qiling: 32 neyronli tarmoq nechta parametrga ega? Ikkinchi yashirin qatlam qo'shilsa, test aniqligi albatta oshadimi?

```python try
import mlab
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

df = mlab.load("digits")
X, y = df.drop(columns=["digit"]), df["digit"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=0, stratify=y)

for qatlamlar in [(32,), (32, 32)]:
    model = make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=qatlamlar, max_iter=500, random_state=0)).fit(X_tr, y_tr)
    mlp = model[-1]
    n = sum(W.size for W in mlp.coefs_) + sum(b.size for b in mlp.intercepts_)
    print(f"{str(qatlamlar):<9}| parametr: {n} | davrlar: {mlp.n_iter_} | loss: {mlp.loss_curve_[0]:.2f} -> {mlp.loss_curve_[-1]:.4f} | o'qitish: {model.score(X_tr, y_tr):.3f} | test: {model.score(X_te, y_te):.3f}")
```

**Kod izohi:**
- `df.drop(columns=["digit"])` 64 ta piksel ustunini qoldiradi, `stratify=y` har raqamning ulushini ikki qismda bir xil saqlaydi.
- `model.score` tasniflagich uchun aniqlik (accuracy) qaytaradi. O'qitish va test aniqligini yonma-yon chiqaramiz, chunki tashxis uchun ikkalasi kerak (5-mavzu).
- `mlp.loss_curve_[0]` birinchi davrdagi, `[-1]` oxirgi davrdagi yo'qotish.
- **Kutilayotgan natija:** `(32,)` uchun parametr `2410`, davrlar `216`, loss `2.35 -> 0.0079`, o'qitish `1.000`, test `0.980`. `(32, 32)` uchun parametr `3466`, davrlar `144`, loss `2.40 -> 0.0040`, o'qitish `1.000`, test `0.969`.

Parametrlar sonini tekshiring: (64 · 32 + 32) + (32 · 10 + 10) = 2080 + 330 = 2410. Ikkinchi qatlam yana 32 · 32 + 32 = 1056 parametr qo'shdi.

Natijani diqqat bilan o'qing. Chuqurroq tarmoq o'qitishda xatosiz, testda esa biroz yomonroq. 1347 ta o'qitish misolida 3466 ta parametr — ko'p, va qo'shimcha qatlam bu yerda foyda bermadi. "Chuqurroq — har doim yaxshiroq" degan qoida yo'q: qaror testda yoki, yaxshisi, 6-mavzudagi cross-validation bilan qabul qilinadi. Shu ma'lumotda `alpha=1.0` olinsa, `(32,)` tarmoqning test aniqligi `0.980` qoladi, oxirgi loss esa `0.17` gacha ko'tariladi: jarima og'irliklarni kichraytiradi va o'qitish ma'lumotini yodlashga yo'l qo'ymaydi.

**Ko'p uchraydigan xatolar:**
- `ConvergenceWarning` chiqsa, uni e'tiborsiz qoldirish. Bu `max_iter` davr yetmaganini bildiradi: davrlar sonini oshiring yoki masshtablash qilinganini tekshiring.
- Natijani bitta `random_state` bilan baholab, "chuqur tarmoq yomon" deb umumiy xulosa chiqarish. Boshlang'ich og'irliklar tasodifiy, boshqa urug' bilan farq o'zgarishi mumkin.

```quiz
question: Bir xil ma'lumotda (32,) tarmoq test aniqligi 0.980, (32, 32) tarmoqniki 0.969, ikkalasining o'qitish aniqligi 1.000. Eng asosli xulosa qaysi?
options:
  - Ikkinchi qatlam bu ma'lumotda foyda bermadi, kichik farqni bir bo'linishga qarab umumlashtirib bo'lmaydi
  - Chuqur tarmoqlar har doim sayozlaridan yomon ishlaydi
  - Chuqur tarmoq underfitting holatida, unga yana qatlam qo'shish kerak
  - O'qitish aniqligi 1.000 bo'lgani uchun ikkala model ham ideal
answer: A
explain: Farq 0.011, bu bitta bo'linishdagi tasodifga ham bog'liq bo'lishi mumkin. Underfitting emas, chunki o'qitish aniqligi 1.000. O'qitish aniqligi yangi ma'lumotdagi sifat haqida gapirmaydi.
```

## Amaliy topshiriqqa ko'prik: A13

A13 da sizga dataset, yashirin neyronlar soni, `alpha` va test ulushi beriladi. Topshiriq uch qismdan iborat:

1. **MLP va test aniqligi** — 8-qadam. Pipeline tuzilishi, `hidden_layer_sizes` dagi vergul va `score` o'sha yerda. Dataset sizniki boshqa: nishon ustuni nomini shartdan oling.
2. **Parametrlar soni** — 6- va 7-qadamlar. `model[-1]` bilan tarmoqni olib, `coefs_` va `intercepts_` dagi massivlarning `size` lari yig'indisini hisoblaysiz. Natijani 6-qadamdagi formula bilan qo'lda tekshiring: sizning datasetingizda nechta belgi va nechta sinf bor?
3. **Chuqurroq to'r** — 8-qadamdagi taqqoslash. Shartdagi `better` qoidasiga diqqat qiling: teng aniqlikda qaysi qiymat yoziladi?

Boshlashdan oldin o'zingizni tekshiring:

- Datasetingizda sinflar soni 2 bo'lsa, chiqish qatlamida nechta neyron bo'ladi va bu parametrlar soniga qanday ta'sir qiladi?
- `hidden_layer_sizes=(10)` va `hidden_layer_sizes=(10,)` bir xilmi? Python da `(10)` kortej emas, oddiy son ekanini eslang.
- `n_params` ni faqat `coefs_` bo'yicha hisoblasangiz, javob qancha kam chiqadi?
- `acc` va `acc_deep` bir xil `train_test_split` bo'linishida hisoblanishi kerakmi? Nega?

Topshirgandan so'ng savollar sizning tarmog'ingiz haqida bo'ladi: masalan, yashirin neyronlar sonini ikki barobar oshirsangiz parametrlar soni qanday o'zgaradi.

## Xulosa va o'z-o'zini tekshirish

**Asosiy fikrlar:**

- Neyron ikki bosqichda ishlaydi: chiziqli qism `z = w·x + b` va faollashtirish `a = f(z)`. Logistik regressiya — sigmoidli bitta neyron.
- Perseptron xato qilganda og'irliklarni `η · (y − ŷ) · x` ga suradi, lekin faqat chiziqli ajraladigan masalalarni yechadi. XOR uchun yashirin qatlam kerak.
- Faollashtirishsiz istalgan sondagi qatlam bitta chiziqli modelga teng. Yashirin qatlamlarda odatda ReLU ishlatiladi.
- Parametrlar soni Σ (n_in · n_out + n_out). Ko'p sinfda chiqishda sinflar soncha neyron, ikki sinfda bitta neyron.
- `coefs_` va `intercepts_` o'qitilgan tarmoqning barcha og'irliklarini saqlaydi, `predict_proba` ular ustidagi oldinga o'tish.
- Kengroq yoki chuqurroq tarmoq avtomatik yaxshi emas: o'qitish va test natijasini birga ko'ring, `alpha` bilan regulyarizatsiya qiling.

**O'zingizni tekshiring:**

1. 20 belgili, 4 sinfli ma'lumotda `hidden_layer_sizes=(8, 8)` tarmoqning parametrlar sonini qo'lda hisoblang.
2. Do'stingiz "neyron tarmoqqa StandardScaler shart emas, u o'zi moslashadi" dedi. Gradient tushish nuqtai nazaridan unga nima deysiz?
3. Nega XOR ni yechgan qo'lda qurilgan tarmoqni gradient tushish bilan o'qitib bo'lmaydi? Pog'onali funksiyaning hosilasini eslang.

**Keyingi mavzu:** teskari tarqalish (backpropagation). 7-qadamda tarmoq natijani qanday hisoblashini ko'rdik. Endi minglab og'irlikning har biri yo'qotishga qanday ta'sir qilishini zanjir qoidasi bilan hisoblaymiz va tarmoq og'irliklarni qanday o'rganishini ko'ramiz.

**Manbalar:**

- I. Goodfellow, Y. Bengio, A. Courville. *Deep Learning*, MIT Press, 2016 — 6-bob ("Deep Feedforward Networks"), 6.1 (XOR misoli).
- A. Géron. *Hands-On Machine Learning*, 3-nashr, O'Reilly, 2022 — 10-bob ("Introduction to Artificial Neural Networks").
- M. Nielsen. *Neural Networks and Deep Learning*, Determination Press, 2015 — 1-bob.
- scikit-learn hujjati: "Neural network models (supervised)" — `MLPClassifier`, "Tips on Practical Use".

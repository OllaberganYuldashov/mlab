# Teskari tarqalish (backpropagation)

## Bu mavzuda nimani o'rganamiz

Oldingi mavzuda 32 neyronli tarmoq 2410 ta og'irlik bilan raqamlarni 98% aniqlikda tanidi. Bu og'irliklarni hech kim qo'lda yozmagan. Tarmoq har birini qaysi tomonga va qanchaga o'zgartirishni qayerdan biladi? Javob — teskari tarqalish algoritmi. U bitta oldinga va bitta orqaga o'tishda barcha og'irliklar uchun gradientni hisoblaydi. Zamonaviy chuqur o'qitishning hammasi, tasvir tanishdan til modellarigacha, shu algoritm ustida turadi.

Mavzu oxirida siz quyidagilarni bajara olasiz:

1. Gradient tushish qoidasini va o'rganish tezligining ta'sirini sonlar bilan **tushuntirasiz**.
2. Zanjir qoidasi yordamida bitta neyron va ikki qatlamli kichik tarmoq og'irliklari bo'yicha gradientni qo'lda **hisoblaysiz**.
3. Analitik gradientni sonli hosila bilan **tekshirasiz**.
4. Oldinga va orqaga o'tishni NumPy da matritsa ko'rinishida **yozasiz** va har qadamdagi massiv shaklini **asoslaysiz**.
5. Mini-batch, davr va yo'qolayotgan gradient tushunchalari asosida o'qitish muammolariga **tashxis qo'yasiz**.

**Oldingi bilim:** 4-mavzu (gradient tushish, MSE), 7-mavzu (sigmoid, log-loss), 16-mavzu (neyron, MLP, `coefs_`, `loss_curve_`). Matematik tahlildan hosila va murakkab funksiya hosilasi.

**Bu mavzuga alohida amaliy topshiriq yo'q.** U A13 dagi `loss_curve_`, `max_iter` va `alpha` ni chuqurroq tushunishga hamda 18–19-mavzulardagi konvolyutsion filtrlar qanday o'rganilishini tushunishga tayyorlaydi. 9-qadamda mustaqil mashq bor.

## Gradient tushish: qisqa eslatma

4-mavzuda ko'rganimizdek, [[yo'qotish funksiyasi|loss-function]] `L(w)` ni kamaytirish uchun og'irlikni [[gradient]] ga teskari tomonga suramiz:

**w ← w − η · ∂L/∂w**

[[Gradient tushish|gradient-descent]] ning bitta qadami uchun ikki narsa kerak: gradient qiymati va [[o'rganish tezligi|learning-rate]] `η`. Butun mavzu birinchisi haqida: ko'p qatlamli tarmoqda `∂L/∂w` ni qanday topish.

**Qo'lda hisoblaymiz.** `f(w) = (w − 3)²`, hosilasi `f'(w) = 2(w − 3)`. Boshlang'ich `w = 0`, `η = 0.1`.

1. 1-qadam: gradient 2 · (0 − 3) = −6, w = 0 − 0.1 · (−6) = **0.6**
2. 2-qadam: gradient 2 · (0.6 − 3) = −4.8, w = 0.6 + 0.48 = **1.08**

Har qadamda `w − 3` masofa (1 − 2η) = 0.8 ga ko'payadi: 3 → 2.4 → 1.92 ... Shuning uchun minimumga geometrik progressiya bilan yaqinlashamiz.

```python try
w, eta = 0.0, 0.1
for qadam in range(1, 26):
    grad = 2 * (w - 3)
    w = w - eta * grad
    if qadam in (1, 2, 5, 10, 25):
        print(f"{qadam:2d}-qadam | w = {w:.4f} | f(w) = {(w - 3) ** 2:.5f}")
```

**Kod izohi:**
- `grad = 2 * (w - 3)` — joriy nuqtadagi hosila.
- `w = w - eta * grad` — gradientga teskari tomonga qadam.
- **Kutilayotgan natija:** `w` qiymatlari `0.6`, `1.08`, `2.017`, `2.6779`, `2.9887`. 25-qadamda `f(w) = 0.00013`.

Bu misolda hosilani bitta formuladan oldik. Neyron tarmoqda `L` minglab og'irlikka bog'liq va qatlamlar ichiga yashiringan. Keyingi qadamlar shu hosilani topish usuli haqida.

## Zanjir qoidasi: bitta neyron

Bitta sigmoidli neyron va kvadratik xatoni olamiz. Hisob uch bosqichli zanjir:

**w → z = w·x + b → a = σ(z) → L = (a − y)²**

`w` ning `L` ga ta'siri zanjir orqali o'tadi. Murakkab funksiya hosilasi (zanjir qoidasi) bo'yicha:

**∂L/∂w = ∂L/∂a · ∂a/∂z · ∂z/∂w**

Har bir ko'paytuvchi oddiy, mahalliy hosila:

- `∂L/∂a = 2(a − y)`
- `∂a/∂z = σ(z) · (1 − σ(z)) = a · (1 − a)` — sigmoid hosilasining qulay ko'rinishi
- `∂z/∂w = x`, `∂z/∂b = 1`

**Qo'lda hisoblaymiz.** `x = 1.5`, `y = 1`, `w = 0.8`, `b = −0.2`.

1. Oldinga: z = 0.8 · 1.5 − 0.2 = **1.0**, a = σ(1) = **0.7311**, L = (0.7311 − 1)² = **0.0723**
2. ∂L/∂a = 2 · (0.7311 − 1) = **−0.5379**
3. ∂a/∂z = 0.7311 · 0.2689 = **0.1966**
4. ∂L/∂w = −0.5379 · 0.1966 · 1.5 = **−0.1586**
5. ∂L/∂b = −0.5379 · 0.1966 · 1 = **−0.1058**

Gradient manfiy, demak `w` va `b` ni oshirsak, yo'qotish kamayadi. Bu mantiqiy: `a = 0.73`, javob esa 1, chiqishni ko'tarish kerak.

Qo'lda hisobni qanday tekshirish mumkin? Hosilaning ta'rifi bo'yicha: `w` ni juda kichik `ε` ga o'zgartirib, `L` qanchaga o'zgarganini o'lchaymiz. **Sonli hosila:** `(L(w + ε) − L(w − ε)) / (2ε)`. Bu usul sekin (har og'irlik uchun ikki marta oldinga hisob), lekin analitik formulani tekshirish uchun juda qulay.

Ishga tushirishdan oldin taxmin qiling: sonli va analitik gradient nechanchi xonagacha mos keladi?

```python try
import numpy as np

sigmoid = lambda z: 1 / (1 + np.exp(-z))
x, y = 1.5, 1.0

def yoqotish(w, b):
    return (sigmoid(w * x + b) - y) ** 2

w, b = 0.8, -0.2
a = sigmoid(w * x + b)
dL_da = 2 * (a - y)
da_dz = a * (1 - a)
print(f"Analitik: dL/dw = {dL_da * da_dz * x:.6f}, dL/db = {dL_da * da_dz:.6f}")

eps = 1e-5
dw = (yoqotish(w + eps, b) - yoqotish(w - eps, b)) / (2 * eps)
db = (yoqotish(w, b + eps) - yoqotish(w, b - eps)) / (2 * eps)
print(f"Sonli:    dL/dw = {dw:.6f}, dL/db = {db:.6f}")
```

**Kod izohi:**
- `dL_da * da_dz * x` — zanjir qoidasidagi uchta mahalliy hosila ko'paytmasi.
- `yoqotish(w + eps, b) - yoqotish(w - eps, b)` — `w` ni ikki tomonga ozgina surib, `L` o'zgarishini o'lchaydi. Markaziy ayirma bir tomonlamadan aniqroq.
- **Kutilayotgan natija:** ikkala qatorda ham `dL/dw = -0.158631`, `dL/db = -0.105754`. Qo'lda olingan −0.1586 va −0.1058 ga mos.

```quiz
question: Sigmoidli neyronda a = 0.5, y = 1, x = 2, yo'qotish L = (a − y)². ∂L/∂w nechaga teng?
options:
  - −1.0
  - −0.25
  - −0.5
  - 0.25
answer: C
explain: ∂L/∂a = 2(0.5 − 1) = −1, ∂a/∂z = 0.5 · 0.5 = 0.25, ∂z/∂w = 2. Ko'paytma −0.5. −0.25 da x unutilgan, −1.0 da sigmoid hosilasi unutilgan, 0.25 da ishora yo'qolgan.
```

## Ikki qatlam: xato orqaga qanday tarqaladi

Endi yashirin qatlamli eng kichik tarmoq: bitta kirish, bitta tanh-neyron, bitta chiziqli chiqish. Yo'qotish sifatida `½(ŷ − y)²` olamiz: ½ ko'paytuvchi hosiladagi 2 ni qisqartiradi.

**x → h = tanh(w₁x) → ŷ = w₂h → L = ½(ŷ − y)²**

`w₂` chiqishga yaqin, uning gradienti bitta qadamda: `∂L/∂w₂ = (ŷ − y) · h`. `w₁` esa uzoqda: uning ta'siri `h` orqali, `h` ning ta'siri esa `w₂` orqali o'tadi:

**∂L/∂w₁ = (ŷ − y) · w₂ · (1 − h²) · x**

Bu yerda `1 − h²` — tanh hosilasi. Formulaga diqqat qiling: `(ŷ − y)` — chiqishdagi xato. U `w₂` ga ko'payib, yashirin neyronga "qaytariladi", keyin yashirin neyronning mahalliy hosilasiga ko'payadi. Xato signali chiqishdan kirish tomonga, qatlam-qatlam orqaga tarqaladi. [[Teskari tarqalish|backpropagation]] nomi shundan.

**Qo'lda hisoblaymiz.** `x = 1`, `y = 1`, `w₁ = 0.5`, `w₂ = 2`.

1. Oldinga: h = tanh(0.5) = **0.4621**, ŷ = 2 · 0.4621 = **0.9242**, L = ½ · (−0.0758)² = **0.00287**
2. Chiqishdagi xato: ŷ − y = **−0.0758**
3. ∂L/∂w₂ = −0.0758 · 0.4621 = **−0.0350**
4. Yashirin neyronga qaytgan xato: −0.0758 · 2 = **−0.1515**
5. tanh hosilasi: 1 − 0.4621² = **0.7864**
6. ∂L/∂w₁ = −0.1515 · 0.7864 · 1 = **−0.1192**

Muhim kuzatish: 4-bandda `w₂` ning **eski** qiymati ishlatildi. Shuning uchun avval barcha gradientlar hisoblanadi, og'irliklar esa undan keyin birdaniga yangilanadi.

Ishga tushirishdan oldin taxmin qiling: `η = 0.5` bilan bitta qadamdan keyin yo'qotish taxminan necha barobar kamayadi?

```python try
import numpy as np

def oldinga(w1, w2, x=1.0, y=1.0):
    h = np.tanh(w1 * x)
    y_hat = w2 * h
    return h, y_hat, 0.5 * (y_hat - y) ** 2

w1, w2, x, y = 0.5, 2.0, 1.0, 1.0
h, y_hat, L = oldinga(w1, w2)
xato = y_hat - y
g2 = xato * h
g1 = xato * w2 * (1 - h ** 2) * x
print(f"L = {L:.5f} | dL/dw1 = {g1:.4f} | dL/dw2 = {g2:.4f}")

eps = 1e-5
s1 = (oldinga(w1 + eps, w2)[2] - oldinga(w1 - eps, w2)[2]) / (2 * eps)
print(f"Sonli tekshiruv: dL/dw1 = {s1:.4f}")

w1, w2 = w1 - 0.5 * g1, w2 - 0.5 * g2
print(f"Yangi: w1 = {w1:.4f}, w2 = {w2:.4f}, L = {oldinga(w1, w2)[2]:.5f}")
```

**Kod izohi:**
- `oldinga` oldinga o'tishni bajaradi va oraliq qiymatlarni (`h`, `y_hat`) ham qaytaradi: orqaga o'tishda ular kerak bo'ladi.
- `g1` formulasi zanjir qoidasining to'rt ko'paytuvchisi: xato, `w2`, tanh hosilasi va `x`.
- Oxirgi qatorda ikkala og'irlik birdaniga, eski gradientlar bilan yangilanadi.
- **Kutilayotgan natija:** `L = 0.00287 | dL/dw1 = -0.1192 | dL/dw2 = -0.0350`, sonli tekshiruv `-0.1192`, yangilangandan keyin `w1 = 0.5596`, `w2 = 2.0175`, `L = 0.00029`. Bitta qadamda yo'qotish taxminan 10 barobar kamaydi.

```quiz
question: Ikki qatlamli tarmoqni o'qitishda o'rganish tezligi η qaysi bosqichda ishlatiladi?
options:
  - Oldinga o'tishda h ni hisoblashda
  - Chiqishdagi xato ŷ − y ni hisoblashda
  - Xatoni yashirin qatlamga qaytarishda
  - Og'irliklarni yangilashda
answer: D
explain: Gradient formulasida η yo'q, u faqat w ← w − η · ∂L/∂w qadamida qatnashadi. Oldinga o'tish, xato va uni orqaga qaytarish faqat og'irliklar va kirishlarga bog'liq.
```

## Matritsa ko'rinishida: NumPy da tarmoqni o'qitish

Haqiqiy tarmoqda har qatlamda ko'p neyron va ko'p misol bor, shuning uchun hisob matritsalar bilan yoziladi. 16-mavzudagi XOR ni endi qo'lda emas, gradient tushish bilan o'rgatamiz. Arxitektura 2–3–1: yashirin qatlamda tanh, chiqishda sigmoid, yo'qotish 7-mavzudagi log-loss.

Log-loss va sigmoid birga kelganda zanjir qoidasi chiroyli soddalashadi: chiqish neyronining chiziqli qismi bo'yicha gradient shunchaki `p − y`. Shuning uchun scikit-learn ham ikki sinfli chiqishda aynan shu juftlikni ishlatadi.

Shakllarni kuzatib boring (4 ta misol):

1. `X` (4, 2) → `X @ W1` (4, 3) → `h` (4, 3)
2. `h @ W2` (4, 1) → `p` (4, 1)
3. Orqaga: `d_z2 = (p − y) / 4` (4, 1) → `d_W2 = h.T @ d_z2` (3, 1), `W2` bilan bir xil shakl
4. `d_h = d_z2 @ W2.T` (4, 3) → `d_z1 = d_h · (1 − h²)` (4, 3) → `d_W1 = X.T @ d_z1` (2, 3)

Qoida: har og'irlikning gradienti o'sha og'irlik bilan bir xil shaklda bo'ladi. Shakllar mos kelmasa, formulada xato bor.

```python try
import numpy as np

rng = np.random.default_rng(0)
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=float)
y = np.array([[0], [1], [1], [0]], dtype=float)
W1, b1 = rng.normal(0, 1, (2, 3)), np.zeros(3)
W2, b2 = rng.normal(0, 1, (3, 1)), np.zeros(1)
sigmoid = lambda z: 1 / (1 + np.exp(-z))

for davr in range(1, 2001):
    h = np.tanh(X @ W1 + b1)
    p = sigmoid(h @ W2 + b2)
    loss = -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))
    d_z2 = (p - y) / len(X)
    d_W2, d_b2 = h.T @ d_z2, d_z2.sum(axis=0)
    d_z1 = (d_z2 @ W2.T) * (1 - h ** 2)
    d_W1, d_b1 = X.T @ d_z1, d_z1.sum(axis=0)
    W2, b2 = W2 - 0.5 * d_W2, b2 - 0.5 * d_b2
    W1, b1 = W1 - 0.5 * d_W1, b1 - 0.5 * d_b1
    if davr in (1, 100, 500, 2000):
        print(f"{davr:>4}-davr | loss: {loss:.4f}")
print("Tarmoq javobi:", p.ravel().round(3).tolist())
```

**Kod izohi:**
- Tsiklning birinchi uch qatori oldinga o'tish: yashirin qatlam, chiqish ehtimoli va log-loss.
- `d_z2 = (p - y) / len(X)` — sigmoid va log-loss juftligining gradienti, misollar bo'yicha o'rtacha olingani uchun 4 ga bo'linadi.
- `d_z2 @ W2.T` — xatoni yashirin qatlamga qaytarish (oldingi qadamdagi "xato · w₂"), `(1 - h ** 2)` — tanh hosilasi.
- `d_z1.sum(axis=0)` — siljish gradienti: siljish har misolga qo'shilgani uchun misollar bo'yicha yig'iladi.
- **Kutilayotgan natija:** loss `0.7435`, `0.2010`, `0.0129`, `0.0027` ga kamayadi. Tarmoq javobi `[0.0, 0.997, 0.997, 0.004]`, ya'ni XOR ning `[0, 1, 1, 0]` javobiga juda yaqin.

Bu kod scikit-learn dagi `MLPClassifier.fit` ichida bajariladigan ishning soddalashtirilgan nusxasi. `loss_curve_` dagi har bir son ana shu `loss` ning bitta davrdagi qiymati.

## O'rganish tezligi

O'rganish tezligi — tarmoqning eng sezgir [[giperparametri|hyperparameter]]. 2-qadamdagi `f(w) = (w − 3)²` misolida bitta qadamdan keyin masofa `w − 3` aynan (1 − 2η) ga ko'payadi. Shu ko'paytuvchiga qarab to'rt holatni oldindan aytish mumkin:

1. η = 0.01: ko'paytuvchi 0.98. Juda sekin yaqinlashish.
2. η = 0.1: ko'paytuvchi 0.8. Tez va bir tomonlama yaqinlashish.
3. η = 0.9: ko'paytuvchi −0.8. Har qadamda minimumdan sakrab o'tadi, lekin tebranib yaqinlashadi.
4. η = 1.05: ko'paytuvchi −1.1. Moduli 1 dan katta: har qadam masofani oshiradi, jarayon tarqaladi.

```python try
for eta in (0.01, 0.1, 0.9, 1.05):
    w = 0.0
    for _ in range(25):
        w = w - eta * 2 * (w - 3)
    print(f"eta = {eta:<4} | w = {w:8.3f} | f(w) = {(w - 3) ** 2:.4f}")
```

**Kod izohi:**
- Har `eta` uchun `w = 0` dan boshlab 25 qadam gradient tushish bajariladi.
- **Kutilayotgan natija:** `eta = 0.01` da `w = 1.190`, `f(w) = 3.2775` (hali uzoq); `0.1` da `2.989`; `0.9` da `3.011` (minimumning narigi tomonida); `1.05` da `w = 35.504`, `f(w) = 1056.5177` (tarqalish).

Tarmoqda ham xuddi shunday: `loss_curve_` sekin, deyarli to'g'ri chiziq bilan tushsa — η kichik; arra tishi kabi sakrasa yoki o'sib ketsa — η katta. `MLPClassifier` da bu parametr `learning_rate_init`.

**Nimaga e'tibor bering:** vidjetda `lr` ni 0.02, 0.25 va 1.05 qilib sinang. Qaysi qiymatda nuqta minimumning ikki tomonida sakraydi? Qaysi qiymatda 15 qadam yetmaydi?

```visual
widget: gradient-descent
title: Gradient tushish va o'rganish tezligi
start_x: -3.2
lr: 0.25
steps: 15
```

```quiz
question: Tarmoqning loss_curve_ grafigi har davrda sakrab, oxiri o'sib ketdi. Eng ehtimolli sabab va birinchi chora qaysi?
options:
  - O'rganish tezligi katta, uni kamaytirish kerak
  - O'rganish tezligi kichik, uni oshirish kerak
  - Davrlar kam, max_iter ni oshirish kerak
  - Yashirin neyronlar kam, ularni ko'paytirish kerak
answer: A
explain: Kichik η da yo'qotish sekin, lekin bir tekis tushadi. Davrlarni oshirish tarqalayotgan jarayonni to'xtatmaydi. Neyronlar soni sakrashning sababi emas.
```

## Mini-batch, davr va yangilanishlar soni

Gradientni qancha misol bo'yicha hisoblaymiz? Uchta yo'l bor:

1. **To'liq batch:** har yangilanish barcha misollar bo'yicha. Gradient aniq, lekin bitta qadam qimmat.
2. **Stoxastik (SGD):** har yangilanish bitta misol bo'yicha. Arzon, lekin juda shovqinli.
3. **[[Mini-batch|batch]]:** har yangilanish 32, 64 yoki 200 ta misol bo'yicha. Amaliyotdagi asosiy usul.

Bir davrda barcha misollar bir marta ko'riladi, lekin yangilanishlar soni batch o'lchamiga bog'liq.

**Qo'lda hisoblaymiz.** 1000 ta misol, batch 32. Bir davrda 1000 / 32 = 31.25, ya'ni 31 ta to'liq batch va 8 misolli bitta qoldiq: **32** yangilanish. 20 davrda **640** yangilanish. To'liq batch bilan esa 20 davrda atigi 20 ta.

Ishga tushirishdan oldin taxmin qiling: bir xil 20 davrda qaysi usul `y = 3x + 2` qonuniyatiga yaqinroq keladi?

```python try
import numpy as np

rng = np.random.default_rng(0)
x = rng.uniform(-1, 1, 1000)
y = 3 * x + 2 + rng.normal(0, 0.3, 1000)

for batch in (1000, 32):
    w, b, yangilanish = 0.0, 0.0, 0
    for davr in range(20):
        tartib = rng.permutation(1000)
        for s in range(0, 1000, batch):
            j = tartib[s:s + batch]
            xato = w * x[j] + b - y[j]
            w = w - 0.1 * 2 * np.mean(xato * x[j])
            b = b - 0.1 * 2 * np.mean(xato)
            yangilanish += 1
    mse = np.mean((w * x + b - y) ** 2)
    print(f"batch = {batch:>4} | yangilanishlar: {yangilanish} | w = {w:.3f}, b = {b:.3f} | MSE: {mse:.4f}")
```

**Kod izohi:**
- `rng.permutation(1000)` har davr boshida misollar tartibini aralashtiradi, shunda batch'lar har davrda boshqacha bo'ladi.
- `tartib[s:s + batch]` navbatdagi batch indekslari. Oxirgi batch qisqaroq bo'lishi mumkin.
- Gradient MSE ning `w` va `b` bo'yicha hosilasi, faqat batch dagi misollar bo'yicha o'rtacha.
- **Kutilayotgan natija:** `batch = 1000` da 20 yangilanish, `w = 2.237`, MSE `0.2819` (hali yetib kelmagan). `batch = 32` da 640 yangilanish, `w = 3.005`, `b = 2.006`, MSE `0.0948`, ya'ni shovqin darajasiga (0.3² = 0.09) yetdi.

`MLPClassifier` da `batch_size` sukut bo'yicha `min(200, n)`, `solver="adam"`. Adam — mini-batch gradient tushishining takomillashgan turi: u har og'irlik uchun qadam uzunligini o'tgan gradientlar asosida moslaydi. Shuning uchun `learning_rate_init` ni kamdan-kam o'zgartirishga to'g'ri keladi.

## Yo'qolayotgan va portlayotgan gradient

Orqaga o'tishda har qatlam gradientni o'zining mahalliy hosilasiga ko'paytiradi. 10 qatlam — 10 ta ko'paytuvchi. Agar ularning har biri 1 dan kichik bo'lsa, ko'paytma juda tez nolga yaqinlashadi.

**Qo'lda hisoblaymiz.** Sigmoid hosilasi σ(z)(1 − σ(z)) eng ko'pi bilan 0.25 (z = 0 da). 10 qatlamda eng yaxshi holatda ham 0.25¹⁰ ≈ **0.00000095**. Kirishga yaqin qatlamlar deyarli o'rganmaydi. Bu **yo'qolayotgan gradient** (vanishing gradient). ReLU ning hosilasi esa musbat `z` da aynan 1, shuning uchun ko'paytma so'nmaydi.

Teskari holat — ko'paytuvchilar 1 dan katta bo'lsa, gradient **portlaydi** (exploding gradient): og'irliklar ulkan qadamlar bilan sakraydi va sonlar `nan` ga aylanadi.

Quyida 10 qatlamli, har qatlamda 30 neyronli tasodifiy tarmoq uchun har qatlam og'irligining gradient kattaligini o'lchaymiz.

```python try
import numpy as np

def gradientlar(f, df, std, qatlamlar=10, n=30):
    rng = np.random.default_rng(1)
    Ws = [rng.normal(0, std, (n, n)) for _ in range(qatlamlar)]
    a = rng.normal(size=(64, n))
    kirishlar, zlar = [], []
    for W in Ws:
        kirishlar.append(a)
        z = a @ W
        zlar.append(z)
        a = f(z)
    g, natija = np.ones_like(a), []
    for i in reversed(range(qatlamlar)):
        g = g * df(zlar[i])
        natija.append(np.abs(kirishlar[i].T @ g).mean())
        g = g @ Ws[i].T
    return natija[::-1]

sig = lambda z: 1 / (1 + np.exp(-z))
s = gradientlar(sig, lambda z: sig(z) * (1 - sig(z)), std=1 / np.sqrt(30))
r = gradientlar(lambda z: np.maximum(z, 0), lambda z: (z > 0) * 1.0, std=np.sqrt(2 / 30))
print(f"Sigmoid | 1-qatlam: {s[0]:.2e} | 10-qatlam: {s[-1]:.2e}")
print(f"ReLU    | 1-qatlam: {r[0]:.2e} | 10-qatlam: {r[-1]:.2e}")
```

**Kod izohi:**
- Birinchi tsikl oldinga o'tish: har qatlam kirishi va `z` keyingi orqaga o'tish uchun saqlanadi.
- Ikkinchi tsikl orqaga o'tish: `g * df(z)` mahalliy hosilaga ko'paytirish, `kirishlar[i].T @ g` og'irlik gradienti, `g @ Ws[i].T` xatoni oldingi qatlamga qaytarish. 4-qadamdagi formulalarning o'zi.
- `std=np.sqrt(2 / 30)` — ReLU uchun mo'ljallangan He boshlang'ich qiymatlash usuli.
- **Kutilayotgan natija:** sigmoidda 1-qatlam gradienti `1.35e-06`, 10-qatlamniki `7.11e+00`, ya'ni besh milliondan ortiq barobar farq. ReLU da `5.48e+00` va `8.34e+00`, farq 1.5 barobar.

Chuqur tarmoqlarni barqaror o'qitish uchun bugun birga ishlatiladigan usullar:

1. Yashirin qatlamlarda ReLU va uning turlari.
2. To'g'ri boshlang'ich qiymatlash (He, Xavier): og'irliklar tarqalishi qatlam kengligiga moslanadi.
3. Batch normalization: qatlam kirishlarini barqaror shkalada ushlab turish.
4. Qoldiq ulanishlar (ResNet, 19-mavzuda) va gradientni kesish (gradient clipping).

```quiz
question: 20 qatlamli sigmoidli tarmoqda oxirgi qatlamlar o'rganmoqda, birinchi qatlamlarning og'irliklari deyarli o'zgarmayapti. Eng to'g'ri tashxis va chora qaysi?
options:
  - Portlayotgan gradient, o'rganish tezligini oshirish kerak
  - Yo'qolayotgan gradient, yashirin qatlamlarda ReLU ga o'tish kerak
  - Overfitting, alpha ni oshirish kerak
  - Batch juda katta, bitta misolli SGD ga o'tish kerak
answer: B
explain: Sigmoid hosilalari ko'paytmasi kirishga yaqin qatlamlarda gradientni so'ndiradi. Portlashda og'irliklar sakraydi, o'zgarmay qolmaydi. Overfitting va batch o'lchami bu belgining sababi emas.
```

## Mustaqil mashq va keyingi topshiriqlarga ko'prik

Bu mavzuga baholanadigan topshiriq yo'q, lekin uning g'oyalari ikki joyda kerak bo'ladi:

1. **A13 (MLP)** — challenge qismida `loss_curve_` ni chizib, `max_iter` va `alpha` ta'sirini tushuntirasiz. 6-qadam (o'rganish tezligi) va 5-qadam (loss qanday hisoblanadi) shunga asos.
2. **18–19-mavzular va A14 (konvolyutsiya)** — konvolyutsion filtrning 9 ta soni ham oddiy og'irlik. Haqiqiy CNN ularni aynan shu mavzudagi orqaga o'tish bilan o'rganadi. A14 da esa filtr sizga tayyor beriladi.

**Mashq (qog'oz va Python).** Bitta sigmoidli neyron, yo'qotish log-loss: `L = −(y · log a + (1 − y) · log(1 − a))`. Qiymatlar: `x = 2`, `y = 0`, `w = 0.5`, `b = 0`.

1. Oldinga o'tishni qo'lda bajaring: `z`, `a`, `L`.
2. ∂L/∂w ni zanjir qoidasi bilan toping. Ko'rsatma: log-loss va sigmoid uchun ∂L/∂z = a − y.
3. 3-qadamdagi kodni o'zgartirib, javobingizni sonli hosila bilan tekshiring.
4. `η = 1` bilan bitta qadam yangilang. Yo'qotish kamaydimi?

Boshlashdan oldin o'zingizni tekshiring:

- Nega orqaga o'tish oldinga o'tishda hisoblangan `h` va `z` qiymatlarini saqlashni talab qiladi?
- Og'irlik gradientining shakli qaysi massiv shakli bilan bir xil bo'lishi kerak?
- Sonli hosila nega o'qitishda emas, faqat tekshirishda ishlatiladi?

## Xulosa va o'z-o'zini tekshirish

**Asosiy fikrlar:**

- O'qitish — gradient tushish: `w ← w − η · ∂L/∂w`. Backpropagation faqat gradientni hisoblaydi, yangilashni optimizator qiladi.
- Zanjir qoidasi gradientni mahalliy hosilalar ko'paytmasiga ajratadi. Chiqishdagi xato og'irliklarga ko'payib, qatlam-qatlam orqaga uzatiladi.
- Avval barcha gradientlar eski og'irliklar bilan hisoblanadi, keyin hammasi birdaniga yangilanadi. Har gradient o'z og'irligi bilan bir xil shaklda.
- Analitik gradientni sonli hosila `(L(w + ε) − L(w − ε)) / 2ε` bilan tekshirish mumkin.
- η juda kichik bo'lsa o'qitish sekin, juda katta bo'lsa tebranadi yoki tarqaladi. Mini-batch bir davrda ko'p yangilanish beradi.
- Sigmoidli chuqur tarmoqlarda gradient yo'qoladi. ReLU, to'g'ri boshlang'ich qiymatlash va qoldiq ulanishlar bu muammoni yumshatadi.

**O'zingizni tekshiring:**

1. 3 qatlamli tarmoqda birinchi qatlam og'irligi gradienti nechta ko'paytuvchidan iborat bo'ladi? Har birini nomlang.
2. 60000 misolli datasetda batch 128 bilan 5 davr o'qitilsa, nechta yangilanish bo'ladi?
3. Talaba barcha og'irliklarni nol bilan boshladi va yashirin neyronlarning hammasi bir xil o'rganayotganini ko'rdi. Nega shunday bo'ldi? 4-qadamdagi formulalardan foydalaning.

**Keyingi mavzu:** konvolyutsion neyron tarmoqlar (CNN), 1-qism. MLP tasvirni 64 yoki 784 ta alohida son deb ko'radi va qo'shni piksellar munosabatini yo'qotadi. Kichik filtr tasvir bo'ylab sirpanib, mahalliy naqshlarni qanday topishini ko'ramiz.

**Manbalar:**

- I. Goodfellow, Y. Bengio, A. Courville. *Deep Learning*, MIT Press, 2016 — 6.5-bo'lim ("Back-Propagation and Other Differentiation Algorithms"), 8.1–8.5 (optimallashtirish).
- M. Nielsen. *Neural Networks and Deep Learning*, Determination Press, 2015 — 2-bob ("How the backpropagation algorithm works"), 5-bob (yo'qolayotgan gradient).
- A. Géron. *Hands-On Machine Learning*, 3-nashr, O'Reilly, 2022 — 10-bob, 11-bob ("Training Deep Neural Networks").
- D. E. Rumelhart, G. E. Hinton, R. J. Williams. "Learning representations by back-propagating errors", *Nature*, 323, 1986.

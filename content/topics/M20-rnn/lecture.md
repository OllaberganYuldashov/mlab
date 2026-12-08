# Rekurrent neyron tarmoqlar (RNN)

## Ketma-ketlik ma'lumotlari nima?

Shu paytgacha ko'rgan jadval va rasm modellarimiz har bir misolni mustaqil deb qaradi: 5-qator 4-qatorga bog'liq emas edi. Lekin real dunyoda **tartib va kontekst** hal qiluvchi ahamiyatga ega bo'lgan ma'lumotlar juda ko'p: jumladagi so'zlar ketma-ketligi, nutq signali, kundalik havo harorati, elektr yuklamasi yoki aksiyalar narxi.

"Mushuk sichqonni quvladi" va "Sichqon mushukni quvladi" jumlalarida so'zlar bir xil, lekin tartib ma'noni butunlay o'zgartiradi (matn modellari avval jumlani [[tokenizatsiya|tokenization]] va [[embedding]] orqali sonli vektorlarga o'tkazadi). Oddiy [[MLP|mlp]] bunday o'zgaruvchan uzunlikdagi ketma-ketliklarni yaxshi qayta ishlay olmaydi. [[RNN (Recurrent Neural Network)|rnn]] esa har bir vaqt qadamidan keyingisiga "xotira" — **yashirin holat (`h`)** ni uzatib boradi.

## RNN ning bitta vaqt qadami

RNN har bir `t` vaqt qadamida ikkita kirishni birlashtiradi: joriy element `xₜ` va oldingi qadamdan kelgan yashirin holat `hₜ₋₁`. Yangi holat `hₜ = tanh(Wₓ·xₜ + Wₕ·hₜ₋₁ + b)` formulasi bilan hisoblanadi.

Eng muhim xususiyat — **vaqt bo'ylab og'irliklarni bo'lishish**: `Wₓ`, `Wₕ` va `b` barcha vaqt qadamlarida aynan bir xil! Shuning uchun bitta RNN 5 so'zli jumlani ham, 50 so'zli matnni ham bir xil parametrlar bilan o'qiy oladi:

```python try
import numpy as np

rng = np.random.default_rng(0)
Wx, Wh, b = rng.normal(0, 0.5, (3, 1)), rng.normal(0, 0.5, (3, 3)), np.zeros(3)
h = np.zeros(3)
ketma_ketlik = [0.1, 0.5, 0.9, 0.4, -0.2]
for t, x in enumerate(ketma_ketlik):
    h = np.tanh(Wx @ [x] + Wh @ h + b)
    print(f"t = {t} | x = {x:4.1f} | h = {h.round(3)}")
```

**Kod izohi:**
- `Wx`, `Wh`, `b` — joriy kirish `x` va oldingi yashirin holat `h` uchun umumiy (hamma vaqt qadamida bir xil) og'irlik matritsalari.
- `h = np.zeros(3)` — 0-qadam oldidan 3 o'lchovli boshlang'ich xotira vektorini nol bilan yaratadi.
- `h = np.tanh(Wx @ [x] + Wh @ h + b)` — yangi kirish va oldingi holatni birlashtirib `(-1, 1)` oralig'idagi yangi yashirin holatni hisoblaydi.
- **Kutilayotgan natija:** har vaqt qadamida (`t = 0..4`) yangilangan 3 elementli `h` vektori chop etiladi.

```quiz
question: RNN ning oddiy tarmoqdan asosiy farqi nimada?
options:
  - Oldingi qadamlardan yashirin holatni (xotirani) olib yuradi
  - Faqat rasmlar bilan ishlaydi
  - Og'irliklari yo'q
answer: A
explain: Har bir qadamda hₜ oldingi hₜ₋₁ holatiga bog'liq bo'ladi.
```

## Ketma-ketlik vazifalarining turlari

RNN moslashuvchanligi tufayli kirish va chiqish soniga qarab to'rt xil sxemada ishlaydi:
- **Ko'pdan-birga (many-to-one):** butun sharh matnini o'qib, bitta baho chiqarish (ijobiy/salbiy tahlil).
- **Birdan-ko'pga (one-to-many):** bitta rasm vektoridan so'zma-so'z tavsif (caption) yaratish.
- **Ko'pdan-ko'pga (sinxron):** har bir so'zga uning so'z turkumi yoki ism/joy yorlig'ini berish.
- **Ko'pdan-ko'pga (Encoder–Decoder):** bir tildagi jumlani o'qib, boshqa tilga tarjima qilish.

## Vaqt qatori bashorati va sirpanuvchi oyna

Vaqt qatori bashoratida asosiy vazifa — oldingi `k` ta kuzatuvdan kelgusi qiymatni topishdir. Bu usul **sirpanuvchi oyna (sliding window)** deyiladi: `[yₜ₋ₖ, …, yₜ₋₁] → yₜ`. Muhim qoida: vaqt qatorini hech qachon tasodifiy aralashtirmang — o'qitish qismi o'tmishda, test qismi esa kelajakda bo'lishi shart!

Quyidagi kodda shovqinli sinus to'lqinida 10 qadamlik oyna bilan neyron tarmoq o'qitib, kelajakdagi qiymatlarni bashorat qilib ko'ramiz:

```python try
import numpy as np
import matplotlib.pyplot as plt
from sklearn.neural_network import MLPRegressor

rng = np.random.default_rng(0)
t = np.arange(300)
qator = np.sin(t / 10) + rng.normal(0, 0.05, 300)
k = 10
X = np.array([qator[i:i + k] for i in range(len(qator) - k)])
y = qator[k:]
model = MLPRegressor(hidden_layer_sizes=(32,), max_iter=500, random_state=0).fit(X[:220], y[:220])
bashorat = model.predict(X[220:])
plt.plot(range(220 + k, 300), y[220:], label="Haqiqiy")
plt.plot(range(220 + k, 300), bashorat, label="Bashorat")
plt.xlabel("Vaqt qadami")
plt.ylabel("Qiymat")
plt.legend()
print("Test MAE:", round(float(np.mean(np.abs(y[220:] - bashorat))), 4))
```

**Kod izohi:**
- `qator[i:i + k]` (sirg'aluvchi oyna, `k = 10`) — oxirgi 10 ta qiymatdan kirish vektori `X`, keyingi 11-qiymatdan esa nishon `y` tuzadi.
- `X[:220]` va `X[220:]` — vaqt tartibini buzmasdan dastlabki qismini o'qitishga, oxirgi qismini testga ajratadi (kelajakdan o'tmishga sizish yo'q).
- `MLPRegressor(hidden_layer_sizes=(32,), ...).fit(...)` — 10 ta o'tmish nuqtadan keyingi qiymatni bashoratlovchi neyron regressorni o'qitadi.
- `np.mean(np.abs(y[220:] - bashorat))` — test oralig'idagi o'rtacha mutlaq xatoni (`MAE`) hisoblaydi.
- **Kutilayotgan natija:** bashorat chizig'i haqiqiy sinusoidani yaqindan takrorlaydi va `Test MAE` taxminan `0.05–0.07` chiqadi.

## Vaqt bo'ylab teskari tarqalish (BPTT)

RNN ni o'qitish uchun u barcha vaqt qadamlari bo'ylab uzun zanjir kabi "yoyib" chiqiladi va odatiy [[backpropagation]] qo'llanadi — bu **BPTT (Backpropagation Through Time)** deyiladi.

Biroq `T` ta qadam orqaga qaytishda bir xil `Wₕ` matritsasi va `tanh` hosilasi ketma-ket `T` marta ko'paytiriladi. Agar ko'paytuvchi `1` dan kichik bo'lsa (masalan, `0.7`), [[gradient]] eksponensial tezlikda nolga tushadi (**yo'qolayotgan gradient**); agar `1` dan katta bo'lsa (masalan, `1.3`), cheksizlikka qarab **portlaydi**!

```python try
for k in (0.7, 1.0, 1.3):
    qiymatlar = [round(k ** qadam, 4) for qadam in (1, 5, 15, 30)]
    print(f"ko'paytuvchi = {k} | 1, 5, 15, 30-qadamda: {qiymatlar}")
```

**Kod izohi:**
- `k ** qadam` — teskari tarqalishda bir xil og'irlik ko'paytuvchisi `qadam` marta ko'paytirilganda gradient kattaligi qanday o'zgarishini modellashtiradi.
- `for k in (0.7, 1.0, 1.3)` — `1` dan kichik, `1` ga teng va `1` dan katta holatlarni `1, 5, 15, 30`-qadamlarda solishtiradi.
- **Kutilayotgan natija:** `0.7` da gradient nolga so'nib ketadi (vanishing), `1.3` da esa 30-qadamda `2620` gacha portlab ketadi (exploding).

## Oddiy RNN ning qisqa xotira cheklovi

Gradient yo'qolishi tufayli oddiy RNN oxirgi 5–10 qadamdagi yaqin kontekstni yaxshi eslaydi, lekin 40–50 qadam oldin aytilgan muhim ma'lumotni deyarli unutib qo'yadi. Bundan tashqari, `hₜ` ni hisoblash uchun avval `hₜ₋₁` tayyor bo'lishi kerakligi sababli RNN ketma-ketlikni GPU da parallel hisoblashda qiynaladi.

Gradient portlashini **gradient clipping** (gradient normasini chegaralash) bilan jilovlash oson, lekin gradient yo'qolishini yengish uchun tarmoq ichki tuzilmasini o'zgartirish — ya'ni **darvozali (gated)** xotira qo'shish talab etildi.

## Interaktiv tajriba: gradient qadami va portlash (exploding) hodisasi

RNN da vaqt bo'ylab teskari tarqalish (BPTT) paytida gradientlar ko'p marta ko'paytiriladi. Qadam kattaligi nazoratdan chiqsa, yangilanishlar haddan tashqari katta bo'lib **portlovchi gradient (exploding gradient)** yuz beradi.

**Nimaga e'tibor bering:** katta `lr` (`0.9–1.1`) da qadamlar qanday keskin sakrab tebranishini, keyin `lr` ni `0.2` ga tushirib (yoki amalda gradient clipping qo'llaganda) jarayon qanday barqarorlashishini kuzating.

```visual
widget: gradient-descent
title: Katta qadam (tebranish/portlash) vs barqaror o'qitish
start_x: 3.2
lr: 0.9
steps: 12
```

```quiz
question: RNN o'qitishda gradientlar haddan tashqari kattalashib (exploding) ketishiga qarshi qaysi usul ishlatiladi?
options:
  - Gradient clipping (gradient uzunligini chegaralash) va mos o'rganish tezligi
  - Barcha og'irliklarni 0 ga tenglash
  - Vaqt qatorini aralashtirib tashlash
answer: A
explain: Gradient clipping haddan tashqari katta gradientlarni chegaralab, o'qitishning barqaror davom etishini ta'minlaydi.
```

## RNN dan LSTM, GRU va Transformerlargacha

Bugungi kunda katta til modellari (LLM) va mashina tarjimasida barcha so'zlarni bir vaqtda parallel ko'ra oladigan [[Transformer|transformer]] (attention mexanizmi) yetakchilik qilmoqda. Shunga qaramay, RNN dan kelib chiqqan yashirin holat, BPTT va sirpanuvchi oyna tushunchalari vaqt qatorlari, audio va oqimli sensor ma'lumotlarida hamon asosiy poydevor bo'lib qolmoqda. Keyingi mavzuda oddiy RNN ning xotira muammosini yechgan [[LSTM|lstm]] va [[GRU|gru]] ni o'rganamiz.

```quiz
question: Vaqt qatorida modelni o'qitish va testga ajratishda nima uchun tasodifiy aralashtirish (shuffle=True) noto'g'ri?
options:
  - Kelajakdagi nuqtalar o'qitishga tushib qolib, o'tmishni bashorat qilishga ma'lumot sizadi
  - Python ro'yxatlarini aralashtirib bo'lmaydi
  - Vaqt qatorida hamma qiymat bir xil bo'ladi
answer: A
explain: Real hayotda faqat o'tmish ma'lumotidan kelajak bashorat qilinadi; aralashtirish data leakage yaratadi.
```

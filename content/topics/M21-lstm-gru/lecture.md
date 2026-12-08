# LSTM va GRU

## Uzoq xotira muammosi

Quyidagi jumlani o'qing: *"Men bolaligimda Samarqandda ulg'ayganman, ko'p yillar sayohat qildim va har xil tillarni o'rgandim, lekin baribir eng yaxshi ko'rgan taomim — ___"*. Bo'sh o'rinni to'g'ri to'ldirish uchun 15–20 so'z oldindagi *"Samarqand"* konteksti kerak.

Oddiy [[RNN|rnn]] da barcha axborot bitta `hₜ` vektoridan qayta-qayta `tanh` va matritsa ko'paytmasi orqali o'tgani uchun uzoqdagi ma'lumot har qadamda "yuvilib ketadi". 1997-yilda Xoxrayter va Shmidxuber bu muammoni hal qiladigan [[LSTM (Long Short-Term Memory)|lstm]] arxitekturasini taklif qildilar.

## LSTM: hujayra holati va uchta darvoza

LSTM ning bosh g'oyasi — qisqa muddatli holat `hₜ` yoniga alohida **hujayra holati (`cₜ`, cell state)** qo'shishdir. `cₜ` ni tarmoq bo'ylab to'g'ri o'tadigan "xotira konveyeri" deb tasavvur qiling: ma'lumot unga faqat kichik qo'shish amallari bilan yangilanadi, shuning uchun [[gradient]] uzoq masofaga so'nmasdan yetib boradi.

Bu konveyerni [[sigmoid]] (`0..1`) chiqishli uchta aqlli **darvoza (gate)** boshqaradi:
- **Unutish darvozasi (`f`):** eski xotiradan (`cₜ₋₁`) qaysi qismini o'chirish (`0`) yoki saqlash (`1`).
- **Kirish darvozasi (`i`):** yangi nomzod axborotdan (`c̃ₜ`) qaysi qismini xotiraga yozish.
- **Chiqish darvozasi (`o`):** hujayra holatidan nimani joriy chiqish `hₜ` ga berish.

Asosiy tenglamalar: `cₜ = f · cₜ₋₁ + i · c̃ₜ` va `hₜ = o · tanh(cₜ)`.

```quiz
question: LSTM da qaysi darvoza eski xotiradan nimani o'chirishni hal qiladi?
options:
  - Kirish darvozasi
  - Unutish darvozasi
  - Chiqish darvozasi
answer: B
explain: "cₜ = f·cₜ₋₁ + i·c̃ₜ formulasida f eski xotirani qancha qoldirishni belgilaydi."
```

## LSTM qadamini NumPy'da ishga tushirish

LSTM ning ichki mexanizmini amalda ko'rish uchun quyidagi kodda 4 o'lchamli kichik LSTM hujayrasini yozamiz. Birinchi qadamda kuchli signal (`1.0`) beramiz, keyingi to'rt qadamda esa kirish nol (`0.0`) bo'lib turadi. Shunda yangi axborot kirmayotgan paytda ham hujayra holati `c` dastlabki signal izini qanday saqlab qolishini va unutish darvozasi `f` ning o'rtacha qiymati qanday o'zgarishini aniq kuzatish mumkin:

```python try
import numpy as np

sigmoid = lambda z: 1 / (1 + np.exp(-z))
rng = np.random.default_rng(0)
n = 4
W = {g: rng.normal(0, 0.5, (n, n + 1)) for g in "fioc"}
h, c = np.zeros(n), np.zeros(n)

for qadam, x in enumerate([1.0, 0.0, 0.0, 0.0, 0.0]):
    z = np.concatenate([h, [x]])
    f, i, o = sigmoid(W["f"] @ z), sigmoid(W["i"] @ z), sigmoid(W["o"] @ z)
    c = f * c + i * np.tanh(W["c"] @ z)
    h = o * np.tanh(c)
    print(f"t={qadam} | c = {c.round(3)} | unutish o'rtacha: {f.mean():.2f}")
```

**Kod izohi:**
- `W = {g: rng.normal(...) for g in "fioc"}` — LSTM ning 4 ta bloki (`f` — unutish, `i` — kirish, `o` — chiqish darvozalari va `c` — nomzod xotira) uchun og'irlik matritsalarini yaratadi.
- `z = np.concatenate([h, [x]])` — oldingi yashirin holat `h` va joriy kirish `x` ni bitta vektorga birlashtiradi.
- `c = f * c + i * np.tanh(W["c"] @ z)` — eski xotiraning `f` ulushini saqlab, yangi axborotning `i` ulushini qo'shadi; `h = o * np.tanh(c)` esa chiqish holatini hisoblaydi.
- **Kutilayotgan natija:** birinchi qadamda `x=1.0` kirgandan keyin ham keyingi `0.0` qadamlar davomida xotira `c` darrov yo'qolib ketmasligi ko'rinadi.

## Unutish darvozasi xotirani qanday saqlaydi?

Darvoza qiymati `1` ga yaqin bo'lsa "eshik ochiq" (axborot o'tadi), `0` ga yaqin bo'lsa "eshik yopiq" (axborot to'xtaydi). Agar tarmoq biror so'zni uzoq saqlashi kerakligini o'rgansa, unutish darvozasini `f ≈ 0.99` ga yaqin ushlab turadi; yangi mavzu boshlanganda esa `f ≈ 0.1` qilib eski kontekstni tozalaydi.

Quyidagi grafikda `f = 0.5`, `0.9` va `0.99` bo'lganda dastlabki `1.0` xotira 50 qadam davomida qanday saqlanishini taqqoslang:

```python try
import matplotlib.pyplot as plt

for f in (0.5, 0.9, 0.99):
    c, iz = 1.0, []
    for _ in range(50):
        c = f * c
        iz.append(c)
    plt.plot(iz, label=f"f = {f}")
    print(f"f = {f:<4} | 50-qadamda qolgan xotira: {c:.4f}")
plt.xlabel("Vaqt qadami")
plt.ylabel("Xotirada qolgan ulush")
plt.title("Unutish darvozasining uzoq xotiraga ta'siri")
plt.legend()
```

**Kod izohi:**
- `c = f * c` — har vaqt qadamida xotira hujayrasidan qancha ulush (`f`) saqlanib qolishini 50 qadam davomida hisoblaydi va `iz` ro'yxatiga yig'adi.
- `plt.plot(iz, label=f"f = {f}")` — uchta unutish darvozasi qiymati (`0.5`, `0.9`, `0.99`) uchun pasayish egri chiziqlarini bitta grafikda solishtiradi.
- **Kutilayotgan natija:** `f = 0.5` da xotira bir necha qadamda nolga tushadi, `f = 0.99` da esa 50-qadamda ham `~60.5%` saqlanib qoladi.

## GRU — ixcham va tezkor muqobil

2014-yilda [[GRU (Gated Recurrent Unit)|gru]] taklif etildi — bu LSTM ning soddalashtirilgan, ixchamroq ko'rinishi. GRU da alohida `cₜ` hujayra holati yo'q (faqat bitta `hₜ` bor) va uchta o'rniga ikkita darvoza ishlaydi:
- **Yangilash darvozasi (`z`):** eski holatdan qanchasini saqlab, yangisidan qanchasini qo'shishni birga boshqaradi (`hₜ = (1 - z)·hₜ₋₁ + z·h̃ₜ`).
- **Qayta o'rnatish darvozasi (`r`):** yangi nomzod holatni hisoblashda o'tmishni qanchalik hisobga olishni belgilaydi.

GRU da og'irlik matritsalari kamroq (LSTM dan ~25% kam parametr), shuning uchun u tezroq o'qitiladi va kichikroq datasetlarda kamroq [[overfitting]] qiladi.

## LSTM va GRU ni parametrlar bo'yicha solishtirish

Bir xil kirish (`d`) va yashirin holat (`n`) o'lchamida oddiy RNN, GRU va LSTM nechta o'rgatiladigan parametr talab qilishini hisoblab ko'ramiz. LSTM da to'rtta chiziqli blok (`f, i, o, c̃`), GRU da uchta blok (`z, r, h̃`), oddiy RNN da esa atigi bitta blok bor. Parametrlar soni bevosita GPU xotirasi sarfi, bitta [[epoxa|epoch]] tezligi va kichik datasetlarda overfitting xavfiga ta'sir qiladi:

```python try
d, n = 32, 64
bir_blok = n * (d + n + 1)
print(f"Kirish d={d}, yashirin n={n}:")
print(f"  Oddiy RNN: {1 * bir_blok:,} parametr")
print(f"  GRU (3x):  {3 * bir_blok:,} parametr")
print(f"  LSTM (4x): {4 * bir_blok:,} parametr")
```

**Kod izohi:**
- `bir_blok = n * (d + n + 1)` — bitta chiziqli darvoza bloki (`d` ta kirish + `n` ta yashirin holat + `1` ta bias) uchun o'rganiladigan parametrlar sonini hisoblaydi.
- `1x`, `3x`, `4x` — oddiy RNN (1 blok), GRU (3 darvoza bloki) va LSTM (4 blok) o'rtasidagi hisoblash narxi farqini ko'rsatadi.
- **Kutilayotgan natija:** `d=32, n=64` da oddiy RNN `6,208`, GRU `18,624`, LSTM esa `24,832` ta parametrga ega ekani chiqadi.

## Interaktiv tajriba: LSTM/GRU darvozalaridagi Sigmoid va Tanh

LSTM va GRU darvozalari (unutish, kirish, chiqish) **Sigmoid** funksiyasidan foydalanadi — uning chiqishi `0` (butunlay yopiq/unutish) va `1` (to'liq ochiq/saqlash) oralig'ida bo'ladi. Yangi nomzod xotira esa **Tanh** (`-1` dan `+1` gacha) orqali hisoblanadi.

**Nimaga e'tibor bering:** aktivatsiyani **Sigmoid** va **Tanh** o'rtasida almashtiring — Sigmoid chiqishi hech qachon `0` dan tushmasligi va `1` dan oshmasligini (darvoza koeffitsiyenti), Tanh esa `-1..+1` oralig'ida simmetrik ekanini kuzating.

```visual
widget: neuron
title: "LSTM/GRU darvozalari: Sigmoid (0..1) va Tanh (-1..1)"
```

```quiz
question: LSTM dagi unutish darvozasi (forget gate) nima uchun Sigmoid aktivatsiyasidan foydalanadi?
options:
  - Chiqish 0 va 1 oralig'ida bo'lib, eski xotiraning qancha qismini saqlashni foizdek boshqaradi
  - Chiqishni manfiy cheksizlikka tushirish uchun
  - Faqat butun sonlar qaytarish uchun
answer: A
explain: Sigmoid qiymati 0 bo'lsa eski xotira unutiladi, 1 bo'lsa to'liq saqlanadi, oraliq qiymatda esa qisman saqlanadi.
```

## Qaysi birini tanlash kerak?

Amaliy loyihada tanlov quyidagi mantiqqa asoslanadi:
- **Boshlash uchun GRU:** arxitekturasi sodda, parametrlar kamroq va tezroq tajriba o'tkazish imkonini beradi.
- **Juda uzun va murakkab ketma-ketliklar (ko'p ma'lumot bo'lsa) — LSTM:** alohida `c` xotira kanali qo'shimcha moslashuvchanlik beradi.
- **Ikki yo'nalishli (Bidirectional) variant:** agar butun jumla oldindan ma'lum bo'lsa (masalan, matn tasnifi), ketma-ketlikni ham chapdan o'ngga, ham o'ngdan chapga o'qish aniqlikni oshiradi.

Eng ishonchli qoida: kichik tajribada GRU va LSTM ni bir xil [[validatsiya to'plamida|validation-set]] solishtirib tanlash.

```quiz
question: Bir xil kirish va yashirin o'lchamda GRU ning LSTM ga nisbatan asosiy muhandislik ustunligi nimada?
options:
  - Parametrlari taxminan 25 foiz kamroq bo'lib, tezroq o'qitiladi va ko'pincha yaqin sifat beradi
  - Unda umuman darvozalar yo'q
  - U faqat rasmlarni tasniflash uchun ishlatiladi
answer: A
explain: GRU da 3 ta blok (2 darvoza + nomzod), LSTM da esa 4 ta blok bor; shuning uchun GRU ixchamroq va tezroq.
```

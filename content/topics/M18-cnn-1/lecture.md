# Svertkali neyron tarmoqlar (CNN), 1-qism

## Rasm — kompyuter uchun sonlar matritsasi

Inson ko'zi rasmga qaraganda darhol raqamni, yuzni yoki yo'l belgisini ko'radi. Kompyuter uchun esa kulrang (grayscale) rasm shunchaki piksellar yorqinligidan iborat 2D sonlar matritsasidir (rangli RGB rasm esa uchta kanal: qizil, yashil, ko'k matritsalar to'plami).

Oddiy [[MLP|mlp]] rasmni qabul qilish uchun matritsani bitta uzun 1D vektorga yoyib yuboradi. Natijada bir-birining tepasida va yonida turgan qo'shni piksellarning fazoviy bog'liqligi yo'qoladi, rasm biroz o'ngga siljisa esa tarmoq uni tamoman boshqa obyekt deb qabul qiladi. Quyida `digits` dagi 8×8 raqam aslida qanday sonlar matritsasi ekanini ko'ring:

```python try
import matplotlib.pyplot as plt
from sklearn.datasets import load_digits

digits = load_digits()
rasm = digits.images[0]
plt.imshow(rasm, cmap="gray_r")
plt.title(f"Haqiqiy raqam: {digits.target[0]} (8×8 piksel)")
print("Matritsa o'lchami:", rasm.shape)
print(rasm.astype(int))
```

**Kod izohi:**
- `digits.images[0]` — birinchi qo'lyozma raqamni `8×8` o'lchamli 2D piksel matritsasi (qiymatlar `0..16`) sifatida oladi.
- `plt.imshow(rasm, cmap="gray_r")` — raqamli matritsani teskari kulrang palitrada (`0` — oq, `16` — qora) tasvir sifatida chizadi.
- `rasm.astype(int)` — har bir pikselning aniq butun son qiymatini matn ko'rinishida chop etadi.
- **Kutilayotgan natija:** `0` raqami tasviri hamda unga mos `8×8` sonlar jadvali chiqadi.

## Svertka (convolution) amali

[[Svertkali neyron tarmoq (CNN)|cnn]] rasmni yoymasdan, uning ustida kichik [[filtr (kernel)|filter]] — masalan, `3×3` oyna — bilan qadamma-qadam siljiydi. Har bir pozitsiyada oynaning 9 ta qiymati rasmning mos 9 ta pikseli bilan elementma-element ko'paytirilib qo'shiladi va bitta natija soni hosil qilinadi.

Filtr butun rasm bo'ylab yurib chiqqach, yangi 2D matritsa — **belgilar xaritasi (feature map)** paydo bo'ladi. Agar filtr vertikal chiziqni qidirishga moslangan bo'lsa, xaritada rasmning vertikal qirralari bor joylarida katta qiymatlar yonib chiqadi:

```python try
import numpy as np
import matplotlib.pyplot as plt
from sklearn.datasets import load_digits

digits = load_digits()
def svertka(rasm, filtr):
    h, w = rasm.shape[0] - filtr.shape[0] + 1, rasm.shape[1] - filtr.shape[1] + 1
    return np.array([[np.sum(rasm[i:i + 3, j:j + 3] * filtr) for j in range(w)] for i in range(h)])

vertikal = np.array([[1, 0, -1], [1, 0, -1], [1, 0, -1]])
gorizontal = vertikal.T
fig, ax = plt.subplots(1, 3, figsize=(8, 3))
ax[0].imshow(digits.images[0], cmap="gray_r")
ax[0].set_title("Asl rasm (8×8)")
ax[1].imshow(svertka(digits.images[0], vertikal), cmap="coolwarm")
ax[1].set_title("Vertikal chegaralar (6×6)")
ax[2].imshow(svertka(digits.images[0], gorizontal), cmap="coolwarm")
ax[2].set_title("Gorizontal chegaralar (6×6)")
```

**Kod izohi:**
- `svertka(rasm, filtr)` — `3×3` filtr oynasini `8×8` rasm bo'ylab sirg'altirib, har joyda elementma-element ko'paytma yig'indisini hisoblaydi va `6×6` xususiyat xaritasini qaytaradi.
- `vertikal` va `gorizontal = vertikal.T` — chap-o'ng (vertikal) va yuqori-past (gorizontal) yorqinlik sakrashlarini aniqlovchi filtr matritsalari.
- `plt.subplots(1, 3, ...)` — asl rasm va ikki filtr natijasini yonma-yon chizadi.
- **Kutilayotgan natija:** `0` raqamining chap/o'ng qirralari vertikal filtrda, yuqori/pastki qirralari esa gorizontal filtrda yorqin ajralib chiqadi.

## Padding va Stride tushunchalari

Yuqoridagi misolga e'tibor bering: `8×8` rasmga `3×3` filtr qo'llanganda chiqish `6×6` ga kichrayib qoldi va chekkadagi piksellar markazdagilarga qaraganda kamroq marta ishlatildi. Chiqish o'lchamini boshqarish uchun ikkita parametr mavjud:

- **Padding (`p`):** rasm atrofiga nollardan iborat ramka qo'shish. `3×3` filtrda `p = 1` berilsa, chiqish o'lchami kirish bilan bir xil (`8×8`) qoladi ("same padding").
- **Stride (`s`):** filtrning har qadamda necha piksel siljishi. `s = 1` — bitta piksel, `s = 2` — ikki piksel sakrab, xarita o'lchamini ikki barobar qisqartiradi.

Umumiy chiqish o'lchami formulasi: `out = floor((N + 2p - K) / s) + 1`.

## O'rganiladigan filtrlar ierarxiyasi

Yuqorida vertikal va gorizontal filtr raqamlarini o'zimiz qo'lda yozdik. Haqiqiy CNN da esa hech kim filtrni qo'lda o'ylab topmaydi — har bir filtrning 9 ta soni oddiy **o'rganiladigan og'irliklar** bo'lib, ular o'qitish davomida [[backpropagation]] orqali ma'lumotdan avtomatik topiladi.

Chuqur CNN da ajoyib **belgilar ierarxiyasi** shakllanadi: birinchi qatlamlar oddiy qirralar, chiziqlar va rang o'tishlarini taniydi; o'rta qatlamlar ulardan burchaklar, halqalar va naqshlarni yig'adi; oxirgi qatlamlar esa ko'z, g'ildirak yoki butun obyekt qismlarini ajrata oladi.

```quiz
question: Svertka qatlamida filtr qiymatlari qayerdan keladi?
options:
  - Dasturchi qo'lda yozadi
  - O'qitish jarayonida backpropagation bilan o'rganiladi
  - Rasmning o'rtacha qiymatidan
answer: B
explain: Filtrlar — tarmoqning o'rganiladigan og'irliklari; backpropagation ularni ma'lumotga moslab yangilaydi.
```

## Parametrlar tejami va og'irliklarni bo'lishish

CNN ning eng katta muhandislik ustunligi — **og'irliklarni bo'lishish (weight sharing)**. Bitta `3×3` filtr rasmning chap burchagida ham, o'ng pastida ham aynan o'sha 9 ta og'irlik bilan ishlaydi. Bu ikki ulkan foyda beradi: birinchidan, parametrlar soni yuzlab marta kamayadi ([[overfitting]] kamroq); ikkinchidan, obyekt rasmning qayerida turganidan qat'i nazar taniladi (**siljishga chidamlilik**).

Quyidagi kodda oddiy to'liq bog'langan qatlam (MLP) va svertka qatlami (CNN) uchun parametrlar sonini raqamlarda taqqoslang:

```python try
rasm_h, rasm_w, kanallar = 28, 28, 1
mlp_neyron = 100
mlp_param = (rasm_h * rasm_w * kanallar + 1) * mlp_neyron

filtr_soni, k = 16, 3
cnn_param = filtr_soni * (k * k * kanallar + 1)

print(f"28×28 rasmda MLP (100 neyron): {mlp_param:,} parametr")
print(f"28×28 rasmda CNN (16 ta 3×3):  {cnn_param:,} parametr")
print(f"CNN {mlp_param / cnn_param:.0f} marta kamroq parametr ishlatadi!")
```

**Kod izohi:**
- `(rasm_h * rasm_w * kanallar + 1) * mlp_neyron` — to'liq bog'langan (MLP) qatlamda har bir piksel har neyronga ulangani uchun zarur og'irlik + bias parametrlarini hisoblaydi.
- `filtr_soni * (k * k * kanallar + 1)` — CNN da bitta `3×3` filtr butun rasm bo'ylab umumiy (weight sharing) ishlatilgani uchun jami parametrlar sonini hisoblaydi.
- **Kutilayotgan natija:** MLP `78,500` ta parametr, CNN esa atigi `160` ta parametr (~491 marta kam) ishlatishi chop etiladi.

## Ko'p kanalli (RGB) svertka

Rangli rasm 3 ta kanalga ega (`H × W × 3` — Qizil, Yashil, Ko'k). Bunday rasmga qo'llanadigan bitta `3×3` filtr aslida `3 × 3 × 3` o'lchamli kichik kub bo'lib, uchala rang kanalini bir vaqtning o'zida qo'shib bitta 2D belgilar xaritasini chiqaradi.

Agar qatlamda `32` ta filtr bo'lsa, natijada `32` ta kanaldan iborat hajmli tensor chiqadi va keyingi svertka qatlami aynan shu 32 kanal ustida ishlaydi. Har svertkadan so'ng manfiy qiymatlarni nolga aylantiruvchi [[ReLU|relu]] faollashtirish funksiyasi qo'llanadi.

## Interaktiv tajriba: svertka chiqishi va ReLU aktivatsiyasi

CNN dagi har bir filtr piksel bo'lagining og'irlikli yig'indisini (`w·x + b`) hisoblaydi va natijani ReLU orqali o'tkazadi — shunda faqat mos kelgan belgi (chegara, burchak) musbat signal beradi, mos kelmaganlari nolga tushadi.

**Nimaga e'tibor bering:** aktivatsiya sifatida **ReLU** ni tanlang, `w` va `b` ni o'zgartiring — [[bias]] (`b`) ni manfiy qilganda neyron faqat kuchliroq kirish signallaridagina faollashishini (boshqalari 0 bo'lishini) kuzating.

```visual
widget: neuron
title: CNN filtri chiqishi va ReLU faollashtirish
```

```quiz
question: CNN qatlamidan keyin ReLU aktivatsiyasi nima uchun qo'llaniladi?
options:
  - Rasm o'lchamini ikki baravar kattalashtirish uchun
  - Nochiziqlilik qo'shish va manfiy (mos kelmagan) javoblarni nolga tushirish uchun
  - Filtr og'irliklarini tasodifiy almashtirish uchun
answer: B
explain: ReLU tarmoqqa murakkab nochiziq tasvir belgilarini o'rganish imkonini beradi va manfiy qiymatlarni kesadi.
```

## Qisqa xulosa va keyingi qadam

Birinchi qismda biz svertkali neyron tarmoqlarning asosiy g'oyalarini ko'rib chiqdik: kulrang va RGB rasmlar sonlar matritsasi sifatida qaraladi, [[svertka|convolution]] filtrlari mahalliy naqshlarni topib belgilar xaritasini quradi, **padding va stride** chiqish o'lchamini boshqaradi, **og'irliklarni bo'lishish** esa parametrlar sonini yuzlab marta tejaydi.

Keyingi bosqichda to'liq CNN arxitekturasini yig'ish uchun yana muhim qismlar kerak bo'ladi: xaritalarni ixchamlashtiruvchi [[pooling]], ResNet kabi mashhur arxitekturalar, [[transfer learning|transfer-learning]] va **data augmentation**. Bularni keyingi ma'ruzada (M19) amaliy misollar bilan o'rganamiz.

```quiz
question: 10×10 o'lchamli rasmga padding = 0, stride = 1 bilan 3×3 svertka filtri qo'llansa, belgilar xaritasi o'lchami qanday bo'ladi?
options:
  - 10×10
  - 8×8
  - 5×5
answer: B
explain: Formula bo'yicha out = (10 + 0 - 3) / 1 + 1 = 8, ya'ni 8×8.
```

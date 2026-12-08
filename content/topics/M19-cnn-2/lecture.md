# Svertkali neyron tarmoqlar (CNN), 2-qism

## Pooling: xaritani ixchamlashtirish

[[Svertka|convolution]] qatlamlari ketma-ket ulanganda belgilar xaritalarining hajmi tez oshib ketadi va hisob-kitob og'irlashadi. Buni yengillashtirish va obyektning 1–2 piksel siljishiga chidamlilikni oshirish uchun [[pooling (qisqartirish)|pooling]] qatlami ishlatiladi.

Eng mashhuri — **2×2 Max Pooling**: u xaritani bir-birini qoplamaydigan `2×2` kataklarga bo'lib, har bir katakdan faqat **eng katta qiymatni** oladi. Natijada balandlik va kenglik 2 marta kichrayadi (piksellar soni 4 marta kamayadi), parametr qo'shilmaydi va eng kuchli aniqlangan belgi saqlanib qoladi. Ba'zan o'rtachani oluvchi **Average Pooling** ham qo'llanadi.

```python try
import numpy as np

def max_pool(x, k=2):
    h, w = x.shape[0] // k, x.shape[1] // k
    return x[: h * k, : w * k].reshape(h, k, w, k).max(axis=(1, 3))

x = np.arange(16).reshape(4, 4)
print("4×4 kirish xaritasi:\n", x)
print("\n2×2 Max Pooling natijasi (2×2):\n", max_pool(x))
```

**Kod izohi:**
- `np.arange(16).reshape(4, 4)` — `0` dan `15` gacha sonlardan `4×4` sinov matritsasini tuzadi.
- `.reshape(h, k, w, k)` — matritsani o'zaro kesishmaydigan `2×2` bloklarga ajratadi.
- `.max(axis=(1, 3))` — har bir `2×2` blok ichidan eng katta qiymatni tanlab `2×2` kichraytirilgan xaritani qaytaradi.
- **Kutilayotgan natija:** 4 ta blokning eng katta elementlari `[[5, 7], [13, 15]]` chiqadi.

```quiz
question: 2×2 max pooling 8×8 xaritani qanday o'lchamga keltiradi?
options:
  - 4×4
  - 6×6
  - 16×16
answer: A
explain: "Har bir o'lcham (balandlik va kenglik) 2 marta kichrayadi (8 / 2 = 4)."
```

## Tipik CNN arxitekturasi

Haqiqiy tasniflovchi [[CNN|cnn]] ikki katta bo'limdan iborat bo'ladi: **belgilar ajratuvchi qism** va **tasniflovchi bosh qism**. Ularning klassik ketma-ketligi quyidagicha:
`[Svertka → ReLU → Max Pooling] × N → Flatten (yoyish) → To'liq bog'langan (Dense) qatlamlar → Softmax`.

Tarmoq chuqurlashgani sari chiroyli muvozanat saqlanadi: pooling tufayli xaritalarning fazoviy o'lchami (`H × W`) kichrayib boradi, lekin filtrlar (kanallar) soni ko'payib boradi (`16 → 32 → 64 → 128`). Oxirida `Flatten` (yoki `Global Average Pooling`) barcha belgilarni vektorga aylantirib, [[Softmax|softmax]] orqali yakuniy sinf ehtimollarini chiqaradi.

## Qo'lda yig'ilgan kichik "CNN" tajribasi

Haqiqiy chuqur CNN filtrlarni [[backpropagation]] bilan o'zi o'rganadi. Lekin svertka → [[ReLU|relu]] → max pooling zanjiri qanday qilib xom piksellardan ixcham va kuchli belgilar chiqarishini quyidagi kodda to'g'ridan-to'g'ri sinab ko'ramiz.

Bu yerda `digits` (64 piksel) rasmlariga to'rtta oddiy qirra filtrini qo'llab, `ReLU` va `2×2 max pooling` dan o'tkazamiz, so'ng olingan belgilarda oddiy `LogisticRegression` aniqligini 5-fold CV bilan baholaymiz:

```python try
import numpy as np
from sklearn.datasets import load_digits
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score

digits = load_digits()
filtrlar = [
    np.array([[1, 0, -1], [1, 0, -1], [1, 0, -1]]),
    np.array([[1, 1, 1], [0, 0, 0], [-1, -1, -1]]),
    np.array([[1, 0, 0], [0, 0, 0], [0, 0, -1]]),
    np.array([[0, 0, 1], [0, 0, 0], [-1, 0, 0]]),
]
def svertka(rasm, f):
    return np.array([[np.sum(rasm[i:i + 3, j:j + 3] * f) for j in range(6)] for i in range(6)])
def max_pool(x, k=2):
    return x.reshape(3, k, 3, k).max(axis=(1, 3))
def belgilar(rasm):
    return np.concatenate([max_pool(np.maximum(svertka(rasm, f), 0)).ravel() for f in filtrlar])

F = np.array([belgilar(r) for r in digits.images])
print("Chiqarilgan belgilar soni:", F.shape[1], "| Xom piksellar:", digits.data.shape[1])
print("CNN belgilari bilan CV aniqlik:", round(cross_val_score(LogisticRegression(max_iter=2000), F, digits.target, cv=5).mean(), 3))
```

**Kod izohi:**
- `filtrlar` — vertikal, gorizontal va ikki diagonal qirralarni ajratuvchi 4 ta `3×3` filtr ro'yxati.
- `np.maximum(svertka(rasm, f), 0)` — svertka natijasiga ReLU aktivatsiyasini (manfiy qiymatlarni `0` ga tushirish) qo'llaydi, so'ng `max_pool` `6×6` xaritani `3×3` ga siqadi.
- `belgilar(rasm)` — 4 ta filtrning `3×3` xaritalarini bitta `36` uzunlikdagi vektorga (`np.concatenate`) birlashtiradi.
- `cross_val_score(LogisticRegression(...), F, digits.target, cv=5)` — chiqarilgan CNN belgilari asosida oddiy chiziqli tasniflagich sifatini baholaydi.
- **Kutilayotgan natija:** xom 64 pikseldan atigi 36 ta belgi chiqarilib, `~0.92+` CV aniqlikka erishiladi.

## Mashhur CNN arxitekturalari evolyutsiyasi

Kompyuter ko'rish sohasi bir nechta tarixiy CNN arxitekturalari orqali rivojlandi:
- **LeNet-5 (1998):** qo'lyozma raqamlarni tanishda muvaffaqiyat qozongan ilk klassik CNN.
- **AlexNet (2012):** GPU, ReLU va [[Dropout|dropout]] bilan ImageNet musobaqasida burilish yasadi.
- **VGG (2014):** katta filtrlar o'rniga ketma-ket oddiy `3×3` filtrlar ishlatish samarali ekanini ko'rsatdi.
- **ResNet (2015):** **qoldiq ulanishlar (`F(x) + x`)** yordamida yo'qolayotgan gradientni yengib, 50–150+ qatlamli chuqur tarmoqlarni o'qitish imkonini berdi.
- **MobileNet / EfficientNet:** telefon va kuchsiz qurilmalar uchun yengil va tezkor modellar.

## Transfer Learning: noldan o'qitish shart emas

Zamonaviy ResNet kabi tarmoqni noldan o'qitish uchun millionlab rasm va kuchli GPU kerak. Amaliyotda deyarli hech kim noldan boshlamaydi — [[transfer learning|transfer-learning]] qo'llanadi: ImageNet kabi katta bazada oldindan o'qitilgan tayyor tarmoq olinadi, uning qirra va shakl taniydigan dastlabki qatlamlari muzlatiladi, faqat oxirgi tasniflovchi qatlami o'zimizning kichik datasetimizga (masalan, 500 ta o'simlik bargi rasmiga) qayta o'qitiladi.

Bu usul o'qitish vaqtini o'nlab marta qisqartiradi va oz ma'lumotda ham yuqori aniqlik olish imkonini beradi.

## Ma'lumot ko'paytirish (Data Augmentation)

Tasvir masalalarida ma'lumot kam bo'lsa, CNN tez [[overfitting]] qiladi. **Data augmentation** mavjud o'qitish rasmlaridan ma'nosini saqlagan holda sun'iy yangi nusxalar hosil qiladi: rasmni 10–15° aylantirish, biroz siljitish, oynaviy aks ettirish (raqamlar uchun emas, lekin hayvon/obyekt rasmlarida foydali) yoki yorqinlikni o'zgartirish.

Quyidagi kodda bitta `digits` rasmiga oddiy siljitish va shovqin qo'shib, qanday qilib yangi o'qitish misollari yaratilishini ko'ring:

```python try
import numpy as np
import matplotlib.pyplot as plt
from sklearn.datasets import load_digits

digits = load_digits()
rasm = digits.images[3]
rng = np.random.default_rng(0)
siljigan = np.roll(rasm, shift=1, axis=1)
shovqinli = np.clip(rasm + rng.normal(0, 1.2, rasm.shape), 0, 16)

fig, ax = plt.subplots(1, 3, figsize=(8, 3))
for a, r, sarlavha in zip(ax, [rasm, siljigan, shovqinli], ["Asl rasm", "1 px o'ngga", "Yengil shovqin"]):
    a.imshow(r, cmap="gray_r")
    a.set_title(sarlavha)
```

**Kod izohi:**
- `np.roll(rasm, shift=1, axis=1)` — rasm ustunlarini gorizontal o'q bo'ylab 1 piksel o'ngga siljitadi (data augmentation misoli).
- `np.clip(rasm + rng.normal(0, 1.2, rasm.shape), 0, 16)` — piksellarga yengil normal shovqin qo'shib, qiymatlarni ruxsat etilgan `0..16` oralig'ida ushlab turadi.
- `plt.subplots(1, 3, ...)` — asl rasm va 2 ta kengaytirilgan (augmented) ko'rinishni yonma-yon chizadi.
- **Kutilayotgan natija:** uchta tasvir ham inson uchun bir xil `3` raqami bo'lib ko'rinadi, bu esa modelni chidamliroq qilishga xizmat qiladi.

## Interaktiv tajriba: chuqur tarmoq sig'imi va overfitting

Chuqur CNN tarmoqlarida millionlab parametrlar bo'ladi. Kichik tasvir to'plamida katta sig'imli modelni regulyarizatsiyasiz (Dropout, Data Augmentation, Transfer Learning) o'qitsak, u o'qitish rasmlarini yodlab oladi.

**Nimaga e'tibor bering:** model murakkabligini (darajani) oshirganda o'qitish xatosi nolga yaqinlashsa ham, yangi (test) namunalarda xato keskin oshib ketishini kuzating.

```visual
widget: poly-fit
title: Model murakkabligi oshganda overfitting xavfi
seed: 55
max_degree: 9
```

```quiz
question: Kichik tasvir to'plamida chuqur CNN overfitting qilmasligi uchun eng samarali amaliy usul qaysi?
options:
  - Transfer Learning (oldindan o'qitilgan model) va Data Augmentation qo'llash
  - Test to'plamini o'qitishga qo'shib yuborish
  - Epoxalar sonini cheksiz oshirish
answer: A
explain: Oldindan o'qitilgan filtrlar va tasvirlarni boyitish (augmentation) kichik datasetda overfittingni keskin kamaytiradi.
```

## Qachon CNN tanlanadi va amaliy chegaralar

CNN har qanday fazoviy tuzilmaga ega ma'lumotlarda — fotosuratlar, tibbiy rentgen/MRT tasvirlari, sun'iy yo'ldosh xaritalari va hatto ovoz spektrogrammalarida — asosiy tanlovdir. Lekin oddiy jadval ma'lumotlari (masalan, bank mijozlari jadvali) uchun CNN emas, [[Random Forest|random-forest]] yoki [[gradient boosting|gradient-boosting]] samaraliroq.

Shuningdek, data augmentation faqat **o'qitish to'plamida** qo'llanadi — test to'plami asl holicha qolishi shart, aks holda sifat bahosi buziladi.

```quiz
question: ResNet arxitekturasiga 100 dan ortiq qatlamni muvaffaqiyatli o'qitish imkonini bergan asosiy yangilik nima?
options:
  - Barcha svertka qatlamlarini olib tashlash
  - "Qoldiq (skip) ulanishlar: F(x) + x"
  - Faqat bitta 1×1 filtr ishlatish
answer: B
explain: Qoldiq ulanishlar gradientning orqaga yo'qolmasdan to'g'ridan-to'g'ri oqib o'tishini ta'minlaydi.
```

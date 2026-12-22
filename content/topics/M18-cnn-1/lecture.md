# Konvolyutsion neyron tarmoqlar (CNN), 1-qism: konvolyutsiya

## Bu mavzuda nimani o'rganamiz

Telefon kamerasi yuzni topadi, shifokor dasturi rentgen suratida o'smani belgilaydi, avtomobil yo'l belgisini taniydi. Bularning hammasida bir xil g'oya ishlaydi: kichik "oyna" tasvir bo'ylab sirpanib, har joyda bir xil naqshni qidiradi. Bu amal konvolyutsiya deyiladi va konvolyutsion neyron tarmoqlarning (CNN) asosi. 16-mavzudagi MLP tasvirni 64 ta alohida son deb ko'rardi. Bu mavzuda tasvirning ikki o'lchovli tuzilishini saqlab ishlashni o'rganamiz.

Mavzu oxirida siz quyidagilarni bajara olasiz:

1. Tasvirni sonlar matritsasi sifatida **tasvirlaysiz** va 64 ustunli jadvaldan 8×8 tasvirga **o'tkazasiz**.
2. 3×3 filtr bilan konvolyutsiyani kichik tasvirda qo'lda **hisoblaysiz** va `scipy.signal.correlate2d` natijasi bilan **tekshirasiz**.
3. Kirish o'lchami, filtr, padding va stride bo'yicha chiqish o'lchamini **hisoblaysiz**.
4. ReLU ni `np.maximum(x, 0)` bilan **qo'llaysiz** va uni `np.max` dan **farqlaysiz**.
5. Og'irliklarni bo'lishish nega parametrlarni tejashini va siljishga chidamlilik berishini **asoslaysiz**.

**Oldingi bilim:** 16-mavzu (neyron, ReLU, MLP parametrlari soni), 17-mavzu (og'irliklar gradient bilan o'rganilishi). NumPy da massiv kesimlari va `reshape`.

**Bu mavzuga alohida amaliy topshiriq yo'q, u A14 "CNN g'oyasi: konvolyutsiya va pooling" ga tayyorlaydi.** A14 ning birinchi qismi (konvolyutsiya + ReLU) to'liq shu mavzuga, qolgan qismlari 19-mavzuga tayanadi.

## Tasvir — sonlar matritsasi

Kompyuter uchun kulrang tasvir piksellar yorqinligidan iborat ikki o'lchovli massiv. `digits` datasetida har tasvir 8×8, yorqinlik 0 (oq fon) dan 16 gacha (qora siyoh). Rangli tasvir esa uchta shunday matritsa: qizil, yashil va ko'k kanallar.

Jadvalda tasvir bitta qatorga yoyilgan: `p0` ... `p63` ustunlari va nishon `digit`. Yoyish qatorma-qator bo'ladi: avval 0-qatorning 8 pikseli (`p0`–`p7`), keyin 1-qatorniki (`p8`–`p15`) va hokazo. Demak, r-qator, c-ustundagi piksel `p(8r + c)` ustunida turadi. Masalan, 2-qator, 3-ustun: 8 · 2 + 3 = 19, ya'ni `p19`.

Qatorni yana 8×8 ga yig'ish uchun `reshape` ishlatiladi. `reshape(-1, 8, 8)` da `-1` "qolgan o'lchamni o'zing hisobla" degani: 1797 ta qator 1797 ta 8×8 tasvirga aylanadi.

Ishga tushirishdan oldin taxmin qiling: `images` massivining shakli qanday bo'ladi?

```python try
import mlab
import numpy as np

df = mlab.load("digits")
images = df.drop(columns=["digit"]).to_numpy().reshape(-1, 8, 8)
print("Jadval:", df.shape, "| images:", images.shape)
print("Birinchi tasvir raqami:", df["digit"].iloc[0])
print(images[0].astype(int))
print("p19 =", df.iloc[0]["p19"], "| images[0][2, 3] =", images[0][2, 3])
```

**Kod izohi:**
- `df.drop(columns=["digit"])` nishonni olib tashlaydi, `.to_numpy()` jadvalni NumPy massivga aylantiradi.
- `.reshape(-1, 8, 8)` har 64 talik qatorni 8×8 matritsaga yig'adi.
- `images[0][2, 3]` — birinchi tasvirning 2-qator, 3-ustundagi pikseli.
- **Kutilayotgan natija:** `Jadval: (1797, 65) | images: (1797, 8, 8)`, birinchi tasvir raqami `0`. Matritsada nolning shakli ko'rinadi: chap tomonda 2-ustun bo'ylab va o'ng tomonda 5-ustun bo'ylab katta qiymatlar (siyoh). Oxirgi qator `p19 = 2 | images[0][2, 3] = 2`.

MLP shu 64 sonni bir-biridan mustaqil kirish sifatida oladi. U `p19` va `p20` qo'shni ekanini bilmaydi: ustunlar tartibini aralashtirsangiz ham MLP uchun hech narsa o'zgarmaydi. Tasvirda esa ma'no aynan qo'shni piksellar munosabatida: chiziq, burchak, halqa. Konvolyutsiya shu munosabatni ishlatadi.

```quiz
question: digits jadvalida 5-qator, 1-ustundagi piksel qaysi ustunda turadi?
options:
  - p13
  - p41
  - p51
  - p6
answer: B
explain: 8 · 5 + 1 = 41. p13 da qator va ustun almashgan (8 · 1 + 5), p51 da 10 ga ko'paytirilgan, p6 esa shunchaki 5 + 1.
```

## Konvolyutsiyani qo'lda hisoblash

[[Konvolyutsiya|convolution]] (svertka) uchun kichik matritsa — [[filtr|filter]] (yadro, kernel) olinadi, masalan 3×3. Filtr tasvirning chap yuqori burchagiga qo'yiladi, ustma-ust tushgan 9 ta son juft-juft ko'paytirilib qo'shiladi. Natija bitta son. So'ng filtr bir piksel o'ngga suriladi va hisob takrorlanadi. Qator oxiriga yetgach, bir qator pastga tushadi. Natijada yangi matritsa hosil bo'ladi — **belgilar xaritasi** (feature map).

Filtr sifatida **vertikal chiziq detektorini** olamiz. Uning har qatori `[−1, 2, −1]`: o'rta ustundagi piksel yorqin, yonidagilar xira bo'lsa, natija katta musbat bo'ladi.

**Qo'lda hisoblaymiz.** 4×4 tasvirda 1-ustun bo'ylab yorqin chiziq bor:

```text
Tasvir I            Filtr V
0  8  1  0          -1  2  -1
1  9  0  0          -1  2  -1
0  7  2  1          -1  2  -1
0  8  0  1
```

Filtr 4×4 tasvirda gorizontal bo'yicha 2 ta, vertikal bo'yicha 2 ta joyga sig'adi, shuning uchun natija 2×2.

1. **Chap yuqori joy** (0–2-qatorlar, 0–2-ustunlar). Ustunlar yig'indilari: 0-ustun 0 + 1 + 0 = 1, 1-ustun 8 + 9 + 7 = 24, 2-ustun 1 + 0 + 2 = 3. Filtr har qatorda bir xil bo'lgani uchun: −1 · 1 + 2 · 24 − 1 · 3 = **44**.
2. **O'ng yuqori joy** (0–2-qatorlar, 1–3-ustunlar): ustun yig'indilari 24, 3, 1. −24 + 2 · 3 − 1 = **−19**.
3. **Chap pastki joy** (1–3-qatorlar, 0–2-ustunlar): 1, 24, 2. −1 + 48 − 2 = **45**.
4. **O'ng pastki joy** (1–3-qatorlar, 1–3-ustunlar): 24, 2, 2. −24 + 4 − 2 = **−22**.

Belgilar xaritasi: `[[44, −19], [45, −22]]`. Chap ustundagi katta musbat qiymatlar "shu joyda vertikal chiziq bor" degani: filtr markazi aynan tasvirning 1-ustuniga tushgan. O'ng ustundagi manfiy qiymatlar esa "bu yerda chiziq yo'q, aksincha, chetda yorqin narsa bor" degani.

**Bir muhim nozik joy.** Matematikadagi "konvolyutsiya" ta'rifida filtr hisobdan oldin 180° aylantiriladi. CNN larda esa filtr aylantirilmaydi: biz hozir qilgan hisob qat'iy aytganda **kross-korrelyatsiya**. SciPy da ikkalasi ham bor: `convolve2d` filtrni aylantiradi, `correlate2d` aylantirmaydi. CNN dagi hisobga `correlate2d` mos keladi. Filtr simmetrik bo'lsa (bizning `V` kabi), farq yo'q. Simmetrik bo'lmasa, natija o'zgaradi.

Ishga tushirishdan oldin taxmin qiling: simmetrik bo'lmagan `E` filtrida `convolve2d` va `correlate2d` natijalari qanday bog'langan bo'ladi?

```python try
import numpy as np
from scipy.signal import convolve2d, correlate2d

I = np.array([[0, 8, 1, 0], [1, 9, 0, 0], [0, 7, 2, 1], [0, 8, 0, 1]])
V = np.array([[-1, 2, -1], [-1, 2, -1], [-1, 2, -1]])
E = np.array([[1, 0, -1], [1, 0, -1], [1, 0, -1]])
print("V, correlate2d:", correlate2d(I, V, mode="valid").tolist())
print("V, convolve2d: ", convolve2d(I, V, mode="valid").tolist())
print("E, correlate2d:", correlate2d(I, E, mode="valid").tolist())
print("E, convolve2d: ", convolve2d(I, E, mode="valid").tolist())
```

**Kod izohi:**
- `mode="valid"` filtrni faqat tasvir ichiga to'liq sig'adigan joylarga qo'yadi, chetdan tashqariga chiqmaydi.
- `E` chapdan o'ngga yorqinlik pasayishini topadigan filtr, u chap-o'ng simmetrik emas.
- **Kutilayotgan natija:** `V` uchun ikkala funksiya ham `[[44, -19], [45, -22]]` beradi, qo'lda olingan natija bilan bir xil. `E` uchun `correlate2d` natijasi `[[-2, 23], [-1, 22]]`, `convolve2d` natijasi `[[2, -23], [1, -22]]`: aylantirilgan filtr aynan teskari ishorali natija berdi.

```quiz
question: Filtr K = [[1, 0, −1], [1, 0, −1], [1, 0, −1]] bitta joyda tasvir bo'lagiga qo'yildi. Bo'lak ustunlari yig'indilari chapdan o'ngga 3, 5, 9. correlate2d shu joyda qanday son beradi?
options:
  - "6"
  - −6
  - "17"
  - "0"
answer: B
explain: 1 · 3 + 0 · 5 − 1 · 9 = −6. +6 convolve2d natijasi, chunki u filtrni aylantiradi. 17 barcha og'irliklarni 1 deb olishdan chiqadi.
```

## Chiqish o'lchami: padding va stride

4×4 tasvirga 3×3 filtr qo'yilganda natija 2×2 bo'ldi. Umumiy holda filtr `N` uzunlikdagi tomonda `N − K + 1` joyga sig'adi (`K` — filtr o'lchami). `digits` dagi 8×8 tasvirga 3×3 filtr: 8 − 3 + 1 = **6**, ya'ni 6×6 xarita.

Chiqish o'lchamini boshqaradigan ikki parametr bor:

- **Padding** (`p`) — tasvir atrofiga nollardan ramka qo'shish. 3×3 filtrda `p = 1` bo'lsa, chiqish kirish bilan bir xil o'lchamda qoladi. SciPy da bu `mode="same"`.
- **Stride** (`s`) — filtr har qadamda necha piksel suriladi. `s = 2` da filtr bitta joyni tashlab o'tadi va xarita taxminan ikki barobar kichrayadi.

**Chiqish o'lchami = ⌊(N + 2p − K) / s⌋ + 1**

**Qo'lda hisoblaymiz** (N = 8, K = 3):

1. p = 0, s = 1: (8 − 3) / 1 + 1 = **6**
2. p = 1, s = 1: (8 + 2 − 3) / 1 + 1 = **8**
3. p = 0, s = 2: ⌊5 / 2⌋ + 1 = 2 + 1 = **3**
4. 28×28 tasvir, 5×5 filtr, p = 0, s = 1: 28 − 5 + 1 = **24**

```python try
import mlab
import numpy as np
from scipy.signal import correlate2d

df = mlab.load("digits")
img = df.drop(columns=["digit"]).to_numpy().reshape(-1, 8, 8)[0]
V = np.array([[-1, 2, -1], [-1, 2, -1], [-1, 2, -1]])
for rejim in ("valid", "same", "full"):
    print(f"mode={rejim:<6}: {correlate2d(img, V, mode=rejim).shape}")
print("stride 2:", correlate2d(img, V, mode="valid")[::2, ::2].shape)
```

**Kod izohi:**
- `mode="same"` tasvir atrofiga ramka qo'shib, chiqishni kirish o'lchamida qaytaradi. `mode="full"` filtr tasvirga hatto bitta piksel bilan tegsa ham hisoblaydi, CNN da kam ishlatiladi.
- `[::2, ::2]` har ikkinchi qator va ustunni oladi, bu stride 2 bilan bir xil natija.
- **Kutilayotgan natija:** `valid` uchun `(6, 6)`, `same` uchun `(8, 8)`, `full` uchun `(10, 10)`, stride 2 uchun `(3, 3)`.

**Ko'p uchraydigan xato:** `mode` ni ko'rsatmaslik. `correlate2d` ning sukut bo'yicha rejimi `"full"`, natija 10×10 chiqadi va keyingi qadamlarda o'lchamlar mos kelmaydi.

```quiz
question: 10×10 tasvirga 3×3 filtr mode="valid" (padding 0, stride 1) bilan qo'llandi. Belgilar xaritasi qanday o'lchamda?
options:
  - 10×10
  - 7×7
  - 8×8
  - 12×12
answer: C
explain: 10 − 3 + 1 = 8. 10×10 mode="same" natijasi, 12×12 esa mode="full" natijasi. 7×7 da +1 unutilgan.
```

## Filtrlar tasvirda nimani topadi

Endi `digits` dagi birinchi tasvirga (nol raqami) vertikal chiziq detektori `V` ni va uning transponirlangani — gorizontal chiziq detektori `H = V.T` ni qo'llaymiz. Nol raqamida ikkita tik chiziq (chap va o'ng yon) va ikkita yotiq chiziq (yuqori va past) bor.

Xaritadagi joy va tasvirdagi joy qanday bog'langan? `valid` rejimda xaritaning `j`-ustuni filtr markazi tasvirning `j + 1`-ustuniga tushgan holat. Shuning uchun nolning tasvirdagi 2-ustundagi chap chizig'i xaritaning 1-ustunida, 5-ustundagi o'ng chizig'i 4-ustunida ko'rinishi kerak.

Ishga tushirishdan oldin taxmin qiling: vertikal xaritada eng katta qiymatlar qaysi ikki ustunda bo'ladi? Gorizontal xaritada-chi?

```python try
import mlab
import numpy as np
from scipy.signal import correlate2d

df = mlab.load("digits")
img = df.drop(columns=["digit"]).to_numpy().reshape(-1, 8, 8)[0]
V = np.array([[-1, 2, -1], [-1, 2, -1], [-1, 2, -1]])
H = V.T
xarita_v = correlate2d(img, V, mode="valid")
xarita_h = correlate2d(img, H, mode="valid")
print("Vertikal chiziqlar:\n", xarita_v.astype(int))
print("Gorizontal chiziqlar:\n", xarita_h.astype(int))
```

**Kod izohi:**
- `V.T` matritsani transponirlaydi: har ustuni `[−1, 2, −1]` bo'lgan filtr hosil bo'ladi, u yotiq chiziqlarni topadi.
- `.astype(int)` chiqishni o'qishni osonlashtirish uchun butun songa aylantiradi.
- **Kutilayotgan natija:** vertikal xaritaning 1-ustuni `33, 56, 56, 49, 50, 38` (chap chiziq), 4-ustuni `22, 37, 32, 34, 40, 20` (o'ng chiziq), ularning orasidagi ustunlar manfiy. Gorizontal xaritaning eng katta qiymatlari 0-qatorda (`3, 18, 32, 44, 31, 20`, yuqori chiziq) va 5-qatorda (`11, 8, 17, 18, 14, 5`, pastki chiziq).

Ikki filtr bitta tasvirdan ikki xil ma'lumot oldi: biri tik chiziqlarni, ikkinchisi yotiqlarini. Raqamlarni farqlash uchun aynan shunday mahalliy naqshlar kerak: "1" da faqat tik chiziq, "7" da yuqorida yotiq va o'ngda qiya chiziq bor.

## ReLU: faqat topilgan naqshni qoldirish

Belgilar xaritasidagi manfiy son "bu yerda naqsh yo'q" degani. Uni nolga tushirib, faqat musbat javoblarni qoldirish qulay. Buni 16-mavzudagi [[ReLU|relu]] qiladi: `max(0, z)`. CNN da har konvolyutsiyadan keyin ReLU qo'llanadi. U tarmoqqa nochiziqlilik ham qo'shadi: 16-mavzuda ko'rganimizdek, busiz qatlamlar bitta chiziqli amalga qisqaradi.

NumPy da ReLU elementma-element ishlaydigan `np.maximum(x, 0)` bilan yoziladi.

**Qo'lda hisoblaymiz.** 4×4 misoldagi xarita `[[44, −19], [45, −22]]`. ReLU dan keyin: `[[44, 0], [45, 0]]`.

**Ko'p uchraydigan xato:** `np.maximum` o'rniga `np.max` yozish. Ikkalasi o'xshash, lekin vazifasi butunlay boshqa:

- `np.maximum(x, 0)` — ikki argumentni element-element solishtiradi. Natija `x` bilan bir xil shaklda.
- `np.max(x, 0)` — ikkinchi argumentni **o'q** (axis) deb tushunadi va har ustunning eng kattasini qaytaradi. 6×6 xaritadan 6 ta son qoladi.

```python try
import mlab
import numpy as np
from scipy.signal import correlate2d

df = mlab.load("digits")
img = df.drop(columns=["digit"]).to_numpy().reshape(-1, 8, 8)[0]
V = np.array([[-1, 2, -1], [-1, 2, -1], [-1, 2, -1]])
xarita = correlate2d(img, V, mode="valid")
relu = np.maximum(xarita, 0)
print("np.maximum:", relu.shape, "| nolga aylangan kataklar:", int((relu == 0).sum()))
print("np.max:    ", np.max(xarita, 0).shape, np.max(xarita, 0).astype(int).tolist())
```

**Kod izohi:**
- `(relu == 0).sum()` nechta katak nol ekanini sanaydi: `True` 1 deb, `False` 0 deb qo'shiladi.
- `np.max(xarita, 0)` — xatoli variant, ustunlar bo'yicha maksimumlarni oladi.
- **Kutilayotgan natija:** `np.maximum: (6, 6) | nolga aylangan kataklar: 20`. `np.max` esa `(6,)` shaklli `[-5, 56, 8, 0, 40, 20]` qaytaradi: bu ReLU emas, xaritaning 36 katagidan 6 tasi qoldi.

```quiz
question: Belgilar xaritasi x = [[3, −2], [−1, 5]]. np.maximum(x, 0) nimani qaytaradi?
options:
  - "[[3, 0], [0, 5]]"
  - "[3, 5]"
  - "5"
  - "[[0, −2], [−1, 0]]"
answer: A
explain: np.maximum har elementni 0 bilan solishtiradi, shakl saqlanadi. [3, 5] np.max(x, 0) ning ustun maksimumlari, 5 esa butun massiv maksimumi.
```

## Og'irliklarni bo'lishish va siljishga chidamlilik

Konvolyutsiya qatlamida bitta filtr tasvirning hamma joyida **bir xil** 9 ta og'irlik bilan ishlaydi. Bu **og'irliklarni bo'lishish** (weight sharing) deyiladi va ikki katta foyda beradi.

**Birinchi foyda — parametrlar tejami.** 16-mavzudagi formulani eslang. 28×28 tasvir (784 piksel) va 100 neyronli to'liq bog'langan qatlam: 784 · 100 + 100 = **78 500** parametr. 16 ta 3×3 filtrli konvolyutsiya qatlami: har filtrda 9 og'irlik va 1 siljish, jami 16 · (9 + 1) = **160** parametr. Kam parametr — kam overfitting va tezroq o'qitish.

**Ikkinchi foyda — siljishga chidamlilik.** Filtr hamma joyda bir xil bo'lgani uchun, tasvirdagi chiziq bir piksel o'ngga siljisa, xaritadagi javob ham bir piksel o'ngga siljiydi, o'zgarmaydi. Naqsh qayerda bo'lmasin, bir xil filtr uni topadi. MLP da esa siljigan chiziq butunlay boshqa kirish ustunlariga tushadi va boshqa og'irliklarga ko'payadi.

```python try
import mlab
import numpy as np
from scipy.signal import correlate2d

df = mlab.load("digits")
img = df.drop(columns=["digit"]).to_numpy().reshape(-1, 8, 8)[0]
V = np.array([[-1, 2, -1], [-1, 2, -1], [-1, 2, -1]])
siljigan = np.roll(img, 1, axis=1)
x1 = correlate2d(img, V, mode="valid")
x2 = correlate2d(siljigan, V, mode="valid")
print("Xarita ham 1 ustunga siljidimi:", np.array_equal(x2[:, 1:], x1[:, :-1]))
print("O'zgargan piksellar soni:", int((siljigan != img).sum()), "/ 64")

mlp_param = 28 * 28 * 100 + 100
conv_param = 16 * (3 * 3 + 1)
print(f"To'liq bog'langan: {mlp_param} | konvolyutsiya: {conv_param} | farq: {mlp_param // conv_param} barobar")
```

**Kod izohi:**
- `np.roll(img, 1, axis=1)` tasvirni ustunlar bo'yicha 1 piksel o'ngga suradi. Bu tasvirning oxirgi ustuni bo'sh, shuning uchun aylanib chapga o'tgan ustun ham nollar.
- `x2[:, 1:]` va `x1[:, :-1]` — siljigan xaritani bir ustun chapga qaytarib, asl xarita bilan solishtirish.
- **Kutilayotgan natija:** `True`; o'zgargan piksellar `46 / 64`; `To'liq bog'langan: 78500 | konvolyutsiya: 160 | farq: 490 barobar`.

Bir piksellik siljish 64 ta kirishdan 46 tasini o'zgartirdi. MLP uchun bu deyarli yangi tasvir. Konvolyutsiya esa xuddi shu javobni bitta ustun nariroqda berdi.

```quiz
question: 32×32 kulrang tasvirga 8 ta 5×5 filtrli konvolyutsiya qatlami qo'llandi. Qatlamda nechta parametr bor (siljishlar bilan)?
options:
  - "200"
  - "208"
  - "26"
  - "8200"
answer: B
explain: Har filtrda 25 og'irlik va 1 siljish, 8 · 26 = 208. 200 siljishlarsiz hisob, 26 bitta filtr. Tasvir o'lchami 32×32 parametrlar soniga ta'sir qilmaydi, 8200 shu xatodan chiqadi.
```

## Ko'p filtr, ko'p kanal va o'rganiladigan filtrlar

Haqiqiy konvolyutsiya qatlamida bitta emas, o'nlab filtr bo'ladi va har biri o'z xaritasini beradi. 5-qadamdagi ikki filtr (`V` va `H`) bitta tasvirdan ikki xaritani berdi: ular ustma-ust qo'yilsa, (2, 6, 6) shaklli massiv bo'ladi. Bu massivning birinchi o'lchami **kanallar** soni.

Rangli tasvirda kirishning o'zi 3 kanalli. Bunday tasvir uchun 3×3 filtr aslida 3×3×3 "kub": har kanalga o'z 3×3 qismi qo'yiladi va uchala natija qo'shilib, bitta xarita chiqadi.

**Qo'lda hisoblaymiz.** RGB tasvir, 32 ta 3×3 filtr: har filtrda 3 · 3 · 3 = 27 og'irlik va 1 siljish. Jami 32 · 28 = **896** parametr. Keyingi qatlam endi 32 kanalli kirish oladi: undagi 64 ta 3×3 filtrning har biri 3 · 3 · 32 + 1 = 289 parametrli, jami 64 · 289 = **18 496**.

Biz `V` va `H` filtrlarni o'zimiz o'ylab topdik. Haqiqiy CNN da filtr sonlari oddiy og'irliklar: ular tasodifiy qiymatlardan boshlanadi va 17-mavzudagi backpropagation bilan o'rganiladi. O'qitilgan tarmoqlarda qiziq manzara kuzatiladi:

1. Birinchi qatlam filtrlari qirralar, chiziqlar va rang o'tishlarini topadi. Ular bizning `V`, `H` ga juda o'xshaydi.
2. O'rta qatlamlar ulardan burchak, yoy, to'r kabi murakkabroq naqshlarni yig'adi.
3. Oxirgi qatlamlar ko'z, g'ildirak, harf kabi obyekt qismlariga javob beradi.

Bu ierarxiyani hech kim dasturlamagan, u ma'lumotdan o'zi shakllanadi.

```quiz
question: O'qitilgan CNN ning birinchi qatlamidagi filtrlar qirra detektorlariga o'xshab qoldi. Bu filtrlar qanday paydo bo'lgan?
options:
  - Dasturchi qirra filtrlarini qo'lda yozib qo'ygan
  - Backpropagation filtr og'irliklarini ma'lumotdan o'rgangan
  - Filtrlar tasvirlarning o'rtacha qiymatidan hisoblangan
  - Har tasvir uchun filtr yangidan tasodifiy tanlanadi
answer: B
explain: Filtr sonlari tarmoqning o'rganiladigan og'irliklari. Tasodifiy boshlanib, yo'qotishni kamaytiradigan tomonga gradient bilan suriladi. Qirra detektorlari foydali bo'lgani uchun o'zi shakllanadi.
```

## A14 ga tayyorlov

A14 topshirig'ida sizga `digits` dan bitta tasvir raqami va 3×3 filtr beriladi. Topshiriq uch qismdan iborat, ulardan birinchisi butunlay shu mavzuga tayanadi:

1. **Konvolyutsiya + ReLU** — 2-qadam (jadvaldan `images` ga o'tish), 3-qadam (`correlate2d`, `mode="valid"`), 4-qadam (nega natija 6×6) va 6-qadam (`np.maximum`).
2. **Max pooling** — 19-mavzu.
3. **Belgilar bo'yicha tasniflash** — 19-mavzu. U yerda konvolyutsiya, ReLU va pooling barcha tasvirlarga qo'llanadi.

**Mustaqil mashq.** O'zingizga 3×3 filtr tanlang (masalan, diagonal chiziq detektori: bosh diagonalda 2, qolgan joylarda −1) va 5×5 o'lchamli kichik tasvir chizing. Konvolyutsiyani avval qog'ozda, keyin `correlate2d` bilan hisoblang va natijalarni solishtiring.

Boshlashdan oldin o'zingizni tekshiring:

- Topshiriqdagi filtr simmetrikmi? Agar simmetrik bo'lmasa, `convolve2d` ishlatsangiz natija qanday o'zgaradi?
- 8×8 tasvirga 3×3 filtr `mode="valid"` bilan qo'llansa, xarita o'lchami qanday? `mode` yozilmasa-chi?
- Sizning filtringiz qanday naqshni topadi? Filtr qiymatlariga qarab, tasvirning qaysi joylarida katta musbat javob kutasiz?
- ReLU dan keyin xaritada manfiy son qolishi mumkinmi?

## Xulosa va o'z-o'zini tekshirish

**Asosiy fikrlar:**

- Kulrang tasvir — 2D sonlar matritsasi. `digits` da r-qator, c-ustun `p(8r + c)` ustunida, `reshape(-1, 8, 8)` uni qayta yig'adi.
- Konvolyutsiya: filtr tasvir bo'ylab sirpanadi, har joyda elementlar ko'paytmalari yig'indisi olinadi. CNN da filtr aylantirilmaydi, bu `correlate2d` ga mos.
- Chiqish o'lchami ⌊(N + 2p − K) / s⌋ + 1. 8×8 tasvir va 3×3 filtr `valid` rejimda 6×6 beradi.
- ReLU = `np.maximum(x, 0)`: manfiy javoblar nolga tushadi, shakl saqlanadi. `np.max(x, 0)` boshqa amal.
- Og'irliklarni bo'lishish parametrlarni yuzlab barobar kamaytiradi va siljigan naqshni ham topishga imkon beradi.
- Haqiqiy CNN da filtrlar backpropagation bilan o'rganiladi va qatlamdan qatlamga murakkablashadigan naqshlar ierarxiyasi shakllanadi.

**O'zingizni tekshiring:**

1. 64×64 tasvirga 5×5 filtr `p = 2`, `s = 2` bilan qo'llansa, xarita o'lchami qanday bo'ladi?
2. Nega `V` filtrning qiymatlari yig'indisi nolga teng bo'lishi foydali? Bir tekis kulrang (barcha piksellar 7) tasvirda u qanday javob beradi?
3. MLP ga 8×8 tasvirning piksellarini aralashtirilgan tartibda berish uning aniqligini o'zgartiradimi? CNN ga-chi? Javobingizni asoslang.

**Keyingi mavzu:** CNN, 2-qism. Belgilar xaritasini max pooling bilan ixchamlashtiramiz, barcha tasvirlardan belgilar matritsasini yig'ib, ular ustida tasniflagich o'qitamiz va CNN arxitekturasini to'liq ko'rib chiqamiz.

**Manbalar:**

- I. Goodfellow, Y. Bengio, A. Courville. *Deep Learning*, MIT Press, 2016 — 9-bob ("Convolutional Networks"), 9.1–9.2 (konvolyutsiya va kross-korrelyatsiya, og'irliklarni bo'lishish).
- A. Géron. *Hands-On Machine Learning*, 3-nashr, O'Reilly, 2022 — 14-bob ("Deep Computer Vision Using Convolutional Neural Networks").
- V. Dumoulin, F. Visin. "A guide to convolution arithmetic for deep learning", arXiv:1603.07285, 2016 — chiqish o'lchami formulalari.
- SciPy hujjati: `scipy.signal.correlate2d`, `scipy.signal.convolve2d`.

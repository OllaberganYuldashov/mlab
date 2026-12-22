# LSTM va GRU

## Bu mavzuda nimani o'rganamiz

"Men bolaligimni Samarqandda o'tkazganman, keyin ko'p yillar boshqa shaharlarda ishladim, turli tillarni o'rgandim, lekin baribir eng sevimli taomim — Samarqand ___". Bo'sh joyni to'ldirish uchun 15 so'z oldingi kontekst kerak. Oldingi mavzuda oddiy RNN bunday uzoq bog'liqlikni o'rgana olmasligini, chunki gradient vaqt bo'ylab so'nishini ko'rdik. Bu mavzuda shu muammoni hal qilgan ikki arxitekturani ichidan ko'rib chiqamiz.

Mavzu oxirida siz quyidagilarni bajara olasiz:

1. LSTM dagi hujayra holati va uchta darvozaning vazifasini **tushuntirasiz**.
2. Bitta LSTM va bitta GRU qadamini skalyar misolda qo'lda **hisoblaysiz**.
3. Unutish darvozasi gradientning uzoq masofaga yetib borishiga qanday yordam berishini **asoslaysiz**.
4. RNN, GRU va LSTM qatlamlarining parametrlar sonini **hisoblaysiz**.
5. Masala shartiga qarab GRU, LSTM, ikki yo'nalishli variant yoki boshqa yondashuvni **tanlaysiz**.

**Oldingi bilim:** RNN qadami, BPTT va yo'qolayotgan gradient (M20), sigmoid va tanh (M16), teskari tarqalish (M17), tekshiruv to'plami (M05).

**Bu mavzuga alohida topshiriq yo'q.** Oxirida mustaqil mashq bor. Keyingi mavzu (MLOps asoslari) A15 topshirig'iga bog'langan.

## Uzoq xotira muammosi va LSTM g'oyasi

M20 da ko'rdik: oddiy RNN da har qadam orqaga gradient `wₕ·(1 − hₜ²)` ga ko'payadi. Bu ko'paytuvchi odatda 1 dan kichik. Masalan, u 0.7 bo'lsa, 20 qadamdan keyin `0.7²⁰ ≈ 0.0008` qoladi: 20 qadam oldingi so'z o'qitishga deyarli ta'sir qilmaydi.

1997-yilda S. Hochreiter va J. Schmidhuber taklif qilgan [[LSTM (Long Short-Term Memory)|lstm]] g'oyasi oddiy: holatni har qadamda `tanh` orqali to'liq qayta yozmaslik. Buning uchun yashirin holat `hₜ` yoniga ikkinchi vektor — **hujayra holati** `cₜ` (cell state) qo'shiladi. U har qadamda faqat ikki amal bilan yangilanadi: eski qiymatning bir qismi saqlanadi va yangi axborotning bir qismi **qo'shiladi**. Qo'shishda gradient ko'paytuvchisiz o'tadi.

**Qo'lda ko'raylik.** Agar tarmoq eski xotiraning 95% ini saqlashni o'rgansa, 20 qadamdan keyin `0.95²⁰ ≈ 0.358` qoladi. Bu `0.0008` dan 400 barobardan ko'proq. Uzoq kontekst endi o'qitishga ta'sir qila oladi.

Rollarni shunday tasavvur qiling: `cₜ` — uzoq muddatli daftar, `hₜ` — shu daqiqada daftardan o'qib, keyingi qatlamga aytilayotgan qisqa xulosa.

## Darvozalar va LSTM tenglamalari

Daftarga nima yozish va nimani o'chirishni uchta **darvoza** (gate) boshqaradi. Har darvoza — [[sigmoid]] aktivatsiyali neyronlar qatlami, uning chiqishi `0` dan `1` gacha. `0` "eshik yopiq", `1` "eshik to'liq ochiq" degani. Darvozalar oldingi holat va joriy kirishni birlashtirgan vektor `[hₜ₋₁, xₜ]` dan hisoblanadi:

1. **Unutish darvozasi:** `fₜ = σ(W_f·[hₜ₋₁, xₜ] + b_f)` — eski xotira `cₜ₋₁` ning qancha qismi qoladi.
2. **Kirish darvozasi:** `iₜ = σ(W_i·[hₜ₋₁, xₜ] + b_i)` — yangi axborotning qancha qismi yoziladi.
3. **Nomzod xotira:** `c̃ₜ = tanh(W_c·[hₜ₋₁, xₜ] + b_c)` — yozilishi mumkin bo'lgan yangi axborot, `−1` dan `1` gacha.
4. **Hujayra holati:** `cₜ = fₜ · cₜ₋₁ + iₜ · c̃ₜ`.
5. **Chiqish darvozasi:** `oₜ = σ(W_o·[hₜ₋₁, xₜ] + b_o)` va **yashirin holat** `hₜ = oₜ · tanh(cₜ)`.

Bu yerda `·` elementma-element ko'paytirish. Nega darvozalarda sigmoid, nomzodda esa tanh? Darvoza "qancha ulush o'tkazish" ni bildiradi, shuning uchun `0..1` kerak. Nomzod esa axborotning o'zi, u xotirani oshirishi ham, kamaytirishi ham kerak, shuning uchun `−1..1`.

```quiz
question: LSTM da yangi kelgan so'z umuman muhim emas, eski kontekst esa to'liq saqlanishi kerak. Darvozalar qanday qiymatga yaqin bo'lishi kerak?
options:
  - f ≈ 0, i ≈ 1
  - f ≈ 1, i ≈ 1
  - f ≈ 0, i ≈ 0
  - f ≈ 1, i ≈ 0
answer: D
explain: cₜ = f·cₜ₋₁ + i·c̃ₜ formulasida f ≈ 1 eski xotirani saqlaydi, i ≈ 0 yangi axborotni yozmaydi. f ≈ 0, i ≈ 1 aksincha, xotirani yangi so'z bilan almashtiradi.
```

## Bitta LSTM qadamini qo'lda hisoblash

Hisob mexanikasini skalyar misolda ko'ramiz. Oldingi holatlar `hₜ₋₁ = 0`, `cₜ₋₁ = 0.8`, kirish `xₜ = 1`. `hₜ₋₁ = 0` bo'lgani uchun har darvozada faqat kirish og'irligi va bias qoladi:

1. `f = σ(1·1 + 1) = σ(2) = 0.8808`
2. `i = σ(1·1 + 0) = σ(1) = 0.7311`
3. `o = σ(0·1 + 0) = σ(0) = 0.5`
4. `c̃ = tanh(2·1 − 1) = tanh(1) = 0.7616`
5. `c = 0.8808·0.8 + 0.7311·0.7616 = 0.7046 + 0.5568 = 1.2614`
6. `h = 0.5·tanh(1.2614) = 0.5·0.8514 = 0.4257`

E'tibor bering: `c` birdan oshib ketdi. Hujayra holati `(−1, 1)` bilan chegaralanmagan, chegaralangan faqat `h`.

Ishga tushirishdan oldin yuqoridagi oltita sonni o'zingiz hisoblab ko'ring.

```python try
import numpy as np

sigmoid = lambda z: 1 / (1 + np.exp(-z))
x, h_old, c_old = 1.0, 0.0, 0.8
f = sigmoid(1 * x + 1)
i = sigmoid(1 * x + 0)
o = sigmoid(0 * x + 0)
c_nomzod = np.tanh(2 * x - 1)
c = f * c_old + i * c_nomzod
h = o * np.tanh(c)
print(f"f = {f:.4f} | i = {i:.4f} | o = {o:.4f} | c~ = {c_nomzod:.4f}")
print(f"c = {c:.4f} | h = {h:.4f}")
```

**Kod izohi:**
- `sigmoid = lambda z: ...` bir qatorli funksiya: `σ(z) = 1 / (1 + e⁻ᶻ)`.
- Har darvoza `og'irlik · x + bias` ni sigmoid dan o'tkazadi. Haqiqiy tarmoqda bu og'irliklar BPTT bilan o'rganiladi, bu yerda esa hisobni kuzatish uchun qo'lda berilgan.
- **Kutilayotgan natija:** `f = 0.8808`, `i = 0.7311`, `o = 0.5000`, `c~ = 0.7616`, `c = 1.2614`, `h = 0.4257`.

**Ko'p uchraydigan xatolar:**
- `hₜ = tanh(oₜ · cₜ)` deb yozish. To'g'risi `oₜ · tanh(cₜ)`: avval xotira siqiladi, keyin darvoza qo'llanadi.
- `cₜ` ni ham `tanh` dan o'tkazib saqlash. Shunda LSTM ning asosiy afzalligi, ya'ni qo'shish orqali o'tadigan yo'l yo'qoladi.

## Unutish darvozasi va uzoq xotira

Teskari tarqalishda `cₜ` dan `cₜ₋₁` ga to'g'ridan-to'g'ri yo'lda gradient faqat `fₜ` ga ko'payadi: `∂cₜ/∂cₜ₋₁ = fₜ` (darvozalar orqali o'tadigan qo'shimcha yo'llar ham bor, lekin asosiysi shu). Unda RNN dagi kabi `tanh` hosilasi va `wₕ` qatnashmaydi. Agar tarmoq `f ≈ 1` ni o'rgansa, gradient yuzlab qadamga yetib boradi.

**Qo'lda ko'raylik.** 50 qadamdan keyin dastlabki xotiradan qoladigan ulush: `f = 0.5` da `0.5⁵⁰ ≈ 9·10⁻¹⁶`, `f = 0.9` da `0.9⁵⁰ ≈ 0.005`, `f = 0.99` da `0.99⁵⁰ ≈ 0.605`. Shuning uchun amalda unutish darvozasi biasi boshida 1 ga teng qilib qo'yiladi (Keras da bu standart sozlama): o'qitish "eslab qolish" holatidan boshlanadi.

Darvozaning o'zi bitta sigmoidli neyron. Quyidagi vidjetda aynan shunday neyron: `σ(w·x + b)`, natija `x = 1` nuqtada ko'rsatiladi.

**Nimaga e'tibor bering:**
1. Sigmoid, `w = 0`: `b = 0` da chiqish `0.500`, `b = 3` da `0.953`. Bu biasi katta unutish darvozasi: kirish nima bo'lishidan qat'i nazar, xotira deyarli to'liq saqlanadi.
2. Sigmoid, `w = 3`, `b = −3`: `x = 1` da chiqish `0.500`, grafik esa `x < 1` da 0 ga, `x > 1` da 1 ga yaqin. Darvoza kirishga qarab "ochiladi" va "yopiladi".
3. tanh ga o'ting: chiqish endi manfiy ham bo'la oladi. Nomzod xotira `c̃` aynan shunday hisoblanadi.

```visual
widget: neuron
title: Darvoza bitta sigmoidli neyron, nomzod xotira esa tanh
```

Endi bitta impulsni eslab qolish tajribasini o'tkazamiz. Birinchi qadamda `x = 1`, keyingi 30 qadamda `x = 0`. Oddiy RNN (`wₕ = 0.9`) va qo'lda sozlangan LSTM (unutish biasi 4, kirish darvozasi faqat katta kirishda ochiladi) impulsni qanchalik saqlashini solishtiramiz. Ishga tushirishdan oldin taxmin qiling: 31-qadamda qaysi birida ko'proq iz qoladi?

```python try
import numpy as np

sigmoid = lambda z: 1 / (1 + np.exp(-z))
x = np.zeros(31)
x[0] = 1.0

h_rnn = 0.0
c, h = 0.0, 0.0
for t, xt in enumerate(x, start=1):
    h_rnn = np.tanh(1.0 * xt + 0.9 * h_rnn)
    f = sigmoid(4.0)
    i = sigmoid(6.0 * xt - 3.0)
    c = f * c + i * np.tanh(2.0 * xt)
    h = sigmoid(0.0) * np.tanh(c)
    if t in (1, 10, 31):
        print(f"t = {t:2d} | RNN h = {h_rnn:.3f} | LSTM c = {c:.3f} | f = {f:.3f} | i = {i:.3f}")
```

**Kod izohi:**
- `f = sigmoid(4.0)` kirishga bog'liq emas, doim `0.982`: xotiraning 98% i har qadamda saqlanadi.
- `i = sigmoid(6.0 * xt - 3.0)` `x = 1` da `0.953` (yozish), `x = 0` da `0.047`. Nolli kirishda nomzod `tanh(0) = 0`, shuning uchun xotiraga hech narsa qo'shilmaydi.
- **Kutilayotgan natija:** `t = 1` da RNN `0.762`, LSTM `0.918`; `t = 10` da `0.189` va `0.780`; `t = 31` da `0.020` va `0.533`. 30 qadamdan keyin RNN impulsning taxminan 3% ini, LSTM esa 58% ini saqlab qoldi.

## GRU: ixcham muqobil

2014-yilda K. Cho va hammualliflari taklif qilgan [[GRU (Gated Recurrent Unit)|gru]] LSTM ning soddalashtirilgan ko'rinishi. Unda alohida `cₜ` yo'q, faqat `hₜ` bor, darvozalar esa ikkita:

1. **Yangilash darvozasi:** `zₜ = σ(W_z·[hₜ₋₁, xₜ] + b_z)` — holatning qancha qismi yangilanadi. U LSTM dagi unutish va kirish darvozalarini birlashtiradi.
2. **Qayta o'rnatish darvozasi:** `rₜ = σ(W_r·[hₜ₋₁, xₜ] + b_r)` — nomzodni hisoblashda o'tmishning qancha qismi hisobga olinadi.
3. **Nomzod holat:** `h̃ₜ = tanh(W_h·[rₜ · hₜ₋₁, xₜ] + b_h)`.
4. **Yangi holat:** `hₜ = (1 − zₜ) · hₜ₋₁ + zₜ · h̃ₜ`.

To'rtinchi formula LSTM dagi qo'shish g'oyasining o'zi: `z ≈ 0` bo'lsa holat o'zgarmaydi va gradient so'nmasdan o'tadi. Ba'zi kitob va kutubxonalar (masalan, PyTorch va Keras) `zₜ` va `1 − zₜ` o'rnini almashtirib yozadi. Ma'no o'zgarmaydi, faqat `z` ning roli teskari bo'ladi, shuning uchun hujjatdagi formulani doim tekshiring.

**Qo'lda ko'raylik.** `hₜ₋₁ = 0.6`, `xₜ = 1`:

1. `z = σ(1·1 − 2) = σ(−1) = 0.2689`
2. `r = σ(1·1 + 0) = σ(1) = 0.7311`
3. `h̃ = tanh(1·1 + 1·(0.7311·0.6)) = tanh(1.4387) = 0.8934`
4. `h = (1 − 0.2689)·0.6 + 0.2689·0.8934 = 0.4387 + 0.2402 = 0.6789`

Holat asosan eski qiymatni saqladi (`z` kichik) va yangi nomzod tomonga biroz siljidi.

```python try
import numpy as np

sigmoid = lambda z: 1 / (1 + np.exp(-z))
x, h_old = 1.0, 0.6
z = sigmoid(1 * x - 2)
r = sigmoid(1 * x + 0)
h_nomzod = np.tanh(1 * x + 1 * (r * h_old))
h = (1 - z) * h_old + z * h_nomzod
print(f"z = {z:.4f} | r = {r:.4f} | h~ = {h_nomzod:.4f}")
print(f"h = {h:.4f}")
```

**Kod izohi:**
- `r * h_old` qayta o'rnatish darvozasi: o'tmishning `73%` i nomzodga kiradi.
- Oxirgi qator eski holat va nomzodning `z` bilan o'lchangan aralashmasi.
- **Kutilayotgan natija:** `z = 0.2689`, `r = 0.7311`, `h~ = 0.8934`, `h = 0.6789`.

```quiz
question: GRU da yangi holat hₜ = (1 − z)·hₜ₋₁ + z·h̃ₜ formulasi bilan hisoblanadi. z = 0 bo'lsa nima bo'ladi?
options:
  - Holat to'liq yangi nomzod bilan almashtiriladi
  - Holat nolga tenglashadi
  - Holat o'zgarmaydi, hₜ = hₜ₋₁
  - Holat eski va nomzodning teng o'rtachasi bo'ladi
answer: C
explain: z = 0 da formula hₜ = 1·hₜ₋₁ + 0·h̃ₜ ga aylanadi. To'liq almashtirish z = 1 da, teng o'rtacha z = 0.5 da bo'ladi.
```

## Parametrlar sonini hisoblash

M20 da bitta RNN qatlami `n·(d + n + 1)` parametrga ega ekanini ko'rdik (`d` — kirish, `n` — yashirin holat o'lchovi). Darvozali qatlamlarda shunday chiziqli **bloklar** bir nechta:

1. Oddiy RNN: 1 blok.
2. GRU: 3 blok (`z`, `r`, `h̃`).
3. LSTM: 4 blok (`f`, `i`, `o`, `c̃`).

Demak, GRU `3·n·(d + n + 1)`, LSTM `4·n·(d + n + 1)` parametrga ega, GRU LSTM ning 75% i, ya'ni 25% kam.

**Qo'lda ko'raylik.** `d = 2`, `n = 3`: bitta blok `3·(2 + 3 + 1) = 18`. RNN 18, GRU 54, LSTM 72.

Ishga tushirishdan oldin taxmin qiling: 50 qadamli oynani bitta vektorga yoyib, 64 neyronli MLP qatlamiga bersak, u LSTM dan ko'p parametr talab qiladimi yoki kam?

```python try
def bir_blok(d, n):
    return n * (d + n + 1)

for d, n in [(2, 3), (32, 64)]:
    b = bir_blok(d, n)
    print(f"d = {d}, n = {n} | RNN: {b:,} | GRU: {3 * b:,} | LSTM: {4 * b:,}")

T = 50
print(f"Oyna MLP (T = {T}, d = 32, 64 neyron): {T * 32 * 64 + 64:,}")
```

**Kod izohi:**
- `bir_blok` bitta chiziqli blokning og'irliklari (`n·d + n·n`) va biaslarini (`n`) sanaydi.
- Oxirgi qator M20 dagi oyna yondashuvi: 50 ta 32 o'lchovli vektor bitta 1600 o'lchovli vektorga yoyiladi, har neyronning shuncha og'irligi bor.
- **Kutilayotgan natija:** `d = 2, n = 3` da `18`, `54`, `72`; `d = 32, n = 64` da `6,208`, `18,624`, `24,832`; oyna MLP `102,464`.

Oyna MLP LSTM dan 4 barobardan ko'p parametr talab qildi va u faqat 50 qadamni ko'radi. LSTM esa og'irliklarni vaqt bo'yicha bo'lishgani uchun istalgan uzunlikni o'qiydi.

**Eslatma:** kutubxonalar biaslarni turlicha sanaydi. PyTorch har blokda ikkita bias vektorini saqlaydi, shuning uchun uning LSTM qatlamida `4·n·(d + n + 2)` parametr bo'ladi. Keras dagi GRU ham standart sozlamada qo'shimcha bias saqlaydi. Formulani bilsangiz, `model.summary()` dagi sonni darhol tushuntira olasiz.

```quiz
question: LSTM qatlamida kirish d = 10, yashirin holat n = 20 (har blokda bitta bias vektori). Qatlamda nechta parametr bor?
options:
  - "620"
  - 1 860
  - 2 480
  - 1 600
answer: C
explain: Bitta blok 20·(10 + 20 + 1) = 620, LSTM da 4 blok, jami 2 480. 1 860 — GRU (3 blok), 620 — oddiy RNN, 1 600 esa biaslarni unutgan hisob.
```

## Qaysi birini tanlash kerak

Kurs doirasidagi sandbox'da LSTM qatlami yo'q, amalda esa ular PyTorch (`torch.nn.LSTM`, `torch.nn.GRU`) yoki Keras (`keras.layers.LSTM`, `keras.layers.GRU`) orqali ishlatiladi. Kirish odatda uch o'lchovli massiv: misollar soni × vaqt qadamlari × belgilar soni. Tanlovda quyidagi mantiqqa tayaning:

1. **Avval sodda tayanch.** Vaqt qatorida naive bashorat va oyna bilan MLP (M20). Darvozali tarmoq faqat ulardan aniq yaxshi bo'lsa kerak.
2. **GRU dan boshlash.** Parametrlari 25% kam, tezroq o'qitiladi, kichik datasetda [[overfitting]] xavfi pastroq. Ko'p masalalarda sifati LSTM ga yaqin.
3. **LSTM.** Ma'lumot ko'p va bog'liqliklar juda uzun bo'lsa, alohida `c` kanali qo'shimcha imkoniyat beradi. Qaysi biri yaxshi ekanini oldindan aytib bo'lmaydi: ikkalasini bir xil [[tekshiruv to'plamida|validation-set]] solishtiring.
4. **Ikki yo'nalishli (bidirectional) variant.** Ketma-ketlik chapdan o'ngga va o'ngdan chapga o'qiladi, parametrlar ikki barobar ko'payadi. Faqat butun ketma-ketlik oldindan ma'lum bo'lsa ishlatiladi: matnni tasniflash, so'z turkumini aniqlash. Kelajakni bashorat qilishda mumkin emas, chunki "o'ngdan" o'qish kelajakni ko'rish demak.
5. **Ustma-ust qatlamlar.** 2–3 ta LSTM yoki GRU qatlamini ketma-ket qo'yish murakkabroq qonuniyatni ushlaydi, lekin o'qitish sekinlashadi. Qatlamlar orasiga ko'pincha [[dropout]] qo'yiladi.
6. **Juda uzun matn va katta korpus.** Bu yerda [[Transformer|transformer]] odatda kuchliroq, chunki qadamlarni parallel hisoblaydi va istalgan ikki so'zni to'g'ridan-to'g'ri bog'laydi.

```quiz
question: Siz zavod sensoridan har soniyada kelayotgan qiymatlar bo'yicha keyingi soniyadagi haroratni real vaqtda bashorat qilasiz. Qaysi tanlov noto'g'ri?
options:
  - Bir yo'nalishli GRU
  - Ikki yo'nalishli LSTM
  - Bir yo'nalishli LSTM
  - Oyna bilan MLP va naive tayanch
answer: B
explain: Ikki yo'nalishli tarmoq ketma-ketlikni oxiridan ham o'qiydi, ya'ni bashorat paytida hali kelmagan kelajak qiymatlariga muhtoj. Qolgan uchtasi faqat o'tmishdan foydalanadi.
```

## Mustaqil mashq

Bu mashqlar baholanmaydi. Har biriga tekshirish uchun javob berilgan, kodni o'zingiz yozing.

1. **LSTM qadami.** `hₜ₋₁ = 0`, `cₜ₋₁ = −0.5`, `xₜ = 2`. Og'irliklar: `f = σ(0.5x)`, `i = σ(x − 1)`, `o = σ(x)`, `c̃ = tanh(−x + 1)`. `c` va `h` ni qo'lda hisoblang. Tekshirish uchun: `c ≈ −0.922`, `h ≈ −0.640`.
2. **LSTM funksiyasi.** `lstm_qadam(x, h, c, W, b)` funksiyasini vektorlar uchun yozing: `W` lug'atida `"f"`, `"i"`, `"o"`, `"c"` kalitlari bo'yicha `n × (n + d)` matritsalar. "Bitta LSTM qadami" dagi skalyar misolni `n = d = 1` bilan qayta hisoblab, `h = 0.4257` chiqishini tekshiring.
3. **Impuls tajribasi.** Uzoq xotira tajribasidagi kodda unutish biasini 4 dan 1 ga, keyin 7 ga o'zgartiring va 31-qadamdagi `c` ni yozing. Qaysi bias "hech narsani unutmaydigan" tarmoqqa olib keladi va bu nega har doim ham yaxshi emas?
4. **GRU impulsi.** Xuddi shu tajribani GRU bilan takrorlang: `z = σ(6x − 3)`, `r = 1`, `h̃ = tanh(2x)`. Nolli kirishlarda `z ≈ 0.047`, demak holat har qadamda 95% saqlanadi. 31-qadamdagi `h` LSTM dagi `c` dan kattami yoki kichik? Tekshirish uchun: taxminan `0.21`.
5. **Parametrlar.** `d = 100`, `n = 128` bo'lgan GRU va LSTM qatlamlarini qo'lda hisoblang (bitta bias). Tekshirish uchun: GRU 87 936, LSTM 117 248.

## Xulosa va o'z-o'zini tekshirish

**Asosiy fikrlar:**

- LSTM yashirin holat `h` yoniga hujayra holati `c` qo'shadi. `c` faqat `cₜ = f·cₜ₋₁ + i·c̃ₜ` orqali yangilanadi, shuning uchun gradient qo'shish yo'li bo'ylab uzoqqa yetadi.
- Darvozalar sigmoid (`0..1`, "qancha ulush"), nomzod xotira tanh (`−1..1`, "nima yoziladi"). Chiqish `hₜ = oₜ · tanh(cₜ)`.
- Asosiy yo'lda `∂cₜ/∂cₜ₋₁ = fₜ`. `f ≈ 1` bo'lsa xotira va gradient o'nlab qadamga saqlanadi, shuning uchun unutish biasi boshida 1 qilib qo'yiladi.
- GRU da `c` yo'q va ikki darvoza bor: `hₜ = (1 − z)·hₜ₋₁ + z·h̃ₜ`. Kutubxonalarda `z` roli teskari yozilishi mumkin.
- Parametrlar: RNN `n·(d + n + 1)`, GRU uch barobar, LSTM to'rt barobar. Tanlov sodda tayanchdan boshlanadi va tekshiruv to'plamida hal qilinadi.

**O'zingizni tekshiring:**

1. LSTM da `c` ham, `h` ham bor. Agar `h` ni olib tashlab, darvozalarni to'g'ridan-to'g'ri `c` dan hisoblasak, qanday muammo paydo bo'ladi? (`c` chegaralanmaganini eslang.)
2. Unutish darvozasi doim `f = 1` bo'lsa, model uzun matnda nima qila olmay qoladi?
3. Sizda 2 000 ta qisqa jumladan iborat dataset bor. Nega birinchi tajribani GRU bilan boshlash oqilona?

**Keyingi mavzu:** MLOps asoslari. O'qitilgan model notebook'dan chiqib, saqlanadigan, so'rovlarga javob beradigan va kuzatiladigan mahsulotga aylanadi.

**Manbalar:**

- S. Hochreiter, J. Schmidhuber. "Long Short-Term Memory", *Neural Computation*, 9(8), 1997.
- F. A. Gers, J. Schmidhuber, F. Cummins. "Learning to Forget: Continual Prediction with LSTM", *Neural Computation*, 12(10), 2000 (unutish darvozasi).
- K. Cho va boshq. "Learning Phrase Representations using RNN Encoder–Decoder for Statistical Machine Translation", EMNLP, 2014 (GRU).
- J. Chung, C. Gulcehre, K. Cho, Y. Bengio. "Empirical Evaluation of Gated Recurrent Neural Networks on Sequence Modeling", NIPS Deep Learning Workshop, 2014.
- R. Jozefowicz, W. Zaremba, I. Sutskever. "An Empirical Exploration of Recurrent Network Architectures", ICML, 2015 (unutish biasini 1 qilish).
- I. Goodfellow, Y. Bengio, A. Courville. *Deep Learning*, MIT Press, 2016 — 10.10-bo'lim ("The Long Short-Term Memory and Other Gated RNNs").
- A. Géron. *Hands-On Machine Learning with Scikit-Learn, Keras and TensorFlow*, 3-nashr, O'Reilly, 2022 — 15-bob.

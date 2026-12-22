# Rekurrent neyron tarmoqlar (RNN)

## Bu mavzuda nimani o'rganamiz

Telefon klaviaturasi siz yozgan bir necha so'zga qarab keyingisini taklif qiladi. Energetiklar ertangi elektr yuklamasini oxirgi kunlarning yuklamasidan bashorat qiladi. Ikkala masalada ham bitta qiymat emas, **qiymatlarning tartibi** muhim. Shu paytgacha ko'rgan modellarimiz har bir qatorni boshqalaridan mustaqil deb qaradi. Bu mavzuda tartibni hisobga oladigan birinchi neyron tarmoq bilan tanishasiz.

Mavzu oxirida siz quyidagilarni bajara olasiz:

1. Ketma-ketlik masalasini to'rt sxemadan biriga (ko'pdan-birga, birdan-ko'pga va h.k.) **ajratasiz**.
2. Vaqt qatorini sirpanuvchi oyna bilan `X` va `y` jadvaliga **aylantirasiz** va uni vaqt tartibini buzmasdan bo'lasiz.
3. RNN ning bitta qadamini qo'lda **hisoblaysiz** va parametrlar sonini **topasiz**.
4. Gradient vaqt bo'ylab nega so'nishi yoki portlashi mumkinligini **tushuntirasiz**.
5. Gradient kesish (clipping) nimani hal qilishini va nimani hal qilmasligini **asoslaysiz**.

**Oldingi bilim:** MLP va aktivatsiya funksiyalari (M16), teskari tarqalish va yo'qolayotgan gradient (M17), CNN dagi og'irliklarni bo'lishish (M18), vaqt qatori uchun `TimeSeriesSplit` (M06), MAE metrikasi (M03–M04).

**Bu mavzuga alohida topshiriq yo'q.** Oxirida mustaqil mashq bor, u keyingi mavzu (LSTM va GRU) uchun tayyorgarlik.

## Ketma-ketlik ma'lumotlari va masala turlari

"Mushuk sichqonni quvladi" va "Sichqon mushukni quvladi" jumlalarida so'zlar bir xil, ma'no esa teskari. Kunlik haroratda bugungi qiymat kechagisiga kuchli bog'liq. Bunday ma'lumotda qatorlarni aralashtirib yuborsak, eng muhim axborot — tartib yo'qoladi.

Matn modelga berilishidan oldin so'zlarga bo'linadi ([[tokenizatsiya|tokenization]]) va har so'z sonli vektorga aylantiriladi ([[embedding]]). Shundan keyin matn ham vaqt qatori kabi vektorlar ketma-ketligi bo'ladi.

Kirish va chiqish soniga qarab to'rt sxema ajratiladi:

1. **Ko'pdan-birga (many-to-one):** butun ketma-ketlik o'qiladi, oxirida bitta javob chiqadi. Misol: mahsulot sharhi ijobiymi yoki salbiy.
2. **Birdan-ko'pga (one-to-many):** bitta kirishdan ketma-ketlik yaratiladi. Misol: rasm vektoridan uning tavsifini so'zma-so'z yozish.
3. **Ko'pdan-ko'pga, sinxron:** har bir kirish elementiga bitta chiqish. Misol: jumladagi har so'zning turkumini (ot, fe'l) aniqlash.
4. **Ko'pdan-ko'pga, kodlovchi va dekodlovchi (encoder–decoder):** avval butun kirish o'qiladi, keyin boshqa uzunlikdagi chiqish yoziladi. Misol: tarjima.

```quiz
question: Bank mijozning oxirgi 30 kunlik tranzaksiyalarini o'qib, hisobni bloklash kerakmi yoki yo'qmi deb bitta qaror chiqaradi. Bu qaysi sxema?
options:
  - Birdan-ko'pga
  - Ko'pdan-ko'pga, sinxron
  - Ko'pdan-birga
  - Kodlovchi va dekodlovchi
answer: C
explain: Kirish 30 ta elementli ketma-ketlik, chiqish esa bitta qaror. Sinxron sxemada har tranzaksiyaga alohida javob bo'lardi, kodlovchi-dekodlovchi esa yangi ketma-ketlik yozadi.
```

## Sirpanuvchi oyna: vaqt qatoridan jadval yasash

Oddiy model (masalan, [[MLP|mlp]]) kirishda qat'iy uzunlikdagi vektor kutadi. Vaqt qatorini unga moslash uchun **sirpanuvchi oyna (sliding window)** ishlatiladi: oxirgi `k` ta qiymat belgi bo'ladi, keyingi qiymat esa nishon: `[yₜ₋ₖ, …, yₜ₋₁] → yₜ`.

**Qo'lda ko'raylik.** Qator `3, 5, 4, 6, 7, 9, 8` va `k = 3`. Birinchi oyna `[3, 5, 4]`, nishon 6. Oyna bitta o'ngga suriladi: `[5, 4, 6] → 7`, keyin `[4, 6, 7] → 9` va `[6, 7, 9] → 8`. Uzunligi `n` bo'lgan qatordan `n − k` ta misol chiqadi: `7 − 3 = 4`.

Ishga tushirishdan oldin taxmin qiling: `X` matritsasining shakli qanday bo'ladi?

```python try
import numpy as np

qator = np.array([3, 5, 4, 6, 7, 9, 8])
k = 3
X = np.array([qator[i:i + k] for i in range(len(qator) - k)])
y = qator[k:]
for oyna, nishon in zip(X, y):
    print(oyna, "->", nishon)
print("X shakli:", X.shape, "| y shakli:", y.shape)
```

**Kod izohi:**
- `qator[i:i + k]` `i`-o'rindan boshlab `k` ta qiymatni kesib oladi. `range(len(qator) - k)` oxirgi oynaning ham nishoni bo'lishini ta'minlaydi.
- `y = qator[k:]` nishonlar: har oynadan keyingi qiymat.
- **Kutilayotgan natija:** to'rt qator `[3 5 4] -> 6`, `[5 4 6] -> 7`, `[4 6 7] -> 9`, `[6 7 9] -> 8`, shakllar `(4, 3)` va `(4,)`.

**Ko'p uchraydigan xatolar:**
- Oynalarni yasab, keyin `train_test_split` bilan aralashtirib bo'lish. Shunda kelajakdagi oynalar o'qitishga tushadi va baho optimistik chiqadi ([[ma'lumot sizishi|data-leakage]]). To'g'ri yo'l: birinchi qismini o'qitishga, oxirgi qismini testga olish yoki M06 dagi `TimeSeriesSplit`.
- Masshtablashni butun qatorda o'rganish. U ham faqat o'qitish qismida o'rganilishi kerak.

```quiz
question: Bir yillik kunlik harorat qatori (365 ta qiymat) k = 7 kunlik oyna bilan jadvalga aylantirildi. Jadvalda nechta misol bo'ladi?
options:
  - "365"
  - "52"
  - "358"
  - "372"
answer: C
explain: Misollar soni n − k = 365 − 7 = 358, chunki oxirgi 7 kunning keyingi kuni yo'q va birinchi 7 kun faqat belgi bo'lib xizmat qiladi. 52 javobi oynalarni bir-biriga kirishmaydigan haftalar deb olgan.
```

## Oyna bilan bashorat va tayanch model

Endi shovqinli davriy qatorda (davri 50 qadam) 12 qadamlik oyna bilan MLP o'qitamiz. Har qanday modeldan oldin eng sodda tayanch modelni o'lchaymiz: "ertangi qiymat bugungisiga teng" (naive bashorat). Agar model undan yaxshi bo'lmasa, uning foydasi yo'q.

Ishga tushirishdan oldin taxmin qiling: MLP tayanch modeldan yaxshiroq bo'ladimi?

```python try
import numpy as np
from sklearn.neural_network import MLPRegressor

rng = np.random.default_rng(0)
t = np.arange(400)
qator = np.sin(2 * np.pi * t / 50) + rng.normal(0, 0.1, 400)
k = 12
X = np.array([qator[i:i + k] for i in range(len(qator) - k)])
y = qator[k:]
X_tr, X_te, y_tr, y_te = X[:300], X[300:], y[:300], y[300:]

tayanch = X_te[:, -1]
mlp = MLPRegressor(hidden_layer_sizes=(32,), max_iter=2000, random_state=0).fit(X_tr, y_tr)
mae = lambda a, b: float(np.mean(np.abs(a - b)))
print("Tayanch (oxirgi qiymat) MAE:", round(mae(y_te, tayanch), 3))
print("MLP MAE:", round(mae(y_te, mlp.predict(X_te)), 3))
```

**Kod izohi:**
- `X[:300]` va `X[300:]` vaqt tartibini saqlab bo'ladi: o'qitish o'tmishda, test kelajakda.
- `X_te[:, -1]` har oynaning oxirgi qiymati, ya'ni naive bashorat.
- `MLPRegressor` M16 dagi `MLPClassifier` ning regressiya uchun ko'rinishi: chiqishda sinf emas, son beradi.
- **Kutilayotgan natija:** tayanch MAE `0.129`, MLP MAE `0.09`. MLP xatoni taxminan uchdan biriga kamaytirdi.

Bu yondashuvning ikki cheklovi bor. Birinchisi: model faqat oxirgi `k` qadamni ko'radi, undan oldingi voqea qanchalik muhim bo'lmasin, unga yetib bormaydi. Ikkinchisi: oyna uzunligi qat'iy, 5 so'zli va 50 so'zli jumlani bitta MLP bilan o'qib bo'lmaydi. Qatorga o'sib boruvchi trend qo'shilsa, MLP o'qitishda ko'rmagan qiymatlar oralig'iga chiqadi va tayanch modeldan ham yomonlashishi mumkin. Shu sababli amalda ko'pincha qiymatning o'zi emas, kunlik o'zgarishi (`yₜ − yₜ₋₁`) bashorat qilinadi.

## RNN ning bitta vaqt qadami

[[RNN (Recurrent Neural Network)|rnn]] ketma-ketlikni element-ma-element o'qiydi va o'qiganlarining qisqacha mazmunini **yashirin holat** `h` da saqlab boradi. Har `t` qadamda yangi holat joriy kirish `xₜ` va oldingi holat `hₜ₋₁` dan hisoblanadi:

`hₜ = tanh(wₓ · xₜ + wₕ · hₜ₋₁ + b)`

`tanh` (M16) holatni `(−1, 1)` oralig'ida ushlab turadi. Boshlang'ich holat odatda `h₀ = 0`.

**Qo'lda ko'raylik.** Skalyar RNN: `wₓ = 0.5`, `wₕ = 0.8`, `b = 0`, ketma-ketlik `1, 0.5, −1`.

1. `t = 1`: `z = 0.5·1 + 0.8·0 = 0.5`, `h₁ = tanh(0.5) = 0.4621`.
2. `t = 2`: `z = 0.5·0.5 + 0.8·0.4621 = 0.25 + 0.3697 = 0.6197`, `h₂ = tanh(0.6197) = 0.5509`.
3. `t = 3`: `z = 0.5·(−1) + 0.8·0.5509 = −0.5 + 0.4407 = −0.0593`, `h₃ = −0.0592`.

Uchinchi kirish manfiy bo'lsa ham `h₃` nolga yaqin chiqdi, chunki holat oldingi ikki musbat kirishni "eslab" turibdi. Ishga tushirishdan oldin javobni o'zingiz hisoblang, keyin kod bilan solishtiring.

```python try
import numpy as np

w_x, w_h, b = 0.5, 0.8, 0.0
h = 0.0
for t, x in enumerate([1.0, 0.5, -1.0], start=1):
    z = w_x * x + w_h * h + b
    h = np.tanh(z)
    print(f"t = {t} | x = {x:+.1f} | z = {z:+.4f} | h = {h:+.4f}")
```

**Kod izohi:**
- Sikl har qadamda bitta formulani bajaradi. `h` sikldan oldin bir marta nolga tenglanadi va har qadamda yangilanadi.
- `enumerate(..., start=1)` qadam raqamini 1 dan boshlaydi.
- **Kutilayotgan natija:** `z`: `+0.5000`, `+0.6197`, `−0.0593`; `h`: `+0.4621`, `+0.5509`, `−0.0592`.

```quiz
question: Skalyar RNN da wₓ = 1, wₕ = 0.5, b = 0, h₀ = 0. Kirish ketma-ketligi 0, 2. Ikkinchi qadamdagi z qiymati nechaga teng?
options:
  - "2.5"
  - "1.0"
  - "2.0"
  - "0.5"
answer: C
explain: Birinchi qadamda z = 0, h₁ = tanh(0) = 0. Ikkinchi qadamda z = 1·2 + 0.5·0 = 2. 2.5 javobi h₁ ni 1 deb olgan xatodan, 1.0 esa wₕ ni kirishga ko'paytirishdan kelib chiqadi.
```

## Og'irliklarni bo'lishish va parametrlar soni

Kirish `d` o'lchovli vektor, yashirin holat `n` o'lchovli bo'lsa, formula matritsalar bilan yoziladi: `hₜ = tanh(Wₓ·xₜ + Wₕ·hₜ₋₁ + b)`. Bu yerda `Wₓ` shakli `n × d`, `Wₕ` shakli `n × n`, `b` uzunligi `n`.

Eng muhim xususiyat: `Wₓ`, `Wₕ` va `b` **barcha vaqt qadamlarida bir xil**. Bu M18 dagi CNN filtriga o'xshaydi: filtr rasmning hamma joyida bir xil og'irliklar bilan yuradi, RNN esa vaqtning hamma qadamida. Natijada parametrlar soni ketma-ketlik uzunligiga bog'liq emas:

`RNN qatlami parametrlari = n · (d + n + 1)`

**Qo'lda ko'raylik.** `d = 1`, `n = 3`: `3 · (1 + 3 + 1) = 15`. Ko'pdan-birga masalada oxirgi holatdan bitta son chiqaradigan chiziqli qatlam ham kerak: `ŷ = w_y · h_T + b_y`, bu yana `3 + 1 = 4` parametr. Jami 19.

Ishga tushirishdan oldin taxmin qiling: 3 va 8 elementli ketma-ketliklar uchun parametrlar soni o'zgaradimi?

```python try
import numpy as np

rng = np.random.default_rng(1)
d, n = 1, 3
W_x = rng.normal(0, 0.8, (n, d))
W_h = rng.normal(0, 0.5, (n, n))
b = np.zeros(n)
w_y, b_y = rng.normal(0, 1, n), 0.0
print("Parametrlar soni:", W_x.size + W_h.size + b.size + w_y.size + 1)

def rnn_oqi(ketma_ketlik):
    h = np.zeros(n)
    for x in ketma_ketlik:
        h = np.tanh(W_x @ [x] + W_h @ h + b)
    return h, w_y @ h + b_y

for seq in ([0.2, 0.9, 0.4], [0.2, 0.9, 0.4, -0.3, 0.1, 0.8, 0.5, -0.6]):
    h, chiqish = rnn_oqi(seq)
    print(f"uzunlik {len(seq)} | oxirgi h = {h.round(3)} | chiqish = {chiqish:.3f}")
```

**Kod izohi:**
- `W_x @ [x]` skalyar kirishni `n` o'lchovli vektorga aylantiradi, `W_h @ h` esa oldingi holatni aralashtiradi.
- `rnn_oqi` istalgan uzunlikdagi ro'yxatni bir xil `W_x`, `W_h`, `b` bilan o'qiydi va ko'pdan-birga sxemadagidek faqat oxirgi holatdan javob chiqaradi.
- Og'irliklar tasodifiy, tarmoq hali o'qitilmagan: maqsad hisob mexanikasini ko'rsatish.
- **Kutilayotgan natija:** `Parametrlar soni: 19`; 3 elementli ketma-ketlikda `h = [0.234 0.377 0.221]`, chiqish `−0.340`; 8 elementlida `h = [−0.085 −0.288 −0.054]`, chiqish `0.135`.

```quiz
question: RNN qatlamida kirish d = 10, yashirin holat n = 20. Ketma-ketlik uzunligi 50 dan 100 ga oshirildi. Qatlam parametrlari soni qanday o'zgaradi?
options:
  - 620 dan 1240 ga oshadi
  - 620 ligicha qoladi
  - 31 000 dan 62 000 ga oshadi
  - 420 ligicha qoladi
answer: B
explain: Parametrlar soni n·(d + n + 1) = 20·31 = 620 va u uzunlikka bog'liq emas, chunki og'irliklar hamma qadamda bir xil. 420 javobi Wₕ ni (n × n) hisobga olmagan.
```

## Vaqt bo'ylab teskari tarqalish (BPTT)

RNN ni o'qitish uchun u vaqt bo'ylab "yoyiladi": `T` qadamli ketma-ketlik `T` qatlamli chuqur tarmoqqa aylanadi, faqat hamma qatlamlarda og'irliklar bir xil. Keyin M17 dagi oddiy [[teskari tarqalish|backpropagation]] qo'llanadi. Bu usul **BPTT (Backpropagation Through Time)** deyiladi. Bo'lishilgan `wₕ` ning [[gradienti|gradient]] har qadamdan kelgan hissalar yig'indisi bo'ladi.

Muammo zanjir qoidasida. Skalyar RNN da bitta qadam orqaga o'tganda gradient `∂hₜ/∂hₜ₋₁ = wₕ · (1 − hₜ²)` ga ko'payadi (`1 − h²` — `tanh` ning hosilasi). `T` qadam orqaga borish `T` ta shunday ko'paytuvchini beradi.

**Qo'lda ko'raylik.** Oldingi qadamdagi misolda (`wₕ = 0.8`, `h = 0.4621, 0.5509, −0.0592`) ko'paytuvchilar `0.8·(1 − 0.4621²) = 0.6292`, `0.5572` va `0.7972`. Ularning ko'paytmasi `∂h₃/∂h₀ ≈ 0.279`: atigi uch qadamda birinchi kirishning ta'siri gradient bo'yicha deyarli to'rt barobar kamaydi.

Endi 50 qadamli tasodifiy kirishda uch xil `wₕ` ni solishtiramiz. Ishga tushirishdan oldin taxmin qiling: `wₕ = 1.5` da 50-qadamdagi gradient katta bo'ladimi?

```python try
import numpy as np

rng = np.random.default_rng(0)
x = rng.normal(0, 0.1, 50)
for w_h in (0.5, 0.9, 1.5):
    h, hosila, natija = 0.0, 1.0, []
    for t in range(1, 51):
        h = np.tanh(0.5 * x[t - 1] + w_h * h)
        hosila *= w_h * (1 - h ** 2)
        if t in (5, 20, 50):
            natija.append(f"{hosila:.1e}")
    print(f"w_h = {w_h} | 5, 20, 50-qadam: {natija} | oxirgi h = {h:+.3f}")
```

**Kod izohi:**
- `hosila *= w_h * (1 - h ** 2)` har qadamdagi mahalliy hosilani zanjirga qo'shadi. Natija `∂hₜ/∂h₀`, ya'ni boshlang'ich holat `t`-qadamga qanchalik ta'sir qilishi.
- `f"{hosila:.1e}"` sonni `3.1e-02` (ya'ni `0.031`) ko'rinishida yozadi.
- **Kutilayotgan natija:** `wₕ = 0.5` da `3.1e-02`, `8.9e-07`, `7.2e-16`; `wₕ = 0.9` da `5.9e-01`, `9.5e-02`, `2.5e-03`; `wₕ = 1.5` da `7.5e+00`, `2.0e-02`, `4.0e-15`, oxirgi `h = +0.886`.

Natijani o'qiymiz. `wₕ < 1` da gradient eksponensial so'nadi: bu **yo'qolayotgan gradient** (M17 dagi chuqur tarmoqdagi muammoning o'zi, faqat endi qatlamlar o'rnida vaqt qadamlari). `wₕ = 1.5` da gradient avval o'sdi (5 qadamda 7.5 marta), lekin keyin `h` birga yaqinlashdi, `tanh` "to'yindi", uning hosilasi `1 − 0.886² ≈ 0.21` ga tushdi va gradient baribir so'ndi. Demak, katta og'irlik ham uzoq xotira bermaydi.

## Gradient portlashi, kesish va qisqa xotira

Gradient **portlashi** (exploding gradient) holat to'yinmagan sohada qolib, ko'paytuvchilar 1 dan katta bo'lganda yuz beradi. Ko'p o'lchovli RNN larda yo'qotish sirtida keskin "jarliklar" bo'ladi: o'qitish tekis ketayotib, bitta qadamda gradient minglab marta kattalashadi, og'irliklar uchib ketadi va yo'qotish `NaN` ga aylanadi.

Bunga qarshi oddiy va samarali vosita **gradient kesish (gradient clipping)**: gradient vektorining uzunligi (normasi) chegaradan oshsa, yo'nalishi saqlangan holda uzunligi chegaragacha kichraytiriladi:

`agar ‖g‖ > c bo'lsa, g ← g · c / ‖g‖`

**Qo'lda ko'raylik.** `g = (30, 40)`, normasi `√(900 + 1600) = 50`, chegara `c = 5`. Ko'paytuvchi `5 / 50 = 0.1`, yangi gradient `(3, 4)`, normasi 5. Gradient `(0.3, 0.4)` ning normasi 0.5, u chegaradan kichik va o'zgarmaydi.

```python try
import numpy as np

def kesish(g, chegara):
    norma = np.linalg.norm(g)
    return g * (chegara / norma) if norma > chegara else g

for g in (np.array([30.0, 40.0]), np.array([0.3, 0.4])):
    yangi = kesish(g, 5.0)
    print(f"g = {g} | norma {np.linalg.norm(g):.1f} -> {yangi} | norma {np.linalg.norm(yangi):.1f}")
```

**Kod izohi:**
- `np.linalg.norm(g)` vektor uzunligini `√(g₁² + g₂²)` bo'yicha hisoblaydi.
- Yo'nalish o'zgarmaydi: `(3, 4)` ham `(30, 40)` bilan bir xil tomonga qaragan.
- **Kutilayotgan natija:** `[30. 40.]`, norma `50.0` → `[3. 4.]`, norma `5.0`; `[0.3 0.4]` o'zgarmaydi, norma `0.5`.

Kesish portlashni jilovlaydi, lekin **yo'qolayotgan gradientga yordam bermaydi**: kichik gradientni kattalashtirib bo'lmaydi, chunki unda uzoqdagi kirish haqida axborot yo'q. Shu sababli oddiy RNN amalda oxirgi 10–20 qadamni yaxshi eslaydi, undan uzoqdagisini deyarli o'rganmaydi. Yana bir cheklov: `hₜ` ni hisoblash uchun `hₜ₋₁` tayyor bo'lishi kerak, shuning uchun qadamlarni GPU da parallel hisoblab bo'lmaydi.

Uzun matnlarda hisobni yengillatish uchun **kesilgan BPTT** (truncated BPTT) ham ishlatiladi: gradient faqat oxirgi, masalan, 50 qadam bo'yicha hisoblanadi. Bu tezlik beradi, lekin 50 qadamdan uzoq bog'liqlikni o'rganishni yanada qiyinlashtiradi.

Yo'qolayotgan gradient og'irliklarni sozlash bilan emas, tuzilishni o'zgartirish bilan hal qilindi. [[LSTM|lstm]] (1997) va [[GRU|gru]] (2014) holatni har qadamda to'liq qayta yozmaydi: maxsus **darvozalar** (gates) qaysi axborotni saqlash va qaysinisini unutishni o'rganadi, saqlanadigan axborot esa qo'shish orqali o'tadi. Katta til modellarida esa [[Transformer|transformer]] yetakchi: u barcha elementlarga bir vaqtda "qaraydi" (attention) va qadamlarni parallel hisoblaydi. Shunga qaramay, yashirin holat va sirpanuvchi oyna g'oyalari vaqt qatorlari, sensor va audio oqimlarida, ayniqsa qurilmaning o'zida ishlaydigan kichik modellarda hamon keng qo'llanadi.

```quiz
question: RNN o'qitilayotganda yo'qotish ba'zi qadamlarda keskin sakrab, keyin NaN bo'lib qoldi. Birinchi navbatda nima qilish kerak?
options:
  - Gradient normasini chegaralash (clipping) va o'rganish tezligini kamaytirish
  - Ketma-ketliklarni aralashtirib, vaqt tartibini olib tashlash
  - Yashirin holat o'lchovini ikki barobar oshirish
  - tanh o'rniga chiziqli aktivatsiya qo'yish
answer: A
explain: Keskin sakrash va NaN gradient portlashi belgisi, kesish aynan shuni jilovlaydi. Chiziqli aktivatsiya holatni chegaralamaydi va portlashni kuchaytiradi, yashirin o'lchovni oshirish esa parametrlarni ko'paytiradi, sababni yo'qotmaydi.
```

## Mustaqil mashq

Bu mashqlar baholanmaydi, lekin keyingi mavzuni tushunish uchun zarur. Har biriga tekshirish uchun javob berilgan, kodni o'zingiz yozing.

1. **Qo'lda hisob.** `wₓ = 1`, `wₕ = −0.5`, `b = 0.1`, `h₀ = 0`, kirish `0.4, 0.4, 0.4`. Uchala `h` ni kalkulyatorda hisoblang. Tekshirish uchun: `h₁ = tanh(0.5) = 0.4621`, `h₃ ≈ 0.353`. Holat nega tebranib, bir qiymatga yaqinlashyapti?
2. **Oyna funksiyasi.** `oynalar(qator, k)` funksiyasini yozing: u `X` va `y` ni qaytarsin. 100 elementli qator va `k = 7` uchun `X.shape` `(93, 7)` bo'lishi kerak.
3. **Tayanch bilan solishtirish.** "Oyna bilan bashorat" qadamidagi kodda `k` ni 3, 12 va 25 qilib, MLP va tayanch model MAE sini yozib chiqing. `k` oshishi doim foyda beradimi? Davr 50 qadam ekanini hisobga olib izohlang.
4. **Parametrlar.** `d = 8`, `n = 16` bo'lgan RNN qatlami va uning ustidagi 3 sinfli chiqish qatlami (`n → 3`) parametrlarini qo'lda hisoblang. Tekshirish uchun: qatlam 400, chiqish 51, jami 451.
5. **Gradient.** BPTT qadamidagi kodda kirishlarni `rng.normal(0, 1, 50)` ga almashtiring. `wₕ = 0.9` da 50-qadamdagi gradient kattalashdimi yoki kichraydimi? Sababini `tanh` to'yinishi orqali tushuntiring.

## Xulosa va o'z-o'zini tekshirish

**Asosiy fikrlar:**

- Ketma-ketlik masalalari kirish va chiqish soniga qarab to'rt sxemaga bo'linadi: ko'pdan-birga, birdan-ko'pga, sinxron va kodlovchi-dekodlovchi.
- Sirpanuvchi oyna vaqt qatorini `n − k` qatorli jadvalga aylantiradi. Bo'lish vaqt tartibida bo'ladi va har model naive tayanch bilan solishtiriladi.
- RNN qadami `hₜ = tanh(Wₓ·xₜ + Wₕ·hₜ₋₁ + b)`. Og'irliklar barcha qadamlarda bir xil, parametrlar soni `n·(d + n + 1)` va u uzunlikka bog'liq emas.
- BPTT da gradient har qadamda `wₕ·(1 − hₜ²)` ga ko'payadi. Ko'paytuvchilar 1 dan kichik bo'lsa gradient so'nadi, to'yinmagan sohada 1 dan katta bo'lsa portlaydi.
- Gradient kesish portlashni jilovlaydi, yo'qolayotgan gradientni esa hal qilmaydi. Uning yechimi darvozali arxitekturalar.

**O'zingizni tekshiring:**

1. Nega vaqt qatorida oynalarni yasab bo'lgach ham ularni aralashtirib bo'lish mumkin emas? Qaysi qiymatlar qayerga "sizadi"?
2. Bir xil RNN 5 so'zli va 500 so'zli matnni o'qiy oladi. Buning sababi nimada va 500 so'zli matnda qaysi qism amalda "eslab qolinmaydi"?
3. Do'stingiz "`wₕ` ni 2 ga teng qilsak, gradient so'nmaydi" deydi. Uning fikri nimasi bilan noto'g'ri?

**Keyingi mavzu:** LSTM va GRU. Ulardagi darvozalar aynan shu mavzudagi yo'qolayotgan gradient muammosiga javob.

**Manbalar:**

- I. Goodfellow, Y. Bengio, A. Courville. *Deep Learning*, MIT Press, 2016 — 10-bob ("Sequence Modeling: Recurrent and Recursive Nets"), 10.2 va 10.7–10.11-bo'limlar.
- A. Géron. *Hands-On Machine Learning with Scikit-Learn, Keras and TensorFlow*, 3-nashr, O'Reilly, 2022 — 15-bob ("Processing Sequences Using RNNs and CNNs").
- Y. Bengio, P. Simard, P. Frasconi. "Learning Long-Term Dependencies with Gradient Descent is Difficult", *IEEE Transactions on Neural Networks*, 5(2), 1994.
- R. Pascanu, T. Mikolov, Y. Bengio. "On the Difficulty of Training Recurrent Neural Networks", ICML, 2013 (gradient kesish va "jarliklar").
- R. J. Hyndman, G. Athanasopoulos. *Forecasting: Principles and Practice*, 3-nashr, OTexts, 2021 — 5.2-bo'lim (naive bashorat usuli).

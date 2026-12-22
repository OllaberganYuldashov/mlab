# Overfitting va regulyarizatsiya

## Bu mavzuda nimani o'rganamiz

Imtihonga ikki xil tayyorlanish mumkin. Biri o'tgan yilgi savollarning javoblarini yodlaydi, ikkinchisi mavzuni tushunadi. Savollar o'sha-o'sha bo'lsa ikkalasi ham "a'lo" oladi, savollar yangi bo'lsa — faqat ikkinchisi. Modellar ham shunday: o'qitish ma'lumotini yodlab olgan model yangi ma'lumotda yiqiladi. Bu mavzu shu hodisani qanday aniqlash va qanday jilovlash haqida.

Mavzu oxirida siz quyidagilarni bajara olasiz:

1. O'qitish va test xatolariga qarab underfitting, overfitting va muvozanatli holatni **aniqlaysiz**.
2. Bias va variance tushunchalari orqali model murakkabligi va xato orasidagi bog'liqlikni **tushuntirasiz**.
3. Giperparametrni test to'plamiga tegmasdan, tekshiruv to'plami yordamida **tanlaysiz**.
4. Ridge (L2) va Lasso (L1) jarimalarining farqini **izohlaysiz** va qaysi holatda qaysi biri foydaliroq ekanini **asoslaysiz**.
5. Regulyarizatsiyadan oldin belgilarni faqat o'qitish qismida masshtablab, ma'lumot sizishiga **yo'l qo'ymaysiz**.

**Oldingi bilim:** 4-mavzu (chiziqli regressiya, MSE, R²) va 2-mavzu (standartlashtirish, ma'lumot sizishi).

**Shu mavzuga bog'langan amaliy topshiriq:** A05 "Overfitting va L1/L2 regulyarizatsiya".

## Yodlash va tushunish

[[Overfitting|overfitting]] (ortiqcha moslashish) — model [[o'qitish to'plamidagi|train-set]] umumiy qonuniyat bilan birga tasodifiy shovqinni ham yodlab olishi. Belgisi: o'qitish xatosi juda kichik, [[test|test-set]] xatosi esa ancha katta. [[Underfitting|underfitting]] (yetarli moslashmaslik) — model shunchalik soddaki, hatto o'qitish ma'lumotidagi asosiy bog'liqlikni ham ushlay olmaydi. Belgisi: ikkala xato ham katta.

Tashxis qo'yish uchun doim ikki sonni yonma-yon qo'ying:

- O'qitish xatosi katta, test xatosi ham katta → underfitting. Murakkabroq model yoki yaxshiroq belgilar kerak.
- O'qitish xatosi kichik, test xatosi ancha katta → overfitting. Soddaroq model, ko'proq ma'lumot yoki regulyarizatsiya kerak.
- Ikkalasi ham kichik va bir-biriga yaqin → muvozanat. Shu holatni qidiramiz.

Faqat bitta sonni ko'rsangiz, tashxis qo'yib bo'lmaydi. "O'qitishda R² = 0.99" degan gap model yaxshi ekanini emas, faqat o'qitish ma'lumotini yaxshi eslab qolganini bildiradi.

```quiz
question: Modelning o'qitish MSE = 0.45, test MSE = 0.47. Nishonning o'zi 0..1 oralig'ida. Eng ehtimolli tashxis qaysi?
options:
  - Overfitting
  - Underfitting
  - Muvozanatli model
  - Ma'lumot sizishi
answer: B
explain: Ikkala xato ham bir-biriga yaqin, lekin nishon diapazoniga nisbatan juda katta. Model hatto o'qitish ma'lumotini ham tushuntira olmayapti, bu underfitting.
```

## Polinom darajasi bilan tajriba

Overfittingni ko'z bilan ko'rish uchun sun'iy ma'lumot olamiz: haqiqiy qonuniyat sinus to'lqini, unga kichik shovqin qo'shilgan. O'qitish uchun atigi 15 ta nuqta beramiz, sifatni esa xuddi shu qonuniyatdan olingan 200 ta yangi nuqtada tekshiramiz. Ularga 1-, 3- va 12-darajali [[polinomlarni|polynomial-regression]] moslaymiz.

Ishga tushirishdan oldin taxmin qiling: 12-darajali polinomning o'qitish xatosi 3-darajalinikidan katta bo'ladimi yoki kichik? Test xatosi-chi?

```python try
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures

def sinus_data(seed, n):
    rng = np.random.default_rng(seed)
    x = rng.uniform(0, 1, n).reshape(-1, 1)
    return x, np.sin(2 * np.pi * x[:, 0]) + rng.normal(0, 0.25, n)

x_tr, y_tr = sinus_data(0, 15)
x_te, y_te = sinus_data(1, 200)
for daraja in (1, 3, 12):
    m = make_pipeline(PolynomialFeatures(daraja), LinearRegression()).fit(x_tr, y_tr)
    tr = mean_squared_error(y_tr, m.predict(x_tr))
    te = mean_squared_error(y_te, m.predict(x_te))
    print(f"{daraja:>2}-daraja | o'qitish MSE: {tr:.3f} | test MSE: {te:.3f}")
```

**Kod izohi:**
- `sinus_data(seed, n)` bir xil qonuniyatdan `n` ta shovqinli nuqta yaratadi. `seed` har xil bo'lgani uchun test nuqtalari o'qitish nuqtalaridan farq qiladi.
- `PolynomialFeatures(daraja)` bitta `x` ustunidan `x, x², ..., xᵈ` ustunlarini yasaydi, `LinearRegression` esa ularning og'irliklarini topadi.
- **Kutilayotgan natija:** 1-daraja `0.157 / 0.449` (underfitting), 3-daraja `0.026 / 0.062` (muvozanat), 12-daraja `0.018 / 0.948` (overfitting: o'qitish xatosi eng kichik, test xatosi esa eng katta).

E'tibor bering: 12-daraja o'qitishda 3-darajadan atigi biroz yaxshi, testda esa 15 barobar yomon. 15 ta nuqtaga 13 ta parametrli model moslansa, u har bir shovqinli nuqtaga egilib o'tishga ulguradi.

## Bias va variance muvozanati

Model xatosini ikki manbaga ajratib tushunish qulay: [[bias va variance|bias-variance]].

- **Bias** (siljish) — model tuzilishining o'zidan kelib chiqadigan tizimli xato. To'g'ri chiziq qancha urinmasin sinusni chiza olmaydi. Yuqori bias underfittingga olib keladi.
- **Variance** (dispersiya) — o'qitish ma'lumoti biroz o'zgarganda modelning qanchalik keskin o'zgarishi. 12-darajali polinom bir nuqta siljisa butunlay boshqa egri chiziq chizadi. Yuqori variance overfittingga olib keladi.

Murakkablik oshgan sari bias kamayadi, variance esa ortadi. Test xatosi shuning uchun U shaklida o'zgaradi: avval tushadi, eng past nuqtaga yetadi, keyin yana ko'tariladi. Bizning vazifamiz — U ning tubini topish. Ko'proq ma'lumot variance ni kamaytiradi, shuning uchun katta datasetda murakkabroq modelni ham "ko'tarish" mumkin.

**Nimaga e'tibor bering:** darajani 1 dan boshlab bittadan oshiring. Test MSE qaysi darajada eng kichik bo'ladi? Shu darajadan keyin o'qitish MSE va test MSE orasidagi oraliq qanday o'zgaradi? Keyin `seed` boshqa bo'lgan holatni tasavvur qiling: yuqori darajadagi egri chiziq ko'proq o'zgaradimi yoki pastki darajadagi?

```visual
widget: poly-fit
title: Polinom darajasi, o'qitish va test MSE
seed: 7
max_degree: 9
```

```quiz
question: Model murakkabligi oshirilganda bias va variance odatda qanday o'zgaradi?
options:
  - Ikkalasi ham kamayadi
  - Bias ortadi, variance kamayadi
  - Bias kamayadi, variance ortadi
  - Ikkalasi ham o'zgarmaydi, faqat o'qitish vaqti ortadi
answer: C
explain: Murakkab model egiluvchanroq, shuning uchun tizimli xatosi (bias) kamayadi, lekin ma'lumotdagi tasodifiy o'zgarishlarga sezgirligi (variance) ortadi.
```

## Tekshiruv to'plami: testga tegmasdan tanlash

Eng yaxshi darajani qanday tanlaymiz? Test xatosiga qarab tanlash xato: 1-mavzuda ko'rganimizdek, test to'plami tanlovga aralashsa, yakuniy baho optimistik bo'lib qoladi. Yechim — ma'lumotni uchga bo'lish:

1. **O'qitish to'plami** — modellar shu yerda o'qitiladi.
2. [[Tekshiruv to'plami|validation-set]] (validation) — turli giperparametrlar shu yerda solishtiriladi va eng yaxshisi tanlanadi.
3. **Test to'plami** — tanlov tugagach, g'olib model faqat bir marta shu yerda baholanadi.

Polinom darajasi — [[giperparametr|hyperparameter]]: u ma'lumotdan o'rganilmaydi, biz uni oldindan beramiz. Quyidagi kodda darajani tekshiruv to'plami yordamida tanlaymiz va test to'plamini faqat oxirida ochamiz.

```python try
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures

rng = np.random.default_rng(0)
x = rng.uniform(0, 1, 60).reshape(-1, 1)
y = np.sin(2 * np.pi * x[:, 0]) + rng.normal(0, 0.25, 60)

x_qolgan, x_test, y_qolgan, y_test = train_test_split(x, y, test_size=0.25, random_state=0)
x_tr, x_val, y_tr, y_val = train_test_split(x_qolgan, y_qolgan, test_size=0.33, random_state=0)

val_xato = {}
for daraja in range(1, 13):
    m = make_pipeline(PolynomialFeatures(daraja), LinearRegression()).fit(x_tr, y_tr)
    val_xato[daraja] = mean_squared_error(y_val, m.predict(x_val))
eng_yaxshi = min(val_xato, key=val_xato.get)
print("Qismlar:", len(x_tr), "/", len(x_val), "/", len(x_test))
print("Tekshiruv bo'yicha eng yaxshi daraja:", eng_yaxshi)

yakuniy = make_pipeline(PolynomialFeatures(eng_yaxshi), LinearRegression()).fit(x_qolgan, y_qolgan)
print(f"Yakuniy test MSE: {mean_squared_error(y_test, yakuniy.predict(x_test)):.3f}")
```

**Kod izohi:**
- Birinchi `train_test_split` test qismini (25%) qulflab qo'yadi. Ikkinchisi qolgan qismdan tekshiruv to'plamini ajratadi.
- Tsikl 12 ta darajani faqat o'qitish qismida o'qitib, tekshiruv qismida baholaydi. `min(val_xato, key=val_xato.get)` eng kichik xato bergan darajani qaytaradi.
- G'olib daraja tanlangach, model o'qitish va tekshiruv qismlari birgalikda (`x_qolgan`) qayta o'qitiladi va testda bir marta baholanadi.
- **Kutilayotgan natija:** `30 / 15 / 15` qism, tanlangan daraja `4`, yakuniy test MSE `0.096`.

Tekshiruv to'plami kichik bo'lsa, tanlov tasodifga bog'liq bo'lib qoladi: boshqa `random_state` bilan boshqa daraja tanlanishi mumkin. Bu muammoni keyinroq (cross-validation mavzusida) ma'lumotni bir necha marta navbat bilan bo'lish orqali hal qilamiz.

```quiz
question: Uchta to'plamdan qaysi biri giperparametrni (masalan, polinom darajasini) tanlash uchun ishlatiladi?
options:
  - O'qitish to'plami
  - Tekshiruv to'plami
  - Test to'plami
  - Uchalasining birlashmasi
answer: B
explain: O'qitish xatosi murakkab modelni doim yaxshi ko'rsatadi, test esa faqat yakuniy baho uchun. Tanlov tekshiruv to'plamida qilinadi.
```

## Regulyarizatsiya g'oyasi

Ortiqcha moslashgan modelning og'irliklari ko'pincha juda katta bo'ladi: musbat va manfiy ulkan sonlar bir-birini nozik muvozanatlab, egri chiziqni har bir nuqtaga buradi. [[Regulyarizatsiya|regularization]] yo'qotish funksiyasiga katta og'irliklar uchun jarima qo'shadi:

**Jami yo'qotish = MSE + α · jarima(w)**

Endi algoritm ikki narsani birga muvozanatlaydi: nuqtalarga yaqin o'tish va og'irliklarni kichik saqlash. `α` (alpha) jarimaning kuchini boshqaradigan giperparametr: `α = 0` da oddiy regressiya qoladi, `α` juda katta bo'lsa og'irliklar nolga intilib, model underfittingga tushadi.

**Qo'lda hisoblaymiz.** Ikki model bir xil ma'lumotda deyarli bir xil MSE beradi. A modeli: MSE = 0.10, og'irliklar `w = (3, −3)`. B modeli: MSE = 0.12, `w = (0.5, 0.4)`. L2 jarimasi og'irliklar kvadratlari yig'indisi, `α = 0.1` olamiz.

- A: 0.10 + 0.1 · (3² + (−3)²) = 0.10 + 0.1 · 18 = **1.90**
- B: 0.12 + 0.1 · (0.5² + 0.4²) = 0.12 + 0.1 · 0.41 = **0.161**

Jarimasiz A biroz yaxshi edi, jarima bilan esa B aniq g'olib. Regulyarizatsiya "o'qitishda biroz yomonroq, lekin soddaroq" modelni afzal ko'radi. Aynan shunday model yangi ma'lumotda ko'pincha yaxshiroq ishlaydi.

```quiz
question: alpha = 0 bo'lsa Ridge regressiya nimaga aylanadi?
options:
  - Barcha og'irliklari nol bo'lgan modelga
  - Oddiy chiziqli regressiyaga
  - Lasso regressiyaga
  - Logistik regressiyaga
answer: B
explain: Jarima nolga ko'paytiriladi va yo'qoladi, faqat MSE qoladi. Bu oddiy eng kichik kvadratlar usuli.
```

## Ridge (L2): og'irliklarni kichraytirish

[[Ridge|ridge]] jarima sifatida og'irliklar kvadratlari yig'indisini oladi: `α · Σ wⱼ²`. Kvadrat tufayli katta og'irliklar juda qattiq jazolanadi, kichiklari esa deyarli tegilmaydi. Natijada barcha og'irliklar nolga tomon tortiladi, lekin odatda aynan nolga tushmaydi.

Ikki muhim amaliy qoida bor. Birinchisi: jarimadan oldin belgilar [[standartlashtiriladi|standardization]]. Aks holda katta birlikdagi ustun (masalan, so'mdagi narx) kichik og'irlik bilan "yashirinib" jarimadan qochadi, kichik birlikdagi ustun esa nohaq jazolanadi. Ikkinchisi: `StandardScaler` faqat o'qitish qismida o'qitiladi, aks holda test qismining o'rtachasi va tarqalishi o'qitishga "sizib" o'tadi.

Quyidagi kodda 12-darajali polinomga turli `alpha` bilan Ridge qo'llaymiz. Bu safar ham tekshiruv uchun yangi 200 ta nuqta ishlatamiz.

```python try
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

def sinus_data(seed, n):
    rng = np.random.default_rng(seed)
    x = rng.uniform(0, 1, n).reshape(-1, 1)
    return x, np.sin(2 * np.pi * x[:, 0]) + rng.normal(0, 0.25, n)

x_tr, y_tr = sinus_data(0, 15)
x_val, y_val = sinus_data(1, 200)
for alpha in (0.000001, 0.0001, 0.001, 0.01, 0.1, 1.0):
    m = make_pipeline(PolynomialFeatures(12), StandardScaler(), Ridge(alpha=alpha)).fit(x_tr, y_tr)
    w = m[-1].coef_
    print(f"alpha = {alpha:<8} | eng katta |w|: {np.abs(w).max():6.2f} | tekshiruv MSE: {mean_squared_error(y_val, m.predict(x_val)):.3f}")
```

**Kod izohi:**
- Pipeline uch qadamdan iborat: polinom belgilarini yasash, ularni standartlashtirish, Ridge. `fit` chaqirilganda `StandardScaler` faqat `x_tr` dan o'rganadi.
- `m[-1]` pipeline'ning oxirgi qadami (Ridge), `coef_` uning og'irliklari. `np.abs(w).max()` eng katta og'irlikning mutlaq qiymati.
- **Kutilayotgan natija:** `alpha` oshgan sari eng katta og'irlik `49.94` dan `0.27` gacha kichrayadi. Tekshiruv MSE esa U shaklida: `0.472`, `0.091`, `0.066`, `0.080`, `0.215`, `0.317`. Eng yaxshi natija `alpha = 0.001` da.

Bu natijani diqqat bilan o'qing. Juda kichik `alpha` overfittingni to'xtata olmaydi, juda katta `alpha` esa modelni haddan tashqari soddalashtiradi. Optimal `alpha` doim ma'lumotga bog'liq, uni oldindan bilib bo'lmaydi, faqat tekshiruv orqali topiladi.

## Lasso (L1): keraksiz belgilarni o'chirish

[[Lasso|lasso]] jarima sifatida og'irliklar modullari yig'indisini oladi: `α · Σ |wⱼ|`. Farq kichik ko'rinadi, lekin natijasi boshqacha: Lasso kuchsiz belgilarning og'irligini **aynan nolga** tushiradi. Demak, u regulyarizatsiya bilan birga avtomatik **belgi tanlash** (feature selection) ham qiladi.

Nega aynan nol? Ridge jarimasi `w²` nol atrofida juda tekis: og'irlik kichrayib qolganda uni yana kichraytirish deyarli foyda bermaydi. Lasso jarimasi `|w|` esa nolgacha bir xil tezlikda pasayadi, shuning uchun kuchsiz belgining og'irligini nolgacha surish har doim "arziydi".

Tajriba uchun 10 ta belgili sun'iy ma'lumot olamiz, ulardan faqat uchtasi nishonga haqiqatan ta'sir qiladi. Lasso shu uchtasini topa oladimi?

```python try
import numpy as np
from sklearn.datasets import make_regression
from sklearn.linear_model import Lasso, Ridge
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

X, y = make_regression(n_samples=120, n_features=10, n_informative=3, noise=15, random_state=7)
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=0)
scaler = StandardScaler().fit(X_tr)
X_tr_s, X_te_s = scaler.transform(X_tr), scaler.transform(X_te)

for alpha in (0.1, 1.0, 5.0, 20.0):
    lasso = Lasso(alpha=alpha, max_iter=10000).fit(X_tr_s, y_tr)
    print(f"alpha = {alpha:<4} | nol og'irliklar: {int((lasso.coef_ == 0).sum())}/10 | test R²: {lasso.score(X_te_s, y_te):.3f}")
print("Lasso, alpha=5:", np.round(Lasso(alpha=5.0, max_iter=10000).fit(X_tr_s, y_tr).coef_, 1))
print("Ridge, alpha=5:", np.round(Ridge(alpha=5.0).fit(X_tr_s, y_tr).coef_, 1))
```

**Kod izohi:**
- `make_regression(..., n_informative=3)` nishonga faqat 3 ta belgi ta'sir qiladigan ma'lumot yaratadi, qolgan 7 tasi shovqin.
- `scaler.fit(X_tr)` faqat o'qitish qismida o'qitiladi, keyin ikkala qismga `transform` qo'llanadi.
- `(lasso.coef_ == 0).sum()` aynan nolga teng og'irliklarni sanaydi. `max_iter=10000` optimallashtirish oxirigacha yetishi uchun beriladi.
- **Kutilayotgan natija:** nol og'irliklar soni `2`, `4`, `7`, `8` ga o'sadi. Test R² `alpha = 5` gacha deyarli o'zgarmaydi (`0.915`, `0.918`, `0.912`), `alpha = 20` da esa `0.705` ga tushadi. `alpha = 5` da Lasso faqat 2-, 3- va 7-belgilarni qoldiradi, Ridge esa barcha 10 ta og'irlikni noldan farqli saqlaydi. `-0.` yozuvi juda kichik manfiy son emas, bu shunchaki nolning chop etilishi.

**Qachon qaysi biri?** Ko'p belgilar biroz-biroz foydali bo'lsa, Ridge barqarorroq. Belgilarning faqat bir qismi muhim deb gumon qilsangiz yoki modelni tushuntirish oson bo'lishi kerak bo'lsa, Lasso foydali. Ikkalasini birlashtirgan Elastic Net ham bor, u bu kursdan tashqarida.

```quiz
question: Lasso alpha = 5 da 10 ta og'irlikdan 7 tasini nolga tushirdi, test R² esa deyarli o'zgarmadi. Bundan qanday xulosa chiqadi?
options:
  - Lasso noto'g'ri ishlagan, og'irliklar nolga tushmasligi kerak edi
  - Nolga tushgan 7 ta belgi nishonni bashorat qilishga deyarli hissa qo'shmagan
  - Ridge har doim Lassodan yaxshi bo'ladi
  - alpha ni yanada oshirsak R² albatta oshadi
answer: B
explain: Belgilar olib tashlanganda sifat saqlangan bo'lsa, ular ortiqcha bo'lgan. alpha = 20 da esa muhim belgi ham o'chib, R² 0.705 ga tushdi.
```

## Amaliy topshiriqqa ko'prik: A05

A05 da sizga dataset, nishon ustuni va `alpha` qiymati beriladi. Topshiriqni bajarish uchun shu mavzuning uch qadami kerak bo'ladi:

1. **Ridge (L2) va test R²** — "Ridge (L2): og'irliklarni kichraytirish" qadami. Bu yerda masshtablash pipeline ichida emas, alohida qilinadi: `scaler.fit` faqat o'qitish qismida.
2. **Lasso (L1) va nol og'irliklar soni** — "Lasso (L1): keraksiz belgilarni o'chirish" qadami. Sanash usuli shu qadamdagi kod izohida.
3. **Taqqoslash** — ikki modelning test R² ini solishtirish. Teng bo'lgan holat uchun shartda qoida berilgan, uni o'qib chiqing.

Boshlashdan oldin o'zingizni tekshiring:

- `StandardScaler().fit_transform(X)` ni butun `X` ga qo'llash nega xato ekanini bir gap bilan ayta olasizmi?
- R² ni qaysi qismda hisoblash kerak: o'qitishdami yoki testdami? Shartni qayta o'qing.
- Lasso'dan `ConvergenceWarning` chiqsa, nima qilasiz? (Shartdagi `max_iter` ga e'tibor bering.)
- R² manfiy chiqishi mumkinmi? Ha: model o'rtacha qiymatni aytishdan ham yomon bo'lsa, R² noldan kichik bo'ladi. Bu kodda xato borligini bildirmaydi, lekin sabab haqida o'ylashga arziydi.

Topshirgandan so'ng ikkita savol sizning kodingiz va `alpha` qiymatingiz haqida bo'ladi. Ularga javob berish uchun "alpha oshsa nima o'zgaradi?" degan savolga o'zingiz javob bera olishingiz kerak.

## Xulosa va o'z-o'zini tekshirish

**Asosiy fikrlar:**

- Tashxis uchun doim ikki son kerak: o'qitish xatosi va test (yoki tekshiruv) xatosi.
- Murakkablik oshgan sari bias kamayadi, variance ortadi. Test xatosi U shaklida o'zgaradi.
- Giperparametrlar tekshiruv to'plamida tanlanadi. Test to'plami faqat oxirida, bir marta ochiladi.
- Regulyarizatsiya yo'qotishga og'irliklar uchun jarima qo'shadi. `alpha` jarima kuchini boshqaradi.
- Ridge og'irliklarni kichraytiradi, Lasso esa kuchsizlarini aynan nolga tushirib belgi tanlaydi.
- Regulyarizatsiyadan oldin standartlashtirish shart, `StandardScaler` faqat o'qitish qismida o'qitiladi.

**O'zingizni tekshiring:**

1. Do'stingiz "modelim o'qitishda 99% aniqlikka erishdi, demak zo'r" dedi. Unga qaysi savolni berasiz?
2. Nega optimal `alpha` ni test to'plamida tanlash mumkin emas? Javobingizni 1-mavzudagi misol bilan bog'lang.
3. 500 ta belgili ma'lumotda faqat 20 ta belgi muhim deb gumon qilinadi. Ridge yoki Lasso? Nega?

**Keyingi mavzu:** logistik regressiya. Tasniflash masalasiga o'tamiz va regulyarizatsiya u yerda `C` parametri ko'rinishida qaytadi: `C` qancha kichik bo'lsa, jarima shuncha kuchli.

**Manbalar:**

- G. James va boshq. *An Introduction to Statistical Learning*, 2-nashr, Springer, 2021 — 2.2-bo'lim (bias-variance), 5.1 (tekshiruv to'plami), 6.2 (Ridge va Lasso).
- T. Hastie, R. Tibshirani, J. Friedman. *The Elements of Statistical Learning*, 2-nashr, Springer, 2009 — 3.4-bo'lim.
- A. Géron. *Hands-On Machine Learning*, 3-nashr, O'Reilly, 2022 — 4-bob ("Regularized Linear Models").
- scikit-learn hujjati: "Linear Models" — Ridge, Lasso bo'limlari; "Common pitfalls and recommended practices" (ma'lumot sizishi).

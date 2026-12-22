# Tayanch vektorlar mashinasi (SVM)

## Bu mavzuda nimani o'rganamiz

Ikki mahalla orasidan yo'l o'tkazish kerak deylik. Yo'lni bitta uyning devoriga tegib o'tadigan qilib ham chizish mumkin, ikkala mahalladan imkon qadar uzoqroq qilib ham. Ikkinchi yo'l xavfsizroq: yangi uy qurilsa ham, u yo'lning "o'z" tomonida qolishi ehtimoli yuqori. SVM ham sinflar orasidan shunday eng keng "ko'cha" qidiradi. U o'rta hajmli jadval ma'lumotlarida, matn va bioinformatika masalalarida hanuz kuchli va keng qo'llanadigan model.

Mavzu oxirida siz quyidagilarni bajara olasiz:

1. Chiziqli SVM qaror funksiyasini va ko'cha kengligini `2 / ‖w‖` **hisoblaysiz**.
2. Tayanch vektorlar nima ekanini **tushuntirasiz** va `support_`, `support_vectors_`, `n_support_` atributlaridan **foydalanasiz**.
3. `C` parametri ko'cha kengligi, tayanch vektorlar soni va overfittingga qanday ta'sir qilishini **izohlaysiz**.
4. Yadro (kernel) g'oyasini **tushuntirasiz** va masalaga mos yadroni (`linear`, `poly`, `rbf`) **tanlaysiz**.
5. Masshtablash, `C` va `gamma` ni pipeline va cross-validation bilan **sozlaysiz** va SVM ni boshqa modellar bilan **solishtirasiz**.

**Oldingi bilim:** logistik regressiya mavzusi (qaror chegarasi, `C` parametri), k-NN mavzusi (masofa va masshtablash), cross-validation mavzusi (`cross_val_score`, `GridSearchCV`, pipeline), qarorlar daraxti mavzusi.

**Shu mavzuga bog'langan amaliy topshiriq:** A08 "SVM va yadrolar".

## Eng keng ko'cha

Ikki o'lchovda chiziqli tasniflagich ushbu qaror funksiyasini hisoblaydi:

`f(x) = w₁ · x₁ + w₂ · x₂ + b`

`f(x) > 0` bo'lsa bir sinf, `f(x) < 0` bo'lsa ikkinchi sinf. `f(x) = 0` — [[qaror chegarasi|decision-boundary]]. Logistik regressiyada `w` va `b` log-loss ni kamaytirish orqali topilardi. [[SVM|svm]] (support vector machine) esa boshqa mezon qo'yadi: chegaraning ikki tomonida `f(x) = −1` va `f(x) = +1` chiziqlari bilan "ko'cha" chiziladi va bu ko'cha imkon qadar keng bo'lishi kerak. Ko'cha kengligi `2 / ‖w‖`, bu yerda `‖w‖ = √(w₁² + w₂²)`. Demak, ko'chani kengaytirish `‖w‖` ni kichraytirish bilan bir xil.

**Qo'lda ko'raylik.** Olti nuqta: 0-sinf (1, 1), (2, 1), (1, 2) va 1-sinf (3, 3), (4, 3), (3, 4). Sinflarga eng yaqin nuqtalarda `x₁ + x₂` yig'indisi 3 (0-sinf) va 6 (1-sinf). Eng keng ko'cha shu ikki chiziq orasida, o'rtasi `x₁ + x₂ = 4.5`. `f` ni `w = (a, a)` ko'rinishida izlaymiz va ko'cha chetlarida ±1 bo'lishini talab qilamiz:

- `3a + b = −1` va `6a + b = +1`, bundan `a = 2/3 ≈ 0.667`, `b = −3`.
- Ko'cha kengligi: `2 / ‖w‖ = 2 / (0.667 · √2) = 2 / 0.943 = 2.121`.
- Yangi nuqta (2.5, 2.5): `f = 0.667 · 5 − 3 = 0.333 > 0`, ya'ni 1-sinf, lekin ko'cha ichida (|f| < 1).

Endi scikit-learn ning `SVC` klassi shu natijani topadimi, tekshiramiz. Ishga tushirishdan oldin taxmin qiling: olti nuqtaning qaysilari ko'cha chetida yotadi?

```python try
import numpy as np
from sklearn.svm import SVC

X = np.array([[1, 1], [2, 1], [1, 2], [3, 3], [4, 3], [3, 4]])
y = np.array([0, 0, 0, 1, 1, 1])
svm = SVC(kernel="linear", C=1000, tol=1e-8).fit(X, y)
w, b = svm.coef_[0], svm.intercept_[0]
print("w =", w.round(3), "| b =", round(b, 3))
print("Ko'cha kengligi 2/||w|| =", round(2 / np.linalg.norm(w), 3))
print("f(x) o'qitish nuqtalarida:", svm.decision_function(X).round(3))
print("Yangi nuqta (2.5, 2.5):", svm.decision_function([[2.5, 2.5]]).round(3), "| sinf:", svm.predict([[2.5, 2.5]]))
```

**Kod izohi:**
- `SVC(kernel="linear")` chiziqli SVM. `C=1000` xatoga juda katta jarima beradi, ya'ni ko'cha ichiga nuqta kiritmaslikni talab qiladi (keyingi qadamlarda batafsil). `tol=1e-8` optimallashtirishni aniqroq qiladi, shunda sonlar qo'lda hisoblaganimizga to'liq mos keladi.
- `coef_` va `intercept_` — `w` va `b`. Ular faqat chiziqli yadroda mavjud.
- `decision_function(X)` har bir nuqta uchun `f(x)` ni qaytaradi. `np.linalg.norm(w)` — `‖w‖`.
- **Kutilayotgan natija:** `w = [0.667 0.667]`, `b = -3.0`, ko'cha kengligi `2.121`. `f(x)` qiymatlari `[-1.667 -1. -1. 1. 1.667 1.667]`. Yangi nuqta uchun `0.333`, sinf `1`.

Uchta nuqtada `f(x)` aynan −1 yoki +1: (2, 1), (1, 2) va (3, 3) ko'cha chetida yotibdi. Qolgan uchtasi ko'chadan tashqarida.

## Tayanch vektorlar va n_support_

Ko'cha chetida yoki ichida yotgan nuqtalar [[tayanch vektorlar|support-vector]] (support vectors) deyiladi. Chegara faqat shularga bog'liq: ko'chadan tashqaridagi nuqtani olib tashlasangiz yoki biroz siljitsangiz, chegara qimirlamaydi. SVM nomi shundan: chegara bir necha "tayanch" nuqtaga suyanib turadi.

O'qitilgan `SVC` da uchta atribut bor:

- `support_` — tayanch vektorlarning o'qitish to'plamidagi qator raqamlari;
- `support_vectors_` — ularning koordinatalari;
- `n_support_` — **har bir sinfdagi** tayanch vektorlar soni, sinflar tartibida massiv. Jami sonni olish uchun yig'indisi kerak: `n_support_.sum()`. Natija NumPy butun soni, oddiy Python soni kerak bo'lsa `int(...)` ga o'raladi.

Oldingi olti nuqtada `support_` = `[1 2 3]`, `n_support_` = `[2 1]` bo'ladi: 0-sinfdan ikkita, 1-sinfdan bitta. Endi kattaroq misolda "chegara faqat tayanch vektorlarga bog'liq" degan da'voni tekshiramiz: SVM ni avval barcha 200 nuqtada, keyin faqat tayanch vektorlarda o'qitamiz. Taxmin qiling: 200 ta nuqtadan nechtasi tayanch vektor bo'ladi?

```python try
from sklearn.datasets import make_blobs
from sklearn.svm import SVC

X, y = make_blobs(n_samples=200, centers=2, cluster_std=1.0, random_state=2)
toliq = SVC(kernel="linear", C=1).fit(X, y)
print("Jami misollar:", len(X), "| n_support_:", toliq.n_support_, "| jami:", int(toliq.n_support_.sum()))
print("Tayanch vektorlar qatorlari:", toliq.support_)
faqat_sv = SVC(kernel="linear", C=1).fit(X[toliq.support_], y[toliq.support_])
print("Barcha nuqtalarda:  w =", toliq.coef_[0].round(3), "| b =", toliq.intercept_.round(3))
print("Faqat tayanchlarda: w =", faqat_sv.coef_[0].round(3), "| b =", faqat_sv.intercept_.round(3))

X3, y3 = make_blobs(n_samples=300, centers=3, cluster_std=1.0, random_state=0)
uch = SVC(kernel="linear", C=1).fit(X3, y3)
print("3 sinf | n_support_:", uch.n_support_, "| jami:", int(uch.n_support_.sum()), "| support_vectors_ shakli:", uch.support_vectors_.shape)
```

**Kod izohi:**
- `make_blobs(..., centers=2)` ikki "bulut" shaklidagi sinflarni yaratadi.
- `X[toliq.support_]` faqat tayanch vektor qatorlarini oladi va ikkinchi model shu qatorlarda o'qitiladi.
- Uch sinfli misolda `n_support_` uchta sondan iborat. `support_vectors_.shape` — (tayanch vektorlar soni, belgilar soni).
- **Kutilayotgan natija:** 200 ta nuqtadan `n_support_` = `[2 1]`, jami `3`. Ikkala modelda ham `w = [0.171 0.499]`, `b = [2.711]`. Uch sinfda `n_support_` = `[24 16 22]`, jami `62`, shakl `(62, 2)`.

200 ta nuqtadan 197 tasini olib tashlasak ham model o'zgarmadi. Bu SVM ning muhim xossasi: bashorat uchun faqat tayanch vektorlarni saqlash yetarli. Lekin bu son kichik bo'lishi kafolatlanmagan. Keyingi qadamlarda ko'rasiz: sinflar aralashgan bo'lsa yoki `C` kichik bo'lsa, tayanch vektorlar o'qitish misollarining katta qismini tashkil qilishi mumkin.

```quiz
question: Uch sinfli masalada svm.n_support_ massivi [14, 9, 11] ga teng. int(svm.n_support_.sum()) nimani qaytaradi?
options:
  - "3"
  - "14"
  - "34"
  - "11"
answer: C
explain: n_support_ har bir sinfdagi tayanch vektorlar soni. Jami 14 + 9 + 11 = 34. 3 — sinflar soni (massiv uzunligi), 14 — faqat birinchi sinf.
```

## Yumshoq margin va C parametri

Real ma'lumotda sinflar odatda biroz aralashgan va hech bir to'g'ri chiziq ularni xatosiz ajrata olmaydi. Shuning uchun SVM **yumshoq margin** (soft margin) ishlatadi: ba'zi nuqtalar ko'cha ichiga kirishi yoki hatto noto'g'ri tomonga o'tishi mumkin, lekin buning uchun jarima to'lanadi. Sinflarni `yᵢ = −1` va `yᵢ = +1` deb belgilasak, har bir nuqtaning jarimasi:

`ξᵢ = max(0, 1 − yᵢ · f(xᵢ))`

SVM quyidagi kattalikni kamaytiradi: `½ · ‖w‖² + C · Σ ξᵢ`. Birinchi had ko'chani kengaytirishga, ikkinchisi jarimalarni kamaytirishga intiladi. `C` ular orasidagi muvozanatni belgilaydi.

**Qo'lda hisoblaymiz.** Uchta nuqta `y = +1` sinfida, ular uchun `f(x)` qiymatlari 1.4, 0.6 va −0.3:

1. `f = 1.4`: `ξ = max(0, 1 − 1.4) = 0`. Nuqta ko'chadan tashqarida, jarima yo'q.
2. `f = 0.6`: `ξ = 1 − 0.6 = 0.4`. To'g'ri tomonda, lekin ko'cha ichida.
3. `f = −0.3`: `ξ = 1 − (−0.3) = 1.3`. Noto'g'ri tomonda, ya'ni xato tasniflangan.

Jarimalar yig'indisi 1.7. `C = 1` da u maqsad funksiyasiga 1.7, `C = 10` da 17 qo'shadi. Ikkinchi va uchinchi nuqtalar tayanch vektor bo'ladi, birinchisi bo'lmaydi.

Bundan `C` ning ta'siri kelib chiqadi:

- **Kichik `C`**: jarima arzon, SVM keng ko'chani afzal ko'radi va ko'p nuqtani ko'cha ichida qoldiradi. Tayanch vektorlar ko'p, model soddaroq ([[regulyarizatsiya|regularization]] kuchli). Haddan kichik `C` underfitting beradi.
- **Katta `C`**: jarima qimmat, ko'cha torayadi, tayanch vektorlar kamayadi, model o'qitish nuqtalariga qattiqroq moslashadi. Haddan katta `C` overfitting xavfini oshiradi.

Logistik regressiyadagi `C` ham xuddi shu ma'noda edi: regulyarizatsiyaga teskari. Aralash sinflarda chiziqli SVM uchun `C` ni o'zgartirib ko'ramiz. Taxmin qiling: `C` 1000 barobar oshsa, tayanch vektorlar soni va test aniqligi qanday o'zgaradi?

```python try
import numpy as np
from sklearn.datasets import make_blobs
from sklearn.model_selection import train_test_split
from sklearn.svm import SVC

X, y = make_blobs(n_samples=300, centers=2, cluster_std=2.5, random_state=2)
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=0, stratify=y)
for C in (0.001, 0.01, 0.1, 1, 100):
    m = SVC(kernel="linear", C=C).fit(X_tr, y_tr)
    kenglik = 2 / np.linalg.norm(m.coef_[0])
    print(f"C = {C:<6} | SV: {int(m.n_support_.sum()):>3} / {len(X_tr)} | kenglik: {kenglik:.2f} | "
          f"o'qitish: {m.score(X_tr, y_tr):.3f} | test: {m.score(X_te, y_te):.3f}")
```

**Kod izohi:**
- `cluster_std=2.5` bulutlarni kengaytiradi, sinflar bir-biriga kirib qoladi.
- Har bir `C` uchun tayanch vektorlar soni (210 ta o'qitish nuqtasidan), ko'cha kengligi va ikki aniqlik chiqariladi.
- **Kutilayotgan natija:** tayanch vektorlar `109 → 54 → 35 → 31 → 31`, ko'cha kengligi `8.70 → 4.74 → 3.08 → 2.63 → 2.45`. O'qitish aniqligi `0.943`, `0.948`, `0.952`, `0.948`, `0.938`, test aniqligi `0.967`, `0.967`, `0.967`, `0.967`, `0.956`.

`C` oshgan sari ko'cha torayib, tayanch vektorlar kamaydi. Aniqlik esa bu oddiy chiziqli masalada deyarli o'zgarmadi: ikki bulutni ajratadigan chiziq yo'nalishi har gal deyarli bir xil chiqdi. `C` ning aniqlikka kuchli ta'sirini egri chegarali modellarda ko'ramiz (RBF qadami). Muhim xulosa: `C` ni ham boshqa giperparametrlar kabi CV bilan tanlash kerak, uning "doim yaxshi" qiymati yo'q.

```quiz
question: Chiziqli SVM da C ni 0.01 dan 100 ga oshirdingiz. Odatda qaysi o'zgarish kuzatiladi?
options:
  - Ko'cha kengayadi va tayanch vektorlar ko'payadi
  - Ko'cha torayadi va tayanch vektorlar kamayadi
  - Ko'cha kengligi o'zgarmaydi, faqat b siljiydi
  - Barcha o'qitish nuqtalari tayanch vektorga aylanadi
answer: B
explain: Katta C ko'cha ichidagi nuqtalarga qattiq jarima beradi, shuning uchun SVM ko'chani toraytirib, ichidagi nuqtalarni kamaytiradi. Birinchi variant kichik C ga xos. Barcha nuqtalar tayanch vektor bo'lishi juda kichik C da uchraydi.
```

## Masshtablash SVM uchun majburiy

SVM `‖w‖` ni kichraytiradi va (keyingi qadamdagi RBF yadrosida) nuqtalar orasidagi masofani hisoblaydi. Ikkala holatda ham belgilarning o'lchov birligi muhim: 1000 barobar katta birlikdagi ustun masofani o'zi egallab oladi, k-NN da ko'rganimizdek. Shuning uchun SVM oldidan [[standartlash|standardization]] qilinadi va cross-validation da u [[pipeline]] ichida turadi.

Sun'iy masalada 5 ta belgidan birinchi uchtasi foydali, beshinchisi esa 1000 ga ko'paytirilgan shovqin. RBF yadroli SVM ni masshtablashsiz va pipeline ichida masshtablash bilan solishtiramiz.

```python try
import numpy as np
from sklearn.datasets import make_classification
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

X, y = make_classification(n_samples=300, n_features=5, n_informative=3, n_redundant=0,
                           shuffle=False, random_state=1)
X[:, 4] = X[:, 4] * 1000
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
xom = cross_val_score(SVC(kernel="rbf"), X, y, cv=cv).mean()
masshtab = cross_val_score(make_pipeline(StandardScaler(), SVC(kernel="rbf")), X, y, cv=cv).mean()
print(f"Masshtablashsiz:        {xom:.3f}")
print(f"StandardScaler + SVC:   {masshtab:.3f}")
```

**Kod izohi:**
- `shuffle=False` foydali belgilarni oldinga qo'yadi, 5-ustun (indeks 4) shovqin.
- Pipeline ichidagi `StandardScaler` har bir bo'lakda faqat o'qitish qismida o'qitiladi, shuning uchun ma'lumot sizishi yo'q.
- **Kutilayotgan natija:** masshtablashsiz `0.530`, masshtablash bilan `0.897`.

Masshtablashsiz model tanga tashlashdan deyarli farq qilmadi. Bundan tashqari, masshtablanmagan ma'lumotda `kernel="linear"` bilan SVC ba'zan juda uzoq o'qitiladi: optimallashtirish katta sonlar bilan sekin yaqinlashadi. Agar SVM ning o'qitilishi kutilmaganda uzoq davom etsa, birinchi navbatda masshtabni tekshiring.

```quiz
question: Talaba SVC ni masshtablanmagan ma'lumotda o'qitdi va CV aniqligi 0.53 chiqdi. Pipeline ichida StandardScaler qo'shilgach 0.90 bo'ldi. Bu farqning asosiy sababi nima?
options:
  - Katta birlikdagi ustun masofa va og'irliklarni egallab, qolgan belgilar ta'sirini yo'qotgan edi
  - StandardScaler sinflar ulushini tenglashtirdi
  - Pipeline bilan CV bo'laklari soni oshdi
  - Masshtablash tayanch vektorlarni o'qitish to'plamidan olib tashladi
answer: A
explain: SVM masofaga va ‖w‖ ga tayanadi, shuning uchun o'lchov birliklari natijaga ta'sir qiladi. StandardScaler sinflar ulushiga va bo'laklar soniga tegmaydi.
```

## Yadro g'oyasi: o'lchovni oshirish

Ba'zi masalalarda hech bir to'g'ri chiziq sinflarni ajrata olmaydi. Eng sodda misol bir o'lchovda: `x` = −3, −2, −1, 0, 1, 2, 3, va o'rtadagi uchta nuqta (−1, 0, 1) bir sinf, chetdagilar boshqa sinf. Bitta chegara son o'qini ikki qismga bo'ladi, uch qismga emas.

**Qo'lda ko'raylik.** Har bir nuqtaga ikkinchi belgi `x²` qo'shamiz. O'rta sinfda `x²` = 1, 0, 1, chetdagilarda `x²` = 4, 9, 4, 9. Endi `x² = 2.5` chizig'i sinflarni xatosiz ajratadi. Ko'cha chetlari `x² = 1` va `x² = 4` da, demak `f = a · x² + b` uchun `a + b = −1` va `4a + b = 1`, bundan `a = 0.667`, `b = −1.667`.

Bu g'oyani SVM "aqlli" tarzda qo'llaydi. Yangi belgilarni aniq hisoblash o'rniga, [[yadro|kernel]] (kernel) funksiyasi ikki nuqtaning yangi fazodagi o'xshashligini to'g'ridan-to'g'ri hisoblaydi. Bu **yadro hiylasi** (kernel trick) deyiladi va hatto cheksiz o'lchovli fazoda ham ishlaydi. scikit-learn dagi asosiy yadrolar:

- `linear` — oddiy skalyar ko'paytma, to'g'ri chiziq yoki tekislik chegara;
- `poly` — `(γ · x · x' + r)ᵈ`, d-darajali ko'phadli chegara (`degree` parametri, standart 3);
- `rbf` — `exp(−γ · ‖x − x'‖²)`, yaqin nuqtalar uchun 1 ga, uzoq nuqtalar uchun 0 ga yaqin. Istalgan shakldagi egri chegarani chiza oladi.

```python try
import numpy as np
from sklearn.datasets import make_circles
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.svm import SVC

x = np.array([-3, -2, -1, 0, 1, 2, 3])
y = np.array([1, 1, 0, 0, 0, 1, 1])
X1 = x.reshape(-1, 1)
X2 = np.column_stack([x, x ** 2])
print("Faqat x:", round(SVC(kernel="linear", C=100).fit(X1, y).score(X1, y), 3))
m = SVC(kernel="linear", C=100).fit(X2, y)
print("x va x²:", m.score(X2, y), "| w =", m.coef_[0].round(3), "| b =", round(m.intercept_[0], 3))

Xc, yc = make_circles(n_samples=300, noise=0.1, factor=0.4, random_state=0)
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
for nom, model in [("linear", SVC(kernel="linear")), ("poly, degree=3", SVC(kernel="poly")),
                   ("poly, degree=2", SVC(kernel="poly", degree=2)), ("rbf", SVC(kernel="rbf"))]:
    s = cross_val_score(model, Xc, yc, cv=cv)
    print(f"{nom:<15} | CV: {s.mean():.3f} ± {s.std():.3f}")
```

**Kod izohi:**
- `np.column_stack([x, x ** 2])` ikkinchi belgi sifatida `x²` ni qo'shadi.
- `make_circles(..., factor=0.4)` bir sinf ichki halqada, ikkinchisi tashqi halqada joylashgan ma'lumot yaratadi.
- Har bir yadro bir xil `cv` bo'laklarida baholanadi.
- **Kutilayotgan natija:** faqat `x` bilan aniqlik `0.571`, `x²` qo'shilgach `1.0`, `w = [0. 0.667]`, `b = -1.667`. Halqalarda: `linear` `0.567 ± 0.033`, `poly, degree=3` `0.607 ± 0.025`, `poly, degree=2` `1.000 ± 0.000`, `rbf` `0.997 ± 0.007`.

Topilgan `w` birinchi belgiga (`x`) nol og'irlik berdi: model faqat `x²` dan foydalandi, bu bizning qo'lda topgan `x² = 2.5` chegaramiz. Halqalar misolida 3-darajali ko'phad yordam bermadi, 2-darajalisi esa ideal ishladi, chunki aylana tenglamasi `x₁² + x₂²` — ikkinchi darajali. RBF esa darajani tanlamasdan ham deyarli ideal natija berdi. Shu sababli RBF `SVC` da standart yadro (`kernel="rbf"`) va amalda birinchi sinab ko'riladigan variant.

```quiz
question: Sinflar bir-birining ichida joylashgan ikki halqa shaklida. Qaysi tanlov eng past natija beradi?
options:
  - SVC(kernel="rbf")
  - SVC(kernel="poly", degree=2)
  - x₁² + x₂² ni yangi belgi qilib qo'shib, SVC(kernel="linear")
  - Belgilarni o'zgartirmasdan SVC(kernel="linear")
answer: D
explain: Halqalarni to'g'ri chiziq ajrata olmaydi. Qolgan uchta yo'l ikkinchi darajali chegarani hosil qiladi, bevosita (yangi belgi) yoki yadro orqali.
```

## RBF: gamma va C ni birga sozlash

RBF yadrosida `gamma` (γ) har bir tayanch vektorning "ta'sir radiusini" belgilaydi: `exp(−γ · ‖x − x'‖²)`.

- **Kichik `gamma`**: har bir nuqta uzoqqacha ta'sir qiladi, chegara silliq, deyarli chiziqli. Underfitting xavfi.
- **Katta `gamma`**: ta'sir juda yaqin atrofda, chegara har bir nuqta atrofida "orolcha" chizadi. Overfitting xavfi.

`gamma="scale"` (standart) qiymatni ma'lumotdan hisoblaydi: `1 / (belgilar soni · X.var())`. Bu masshtablangan ma'lumot uchun odatda yaxshi boshlang'ich nuqta.

Shovqinli yarim oylarda to'rt xil `gamma` ni sinaymiz va qaror hududlarini chizamiz. Taxmin qiling: qaysi `gamma` da tayanch vektorlar eng ko'p bo'ladi?

```python try
import matplotlib.pyplot as plt
import numpy as np
from sklearn.datasets import make_moons
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.svm import SVC

X, y = make_moons(n_samples=300, noise=0.3, random_state=0)
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
xx, yy = np.meshgrid(np.linspace(X[:, 0].min() - 0.5, X[:, 0].max() + 0.5, 150),
                     np.linspace(X[:, 1].min() - 0.5, X[:, 1].max() + 0.5, 150))
fig, axlar = plt.subplots(1, 4, figsize=(12, 3))
for ax, g in zip(axlar, (0.1, 1, 10, 100)):
    m = SVC(kernel="rbf", gamma=g).fit(X, y)
    s = cross_val_score(SVC(kernel="rbf", gamma=g), X, y, cv=cv)
    Z = m.predict(np.c_[xx.ravel(), yy.ravel()]).reshape(xx.shape)
    ax.contourf(xx, yy, Z, alpha=0.3, cmap="coolwarm")
    ax.scatter(X[:, 0], X[:, 1], c=y, s=8, cmap="coolwarm")
    ax.set_title(f"gamma = {g}")
    print(f"gamma = {g:<5} | SV: {int(m.n_support_.sum()):>3} | o'qitish: {m.score(X, y):.3f} | CV: {s.mean():.3f}")
```

**Kod izohi:**
- `np.meshgrid` tekislikni 150 × 150 nuqtali to'rga bo'ladi. Model har bir to'r nuqtasining sinfini bashorat qiladi, `contourf` esa hududlarni bo'yaydi. Ikki belgi bo'yicha qaror chegarasini chizishning standart usuli shu.
- `np.c_[xx.ravel(), yy.ravel()]` to'r nuqtalarini ikki ustunli massivga aylantiradi.
- **Kutilayotgan natija:** `gamma = 0.1` — SV `133`, o'qitish `0.837`, CV `0.827`; `gamma = 1` — `87`, `0.937`, `0.930`; `gamma = 10` — `129`, `0.937`, `0.927`; `gamma = 100` — `264`, `0.987`, `0.893`. Grafikda 0.1 da chegara deyarli to'g'ri chiziq, 100 da esa nuqtalar atrofida mayda orolchalar.

Tashxis 5-mavzudagidek: `gamma = 0.1` da ikkala aniqlik past (underfitting), `gamma = 100` da o'qitish 0.987 ga chiqib, CV 0.893 ga tushdi (overfitting). E'tibor bering, overfitting qilgan modelda 300 nuqtadan 264 tasi tayanch vektor: har bir nuqta o'zining kichik orolchasini "ushlab turibdi". Tayanch vektorlar ulushining juda katta bo'lishi ko'pincha model haddan sodda (juda kichik `C`) yoki haddan murakkab (juda katta `gamma`) ekanini ko'rsatadi.

`C` va `gamma` bir-biriga bog'liq: katta `gamma` ni kichik `C` qisman jilovlaydi va aksincha. Shuning uchun ular [[GridSearchCV|grid-search]] da juftlik sifatida, logarifmik qadam bilan (0.1, 1, 10, ...) birga qidiriladi. Pipeline dagi qadam nomi `svc`, demak parametrlar `svc__C` va `svc__gamma`.

```python try
from sklearn.datasets import make_moons
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

X, y = make_moons(n_samples=300, noise=0.3, random_state=0)
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=0, stratify=y)
qidiruv = GridSearchCV(
    make_pipeline(StandardScaler(), SVC(kernel="rbf")),
    param_grid={"svc__C": [0.1, 1, 10, 100], "svc__gamma": [0.1, 1, 10]},
    cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=0),
).fit(X_tr, y_tr)
print("CV jadvali (qatorlar C, ustunlar gamma):")
print(qidiruv.cv_results_["mean_test_score"].reshape(4, 3).round(3))
print("Eng yaxshi:", qidiruv.best_params_, "| CV:", round(qidiruv.best_score_, 3))
print("G'olib modelda tayanch vektorlar:", int(qidiruv.best_estimator_[-1].n_support_.sum()), "/", len(X_tr))
print("Yakuniy test aniqligi:", round(qidiruv.score(X_te, y_te), 3))
```

**Kod izohi:**
- `cv_results_` dagi natijalar parametr nomlari alifbo tartibida aylantirilgan panjara bo'yicha keladi: tashqi sikl `svc__C`, ichkisi `svc__gamma`. Shuning uchun `reshape(4, 3)` qatorlarni `C` ga, ustunlarni `gamma` ga moslaydi.
- `best_estimator_[-1]` g'olib pipeline'ning oxirgi qadami, ya'ni o'qitilgan `SVC`. Unda `n_support_` mavjud.
- **Kutilayotgan natija:** jadval qatorlari `[0.844 0.88 0.782]`, `[0.822 0.916 0.902]`, `[0.849 0.916 0.889]`, `[0.893 0.902 0.862]`. Eng yaxshi `{'svc__C': 1, 'svc__gamma': 1}`, CV `0.916`. Tayanch vektorlar `74 / 225`, yakuniy test aniqligi `0.973`.

Jadvalni ustunlar bo'yicha o'qing. Kichik `gamma = 0.1` da `C` oshgan sari natija yaxshilanadi (`0.844 → 0.893`): silliq model qattiqroq moslashishga muhtoj. Katta `gamma = 10` da esa eng yaxshisi `C = 1` (`0.902`), `C = 100` da natija `0.862` ga tushadi: murakkab modelga qo'shimcha erkinlik zarar qiladi. Ya'ni eng yaxshi `C` tanlangan `gamma` ga bog'liq. Bitta parametrni alohida sozlaganda bu bog'liqlik ko'rinmay qolardi.

## SVM boshqa modellar yonida

Endi SVM ni kursda o'rgangan modellar bilan bir xil bo'laklarda solishtiramiz. Buning uchun `digits` datasetini olamiz: 8 × 8 o'lchamli qo'lda yozilgan raqamlar, 64 ta belgi (piksel yorqinligi 0..16) va 10 ta sinf.

```python try
import mlab
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

df = mlab.load("digits")
X, y = df.drop(columns="digit"), df["digit"]
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
modellar = {
    "logistik regressiya": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
    "k-NN (k=5)": make_pipeline(StandardScaler(), KNeighborsClassifier(5)),
    "qarorlar daraxti": DecisionTreeClassifier(random_state=0),
    "SVM rbf + scaler": make_pipeline(StandardScaler(), SVC()),
    "SVM rbf, xom": SVC(),
}
for nom, model in modellar.items():
    s = cross_val_score(model, X, y, cv=cv)
    print(f"{nom:<20} | {s.mean():.3f} ± {s.std():.3f}")
```

**Kod izohi:**
- Barcha modellar bitta `cv` obyektida baholanadi (adolatli solishtirish qoidasi).
- `SVC()` standart sozlamada: `kernel="rbf"`, `C=1`, `gamma="scale"`. Ko'p sinfli masalada SVC sinflarni juft-juft solishtirib (one-vs-one) qaror chiqaradi.
- **Kutilayotgan natija:** logistik regressiya `0.969 ± 0.010`, k-NN `0.977 ± 0.006`, daraxt `0.859 ± 0.020`, SVM masshtablash bilan `0.981 ± 0.007`, SVM xom pikselda `0.987 ± 0.004`.

Ikki kuzatuv. Birinchi: SVM standart sozlamada ham eng yaxshi natijalardan birini berdi, bitta daraxt esa ancha orqada. Ikkinchi: bu datasetda masshtablashsiz SVM biroz yaxshiroq chiqdi. Sababi — barcha belgilar bir xil birlikdagi piksel yorqinligi, katta birlikdagi "begona" ustun yo'q. Aksincha, chekkadagi deyarli doim 0 bo'lgan piksellarning juda kichik tebranishi standartlashdan keyin boshqa piksellar bilan teng og'irlik oladi. Qoida shunday: ustunlar turli birlikda bo'lsa, masshtablash majburiy; hammasi bir birlikda bo'lsa, ikkala variantni CV bilan tekshiring.

**SVM ning kuchli tomonlari:** kichik va o'rta hajmli ma'lumotda yuqori aniqlik, belgilar ko'p bo'lganda ham yaxshi ishlaydi, RBF bilan istalgan shakldagi chegara, bashorat uchun faqat tayanch vektorlar kerak.

**Zaif tomonlari:**

- O'qitish vaqti misollar soni bilan tez o'sadi (taxminan n² dan n³ gacha), yuz minglab qatorda sekinlashadi. Bunday holatda chiziqli modellar yoki daraxt ansambllari tanlanadi.
- `predict_proba` standart holatda yo'q. `SVC(probability=True)` qo'shimcha ichki cross-validation qiladi va o'qitishni sekinlashtiradi. Qaror uchun `decision_function` qiymatining ishorasi va kattaligi ishlatiladi.
- Masshtab, `C` va `gamma` ga sezgir, ularni sozlash shart.
- Daraxtdagidek o'qiladigan qoidalar bermaydi.

O'qitish vaqtini o'lchash kerak bo'lsa, `import time` qilib, `fit` dan oldin va keyin `time.perf_counter()` ni chaqirib, ayirmasini oling. Vaqt kompyuterga bog'liq bo'lgani uchun uni bir xil sharoitda, bir necha marta o'lchab solishtiring.

```quiz
question: 300 000 qatorli jadvalda tasniflash qilish kerak va model har kuni qayta o'qitiladi. RBF yadroli SVC haqida qaysi gap to'g'ri?
options:
  - Eng yaxshi tanlov, chunki u faqat tayanch vektorlarni saqlaydi
  - O'qitish vaqti juda katta bo'lishi mumkin, chiziqli model yoki daraxt ansambli bilan solishtirish kerak
  - Bu hajmda SVC avtomatik ravishda chiziqli yadroga o'tadi
  - Masshtablash qilinsa, o'qitish vaqti qatorlar soniga bog'liq bo'lmay qoladi
answer: B
explain: SVC ning o'qitish vaqti taxminan n² dan n³ gacha o'sadi. Tayanch vektorlar bashoratni yengillashtiradi, o'qitishni emas. Masshtablash yaqinlashishni tezlashtiradi, lekin n ga bog'liqlikni yo'qotmaydi.
```

## Amaliy topshiriqqa ko'prik: A08

A08 da sizga dataset va `C` qiymati beriladi. Har bir qism shu mavzuning qadamlariga tayanadi:

1. **Chiziqli SVM** — "Eng keng ko'cha", "Yumshoq margin va C parametri" va "Masshtablash SVM uchun majburiy" qadamlari. Scaler faqat o'qitish qismida o'qitiladi, model masshtablangan belgilarda ishlaydi.
2. **RBF yadro va tayanch vektorlar** — "Yadro g'oyasi" va "RBF" qadamlari. Tayanch vektorlar sonini "Tayanch vektorlar va n_support_" qadamidagidek olasiz: `n_support_` har bir sinf uchun alohida son beradi, sizga jami kerak.
3. **Taqqoslash** — ikki aniqlikdan kattasini tanlash. Teng holat qoidasini shartdan o'qing.

Challenge qismida `C` ni bir necha qiymatda sinab, RBF modeli uchun tayanch vektorlar sonini lug'atga yozasiz. "Yumshoq margin" qadamidagi `ξ` va `C` muvozanatini eslang va natijani shu bilan izohlang. Mustaqil ishda uch yadroni solishtirasiz: "Yadro g'oyasi" qadamidagi `poly` yadrosi, "RBF" qadamidagi qaror hududlarini chizish usuli va oldingi qadamdagi vaqt o'lchash eslatmasi yordam beradi.

Boshlashdan oldin o'zingizni tekshiring:

- Nega SVM ga masshtablangan belgilar beriladi, oldingi mavzudagi daraxtga esa xom belgilar berilgan edi?
- Uch sinfli datasetda `n_support_` nechta sondan iborat bo'ladi va jami sonni qanday olasiz?
- `C` oshganda ko'cha kengligi va tayanch vektorlar soni qaysi tomonga o'zgarishini kutasiz?

## Xulosa va o'z-o'zini tekshirish

**Asosiy fikrlar:**

- SVM sinflar orasidagi eng keng ko'chani izlaydi. Ko'cha kengligi `2 / ‖w‖`, chegara `f(x) = 0`, ko'cha chetlari `f(x) = ±1`.
- Chegara faqat tayanch vektorlarga bog'liq. `support_` ularning qatorlari, `support_vectors_` koordinatalari, `n_support_` har bir sinfdagi soni.
- Yumshoq marginda har nuqta jarimasi `ξ = max(0, 1 − y · f(x))`. Katta `C` — tor ko'cha va kam tayanch vektor, kichik `C` — keng ko'cha va kuchli regulyarizatsiya.
- Yadro hiylasi nuqtalarni yuqori o'lchovli fazoga bevosita ko'chirmasdan egri chegara chizish imkonini beradi. RBF da `gamma` ta'sir radiusini belgilaydi: katta `gamma` overfittingga olib boradi.
- SVM oldidan masshtablash shart (ustunlar turli birlikda bo'lsa). `C` va `gamma` pipeline ichida GridSearchCV bilan birga tanlanadi.

**O'zingizni tekshiring:**

1. `w = (3, 4)` bo'lgan chiziqli SVM da ko'cha kengligi nechaga teng? `‖w‖` ikki barobar oshsa-chi?
2. RBF modelida o'qitish misollarining 90 foizi tayanch vektor bo'lib chiqdi. Qanday ikki sabab bo'lishi mumkin va har birini qanday tekshirasiz?
3. Nega halqalar masalasida `poly` yadrosi `degree=3` bilan yomon, `degree=2` bilan esa ideal ishladi?

**Keyingi mavzu:** k-means va DBSCAN. Endi javob ustuni bo'lmagan ma'lumotda o'xshash obyektlarni guruhlaymiz, masofa va masshtablash esa yana markaziy rolda bo'ladi.

**Manbalar:**

- G. James va boshq. *An Introduction to Statistical Learning*, 2-nashr, Springer, 2021 — 9-bob ("Support Vector Machines").
- T. Hastie, R. Tibshirani, J. Friedman. *The Elements of Statistical Learning*, 2-nashr, Springer, 2009 — 12-bob.
- C. Cortes, V. Vapnik. "Support-Vector Networks", *Machine Learning*, 20(3), 1995, 273–297.
- scikit-learn hujjati: "Support Vector Machines" (1.4-bo'lim) va "RBF SVM parameters" misoli.

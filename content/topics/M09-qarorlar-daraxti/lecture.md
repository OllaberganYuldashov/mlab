# Qarorlar daraxti

## Bu mavzuda nimani o'rganamiz

Bank kredit bo'yicha qaror qabul qilganda xodim odatda savollar zanjiridan o'tadi: "Oylik daromad 5 mln so'mdan yuqorimi? Ha. Boshqa qarzi bormi? Yo'q. Unda kredit beriladi." Qarorlar daraxti ham xuddi shunday ishlaydi, faqat savollarni va ularning tartibini ma'lumotdan o'zi topadi. Natijada mutaxassis o'qib tushuna oladigan qoidalar to'plami hosil bo'ladi. Shu sababli daraxt tibbiyot, bank va sanoatda eng ko'p ishlatiladigan modellardan biri.

Mavzu oxirida siz quyidagilarni bajara olasiz:

1. Daraxt tuzilishini (ildiz, ichki tugun, barg, chuqurlik) **tushuntirasiz** va `export_text` chiqargan qoidalar bo'yicha bashoratni qo'lda **kuzatasiz**.
2. Tugunning Gini nopokligi va entropiyasini, bo'linishning vaznli nopokligi va yutug'ini **hisoblaysiz**.
3. Daraxtga belgilarni masshtablash nega kerak emasligini, k-NN ga esa nega kerakligini **asoslaysiz**.
4. `max_depth`, `get_depth()` va cross-validation natijalariga qarab daraxtdagi overfittingni **aniqlaysiz** va chuqurlikni **tanlaysiz**.
5. Bitta daraxtning beqarorligini va Random Forest bu muammoni qanday yumshatishini **izohlaysiz**.

**Oldingi bilim:** 5-mavzu (overfitting, giperparametr), k-NN mavzusi (masofa va masshtablash), cross-validation mavzusi (`cross_val_score`, `GridSearchCV`).

**Shu mavzuga bog'langan amaliy topshiriq:** A07 "k-NN va qarorlar daraxti".

## Savollar zanjiri: daraxt tuzilishi

[[Qarorlar daraxti|decision-tree]] (decision tree) ma'lumotni ketma-ket "ha/yo'q" savollari bilan kichik guruhlarga bo'ladi. Har bir savol bitta belgi va bitta chegara haqida: "`petal_width` ≤ 0.80 mi?". Atamalar:

- **Ildiz** (root) — birinchi savol, unga barcha o'qitish misollari kiradi.
- **Ichki tugun** (internal node) — oraliq savol.
- **Barg** (leaf) — savol yo'q, faqat javob. Bargga tushgan misollarning ko'pchilik sinfi bashorat bo'ladi.
- **Chuqurlik** (depth) — ildizdan eng uzoq barggacha bo'lgan savollar soni.

`iris` uchun chuqurligi 2 dan oshmaydigan daraxt quramiz. Ishga tushirishdan oldin taxmin qiling: chuqurligi 2 bo'lgan daraxtda nechta barg bo'lishi mumkin?

```python try
import mlab
import pandas as pd
from sklearn.tree import DecisionTreeClassifier, export_text

iris = mlab.load("iris")
X, y = iris.drop(columns="species"), iris["species"]
daraxt = DecisionTreeClassifier(max_depth=2, random_state=0).fit(X, y)
print(export_text(daraxt, feature_names=list(X.columns)))
print("Chuqurlik:", daraxt.get_depth(), "| barglar soni:", daraxt.get_n_leaves())
print("O'qitish aniqligi:", round(daraxt.score(X, y), 3))

yangi = pd.DataFrame([[6.0, 2.9, 4.5, 1.5]], columns=X.columns)
print("Yangi gul:", daraxt.predict(yangi)[0], "| ehtimollar:", daraxt.predict_proba(yangi).round(3))
```

**Kod izohi:**
- `DecisionTreeClassifier(max_depth=2, random_state=0)` chuqurlikni 2 bilan cheklaydi. `random_state` teng kuchli bo'linishlar orasidan tanlovni takrorlanadigan qiladi (keyingi qadamlarda ko'ramiz).
- `export_text` daraxtni "agar ... bo'lsa" qoidalari ko'rinishida chiqaradi. `|---` belgilari soni tugun chuqurligini ko'rsatadi.
- `get_depth()` daraxtning **haqiqiy** chuqurligini, `get_n_leaves()` barglar sonini qaytaradi.
- `predict_proba` bargdagi sinflar ulushini beradi.
- **Kutilayotgan natija:** ildizda `petal_width <= 0.80` (chap barg `setosa`), o'ngda `petal_width <= 1.75` (`versicolor` va `virginica`). Chuqurlik `2`, barglar `3`, o'qitish aniqligi `0.96`. Yangi gul `versicolor`, ehtimollar `[0. 0.907 0.093]`.

Bashoratni qo'lda kuzating. Yangi gulda `petal_width = 1.5`. 1.5 ≤ 0.80 emas, o'ngga o'tamiz. 1.5 ≤ 1.75, chapga o'tamiz va `versicolor` bargiga tushamiz. Qolgan uchta belgi umuman ishlatilmadi.

Nega 4 emas, 3 ta barg? Chap guruhdagi 50 ta gulning hammasi `setosa`, uni bo'lishdan foyda yo'q, shuning uchun daraxt u yerda to'xtadi. Demak, `max_depth` faqat **yuqori chegara**: daraxt undan sayozroq ham bo'lishi mumkin. Haqiqiy chuqurlikni `get_depth()` aytadi.

```quiz
question: DecisionTreeClassifier(max_depth=10) o'qitildi, lekin get_depth() 5 ni qaytardi. Buning sababi nima?
options:
  - get_depth() faqat chap tarmoqning chuqurligini sanaydi
  - 5-qavatda barcha barglar sof bo'lib qoldi va daraxtga bo'linish uchun sabab qolmadi
  - max_depth 2 ga bo'linib, yarmi ishlatiladi
  - Daraxt o'qitish oxirigacha yetmadi va to'xtab qoldi
answer: B
explain: max_depth faqat ruxsat etilgan eng katta chuqurlik. Barglar sof bo'lsa yoki boshqa cheklov ishlasa, daraxt ertaroq to'xtaydi. get_depth() ildizdan eng uzoq barggacha bo'lgan haqiqiy masofani beradi, ikkala tarmoqni ham hisobga oladi.
```

## Tugun qanchalik aralash: Gini va entropiya

Yaxshi savol guruhni "sof" (bir sinfli) qismlarga ajratadi. Buni o'lchash uchun tugunning **nopokligi** (impurity) hisoblanadi. `pᵢ` — tugundagi `i`-sinf ulushi.

- [[Gini nopokligi|gini-impurity]]: `G = 1 − Σ pᵢ²`. Tasodifan olingan misolga tugundagi ulushlar bo'yicha tasodifiy yorliq berilsa, xato bo'lish ehtimoli.
- [[Entropiya|entropy]]: `H = Σ pᵢ · log₂(1/pᵢ)`. Axborot nazariyasidan kelgan o'lchov, bitlarda.

Ikkalasi ham sof tugunda 0 ga teng va sinflar teng aralashganda eng katta bo'ladi.

**Qo'lda hisoblaymiz.** Tugunda 10 ta mijoz: 6 tasi kreditni qaytargan, 4 tasi qaytarmagan. Ulushlar 0.6 va 0.4.

- Gini: `1 − (0.6² + 0.4²) = 1 − (0.36 + 0.16) = 0.48`.
- Entropiya: `0.6 · log₂(1/0.6) + 0.4 · log₂(1/0.4) = 0.6 · 0.737 + 0.4 · 1.322 = 0.442 + 0.529 = 0.971`.

Ikki sinf uchun Gini ko'pi bilan 0.5, entropiya ko'pi bilan 1. Uch sinf teng aralashsa, Gini `1 − 3 · (1/3)² = 0.667`, entropiya `log₂3 = 1.585`.

Endi shu hisobni kodga o'tkazamiz va oldingi qadamdagi daraxtning `versicolor` bargi bilan solishtiramiz. U yerda 49 ta `versicolor` va 5 ta `virginica` bor edi.

```python try
import numpy as np

def gini(soni):
    p = np.array(soni) / sum(soni)
    return 1 - np.sum(p ** 2)

def entropiya(soni):
    p = np.array(soni) / sum(soni)
    p = p[p > 0]
    return np.sum(p * np.log2(1 / p))

for soni in ([6, 4], [10, 0], [5, 5], [0, 49, 5], [50, 50, 50]):
    print(f"{str(soni):<14} | Gini: {gini(soni):.3f} | entropiya: {entropiya(soni):.3f}")
```

**Kod izohi:**
- `soni` — tugundagi har bir sinf misollari soni. `p` — ulushlar.
- `p = p[p > 0]` nol ulushlarni olib tashlaydi, chunki `log₂(1/0)` aniqlanmagan, nol ulushning hissasi esa baribir nol.
- **Kutilayotgan natija:** `[6, 4]` uchun `0.480` va `0.971`, `[10, 0]` uchun `0.000` va `0.000`, `[5, 5]` uchun `0.500` va `1.000`, `[0, 49, 5]` uchun `0.168` va `0.445`, `[50, 50, 50]` uchun `0.667` va `1.585`.

`[0, 49, 5]` bargining Gini qiymati `0.168` deyarli sof tugunni bildiradi. Bargdagi `predict_proba` natijasi `0.907` ham shu yerdan: 49 / 54 = 0.907.

scikit-learn da standart mezon Gini (`criterion="gini"`), entropiyani `criterion="entropy"` bilan tanlash mumkin. Amalda ular deyarli har doim bir xil yoki juda yaqin daraxt beradi, Gini esa logarifmsiz bo'lgani uchun biroz tezroq.

```quiz
question: Tugunda 8 ta A va 2 ta B sinf misoli bor. Gini nopokligi nechaga teng?
options:
  - "0.20"
  - "0.68"
  - "0.32"
  - "0.48"
answer: C
explain: Ulushlar 0.8 va 0.2. G = 1 − (0.64 + 0.04) = 0.32. 0.68 — kvadratlar yig'indisi, undan 1 ayirilmagan. 0.20 — kichik sinf ulushi. 0.48 — 6 va 4 bo'lgan tugunning Gini qiymati.
```

## Eng yaxshi bo'linishni tanlash

Daraxt har bir tugunda **barcha belgilar** va **barcha mumkin bo'lgan chegaralarni** sinab chiqadi. Har bir bo'linish uchun ikki bola tugun nopokligining misollar soni bo'yicha **vaznli o'rtachasi** hisoblanadi:

`G_bo'linish = (n_chap / n) · G_chap + (n_o'ng / n) · G_o'ng`

Ota tugun nopokligidan shu son ayirilsa, bo'linishning **yutug'i** chiqadi. Daraxt yutug'i eng katta bo'linishni tanlaydi. Entropiya ishlatilganda bu yutuq **axborot yutug'i** (information gain) deyiladi.

**Qo'lda hisoblaymiz.** `iris` ning ildizida 50 / 50 / 50 gul bor, Gini `0.667`. Bo'linish `petal_width ≤ 0.80`:

- chapda 50 ta `setosa`, Gini `0`;
- o'ngda 50 `versicolor` va 50 `virginica`, Gini `0.5`;
- vaznli Gini: `(50/150) · 0 + (100/150) · 0.5 = 0.333`;
- yutuq: `0.667 − 0.333 = 0.333`.

`petal_length ≤ 2.45` ham `setosa` ni aynan shunday ajratadi, ya'ni yutug'i bir xil. Teng kuchli bo'linishlar orasidan daraxt tasodifiy tanlaydi, shuning uchun `random_state` berilmasa ildiz savoli ishga tushirishdan ishga tushirishga o'zgarishi mumkin.

Endi daraxt ichida nima bo'lishini o'zimiz takrorlaymiz: `setosa` siz qolgan 100 ta gul uchun `petal_width` bo'yicha barcha chegaralarni sinaymiz. Taxmin qiling: qaysi chegara g'olib bo'ladi?

```python try
import mlab
import numpy as np

def gini(y):
    _, soni = np.unique(y, return_counts=True)
    p = soni / soni.sum()
    return 1 - np.sum(p ** 2)

iris = mlab.load("iris")
qism = iris[iris["species"] != "setosa"]
x, y = qism["petal_width"].to_numpy(), qism["species"].to_numpy()
qiymatlar = np.unique(x)
natija = []
for chegara in (qiymatlar[:-1] + qiymatlar[1:]) / 2:
    chap, ong = y[x <= chegara], y[x > chegara]
    vaznli = (len(chap) * gini(chap) + len(ong) * gini(ong)) / len(y)
    natija.append((vaznli, chegara))
print("Tugun Gini:", round(gini(y), 3))
for vaznli, chegara in sorted(natija)[:3]:
    print(f"petal_width <= {chegara:.2f} | vaznli Gini: {vaznli:.3f} | yutuq: {gini(y) - vaznli:.3f}")
print("Sinab ko'rilgan chegaralar:", len(natija))
```

**Kod izohi:**
- `np.unique(x)` belgining takrorlanmas qiymatlarini o'sish tartibida beradi. Chegaralar qo'shni qiymatlarning o'rtasi olinadi: 1.7 va 1.8 orasida 1.75.
- Har chegara uchun misollar ikki guruhga bo'linadi va vaznli Gini hisoblanadi. `sorted(natija)[:3]` eng kichik vaznli Gini bergan uchta chegarani oladi.
- **Kutilayotgan natija:** tugun Gini `0.5`. Eng yaxshi chegara `1.75` (vaznli Gini `0.110`, yutuq `0.390`), keyin `1.65` (`0.112`) va `1.55` (`0.147`). Jami `15` ta chegara sinaldi.

Bu aynan birinchi qadamdagi daraxt tanlagan `petal_width <= 1.75` savoli. Qo'lda tekshirsak: chap bola `[0, 49, 5]` (Gini `0.168`, 54 ta misol), o'ng bola `[0, 1, 45]` (Gini `0.043`, 46 ta misol), vaznli Gini `(54 · 0.168 + 46 · 0.043) / 100 = 0.110`.

Shuni ham sezing: chegara faqat qiymatlar **tartibiga** bog'liq. Belgini istalgan o'suvchi funksiya bilan o'zgartirsangiz (masalan, 1000 ga ko'paytirsangiz), xuddi shu misollar chap va o'ngga tushadi. Bu keyingi qadamning kaliti.

```quiz
question: Ota tugunda 100 ta misol bor. A bo'linish 40 va 60 misolli bolalar beradi, ularning Gini qiymati 0 va 0.5. B bo'linish 50 va 50 misolli bolalar beradi, ikkalasining Gini qiymati 0.28. Daraxt qaysi bo'linishni tanlaydi?
options:
  - A, chunki bolalardan biri butunlay sof
  - A, chunki bolalar Gini qiymatlarining o'rtachasi 0.25, bu B nikidan kichik
  - B, chunki uning vaznli Gini qiymati 0.28, A niki esa 0.30
  - B, chunki bolalar o'lchami teng bo'lgan bo'linish doim afzal
answer: C
explain: A uchun vaznli Gini 0.4 · 0 + 0.6 · 0.5 = 0.30, B uchun 0.5 · 0.28 + 0.5 · 0.28 = 0.28. Kichigi B. Ikkinchi variantdagi 0.25 misollar sonini hisobga olmagan oddiy o'rtacha. Bitta bola sofligi yoki o'lchamlar tengligi o'z-o'zidan sabab emas.
```

## Masshtablash: k-NN ga kerak, daraxtga yo'q

k-NN mavzusida ko'rganmiz: k-NN masofaga tayanadi va katta birlikdagi belgi masofani to'liq egallab oladi, shuning uchun belgilar masshtablanadi. Daraxt esa masofani hisoblamaydi. U bitta belgini bitta chegara bilan solishtiradi va avvalgi qadamda ko'rganimizdek faqat qiymatlar tartibiga qaraydi. `StandardScaler` har bir ustunni `(x − o'rtacha) / standart og'ish` ga almashtiradi, bu o'suvchi funksiya, tartib saqlanadi. Demak, daraxt xuddi o'sha misollarni xuddi o'sha guruhlarga ajratadi, faqat chegaralar yangi birlikda yoziladi.

Sun'iy masalada tekshiramiz. 4 ta belgidan birinchi uchtasi foydali, to'rtinchisi shovqin va u 1000 ga ko'paytirilgan (masalan, so'mda yozilgan foydasiz ustun). Ishga tushirishdan oldin taxmin qiling: qaysi model masshtablashdan ko'proq yutadi?

```python try
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

X, y = make_classification(n_samples=400, n_features=4, n_informative=3, n_redundant=0,
                           shuffle=False, random_state=1)
X[:, 3] = X[:, 3] * 1000
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=0, stratify=y)
scaler = StandardScaler().fit(X_tr)
X_tr_s, X_te_s = scaler.transform(X_tr), scaler.transform(X_te)

for nom, (A, B) in {"xom": (X_tr, X_te), "masshtablangan": (X_tr_s, X_te_s)}.items():
    daraxt = DecisionTreeClassifier(max_depth=4, random_state=0).fit(A, y_tr)
    knn = KNeighborsClassifier(n_neighbors=5).fit(A, y_tr)
    print(f"{nom:<15} | daraxt: {daraxt.score(B, y_te):.3f} (chuqurlik {daraxt.get_depth()}) | k-NN: {knn.score(B, y_te):.3f}")
```

**Kod izohi:**
- `shuffle=False` foydali belgilarni birinchi ustunlarga qo'yadi, shuning uchun 4-ustun (indeks 3) aniq shovqin.
- `scaler` faqat o'qitish qismida o'qitiladi va ikkala qismga qo'llanadi (2- va 5-mavzulardagi qoida).
- Ikkala model ham bir xil sozlama bilan avval xom, keyin masshtablangan belgilarda o'qitiladi.
- **Kutilayotgan natija:** daraxt ikkala holatda ham `0.925`, chuqurligi `4`. k-NN xom belgilarda `0.492`, masshtablanganda `0.950`.

k-NN ning `0.492` natijasi tanga tashlashdan yaxshi emas: masofani deyarli faqat 1000 barobar cho'zilgan shovqin ustuni belgilagan. Masshtablashdan keyin u daraxtdan ham yaxshi ishladi. Daraxtning natijasi esa umuman o'zgarmadi.

Amaliy xulosa: k-NN, SVM va logistik regressiya kabi masofa yoki og'irliklarga tayanadigan modellar oldidan masshtablash shart. Daraxtga u zarar ham, foyda ham bermaydi, shuning uchun daraxtni xom belgilarda o'qitish odatiy holat. Xom belgilarda qoidalar ham tushunarliroq: "`proline` ≤ 755" ni "`proline` ≤ 0.12" dan ko'ra mutaxassis tezroq tushunadi.

```quiz
question: Daraxt xom belgilarda 0.925 aniqlik berdi. Xuddi shu daraxt StandardScaler dan keyin (scaler faqat o'qitish qismida o'qitilgan) qanday natija beradi?
options:
  - Taxminan 0.95, chunki masshtablash har qanday modelni yaxshilaydi
  - Taxminan 0.49, chunki chegaralar endi noto'g'ri birlikda
  - Oldindan aytib bo'lmaydi, daraxt boshqa belgilarni tanlaydi
  - Aynan 0.925, chunki masshtablash qiymatlar tartibini o'zgartirmaydi
answer: D
explain: StandardScaler har ustunni o'suvchi chiziqli funksiya bilan o'zgartiradi. Har bir chegara savoli xuddi o'sha misollarni ajratadi, faqat chegara soni boshqacha yoziladi. 0.49 — xom belgilardagi k-NN natijasi.
```

## Chuqurlik va overfitting

Cheklanmagan daraxt barglar sof bo'lguncha o'sadi. Bu o'qitish aniqligini 1.0 ga yetkazadi, lekin oxirgi bo'linishlar ko'pincha bitta-ikkita shovqinli misolni ajratish uchun qilingan bo'ladi. Bu [[overfitting]] ning klassik ko'rinishi. Daraxtni ikki asosiy giperparametr jilovlaydi:

- `max_depth` — chuqurlikning yuqori chegarasi;
- `min_samples_leaf` — bargda bo'lishi kerak bo'lgan eng kam misollar soni. Masalan, 20 bo'lsa, daraxt 20 tadan kam misolli barg yaratmaydi.

Ikki yarim oy shaklidagi, kuchli shovqinli sun'iy ma'lumotda turli chuqurliklarni sinaymiz. O'qitish aniqligi va 5-fold cross-validation natijasini yonma-yon qo'yamiz. Taxmin qiling: CV qaysi chuqurlikda eng yuqori bo'ladi?

```python try
from sklearn.datasets import make_moons
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.tree import DecisionTreeClassifier

X, y = make_moons(n_samples=400, noise=0.35, random_state=0)
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
for depth in (1, 2, 4, 6, 8, None):
    m = DecisionTreeClassifier(max_depth=depth, random_state=0).fit(X, y)
    s = cross_val_score(m, X, y, cv=cv)
    print(f"max_depth = {str(depth):<4} | get_depth: {m.get_depth():>2} | barglar: {m.get_n_leaves():>2} | "
          f"o'qitish: {m.score(X, y):.3f} | CV: {s.mean():.3f} ± {s.std():.3f}")
```

**Kod izohi:**
- `make_moons(..., noise=0.35)` ikki yoy shaklidagi sinflarni hosil qiladi, `noise` ularni bir-biriga aralashtiradi.
- `m.score(X, y)` o'qitish aniqligi. `cross_val_score` esa har bo'lakda modelni qaytadan o'qitib, yangi misollardagi aniqlikni beradi.
- `get_depth()` va `get_n_leaves()` daraxt qanchalik murakkab bo'lib qolganini ko'rsatadi.
- **Kutilayotgan natija:** o'qitish aniqligi `0.805 → 0.887 → 0.890 → 0.915 → 0.955 → 1.000` bo'lib doim o'sadi. CV esa `0.805`, `0.885`, `0.882`, `0.853`, `0.840`, `0.842`. Cheklanmagan daraxtning haqiqiy chuqurligi `13`, barglari `63`.

Natijani 5-mavzudagi tashxis qoidasi bilan o'qing:

1. Chuqurlik 1 — o'qitish va CV ikkalasi `0.805`, ikkalasi past. Bu underfitting: bitta savol yoyni ajrata olmaydi.
2. Chuqurlik 2–4 — CV eng yuqori (`0.882–0.885`), o'qitish bilan farq juda kichik. Muvozanat shu yerda.
3. Chuqurlik 6 dan boshlab o'qitish aniqligi o'sishda davom etadi, CV esa `0.840` atrofiga tushadi. Bu overfitting: 63 ta bargning ko'pi shovqinni yodlagan.

Bu natija har doim shunday "o'rtacha chuqurlik yaxshi" degani emas. Masalan, `breast_cancer` da chuqurlik 3 dan cheklanmagangacha CV deyarli o'zgarmaydi (`cv=5` bilan `0.916–0.917`): u yerda chuqur daraxt ham yangi misollarda yomonlashmaydi, lekin yaxshilanmaydi ham. Shuning uchun chuqurlik "yaxshi son"ni yodlab emas, har gal CV bilan tanlanadi. Teng natijalarda sayozroq daraxt afzal: u tushunarliroq va ma'lumot o'zgarganda barqarorroq.

Quyidagi vidjetda chuqurlikni 1 dan 6 gacha surib ko'ring. Daraxt tekislikni o'qlarga parallel to'rtburchaklarga bo'ladi. Chuqurlik oshgan sari yakka nuqtalar atrofida mayda to'rtburchaklar paydo bo'lishiga va o'qitish aniqligi qanday o'sishiga e'tibor bering.

```visual
widget: tree-depth
title: Daraxt chuqurligi va qaror hududlari
seed: 5
max_depth: 6
```

```quiz
question: Daraxt natijalari quyidagicha. max_depth=3 da o'qitish 0.93 va CV 0.91, max_depth=None da o'qitish 1.00 va CV 0.86. Eng to'g'ri xulosa qaysi?
options:
  - Cheklanmagan daraxt overfitting qilgan, chuqurlikni cheklash kerak
  - Cheklanmagan daraxt yaxshiroq, chunki o'qitish aniqligi 1.00
  - Ikkala daraxt ham underfitting holatida
  - Farq tasodifiy, chunki CV har doim o'qitishdan past chiqadi
answer: A
explain: O'qitish aniqligi oshgan, yangi misollardagi baho esa tushgan. Bu overfitting belgisi. O'qitish aniqligi 1.00 modelni tanlash uchun dalil emas. CV odatda o'qitishdan biroz past bo'ladi, lekin bu yerda farq chuqurlik bilan kattalashgan.
```

## Chuqurlikni cross-validation bilan tanlash

Oldingi mavzuda o'rgangan [[GridSearchCV|grid-search]] daraxt uchun ham ishlaydi. Daraxtga masshtablash kerak emas, shuning uchun pipeline shart emas va parametr nomlari to'g'ridan-to'g'ri yoziladi: `max_depth`, `min_samples_leaf`. Tartib avvalgidek: test to'plami qulflanadi, qidiruv faqat o'qitish qismida ishlaydi.

```python try
from sklearn.datasets import make_moons
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.tree import DecisionTreeClassifier

X, y = make_moons(n_samples=400, noise=0.35, random_state=0)
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=0, stratify=y)
qidiruv = GridSearchCV(
    DecisionTreeClassifier(random_state=0),
    param_grid={"max_depth": [2, 3, 4, 6, 8, None], "min_samples_leaf": [1, 10, 20]},
    cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=0),
).fit(X_tr, y_tr)
natija = qidiruv.cv_results_
for p, s in zip(natija["params"], natija["mean_test_score"]):
    if p["max_depth"] is None:
        print(f"max_depth = None, min_samples_leaf = {p['min_samples_leaf']:<2} | CV: {s:.3f}")
eng = qidiruv.best_estimator_
print("Eng yaxshi:", qidiruv.best_params_, "| CV:", round(qidiruv.best_score_, 3))
print("G'olib daraxt chuqurligi:", eng.get_depth(), "| barglar:", eng.get_n_leaves())
print("Yakuniy test aniqligi:", round(qidiruv.score(X_te, y_te), 3))
```

**Kod izohi:**
- Panjarada `6 × 3 = 18` ta juftlik bor, har biri 5 bo'lakda baholanadi.
- `cv_results_["params"]` va `["mean_test_score"]` har bir juftlik va uning o'rtacha CV bahosi. Kod faqat chuqurligi cheklanmagan qatorlarni chiqaradi.
- `best_estimator_` butun o'qitish qismida qayta o'qitilgan g'olib daraxt, unda ham `get_depth()` ishlaydi.
- **Kutilayotgan natija:** cheklanmagan chuqurlikda `min_samples_leaf` 1, 10, 20 uchun CV `0.833`, `0.840`, `0.843`. Eng yaxshi `{'max_depth': 2, 'min_samples_leaf': 1}`, CV `0.873`. G'olib daraxt chuqurligi `2`, barglari `4`, yakuniy test aniqligi `0.9`.

Ikki kuzatuv. Birinchi: `max_depth` cheklanmagan bo'lsa ham `min_samples_leaf` mayda barglarni taqiqlab overfittingni biroz kamaytirdi (`0.833 → 0.843`). Ikkinchi: chuqurlik 2 va 3 bir xil CV (`0.873`) berdi. Teng natijalarda GridSearchCV panjaradagi birinchi qiymatni tanlaydi, bu yerda u sayozroq daraxt bo'lib chiqdi.

## Belgilar muhimligi va bitta daraxtning beqarorligi

O'qitilgan daraxt har bir belgi barcha bo'linishlarda nopoklikni jami qancha kamaytirganini `feature_importances_` atributida saqlaydi. Qiymatlar 0 va 1 orasida, yig'indisi 1 ga teng. Bu qaysi belgilar qarorga ko'proq ta'sir qilishini tezda ko'rish uchun qulay.

Lekin bitta daraxtning jiddiy kamchiligi bor: u **beqaror**, ya'ni yuqori [[variance]] ga ega. Ma'lumot ozgina o'zgarsa, ildizdagi savol boshqasiga almashishi va u bilan birga butun daraxt o'zgarishi mumkin. `breast_cancer` dan 6 marta tasodifiy 80 foiz qatorni olib, har gal bir xil sozlamadagi daraxt o'qitamiz. Taxmin qiling: ildiz savoli necha marta o'zgaradi?

```python try
import mlab
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

bc = mlab.load("breast_cancer")
X, y = bc.drop(columns="diagnosis"), bc["diagnosis"]
for seed in range(6):
    X_qism, _, y_qism, _ = train_test_split(X, y, train_size=0.8, random_state=seed, stratify=y)
    m = DecisionTreeClassifier(max_depth=3, random_state=0).fit(X_qism, y_qism)
    ildiz = X.columns[m.tree_.feature[0]]
    eng_muhim = X.columns[m.feature_importances_.argmax()]
    print(f"{seed}-tanlov | ildiz: {ildiz:<20} <= {m.tree_.threshold[0]:7.2f} | eng muhim: {eng_muhim} ({m.feature_importances_.max():.2f})")
```

**Kod izohi:**
- `train_test_split(..., train_size=0.8)` bu yerda faqat qatorlarning tasodifiy 80 foizini olish uchun ishlatilgan, qolgan qism kerak emas.
- `m.tree_.feature[0]` ildiz tugunidagi belgi raqami, `m.tree_.threshold[0]` uning chegarasi.
- `feature_importances_.argmax()` eng katta muhimlikka ega belgining raqami.
- **Kutilayotgan natija:** ildizda to'rt xil belgi uchraydi: `mean_concave_points` (≤ 0.05, ikki marta), `worst_perimeter` (≤ 105.95 va ≤ 110.50), `worst_radius` (≤ 16.80) va `worst_concave_points` (≤ 0.14). Har gal eng muhim belgi ildizdagi belgi bo'lib chiqadi, muhimligi `0.76–0.80`.

Bu natijadan ikki saboq chiqadi. Birinchidan, bitta daraxtning `feature_importances_` ga qarab "kasallikni aynan shu belgi belgilaydi" deyish xavfli: bu belgilar o'zaro kuchli bog'liq va daraxt ulardan birini deyarli tasodifan tanlaydi. Ikkinchidan, beqarorlik — yuqori variance belgisi.

[[Random Forest|random-forest]] shu muammoni hal qilish uchun yaratilgan [[ansambl|ensemble]]. U yuzlab daraxtni har biri ma'lumotning tasodifiy qayta tanlangan nusxasida ([[bagging]]) va har bir tugunda belgilarning tasodifiy qismida o'qitadi, so'ng ovoz berish bilan qaror chiqaradi. Alohida daraxtlarning tasodifiy xatolari bir-birini qisman yo'qqa chiqaradi.

```python try
import mlab
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.tree import DecisionTreeClassifier

bc = mlab.load("breast_cancer")
X, y = bc.drop(columns="diagnosis"), bc["diagnosis"]
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
for nom, model in [("Bitta daraxt", DecisionTreeClassifier(max_depth=3, random_state=0)),
                   ("Random Forest", RandomForestClassifier(n_estimators=100, random_state=0))]:
    s = cross_val_score(model, X, y, cv=cv)
    print(f"{nom:<13} | {s.round(3)} | {s.mean():.3f} ± {s.std():.3f}")
```

**Kod izohi:**
- `RandomForestClassifier(n_estimators=100)` 100 ta daraxtdan iborat o'rmon quradi. Ikkala model bir xil `cv` obyektida baholanadi (oldingi mavzudagi adolatli solishtirish qoidasi).
- **Kutilayotgan natija:** bitta daraxt `[0.895 0.956 0.93 0.921 0.956]`, `0.932 ± 0.023`. Random Forest `[0.939 0.965 0.974 0.965 0.982]`, `0.965 ± 0.015`. O'rmon beshta bo'lakning beshtasida ham yuqori.

Qachon nimani tanlash kerak? Qoidalarni odamga ko'rsatish kerak bo'lsa (tibbiy sxema, kredit siyosati), sayoz bitta daraxt. Jadval ma'lumotida eng yuqori aniqlik kerak bo'lsa, Random Forest yoki [[gradient boosting|gradient-boosting]]. O'rmon tushunarlilikning bir qismini yo'qotadi: 100 ta daraxtni bitta qoidalar ro'yxati sifatida o'qib bo'lmaydi.

```quiz
question: Random Forest nega bitta daraxtga qaraganda barqarorroq natija beradi?
options:
  - Har bir daraxt bitta savoldan iborat bo'lgani uchun overfitting qila olmaydi
  - O'rmondagi daraxtlar masshtablangan belgilarda o'qitiladi
  - Daraxtlar turli tasodifiy nusxa va belgilarda o'qitilib, ovozlari birlashtiriladi
  - O'rmon CV bo'yicha eng yaxshi bitta daraxtni tanlab, qolgan daraxtlarni bashoratda ishlatmaydi
answer: C
explain: Bagging va tasodifiy belgilar daraxtlarni bir-biridan farqli qiladi, ovoz berish esa ularning tasodifiy xatolarini o'rtachalaydi. Bu variance ni kamaytiradi. O'rmondagi daraxtlar odatda chuqur bo'ladi va masshtablash ularga ham ta'sir qilmaydi.
```

## Amaliy topshiriqqa ko'prik: A07

A07 da sizga dataset, `k` va `max_depth` beriladi. Topshiriq k-NN va daraxtni bitta bo'linishda solishtiradi:

1. **k-NN** — k-NN mavzusi va shu mavzudagi "Masshtablash: k-NN ga kerak, daraxtga yo'q" qadami. Scaler faqat o'qitish qismida o'qitiladi, k-NN masshtablangan belgilarda ishlaydi.
2. **Qarorlar daraxti** — "Savollar zanjiri" (`get_depth()`), "Masshtablash" va "Chuqurlik va overfitting" qadamlari. Daraxt **masshtablanmagan** belgilarda o'qitiladi. `tree_depth` — bu `max_depth` emas, daraxtning haqiqiy chuqurligi: u berilgan `max_depth` dan kichik chiqishi mumkin.
3. **Taqqoslash** — ikki aniqlikdan kattasini tanlash. Shartdagi teng holat qoidasiga e'tibor bering.

Challenge qismida `k` ni bir necha qiymatda sinab natijani lug'atga yozasiz. 5-mavzuda lug'atdan eng yaxshi kalitni olishni ko'rgansiz. Mustaqil ishda esa "Chuqurlik va overfitting" qadamidagi tashxis usulidan foydalaning: o'qitish va test chiziqlari qayerda ajrala boshlaydi.

Boshlashdan oldin o'zingizni tekshiring:

- Nega daraxtni masshtablangan belgilarda o'qitsangiz ham aniqlik o'zgarmaydi, k-NN niki esa o'zgaradi?
- `max_depth=8` berilgan daraxt uchun `get_depth()` qaysi qiymatlarni qaytarishi mumkin?
- `random_state` daraxtda nimaga ta'sir qiladi?

Topshirgandan keyingi savollar sizning `k` va `max_depth` qiymatlaringiz va natijalaringiz haqida bo'lishi mumkin.

## Xulosa va o'z-o'zini tekshirish

**Asosiy fikrlar:**

- Daraxt ketma-ket "belgi ≤ chegara" savollari bilan ma'lumotni bo'ladi. Bashorat — misol tushgan bargdagi ko'pchilik sinf, `predict_proba` — bargdagi sinflar ulushi.
- Tugun nopokligi Gini (`1 − Σ pᵢ²`) yoki entropiya (`Σ pᵢ · log₂(1/pᵢ)`) bilan o'lchanadi. Daraxt vaznli nopoklikni eng ko'p kamaytiradigan bo'linishni tanlaydi.
- Daraxt faqat qiymatlar tartibiga qaraydi, shuning uchun masshtablash uning natijasini o'zgartirmaydi. k-NN uchun esa masshtablash hal qiluvchi.
- `max_depth` — yuqori chegara, `get_depth()` — haqiqiy chuqurlik. Chuqur daraxt o'qitishda 1.0 ga yetadi, lekin yangi ma'lumotda yomonlashishi mumkin. Chuqurlik va `min_samples_leaf` CV bilan tanlanadi.
- Bitta daraxt beqaror: ma'lumot ozgina o'zgarsa ildiz savoli ham o'zgaradi. Random Forest ko'p daraxtning ovozini birlashtirib variance ni kamaytiradi.

**O'zingizni tekshiring:**

1. Tugunda 3 ta sinf misollari 20, 20 va 0 ta. Gini va entropiyani hisoblang. Natija ikki sinf teng aralashgan tugundan farq qiladimi?
2. Talaba "daraxtim o'qitishda 100 foiz aniq, demak u eng yaxshi model" deydi. Unga qanday ikki son ko'rsatib, fikrini tekshirgan bo'lardingiz?
3. Nega bitta daraxtning `feature_importances_` natijasiga qarab "eng muhim belgi" haqida qat'iy xulosa qilish xavfli?

**Keyingi mavzu:** tayanch vektorlar mashinasi (SVM). Daraxtdan farqli ravishda SVM masofaga tayanadi va masshtablash yana majburiy bo'ladi.

**Manbalar:**

- G. James va boshq. *An Introduction to Statistical Learning*, 2-nashr, Springer, 2021 — 8-bob ("Tree-Based Methods"), 8.1 va 8.2-bo'limlar.
- T. Hastie, R. Tibshirani, J. Friedman. *The Elements of Statistical Learning*, 2-nashr, Springer, 2009 — 9.2-bo'lim (daraxtlar) va 15-bob (Random Forest).
- L. Breiman, J. Friedman, R. Olshen, C. Stone. *Classification and Regression Trees*, Wadsworth, 1984.
- scikit-learn hujjati: "Decision Trees" (1.10-bo'lim) va "Ensembles: Random forests".

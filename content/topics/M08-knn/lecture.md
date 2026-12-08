# k eng yaqin qo'shni (k-NN)

## Asosiy g'oya: o'xshashlar yaqin

[[k-NN (k-Nearest Neighbors)|knn]] — mashinali o'qitishdagi eng tushunarli va intuitsiyaga yaqin algoritmlardan biri. Uning g'oyasi oddiy: "ayt menga qo'shnilaring kim, men sening kimligingni aytaman". Yangi obyekt kelganda algoritm o'qitish to'plamidan unga eng yaqin `k` ta misolni topadi va ularning ko'pchiligi qaysi sinfga tegishli bo'lsa, yangi obyektga ham shu sinfni beradi.

k-NN "dangasa o'rganuvchi" (lazy learner) deb ataladi: o'qitish bosqichida hech qanday tenglama yoki og'irlik hisoblanmaydi — model shunchaki o'qitish ma'lumotini xotirada eslab qoladi. Barcha asosiy hisob-kitob faqat [[bashorat|inference]] paytida bajariladi. Xuddi shu g'oya regressiyada ham ishlaydi: qo'shnilarning o'rtacha qiymati olinadi.

## Masofa o'lchovlari

"Eng yaqin" deganda nimani tushunamiz? Ikki nuqta orasidagi yaqinlik masofa metrikasi bilan o'lchanadi. Eng keng tarqalgan ikki o'lchov:

- [[Evklid masofasi|euclidean-distance]]: to'g'ri chiziq bo'ylab odatiy masofa `d = √((x₁-y₁)² + (x₂-y₂)² + …)`.
- **Manxetten masofasi:** koordinata o'qlari bo'ylab yurish masofasi `d = |x₁-y₁| + |x₂-y₂| + …`.

Masofaning muhim xususiyati — u o'lchov birligiga bevosita bog'liq. Agar bitta belgi kilometrda (1–10), ikkinchisi metrda (1000–10000) bo'lsa, masofani butunlay ikkinchi belgi boshqarib qo'yadi. Shuning uchun k-NN da [[standartlash|standardization]] hayotiy ahamiyatga ega.

## k ning qaror chegarasiga ta'siri

`k` (qo'shnilar soni) — k-NN ning eng muhim [[giperparametri|hyperparameter]]. `k = 1` bo'lganda har bir nuqta faqat bitta eng yaqin qo'shnisiga qaraydi, natijada [[qaror chegarasi|decision-boundary]] juda "yirtiq" bo'lib, tasodifiy shovqin nuqtalariga moslashib ketadi ([[overfitting]]).

`k` kattalashgani sari ko'proq qo'shni ovoz beradi va chegara silliqlashadi. Biroq `k` haddan tashqari katta bo'lsa (masalan, deyarli butun datasetga teng), model mayda tuzilmalarni ko'rmay qoladi va [[underfitting]] yuz beradi. Ikki sinfli masalada teng ovoz chiqib qolmasligi uchun ko'pincha toq `k` (3, 5, 7) tanlanadi. **Nimaga e'tibor bering:** `k = 1` da qaror hududlari qanday mayda orolchalarga bo'linishini va `k` oshgani sari chegara qanday tekislanishini solishtiring.

```visual
widget: knn
title: Qaror hududlari va k
k_max: 25
```

```quiz
question: k-NN da k = 1 tanlansa, odatda nima bo'ladi?
options:
  - Model juda silliq bo'ladi (underfitting)
  - Model shovqinga sezgir bo'ladi (overfitting)
  - Model ishlamaydi
answer: B
explain: Har yangi nuqta faqat bitta eng yaqin qo'shniga qaraydi — tasodifiy nuqtalar chegarani buzadi.
```

## Scikit-learn'da k ni tanlash

Qaysi `k` eng yaxshi natija berishini ko'z bilan taxmin qilmaymiz — uni o'qitish to'plamida [[cross-validation]] bilan xolis tekshiramiz. Har xil datasetda maqbul `k` turlicha bo'ladi: shovqin ko'p bo'lsa kattaroq `k`, sinflar aniq ajralgan bo'lsa kichikroq `k` ustun chiqadi. Quyidagi kodda `iris` datasetida turli `k` qiymatlarini sinab, 5-bo'lakli CV aniqligi qanday o'zgarishini kuzating:

```python try
import mlab
from sklearn.model_selection import cross_val_score
from sklearn.neighbors import KNeighborsClassifier

iris = mlab.load("iris")
X, y = iris.drop(columns="species"), iris["species"]
for k in (1, 3, 5, 11, 25, 50):
    baho = cross_val_score(KNeighborsClassifier(k), X, y, cv=5).mean()
    print(f"k = {k:<2} | 5-fold CV aniqlik: {baho:.3f}")
```

**Kod izohi:**
- `KNeighborsClassifier(k)` — yangi nuqtani eng yaqin `k` ta qo'shnisi ovozi bilan tasniflovchi modelni yaratadi.
- `cross_val_score(..., X, y, cv=5).mean()` — har bir `k` uchun 5-fold cross-validation o'rtacha aniqligini qaytaradi.
- `for k in (1, 3, 5, 11, 25, 50)` — kichik (shovqinga sezgir) va juda katta (haddan tashqari silliq) `k` qiymatlarini solishtiradi.
- **Kutilayotgan natija:** `k = 5..11` atrofida eng yuqori (`~0.97–0.98`) aniqlik, `k = 50` da esa pasayish ko'rinadi.

E'tibor bering: `k = 50` bo'lganda bitta sinfda jami 50 ta misol (5-fold ichida har o'qitish bo'lagida atigi 40 ta) borligi sababli qo'shnilar orasiga boshqa sinflar ham majburan aralashib, aniqlik sezilarli tushib ketadi.

## Masshtablashning amaliy ta'siri

Standartlash k-NN sifatini qanchalik keskin o'zgartirishini `wine` datasetida yaqqol ko'rish mumkin. Bu jadvalda 13 ta kimyoviy belgi mavjud: `proline` ustuni 300 dan 1600 gacha qiymatlar oladi, `hue` va `nonflavanoid_phenols` esa atigi `0.1` dan `1.5` gacha oraliqda yotadi.

Standartlashsiz Evklid masofasi deyarli faqat `proline` farqini ko'radi va qolgan 12 ta juda foydali kimyoviy belgini deyarli e'tiborsiz qoldiradi. `Pipeline` ichida `StandardScaler` qo'shilishi bilan barcha belgilar o'rtacha `0` va standart og'ish `1` ga keltiriladi, natijada CV aniqligi keskin sakraydi:

```python try
import mlab
from sklearn.model_selection import cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

wine = mlab.load("wine")
Xw, yw = wine.drop(columns="cultivar"), wine["cultivar"]
oddiy = cross_val_score(KNeighborsClassifier(5), Xw, yw, cv=5).mean()
standart = cross_val_score(make_pipeline(StandardScaler(), KNeighborsClassifier(5)), Xw, yw, cv=5).mean()
print(f"Masshtabsiz CV:   {oddiy:.3f}")
print(f"Standartlangan:   {standart:.3f}")
```

**Kod izohi:**
- `wine.drop(columns="cultivar")` — turlicha birliklardagi (`proline` yuzlab, boshqalari `0..5`) 13 ta belgini ajratadi.
- `KNeighborsClassifier(5)` (masshtabsiz) — katta sonli ustunlar Evklid masofasini bosib ketishi natijasida aniqlik pasayishini ko'rsatadi.
- `make_pipeline(StandardScaler(), KNeighborsClassifier(5))` — har fold ichida barcha belgilarni bir xil masshtabga keltirib k-NN ni baholaydi.
- **Kutilayotgan natija:** masshtabsiz CV (`~0.69`) dan standartlangan CV (`~0.95+`) ga keskin o'sish ko'rinadi.

## Masofaga qarab og'irlik berish

Oddiy k-NN (`weights="uniform"`) tanlangan barcha `k` ta qo'shniga mutlaqo teng ovoz beradi: yangi nuqtadan `0.1` masofadagi juda yaqin qo'shni ham, `2.5` masofadagi ancha uzoq qo'shni ham bir xil `1` ta ovozga ega bo'ladi. `weights="distance"` rejimida esa yaqinroq qo'shnilar masofaga teskari proporsional (`1 / d`) kuchliroq ovoz oladi, bu ayniqsa sinflar chegarasida foydali.

Bundan tashqari, `metric="manhattan"` va `metric="euclidean"` variantlarini ham CV orqali solishtirib ko'rish yaxshi amaliyotdir. Quyidagi kodda `breast_cancer` datasetida uniform va distance og'irliklarini solishtiring:

```python try
import mlab
from sklearn.model_selection import cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

bc = mlab.load("breast_cancer")
Xb, yb = bc.drop(columns="diagnosis"), bc["diagnosis"]
for ogirlik in ("uniform", "distance"):
    pipe = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=7, weights=ogirlik))
    print(f"weights = {ogirlik:<8} | CV aniqlik: {cross_val_score(pipe, Xb, yb, cv=5).mean():.3f}")
```

**Kod izohi:**
- `KNeighborsClassifier(n_neighbors=7, weights=ogirlik)` — 7 ta qo'shnini oladi; `"uniform"` barcha qo'shniga teng ovoz beradi, `"distance"` esa yaqinroq qo'shniga ko'proq vazn beradi.
- `make_pipeline(StandardScaler(), ...)` — masofa hisobidan oldin belgilarni standartlaydi.
- `cross_val_score(pipe, Xb, yb, cv=5).mean()` — har ikki vazn usuli uchun 5-fold o'rtacha aniqlikni qaytaradi.
- **Kutilayotgan natija:** har ikki rejim uchun `~0.96–0.97` atrofidagi CV aniqliklari yonma-yon chiqadi.

## O'lchov la'nati va k-NN chegaralari

k-NN ning kuchli tomonlari aniq: g'oyasi sodda, murakkab nochiziqli chegaralarni tabiiy ravishda chiza oladi va istalgancha sinf bilan ishlaydi. Ammo ikki muhim cheklovi bor: birinchidan, katta datasetlarda bashorat sekin va xotira sarfi yuqori, chunki har bir so'rovda hamma o'qitish nuqtalarigacha masofa hisoblanadi.

Ikkinchidan, belgilar soni juda ko'payganda (o'nlab, yuzlab ustun) **o'lchov la'nati (curse of dimensionality)** boshlanadi: yuqori o'lchovli fazoda deyarli barcha nuqtalar bir-biridan bir xil uzoqlikda bo'lib qoladi va "eng yaqin qo'shni" tushunchasi ma'nosini yo'qotadi. Bunday hollarda [[PCA|pca]] yoki daraxt/chiziqli modellar afzal.

```quiz
question: Wine datasetida StandardScaler qo'llangach k-NN aniqligi keskin oshishiga nima sabab bo'ldi?
options:
  - Qatorlar soni ikki barobar ko'paydi
  - Katta diapazonli proline ustuni qolgan belgilar ustidan hukmronlik qilmay qo'ydi
  - k qiymati avtomatik 1 ga tushdi
answer: B
explain: Standartlash barcha belgilarni bir xil masshtabga keltiradi va masofada hammasi teng qatnashadi.
```

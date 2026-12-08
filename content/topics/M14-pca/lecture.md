# Bosh komponentlar tahlili (PCA)

## O'lchovni kamaytirish nima uchun kerak?

Real datasetlarda ko'pincha o'nlab yoki yuzlab belgi bo'ladi: masalan, `wine` da 13 ta, `breast_cancer` da 30 ta, `digits` rasmlarida esa 64 ta piksel ustuni bor. 3 dan ortiq o'lchovli fazoni inson ko'zi bilan tasavvur qilib bo'lmaydi; bundan tashqari, bir-biriga bog'liq ortiqcha ustunlar modellarni sekinlashtiradi va [[overfitting]] xavfini oshiradi.

[[PCA (Principal Component Analysis — bosh komponentlar tahlili)|pca]] — eng mashhur [[nazoratsiz|unsupervised-learning]] **o'lchovni kamaytirish** usuli. U asl belgilardan yangi, bir-biriga perpendikulyar (korrelyatsiyasiz) o'qlar — [[bosh komponentlar|principal-component]] (`PC1, PC2, …`) ni quradi. Birinchi komponent ma'lumotdagi eng katta o'zgaruvchanlik ([[dispersiya|variance]]) yo'nalishini, ikkinchisi unga tik bo'lgan keyingi eng katta dispersiya yo'nalishini oladi.

## Standartlash nima uchun shart?

PCA faqat dispersiyani (tarqoqlikni) maksimallashtirishga qaraydi. Agar bitta belgi `100..1500` oralig'ida (`proline`), boshqasi esa `0.1..1.5` oralig'ida (`hue`) o'zgarsa, birinchi belgining dispersiyasi million marta katta bo'lib chiqadi.

Standartlashsiz PCA birinchi bosh komponentni deyarli 100% o'sha bitta katta masshtabli ustun yo'nalishiga burib qo'yadi va qolgan barcha muhim belgilarni yo'qotadi. Shuning uchun PCA dan oldin `StandardScaler` bilan [[standartlashtirish|standardization]] — har bir ustunni o'rtacha `0` va [[standart og'ish|standard-deviation]] `1` ga keltirish majburiy qadamdir.

```quiz
question: PCA dan oldin nega belgilarni standartlash kerak?
options:
  - Masshtabi katta belgi komponentlarni egallab olmasligi uchun
  - PCA faqat butun sonlar bilan ishlaydi
  - Standartlash shart emas
answer: A
explain: PCA dispersiyani maksimallashtiradi, katta masshtabli belgining dispersiyasi ham sun'iy ravishda katta bo'ladi.
```

## 13 o'lchovdan 2 o'lchovga proyeksiya

PCA ning eng ko'zga ko'ringan qo'llanilishi — ko'p o'lchovli ma'lumotni 2D tekislikka tushirib vizualizatsiya qilish. Quyidagi kodda `wine` datasetidagi 13 ta standartlangan kimyoviy belgini atigi 2 ta bosh komponentga (`PC1` va `PC2`) tushiramiz.

E'tibor bering: PCA ga `cultivar` (nav) ustuni umuman ko'rsatilmaydi, lekin 2D grafikda uchta nav bir-biridan juda yaqqol ajralib turadi va birinchi 2 komponent umumiy ma'lumotning yarmidan ko'pini saqlab qoladi:

```python try
import matplotlib.pyplot as plt
import mlab
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

wine = mlab.load("wine")
X = StandardScaler().fit_transform(wine.drop(columns="cultivar"))
pca = PCA(n_components=2).fit(X)
Z = pca.transform(X)
for nav in sorted(wine["cultivar"].unique()):
    tanlov = (wine["cultivar"] == nav).to_numpy()
    plt.scatter(Z[tanlov, 0], Z[tanlov, 1], s=18, label=f"nav {nav}")
plt.xlabel("PC1")
plt.ylabel("PC2")
plt.title("Wine: 13 o'lchovdan 2 bosh komponentga")
plt.legend()
print("Har komponent ulushi:", pca.explained_variance_ratio_.round(3))
print("Jami saqlangan dispersiya:", round(pca.explained_variance_ratio_.sum(), 3))
```

**Kod izohi:**
- `StandardScaler().fit_transform(...)` — katta birlikli ustunlar PCA yo'nalishini bosib ketmasligi uchun barcha 13 belgini standartlaydi.
- `PCA(n_components=2).fit(X)` — eng ko'p dispersiya saqlovchi 2 ta o'zaro perpendikulyar o'qni (`PC1`, `PC2`) topadi; `pca.transform(X)` esa nuqtalarni 2D koordinatalarga (`Z`) proyeksiyalaydi.
- `pca.explained_variance_ratio_` — har bir bosh komponent asl ma'lumot dispersiyasining qancha ulushini saqlab qolganini qaytaradi.
- **Kutilayotgan natija:** 3 ta uzum navi 2D grafikda aniq guruhlarga ajraladi va ikkita komponent jami dispersiyaning `~55%` ini saqlab qoladi.

## Nechta komponent qoldirish kerak?

Vizualizatsiya uchun `n_components=2` yoki `3` tanlaymiz. Lekin keyingi model uchun belgilarni siqayotganda nechta komponent yetarli? Buning uchun [[tushuntirilgan dispersiya|explained-variance]] (`explained_variance_ratio_`) ning **kumulyativ (yig'ma) yig'indisini** chizamiz.

Amaliyotda ko'pincha umumiy dispersiyaning **90% yoki 95% ini** saqlab qoladigan eng kam komponent soni tanlanadi. `scikit-learn` da hatto `PCA(n_components=0.95)` deb yozsangiz, kutubxona kerakli komponent sonini o'zi avtomatik tanlaydi!

```python try
import numpy as np
import matplotlib.pyplot as plt
import mlab
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

wine = mlab.load("wine")
X = StandardScaler().fit_transform(wine.drop(columns="cultivar"))
toliq = PCA().fit(X)
kumulyativ = np.cumsum(toliq.explained_variance_ratio_)
k90 = int(np.argmax(kumulyativ >= 0.90)) + 1
k95 = int(np.argmax(kumulyativ >= 0.95)) + 1
print(f"90% uchun: {k90} komponent | 95% uchun: {k95} komponent (asl: {X.shape[1]})")
plt.plot(range(1, len(kumulyativ) + 1), kumulyativ, "o-", color="#1d4e89")
plt.axhline(0.90, color="gray", linestyle="--", label="90%")
plt.xlabel("Komponentlar soni")
plt.ylabel("Yig'ma tushuntirilgan dispersiya")
plt.legend()
```

**Kod izohi:**
- `PCA().fit(X)` — `n_components` ko'rsatilmasa barcha 13 ta komponentni kamayish tartibida hisoblaydi.
- `np.cumsum(toliq.explained_variance_ratio_)` — birinchi `k` ta komponent birgalikda saqlaydigan yig'ma dispersiya massivini qaytaradi.
- `np.argmax(kumulyativ >= 0.90) + 1` — yig'ma dispersiya ilk bor `90%` (va `95%`) dan oshadigan komponentlar sonini topadi.
- **Kutilayotgan natija:** 13 ta asl belgidan 8 tasi `90%`, 10 tasi esa `95%` dispersiyani saqlashi son va grafikda ko'rinadi.

## PCA dan keyin tasniflash modeli

PCA natijasini [[Pipeline|pipeline]] ichida boshqa modelga (masalan, [[k-NN|knn]], [[SVM|svm]] yoki [[logistik regressiyaga|logistic-regression]]) kirish qilib ulash juda qulay: kamroq ustun tufayli o'qitish tezlashadi, kuchli korrelyatsiyalangan belgilar birlashib shovqin kamayadi. Muhimi — ma'lumot sizmasligi uchun `PCA` ham `StandardScaler` kabi albatta `Pipeline` ichida bo'lishi kerak!

Quyidagi kodda 64 pikselli `digits` datasetida komponentlar sonini 64 dan 20 ga tushirganda k-NN aniqligi qanday o'zgarishini sinang:

```python try
from sklearn.datasets import load_digits
from sklearn.decomposition import PCA
from sklearn.model_selection import cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

digits = load_digits()
X_d, y_d = digits.data, digits.target
p_toliq = make_pipeline(StandardScaler(), KNeighborsClassifier(5))
p_pca = make_pipeline(StandardScaler(), PCA(n_components=20), KNeighborsClassifier(5))
print("64 belgi (PCA siz) CV:", round(cross_val_score(p_toliq, X_d, y_d, cv=5).mean(), 3))
print("20 komponent (PCA) CV:", round(cross_val_score(p_pca, X_d, y_d, cv=5).mean(), 3))
```

**Kod izohi:**
- `load_digits()` — `8×8` (64 pikselli) qo'lyozma raqamlar datasetini yuklaydi.
- `make_pipeline(StandardScaler(), PCA(n_components=20), KNeighborsClassifier(5))` — har fold ichida 64 pikselni 20 ta bosh komponentga siqib, so'ng k-NN o'qitadi (ma'lumot sizishisiz).
- `cross_val_score(..., cv=5).mean()` — to'liq 64 belgi va 20 komponentli PCA modelining aniqligini solishtiradi.
- **Kutilayotgan natija:** o'lcham 3 barobar kamayganiga qaramay, PCA li modelning CV aniqligi to'liq 64 belgili modelga juda yaqin (`~0.94–0.95`) chiqadi.

## Axborot yo'qolishi va qayta tiklash

PCA ma'lumotni siqqanda kichik dispersiyali komponentlarni tashlab yuboradi — bu **yo'qotishli siqish**. `pca.inverse_transform(Z)` yordamida siqilgan koordinatalardan asl o'lchovdagi yaqinlashtirilgan ma'lumotni qayta tiklash mumkin; asl va tiklangan nuqta orasidagi farq **tiklash xatosi** deyiladi.

Buning foydali tomoni shundaki, agar model normal ma'lumotda o'qitilgan bo'lsa, g'ayrioddiy anomaliya nuqtalarning tiklash xatosi juda katta chiqadi — shu usul bilan PCA anomaliyalarni aniqlashda ham ishlatiladi.

## Interaktiv tajriba: 2D nuqtalarni 1-bosh komponentga proyeksiyalash

PCA nuqtalar eng ko'p yoyilgan yo'nalishni (1-bosh komponent — `PC1`) topadi va barcha nuqtalarni shu o'qqa perpendikulyar tushiradi. Bunda nuqtalar orasidagi asosiy farqlar saqlanib, ikkinchi o'q bo'ylab mayda tebranishlar olib tashlanadi.

**Nimaga e'tibor bering:** asosiy o'qqa tushirilgan proyeksiya nuqtalarini va saqlangan dispersiya (axborot) foizini kuzating; perpendikulyar chiziqlar qanchalik qisqa bo'lsa, axborot shunchalik kam yo'qoladi.

```visual
widget: pca-project
title: "PCA: bosh komponent o'qi va proyeksiya"
seed: 12
```

```quiz
question: PCA da 1-bosh komponent (PC1) o'qi qaysi tamoyil bo'yicha tanlanadi?
options:
  - Nuqtalar proyeksiyasining dispersiyasi (tarqalishi) eng katta bo'lgan yo'nalish
  - Har doim gorizontal x-o'qi
  - Nuqtalar soni eng kam bo'lgan yo'nalish
answer: A
explain: PC1 ma'lumotdagi maksimal dispersiyani (eng ko'p axborotni) saqlab qoladigan chiziqli yo'nalishdir.
```

## PCA ning chegaralari

PCA kuchli va tezkor vosita bo'lsa-da, uchta muhim cheklovni unutmang:
1. **Talqin qilish qiyinligi:** har bir bosh komponent barcha asl belgilarning aralash chiziqli kombinatsiyasi bo'lgani uchun "PC1 aniq nimani bildiradi?" degan savolga javob berish qiyin.
2. **Faqat chiziqli proyeksiyalar:** ma'lumot murakkab egri sirt (masalan, spiral) ustida yotsa, chiziqli PCA uni to'g'ri yoya olmaydi.
3. **Nishonga qaramaydi:** PCA nazoratsiz usul — eng katta dispersiya yo'nalishi har doim ham sinflarni eng yaxshi ajratadigan yo'nalish bo'lavermaydi.

```quiz
question: 30 ta belgili datasetda PCA(n_components=0.95) parametrining ma'nosi nima?
options:
  - Belgilarning 95 foizini tasodifiy o'chirish
  - Umumiy dispersiyaning kamida 95 foizini saqlab qoladigan eng kam bosh komponentlarni avtomatik tanlash
  - Model aniqligini 95 foizga yetkazish
answer: B
explain: n_components 0..1 oralig'ida berilganda PCA kumulyativ tushuntirilgan dispersiya shu chegaraga yetguncha komponent oladi.
```

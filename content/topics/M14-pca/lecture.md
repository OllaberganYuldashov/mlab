# Bosh komponentlar tahlili (PCA)

## Bu mavzuda nimani o'rganamiz

Bino surati ikki o'lchovli, bino esa uch o'lchovli. Yaxshi fotograf shunday burchak tanlaydiki, suratda binoning shakli imkon qadar to'liq ko'rinadi. Yomon burchakdan (masalan, to'g'ri tepadan) olingan suratda esa faqat tom qoladi. PCA ham ko'p o'lchovli ma'lumot uchun "eng yaxshi burchak"ni qidiradi: belgilar sonini kamaytirib, ma'lumotdagi farqlarni imkon qadar ko'p saqlab qoladi.

Mavzu oxirida siz quyidagilarni bajara olasiz:

1. PCA ning g'oyasini (eng katta dispersiya yo'nalishi, o'zaro perpendikulyar o'qlar) **tushuntirasiz** va kichik misolda proyeksiya dispersiyasini qo'lda **hisoblaysiz**.
2. PCA dan oldin standartlashtirish nega shart ekanini **asoslaysiz**.
3. `explained_variance_ratio_` va `np.cumsum` yordamida komponentlar sonini 95% qoidasi bilan **tanlaysiz**.
4. PCA ni pipeline ichida tasniflash modeli bilan **qo'llaysiz** va o'lcham hamda aniqlik murosasini **baholaysiz**.
5. Tiklash xatosini **hisoblaysiz** va PCA qachon foydali ma'lumotni yo'qotishini **izohlaysiz**.

**Oldingi bilim:** 2-mavzu (standartlashtirish), 3-mavzu (korrelyatsiya), logistik regressiya, 5- va 6-mavzular (pipeline, ma'lumot sizishi), 13-mavzu (dispersiya va klasterlarni ko'z bilan ko'rish zarurati).

**Shu mavzuga bog'langan amaliy topshiriq:** A12 "PCA: o'lchamni kamaytirish".

## Belgilar ko'p bo'lsa nima bo'ladi

Breast_cancer datasetida 30 ta belgi bor, digits da 64 ta (8×8 rasm piksellari). Ko'p belgi uchta muammo tug'diradi:

1. **Ko'z bilan ko'rib bo'lmaydi.** Biz 2 yoki 3 o'lchovni tasavvur qilamiz, 30 o'lchovni emas. 13-mavzudagi wine klasterlarini ham shunday ko'ra olmadik.
2. **Belgilar bir-birini takrorlaydi.** Ko'p ustunlar aslida bitta narsani o'lchaydi va [[korrelyatsiyasi|correlation]] juda yuqori bo'ladi.
3. **Hisob va xotira qimmatlashadi**, kichik datasetda esa [[overfitting]] xavfi oshadi.

Ikkinchi muammoni ko'raylik. Ishga tushirishdan oldin taxmin qiling: o'smaning radiusi, perimetri va yuzasi orasidagi korrelyatsiya qanchalik yuqori?

```python try
import mlab

df = mlab.load("breast_cancer")
ustunlar = ["mean_radius", "mean_perimeter", "mean_area", "mean_texture"]
print(df[ustunlar].corr().round(3))
print("Belgilar soni:", df.shape[1] - 1)
```

**Kod izohi:**
- `df[ustunlar].corr()` tanlangan ustunlar orasidagi Pearson korrelyatsiyasi matritsasini qaytaradi (3-mavzu).
- `df.shape[1] - 1` ustunlar soni, nishon ustuni (`diagnosis`) ayirilgan.
- **Kutilayotgan natija:** radius va perimetr orasida `0.998`, radius va yuza orasida `0.987`, perimetr va yuza orasida `0.987`. Tekstura esa ularning hech biri bilan kuchli bog'lanmagan (`0.32`–`0.33`). Belgilar soni `30`.

Radius ma'lum bo'lsa, perimetr va yuza deyarli to'liq aniqlanadi: uch ustun bitta "o'lcham" axborotini takrorlaydi. [[PCA|pca]] (Principal Component Analysis, bosh komponentlar tahlili) shunday takrorlanishni topib, uni kamroq yangi o'qlarga yig'adi. U [[nazoratsiz|unsupervised-learning]] usul: nishon ustuniga qaramaydi, faqat belgilarning o'zaro joylashuvidan foydalanadi.

## Eng katta dispersiya yo'nalishi: qo'lda hisoblash

PCA yangi o'qlar quradi. Ular [[bosh komponentlar|principal-component]] deyiladi: PC1, PC2, ... Qoidasi:

1. **PC1** — nuqtalar shu o'qqa proyeksiya qilinganda proyeksiyalar [[dispersiyasi|variance]] eng katta bo'ladigan yo'nalish.
2. **PC2** — PC1 ga perpendikulyar yo'nalishlar ichida dispersiyasi eng katta bo'lgani. PC3 ikkalasiga perpendikulyar va hokazo.

Belgilar soni nechta bo'lsa, ko'pi bilan shuncha komponent bor. Barcha komponentlar dispersiyalarining yig'indisi asl belgilar dispersiyalari yig'indisiga teng: PCA axborotni yo'qotmaydi, faqat qayta taqsimlaydi. Biz oxirgi, dispersiyasi kichik komponentlarni tashlab yuborganimizdagina axborot yo'qoladi.

**Qo'lda hisoblaymiz.** Beshta nuqta (markazi koordinatalar boshida): (−2, −1), (−1, −1), (0, 0), (1, 1), (2, 1). Dispersiyani `n − 1` ga bo'lib hisoblaymiz.

- **x o'qi** bo'yicha proyeksiyalar −2, −1, 0, 1, 2. Dispersiya (4 + 1 + 0 + 1 + 4) / 4 = **2.5**.
- **y o'qi** bo'yicha −1, −1, 0, 1, 1. Dispersiya (1 + 1 + 0 + 1 + 1) / 4 = **1.0**.
- **Diagonal** u = (1/√2, 1/√2) bo'yicha proyeksiya (x + y)/√2: −3/√2, −2/√2, 0, 2/√2, 3/√2. Kvadratlari 4.5, 2, 0, 2, 4.5, dispersiya 13 / 4 = **3.25**.

Diagonal ikkala o'qdan yaxshiroq, lekin eng yaxshisimi? Umumiy dispersiya 2.5 + 1.0 = 3.5. Eng yaxshi yo'nalishni PCA topadi. Ishga tushirishdan oldin taxmin qiling: PC1 dispersiyasi 3.25 dan katta chiqadimi va umumiy 3.5 ning qancha ulushini oladi?

```python try
import numpy as np
from sklearn.decomposition import PCA

X = np.array([[-2, -1], [-1, -1], [0, 0], [1, 1], [2, 1]])
for nom, u in (("x o'qi", [1, 0]), ("y o'qi", [0, 1]), ("diagonal", [0.7071, 0.7071])):
    print(f"{nom:<9} | proyeksiya dispersiyasi: {np.var(X @ np.array(u), ddof=1):.3f}")

pca = PCA(n_components=2, svd_solver="full").fit(X)
print("PC1 yo'nalishi:", pca.components_[0].round(3))
print("explained_variance_:", pca.explained_variance_.round(3))
print("explained_variance_ratio_:", pca.explained_variance_ratio_.round(3))
print("Yangi koordinatalar:")
print(pca.transform(X).round(3))
```

**Kod izohi:**
- `X @ np.array(u)` har nuqtaning `u` yo'nalishidagi proyeksiyasi (skalyar ko'paytma). `np.var(..., ddof=1)` dispersiyani `n − 1` ga bo'lib hisoblaydi.
- `PCA(...).fit(X)` komponentlarni topadi. `components_` qatorlari yo'nalishlar (uzunligi 1 ga teng vektorlar), `explained_variance_` har komponent bo'yicha dispersiya, `explained_variance_ratio_` esa uning umumiy dispersiyadagi ulushi.
- `pca.transform(X)` har nuqtaning yangi o'qlardagi koordinatalarini qaytaradi. `svd_solver="full"` ni 6-qadamda tushuntiramiz.
- **Kutilayotgan natija:** proyeksiya dispersiyalari `2.500`, `1.000`, `3.250` (qo'lda hisoblanganidek). PC1 yo'nalishi `[0.851 0.526]`, dispersiyalar `[3.427 0.073]`, ulushlar `[0.979 0.021]`. Yangi koordinatalarning birinchi ustuni `-2.227, -1.376, 0, 1.376, 2.227`.

PC1 diagonaldan biroz "yotiqroq": nuqtalar x bo'yicha ko'proq yoyilgan. Bitta o'q umumiy dispersiyaning 97.9% ini saqlaydi. Demak, bu ma'lumotni bitta son bilan ifodalasak, deyarli hech narsa yo'qotmaymiz. Yana bir narsa: 3.427 + 0.073 = 3.5, ya'ni umumiy dispersiya saqlangan.

PC1 yo'nalishining ishorasi ixtiyoriy: `[0.851 0.526]` va `[−0.851 −0.526]` bir xil o'q. Kutubxona versiyasi o'zgarsa ishora almashishi mumkin, shuning uchun komponent koordinatalarining ishorasiga ma'no bermang.

**Nimaga e'tibor bering:** vidjetda o'qni aylantirib ko'ring. Proyeksiya nuqtalari eng keng yoyilganda saqlangan dispersiya foizi eng katta bo'ladi, nuqtalardan o'qqa tushirilgan perpendikulyarlar esa eng qisqa bo'ladi. Bu bir xil shartning ikki ko'rinishi.

```visual
widget: pca-project
title: Bosh komponent o'qi va proyeksiya
seed: 12
```

```quiz
question: Ikki belgili ma'lumotda x o'qi bo'yicha proyeksiya dispersiyasi 4, y o'qi bo'yicha 1. PC1 dispersiyasi qancha bo'lishi mumkin?
options:
  - 4 yoki undan katta, lekin 5 dan oshmaydi
  - Aynan 4, chunki PC1 doim eng katta dispersiyali asl ustun
  - Aynan 5, chunki PC1 barcha dispersiyani oladi
  - 2.5, chunki PC1 ikki ustun dispersiyalarining o'rtachasi
answer: A
explain: PC1 barcha yo'nalishlar ichida eng yaxshisi, shuning uchun x o'qidagi 4 dan kam bo'lolmaydi. Umumiy dispersiya 4 + 1 = 5, PC1 undan oshmaydi va belgilar korrelyatsiyalanmagan bo'lsagina aynan 4 ga teng bo'ladi.
```

## Standartlashtirish nega shart

PCA faqat dispersiyaga qaraydi. Agar bir ustun so'mda, boshqasi yilda o'lchansa, so'mdagi ustunning dispersiyasi millionlab marta katta chiqadi va PC1 shunchaki shu ustunning nusxasiga aylanadi. Natija ma'lumot tuzilishini emas, o'lchov birliklarini aks ettiradi.

Sun'iy misol: 300 ta xodimning yoshi (yil), ish staji (yil), oylik maoshi (ming so'm) va ishgacha masofasi (km). Yosh, staj va maosh bir-biriga bog'liq, masofa esa ulardan mustaqil. Ishga tushirishdan oldin taxmin qiling: masshtabsiz PCA da PC1 qaysi ustunga "qaraydi"?

```python try
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

rng = np.random.default_rng(0)
staj = rng.uniform(0, 30, 300)
df = pd.DataFrame({
    "yosh": 22 + staj + rng.normal(0, 3, 300),
    "staj": staj,
    "maosh": 3000 + 120 * staj + rng.normal(0, 600, 300),
    "masofa_km": rng.uniform(1, 25, 300),
})
print("Ustunlar dispersiyasi:", df.var().round(1).to_dict())
for nom, X in (("masshtabsiz", df.to_numpy()), ("standartlangan", StandardScaler().fit_transform(df))):
    pca = PCA(svd_solver="full").fit(X)
    print(f"{nom:<14} | ulushlar: {pca.explained_variance_ratio_.round(3)} | PC1: {pca.components_[0].round(2)}")
```

**Kod izohi:**
- Ma'lumot sun'iy: staj tasodifiy, yosh va maosh stajdan shovqin bilan hosil qilingan, masofa alohida tasodifiy.
- `PCA(svd_solver="full")` da `n_components` berilmagan, shuning uchun barcha 4 ta komponent hisoblanadi.
- `components_[0]` PC1 ning har bir asl ustundagi og'irligi (ustunlar tartibi: yosh, staj, maosh, masofa).
- **Kutilayotgan natija:** dispersiyalar `yosh` 86.7, `staj` 80.0, `maosh` 1457233.0, `masofa_km` 47.4. Masshtabsiz holatda ulushlar `[1. 0. 0. 0.]`, PC1 `[0.01 0.01 1. -0.]` — PC1 faqat maosh. Standartlangan holatda ulushlar `[0.699 0.25 0.04 0.012]`, PC1 `[0.58 0.59 0.57 -0.03]`.

Standartlashdan keyin manzara to'g'ri: PC1 yosh, staj va maoshni deyarli teng og'irlik bilan birlashtirgan "tajriba" o'qi (dispersiyaning 69.9%), PC2 esa ulardan mustaqil masofa (25%). Masshtabsiz holatda PCA bu tuzilishni umuman ko'rmagan, uning "100%" i faqat so'mdagi raqamlarning kattaligi. `-0.` yozuvi juda kichik manfiy son, uni nol deb o'qing.

Qoida: belgilar turli birliklarda bo'lsa, PCA dan oldin [[standartlashtiring|standardization]]. Barcha belgilar bir xil birlikda va bir xil ma'noda bo'lsa (masalan, rasm piksellari 0..16), standartlashtirish majburiy emas, lekin zarar ham qilmaydi.

```quiz
question: Masshtabsiz ma'lumotda PCA birinchi komponentga 0.999 ulush berdi. Eng ehtimolli sabab nima?
options:
  - Ma'lumotda deyarli faqat bitta mustaqil yo'nalish bor
  - Bitta ustunning o'lchov birligi tufayli dispersiyasi boshqalardan juda katta
  - PCA noto'g'ri ishlagan, svd_solver ni almashtirish kerak
  - Belgilar soni kam, PCA ko'p belgili ma'lumotda ishlaydi
answer: B
explain: Masshtabsiz holatda bunday ulush odatda o'lchov birligining aks-sadosi. Birinchi variant ham bo'lishi mumkin, lekin buni faqat standartlashtirib ko'rgandan keyin aytish mumkin. Misolda standartlashdan keyin PC1 ulushi 0.699 ga tushdi.
```

## 64 o'lchovdan 2 o'lchovga: ma'lumotni ko'rish

PCA ning eng ko'p ishlatiladigan joyi ko'p o'lchovli ma'lumotni tekislikka tushirib ko'rish. Digits datasetida 1797 ta qo'lyozma raqam rasmi bor, har biri 64 ta piksel ustuni (`p0`..`p63`) va `digit` ustuni. 64 o'lchovni 2 taga tushirib, raqamlarni rang bilan chizamiz. PCA ga `digit` ustuni berilmaydi, rang faqat natijani tekshirish uchun.

Ishga tushirishdan oldin taxmin qiling: ikki komponent 64 piksel dispersiyasining qancha qismini saqlaydi?

```python try
import matplotlib.pyplot as plt
import mlab
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

df = mlab.load("digits")
X = StandardScaler().fit_transform(df.drop(columns="digit"))
pca = PCA(n_components=2, svd_solver="full").fit(X)
X_2d = pca.transform(X)
print("Shakl:", X.shape, "->", X_2d.shape)
print("Ulushlar:", pca.explained_variance_ratio_.round(3), "| jami:", round(float(pca.explained_variance_ratio_.sum()), 3))

for raqam in range(10):
    tanlov = (df["digit"] == raqam).to_numpy()
    plt.scatter(X_2d[tanlov, 0], X_2d[tanlov, 1], s=6, label=str(raqam))
plt.xlabel("PC1")
plt.ylabel("PC2")
plt.legend(markerscale=3, fontsize=7)
plt.title("Digits, 64 piksel -> 2 bosh komponent")
```

**Kod izohi:**
- `pca.transform(X)` har rasmni 2 ta songa aylantiradi: shakl `(1797, 64)` dan `(1797, 2)` ga.
- `explained_variance_ratio_.sum()` saqlangan umumiy ulush. `float(...)` numpy sonini oddiy Python soniga aylantiradi.
- Tsikl har raqamni alohida rangda chizadi: `tanlov` shu raqamga tegishli qatorlar niqobi.
- **Kutilayotgan natija:** shakl `(1797, 64) -> (1797, 2)`. Ulushlar `[0.12 0.096]`, jami `0.216`. Grafikda 0, 4 va 6 raqamlari alohida to'da bo'lib ajraladi, 3, 5, 8 va 9 esa markazda bir-birining ustiga tushadi.

Ikki komponent dispersiyaning atigi 21.6% ini saqlaydi, shunga qaramay ko'p raqamlar ko'rinib turadi. Bu yerdan muhim xulosa: 2D rasm ma'lumotni **ko'rish** uchun yaxshi vosita, lekin modelni 2 ta komponentda o'qitish uchun yetarli emas. Model uchun komponentlar sonini boshqa qoida bilan tanlaymiz.

```quiz
question: Digits ning PCA 2D grafigida 8 va 9 raqamlari ustma-ust tushdi. Bundan qaysi xulosa to'g'ri?
options:
  - 8 va 9 ni hech qanday model ajrata olmaydi
  - Faqat ikki komponentda ular ajralmaydi, qolgan 62 o'lchovda farq bo'lishi mumkin
  - PCA xato qilgan, StandardScaler ni olib tashlash kerak
  - 8 va 9 digits datasetida bir xil yorliq bilan belgilangan
answer: B
explain: Ikki komponent dispersiyaning 21.6% ini saqlaydi. Qolgan 78.4% da 8 va 9 ni ajratadigan farqlar bo'lishi mumkin, shuning uchun 2D grafikdan model imkoniyati haqida xulosa chiqarib bo'lmaydi.
```

## Nechta komponent qoldirish kerak: 95% qoidasi

[[Tushuntirilgan dispersiya|explained-variance]] ulushlari kamayish tartibida keladi. Ularning **yig'ma yig'indisi** (cumulative sum) birinchi `k` ta komponent birgalikda nechta foizni saqlashini ko'rsatadi. Amaliy qoida: dispersiyaning kamida 90% yoki 95% ini saqlaydigan **eng kam** komponentlar sonini olish.

**Qo'lda ko'raylik.** Ulushlar 0.50, 0.30, 0.12, 0.05, 0.03 bo'lsin. Yig'ma yig'indi: 0.50, 0.80, 0.92, 0.97, 1.00. Kamida 0.95 ga birinchi marta 4-komponentda yetiladi, demak `k = 4`. 0.90 uchun esa `k = 3`.

Kodda yig'ma yig'indini `np.cumsum`, birinchi yetilgan joyni `np.argmax` topadi. `np.argmax` mantiqiy massivda birinchi `True` ning indeksini beradi, indeks 0 dan boshlangani uchun 1 qo'shamiz.

Ishga tushirishdan oldin taxmin qiling: digits ning 64 ta standartlangan belgisi uchun 95% ga nechta komponent kerak?

```python try
import matplotlib.pyplot as plt
import mlab
import numpy as np
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

df = mlab.load("digits")
X = StandardScaler().fit_transform(df.drop(columns="digit"))
toliq = PCA(svd_solver="full").fit(X)
yigma = np.cumsum(toliq.explained_variance_ratio_)
print("Dastlabki 6 ta yig'ma ulush:", yigma[:6].round(3))
for chegara in (0.80, 0.90, 0.95):
    k = int(np.argmax(yigma >= chegara)) + 1
    print(f"{chegara:.0%} uchun: {k} komponent")
avto = PCA(n_components=0.95, svd_solver="full").fit(X)
print("PCA(n_components=0.95) tanlagan son:", avto.n_components_)

plt.plot(range(1, len(yigma) + 1), yigma, "o-", markersize=3)
plt.axhline(0.95, color="gray", linestyle="--")
plt.xlabel("Komponentlar soni")
plt.ylabel("Yig'ma tushuntirilgan dispersiya")
```

**Kod izohi:**
- `PCA(svd_solver="full")` `n_components` siz barcha 64 ta komponentni hisoblaydi.
- `np.cumsum(...)` yig'ma ulushlar massivi. `yigma >= chegara` mantiqiy massiv, `np.argmax` undagi birinchi `True` ning o'rni. `int(...)` natijani oddiy butun songa aylantiradi.
- `PCA(n_components=0.95)`: 0 va 1 orasidagi kasr berilsa, PCA shu ulushga yetadigan eng kam komponentni o'zi tanlaydi va sonini `n_components_` ga yozadi.
- **Kutilayotgan natija:** dastlabki yig'ma ulushlar `[0.12 0.216 0.3 0.365 0.414 0.456]`. 80% uchun `21`, 90% uchun `31`, 95% uchun `40` komponent. `n_components_` ham `40`, qo'lda topilgan son bilan bir xil.

Digits da 64 ta belgidan 40 tasi 95% ni saqlaydi. Belgilari kuchli korrelyatsiyalangan datasetlarda bu nisbat kichikroq bo'ladi: takrorlanish qancha ko'p bo'lsa, PCA shuncha ko'p siqadi.

**svd_solver nima?** PCA ichida komponentlar chiziqli algebra usuli (SVD, singulyar yoyish) bilan hisoblanadi. `svd_solver` shu hisobni qaysi yo'l bilan bajarishni tanlaydi:

1. `"auto"` (standart) — ma'lumot o'lchami va `n_components` ga qarab usulni o'zi tanlaydi. Tanlov qoidasi scikit-learn versiyalarida o'zgargan.
2. `"full"` — to'liq va aniq SVD. Natija har safar bir xil, `n_components` ni kasr (masalan, 0.95) sifatida berish mumkin. Kichik va o'rtacha ma'lumot uchun eng ishonchli tanlov.
3. `"randomized"` — juda katta ma'lumot uchun tez, lekin taqribiy usul. Tasodifga tayanadi (`random_state` kerak) va `n_components` butun son bo'lishi shart.

Sonlar tekshiriladigan joyda (masalan, avtomatik baholanadigan topshiriqda) natija kompyuterga va versiyaga bog'liq bo'lmasligi uchun `svd_solver="full"` beriladi.

```quiz
question: Yig'ma tushuntirilgan dispersiya 0.41, 0.66, 0.83, 0.94, 0.98, 1.00. 95% qoidasi bo'yicha nechta komponent tanlanadi?
options:
  - "4"
  - "5"
  - "6"
  - "3"
answer: B
explain: Kamida 0.95 ga birinchi marta 5-komponentda (0.98) yetiladi. 4 tanlansa 0.94 qoladi, bu 95% dan kam. 6 ham shartni bajaradi, lekin eng kam son emas.
```

## PCA dan keyin tasniflash: pipeline

PCA ni model oldidan qo'yish o'qitishni tezlashtiradi, takrorlangan belgilarni birlashtiradi, ba'zan shovqinni ham kamaytiradi. Bunda ikki qoida bor:

1. **PCA faqat o'qitish qismida o'qitiladi.** PCA ham `StandardScaler` kabi ma'lumotdan o'rganadi (o'rtacha va yo'nalishlarni). Uni butun ma'lumotda o'qitsangiz, test qismining tuzilishi modelga [[sizib|data-leakage]] o'tadi. Eng ishonchli yo'l — `StandardScaler` va `PCA` ni modelga [[pipeline]] ichida ulash.
2. **Komponentlar soni giperparametr.** Uni bir nechta qiymatda sinab, tekshiruv yoki cross-validation natijasiga qarab tanlaysiz.

Sun'iy misol: 40 ta belgili, 3 sinfli ma'lumot. Belgilarning 6 tasi foydali, 24 tasi ularning chiziqli aralashmalari (takror), qolgan 10 tasi shovqin. Ishga tushirishdan oldin taxmin qiling: barcha 40 belgi bilanmi yoki bir necha komponent bilan aniqlik yuqori bo'ladi?

```python try
from sklearn.datasets import make_classification
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = make_classification(n_samples=600, n_features=40, n_informative=6, n_redundant=24,
                           n_classes=3, n_clusters_per_class=1, class_sep=2.0, random_state=3)
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=0, stratify=y)

for nc in (1, 2, 4, 6, 10, 20):
    model = make_pipeline(StandardScaler(), PCA(n_components=nc, svd_solver="full"), LogisticRegression(max_iter=1000))
    model.fit(X_tr, y_tr)
    print(f"{nc:>2} komponent | test aniqligi: {model.score(X_te, y_te):.3f}")
toliq = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(X_tr, y_tr)
print(f"40 belgi, PCA siz | test aniqligi: {toliq.score(X_te, y_te):.3f}")
```

**Kod izohi:**
- `make_classification(..., n_informative=6, n_redundant=24)` 6 ta foydali, 24 ta ularning chiziqli kombinatsiyasi bo'lgan va 10 ta shovqin belgi yaratadi.
- `stratify=y` sinflar ulushini o'qitish va test qismlarida bir xil saqlaydi.
- Pipeline `fit(X_tr, y_tr)` da `StandardScaler`, `PCA` va `LogisticRegression` navbat bilan faqat o'qitish qismida o'rganadi. `score(X_te, y_te)` esa test qismini o'sha o'rganilgan qadamlardan o'tkazib, aniqlikni qaytaradi.
- **Kutilayotgan natija:** aniqlik 1 komponentda `0.633`, 2 da `0.907`, 4 da `0.933`, 6 da `0.993`, 10 da `0.980`, 20 da `0.973`. PCA siz 40 belgi bilan `0.973`.

Bu natijada uchta saboq bor. Juda kam komponent (1–2) sinflarni ajratadigan axborotni yo'qotadi. Foydali yo'nalishlar soniga yaqin (6) komponent eng yaxshi natija berdi: takrorlangan va shovqinli yo'nalishlar chiqarib tashlandi. Komponentlarni ko'paytirgan sari natija PCA siz modelga yaqinlashadi. Real ma'lumotda doim ham PCA aniqlikni oshiravermaydi, ko'pincha uning foydasi aniqlikni deyarli saqlagan holda o'lchamni kamaytirishda.

Bu tajribada test to'plami komponentlar sonini taqqoslash uchun ishlatildi. Haqiqiy loyihada `nc` ni tanlash 6-mavzudagidek cross-validation yoki tekshiruv to'plamida qilinadi, test esa yakuniy baho uchun qoladi.

```quiz
question: Talaba avval PCA(n_components=5).fit_transform(X) ni butun X ga qo'lladi, keyin natijani train_test_split bilan bo'lib model o'qitdi. Asosiy muammo nima?
options:
  - PCA test qatorlarini ham ko'rib o'rgangan, baho biroz optimistik bo'ladi
  - fit_transform PCA da ishlamaydi, faqat fit va transform alohida ishlaydi
  - 5 ta komponent har doim kam, kamida 95% saqlash kerak
  - train_test_split PCA natijasini bo'la olmaydi, chunki ustun nomlari yo'qolgan
answer: A
explain: PCA o'rtacha qiymat va yo'nalishlarni butun ma'lumotdan, jumladan test qismidan o'rgangan. Bu ma'lumot sizishi. To'g'ri yo'l StandardScaler va PCA ni modelga pipeline ichida ulash.
```

## Tiklash xatosi va PCA ning chegaralari

PCA bilan siqilgan ma'lumotdan asl o'lchovga qaytish mumkin: `pca.inverse_transform(Z)`. Tashlab yuborilgan komponentlar qaytmaydi, shuning uchun tiklangan ma'lumot asliga faqat yaqin bo'ladi. Ularning farqi **tiklash xatosi**:

**Tiklash xatosi = o'rtacha (X − X_tiklangan)²**

Ishga tushirishdan oldin taxmin qiling: tiklash xatosi va yo'qotilgan dispersiya ulushi (1 − saqlangan ulush) qanday bog'langan?

```python try
import mlab
import numpy as np
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

df = mlab.load("digits")
X = StandardScaler().fit_transform(df.drop(columns="digit"))
for nc in (2, 10, 40):
    pca = PCA(n_components=nc, svd_solver="full").fit(X)
    X_tiklangan = pca.inverse_transform(pca.transform(X))
    xato = np.mean((X - X_tiklangan) ** 2)
    print(f"{nc:>2} komponent | tiklash xatosi: {xato:.3f} | yo'qotilgan dispersiya ulushi: {1 - pca.explained_variance_ratio_.sum():.3f}")
```

**Kod izohi:**
- `pca.transform(X)` 64 ustunni `nc` taga siqadi, `inverse_transform` esa ularni yana 64 ustunga qaytaradi.
- `np.mean((X - X_tiklangan) ** 2)` barcha kataklar bo'yicha o'rtacha kvadratik farq.
- **Kutilayotgan natija:** 2 komponentda xato `0.747`, yo'qotilgan ulush `0.784`; 10 da `0.392` va `0.411`; 40 da `0.047` va `0.049`.

Ikki son bir xil narsaning ikki ko'rinishi: tiklash xatosi aynan tashlab yuborilgan dispersiya. Ular orasidagi kichik farq shundan: digits da 3 ta piksel doim nol, ularning dispersiyasi yo'q, xato esa 64 ta ustun bo'yicha o'rtachalangan (0.784 · 61 / 64 = 0.747). Amalda bu xossa **anomaliya aniqlash** uchun ishlatiladi: PCA oddiy ma'lumotda o'qitilsa, g'ayrioddiy nuqtalarning tiklash xatosi keskin katta chiqadi.

**PCA ning chegaralari.**

1. **Nishonga qaramaydi.** Eng katta dispersiya yo'nalishi sinflarni ajratadigan yo'nalish bo'lishi shart emas. Pastdagi misolda ikki belgi bir xil birlikda: birinchisi katta, lekin foydasiz tarqalgan, sinf esa faqat ikkinchi, kichik dispersiyali belgida.
2. **Faqat chiziqli.** Ma'lumot egri sirt (masalan, spiral) ustida yotsa, to'g'ri chiziqli o'qlar uni yoya olmaydi.
3. **Talqini qiyin.** Har komponent barcha asl belgilarning aralashmasi. "PC7 nimani bildiradi?" degan savolga ko'pincha aniq javob yo'q.

```python try
import numpy as np
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

rng = np.random.default_rng(1)
y = rng.integers(0, 2, 400)
X = np.column_stack([rng.normal(0, 5, 400), y * 1.0 + rng.normal(0, 0.3, 400)])
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=0, stratify=y)

pca = PCA(n_components=1, svd_solver="full").fit(X_tr)
print("PC1:", pca.components_[0].round(3), "| saqlangan ulush:", pca.explained_variance_ratio_.round(3))
ikki_belgi = make_pipeline(LogisticRegression()).fit(X_tr, y_tr)
faqat_pc1 = make_pipeline(PCA(n_components=1, svd_solver="full"), LogisticRegression()).fit(X_tr, y_tr)
print("2 belgi bilan aniqlik:", round(ikki_belgi.score(X_te, y_te), 3))
print("Faqat PC1 bilan aniqlik:", round(faqat_pc1.score(X_te, y_te), 3))
```

**Kod izohi:**
- Birinchi belgi standart og'ishi 5 bo'lgan shovqin, ikkinchisi sinfga qarab 0 yoki 1 atrofida (og'ishi 0.3). Ikkalasi bir xil birlikda bo'lgani uchun standartlashtirmaymiz.
- **Kutilayotgan natija:** PC1 `[1. -0.007]`, ya'ni deyarli faqat birinchi belgi, saqlangan ulush `[0.986]`. 2 belgi bilan aniqlik `0.96`, faqat PC1 bilan `0.57` — tanga tashlashdan biroz yaxshi.

PCA dispersiyaning 98.6% ini saqlab qoldi, lekin sinf haqidagi deyarli butun axborotni tashlab yubordi. Shuning uchun "ko'p dispersiya saqlandi" degan gap "model uchun foydali axborot saqlandi" degani emas. Komponentlar sonini doim modelning tekshiruvdagi natijasi bilan ham tekshiring.

## Amaliy topshiriqqa ko'prik: A12

A12 da sizga dataset (iris, wine yoki breast_cancer), komponentlar soni, test ulushi va `seed` beriladi. Uchta qism bor:

1. **PCA** — "Eng katta dispersiya yo'nalishi" va "64 o'lchovdan 2 o'lchovga" qadamlari. Standartlangan ma'lumotda PCA o'qitiladi, saqlangan umumiy ulush (`explained_variance_ratio_` yig'indisi) va `transform` natijasi kerak. Shartda `float(...)` talab qilinganiga e'tibor bering.
2. **95% qoidasi** — "Nechta komponent qoldirish kerak" qadami. Barcha komponentli PCA, `np.cumsum` va "kamida 95%" ni topish usuli shu qadamning qo'lda hisoblangan misolida va kodida. Natija `int` bo'lishi kerak.
3. **Aniqlikka ta'siri** — "PCA dan keyin tasniflash" qadami. Ikki pipeline: PCA siz va PCA bilan. Bo'lish `stratify=y` bilan, ikkala model aynan bir xil `X_tr`, `X_te` da baholanadi.

Shartning 1- va 2-qismlarida `StandardScaler` butun `X` ga qo'llangan. Bu yerda u faqat ma'lumotni tahlil qilish uchun, model baholanmaydi, shuning uchun sizish yo'q. 3-qismda esa model baholanadi, shuning uchun masshtablash pipeline ichida.

Qo'shimcha (challenge) qism uchun 64 o'lchovdan 2 o'lchovga qadamidagi chizish usuli kerak bo'ladi. Mustaqil topshiriqda `time.perf_counter()` ishlatiladi: u soniyalarni beradi, `fit` dan oldingi va keyingi qiymatlari ayirmasi o'qitish vaqti.

Boshlashdan oldin o'zingizni tekshiring:

- Yig'ma ulushlar `0.73, 0.96, 0.99, 1.00` bo'lsa, 95% qoidasi nechta komponentni beradi? `np.argmax` qaytargan songa nima uchun 1 qo'shiladi?
- `PCA(n_components=2)` "eng muhim 2 ta asl ustunni tanlaydi" degan gap nega noto'g'ri?
- Nega shartda `svd_solver="full"` talab qilingan?
- Iris da `n_components=1` bilan aniqlik tushib ketsa, bu kodda xato borligini bildiradimi? Oxirgi qadamdagi misolni eslang.

Topshirgandan keyingi savollar sizning datasetingiz va komponentlar soningiz haqida bo'ladi, shuning uchun natijalaringizni o'zingiz izohlay olishingiz kerak.

## Xulosa va o'z-o'zini tekshirish

**Asosiy fikrlar:**

- PCA belgilarning chiziqli kombinatsiyasi bo'lgan yangi, o'zaro perpendikulyar o'qlarni quradi. PC1 eng katta dispersiya yo'nalishi, keyingilari unga perpendikulyar.
- Barcha komponentlar umumiy dispersiyani to'liq saqlaydi. Axborot faqat oxirgi komponentlarni tashlaganda yo'qoladi va bu yo'qotish tiklash xatosiga teng.
- Turli birlikdagi belgilarda standartlashtirish shart, aks holda PCA o'lchov birliklarini aks ettiradi.
- Komponentlar sonini `np.cumsum(explained_variance_ratio_)` bilan tanlash mumkin: kamida 95% saqlaydigan eng kam son. `svd_solver="full"` natijani aniq va takrorlanadigan qiladi.
- Model bilan ishlatganda `StandardScaler` va `PCA` pipeline ichida bo'ladi, aks holda ma'lumot sizadi.
- PCA nishonga qaramaydi: ko'p dispersiya saqlanishi foydali axborot saqlanganini kafolatlamaydi.

**O'zingizni tekshiring:**

1. 100 ta belgidan 10 ta komponent 95% dispersiyani saqladi. Bu ma'lumot haqida nima deydi? Agar 95 ta komponent kerak bo'lganda-chi?
2. Hamkasbingiz PCA dan keyin aniqlik 0.97 dan 0.95 ga tushganini ko'rib, "PCA yomon" dedi. Qaysi qo'shimcha o'lchovlar (vaqt, xotira, tekshiruvdagi natija) bilan qarorni qayta ko'rib chiqasiz?
3. Wine datasetini 2D da chizish uchun PCA ishlatdingiz. Shu ikki komponentda 13-mavzudagi ierarxik klasterlashni qilsangiz, natija 13 belgidagi klasterlashdan qanday farq qilishi mumkin?

**Keyingi mavzu:** assotsiativ qoidalar. Nazoratsiz o'qitishning yana bir turi: sonli belgilar o'rniga xarid savatlari kabi tranzaksiyalar bilan ishlaymiz va qaysi mahsulotlar birga uchrashini topamiz.

**Manbalar:**

- G. James va boshq. *An Introduction to Statistical Learning*, 2-nashr, Springer, 2021 — 12.2-bo'lim (Principal Components Analysis), 6.3.1-bo'lim (Principal Components Regression).
- T. Hastie, R. Tibshirani, J. Friedman. *The Elements of Statistical Learning*, 2-nashr, Springer, 2009 — 14.5.1-bo'lim (Principal Components).
- A. Géron. *Hands-On Machine Learning*, 3-nashr, O'Reilly, 2022 — 8-bob (Dimensionality Reduction).
- scikit-learn hujjati: "Decomposing signals in components" — PCA bo'limi; `sklearn.decomposition.PCA` (svd_solver parametri).

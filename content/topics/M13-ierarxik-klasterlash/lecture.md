# Ierarxik klasterlash

## Nima uchun ierarxiya kerak?

[[k-means]] bizdan klasterlar soni `k` ni oldindan berishni talab qiladi va faqat bitta tekis bo'linish qaytaradi. Lekin ko'plab ilmiy va amaliy masalalarda obyektlar tabiiy ravishda **daraxtsimon ierarxiya** hosil qiladi: masalan, biologiyada turlar va oilalar, kutubxonada mavzu va kichik mavzular, yoki do'kondagi mahsulot toifalari.

Ierarxik [[klasterlash|clustering]] barcha darajadagi guruhlanishni bir yo'la quradi. Eng keng tarqalgan yo'nalish — **agglomerativ (pastdan yuqoriga yig'uvchi)** usul: boshida har bir nuqta alohida kichik klaster deb olinadi; har qadamda bir-biriga eng yaqin ikki klaster birlashtiriladi va bu jarayon bitta umumiy klaster qolguncha davom etadi.

## Klasterlar orasidagi masofa (linkage)

Ikki alohida nuqta orasidagi masofani bilamiz, lekin ikkita ko'p nuqtali klaster orasidagi masofa qanday hisoblanadi? Buni **linkage (bog'lash) mezoni** belgilaydi va tanlov natijaga jiddiy ta'sir qiladi:

- **single:** ikki klasterdagi eng yaqin ikki nuqta orasidagi masofa — ba'zan uzun "zanjir" shaklidagi klasterlar hosil qiladi.
- **complete:** eng uzoq ikki nuqta orasidagi masofa — ixchamroq va bir xil o'lchamli klasterlar beradi.
- **average:** barcha juftliklar orasidagi masofalarning o'rtachasi.
- **ward:** birlashtirilganda klaster ichidagi tarqoqlik ([[dispersiya|variance]]) eng kam oshadigan juftlikni tanlaydi — sonli ma'lumotlarda ko'pincha eng yaxshi boshlang'ich usul.

## Dendrogrammani chizish va o'qish

Birlashishlar tarixi [[dendrogramma|dendrogram]] deb ataladigan daraxt ko'rinishida tasvirlanadi. Vertikal o'q ikki klaster qaysi masofada birlashganini ko'rsatadi: vertikal chiziq qanchalik uzun bo'lsa, birlashayotgan guruhlar bir-biridan shunchalik farqli demakdir.

Dendrogrammani istalgan balandlikda gorizontal chiziq bilan "kesish" orqali kerakli sondagi klaster olinadi: yuqoriroqdan kessak kamroq, pastroqdan kessak ko'proq klaster chiqadi. Quyidagi kodda `wine` datasetida `ward` usuli bilan dendrogramma chizamiz:

```python try
import matplotlib.pyplot as plt
import mlab
from scipy.cluster.hierarchy import dendrogram, linkage
from sklearn.preprocessing import StandardScaler

wine = mlab.load("wine")
X = StandardScaler().fit_transform(wine.drop(columns="cultivar"))
Z = linkage(X[::4], method="ward")
dendrogram(Z, no_labels=True)
plt.ylabel("Birlashish masofasi")
plt.title("Wine dataseti uchun Ward dendrogrammasi")
```

**Kod izohi:**
- `X[::4]` — grafik chigal bo'lmasligi uchun har 4-namunani tanlab oladi; `StandardScaler` oldindan belgilarni bir masshtabga keltiradi.
- `linkage(X[::4], method="ward")` — nuqtalarni eng kichik ichki dispersiya o'sishi (`ward`) bo'yicha ketma-ket birlashtirib ierarxiya matritsasini (`Z`) qaytaradi.
- `dendrogram(Z, no_labels=True)` — birlashish tarixini daraxt shaklida chizadi; vertikal chiziq balandligi birlashish masofasini bildiradi.
- **Kutilayotgan natija:** yuqori qismida 3 ta katta shoxga ajraluvchi Ward dendrogrammasi chiqadi.

```quiz
question: Dendrogrammani balandroq joydan kesish nima beradi?
options:
  - Ko'proq klaster
  - Kamroq klaster
  - Shovqin nuqtalar
answer: B
explain: Yuqorida klasterlar ko'proq birlashgan bo'ladi, shuning uchun gorizontal kesim kamroq tarmoqni kesib o'tadi.
```

## Scikit-learn'da AgglomerativeClustering

Dendrogramma orqali maqbul klaster sonini ko'rib olgach, `scikit-learn` dagi `AgglomerativeClustering` sinfi yordamida barcha nuqtalarga klaster yorliqlarini tayinlash juda oson. `n_clusters` o'rniga `distance_threshold` (kesish balandligi) ham berish mumkin, shunda algoritm klasterlar sonini kesim chizig'iga qarab o'zi aniqlaydi.

Quyidagi kodda `wine` datasetini nav ustunini umuman ko'rsatmasdan 3 ta klasterga ajratamiz va keyin `pd.crosstab` jadvali bilan topilgan klasterlar haqiqiy navlarga qanchalik mos tushganini tekshiramiz:

```python try
import pandas as pd
import mlab
from sklearn.cluster import AgglomerativeClustering
from sklearn.preprocessing import StandardScaler

wine = mlab.load("wine")
X = StandardScaler().fit_transform(wine.drop(columns="cultivar"))
labels = AgglomerativeClustering(n_clusters=3, linkage="ward").fit_predict(X)
print("Klasterlar va haqiqiy navlar mosligi:")
print(pd.crosstab(labels, wine["cultivar"]))
```

**Kod izohi:**
- `AgglomerativeClustering(n_clusters=3, linkage="ward").fit_predict(X)` — pastdan yuqoriga ierarxik birlashtirishni 3 ta klaster qolguncha bajarib klaster yorliqlarini qaytaradi.
- `pd.crosstab(labels, wine["cultivar"])` — o'qituvchisiz topilgan klaster raqamlari va haqiqiy uzum navlari orasidagi kesishma jadvalini tuzadi.
- **Kutilayotgan natija:** har bir klaster asosan bitta haqiqiy navga mos tushadigan `3×3` jadval chiqadi.

## Turli linkage usullarini taqqoslash

Bitta datasetning o'zida `ward`, `complete`, `average` va `single` linkage usullari bir-biridan keskin farqli klasterlar berishi mumkin: masalan, `single` zanjir effekti tufayli ko'pchilik nuqtani bitta katta klasterga yig'ib qo'yishi ehtimoli bor. Nazoratsiz masalada qaysi linkage maqbul ekanini [[Silhouette koeffitsiyenti|silhouette-score]] va dendrogramma shakli orqali solishtirish eng to'g'ri amaliyotdir.

Quyidagi kodda to'rtta linkage usulini `wine` datasetida Silhouette bahosi bo'yicha solishtirib, qaysi biri eng ixcham va yaxshi ajralgan guruhlar berishini ko'ring:

```python try
import mlab
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

wine = mlab.load("wine")
X = StandardScaler().fit_transform(wine.drop(columns="cultivar"))
for usul in ("ward", "complete", "average", "single"):
    labels = AgglomerativeClustering(n_clusters=3, linkage=usul).fit_predict(X)
    print(f"linkage = {usul:<8} | Silhouette: {silhouette_score(X, labels):.3f}")
```

**Kod izohi:**
- `for usul in ("ward", "complete", "average", "single")` — klasterlar orasidagi masofani o'lchashning 4 xil qoidasini ketma-ket tekshiradi.
- `AgglomerativeClustering(n_clusters=3, linkage=usul).fit_predict(X)` — tanlangan usul bilan 3 ta klaster yorlig'ini topadi.
- `silhouette_score(X, labels)` — har usulda hosil bo'lgan klasterlar sifatini solishtirish uchun baholaydi.
- **Kutilayotgan natija:** `ward` odatda eng muvozanatli va yuqori Silhouette bahosini beradi, `single` esa zanjir effekti tufayli pastroq chiqadi.

## Afzalliklari va hisoblash narxi

Ierarxik klasterlashning eng katta afzalligi — natija **deterministik** (k-means kabi tasodifiy boshlang'ich nuqtalarga bog'liq emas) va dendrogramma klasterlar sonini vizual tanlashga yordam beradi. Shuningdek, bir marta qurilgan ierarxiyadan turli `k` lar uchun qaytadan hisoblamasdan foydalanish mumkin.

Asosiy cheklovi — **hisoblash va xotira murakkabligi**: barcha nuqta juftliklari orasidagi masofa matritsasini saqlash va yangilash kamida `O(n²)` xotira hamda vaqt talab qiladi. Shuning uchun bir necha ming qatorgacha bo'lgan datasetlarda a'lo ishlaydi, lekin yuz minglab qatorlarda k-means yoki MiniBatchKMeans afzal.

## Interaktiv tajriba: klasterlar sonini (k) tanlash va guruhlar ajralishi

Dendrogrammani turli balandliklarda kesganimizda turlicha klasterlar soni (`k`) hosil bo'ladi. Kichik `k` bir nechta yaqin to'dani birlashtirsa, juda katta `k` bitta tabiiy guruhni bo'lib yuboradi.

**Nimaga e'tibor bering:** `k` slayderini `2` dan `5` gacha o'zgartirib va qadamlarni yurgizib, tabiiy to'dalar qaysi `k` da eng mantiqiy ajralishini kuzating.

```visual
widget: kmeans-steps
title: Klasterlar soni (k) ning guruhlashga ta'siri
seed: 17
k_max: 5
```

```quiz
question: Dendrogrammani juda past balandlikda kessak (klasterlar soni k juda katta bo'lsa) nima yuz beradi?
options:
  - Barcha nuqtalar bitta klasterga birlashadi
  - Tabiiy bir guruh ham mayda bo'laklarga ajralib ketadi
  - Klasterlash natijasi o'zgarmaydi
answer: B
explain: Past kesim ko'p sonli mayda klasterlar hosil qiladi, shuning uchun dendrogrammada eng uzun vertikal sakrash joyidan kesish tavsiya etiladi.
```

## Amaliy eslatmalar va xulosa

Ierarxik klasterlashni qo'llashdan oldin uchta muhim qoidani yodda tuting: birinchidan, `ward` faqat [[Evklid masofasi|euclidean-distance]] bilan ishlaydi va barcha linkage usullari oldidan `StandardScaler` bilan [[standartlash|standardization]] zarur; ikkinchidan, `AgglomerativeClustering` da yangi nuqta uchun `.predict()` metodi yo'q (faqat `.fit_predict()`), chunki har yangi nuqta daraxtni o'zgartirishi mumkin; uchinchidan, chetlanuvchi nuqtalar `complete` va `ward` usullarida alohida kichik klaster hosil qilishi mumkin.

```quiz
question: Agglomerativ ierarxik klasterlash katta (masalan, 200 000 qatorli) datasetlarda nega kam qo'llanadi?
options:
  - U faqat matnli ustunlar bilan ishlaydi
  - Juftlik masofalari tufayli kamida O(n²) xotira va hisob vaqti talab qiladi
  - U faqat 2 ta klaster qura oladi
answer: B
explain: n = 200 000 bo'lganda juftliklar matritsasi o'nlab milliard elementga aylanadi va xotiraga sig'maydi.
```

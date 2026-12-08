# k-means va DBSCAN

## Klasterlash: javobsiz guruhlash

Shu paytgacha ko'rgan modellarimizda har bir misolning to'g'ri javobi (`y`) bor edi. [[Klasterlash (clustering)|clustering]] esa [[nazoratsiz o'qitish|unsupervised-learning]] usuli bo'lib, unda nishon ustuni berilmaydi: algoritm faqat belgilardagi o'xshashlik asosida obyektlarni tabiiy guruhlarga (klasterlarga) ajratadi.

Amaliyotda klasterlash mijozlarni xarid odatlariga ko'ra segmentlash, yangiliklarni mavzularga bo'lish, shubhali anomaliyalarni ajratish va ma'lumotlarni siqishda qo'llanadi. Tayyor "to'g'ri javob" bo'lmagani uchun natija klasterlarning ixchamligi, bir-biridan uzoqligi va soha mutaxassisi uchun ma'noliligi bilan baholanadi.

## k-means algoritmi qanday ishlaydi?

[[k-means]] — eng mashhur va tezkor klasterlash algoritmi. U oldindan berilgan `k` ta klaster markazini ([[centroid]]) topishga intiladi va to'rt oddiy qadamda ishlaydi:
1. Fazo ichida `k` ta boshlang'ich markaz tanlanadi (zamonaviy `k-means++` usuli ularni bir-biridan uzoqroq joylashtiradi).
2. Har bir nuqta o'ziga eng yaqin markazli klasterga biriktiriladi.
3. Har bir klaster markazi unga tushgan nuqtalarning o'rtacha koordinatasiga ko'chiriladi.
4. Markazlar joyidan siljimay qolguncha 2–3-qadamlar takrorlanadi.

```python try
import matplotlib.pyplot as plt
import mlab
from sklearn.cluster import KMeans

iris = mlab.load("iris")
X = iris[["petal_length", "petal_width"]]
km = KMeans(n_clusters=3, n_init=10, random_state=0).fit(X)
plt.scatter(X["petal_length"], X["petal_width"], c=km.labels_, cmap="viridis", s=18)
plt.scatter(km.cluster_centers_[:, 0], km.cluster_centers_[:, 1], marker="x", s=140, color="red", linewidths=2.5)
plt.xlabel("Gulbarg uzunligi")
plt.ylabel("Gulbarg kengligi")
plt.title("k-means (k=3) klasterlari va markazlari")
print("Markazlar:\n", km.cluster_centers_.round(2))
```

**Kod izohi:**
- `KMeans(n_clusters=3, n_init=10, random_state=0).fit(X)` — ma'lumotni 3 ta klasterga ajratadi; `n_init=10` algoritmni 10 xil boshlang'ich markazdan ishga tushirib eng yaxshisini tanlaydi.
- `km.labels_` — har bir nuqtaning klaster raqamini (`0, 1, 2`), `km.cluster_centers_` esa 3 ta klaster markazining koordinatalarini qaytaradi.
- Ikkinchi `plt.scatter(..., marker="x", color="red")` — topilgan markazlarni qizil xoch belgisi bilan ajratib ko'rsatadi.
- **Kutilayotgan natija:** uchta rangli guruh va ularning o'rtasidagi qizil markazlar grafigi hamda koordinatalari chiqadi.

## k ni tanlash: "tirsak" (Elbow) usuli

k-means ning eng muhim savoli: klasterlar soni `k` ni nechaga teng olish kerak? Buni baholash uchun [[inertia]] (klaster ichidagi masofalar kvadratlari yig'indisi) hisoblanadi. `k` oshgani sari markazlar ko'payib, inertia doim kamayib boradi (`k = n` bo'lganda inertia `0` bo'ladi).

Shuning uchun biz inertia ning eng kichigini emas, balki pasayish tezligi keskin sekinlashadigan [["tirsak" (elbow)|elbow-method]] nuqtasini qidiramiz: shu nuqtadan keyin qo'shimcha klaster qo'shish deyarli foyda bermaydi. Quyidagi grafikda `iris` uchun tirsak nuqtasini aniqlang:

```python try
import matplotlib.pyplot as plt
import mlab
from sklearn.cluster import KMeans

iris = mlab.load("iris")
X = iris[["petal_length", "petal_width"]]
ks = list(range(1, 8))
inertia = [KMeans(k, n_init=10, random_state=0).fit(X).inertia_ for k in ks]
plt.plot(ks, inertia, "o-", color="#1d4e89")
plt.xlabel("Klasterlar soni (k)")
plt.ylabel("Inertia")
plt.title("Tirsak (Elbow) usuli")
for k, val in zip(ks, inertia):
    print(f"k = {k} | inertia = {val:.1f}")
```

**Kod izohi:**
- `range(1, 8)` — `k` ni `1` dan `7` gacha sinab ko'rish uchun ro'yxat tuzadi.
- `.inertia_` — har bir nuqtaning o'z klaster markazigacha bo'lgan kvadrat masofalari yig'indisini qaytaradi.
- `plt.plot(ks, inertia, "o-")` — `k` oshgani sari inersiyaning pasayish egri chizig'ini chizadi.
- **Kutilayotgan natija:** `k = 1 → 2 → 3` da keskin pasayish, `k = 3` dan keyin esa sekinlashish ("tirsak") yaqqol ko'rinadi.

## Silhouette koeffitsiyenti

Tirsak grafigi ba'zan silliq bo'lib, aniq burilish nuqtasi ko'rinmay qolishi mumkin. Bunday paytda [[Silhouette koeffitsiyenti|silhouette-score]] yordam beradi: u har bir nuqta uchun o'z klasteri ichidagi o'rtacha masofa (`a`) bilan eng yaqin qo'shni klastergacha masofani (`b`) solishtiradi: `s = (b - a) / max(a, b)`.

Silhouette `-1` dan `+1` gacha qiymat oladi: `+1` ga yaqin — klasterlar ixcham va yaxshi ajralgan; `0` atrofida — klasterlar bir-biriga tegib turibdi; manfiy — nuqta noto'g'ri klasterga tushgan. Quyida turli `k` lar uchun Silhouette bahosini hisoblang:

```python try
import mlab
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

iris = mlab.load("iris")
X = iris[["petal_length", "petal_width"]]
for k in range(2, 6):
    labels = KMeans(k, n_init=10, random_state=0).fit_predict(X)
    print(f"k = {k} | Silhouette = {silhouette_score(X, labels):.3f}")
```

**Kod izohi:**
- `KMeans(k, ...).fit_predict(X)` — klasterlashni bajarib har nuqtaning klaster raqamini bir yo'la qaytaradi (`k >= 2` bo'lishi shart).
- `silhouette_score(X, labels)` — klasterlar ichki zichligi va o'zaro uzoqligini `-1..+1` oralig'ida baholaydi (`1` ga yaqin — eng aniq ajralish).
- **Kutilayotgan natija:** `k = 2` (ikki katta guruh) va `k = 3` da eng yuqori (`~0.66–0.76`) Silhouette baholari chiqadi.

## k-means cheklovlari va standartlash

k-means juda tez va sodda bo'lsa-da, uchta muhim cheklovi bor: birinchidan, u barcha klasterlarni taxminan **dumaloq (sferik)** va bir xil o'lchamda deb faraz qiladi; ikkinchidan, u [[Evklid masofasiga|euclidean-distance]] tayanganligi uchun belgilarni `StandardScaler` bilan [[standartlash|standardization]] shart; uchinchidan, [[chetlanuvchi|outlier]] shovqin nuqtalarni ham albatta biror klasterga kiritib, uning markazini o'ziga tortib ketadi.

Agar ma'lumotdagi klasterlar yarim oy, halqa yoki cho'ziq chiziq shaklida bo'lsa, k-means ularni to'g'ri ajrata olmaydi — bunday hollarda zichlikka asoslangan algoritm kerak bo'ladi.

## DBSCAN — zichlik bo'yicha klasterlash

[[DBSCAN|dbscan]] (Density-Based Spatial Clustering) klasterlarni shaklidan qat'i nazar **nuqtalar zich joylashgan hududlar** sifatida topadi. U ikkita parametr bilan ishlaydi: `eps` (qo'shnilik radiusi) va `min_samples` (zich yadro nuqta bo'lishi uchun `eps` radiusida kerakli eng kam nuqtalar soni).

DBSCAN ning ikki ulkan afzalligi bor: klasterlar sonini oldindan berish shart emas va siyrak joylashgan chetlanuvchi nuqtalar alohida [[shovqin|noise-point]] (`-1`) deb belgilanadi. Quyidagi misolda yarim oy shaklidagi nuqtalarda k-means va DBSCAN natijasini solishtiring:

```python try
import matplotlib.pyplot as plt
from sklearn.cluster import DBSCAN, KMeans
from sklearn.datasets import make_moons

Xm, _ = make_moons(300, noise=0.06, random_state=0)
km_labels = KMeans(2, n_init=10, random_state=0).fit_predict(Xm)
db_labels = DBSCAN(eps=0.2, min_samples=5).fit_predict(Xm)
fig, ax = plt.subplots(1, 2, figsize=(8, 3))
ax[0].scatter(Xm[:, 0], Xm[:, 1], c=km_labels, s=10)
ax[0].set_title("k-means")
ax[1].scatter(Xm[:, 0], Xm[:, 1], c=db_labels, s=10)
ax[1].set_title("DBSCAN")
print("DBSCAN yorliqlari:", sorted(set(db_labels)))
```

**Kod izohi:**
- `make_moons(300, noise=0.06, random_state=0)` — ikkita yoy shaklidagi no-sferik 300 ta nuqtani hosil qiladi.
- `DBSCAN(eps=0.2, min_samples=5).fit_predict(Xm)` — `eps` radiusida kamida 5 ta qo'shnisi bor zich hududlarni bitta klasterga birlashtiradi; shovqin nuqtalarga `-1` yorlig'ini beradi.
- `plt.subplots(1, 2, figsize=(8, 3))` — ikkala algoritm natijasini yonma-yon solishtirish uchun 2 ta panel yaratadi.
- **Kutilayotgan natija:** `k-means` yoylarni noto'g'ri to'g'ri chiziq bilan kesadi, `DBSCAN` esa ikkala yoyni aniq ajratib chiqadi.

```quiz
question: Klasterlar yarim oy shaklida va shovqin nuqtalar bor. Qaysi algoritm mosroq?
options:
  - k-means
  - DBSCAN
  - Chiziqli regressiya
answer: B
explain: DBSCAN ixtiyoriy shakldagi zich hududlarni topadi va siyrak nuqtalarni shovqin (-1) deb belgilaydi.
```

## Interaktiv tajriba: k-means klasterlash qadamma-qadam

k-means ikki oddiy bosqichni takrorlaydi: avval har bir nuqtani eng yaqin markazga (sentroidga) biriktiradi, so'ng har bir klaster markazini o'z nuqtalarining o'rtachasiga ko'chiradi.

**Nimaga e'tibor bering:** `k` klasterlar sonini o'zgartiring va **"Keyingi qadam"** tugmasini bosib, markazlar bir necha qadamda barqaror holatga kelishini hamda klaster ichidagi masofa (inersiya) qanday kamayishini kuzating.

```visual
widget: kmeans-steps
title: "k-means: markazlar siljishi (k va qadamlar)"
seed: 42
k_max: 6
```

```quiz
question: k-means algoritmida "Keyingi qadam" (iteratsiya) bajarilganda markazlar qayerga siljiydi?
options:
  - Tasodifiy yangi koordinataga
  - O'z klasteriga biriktirilgan nuqtalarning o'rtacha nuqtasiga
  - Har doim koordinata boshiga (0, 0)
answer: B
explain: Har qadamda sentroid o'z klasteridagi nuqtalarning arifmetik o'rtachasiga ko'chiriladi va markazlar to'xtaganda algoritm yakunlanadi.
```

## Qaysi algoritmni qachon tanlash kerak?

- **k-means:** katta datasetlarda tez ishlaydi, klasterlar taxminan dumaloq va taxminiy soni `k` ma'lum bo'lsa eng yaxshi birinchi tanlov.
- **DBSCAN:** klasterlar g'ayrioddiy shaklda, soni noma'lum va ma'lumotda shovqin (anomaliya) ko'p bo'lsa juda samarali. Biroq DBSCAN ning zaif tomoni — turli zichlikdagi klasterlarni bitta `eps` bilan bir vaqtda ajratish qiyin.

Ikkala algoritmda ham standartlash (`StandardScaler`) masofa aniqligi uchun birinchi bajariladigan qadamdir. Keyingi mavzuda klasterlarni daraxt shaklida quradigan ierarxik klasterlashni o'rganamiz.

```quiz
question: Silhouette koeffitsiyenti +1 ga yaqin chiqsa, bu klasterlash sifati haqida nimani anglatadi?
options:
  - Klasterlar ixcham va bir-biridan yaxshi ajralgan
  - Barcha nuqtalar noto'g'ri klasterga tushgan
  - Ma'lumotda faqat bitta klaster bor
answer: A
explain: Silhouette +1 ga yaqin bo'lsa, nuqta o'z klasteri a'zolariga juda yaqin, qo'shni klasterdan esa ancha uzoq.
```

# Ierarxik klasterlash

## Bu mavzuda nimani o'rganamiz

Kutubxonachi kitoblarni avval "fan" va "badiiy" ga ajratadi, fanni "tabiiy" va "ijtimoiy" ga, tabiiy fanlarni esa "fizika", "kimyo", "biologiya" ga. Bunda u nechta guruh bo'lishini oldindan aytmaydi: har darajada o'ziga kerakli bo'linishni oladi. Ierarxik klasterlash ham shunday ishlaydi. U bitta bo'linish emas, guruhlarning to'liq "shajarasi"ni quradi, klasterlar sonini esa siz shu shajaraga qarab tanlaysiz.

Mavzu oxirida siz quyidagilarni bajara olasiz:

1. Agglomerativ algoritm qadamlarini kichik misolda qo'lda **bajarasiz**.
2. Single, complete, average va ward linkage farqini **tushuntirasiz** va ikki klaster orasidagi masofani shu qoidalar bo'yicha **hisoblaysiz**.
3. Dendrogrammani **o'qiysiz** va uni kesib klasterlar sonini **tanlaysiz**.
4. AgglomerativeClustering natijasini silhouette, klaster o'lchamlari va crosstab bilan **baholaysiz**.
5. Ierarxik klasterlash qachon k-means yoki DBSCAN dan qulay, qachon yaramasligini hisoblash narxiga qarab **asoslaysiz**.

**Oldingi bilim:** 12-mavzu (k-means, inertia, silhouette, DBSCAN), 2-mavzu (standartlashtirish), k-NN mavzusidagi Evklid masofasi.

**Shu mavzuga bog'langan amaliy topshiriq:** bu mavzuga alohida baholanadigan topshiriq yo'q. 9-qadamdagi mustaqil mashqni bajaring: unda shu mavzuning barcha ko'nikmalari bitta datasetda tekshiriladi.

## Pastdan yuqoriga: agglomerativ g'oya

[[k-means]] da ikki noqulaylik bor edi: klasterlar soni `k` ni oldindan berish kerak, natija esa tasodifiy boshlang'ich markazlarga bog'liq. [[Ierarxik klasterlash|clustering]] bu ikkalasidan xoli. Eng ko'p ishlatiladigan turi — **agglomerativ** (agglomerative, "yig'uvchi") usul. U shunday ishlaydi:

1. Boshida har bir nuqta alohida klaster. `n` ta nuqta bo'lsa, `n` ta klaster bor.
2. Barcha klaster juftliklari orasidagi masofa hisoblanadi.
3. Eng yaqin ikki klaster birlashtiriladi va ular qaysi masofada birlashgani (**birlashish balandligi**) yozib qo'yiladi.
4. Yangi klasterdan qolganlarigacha masofa qayta hisoblanadi va 3-qadamga qaytiladi. Bitta umumiy klaster qolganda jarayon tugaydi.

Har birlashish klasterlar sonini bittaga kamaytiradi, shuning uchun `n` ta nuqtada aynan `n − 1` ta birlashish bo'ladi. Algoritmda tasodif yo'q: bir xil ma'lumot va bir xil sozlamada natija doim bir xil chiqadi.

Teskari yo'nalish ham bor: **bo'luvchi** (divisive) usul hamma nuqtadan boshlab klasterni ketma-ket ikkiga bo'ladi. Amalda u kamroq ishlatiladi, scikit-learn va SciPy ham asosan agglomerativ usulni beradi. Biz ham shunga to'xtalamiz.

```quiz
question: Agglomerativ klasterlash 10 ta nuqtadan boshlab bitta klaster qolguncha necha marta birlashtirish bajaradi?
options:
  - "10"
  - "45"
  - "9"
  - "5"
answer: C
explain: Har birlashish klasterlar sonini bittaga kamaytiradi, 10 dan 1 ga tushish uchun 9 qadam kerak. 45 bu juftliklar soni (10·9/2), birlashishlar soni emas.
```

## Qo'lda birlashtirish: beshta nuqta

Algoritmni qo'lda bajarib ko'ramiz. Bitta belgili beshta nuqta olamiz: A = 1, B = 2, C = 6, D = 8, E = 15. Bitta belgida [[Evklid masofasi|euclidean-distance]] oddiy ayirma moduli `|x − y|` ga teng. Barcha 10 ta juftlik masofasi:

- A–B = 1, A–C = 5, A–D = 7, A–E = 14
- B–C = 4, B–D = 6, B–E = 13
- C–D = 2, C–E = 9, D–E = 7

Ikki klaster orasidagi masofa sifatida avval ularning **eng yaqin** nuqtalari orasidagi masofani olamiz (bu `single` qoidasi, keyingi qadamda batafsil).

1. Eng kichik masofa A–B = 1. {A, B} birlashadi, balandlik **1**.
2. Endi {A, B}–C = min(5, 4) = 4, {A, B}–D = min(7, 6) = 6, C–D = 2, D–E = 7. Eng kichigi C–D = 2. {C, D} birlashadi, balandlik **2**.
3. {A, B}–{C, D} = min(5, 7, 4, 6) = 4, {C, D}–E = min(9, 7) = 7, {A, B}–E = min(14, 13) = 13. {A, B, C, D} birlashadi, balandlik **4**.
4. Oxirgi birlashish {A, B, C, D}–E = min(14, 13, 9, 7) = 7, balandlik **7**.

Endi klasterlar orasidagi masofani **eng uzoq** nuqtalar bo'yicha (`complete`) hisoblasak, 1- va 2-qadamlar o'zgarmaydi, lekin 3-qadamda {A, B}–{C, D} = max(5, 7, 4, 6) = 7 bo'ladi, oxirgi birlashish esa max(14, 13, 9, 7) = 14 da. **O'rtacha** masofada (`average`) 3-qadam (5 + 7 + 4 + 6) / 4 = 5.5 da, oxirgisi (14 + 13 + 9 + 7) / 4 = 10.75 da.

Ishga tushirishdan oldin taxmin qiling: SciPy uchala qoida uchun qanday birlashish balandliklarini chiqaradi?

```python try
import matplotlib.pyplot as plt
import numpy as np
from scipy.cluster.hierarchy import dendrogram, linkage

X = np.array([[1], [2], [6], [8], [15]])
for usul in ("single", "complete", "average"):
    Z = linkage(X, method=usul)
    print(f"{usul:<8} | balandliklar: {Z[:, 2].tolist()}")
Z = linkage(X, method="single")
print(Z)
dendrogram(Z, labels=["A", "B", "C", "D", "E"])
plt.ylabel("Birlashish balandligi")
plt.title("Single linkage, besh nuqta")
```

**Kod izohi:**
- `linkage(X, method=...)` barcha `n − 1` ta birlashishni bajarib, `Z` matritsasini qaytaradi. Uning har qatori bitta birlashish: `[1-klaster raqami, 2-klaster raqami, balandlik, yangi klasterdagi nuqtalar soni]`.
- Dastlabki nuqtalar 0..4 raqamlanadi. Har yangi klaster navbatdagi raqamni oladi: birinchi birlashish natijasi 5, ikkinchisi 6 va hokazo. Shuning uchun uchinchi qator `[5, 6, 4, 4]` "{A, B} va {C, D} 4 balandlikda birlashdi" deb o'qiladi.
- `dendrogram(Z, labels=...)` shu birlashishlar tarixini daraxt ko'rinishida chizadi.
- **Kutilayotgan natija:** balandliklar `single` uchun `[1.0, 2.0, 4.0, 7.0]`, `complete` uchun `[1.0, 2.0, 7.0, 14.0]`, `average` uchun `[1.0, 2.0, 5.5, 10.75]`. Bu qo'lda hisoblangan sonlar bilan aynan bir xil. `Z` ning oxirgi qatori `[4, 7, 7, 5]`: E nuqtasi (4) va to'rt nuqtali klaster (7) 7 balandlikda birlashib, 5 nuqtali umumiy klasterni hosil qildi.

Bu misolda uchala qoidada birlashish tartibi bir xil chiqdi, faqat balandliklar farq qildi. Kattaroq ma'lumotda esa tartib ham, demak klasterlarning o'zi ham o'zgaradi.

## Linkage: ikki klaster orasidagi masofa

Ikki nuqta orasidagi masofani bilamiz. Ikki **klaster** orasidagi masofani esa **linkage** (bog'lash) qoidasi belgilaydi. `P` va `Q` klasterlari uchun:

- **single:** d(P, Q) = min d(p, q) — eng yaqin ikki nuqta. Cho'zinchoq, egri shakldagi klasterlarni yaxshi ushlaydi, lekin ikki guruh orasida bir nechta "ko'prik" nuqta bo'lsa, ularni zanjirdek ulab, bitta klasterga qo'shib yuboradi (**zanjir effekti**).
- **complete:** d(P, Q) = max d(p, q) — eng uzoq ikki nuqta. Ixcham, diametri kichik klasterlar beradi. [[Chetlanuvchi|outlier]] nuqtalarga sezgir, chunki bitta uzoq nuqta butun klaster masofasini oshiradi.
- **average:** d(P, Q) = (1 / (|P| · |Q|)) · Σ Σ d(p, q) — barcha `|P| · |Q|` juftlik masofalarining o'rtachasi. Single va complete orasidagi murosa.
- **ward:** ikki klaster birlashganda klaster ichidagi kvadratik og'ishlar yig'indisi (SSE, 12-mavzudagi [[inertia]] bilan bir xil g'oya) qanchaga oshishini o'lchaydi: ΔSSE = (|P| · |Q| / (|P| + |Q|)) · ‖μP − μQ‖², bu yerda μ — klaster [[markazi|centroid]]. Har qadamda inertiani eng kam oshiradigan juftlik birlashadi, shuning uchun ward k-means ga o'xshash yumaloq, o'lchami yaqin klasterlar beradi. U faqat Evklid masofasi bilan ishlaydi.

**Qo'lda ward.** Oldingi misoldagi {A, B} (markaz 1.5) va {C, D} (markaz 7): ΔSSE = (2 · 2 / 4) · (7 − 1.5)² = 1 · 30.25 = 30.25. SciPy dendrogrammada ward uchun √(2 · ΔSSE) = √60.5 ≈ 7.78 balandlikni chizadi. Bu shunchaki masshtab: tartib va klasterlar o'zgarmaydi.

Linkage tanlovi klaster **shakli** haqidagi farazdir. Buni ikki "yarim oy" shaklidagi sun'iy ma'lumotda ko'raylik. Ishga tushirishdan oldin taxmin qiling: to'rt usuldan qaysi biri ikki yarim oyni to'g'ri ajratadi?

```python try
import numpy as np
from sklearn.cluster import AgglomerativeClustering
from sklearn.datasets import make_moons
from sklearn.metrics import silhouette_score

X, y = make_moons(n_samples=200, noise=0.05, random_state=0)
for usul in ("ward", "complete", "average", "single"):
    labels = AgglomerativeClustering(n_clusters=2, linkage=usul).fit_predict(X)
    moslik = max((labels == y).mean(), (labels != y).mean())
    print(f"{usul:<8} | o'lchamlar: {np.bincount(labels)} | moslik: {moslik:.3f} | silhouette: {silhouette_score(X, labels):.3f}")
```

**Kod izohi:**
- `make_moons` bir-biriga kirib turgan ikki yarim oy shaklidagi 200 ta nuqta yaratadi, `y` — haqiqiy guruh (faqat tekshirish uchun, klasterlashga berilmaydi).
- Klaster raqamlari ixtiyoriy: 0 va 1 almashib qolishi mumkin. Shuning uchun `moslik` ikki variantning kattasini oladi.
- `np.bincount(labels)` har klasterdagi nuqtalar sonini beradi.
- **Kutilayotgan natija:** ward, complete va average `0.830` moslik beradi (har biri yarim oylarni ko'ndalang kesib tashlaydi), single esa `1.000`: o'lchamlar `[100 100]`, ikkala yarim oy to'liq to'g'ri ajratilgan. Silhouette esa aksincha: single eng past `0.326`, complete eng yuqori `0.476`.

Silhouette yumaloq, ixcham klasterlarni yuqori baholaydi. Shakli egri bo'lgan to'g'ri klasterlarga u past baho berishi mumkin. Bu haqda 7-qadamda yana gaplashamiz.

```quiz
question: P = {0, 3} va Q = {5, 9} klasterlari (bitta belgili nuqtalar) uchun complete linkage masofasi qancha?
options:
  - "2"
  - "5.5"
  - "6"
  - "9"
answer: D
explain: Complete eng uzoq juftlikni oladi, bu 0 va 9, masofa 9. 2 bu single (3 va 5), 5.5 bu average (5, 9, 2, 6 ning o'rtachasi), 6 esa tasodifiy juftlik (3 va 9).
```

## Dendrogrammani o'qish va kesish

[[Dendrogramma|dendrogram]] birlashishlar tarixining rasmi. Pastda barglar — alohida nuqtalar. Ikki shoxni ulovchi gorizontal chiziq ular birlashgan joy, uning vertikal o'qdagi balandligi esa birlashish masofasi. Uzun vertikal chiziq "bu ikki guruh bir-biridan uzoq, ularni birlashtirish qimmatga tushdi" degani.

Klasterlar sonini tanlash uchun dendrogrammani biror `h` balandlikda gorizontal chiziq bilan **kesamiz**. Chiziq nechta vertikal shoxni kesib o'tsa, shuncha klaster chiqadi. Balandroqdan kesilsa kamroq, pastroqdan kesilsa ko'proq klaster olinadi.

Qayerdan kesish kerak? Amaliy qoida: ketma-ket birlashish balandliklari orasidagi **eng katta sakrash** joyidan. Sakrash katta bo'lsa, undan keyingi birlashish bir-biriga o'xshamagan guruhlarni majburan qo'shmoqda.

Wine datasetida (13 ta kimyoviy belgi, 178 ta vino) ward dendrogrammasini quramiz. Ishga tushirishdan oldin taxmin qiling: eng katta sakrash nechta klaster qoldiradi?

```python try
import matplotlib.pyplot as plt
import mlab
import numpy as np
from scipy.cluster.hierarchy import dendrogram, fcluster, linkage
from sklearn.preprocessing import StandardScaler

wine = mlab.load("wine")
X = StandardScaler().fit_transform(wine.drop(columns="cultivar"))
Z = linkage(X, method="ward")
print("Oxirgi 5 ta balandlik:", Z[-5:, 2].round(2))
print("Sakrashlar:", np.diff(Z[-5:, 2]).round(2))
labels = fcluster(Z, t=20, criterion="distance")
print("20 balandlikda kesish, klaster o'lchamlari:", np.bincount(labels)[1:])

dendrogram(Z, truncate_mode="lastp", p=15)
plt.axhline(20, color="red", linestyle="--")
plt.ylabel("Birlashish balandligi (ward)")
plt.title("Wine, ward dendrogrammasi")
```

**Kod izohi:**
- `cultivar` ustuni (haqiqiy nav) olib tashlanadi: klasterlash javobni ko'rmaydi. `StandardScaler` shart, aks holda yuzlab birlikdagi `proline` masofani yolg'iz o'zi belgilab qo'yadi.
- `Z[-5:, 2]` oxirgi beshta birlashish balandligi, `np.diff` ketma-ket balandliklar ayirmasi, ya'ni sakrashlar.
- `fcluster(Z, t=20, criterion="distance")` dendrogrammani 20 balandlikda kesib, har nuqtaga klaster raqamini (1 dan boshlab) beradi. `criterion="maxclust"` bilan esa `t` klasterlar sonini bildiradi.
- `truncate_mode="lastp", p=15` faqat oxirgi 15 ta shoxni chizadi, 178 ta barg chigal bo'lmasligi uchun.
- **Kutilayotgan natija:** oxirgi balandliklar `[11.72 12.23 12.57 27.65 35.4]`, sakrashlar `[0.51 0.34 15.08 7.75]`. Eng katta sakrash 12.57 dan 27.65 ga. 20 balandlikda kesish 3 ta klaster beradi, o'lchamlari `[56 64 58]`.

Eng katta sakrashdan keyin ikki birlashish qolgan (27.65 va 35.4). Shu ikkisini bajarmasak, 3 ta klaster qoladi. Ma'lumotda 3 ta nav borligini bilmasak ham, dendrogramma aynan shu sonni ko'rsatdi.

```quiz
question: Oxirgi beshta birlashish balandligi 3.1, 3.4, 3.9, 9.8, 11.2. Dendrogrammani eng katta sakrash joyidan kessangiz nechta klaster olasiz?
options:
  - "2"
  - "3"
  - "4"
  - "5"
answer: B
explain: Eng katta sakrash 3.9 dan 9.8 ga. Kesim shu oraliqda bo'lsa, oxirgi ikki birlashish (9.8 va 11.2) bajarilmaydi, demak 1 + 2 = 3 klaster qoladi. 2 javobi faqat oxirgi birlashishni bekor qilganda chiqadi.
```

## Scikit-learn: AgglomerativeClustering

SciPy dendrogramma chizish uchun qulay. Klaster yorliqlarini boshqa scikit-learn vositalari bilan birga ishlatish uchun esa `AgglomerativeClustering` sinfi bor. Asosiy parametrlari:

- `n_clusters` — nechta klaster kerak. Yoki uning o'rniga `n_clusters=None` va `distance_threshold` (kesish balandligi) beriladi, shunda klasterlar sonini algoritm o'zi topadi va `n_clusters_` atributiga yozadi.
- `linkage` — `"ward"` (standart), `"complete"`, `"average"`, `"single"`.
- `metric` — masofa turi. Ward uchun faqat `"euclidean"`.

Bitta muhim farq: k-means dan farqli ravishda `AgglomerativeClustering` da `.predict()` yo'q, faqat `.fit_predict()`. Yangi nuqta kelsa, u daraxtni o'zgartirishi mumkin, shuning uchun uni tayyor daraxtga "joylash" usuli aniqlanmagan.

Klasterlash nazoratsiz, lekin wine da haqiqiy navlar ma'lum. Shu imkoniyatdan foydalanib, topilgan klasterlar navlarga qanchalik mos ekanini `pd.crosstab` bilan tekshiramiz.

```python try
import mlab
import pandas as pd
from sklearn.cluster import AgglomerativeClustering
from sklearn.preprocessing import StandardScaler

wine = mlab.load("wine")
X = StandardScaler().fit_transform(wine.drop(columns="cultivar"))

model = AgglomerativeClustering(n_clusters=None, distance_threshold=20, linkage="ward").fit(X)
print("distance_threshold=20 bilan klasterlar soni:", model.n_clusters_)

labels = AgglomerativeClustering(n_clusters=3, linkage="ward").fit_predict(X)
jadval = pd.crosstab(labels, wine["cultivar"])
print(jadval)
print("Klasterdagi ko'pchilik navga mos vinolar:", jadval.max(axis=1).sum(), "/", len(labels))
```

**Kod izohi:**
- Birinchi model klasterlar sonini bermaydi, faqat kesish balandligini beradi. `fit` dan keyin topilgan son `n_clusters_` da.
- `pd.crosstab(labels, wine["cultivar"])` qatorlari klasterlar, ustunlari navlar bo'lgan sanoq jadvali.
- `jadval.max(axis=1).sum()` har klasterdagi eng ko'p uchragan navni sanab qo'shadi: shuncha vino o'z klasterining "asosiy" naviga to'g'ri tushgan.
- **Kutilayotgan natija:** `distance_threshold=20` bilan `3` ta klaster (SciPy dagi kesim bilan bir xil). Jadvalda 0-klaster 58 ta `class_1`, 1-klaster 48 ta `class_2` va 8 ta `class_1`, 2-klaster 59 ta `class_0` va 5 ta `class_1`. Ko'pchilik navga mos vinolar `165 / 178`.

Klaster raqamlari (0, 1, 2) navlar nomi bilan bog'liq emas: 2-klaster `class_0` ga mos tushishi tabiiy. Xatolarning hammasi `class_1` dan: bu nav kimyoviy jihatdan qolgan ikkalasining o'rtasida turadi.

## Linkage usullarini taqqoslash

Endi to'rt usulni wine da solishtiramiz. 12-mavzudagi [[silhouette|silhouette-score]] bahosini hisoblaymiz va klaster o'lchamlarini ham chiqaramiz. Ishga tushirishdan oldin taxmin qiling: silhouette eng past chiqqan usul eng yomon klasterlashmi?

```python try
import mlab
import numpy as np
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

wine = mlab.load("wine")
X = StandardScaler().fit_transform(wine.drop(columns="cultivar"))
for usul in ("ward", "complete", "average", "single"):
    labels = AgglomerativeClustering(n_clusters=3, linkage=usul).fit_predict(X)
    olcham = sorted(np.bincount(labels).tolist(), reverse=True)
    print(f"{usul:<8} | silhouette: {silhouette_score(X, labels):.3f} | o'lchamlar: {olcham}")
```

**Kod izohi:**
- Har usul bilan 3 ta klaster topiladi. `sorted(..., reverse=True)` o'lchamlarni kamayish tartibida chiqaradi, solishtirish oson bo'lishi uchun.
- **Kutilayotgan natija:** ward `0.277`, o'lchamlar `[64, 58, 56]`; complete `0.204`, `[69, 58, 51]`; average `0.158`, `[174, 3, 1]`; single `0.183`, `[174, 3, 1]`.

Natijani diqqat bilan o'qing. Single ning silhouette bahosi average nikidan **yuqori** (0.183 > 0.158), lekin ikkalasi ham amalda yaroqsiz: 178 ta vinodan 174 tasi bitta klasterda, qolgan "klasterlar" esa 3 ta va 1 ta chetlanuvchi nuqta. Silhouette bunday buzilishni o'zi aytmaydi, uni faqat o'lchamlarga qarab ko'rasiz. Yarim oylar misolida esa teskari holat bo'lgan: eng to'g'ri usul (single) eng past silhouette olgan edi.

Bundan uchta amaliy qoida chiqadi:

1. Silhouette bilan birga doim klaster o'lchamlarini chiqaring. Bitta ulkan klaster va bir nechta mayda klaster deyarli har doim muammo belgisi.
2. Shakli yumaloq, belgilari sonli ma'lumotda ward dan boshlang. Bu yerda u eng yuqori silhouette va eng muvozanatli o'lchamlarni berdi (taqqoslash uchun, `KMeans(3, n_init=10, random_state=0)` shu ma'lumotda 0.285 beradi).
3. Klasterlar egri yoki cho'zinchoq deb gumon qilsangiz, single ni sinab ko'ring, lekin natijani silhouette bilan emas, vizual tekshiruv yoki ma'lum yorliqlar bilan baholang.

```quiz
question: Wine da single linkage silhouette 0.183, average esa 0.158 berdi, ikkalasida ham o'lchamlar [174, 3, 1]. Qaysi xulosa to'g'ri?
options:
  - Single average dan yaxshiroq, chunki silhouette yuqori
  - Ikkala usul ham ma'lumotni foydali guruhlarga ajratmagan, deyarli hamma nuqta bitta klasterda
  - Wine da faqat bitta tabiiy klaster bor, shuning uchun 174 ta nuqta birlashgan
  - Silhouette ni 4 xonagacha yaxlitlasak, farq yo'qoladi va usullar teng bo'ladi
answer: B
explain: Farq silhouette da emas, o'lchamlarda. Ward bir xil ma'lumotda 64, 58, 56 ga ajratgan, demak tabiiy guruhlar bor. Single va average esa chetlanuvchi nuqtalarni alohida klaster qilib, qolganini zanjirdek bitta klasterga yig'gan.
```

## Afzalliklar, cheklovlar va hisoblash narxi

**Afzalliklari:**

- Klasterlar sonini oldindan berish shart emas: dendrogramma uni tanlashga yordam beradi.
- Natija deterministik: tasodifiy boshlanish yo'q, `random_state` kerak emas.
- Bitta daraxtdan turli `k` lar uchun qayta hisoblamasdan klaster olish mumkin: faqat kesish balandligi o'zgaradi.
- Ierarxiyaning o'zi ma'lumot beradi: qaysi guruhlar bir-biriga yaqin, qaysilari uzoq.

**Cheklovlari:**

- **Xotira va vaqt.** Algoritm barcha juftlik masofalarini saqlaydi: n · (n − 1) / 2 ta son. n = 5 000 da bu 12.5 million son, har biri 8 bayt bo'lsa ~100 MB. n = 200 000 da esa ~2 · 10¹⁰ son, ya'ni ~160 GB. Vaqt ham kamida n² ga proporsional o'sadi: nuqtalar 2 barobar ko'paysa, ish kamida 4 barobar ko'payadi. Shuning uchun ierarxik klasterlash bir necha ming qatorgacha qulay, katta ma'lumotda k-means (yoki uning MiniBatchKMeans varianti) ishlatiladi.
- **Ochko'z qarorlar.** Birlashish bekor qilinmaydi. Erta qadamda noto'g'ri birlashgan ikki nuqta oxirigacha birga qoladi.
- **Yangi nuqta uchun predict yo'q.** Yangi ma'lumot kelsa, butun daraxtni qayta qurish kerak.
- **Masshtabga sezgir.** Masofaga tayanadigan barcha usullar kabi belgilarni [[standartlashtirish|standardization]] shart.

**Uch usulni qachon tanlash kerak:**

1. **k-means** — katta ma'lumot, yumaloq va o'lchami yaqin klasterlar, `k` taxminan ma'lum.
2. [[DBSCAN|dbscan]] — ixtiyoriy shakldagi klasterlar, shovqin nuqtalarni alohida ajratish kerak, `k` noma'lum.
3. **Ierarxik** — o'rtacha hajmdagi ma'lumot (bir necha minggacha), `k` noma'lum, guruhlar orasidagi ierarxiya ham qiziq (masalan, mijozlar segmentlari va ularning kichik segmentlari).

```quiz
question: Ierarxik klasterlash 2 000 ta nuqtada 1 soniya ishladi. Taxminan qancha vaqt kutasiz, agar nuqtalar 8 000 ta bo'lsa?
options:
  - Taxminan 4 soniya, chunki nuqtalar 4 barobar ko'paydi
  - Taxminan 16 soniya yoki undan ko'p, chunki ish kamida n² ga proporsional
  - Taxminan 1 soniya, chunki dendrogramma bir marta quriladi
  - Taxminan 8 soniya, chunki har nuqta 8 ta qo'shni bilan solishtiriladi
answer: B
explain: Juftliklar soni n² ga proporsional. n 4 barobar oshsa, juftliklar 16 barobar ko'payadi. 4 soniya javobi vaqt n ga chiziqli bog'liq deb o'ylashdan kelib chiqadi, bu k-means ning bitta iteratsiyasiga xos.
```

## Mustaqil mashq: iris gullari ierarxiyasi

Bu mavzuga baholanadigan topshiriq yo'q, lekin quyidagi mashqni o'zingiz bajaring. U shu mavzuning har bir qadamini bitta datasetda takrorlaydi. Iris datasetida 150 ta gul, 4 ta belgi (`sepal_length`, `sepal_width`, `petal_length`, `petal_width`) va `species` ustuni (3 ta tur) bor.

1. **Tayyorlash** (3- va 5-qadamlar). `mlab.load("iris")` dan `species` ni olib tashlang va belgilarni standartlashtiring.
2. **Dendrogramma** (5-qadam). Ward bilan `linkage` quring, oxirgi 5 ta balandlik va sakrashlarni chiqaring. Eng katta sakrash nechta klasterni taklif qiladi? Dendrogrammani `truncate_mode="lastp"` bilan chizib, kesish chizig'ini qo'shing.
3. **Linkage taqqoslash** (4- va 7-qadamlar). To'rt usulning har biri uchun `n_clusters=2` va `n_clusters=3` da silhouette va klaster o'lchamlarini chiqaring. Qaysi usul buzilgan (bitta ulkan va juda mayda klasterli) natija beradi?
4. **Yorliqlar bilan tekshirish** (6-qadam). Ward, `n_clusters=3` natijasini `pd.crosstab` bilan `species` ga solishtiring. Qaysi tur boshqalaridan to'liq ajraldi, qaysi ikkitasi aralashdi?

Boshlashdan oldin o'zingizni tekshiring:

- Nega `species` ustuni klasterlashga berilmaydi, lekin crosstab da ishlatiladi?
- `fcluster(Z, t=3, criterion="maxclust")` va `fcluster(Z, t=3, criterion="distance")` ning farqi nima?
- Dendrogramma 2 ta klasterni, haqiqiy turlar esa 3 tani ko'rsatsa, qaysi biri "to'g'ri"? Javobingizni ma'lumotning tuzilishi bilan asoslang.
- Silhouette eng yuqori chiqqan `k` doim eng foydali bo'lingan `k` mi? 7-qadamdagi wine natijasini eslang.

## Xulosa va o'z-o'zini tekshirish

**Asosiy fikrlar:**

- Agglomerativ klasterlash har nuqtadan alohida klaster sifatida boshlaydi va eng yaqin ikki klasterni `n − 1` marta birlashtiradi. Natija deterministik.
- Linkage ikki klaster orasidagi masofani belgilaydi: single eng yaqin, complete eng uzoq, average o'rtacha juftlik masofasi, ward esa inertia o'sishi. Tanlov klaster shakli haqidagi faraz.
- Dendrogrammada balandlik birlashish masofasi. Eng katta sakrash joyidan kesish klasterlar sonini tanlashning amaliy qoidasi.
- Silhouette ni doim klaster o'lchamlari bilan birga o'qing: [174, 3, 1] kabi buzilgan bo'linish nisbatan yaxshi baho olishi mumkin, egri shakldagi to'g'ri klasterlar esa past baho olishi mumkin.
- Algoritm kamida n² xotira va vaqt talab qiladi, shuning uchun bir necha ming qatorgacha qulay. Yangi nuqta uchun `.predict()` yo'q.
- Masofaga tayanadigan usul sifatida u standartlashtirishni talab qiladi.

**O'zingizni tekshiring:**

1. Do'kon 300 000 mijozni segmentlarga ajratmoqchi va "segmentlar ichida kichik segmentlar"ni ham ko'rmoqchi. Ierarxik klasterlashni to'g'ridan-to'g'ri qo'llash nega qiyin va qanday murosa yo'lini taklif qilasiz?
2. Dendrogrammada oxirgi birlashish balandligi qolganlaridan 10 barobar katta. Bu ma'lumot haqida nima deydi?
3. Ma'lumotda bitta uzoq chetlanuvchi nuqta bor. U single va complete linkage natijalariga qanday ta'sir qiladi?

**Keyingi mavzu:** PCA. Wine da 13 ta belgi bor va klasterlarni ko'z bilan ko'rish uchun ularni ikki o'lchovga tushirish kerak. PCA ma'lumotdagi eng ko'p o'zgaruvchanlikni saqlaydigan yangi o'qlarni topib, aynan shuni qiladi.

**Manbalar:**

- G. James va boshq. *An Introduction to Statistical Learning*, 2-nashr, Springer, 2021 — 12.4.2-bo'lim (Hierarchical Clustering).
- T. Hastie, R. Tibshirani, J. Friedman. *The Elements of Statistical Learning*, 2-nashr, Springer, 2009 — 14.3.12-bo'lim (Hierarchical Clustering).
- P.-N. Tan, M. Steinbach, A. Karpatne, V. Kumar. *Introduction to Data Mining*, 2-nashr, Pearson, 2019 — 7-bob (Cluster Analysis), agglomerative hierarchical clustering bo'limi.
- scikit-learn hujjati: "Clustering" — Hierarchical clustering bo'limi; SciPy hujjati: `scipy.cluster.hierarchy` (linkage, fcluster, dendrogram).

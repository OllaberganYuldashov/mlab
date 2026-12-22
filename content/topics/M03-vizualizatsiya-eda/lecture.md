# Vizualizatsiya va EDA

## Bu mavzuda nimani o'rganamiz

Kafe egasi "mijozlar o'rtacha soat 15:27 da keladi" degan hisobotni o'qib, shu vaqtga qo'shimcha ofitsiant chaqirdi. Ofitsiant keldi, kafe esa bo'sh edi. Hisobot noto'g'ri emas edi, faqat mijozlarning bir qismi tushlikda, qolgani kechqurun kelishini bitta son ko'rsata olmadi. Oddiy gistogramma buni bir qarashda ochib bergan bo'lardi. Model qurishdan oldin ma'lumotni sonlar va grafiklar orqali o'rganish EDA (Exploratory Data Analysis, razvedka tahlili) deyiladi.

Mavzu oxirida siz quyidagilarni bajara olasiz:

1. `describe()` va `value_counts()` natijasini o'qib, ustun taqsimoti va sinflar muvozanati haqida **xulosa chiqarasiz**.
2. `groupby` bilan guruhlar bo'yicha statistikani **hisoblaysiz** va natijani **izohlaysiz**.
3. `fig, ax = plt.subplots()` uslubida gistogramma, nuqtali va quti diagrammasini **chizasiz** hamda o'q nomlarini **qo'yasiz**.
4. Pirson korrelyatsiyasini qo'lda va kodda **hisoblaysiz**, berilgan ustun bilan eng kuchli bog'langan boshqa ustunni mutlaq qiymat bo'yicha **topasiz**.
5. Korrelyatsiya sabab-oqibatni isbotlamasligini va nochiziqli bog'liqlikni ko'rmasligini misol bilan **asoslaysiz**.

**Oldingi bilim:** 1-mavzu (DataFrame, o'rtacha va median, shart bo'yicha filtr) va 2-mavzu (standart og'ish va `ddof`, IQR qoidasi, chetlanuvchi qiymatlar).

**Shu mavzuga bog'langan amaliy topshiriq:** A03 "EDA: guruhlash, korrelyatsiya va grafik".

## Tavsifiy statistika: birinchi raqamli ko'rinish

Grafikdan oldin raqamli xulosa oling. Sonli ustunlar uchun `describe()` bitta buyruq bilan sakkizta statistikani beradi: `count` (bo'sh bo'lmagan qiymatlar soni), `mean`, `std`, `min`, `25%`, `50%` ([[median]]), `75%` va `max`. Bu yerdagi `std` pandas'ning odatiy `ddof=1` bilan hisoblangan [[standart og'ishi|standard-deviation]] ekanini 2-mavzudan bilasiz.

`describe()` natijasini o'qishda uchta narsaga qarang:

- **O'rtacha va median farqi.** O'rtacha mediandan ancha katta bo'lsa, taqsimot o'ngga cho'zilgan: bir nechta juda katta qiymat o'rtachani tortib turibdi.
- **Min va max.** Mantiqqa sig'maydigan qiymat (manfiy yosh, 1100 m² li ikki xonali kvartira) shu yerda birinchi bo'lib ko'rinadi.
- **Ustunlar shkalasi.** Bir ustun 1 atrofida, boshqasi minglarda bo'lsa, masofaga tayanadigan modellardan oldin masshtablash kerak bo'ladi.

Toifali ustun uchun `value_counts()` har bir qiymat necha marta uchraganini sanaydi. Bir sinf 95%, boshqasi 5% bo'lsa, bu [[sinflar nomutanosibligi|class-imbalance]] belgisi. Bunday holatda keyingi mavzulardagi metrikalarni tanlashda ehtiyot bo'lish kerak.

Quyida vino datasetini olamiz: 178 ta vino namunasi, 13 ta kimyoviy o'lchov va uch xil nav (`cultivar`).

```python try
import mlab

wine = mlab.load("wine")
print("O'lcham:", wine.shape)
print("Navlar:", wine["cultivar"].value_counts().sort_index().to_dict())
stat = wine[["alcohol", "magnesium", "proline"]].describe().round(1)
print(stat.loc[["mean", "50%", "std", "min", "max"]])
```

**Kod izohi:**
- `value_counts()` qiymatlarni sanaydi va eng ko'pidan boshlab saralaydi. `.sort_index()` ularni nom bo'yicha tartiblaydi, `.to_dict()` esa qisqa ko'rinishda chop etadi.
- `describe()` DataFrame qaytaradi: satrlar statistikalar, ustunlar esa belgilar. `.loc[[...]]` kerakli satrlarni tanlaydi.
- **Kutilayotgan natija:** o'lcham `(178, 14)`; navlar `class_0` — 59, `class_1` — 71, `class_2` — 48. `alcohol` uchun o'rtacha va median ikkalasi `13.0`, `magnesium` uchun `99.7` va `98.0`, `proline` uchun esa `746.9` va `673.5`. `proline` qiymatlari `278` dan `1680` gacha, `alcohol` esa `11.0` dan `14.8` gacha.

Xulosa: navlar soni bir-biriga yaqin, ya'ni sinflar muvozanatli. `alcohol` simmetrik taqsimlangan. `proline` da o'rtacha mediandan 73 birlik katta, demak o'ng tomonda katta qiymatlar "dumi" bor. Bundan tashqari, `proline` va `alcohol` shkalalari yuzlab marta farq qiladi.

```quiz
question: describe() natijasida bir ustun uchun mean = 46.2, 50% = 31.0. Bu ustun haqida eng asosli xulosa qaysi?
options:
  - Taqsimot simmetrik, chunki ikkala son ham musbat
  - Ustunda bir nechta juda katta qiymat bor va ular o'rtachani yuqoriga tortgan
  - Ustunda juda kichik qiymatlar ko'p va ular o'rtachani pastga tortgan
  - Ustunning yarmidan ko'pi 46.2 dan katta
answer: B
explain: O'rtacha mediandan katta bo'lsa, taqsimot o'ngga cho'zilgan. Yarim qiymatlar 31.0 dan kichik (median ta'rifi), shuning uchun 46.2 dan kattalar yarmidan kam.
```

## Guruhlash: groupby

Ko'p savollar "har bir guruh uchun" degan so'z bilan boshlanadi: har bir filialning o'rtacha tushumi, har bir navning o'rtacha spirt darajasi. pandas'da buning uchun `groupby` bor. U uch bosqichda ishlaydi (split-apply-combine):

1. **Ajratish** (split): jadval tanlangan ustun qiymatlari bo'yicha guruhlarga bo'linadi.
2. **Qo'llash** (apply): har bir guruhga alohida amal qo'llanadi, masalan `mean()`.
3. **Birlashtirish** (combine): natijalar bitta jadvalga yig'iladi, guruh nomlari indeksga aylanadi.

**Qo'lda hisoblaymiz.** Do'kon tarmog'ining olti kunlik tushumi (mln so'm): Chilonzor — 12, 18, 15; Yunusobod — 20, 16; Sergeli — 9. Guruh o'rtachalari: Chilonzor (12 + 18 + 15) / 3 = 15, Yunusobod (20 + 16) / 2 = 18, Sergeli 9 / 1 = 9.

Ishga tushirishdan oldin taxmin qiling: natijada guruhlar qaysi tartibda chiqadi, jadvaldagi tartibdami yoki alifbo bo'yichami?

```python try
import pandas as pd

savdo = pd.DataFrame({
    "filial": ["Chilonzor", "Yunusobod", "Chilonzor", "Sergeli", "Yunusobod", "Chilonzor"],
    "tushum": [12, 20, 18, 9, 16, 15],
    "xaridor": [40, 52, 61, 30, 45, 50],
})
ortacha = savdo.groupby("filial")["tushum"].mean()
print(ortacha)
print("Turi:", type(ortacha).__name__, "| eng yuqori:", ortacha.idxmax())
print(savdo.groupby("filial")["tushum"].agg(["count", "mean", "max"]))
```

**Kod izohi:**
- `savdo.groupby("filial")` hali hech narsa hisoblamaydi, faqat guruhlarni belgilaydi. `["tushum"]` qaysi ustun bilan ishlashni tanlaydi, `.mean()` esa har guruhning o'rtachasini hisoblaydi.
- Natija Series: indeksi filial nomlari (alifbo tartibida), qiymatlari o'rtachalar. Shuning uchun `ortacha["Sergeli"]` yoki `ortacha.idxmax()` ishlaydi. `idxmax()` eng katta qiymatning qiymatini emas, indeksini (nomini) qaytaradi.
- `.agg(["count", "mean", "max"])` bir nechta statistikani birdan hisoblaydi va DataFrame qaytaradi.
- **Kutilayotgan natija:** Chilonzor `15.0`, Sergeli `9.0`, Yunusobod `18.0`; turi `Series`, eng yuqori `Yunusobod`; `agg` jadvalida Chilonzor `3 / 15.0 / 18`, Sergeli `1 / 9.0 / 9`, Yunusobod `2 / 18.0 / 20`.

**Ko'p uchraydigan xatolar:** `count` ustuniga e'tibor bermaslik. Sergeli o'rtachasi bitta kunga asoslangan, uni uch kunlik Chilonzor bilan teng ishonch bilan solishtirib bo'lmaydi. Ikkinchi xato: `savdo.groupby("filial").mean()` deb ustun tanlamasdan yozish. Bunda barcha sonli ustunlarning o'rtachasi chiqadi va natija Series emas, DataFrame bo'ladi.

```quiz
question: df.groupby("tur")["narx"].mean() natijasi qanday obyekt?
options:
  - Indeksi tur nomlari, qiymatlari o'rtacha narxlar bo'lgan Series
  - Har bir tur uchun alohida DataFrame lardan iborat ro'yxat
  - Bitta son, ya'ni barcha narxlarning o'rtachasi
  - Ustunlari tur nomlari bo'lgan bir qatorli DataFrame
answer: A
explain: groupby guruh nomlarini indeksga aylantiradi va har guruh uchun bitta son qaytaradi. Bitta son groupby siz df["narx"].mean() natijasi bo'lardi.
```

## matplotlib bilan grafik va gistogramma

Bu kursda grafiklarni `matplotlib` kutubxonasining obyektga asoslangan uslubida chizamiz:

```python
fig, ax = plt.subplots()
```

`fig` — butun rasm (qog'oz varag'i), `ax` — undagi bitta grafik maydoni (o'qlari bilan). Keyingi barcha buyruqlar `ax` orqali beriladi: `ax.hist(...)`, `ax.set_xlabel(...)`, `ax.set_ylabel(...)`, `ax.set_title(...)`. `plt.subplots(1, 2)` bir qatorda ikkita grafik maydonini yaratadi va ularni massiv ko'rinishida qaytaradi. Bu uslubda qaysi buyruq qaysi grafikka tegishli ekani doim aniq.

[[Gistogramma|histogram]] sonli ustun qiymatlarini teng oraliqlarga (`bins`) bo'lib, har oraliqqa nechta qiymat tushganini ustun balandligi bilan ko'rsatadi. U taqsimot shaklini ochib beradi: simmetrikmi, bir tomonga cho'zilganmi, nechta cho'qqisi bor. Ikki cho'qqi ma'lumot ichida tabiati turlicha ikki guruh borligidan darak beradi.

`bins` tanlovi muhim. Juda kam oraliq tafsilotni yashiradi, juda ko'p oraliq esa har bir ustunga bir-ikki qiymat tushirib, grafikni shovqinli qiladi. Boshlash uchun 15–30 oraliq ko'pincha yaxshi ishlaydi, keyin bir nechta qiymatni sinab ko'ring.

Kirish qismidagi kafe misolini chizaylik: 500 ta tashrif vaqti, ularning bir qismi tushlik atrofida, qolgani kechqurun.

```python try
import matplotlib.pyplot as plt
import numpy as np

rng = np.random.default_rng(3)
vaqt = np.concatenate([rng.normal(13, 0.7, 300), rng.normal(19, 1.0, 200)])
print(f"O'rtacha tashrif vaqti: {vaqt.mean():.1f}")
print("15 dan 17 gacha kelganlar:", int(((vaqt >= 15) & (vaqt < 17)).sum()), "ta")

fig, axes = plt.subplots(1, 2, figsize=(9, 3.5))
for ax, bins in zip(axes, [4, 25]):
    soni, chegaralar, _ = ax.hist(vaqt, bins=bins, color="#3a6ea5", edgecolor="white")
    ax.set_xlabel("Tashrif vaqti (soat)")
    ax.set_ylabel("Tashriflar soni")
    ax.set_title(f"bins = {bins}")
    print(f"bins={bins}: ustunlar soni {len(soni)}, eng balandida {int(soni.max())} ta tashrif")
fig.tight_layout()
```

**Kod izohi:**
- `np.concatenate` ikki guruhni birlashtiradi: 13:00 atrofida 300 ta va 19:00 atrofida 200 ta tashrif.
- `plt.subplots(1, 2, figsize=(9, 3.5))` bitta rasmda ikkita grafik maydonini yaratadi, `figsize` rasm o'lchamini dyuymda beradi. `zip(axes, [4, 25])` har bir maydonni o'z `bins` qiymati bilan juftlaydi.
- `ax.hist` uchta narsa qaytaradi: har oraliqdagi qiymatlar soni, oraliq chegaralari va chizilgan ustunlar. Bizga birinchisi kerak, uchinchisini `_` ga yozib e'tiborsiz qoldiramiz.
- `fig.tight_layout()` sarlavha va o'q nomlari bir-birining ustiga chiqmasligi uchun joylashuvni tekislaydi.
- **Kutilayotgan natija:** o'rtacha `15.4`; 15 dan 17 gacha atigi `5` ta tashrif; `bins=4` da eng baland ustunda `255` ta, `bins=25` da `85` ta tashrif. Chap grafikda kechki cho'qqi ikki ustunga bo'linib, xira ko'rinadi. O'ng grafikda 13 va 19 soat atrofida ikkita aniq cho'qqi va ular orasida bo'sh "vodiy" ko'rinadi.

O'rtacha qiymat 15.4 aynan vodiyga tushdi: kafe eng bo'sh bo'lgan vaqtga. Ikki cho'qqili taqsimotda o'rtacha "odatiy" qiymatni bildirmaydi.

```quiz
question: Gistogrammada ikkita aniq cho'qqi va ular orasida chuqur vodiy ko'rindi. Eng asosli keyingi qadam qaysi?
options:
  - Ustun o'rtachasini odatiy qiymat sifatida hisobotga yozish
  - Cho'qqilar orasidagi qiymatlarni chetlanuvchi deb o'chirish
  - bins ni 3 ga tushirib, grafikni soddalashtirish
  - Ikki guruhni ajratadigan belgini qidirish va guruhlarni alohida o'rganish
answer: D
explain: Ikki cho'qqi odatda ikki xil guruh borligini bildiradi. O'rtacha vodiyga tushib, hech bir guruhni ifodalamaydi, kam bins esa cho'qqilarni yashiradi.
```

## Nuqtali diagramma: ikki belgi va sinflar

[[Nuqtali diagramma|scatter-plot]] ikki sonli belgining birgalikda qanday o'zgarishini ko'rsatadi: har nuqta bitta obyekt, x koordinatasi bir belgi, y koordinatasi ikkinchisi. Nuqtalarni nishon sinfi bo'yicha bo'yasak, sinflar shu ikki belgi bilan ajraladimi, darhol ko'rinadi.

Quyida iris gullarining gulbarg uzunligi va kengligini chizamiz. Har bir tur uchun filtr bilan alohida qism olib, uni o'z rangida chizamiz.

Ishga tushirishdan oldin taxmin qiling: uchta turdan qaysi biri boshqalaridan to'liq ajralib turadi?

```python try
import matplotlib.pyplot as plt
import mlab

df = mlab.load("iris")
fig, ax = plt.subplots(figsize=(5, 4))
for tur, rang in zip(["setosa", "versicolor", "virginica"], ["#3a6ea5", "#d9822b", "#1d6b35"]):
    qism = df[df["species"] == tur]
    ax.scatter(qism["petal_length"], qism["petal_width"], label=tur, color=rang, s=18)
    print(f"{tur}: petal_length {qism['petal_length'].min()} – {qism['petal_length'].max()}")
ax.set_xlabel("Gulbarg uzunligi (sm)")
ax.set_ylabel("Gulbarg kengligi (sm)")
ax.legend()
```

**Kod izohi:**
- `df[df["species"] == tur]` 1-mavzudagi filtr: faqat joriy tur qatorlari qoladi.
- `ax.scatter(x, y, label=..., color=..., s=18)` nuqtalarni chizadi, `s` nuqta o'lchami. `label` keyin `ax.legend()` da rang izohi sifatida chiqadi.
- **Kutilayotgan natija:** `setosa` uchun gulbarg uzunligi `1.0 – 1.9`, `versicolor` uchun `3.0 – 5.1`, `virginica` uchun `4.5 – 6.9`. Grafikda setosa pastki chapda alohida to'p bo'lib turadi, versicolor va virginica esa 4.5–5.1 sm oralig'ida bir-biriga kirishib ketadi.

Bu kuzatuv keyingi mavzular uchun muhim: setosa ni ajratish oson, versicolor va virginica ni ajratish esa qiyinroq va xatolar asosan shu chegarada bo'ladi.

## Quti diagrammasi: guruhlarni solishtirish

Bir sonli belgini bir nechta guruh bo'yicha solishtirish uchun [[quti diagrammasi|boxplot]] (box plot) qulay. Uni o'qish 2-mavzudagi IQR qoidasiga tayanadi:

- qutining pastki va yuqori cheti — Q1 va Q3, ichidagi chiziq — median;
- "mo'ylovlar" Q1 − 1.5 · IQR va Q3 + 1.5 · IQR chegaralari ichidagi eng chetki qiymatlargacha cho'ziladi;
- mo'ylovdan tashqaridagi alohida nuqtalar — ehtimoliy [[chetlanuvchi qiymatlar|outlier]].

matplotlib'da `ax.boxplot` ga har bir guruh qiymatlari ro'yxat ko'rinishida beriladi.

```python try
import matplotlib.pyplot as plt
import mlab

df = mlab.load("iris")
turlar = ["setosa", "versicolor", "virginica"]
guruhlar = [df.loc[df["species"] == t, "sepal_width"] for t in turlar]
fig, ax = plt.subplots(figsize=(5, 4))
natija = ax.boxplot(guruhlar)
ax.set_xticks([1, 2, 3], turlar)
ax.set_xlabel("Tur")
ax.set_ylabel("Kosabarg kengligi (sm)")
for t, g, nuqtalar in zip(turlar, guruhlar, natija["fliers"]):
    print(f"{t}: median {g.median()}, Q1 {g.quantile(0.25):.2f}, Q3 {g.quantile(0.75):.2f}, alohida nuqtalar {nuqtalar.get_ydata().tolist()}")
```

**Kod izohi:**
- `df.loc[shart, "sepal_width"]` filtr va ustun tanlashni bitta qadamda bajaradi. Ro'yxat generatori uchta Series yig'adi.
- `ax.boxplot(guruhlar)` har bir Series uchun bitta quti chizadi va chizilgan qismlarni lug'at ko'rinishida qaytaradi. `natija["fliers"]` mo'ylovdan tashqaridagi nuqtalar.
- `ax.set_xticks([1, 2, 3], turlar)` qutilar ostiga 1, 2, 3 raqamlari o'rniga tur nomlarini yozadi.
- **Kutilayotgan natija:** setosa — median `3.4`, Q1 `3.20`, Q3 `3.68`, alohida nuqtalar `[2.3, 4.4]`; versicolor — median `2.8`, Q1 `2.52`, Q3 `3.00`, alohida nuqta yo'q; virginica — median `3.0`, Q1 `2.80`, Q3 `3.18`, alohida nuqtalar `[2.2, 3.8, 3.8]`.

E'tibor bering: 2-mavzudagi IQR qoidasini butun `sepal_width` ustuniga, turlarga ajratmasdan qo'llasak, 4 ta shubhali qiymat chiqadi: 2.0, 4.1, 4.2 va 4.4. Guruhlab qaraganda manzara boshqacha: virginica uchun 3.8 shubhali, setosa uchun esa bu oddiy qiymat. Nima "g'ayrioddiy" ekani qaysi guruh bilan solishtirayotganingizga bog'liq.

```quiz
question: Ikki guruhning quti diagrammasida A guruhning medianasi B nikidan yuqori, lekin qutilar ko'p qismi bilan ustma-ust tushadi. Qaysi xulosa to'g'ri?
options:
  - A guruhning har bir obyekti B guruhning har bir obyektidan katta
  - Guruhlar orasida hech qanday farq yo'q, chunki qutilar kesishadi
  - A odatda kattaroq, lekin bu belgi bilan ikki guruhni to'liq ajratib bo'lmaydi
  - B guruhda chetlanuvchi qiymatlar ko'proq bo'lishi kerak
answer: C
explain: Median farqi odatiy qiymatlar farqini ko'rsatadi, qutilarning kesishishi esa ko'p obyektlar ikki guruhda o'xshash qiymat olishini bildiradi. Chetlanuvchilar haqida bu ma'lumotdan xulosa chiqmaydi.
```

## Korrelyatsiya va eng kuchli bog'liqlik

[[Pirson korrelyatsiyasi|correlation]] (r) ikki sonli belgi orasidagi **chiziqli** bog'liqlik kuchini −1 dan +1 gacha son bilan o'lchaydi:

**r = Σ (xᵢ − x̄)(yᵢ − ȳ) / √( Σ (xᵢ − x̄)² · Σ (yᵢ − ȳ)² )**

- r = +1 ga yaqin: biri oshganda ikkinchisi ham deyarli to'g'ri chiziq bo'ylab oshadi.
- r = −1 ga yaqin: biri oshganda ikkinchisi kamayadi. Bu ham **kuchli** bog'liqlik, faqat yo'nalishi teskari.
- r ≈ 0: chiziqli bog'liqlik yo'q.

Bog'liqlik **kuchi** r ning ishorasiga emas, mutlaq qiymatiga qarab baholanadi: r = −0.78 bog'liqlik r = 0.59 dan kuchliroq.

**Qo'lda hisoblaymiz.** To'rt talabaning tayyorgarlik soati va test bali: (1, 50), (2, 60), (3, 65), (4, 85). x̄ = 2.5, ȳ = 65. Farqlar: x uchun −1.5, −0.5, 0.5, 1.5; y uchun −15, −5, 0, 20.

- Ko'paytmalar yig'indisi: 22.5 + 2.5 + 0 + 30 = 55.
- Σ (x − x̄)² = 2.25 + 0.25 + 0.25 + 2.25 = 5, Σ (y − ȳ)² = 225 + 25 + 0 + 400 = 650.
- r = 55 / √(5 · 650) = 55 / 57.0 = **0.96**.

Endi 120 talabali sun'iy jadvalni olamiz: tayyorgarlik soati, kuniga telefonda o'tkazilgan vaqt, uyqu soati va test bali. Ma'lumot shunday yaratilganki, bal soatga musbat, telefonga esa manfiy bog'liq, uyquga bog'liq emas. `corr()` barcha juftliklar uchun r ni hisoblaydi, `ax.imshow` esa jadvalni rangli "issiqlik xaritasi" qilib chizadi.

Ishga tushirishdan oldin taxmin qiling: `ball` bilan eng kuchli bog'langan boshqa ustun qaysi bo'ladi?

```python try
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

rng = np.random.default_rng(5)
n = 120
soat = rng.uniform(0, 10, n)
telefon = rng.uniform(0, 8, n)
uyqu = rng.normal(7, 1, n)
ball = 50 + 2.0 * soat - 4.5 * telefon + rng.normal(0, 6, n)
talaba = pd.DataFrame({"soat": soat, "telefon": telefon, "uyqu": uyqu, "ball": ball})

korr = talaba.corr()
print(korr.round(2))
ustun = korr["ball"]
print("Ustunning o'zi bilan:", ustun["ball"])
boshqalar = ustun.drop("ball")
print("abs siz idxmax:", boshqalar.idxmax(), "| abs bilan idxmax:", boshqalar.abs().idxmax())

fig, ax = plt.subplots(figsize=(4.5, 3.8))
rasm = ax.imshow(korr, cmap="coolwarm", vmin=-1, vmax=1)
ax.set_xticks(range(4), korr.columns)
ax.set_yticks(range(4), korr.columns)
fig.colorbar(rasm, ax=ax)
```

**Kod izohi:**
- `talaba.corr()` faqat sonli ustunlar orasida Pirson korrelyatsiyasini hisoblaydi va 4 × 4 jadval qaytaradi. Diagonalda har doim 1: ustun o'zi bilan to'liq bog'langan.
- `korr["ball"]` bitta ustunni Series sifatida oladi. `.drop("ball")` ustunning o'zini (r = 1) olib tashlaydi, aks holda u doim g'olib chiqadi.
- `.abs()` manfiy r larni musbatga aylantiradi, `idxmax()` esa eng katta qiymatning nomini qaytaradi.
- `ax.imshow(korr, cmap="coolwarm", vmin=-1, vmax=1)` jadvalni rangli kataklar qilib chizadi: qizil — musbat, ko'k — manfiy bog'liqlik. `fig.colorbar` ranglar shkalasini qo'shadi.
- **Kutilayotgan natija:** `ball` qatori: soat `0.59`, telefon `-0.78`, uyqu `-0.04`. Ustunning o'zi bilan `1.0`. `abs` siz `idxmax` → `soat`, `abs` bilan → `telefon`.

**Ko'p uchraydigan xatolar:** ikkitasi kodda ko'rindi. `drop` qilinmasa, javob ustunning o'zi bo'ladi. `abs` qo'llanmasa, eng kuchli manfiy bog'liqlik e'tibordan chetda qoladi va javob noto'g'ri chiqadi. Uchinchisi: matnli ustunli jadvalga `corr()` qo'llash. Yangi pandas versiyalari xato beradi, shuning uchun avval faqat sonli ustunlarni qoldiring, masalan `df.select_dtypes("number")` bilan.

```quiz
question: y ustuni bilan korrelyatsiyalar a = 0.41, b = −0.83, c = 0.67. Mutlaq qiymat bo'yicha eng kuchli bog'langan ustun qaysi?
options:
  - c, chunki u musbat sonlar ichida eng kattasi
  - a, chunki u nolga eng yaqin va eng barqaror
  - b, chunki |−0.83| = 0.83 qolganlaridan katta
  - Aniqlab bo'lmaydi, chunki ishoralar har xil
answer: C
explain: Kuch r ning mutlaq qiymati bilan o'lchanadi. Ishora faqat yo'nalishni bildiradi, shuning uchun manfiy b eng kuchli bog'liqlik.
```

## Korrelyatsiya sabab emas

Korrelyatsiya ikki ustun birgalikda o'zgarishini aytadi, lekin **nega** o'zgarishini aytmaydi. Ikki keng tarqalgan tuzoq bor.

**Yashirin uchinchi omil.** Yozda muzqaymoq savdosi ham, suvga cho'kish hodisalari ham ko'payadi. Ular orasidagi korrelyatsiya yuqori, lekin muzqaymoq cho'kishga sabab emas: ikkalasini ham issiq havo oshiradi. Bunday omil chalkashtiruvchi omil (confounder) deyiladi. Uni tekshirishning sodda usuli — omilni "qotirib" qarash: harorat deyarli bir xil kunlarni olib, ular ichida korrelyatsiya saqlanadimi, shuni ko'rish.

**Nochiziqli bog'liqlik.** Pirson r faqat to'g'ri chiziqqa o'xshash bog'liqlikni o'lchaydi. y = x² da y butunlay x ga bog'liq, lekin x manfiy tomonda y kamayadi, musbat tomonda oshadi va r nolga teng chiqadi. r ≈ 0 "bog'liqlik yo'q" degani emas, faqat "chiziqli bog'liqlik yo'q" degani. Shuning uchun korrelyatsiya jadvaliga qo'shimcha ravishda nuqtali diagrammaga ham qarang.

```python try
import numpy as np
import pandas as pd

rng = np.random.default_rng(2)
n = 200
harorat = rng.uniform(10, 40, n)
kun = pd.DataFrame({
    "harorat": harorat,
    "muzqaymoq": 20 + 3.0 * harorat + rng.normal(0, 10, n),
    "chokish": 0.3 * harorat + rng.normal(0, 1.5, n),
})
print("muzqaymoq va cho'kish:", round(kun["muzqaymoq"].corr(kun["chokish"]), 2))
issiq = kun[(kun["harorat"] >= 30) & (kun["harorat"] < 33)]
print("Faqat 30–33 °C kunlarda:", round(issiq["muzqaymoq"].corr(issiq["chokish"]), 2), f"({len(issiq)} kun)")

x = np.linspace(-3, 3, 61)
print("x va x² korrelyatsiyasi:", round(abs(np.corrcoef(x, x ** 2)[0, 1]), 2))
```

**Kod izohi:**
- Ma'lumotda muzqaymoq ham, cho'kish ham faqat haroratdan va tasodifiy shovqindan yasalgan. Ular bir-biriga to'g'ridan-to'g'ri bog'lanmagan.
- `kun["muzqaymoq"].corr(kun["chokish"])` ikki Series orasidagi r ni hisoblaydi.
- `issiq` filtri haroratni deyarli o'zgarmas qiladi: faqat 30 dan 33 gacha bo'lgan kunlar qoladi.
- `np.corrcoef(x, x ** 2)` NumPy'da 2 × 2 korrelyatsiya matritsasini qaytaradi, `[0, 1]` undagi x va x² orasidagi r. `abs` −0.0 ko'rinishidagi yozuvni oldini oladi.
- **Kutilayotgan natija:** barcha kunlarda r `0.82`; faqat 30–33 °C kunlarda `0.09` (`23` kun); x va x² uchun `0.0`.

Harorat qotirilganda bog'liqlik deyarli yo'qoldi. Demak, 0.82 ni harorat yaratgan edi. Haqiqiy ma'lumotda sabab-oqibatni isbotlash uchun boshqariladigan tajriba yoki maxsus statistik usullar kerak. EDA esa faqat gipoteza beradi.

```quiz
question: Ma'lumotda shahardagi o't o'chiruvchilar soni va yong'in zarari orasida r = 0.85 chiqdi. Qaysi xulosa asosli?
options:
  - O't o'chiruvchilar zararni oshiradi, ularni kamaytirish kerak
  - Bog'liqlik kuchli, lekin uni yong'in kattaligi kabi uchinchi omil tushuntirishi mumkin
  - r = 0.85 sabab-oqibatni isbotlash uchun yetarli
  - Korrelyatsiya musbat bo'lgani uchun bog'liqlik tasodifiy
answer: B
explain: Katta yong'inga ko'p o't o'chiruvchi chiqadi va zarar ham katta bo'ladi. Korrelyatsiya qanchalik yuqori bo'lmasin, sababni ko'rsatmaydi.
```

## Amaliy topshiriqqa ko'prik: A03

A03 da sizga dataset, bitta sonli ustun va bitta kategorik ustun beriladi. Topshiriq uch qismdan iborat:

1. **Guruhlash** — "Guruhlash: groupby" qadami. Natija Series bo'lishi kerak: indeksi kategoriya qiymatlari, qiymatlari o'rtachalar.
2. **Korrelyatsiya** — "Korrelyatsiya va eng kuchli bog'liqlik" qadami. Javob ustun **nomi** (satr), son emas. Ustunning o'zini chiqarib tashlash va mutlaq qiymat bo'yicha solishtirishni unutmang. Korrelyatsiya faqat sonli ustunlar orasida hisoblanadi.
3. **Grafik** — "matplotlib bilan grafik va gistogramma" qadami. `fig, ax = plt.subplots()` uslubi, `ax.hist` va shartdagi `bins`, ikkala o'q nomi.

Qo'shimcha (challenge) qismi `ax.imshow` issiqlik xaritasiga, mustaqil ish esa barcha grafik turlariga tayanadi.

Boshlashdan oldin o'zingizni tekshiring:

- Sizning datasetingizda kategorik ustun matnmi yoki sonmi? `groupby` uchun bu farq qiladimi?
- `corr()` natijasidan berilgan ustunni olib, uning o'zini tashlab yuborgach, nechta qiymat qoladi?
- Eng kuchli bog'liqlik manfiy bo'lsa, sizning kodingiz uni topadimi? Buni bitta sun'iy misolda tekshirib ko'ring.
- Grafikda `ax` o'zgaruvchisi saqlanib qoladimi va ikkala o'q nomi qo'yilganmi?

Seaborn kutubxonasi tekshiruv serverida yo'q, shuning uchun faqat matplotlib ishlating. Ko'rinadigan testlar o'zgaruvchilar va turlarini tekshiradi, yakuniy ball natijangiz mustaqil hisoblangan javob bilan solishtirilgach beriladi. Topshirgandan so'ng kodingiz haqida ikkita savol beriladi.

## Xulosa va o'z-o'zini tekshirish

**Asosiy fikrlar:**

- `describe()` da o'rtacha va median farqi taqsimot shaklini, min va max mantiqsiz qiymatlarni ko'rsatadi. `value_counts()` sinflar muvozanatini tekshiradi.
- `groupby(...)[ustun].mean()` guruh nomlari indeksda bo'lgan Series qaytaradi. Guruhdagi obyektlar sonini (`count`) ham ko'ring.
- Grafiklar `fig, ax = plt.subplots()` uslubida chiziladi, har bir grafikka o'q nomlari qo'yiladi.
- Gistogramma taqsimot shaklini ochadi. Ikki cho'qqili taqsimotda o'rtacha odatiy qiymatni bildirmaydi.
- Bog'liqlik kuchi |r| bilan o'lchanadi. Eng kuchli bog'langan boshqa ustunni topishda ustunning o'zi chiqarib tashlanadi.
- Korrelyatsiya sabab emas va faqat chiziqli bog'liqlikni o'lchaydi.

**EDA tartibi (har bir yangi datasetda):** o'lcham, ustun turlari va bo'sh kataklar → nishon taqsimoti → asosiy belgilar gistogrammasi va quti diagrammasi → guruhlar bo'yicha statistika → korrelyatsiya jadvali va eng kuchli juftliklarning nuqtali diagrammasi → yozma xulosalar.

**O'zingizni tekshiring:**

1. Mahalladagi uylarning narxlari ustunida o'rtacha median dan 40% katta chiqdi. Gistogramma qanday ko'rinishini taxmin qiling va bunday ustunda bo'sh kataklarni nima bilan to'ldirasiz?
2. `df.groupby("viloyat")["daromad"].mean()` natijasida bitta viloyat birinchi o'rinda chiqdi, lekin unda atigi 2 ta kuzatuv bor. Bu natijaga qanchalik ishonasiz va yana nimani tekshirasiz?
3. Ikki belgi orasida r = 0.02 chiqdi. "Bu belgilar bog'liq emas" deyish uchun yana nima qilish kerak?

**Keyingi mavzu:** regressiya. EDA da ko'rgan chiziqli bog'liqlikni endi model sifatida yozamiz: chiziqning qiyaligi va siljishini ma'lumotdan topamiz va bashorat sifatini o'lchaymiz.

**Manbalar:**

- W. McKinney. *Python for Data Analysis*, 3-nashr, O'Reilly, 2022 — 9-bob ("Plotting and Visualization") va 10-bob ("Data Aggregation and Group Operations").
- J. VanderPlas. *Python Data Science Handbook*, 2-nashr, O'Reilly, 2023 — 4-bob (matplotlib).
- D. Freedman, R. Pisani, R. Purves. *Statistics*, 4-nashr, W. W. Norton, 2007 — 8–9-boblar (korrelyatsiya).
- matplotlib hujjati: "Quick start guide" (Figure va Axes, obyektga asoslangan uslub).

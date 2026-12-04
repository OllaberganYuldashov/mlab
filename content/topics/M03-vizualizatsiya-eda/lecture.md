# Vizualizatsiya va EDA

## EDA nima va nega muhim?

**EDA** (Exploratory Data Analysis — razvedka tahlili) — model qurishdan oldin ma'lumot bilan yaqindan tanishish bosqichi. Bu jarayonda biz ustunlarning taqsimotini, sinflar muvozanatini, belgilar orasidagi bog'liqlikni, bo'sh katakchalarni va g'ayrioddiy nuqtalarni o'rganamiz.

Raqamlardan iborat katta jadvalga qarab qonuniyatni ko'rish qiyin, lekin yaxshi chizilgan bitta grafik ko'p soatlik noto'g'ri tajribalarning oldini oladi. Masalan, ikkita ustun bir-birini aynan takrorlayotgani, bitta sinf juda kam uchrayotgani yoki ma'lumot ikki alohida guruhga ajralgani grafikda bir qarashda ko'rinadi. EDA natijalari qaysi modelni tanlash va qaysi belgilarni tayyorlash kerakligini ko'rsatib beradi.

## Tavsifiy statistika

Vizualizatsiyaga o'tishdan oldin raqamli xulosa olish yaxshi odat. Sonli ustunlar uchun `df.describe()` bitta buyruq bilan misollar soni, o'rtacha qiymat, standart og'ish, minimum, kvartillar (25%, 50% — median, 75%) va maksimumni chiqaradi. Agar o'rtacha va median bir-biridan keskin farq qilsa, demak ustunda kuchli assimetriya yoki chetlanuvchi qiymatlar bor.

Kategorik ustunlar uchun esa `value_counts()` har bir sinf necha marta uchraganini ko'rsatadi. Agar bitta sinf 95%, ikkinchisi esa 5% bo'lsa, bu **sinflar nomutanosibligi** belgisi bo'lib, keyinchalik maxsus metrika va stratifikatsiya talab qiladi.

```python try
import mlab
df = mlab.load("iris")
print("Sinflar taqsimoti:\n", df["species"].value_counts())
print("\nTavsifiy statistika:")
df.describe().round(2)
```

## Gistogramma — bitta belgi taqsimoti

**Gistogramma** sonli belgi qiymatlari qaysi oraliqlarda ko'p, qaysilarida esa kam uchrashini ustunlar ko'rinishida yaqqol ko'rsatadi. U orqali taqsimot simmetrik (qo'ng'iroqsimon) ekanini, chap yoki o'ng tomonga qiyshayganini hamda nechta cho'qqiga ega ekanini darhol aniqlash mumkin.

Agar gistogrammada ikkita aniq cho'qqi ko'rinsa, bu ma'lumot ichida ikki xil tabiatli guruh (masalan, alohida gul turi) borligiga kuchli ishora qiladi. `bins` (oraliqlar soni) parametrini juda kichik qilsak muhim tafsilotlar yo'qoladi, juda katta qilsak grafik ortiqcha shovqinli bo'lib qoladi — amaliyotda 15–30 oralig'i qulay boshlang'ich tanlov hisoblanadi.

```python try
import matplotlib.pyplot as plt
import mlab
df = mlab.load("iris")
plt.hist(df["petal_length"], bins=20, color="#3a6ea5", edgecolor="white")
plt.xlabel("Gulbarg uzunligi (sm)")
plt.ylabel("Misollar soni")
plt.title("Ikki cho'qqi — ma'lumotda aniq ajraluvchi guruh bor")
```

## Nuqtali diagramma — bog'liqlik va sinflar

Ikki sonli belgi bir-biri bilan qanday o'zgarishini ko'rish uchun **nuqtali diagramma (scatter plot)** ishlatiladi. Har bir nuqta bitta misolga, uning `x` va `y` koordinatalari esa ikki belgiga mos keladi. Agar nuqtalarni nishon sinfiga qarab turli ranglar bilan bo'yasak, sinflar shu ikki belgi bo'yicha oson ajraladimi-yo'qmi darhol ko'rinadi.

Quyidagi misolda `iris` gullarining gulbarg uzunligi va kengligini chizamiz. E'tibor bering: `setosa` turi boshqa ikki turdan yaqqol ajralib turadi, `versicolor` va `virginica` chegarasida esa biroz yaqinlik bor. Bunday kuzatuv qaysi belgilar eng foydali ekanini oldindan aytib beradi.

```python try
import matplotlib.pyplot as plt
import mlab
df = mlab.load("iris")
for tur, rang in zip(["setosa", "versicolor", "virginica"], ["#3a6ea5", "#d9822b", "#1d6b35"]):
    qism = df[df["species"] == tur]
    plt.scatter(qism["petal_length"], qism["petal_width"], label=tur, color=rang, s=18)
plt.xlabel("Gulbarg uzunligi (sm)")
plt.ylabel("Gulbarg kengligi (sm)")
plt.title("Gulbarg o'lchamlari bo'yicha sinflar ajralishi")
plt.legend()
```

## Korrelyatsiya tahlili

**Korrelyatsiya koeffitsiyenti** `-1` dan `+1` gacha qiymat olib, ikki sonli belgi orasidagi **chiziqli** bog'liqlik kuchini o'lchaydi. `+1` ga yaqin qiymat ikkala belgi birgalikda oshishini, `-1` ga yaqin qiymat esa biri oshganda ikkinchisi kamayishini bildiradi. `0` atrofidagi qiymat chiziqli bog'liqlik yo'qligini ko'rsatadi.

Biroq ikkita muhim ogohlantirishni unutmang: birinchidan, korrelyatsiya `0` bo'lsa ham belgilar orasida kuchli **nochiziqli** bog'liqlik (masalan, parabola `y = x²`) bo'lishi mumkin. Ikkinchidan, yuqori korrelyatsiya hech qachon avtomatik ravishda sabab-oqibat aloqasini isbotlamaydi — ikkala belgi uchinchi bir yashirin omilga bog'liq bo'lishi mumkin.

```python try
import mlab
df = mlab.load("iris")
korr = df.drop(columns="species").corr().round(2)
print("Korrelyatsiya matritsasi:\n", korr)
```

```quiz
question: Ikki belgi orasidagi korrelyatsiya 0 ga teng. Bu nimani anglatadi?
options:
  - Ular orasida hech qanday bog'liqlik yo'q
  - Ular orasida chiziqli bog'liqlik yo'q, boshqa turdagi bog'liqlik bo'lishi mumkin
  - Belgilardan biri doimiy
answer: B
explain: Masalan, y = x² da korrelyatsiya 0 ga yaqin bo'lishi mumkin, lekin bog'liqlik kuchli.
```

## Quti diagrammasi (box plot)

Bir nechta sinf yoki guruh bo'yicha bitta sonli belgining taqsimotini yonma-yon taqqoslash uchun **quti diagrammasi (box plot)** juda qulay. Qutining o'rtasidagi chiziq **median**ni, qutining pastki va yuqori chetlari `Q1` (25%) va `Q3` (75%) kvartillarni, "mo'ylovlar" asosiy diapazonni, ulardan tashqaridagi alohida nuqtalar esa ehtimoliy **chetlanuvchilarni (outlier)** ko'rsatadi.

**Seaborn** kutubxonasi matplotlib ustiga qurilgan bo'lib, bunday statistik grafiklarni bitta satrda chiroyli chizish imkonini beradi. Quyidagi grafikda uchala gul turining kosabarg kengligi qanday farq qilishini va qaysi turda chetlanuvchi nuqtalar borligini kuzating:

```python try
import matplotlib.pyplot as plt
import seaborn as sns
import mlab
df = mlab.load("iris")
sns.boxplot(data=df, x="species", y="sepal_width")
plt.title("Sinflar bo'yicha kosabarg kengligi taqsimoti")
```

## EDA chek-listi va xulosalar

Har bir yangi datasetda EDA o'tkazayotganda quyidagi qisqa tartibga rioya qilish yaxshi odatdir:
1. Jadval o'lchami, ustun turlari va bo'sh qiymatlarni tekshiring.
2. Nishon ustunining taqsimotini (sinflar balansi yoki son diapazoni) ko'ring.
3. Asosiy belgilar uchun gistogramma va quti diagrammalari chizib, chetlanuvchilarni aniqlang.
4. Korrelyatsiya matritsasi va nuqtali diagrammalar bilan eng kuchli bog'liqliklarni toping.

Shu to'rt qadamdan chiqarilgan xulosalar — qaysi belgilarni qoldirish, qaysinisini standartlash va qaysi modeldan boshlash — keyingi barcha bosqichlarni ancha oson va ongli qiladi.

```quiz
question: Bir nechta sinf bo'yicha median, kvartillar va chetlanuvchi nuqtalarni bitta grafikda taqqoslash uchun qaysi vizualizatsiya eng qulay?
options:
  - Quti diagrammasi (box plot)
  - Korrelyatsiya jadvali
  - Oddiy matn ro'yxati
answer: A
explain: Box plot har bir guruhning mediani, kvartillararo oralig'i va chetlanuvchilarini yonma-yon ko'rsatadi.
```

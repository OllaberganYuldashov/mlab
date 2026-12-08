# Vizualizatsiya va EDA

## EDA nima va nega muhim?

**EDA** (Exploratory Data Analysis — razvedka tahlili) — model qurishdan oldin ma'lumot bilan yaqindan tanishish bosqichi. Bu jarayonda biz ustunlarning taqsimotini, sinflar muvozanatini, belgilar orasidagi bog'liqlikni, bo'sh katakchalarni va g'ayrioddiy nuqtalarni o'rganamiz.

Raqamlardan iborat katta jadvalga qarab qonuniyatni ko'rish qiyin, lekin yaxshi chizilgan bitta grafik ko'p soatlik noto'g'ri tajribalarning oldini oladi. Masalan, ikkita ustun bir-birini aynan takrorlayotgani, bitta sinf juda kam uchrayotgani yoki ma'lumot ikki alohida guruhga ajralgani grafikda bir qarashda ko'rinadi. EDA natijalari qaysi modelni tanlash va qaysi belgilarni tayyorlash kerakligini ko'rsatib beradi.

## Tavsifiy statistika

Vizualizatsiyaga o'tishdan oldin raqamli xulosa olish yaxshi odat. Sonli ustunlar uchun `df.describe()` bitta buyruq bilan misollar soni, o'rtacha qiymat, [[standart og'ish|standard-deviation]], minimum, kvartillar (25%, 50% — [[median]], 75%) va maksimumni chiqaradi. Agar o'rtacha va median bir-biridan keskin farq qilsa, demak ustunda kuchli assimetriya yoki chetlanuvchi qiymatlar bor.

Kategorik ustunlar uchun esa `value_counts()` har bir sinf necha marta uchraganini ko'rsatadi. Agar bitta sinf 95%, ikkinchisi esa 5% bo'lsa, bu [[sinflar nomutanosibligi|class-imbalance]] belgisi bo'lib, keyinchalik maxsus metrika va stratifikatsiya talab qiladi.

```python try
import mlab
df = mlab.load("iris")
print("Sinflar taqsimoti:\n", df["species"].value_counts())
print("\nTavsifiy statistika:")
df.describe().round(2)
```

**Kod izohi:**
- `df["species"].value_counts()` — har bir sinf necha marta uchrashini sanab `Series` qaytaradi (sinf muvozanatini tekshirish).
- `df.describe()` — raqamli ustunlar uchun `count`, `mean`, `std`, `min`, kvartillar va `max` statistikalarini hisoblab jadval qaytaradi.
- `.round(2)` — jadvaldagi barcha sonlarni 2 kasr xonagacha yaxlitlaydi.
- **Kutilayotgan natija:** har sinfda 50 tadan misol borligi va 4 ta belgining asosiy statistik jadvali ko'rinadi.

## Gistogramma — bitta belgi taqsimoti

[[Gistogramma|histogram]] sonli belgi qiymatlari qaysi oraliqlarda ko'p, qaysilarida esa kam uchrashini ustunlar ko'rinishida yaqqol ko'rsatadi. U orqali taqsimot simmetrik (qo'ng'iroqsimon) ekanini, chap yoki o'ng tomonga qiyshayganini hamda nechta cho'qqiga ega ekanini darhol aniqlash mumkin.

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

**Kod izohi:**
- `plt.hist(df["petal_length"], bins=20, ...)` — `petal_length` ustunini 20 ta teng oraliqqa bo'lib gistogramma chizadi; `color` ustun rangini, `edgecolor` chet chizig'ini belgilaydi.
- `plt.xlabel(...)`, `plt.ylabel(...)`, `plt.title(...)` — X/Y o'q nomlari va grafik sarlavhasini o'rnatadi.
- **Kutilayotgan natija:** `1–2 sm` atrofida alohida cho'qqi (`setosa`) va `3–7 sm` oralig'ida ikkinchi katta guruh ko'rinadigan gistogramma chiqadi.

## Nuqtali diagramma — bog'liqlik va sinflar

Ikki sonli belgi bir-biri bilan qanday o'zgarishini ko'rish uchun [[nuqtali diagramma (scatter plot)|scatter-plot]] ishlatiladi. Har bir nuqta bitta misolga, uning `x` va `y` koordinatalari esa ikki belgiga mos keladi. Agar nuqtalarni nishon sinfiga qarab turli ranglar bilan bo'yasak, sinflar shu ikki belgi bo'yicha oson ajraladimi-yo'qmi darhol ko'rinadi.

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

**Kod izohi:**
- `zip([...], [...])` — har bir gul turini o'z rangi bilan juftlab siklda aylanadi.
- `df[df["species"] == tur]` — jadvaldan faqat joriy sinf qatorlarini filtrlab oladi.
- `plt.scatter(x, y, label=tur, color=rang, s=18)` — ikki belgi kesishmasiga nuqtalar chizadi (`s=18` — nuqta o'lchami).
- `plt.legend()` — grafikda `label` nomlari bo'yicha ranglar izohini chiqaradi.
- **Kutilayotgan natija:** `setosa` pastki chapda aniq ajralgan, `versicolor` va `virginica` esa o'ng yuqorida ketma-ket joylashgan nuqtali diagramma chiqadi.

## Korrelyatsiya tahlili

[[Korrelyatsiya koeffitsiyenti|correlation]] `-1` dan `+1` gacha qiymat olib, ikki sonli belgi orasidagi **chiziqli** bog'liqlik kuchini o'lchaydi. `+1` ga yaqin qiymat ikkala belgi birgalikda oshishini, `-1` ga yaqin qiymat esa biri oshganda ikkinchisi kamayishini bildiradi. `0` atrofidagi qiymat chiziqli bog'liqlik yo'qligini ko'rsatadi.

Biroq ikkita muhim ogohlantirishni unutmang: birinchidan, korrelyatsiya `0` bo'lsa ham belgilar orasida kuchli **nochiziqli** bog'liqlik (masalan, parabola `y = x²`) bo'lishi mumkin. Ikkinchidan, yuqori korrelyatsiya hech qachon avtomatik ravishda sabab-oqibat aloqasini isbotlamaydi — ikkala belgi uchinchi bir yashirin omilga bog'liq bo'lishi mumkin.

```python try
import mlab
df = mlab.load("iris")
korr = df.drop(columns="species").corr().round(2)
print("Korrelyatsiya matritsasi:\n", korr)
```

**Kod izohi:**
- `df.drop(columns="species")` — faqat 4 ta raqamli ustunni qoldiradi.
- `.corr()` — barcha ustun juftliklari orasida Pirson chiziqli korrelyatsiyasini (`-1` dan `+1` gacha) hisoblab `4×4` jadval qaytaradi.
- `.round(2)` — koeffitsiyentlarni 2 kasr xonagacha yaxlitlaydi.
- **Kutilayotgan natija:** diagonalda `1.0`, `petal_length` va `petal_width` orasida esa kuchli ijobiy bog'liqlik (`0.96`) ko'rinadi.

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

Bir nechta sinf yoki guruh bo'yicha bitta sonli belgining taqsimotini yonma-yon taqqoslash uchun [[quti diagrammasi (box plot)|boxplot]] juda qulay. Qutining o'rtasidagi chiziq **median**ni, qutining pastki va yuqori chetlari `Q1` (25%) va `Q3` (75%) kvartillarni, "mo'ylovlar" asosiy diapazonni, ulardan tashqaridagi alohida nuqtalar esa ehtimoliy [[chetlanuvchilarni (outlier)|outlier]] ko'rsatadi.

**Seaborn** kutubxonasi matplotlib ustiga qurilgan bo'lib, bunday statistik grafiklarni bitta satrda chiroyli chizish imkonini beradi. Quyidagi grafikda uchala gul turining kosabarg kengligi qanday farq qilishini va qaysi turda chetlanuvchi nuqtalar borligini kuzating:

```python try
import matplotlib.pyplot as plt
import seaborn as sns
import mlab
df = mlab.load("iris")
sns.boxplot(data=df, x="species", y="sepal_width")
plt.title("Sinflar bo'yicha kosabarg kengligi taqsimoti")
```

**Kod izohi:**
- `sns.boxplot(data=df, x="species", y="sepal_width")` — har bir sinf uchun `sepal_width` taqsimotini quti diagrammasi (median, Q1–Q3 qutisi, mo'ylovlar va tashqi nuqtalar) ko'rinishida chizadi.
- `plt.title(...)` — diagramma sarlavhasini belgilaydi.
- **Kutilayotgan natija:** uchta sinf yonma-yon quti ko'rinishida chiqadi; `setosa` o'rtacha kengroq ekani va alohida chetlanuvchi nuqtalar darhol ko'rinadi.

## Interaktiv tajriba: 2D ma'lumotdagi asosiy yo'nalish (EDA)

Nuqtali diagrammada (scatter plot) ikki belgi orasida kuchli bog'lanish bo'lsa, nuqtalar ma'lum bitta asosiy o'q bo'ylab cho'zilgan bo'ladi. Bu asosiy yo'nalish ma'lumotdagi eng katta tarqalishni ([[dispersiyani|variance]]) o'zida jamlaydi.

**Nimaga e'tibor bering:** nuqtalar buluti bo'ylab chizilgan asosiy o'qqa nuqtalar qanday tushishini (proyeksiya) va bu o'q umumiy tarqalishning necha foizini tushuntirishini kuzating.

```visual
widget: pca-project
title: Nuqtalar bulutidagi asosiy tarqalish yo'nalishi
seed: 7
```

```quiz
question: 2D nuqtali diagrammada nuqtalar bitta qiya chiziq bo'ylab cho'zilgan bo'lsa, bu EDA da nimani bildiradi?
options:
  - Ikki belgi o'zaro kuchli bog'langan (korrelyatsiya yuqori)
  - Ma'lumotda hech qanday qonuniyat yo'q
  - Barcha qiymatlar bir-biriga teng
answer: A
explain: Nuqtalar bitta o'q bo'ylab cho'zilishi ikki belgi birgalikda o'zgarishini (kuchli chiziqli bog'liqlikni) ko'rsatadi.
```

## EDA chek-listi va xulosalar

Har bir yangi [[datasetda|dataset]] EDA o'tkazayotganda quyidagi qisqa tartibga rioya qilish yaxshi odatdir:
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

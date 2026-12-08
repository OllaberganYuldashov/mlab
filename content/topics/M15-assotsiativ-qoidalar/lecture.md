# Assotsiativ qoidalar

## "Non olganlar sut ham oladi"

Supermarket cheklarini tahlil qilganda ko'pincha qiziq naqshlar chiqadi: non olgan xaridorlarning katta qismi sut ham oladi, choy olganlar esa shakar qo'shadi. [[Assotsiativ qoidalar|association-rule]] tahlili (Association Rule Mining) — katta tranzaksiyalar (savatlar) to'plamida qaysi elementlar birgalikda tez-tez uchrashini avtomatik topadigan [[nazoratsiz|unsupervised-learning]] usul.

Qoida `{A} → {B}` ko'rinishida yoziladi: `A` — shart (antecedent), `B` — natija (consequent). Bu yondashuv nafaqat do'kon javonlarini joylashtirish va "birga sotib olinadi" tavsiyalarida, balki tibbiyotda alomatlar birikmasini topishda hamda ta'limda talabalar qaysi mavzularda birga qiynalishini tahlil qilishda keng qo'llanadi.

## Uch asosiy o'lchov: Support, Confidence, Lift

Har qanday `{A} → {B}` qoidasining haqiqiy foydaliligini baholash uchun uchta aniq ko'rsatkich hisoblanadi:

- **Support (qo'llab-quvvatlash):** `support(A∪B)` — `A` va `B` birga barcha savatlarning qancha ulushida uchraydi? Juda kam uchraydigan tasodifiy juftliklarni filtrlaydi.
- **Confidence (ishonchlilik):** `support(A∪B) / support(A)` — `A` bor savatlarning qancha qismida `B` ham bor? Bu shartli ehtimol `P(B | A)` ni bildiradi.
- **Lift (ko'tarilish):** `confidence(A → B) / support(B)` — `A` borligi `B` uchrash ehtimolini tasodifga nisbatan necha marta oshiradi?

## Nega faqat Confidence yetarli emas?

Tasavvur qiling, do'kondagi 90% xaridor non oladi (`support(non) = 0.90`). Shunda hatto butunlay aloqasiz mahsulot (masalan, batareya) olganlarning ham 90% i non olgan bo'lib chiqadi va `{batareya} → {non}` qoidasining confidence qiymati `0.90` bo'ladi!

Aynan shu tuzoqdan **Lift** qutqaradi: bu misolda `lift = 0.90 / 0.90 = 1.0`, ya'ni hech qanday bog'liqlik yo'q. `Lift > 1` bo'lsa ijobiy bog'liqlik (birga olishadi), `Lift = 1` bo'lsa mustaqil, `Lift < 1` bo'lsa salbiy bog'liqlik (biri olinsa, ikkinchisi kamroq olinadi).

```quiz
question: '"{choy} → {shakar}" qoidasining lift qiymati 2. Bu nimani bildiradi?'
options:
  - Choy olganlar shakarni tasodifdagidan 2 marta ko'proq oladi
  - Shakar choydan 2 marta qimmat
  - Qoida 2 marta uchragan
answer: A
explain: Lift > 1 — ijobiy bog'liqlik; 2 bo'lishi shartli ehtimol umumiy ehtimoldan 2 marta yuqori ekanini bildiradi.
```

## Savatlar jadvalini tayyorlash

Assotsiativ qoidalarni hisoblash uchun tranzaksiyalar ro'yxati odatda [[one-hot|one-hot-encoding]] (True/False) matritsa ko'rinishiga keltiriladi: har bir qator bitta savat, har bir ustun bitta mahsulot. Katak `True` bo'lsa, o'sha mahsulot shu savatda bor.

Quyidagi kodda 8 ta kichik savatdan bunday jadval tuzib, har bir yakka mahsulotning `support` qiymatini (ustun o'rtachasini) hisoblaymiz:

```python try
import pandas as pd

savatlar = [
    {"non", "sut", "tuxum"},
    {"non", "sut"},
    {"non", "choy"},
    {"sut", "tuxum"},
    {"non", "sut", "choy"},
    {"choy", "shakar"},
    {"non", "sut", "shakar"},
    {"choy", "shakar", "non"},
]
mahsulotlar = sorted(set().union(*savatlar))
jadval = pd.DataFrame([[m in s for m in mahsulotlar] for s in savatlar], columns=mahsulotlar)
print("Yakka mahsulotlar support qiymati:")
print(jadval.mean().round(3))
```

**Kod izohi:**
- `set().union(*savatlar)` — barcha 8 ta xarid savatidagi takrorlanmas mahsulotlar to'plamini yig'adi va `sorted(...)` alifbo bo'yicha tartiblaydi.
- `pd.DataFrame([[m in s ...]], columns=mahsulotlar)` — har savatda har mahsulot bor (`True`) yoki yo'qligini (`False`) ko'rsatuvchi binar jadval tuzadi.
- `jadval.mean()` — `True=1, False=0` bo'lgani uchun har bir mahsulot uchragan savatlar ulushini (`support`) qaytaradi.
- **Kutilayotgan natija:** `non` (`0.75`), `sut` (`0.625`) kabi eng ommabop mahsulotlarning `support` qiymatlari chiqadi.

## Qoidalarni hisoblash va saralash

Endi `min_support = 0.25` (kamida 25% savatda uchragan) sharti bilan barcha `{A} → {B}` juftlik qoidalarini chiqaramiz va ularning `support`, `confidence` hamda `lift` qiymatlarini hisoblaymiz.

Natijani `lift` bo'yicha kamayish tartibida saralasak, eng kuchli va tasodifiy bo'lmagan haqiqiy bog'liqliklar jadvalning eng yuqorisiga chiqadi:

```python try
from itertools import permutations
import pandas as pd

savatlar = [
    {"non", "sut", "tuxum"},
    {"non", "sut"},
    {"non", "choy"},
    {"sut", "tuxum"},
    {"non", "sut", "choy"},
    {"choy", "shakar"},
    {"non", "sut", "shakar"},
    {"choy", "shakar", "non"},
]
mahsulotlar = sorted(set().union(*savatlar))
jadval = pd.DataFrame([[m in s for m in mahsulotlar] for s in savatlar], columns=mahsulotlar)

def support(*nomlar):
    return float(jadval[list(nomlar)].all(axis=1).mean())

qoidalar = []
for a, b in permutations(mahsulotlar, 2):
    s = support(a, b)
    if s >= 0.25:
        conf = s / support(a)
        qoidalar.append((a, b, round(s, 2), round(conf, 2), round(conf / support(b), 2)))

natija = pd.DataFrame(qoidalar, columns=["A", "B", "support", "confidence", "lift"])
print(natija.sort_values("lift", ascending=False).to_string(index=False))
```

**Kod izohi:**
- `support(*nomlar)` — berilgan barcha mahsulotlar bitta savatda birga uchragan qatorlar ulushini (`all(axis=1).mean()`) hisoblaydi.
- `permutations(mahsulotlar, 2)` — barcha yo'naltirilgan `A → B` juftliklarini hosil qiladi (`support >= 0.25` filtri bilan).
- `conf = s / support(a)` — shartli ehtimolni (`confidence`), `conf / support(b)` esa tasodifiy uchrashga nisbatan bog'liqlik kuchini (`lift`) qaytaradi.
- `natija.sort_values("lift", ascending=False)` — eng foydali (`lift > 1`) qoidalarni jadval boshiga chiqaradi.
- **Kutilayotgan natija:** `tuxum → sut`, `shakar → choy` kabi `lift > 1` bo'lgan kuchli qoidalar yuqorida ko'rinadi.

## Apriori algoritmi va qidiruvni qisqartirish

Do'konda 5 ta emas, 10 000 ta mahsulot bo'lsa, mumkin bo'lgan to'plamlar soni `2¹⁰⁰⁰⁰` dan oshib ketadi — barcha kombinatsiyalarni tekshirish jismonan imkonsiz. **Apriori** algoritmi bu muammoni juda oddiy, ammo kuchli tamoyil (**monotonlik xossasi**) bilan hal qiladi:

Agar `{A}` to'plamining `support` i chegaradan (`min_support`) past bo'lsa, uni o'z ichiga olgan hech bir kattaroq `{A, B}` to'plami ham chegaradan osha olmaydi! Shuning uchun Apriori bosqichma-bosqich ishlaydi: avval 1 elementli tez-tez uchraydigan to'plamlarni topadi, faqat ulardan 2 elementlilarni, keyin 3 elementlilarni quradi va kam uchraydigan butun tarmoqlarni darhol qirqib tashlaydi:

```python try
from itertools import combinations

savatlar = [
    {"non", "sut", "tuxum"},
    {"non", "sut"},
    {"non", "choy"},
    {"sut", "tuxum"},
    {"non", "sut", "choy"},
    {"choy", "shakar"},
    {"non", "sut", "shakar"},
    {"choy", "shakar", "non"},
]
min_sup = 0.35
n = len(savatlar)
sup = lambda t: sum(t.issubset(s) for s in savatlar) / n

L1 = [{m} for m in sorted(set().union(*savatlar)) if sup({m}) >= min_sup]
nomzod_2 = [a | b for a, b in combinations(L1, 2)]
L2 = [t for t in nomzod_2 if sup(t) >= min_sup]
print("Tez-tez uchraydigan yakka (L1):", [sorted(t) for t in L1])
print("Tekshirilgan 2-juftliklar:", len(nomzod_2), "| Qolgan (L2):", [sorted(t) for t in L2])
```

**Kod izohi:**
- `sup = lambda t: sum(t.issubset(s) for s in savatlar) / n` — `t` to'plami nechta savat ichida borligini sanab `support` ulushini qaytaradi.
- `L1` — `min_sup = 0.35` chegarasidan o'tgan tez-tez uchraydigan yakka mahsulotlarni tanlaydi (`tuxum` shu bosqichda chiqib ketadi).
- `combinations(L1, 2)` — faqat `L1` elementlaridan `a | b` birlashma juftlik nomzodlarini (`nomzod_2`) yaratadi (Apriori qisqartirishi).
- `L2` — nomzodlardan haqiqatan `min_sup` dan o'tgan 2-elementli to'plamlarni saqlab qoladi.
- **Kutilayotgan natija:** `tuxum` erta chiqarib tashlanib faqat 6 ta juftlik tekshiriladi va 2 ta tez-tez uchraydigan juftlik (`L2`) qoladi.

## Interaktiv tajriba: qoidalar soni va qamrov–aniqlik muvozanati

Assotsiativ qoidalar ham, [[qarorlar daraxti|decision-tree]] ham ma'lumotdan tushunarli **"Agar … bo'lsa, unda …"** qoidalarini chiqaradi. Qoidalar haddan tashqari ko'p va tor bo'lsa, ular faqat bir nechta tasodifiy savat/namunani qamrab oladi (past Support).

**Nimaga e'tibor bering:** chuqurlik (qoidalar murakkabligi) `1` dan `4` gacha oshganda hududlar qanday maydalashishini va sodda keng qoidalar bilan tor qoidalar o'rtasidagi farqni kuzating.

```visual
widget: tree-depth
title: Qoidalar murakkabligi va hududlar qamrovi
seed: 29
max_depth: 4
```

```quiz
question: Juda tor shartli (masalan, 6 ta mahsulot birga keladigan) assotsiativ qoida amalda nega ko'pincha foydasiz bo'ladi?
options:
  - Uning Support (uchrash chastotasi) juda kichik bo'lib, tasodifiy bo'lishi mumkin
  - Uni Python'da hisoblab bo'lmaydi
  - Bunday qoidaning Confidence qiymati har doim 0 bo'ladi
answer: A
explain: Minimal Support chegarasi tasodifiy va juda kam uchraydigan qoidalarni chiqarib tashlash uchun qo'yiladi.
```

## Amaliy qo'llashda ehtiyot choralari

Assotsiativ qoidalar kuchli va tushunarli natija bersa-da, amaliyotda uchta muhim jihatga e'tibor bering: birinchidan, `min_support` juda katta qo'yilsa foydali, lekin kamroq uchraydigan qoidalar tushib qoladi, juda kichik qo'yilsa minglab tasodifiy shovqin qoidalar chiqib ketadi; ikkinchidan, qoidalar **sabab-oqibatni emas**, faqat birgalikda uchrashishni ko'rsatadi; uchinchidan, millionlab tranzaksiyali bazalarda Apriori o'rniga jadvalni atigi ikki marta o'qiydigan **FP-Growth** algoritmi ancha tezroq ishlaydi.

```quiz
question: '"{A} → {B}" qoidasining confidence qiymati 0.85, lekin support(B) ham 0.85 ga teng. Lift nechaga teng va bu nimani bildiradi?'
options:
  - Lift = 1.0, ya'ni A va B bir-biridan mustaqil (haqiqiy bog'liqlik yo'q)
  - Lift = 0.85, ya'ni juda kuchli ijobiy bog'liqlik bor
  - Lift = 1.70, ya'ni A olinsa B deyarli ikki marta ko'p olinadi
answer: A
explain: Lift = confidence / support(B) = 0.85 / 0.85 = 1.0; demak B shundoq ham 85% savatda bor va A bunga ta'sir qilmayapti.
```

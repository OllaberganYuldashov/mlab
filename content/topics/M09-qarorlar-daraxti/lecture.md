# Qarorlar daraxti

## Asosiy g'oya: savollar zanjiri

[[Qarorlar daraxti (Decision Tree)|decision-tree]] inson tafakkuriga eng yaqin mashinali o'qitish modelidir. U ma'lumotni ketma-ket "ha/yo'q" savollar orqali kichikroq guruhlarga bo'lib boradi: masalan, *gulbarg uzunligi ≤ 2.45 sm?* — "ha" bo'lsa `setosa`; "yo'q" bo'lsa keyingi savolga o'tadi. Daraxtning eng yuqori nuqtasi **ildiz (root)**, oraliq savollar **ichki tugunlar**, yakuniy javoblar esa **barglar (leaf)** deyiladi.

Qarorlar daraxtining ikkita katta amaliy ustunligi bor: birinchidan, natijaviy qoidalarni shifokor, bankir yoki muhandis osongina o'qib tushuna oladi; ikkinchidan, u masofaga emas, chegara solishtirishga tayanganligi uchun belgilarni standartlash (`StandardScaler`) talab qilmaydi.

## Bo'linish sifati: Gini va Entropiya

Algoritm har bir tugunda qaysi belgi va qaysi chegara bo'yicha bo'lishni qanday tanlaydi? Maqsad — hosil bo'ladigan ikki bolalar tugunini iloji boricha "sof" (bir sinfli) qilish. Tugun qanchalik aralash ekanini o'lchash uchun ikki mezon ishlatiladi:

- [[Gini nopokligi|gini-impurity]]: `G = 1 - Σ pᵢ²`. Bu yerda `pᵢ` — tugundagi `i`-sinf ulushi. Agar tugunda faqat bitta sinf bo'lsa `G = 0` (mutlaqo sof); ikki sinf teng 50/50 aralashgan bo'lsa `G = 0.5` (eng aralash).
- [[Entropiya|entropy]]: `H = -Σ pᵢ·log₂(pᵢ)` — axborot nazariyasidan olingan shunga o'xshash o'lchov.

Daraxt har bir qadamda barcha belgi va chegaralarni tekshirib, nopoklikni eng ko'p kamaytiradigan bo'linishni tanlaydi.

## Daraxt qurish va qoidalarni o'qish

`scikit-learn` dagi `DecisionTreeClassifier` sinfi daraxtni Gini mezoni bilan avtomatik quradi, `export_text` funksiyasi esa hosil bo'lgan barcha "agar-aks holda" qoidalarini inson o'qiy oladigan matn shaklida chiqaradi. Har bir ichki qatorda tanlangan belgi, chegara va qaysi tarmoqqa o'tilishi ko'rsatiladi. Quyidagi misolda `iris` dataseti uchun chuqurligi 2 bo'lgan ixcham daraxt quramiz va uning mantiqiy qoidalarini hamda o'qitish aniqligini tekshiramiz:

```python try
import mlab
from sklearn.tree import DecisionTreeClassifier, export_text

iris = mlab.load("iris")
X, y = iris.drop(columns="species"), iris["species"]
daraxt = DecisionTreeClassifier(max_depth=2, random_state=0).fit(X, y)
print(export_text(daraxt, feature_names=list(X.columns)))
print("O'qitish aniqligi:", round(daraxt.score(X, y), 3))
```

**Kod izohi:**
- `DecisionTreeClassifier(max_depth=2, random_state=0).fit(X, y)` — chuqurligi 2 dan oshmaydigan qarorlar daraxtini o'qitadi (`random_state=0` natijani takrorlanadigan qiladi).
- `export_text(daraxt, feature_names=list(X.columns))` — daraxt ichidagi barcha `if/else` chegara qoidalarini o'qilishi oson matn ko'rinishida qaytaradi.
- `daraxt.score(X, y)` — o'qitish to'plamidagi to'g'ri tasniflash ulushini hisoblaydi.
- **Kutilayotgan natija:** 2 qavatli `petal_width` shartlari daraxti va `0.96` o'qitish aniqligi chiqadi.

E'tibor bering: atigi ikkita oddiy chegara savoli (`petal_width` bo'yicha) bilan uchta gul turining 96 foizini hech qanday murakkab formulasiz ajratish mumkin ekan! Bu daraxtlarning asosiy tushunarlilik kuchini ko'rsatadi.

## Chuqurlik va overfitting

Qarorlar daraxtining eng katta xavfi — [[overfitting]]. Agar `max_depth` (maksimal chuqurlik) yoki `min_samples_leaf` (bargdagi eng kam misollar soni) cheklanmasa, daraxt har bir o'qitish misolini alohida bitta bargga ajratguncha o'sishda davom etadi. Natijada o'qitish aniqligi `1.000` (100%) chiqadi, lekin yangi misollarda xatolar ko'payadi.

Shuning uchun daraxtni "butash" (pre-pruning) — ya'ni `max_depth` va `min_samples_leaf` ni [[cross-validation]] bilan cheklash juda muhim. Quyidagi tajribada `breast_cancer` datasetida turli chuqurliklarni solishtiring:

```python try
import mlab
from sklearn.model_selection import cross_val_score
from sklearn.tree import DecisionTreeClassifier

bc = mlab.load("breast_cancer")
Xb, yb = bc.drop(columns="diagnosis"), bc["diagnosis"]
for depth in (1, 3, 5, 8, None):
    m = DecisionTreeClassifier(max_depth=depth, random_state=0)
    oqitish = m.fit(Xb, yb).score(Xb, yb)
    cv = cross_val_score(m, Xb, yb, cv=5).mean()
    print(f"max_depth = {str(depth):<4} | o'qitish: {oqitish:.3f} | 5-fold CV: {cv:.3f}")
```

**Kod izohi:**
- `max_depth=depth` — daraxtning ruxsat etilgan chuqurligini cheklaydi; `None` bo'lsa barcha barglar sof bo'lguncha cheksiz o'sadi.
- `m.fit(Xb, yb).score(Xb, yb)` — modelning o'qitish to'plamidagi aniqligini qaytaradi.
- `cross_val_score(m, Xb, yb, cv=5).mean()` — 5-fold cross-validation bo'yicha o'rtacha test aniqligini hisoblaydi.
- **Kutilayotgan natija:** chuqurlik oshganda o'qitish aniqligi `1.000` ga yetadi, ammo `CV` o'rtacha chuqurlikda (`3–5`) eng barqaror bo'ladi.

```quiz
question: Qarorlar daraxtida max_depth cheklanmasa, odatda nima bo'ladi?
options:
  - Underfitting
  - Overfitting
  - Daraxt qurilmaydi
answer: B
explain: Daraxt o'qitish ma'lumotini to'liq yod olguncha o'sadi va yangi ma'lumotda yomonlashadi.
```

## Belgilar muhimligi (Feature Importance)

Qarorlar daraxtining yana bir qulay xususiyati — u o'qitilgandan so'ng har bir belgi bo'linishlarda nopoklikni qanchalik ko'p kamaytirganini hisoblab beradi (`feature_importances_`). Barcha belgilar muhimligi yig'indisi `1.0` ga teng.

Bu ko'rsatkich bizga o'nlab ustun ichidan eng ta'sirli belgilarni ajratib olishga va foydasiz shovqin ustunlarini ko'rishga yordam beradi. Biroq ehtiyot bo'ling: ikkita belgi bir-biri bilan kuchli korrelyatsiyalangan bo'lsa, daraxt ulardan birini tanlab, ikkinchisiga kamroq muhimlik berishi mumkin.

```python try
import mlab
from sklearn.tree import DecisionTreeClassifier

bc = mlab.load("breast_cancer")
Xb, yb = bc.drop(columns="diagnosis"), bc["diagnosis"]
m = DecisionTreeClassifier(max_depth=4, random_state=0).fit(Xb, yb)
muhim = sorted(zip(m.feature_importances_, Xb.columns), reverse=True)[:5]
print("Eng muhim 5 ta belgi:")
for qiymat, nom in muhim:
    print(f"  {nom:25s} {qiymat:.3f}")
```

**Kod izohi:**
- `m.feature_importances_` — har bir belgi daraxt bo'linishlarida noaniqlikni (Gini) qanchalik kamaytirganini `0..1` ulushlarda (yig'indisi `1`) qaytaradi.
- `sorted(zip(..., Xb.columns), reverse=True)[:5]` — belgilarni muhimligi bo'yicha kamayish tartibida saralab eng kuchli 5 tasini oladi.
- **Kutilayotgan natija:** `breast_cancer` datasetida tashxisga eng katta ta'sir qiluvchi 5 ta belgi va ularning ulushlari chiqadi.

## Bitta daraxtning beqarorligi va Random Forest

Bitta qarorlar daraxtining jiddiy kamchiligi bor: u **beqaror** (yuqori [[variance]]). O'qitish to'plamidan atigi bir nechta qator o'zgarsa yoki olib tashlansa, ildiz tugundagi birinchi bo'linish boshqacha chiqishi va butun daraxt tuzilmasi tamoman o'zgarib ketishi mumkin.

Bu muammoni hal qilish uchun [[Random Forest (tasodifiy o'rmon)|random-forest]] [[ansambli|ensemble]] yaratilgan. U yuzlab daraxtni ma'lumotning tasodifiy tanlangan qismlarida ([[bagging]]) va har tugunda tasodifiy belgilar to'plamida mustaqil o'qitadi, so'ng ko'pchilik ovozi bilan yakuniy qaror chiqaradi. Natijada overfitting keskin kamayadi va aniqlik sezilarli oshadi:

```python try
import mlab
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score
from sklearn.tree import DecisionTreeClassifier

bc = mlab.load("breast_cancer")
Xb, yb = bc.drop(columns="diagnosis"), bc["diagnosis"]
dt_cv = cross_val_score(DecisionTreeClassifier(max_depth=4, random_state=0), Xb, yb, cv=5).mean()
rf_cv = cross_val_score(RandomForestClassifier(n_estimators=100, random_state=0), Xb, yb, cv=5).mean()
print(f"Bitta daraxt CV:  {dt_cv:.3f}")
print(f"Random Forest CV: {rf_cv:.3f}")
```

**Kod izohi:**
- `DecisionTreeClassifier(max_depth=4, random_state=0)` — bitta qarorlar daraxtini 5-fold CV da baholaydi.
- `RandomForestClassifier(n_estimators=100, random_state=0)` — tasodifiy tanlangan 100 ta daraxtdan iborat ansambl tuzib, ko'pchilik ovozi bilan qaror chiqaradi.
- `cross_val_score(..., cv=5).mean()` — ikkala modelning o'rtacha tekshiruv aniqligini solishtirish uchun qaytaradi.
- **Kutilayotgan natija:** `Random Forest` CV aniqligi (`~0.96`) bitta daraxtnikidan (`~0.92–0.93`) sezilarli yuqori chiqadi.

## Interaktiv tajriba: daraxt chuqurligi va qaror hududlari

Qarorlar daraxti tekislikni o'qlarga parallel to'rtburchaklarga ajratadi. `max_depth` qanchalik katta bo'lsa, daraxt shunchalik mayda hududlarga bo'lib yuboradi.

**Nimaga e'tibor bering:** chuqurlikni `1` dan `6` gacha oshiring — `1` da faqat bitta to'g'ri kesim borligini, `5–6` da esa daraxt ayrim yakka nuqtalarni ham alohida to'rtburchak bilan o'rab overfittingga moyil bo'lishini kuzating.

```visual
widget: tree-depth
title: Qarorlar daraxti chuqurligi (max_depth)
seed: 5
max_depth: 6
```

```quiz
question: Qarorlar daraxtida max_depth cheklanmasa yoki juda katta qo'yilsa qanday xavf yuzaga keladi?
options:
  - Daraxt birorta ham bo'linish qila olmaydi
  - Daraxt o'qitish ma'lumotidagi shovqinni yodlab olib, overfittingga uchraydi
  - Barcha belgilar avtomatik standartlanadi
answer: B
explain: Haddan tashqari chuqur daraxt yakka shovqin nuqtalari uchun ham barg yaratadi va yangi ma'lumotda xato qiladi.
```

## Qachon daraxt, qachon o'rmon?

Agar asosiy maqsadingiz mijozga yoki mutaxassisga aniq "agar-aks holda" qoidalarini ko'rsatish (masalan, tibbiy qaror sxemasi yoki kredit qoidalari) bo'lsa, kichik chuqurlikdagi bitta **Decision Tree** eng qulay vositadir. Agar esa asosiy maqsad jadval ma'lumotlarida maksimal aniqlik va barqarorlik olish bo'lsa, **Random Forest** (yoki [[gradient boosting|gradient-boosting]] kabi [[boosting]] modellari) deyarli har doim bitta daraxtdan ustun chiqadi.

Ikkala model ham nochiziqli aloqalarni yaxshi tutadi, masshtablash talab qilmaydi va jadval ma'lumotlarida eng kuchli amaliy vositalar qatoriga kiradi.

```quiz
question: Random Forest bitta qarorlar daraxtiga nisbatan nega barqarorroq va kamroq overfitting qiladi?
options:
  - Har bir daraxt chuqurligi 1 ga teng bo'lgani uchun
  - Ko'plab daraxtlar tasodifiy namuna va belgilarda o'qitilib, natijalari ovoz berish bilan o'rtachalangani uchun
  - Random Forest faqat chiziqli chegaralar chizgani uchun
answer: B
explain: Mustaqil daraxtlarning tasodifiy xatolari ovoz berishda bir-birini muvozanatlaydi va dispersiya kamayadi.
```

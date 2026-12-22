# k eng yaqin qo'shni (k-NN)

## Bu mavzuda nimani o'rganamiz

Yangi kvartiraga ko'chib keldingiz va qaysi bozorga borishni bilmaysiz. Eng oddiy yo'l — eng yaqin uchta qo'shningizdan so'rash va ko'pchilik aytgan joyga borish. k eng yaqin qo'shni algoritmi aynan shunday ishlaydi: yangi obyekt haqida qaror chiqarish uchun unga eng o'xshash o'qitish misollariga qaraydi. Algoritm sodda, lekin ikki joyda talabalar ko'p qoqiladi: masofa nimaga qarab o'lchanadi va qo'shnilar sonini qanday tanlash kerak. Bu mavzu shu ikki savol haqida.

Mavzu oxirida siz quyidagilarni bajara olasiz:

1. Kichik ma'lumotda masofalarni va qo'shnilar ovozini qo'lda **hisoblaysiz** hamda k-NN bashoratini **aytasiz**.
2. Masofa nega belgilar masshtabiga bog'liqligini **tushuntirasiz** va `StandardScaler` ni faqat o'qitish qismida o'qitib **qo'llaysiz**.
3. `k` qiymati bilan overfitting va underfitting orasidagi bog'liqlikni **izohlaysiz**.
4. `k` ni tekshiruv to'plami yordamida **tanlaysiz** va bitta bo'linishga asoslangan tanlov nega beqaror ekanini **asoslaysiz**.
5. k-NN qaysi ma'lumotda yomon ishlashini (ko'p keraksiz belgi, katta dataset) **aniqlaysiz**.

**Oldingi bilim:** 2-mavzu (standartlashtirish, ma'lumot sizishi), 5-mavzu (overfitting, tekshiruv to'plami), logistik regressiya (`stratify`, `predict_proba`) va metrikalar mavzulari.

**Shu mavzuga bog'langan amaliy topshiriq:** bu mavzuga alohida topshiriq yo'q. U A07 "k-NN va qarorlar daraxti" topshirig'ining k-NN qismiga tayyorlaydi. A07 qarorlar daraxti mavzusidan keyin beriladi.

## G'oya: o'xshashlar yaqin turadi

[[k-NN|knn]] (k-Nearest Neighbors) yangi obyekt uchun uchta ish qiladi:

1. O'qitish to'plamidagi har bir misolgacha masofani hisoblaydi.
2. Eng yaqin `k` ta misolni tanlaydi.
3. Ular orasida eng ko'p uchragan sinfni javob qilib beradi.

E'tibor bering: o'qitish bosqichida hech qanday og'irlik yoki tenglama topilmaydi, `fit` faqat ma'lumotni eslab qoladi. Shuning uchun k-NN "dangasa o'rganuvchi" (lazy learner) deyiladi. Butun hisob [[bashorat|inference]] paytida bajariladi. Regressiyada ham g'oya shu: `KNeighborsRegressor` qo'shnilar nishonining o'rtachasini qaytaradi.

**Qo'lda hisoblaymiz.** Tekislikda olti nuqta bor: (4, 3) — B, (2, 2) — A, (1, 2) — A, (5, 5) — B, (0, 2) — A, (6, 5) — B. Yangi nuqta (3, 3). [[Evklid masofasi|euclidean-distance]] d = √((x₁ − x₂)² + (y₁ − y₂)²):

- (4, 3) gacha: √(1² + 0²) = 1, sinf B
- (2, 2) gacha: √(1² + 1²) = √2 ≈ 1.414, sinf A
- (1, 2) gacha: √(2² + 1²) = √5 ≈ 2.236, sinf A
- (5, 5) gacha: √(2² + 2²) = √8 ≈ 2.828, sinf B
- (0, 2) gacha: √(3² + 1²) = √10 ≈ 3.162, sinf A
- (6, 5) gacha: √(3² + 2²) = √13 ≈ 3.606, sinf B

`k = 1` da yagona qo'shni B, javob **B**. `k = 3` da qo'shnilar B, A, A, javob **A**. Bitta nuqta, bitta ma'lumot, lekin `k` o'zgarishi bilan javob o'zgardi.

Ishga tushirishdan oldin taxmin qiling: `k = 5` da javob va ovozlar ulushi qanday bo'ladi?

```python try
import numpy as np
from sklearn.neighbors import KNeighborsClassifier

X = np.array([[4, 3], [2, 2], [1, 2], [5, 5], [0, 2], [6, 5]])
y = np.array(["B", "A", "A", "B", "A", "B"])
yangi = np.array([[3, 3]])

for k in (1, 3, 5):
    model = KNeighborsClassifier(n_neighbors=k).fit(X, y)
    masofa, raqam = model.kneighbors(yangi)
    print(f"k = {k} | qo'shnilar: {raqam[0]} | masofalar: {masofa[0].round(3)} | "
          f"bashorat: {model.predict(yangi)[0]} | ehtimollar: {model.predict_proba(yangi)[0].round(2)}")
```

**Kod izohi:**
- `KNeighborsClassifier(n_neighbors=k)` qo'shnilar soni `k` bo'lgan modelni yaratadi. `fit` shunchaki `X` va `y` ni saqlab qo'yadi.
- `model.kneighbors(yangi)` ikki massiv qaytaradi: eng yaqin qo'shnilargacha masofalar va ularning `X` dagi qator raqamlari (0 dan).
- `predict_proba` logistik regressiyadagi kabi har sinf ehtimolini beradi. k-NN da bu shunchaki ovozlar ulushi, ustunlar tartibi `model.classes_` dagidek (`A`, `B`).
- **Kutilayotgan natija:** `k = 1` — qo'shni `[0]`, masofa `[1.]`, bashorat `B`, ehtimollar `[0. 1.]`; `k = 3` — qo'shnilar `[0 1 2]`, masofalar `[1. 1.414 2.236]`, bashorat `A`, ehtimollar `[0.67 0.33]`; `k = 5` — bashorat `A`, ehtimollar `[0.6 0.4]`.

`predict_proba` borligi muhim: metrikalar mavzusidagi ROC-AUC ni k-NN uchun ham xuddi shunday hisoblash mumkin. Ikki sinfli masalada `k` ni toq olish ovozlar teng bo'lib qolishining oldini oladi.

```quiz
question: Yuqoridagi olti nuqtali misolda k = 2 olinsa, k-NN qanday muammoga duch keladi?
options:
  - Ikki qo'shni ikki xil sinfdan, ovozlar teng bo'lib qoladi
  - Ikki qo'shni ham B sinfidan, javob doim B bo'ladi
  - k juft bo'lgani uchun model fit bosqichida xato beradi
  - Masofalar teng bo'lib qoladi va qo'shnilarni tanlab bo'lmaydi
answer: A
explain: Eng yaqin ikkitasi (4, 3) — B va (2, 2) — A, ovoz 1 ga 1. Kutubxona bunday holatda xato bermaydi, classes_ tartibidagi birinchi sinfni (bu yerda A) qaytaradi. Bu ma'lumotdan emas, sinf nomlarining tartibidan kelgan javob. Shuning uchun ikki sinfda toq k afzal.
```

## Masofa va masshtab muammosi

Masofani o'lchashning yagona usuli yo'q. Kursda ikki usul ishlatiladi:

- **Evklid masofasi:** d = √(Σ (aⱼ − bⱼ)²), "to'g'ri chiziq bo'ylab" masofa. `KNeighborsClassifier` sukut bo'yicha shuni ishlatadi.
- **Manxetten masofasi:** d = Σ |aⱼ − bⱼ|, shahar ko'chalari bo'ylab yurgandek, faqat o'qlar yo'nalishida. `metric="manhattan"` bilan yoqiladi.

Ikkalasining umumiy zaif tomoni bor: har bir belgining hissasi uning **o'lchov birligiga** bog'liq. Buni qo'lda ko'raylik.

**Qo'lda hisoblaymiz.** Bank mijozlarini ikki belgi bilan tasvirlaydi: yoshi (yil) va oylik daromadi (ming so'm). Yangi mijoz (30, 5000). Ikki eski mijoz: P (31, 5900) va Q (50, 5050).

- P gacha: √(1² + 900²) = √810001 ≈ 900.00
- Q gacha: √(20² + 50²) = √2900 ≈ 53.85

Masofa bo'yicha Q ancha "yaqin", garchi u 20 yosh katta bo'lsa ham. Sababi: daromad farqi minglarda, yosh farqi o'nlarda, kvadratga ko'targanda yosh deyarli yo'qolib ketadi. Endi har belgini o'zining tarqalishiga bo'lamiz: yosh uchun 10 yil, daromad uchun 1000 ming so'm deb olaylik.

- P gacha: √(0.1² + 0.9²) = √0.82 ≈ 0.906
- Q gacha: √(2.0² + 0.05²) = √4.0025 ≈ 2.001

Endi P yaqinroq, va bu sog'lom fikrga mos: P yoshi ham, daromadi ham yangi mijozga o'xshash. 2-mavzudagi [[standartlashtirish|standardization]] aynan shu ishni qiladi: har ustundan o'rtachani ayirib, [[standart og'ishga|standard-deviation]] bo'ladi.

```python try
import numpy as np

mijoz = np.array([30, 5000])
P = np.array([31, 5900])
Q = np.array([50, 5050])
print(f"Xom: Evklid P = {np.linalg.norm(mijoz - P):.2f}, Q = {np.linalg.norm(mijoz - Q):.2f}")
print(f"Xom: Manxetten P = {np.abs(mijoz - P).sum()}, Q = {np.abs(mijoz - Q).sum()}")

std = np.array([10, 1000])
print(f"Masshtablangan: Evklid P = {np.linalg.norm((mijoz - P) / std):.3f}, Q = {np.linalg.norm((mijoz - Q) / std):.3f}")
```

**Kod izohi:**
- `np.linalg.norm(v)` vektor uzunligini, ya'ni √(Σ vⱼ²) ni hisoblaydi. `mijoz - P` farq vektori, demak natija Evklid masofasi.
- `np.abs(...).sum()` farqlar modullari yig'indisi, ya'ni Manxetten masofasi.
- `(mijoz - P) / std` har bir farqni o'sha belgining tarqalishiga bo'ladi. `StandardScaler` ham shunday qiladi, faqat `std` ni ma'lumotdan o'zi hisoblaydi.
- **Kutilayotgan natija:** xom Evklid `P = 900.00`, `Q = 53.85`; xom Manxetten `P = 901`, `Q = 70`; masshtablangan Evklid `P = 0.906`, `Q = 2.001`.

Manxetten masofasi ham muammoni hal qilmadi: masshtab muammosi masofa turida emas, belgilarning birligida.

```quiz
question: Belgilardan biri metrda, ikkinchisi kilometrda berilgan. Masshtablashsiz k-NN da qaysi belgi masofani ko'proq belgilaydi?
options:
  - Kilometrdagi belgi, chunki u muhimroq kattalik
  - Metrdagi belgi, chunki uning sonlari kattaroq va farqlari ham katta
  - Ikkalasi teng, chunki ular bir xil fizik kattalik
  - Manxetten masofasi olinsa kilometrdagi, Evklid olinsa metrdagi
answer: B
explain: Masofa sonlarning o'ziga qaraydi, ularning ma'nosiga emas. Metrdagi farqlar 1000 marta katta sonlar bilan yoziladi va masofani boshqarib qo'yadi. Masofa turini almashtirish bu muammoni yo'qotmaydi.
```

## Masshtablash amalda: wine misolida

Endi haqiqiy ma'lumotda tekshiramiz. `wine` jadvalidan to'rtta belgini olamiz: `alcohol`, `flavanoids`, `hue` va `proline`. Oxirgisi yuzlab va minglab qiymat oladi, qolganlari esa birlar atrofida. Masshtablashsiz k-NN aslida faqat `proline` ga qarayotgan bo'lsa, uning natijasi "faqat `proline` bilan qurilgan" modelnikiga juda yaqin chiqishi kerak. Shu farazni tekshiramiz.

Ishga tushirishdan oldin taxmin qiling: masshtablash aniqlikni qancha o'zgartiradi, bir necha foizmi yoki o'nlab foizmi?

```python try
import mlab
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler

df = mlab.load("wine")
belgilar = ["alcohol", "flavanoids", "hue", "proline"]
X, y = df[belgilar], df["cultivar"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=1, stratify=y)
print("O'qitish qismidagi standart og'ishlar:", X_tr.std().round(2).tolist())

xom = KNeighborsClassifier(n_neighbors=5).fit(X_tr, y_tr)
faqat_proline = KNeighborsClassifier(n_neighbors=5).fit(X_tr[["proline"]], y_tr)
mos = int((xom.predict(X_te) == faqat_proline.predict(X_te[["proline"]])).sum())
print(f"Masshtablashsiz, 4 belgi: {xom.score(X_te, y_te):.3f}")
print(f"Faqat proline:            {faqat_proline.score(X_te[['proline']], y_te):.3f}")
print(f"Ikki modelning bashoratlari {len(y_te)} tadan {mos} tasida bir xil")

scaler = StandardScaler().fit(X_tr)
X_tr_s, X_te_s = scaler.transform(X_tr), scaler.transform(X_te)
masshtabli = KNeighborsClassifier(n_neighbors=5).fit(X_tr_s, y_tr)
print(f"StandardScaler, 4 belgi:  {masshtabli.score(X_te_s, y_te):.3f}")
print(f"Xato: test qismi transform qilinmagan: {masshtabli.score(X_te.to_numpy(), y_te):.3f}")
```

**Kod izohi:**
- `stratify=y` uchala nav ulushini o'qitish va test qismlarida bir xil saqlaydi (logistik regressiya mavzusida ko'rganmiz).
- `X_tr[["proline"]]` ikki qavs bilan yoziladi: natija bitta ustunli jadval bo'ladi, model esa jadval kutadi.
- `scaler` faqat `X_tr` da o'qitiladi, so'ng bir xil o'rtacha va standart og'ish bilan ikkala qismga `transform` qo'llanadi.
- Oxirgi qatorda model masshtablangan ma'lumotda o'qitilgan, lekin unga xom test berilgan. `to_numpy()` jadvalni oddiy massivga aylantiradi, shunda kutubxona ustun nomlari haqida ogohlantirish chiqarmaydi.
- **Kutilayotgan natija:** standart og'ishlar `[0.81, 1.02, 0.23, 320.36]`; masshtablashsiz `0.685`, faqat `proline` `0.648`, bashoratlar 54 tadan 52 tasida bir xil; `StandardScaler` bilan `0.963`; test transform qilinmasa `0.333`.

Uchta xulosa chiqaring. Birinchisi: masshtablashsiz to'rt belgili model amalda bir belgili modelga aylangan, qolgan uch belgi deyarli ishlamagan. Ikkinchisi: masshtablash aniqlikni 28 foizga oshirdi, k-NN uchun bu "yaxshi odat" emas, **shart**. Uchinchisi: o'qitish va test bir xil o'zgartirilishi kerak. Xom test berilganda aniqlik `0.333` ga, ya'ni uch sinfda tasodifiy taxmin darajasiga tushdi.

**Ko'p uchraydigan xatolar:**
- `StandardScaler().fit_transform(X)` ni bo'lishdan oldin butun `X` ga qo'llash. Test qatorlarining o'rtachasi o'qitishga sizib o'tadi ([[ma'lumot sizishi|data-leakage]]).
- Test qismiga `fit_transform` qo'llash. Test o'zining o'rtachasi bilan o'zgartiriladi va o'qitish bilan bir xil o'lchovda bo'lmay qoladi. Testga faqat `transform`.
- Qarorlar daraxti kabi modellar uchun ham "har ehtimolga qarshi" masshtablash. Zarari yo'q, lekin keyingi mavzularda ko'rasiz: daraxt masofaga tayanmaydi, unga masshtablash kerak emas.

```quiz
question: Talaba k-NN ni X_train_s (masshtablangan) da o'qitdi, lekin score ga X_test ni (masshtablanmagan) berdi. Natija qanday bo'ladi?
options:
  - Natija o'zgarmaydi, chunki k-NN masshtabga sezgir emas
  - Natija biroz yaxshilanadi, chunki test asl qiymatlarda qoladi
  - Natija keskin yomonlashadi, chunki test nuqtalari o'qitish nuqtalari bilan boshqa o'lchovda
  - Kutubxona xato chiqaradi va natija umuman hisoblanmaydi
answer: C
explain: O'qitish nuqtalari 0 atrofida, xom test nuqtalari esa yuzlab birlik uzoqda. Har bir test nuqtasi uchun qo'shnilar tasodifiy tanlanadi. Wine misolida aniqlik 0.333 ga tushdi. Kutubxona bu xatoni o'zi sezmaydi.
```

## k ning ta'siri: overfitting va underfitting

`k` — k-NN ning asosiy [[giperparametri|hyperparameter]]. U [[qaror chegarasi|decision-boundary]] shaklini boshqaradi:

- `k = 1`: har bir o'qitish nuqtasi atrofida o'z "orolchasi" bor. O'qitish aniqligi doim 1.0 (har nuqtaning eng yaqin qo'shnisi o'zi), lekin shovqinli nuqtalar ham chegarani buzadi. Bu [[overfitting]].
- `k` juda katta: qo'shnilar orasida uzoqdagi nuqtalar ham ovoz beradi, chegara haddan tashqari silliq bo'ladi. `k` o'qitish to'plami hajmiga teng bo'lsa, model har doim ko'pchilik sinfni aytadi. Bu [[underfitting]].

5-mavzudagi polinom darajasi bilan solishtiring: u yerda murakkablik daraja oshganda ortardi, bu yerda esa `k` **kamayganda** ortadi.

**Nimaga e'tibor bering:** `k = 1` da vidjet ko'rsatgan o'qitish aniqligi nechaga teng? Uni tekshiruv yoki test aniqligi bilan adashtirmang. `k` ni oshirgan sari orolchalar qachon yo'qoladi va chegara qachon haddan tashqari tekislanadi?

```visual
widget: knn
title: Qo'shnilar soni va qaror hududlari
k_max: 25
```

Raqamlarda ko'rish uchun shovqinli "ikki yarim oy" ma'lumotini olamiz (`make_moons`). Bu sun'iy ma'lumot: ikki sinf bir-biriga kirib turgan yoy shaklida joylashgan, `noise` qancha katta bo'lsa, ular shuncha aralashgan. 5-mavzudagi kabi uchga bo'lamiz va hozircha faqat o'qitish va tekshiruv qismlariga qaraymiz.

Ishga tushirishdan oldin taxmin qiling: `k = 1` da o'qitish aniqligi nechaga teng bo'ladi?

```python try
from sklearn.datasets import make_moons
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier

X, y = make_moons(n_samples=300, noise=0.35, random_state=0)
X_q, X_test, y_q, y_test = train_test_split(X, y, test_size=0.25, random_state=0, stratify=y)
X_tr, X_val, y_tr, y_val = train_test_split(X_q, y_q, test_size=0.33, random_state=0, stratify=y_q)
print("Qismlar:", len(X_tr), "/", len(X_val), "/", len(X_test))
for k in (1, 3, 5, 9, 15, 25, 51, 101):
    m = KNeighborsClassifier(n_neighbors=k).fit(X_tr, y_tr)
    print(f"k = {k:>3} | o'qitish: {m.score(X_tr, y_tr):.3f} | tekshiruv: {m.score(X_val, y_val):.3f}")
```

**Kod izohi:**
- Birinchi `train_test_split` 25% ni test uchun qulflaydi, ikkinchisi qolganidan tekshiruv qismini ajratadi. Ikkala bo'linishda ham `stratify` bor.
- Ikkala belgi bir xil o'lchovda (taxminan −1.5 dan 2.5 gacha), shuning uchun bu misolda masshtablash shart emas.
- **Kutilayotgan natija:** qismlar `150 / 75 / 75`. `k = 1`: o'qitish `1.000`, tekshiruv `0.827`. `k = 25`: `0.893` va `0.933`. `k = 101`: `0.740` va `0.840`.

Uch hududni ajrating. `k = 1` da o'qitish va tekshiruv orasida 17 foiz oraliq bor, bu overfitting. `k` 5 dan 51 gacha bo'lganda tekshiruv aniqligi 0.907–0.933 oralig'ida, bu muvozanat hududi. `k = 101` da ikkala aniqlik ham tushadi, chunki 150 ta nuqtadan 101 tasi ovoz beradi va model yoylarni ko'rmay qoladi, bu underfitting.

```quiz
question: k-NN da o'qitish aniqligi 1.000, tekshiruv aniqligi 0.79. k ni qanday o'zgartirishni sinab ko'rish kerak?
options:
  - k ni kamaytirish, chunki model hali o'qitish ma'lumotini to'liq o'rganmagan
  - k ni oshirish, chunki katta farq overfitting belgisi va kattaroq k chegarani silliqlaydi
  - k ni o'zgartirmasdan test to'plamini kattalashtirish
  - k ni o'zgartirishning foydasi yo'q, faqat masshtablash yordam beradi
answer: B
explain: O'qitishda mukammal, tekshiruvda ancha past natija overfitting belgisi. k-NN da murakkablik k kamayganda ortadi, demak k ni oshirish kerak. Masshtablash ham muhim, lekin bu tashxisning javobi emas.
```

## k ni tekshiruv to'plami bilan tanlash

Endi `k` ni tizimli tanlaymiz. Tartib 5-mavzudagidek:

1. Test qismi qulflanadi va tanlovda qatnashmaydi.
2. Har bir nomzod `k` o'qitish qismida o'qitilib, [[tekshiruv to'plamida|validation-set]] baholanadi.
3. Eng yaxshi `k` bilan model o'qitish va tekshiruv qismlari birgalikda qayta o'qitiladi va testda **bir marta** baholanadi.

Natijalarni lug'atga yig'ish qulay: kalit — `k`, qiymat — aniqlik. Eng katta qiymatli kalitni `max(lug'at, key=lug'at.get)` beradi, bu 5-mavzudagi `min(..., key=...)` ning teskarisi.

```python try
from sklearn.datasets import make_moons
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier

X, y = make_moons(n_samples=300, noise=0.35, random_state=0)
X_q, X_test, y_q, y_test = train_test_split(X, y, test_size=0.25, random_state=0, stratify=y)
X_tr, X_val, y_tr, y_val = train_test_split(X_q, y_q, test_size=0.33, random_state=0, stratify=y_q)

val_aniqlik = {}
for k in range(1, 102, 2):
    val_aniqlik[k] = KNeighborsClassifier(n_neighbors=k).fit(X_tr, y_tr).score(X_val, y_val)
eng_yaxshi = max(val_aniqlik, key=val_aniqlik.get)
print("Sinalgan k lar soni:", len(val_aniqlik))
print(f"Eng yaxshi k: {eng_yaxshi} | tekshiruv aniqligi: {val_aniqlik[eng_yaxshi]:.3f}")

yakuniy = KNeighborsClassifier(n_neighbors=eng_yaxshi).fit(X_q, y_q)
print(f"Yakuniy test aniqligi: {yakuniy.score(X_test, y_test):.3f}")
```

**Kod izohi:**
- `range(1, 102, 2)` 1 dan 101 gacha barcha toq sonlarni beradi: 1, 3, 5, ..., 101.
- `val_aniqlik[k] = ...` har bir `k` uchun tekshiruv aniqligini lug'atga yozadi.
- `max(val_aniqlik, key=val_aniqlik.get)` qiymati eng katta bo'lgan **kalitni** qaytaradi. Bir nechta kalit teng bo'lsa, lug'atda birinchi uchraganini, ya'ni eng kichik `k` ni beradi.
- **Kutilayotgan natija:** 51 ta `k` sinaladi, eng yaxshi `k = 13` (tekshiruv `0.933`), yakuniy test aniqligi `0.947`.

Bitta tafsilotga e'tibor bering: tekshiruv qismida atigi 75 ta nuqta bor, ya'ni aniqlik 1/75 ≈ 0.013 qadam bilan o'zgaradi. Shu sababli 13, 21, 23, 25, 37, 41, 43 va 51 — sakkizta `k` bir xil `0.933` natija berdi. Tanlov amalda tenglikda birinchi turgan qiymatga tushdi. Bu keyingi qadamdagi muammoning birinchi belgisi.

**Ko'p uchraydigan xatolar:** `k` ni test aniqligi bo'yicha tanlab, o'sha test aniqligini hisobotga yozish. 5-mavzuda ko'rganimizdek, bunday baho optimistik bo'ladi: test tanlovga aralashdi.

## Bitta bo'linish nega beqaror

Oldingi tajribani takrorlaymiz, faqat tekshiruv qismini ajratadigan `random_state` ni almashtiramiz. Ma'lumot, model va nomzod `k` lar bir xil. Agar tanlov ishonchli bo'lsa, har safar taxminan bir xil `k` chiqishi kerak.

Ishga tushirishdan oldin taxmin qiling: oltita bo'linishda nechta har xil `k` tanlanadi?

```python try
from sklearn.datasets import make_moons
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier

X, y = make_moons(n_samples=300, noise=0.35, random_state=0)
X_q, X_test, y_q, y_test = train_test_split(X, y, test_size=0.25, random_state=0, stratify=y)

for seed in range(6):
    X_tr, X_val, y_tr, y_val = train_test_split(X_q, y_q, test_size=0.33, random_state=seed, stratify=y_q)
    val_aniqlik = {k: KNeighborsClassifier(n_neighbors=k).fit(X_tr, y_tr).score(X_val, y_val)
                   for k in range(1, 102, 2)}
    eng_yaxshi = max(val_aniqlik, key=val_aniqlik.get)
    print(f"random_state = {seed} | tanlangan k: {eng_yaxshi:>2} | tekshiruv aniqligi: {val_aniqlik[eng_yaxshi]:.3f}")
```

**Kod izohi:**
- Test qismi o'zgarmaydi (`random_state=0`), faqat qolgan 225 ta nuqta o'qitish va tekshiruvga har safar boshqacha bo'linadi.
- `{k: ... for k in ...}` lug'at generatori: oldingi qadamdagi `for` tsiklining qisqa yozuvi.
- **Kutilayotgan natija:** tanlangan `k` lar `13`, `9`, `15`, `3`, `5`, `19`; eng yaxshi tekshiruv aniqligi `0.880` dan `0.973` gacha.

Oltita bo'linish, oltita har xil javob. `k = 3` ham, `k = 19` ham "eng yaxshi" bo'lib chiqdi, eng yaxshi natija esa 9 foiz oralig'ida tebrandi. Sabab model emas: tekshiruv to'plami kichik va qaysi nuqtalar unga tushgani natijani sezilarli o'zgartiradi. Bunday tanlovga tayanib "bu ma'lumot uchun eng yaxshi k = 13" deb aytib bo'lmaydi.

Yechim g'oyasi tabiiy: bitta bo'linish o'rniga ma'lumotni bir necha marta navbat bilan bo'lib, har bir `k` ni hammasida baholash va natijalarni o'rtachalash. Bu [[cross-validation]] — keyingi mavzu. U yerda birinchi tajriba aynan shu kuzatuvdan boshlanadi: bitta model faqat `random_state` o'zgarganda qanchalik turlicha baholanishini ko'rasiz.

```quiz
question: Oltita bo'linishda oltita har xil k tanlandi. Bundan qanday to'g'ri xulosa chiqadi?
options:
  - k-NN bu ma'lumot uchun yaroqsiz, boshqa model kerak
  - Tekshiruv to'plami kichik bo'lgani uchun bitta bo'linishdagi tanlov tasodifga ko'p bog'liq
  - Eng ko'p tekshiruv aniqligi bergan bo'linish to'g'ri, qolganlarini e'tiborsiz qoldirish kerak
  - random_state ni har doim 0 qilib qo'ysak muammo yo'qoladi
answer: B
explain: Model va ma'lumot o'zgarmadi, faqat bo'linish o'zgardi. Eng yaxshi bo'linishni tanlash yana tasodifga tayanish. random_state ni qotirish natijani takrorlanadigan qiladi, lekin ishonchli qilmaydi.
```

## O'lchov la'nati va k-NN chegaralari

k-NN ikki holatda yomon ishlaydi.

**Keraksiz belgilar ko'p bo'lsa.** Masofa barcha belgilarni teng hisobga oladi. Nishonga aloqasi yo'q ustunlar ham masofaga qo'shiladi va haqiqiy qo'shnilarni "begona" nuqtalardan ajratib bo'lmay qoladi. Belgilar soni juda katta bo'lsa, yana bir hodisa yuz beradi: barcha nuqtalar bir-biridan deyarli bir xil uzoqlikda bo'lib qoladi. Buni **o'lchov la'nati** (curse of dimensionality) deyishadi.

**Ma'lumot katta bo'lsa.** Har bir bashorat uchun barcha o'qitish nuqtalarigacha masofa hisoblanadi. Million qatorli jadvalda bu sekin va ko'p xotira talab qiladi.

Ikkala ta'sirni ko'raylik. Yarim oy ma'lumotiga butunlay tasodifiy ustunlar qo'shamiz, so'ng tasodifiy nuqtalar to'plamida eng yaqin va eng uzoq masofani solishtiramiz.

```python try
import numpy as np
from sklearn.datasets import make_moons
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = make_moons(n_samples=300, noise=0.35, random_state=0)
rng = np.random.default_rng(0)
for n_shovqin in (0, 2, 10, 50):
    X_n = np.hstack([X, rng.normal(size=(300, n_shovqin))])
    X_tr, X_te, y_tr, y_te = train_test_split(X_n, y, test_size=0.3, random_state=0, stratify=y)
    model = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=15)).fit(X_tr, y_tr)
    print(f"belgilar: {X_n.shape[1]:>2} (shovqin: {n_shovqin:>2}) | test aniqligi: {model.score(X_te, y_te):.3f}")

for d in (2, 100, 1000):
    nuqtalar = rng.uniform(size=(500, d))
    masofa = np.linalg.norm(nuqtalar[1:] - nuqtalar[0], axis=1)
    print(f"o'lcham {d:>4} | eng yaqin / eng uzoq masofa: {masofa.min() / masofa.max():.2f}")
```

**Kod izohi:**
- `np.hstack` ikki massivni yonma-yon ulaydi: 2 ta foydali belgi va `n_shovqin` ta tasodifiy ustun.
- `make_pipeline(StandardScaler(), KNeighborsClassifier(...))` 5-mavzudagi kabi masshtablashni model bilan birga o'qitadi, `fit` paytida scaler faqat `X_tr` ni ko'radi.
- Ikkinchi qismda 500 ta tasodifiy nuqtadan birinchisigacha qolgan 499 tasining masofasi hisoblanadi (`axis=1` — har qator bo'yicha). Nisbat 1 ga yaqin bo'lsa, "eng yaqin" va "eng uzoq" deyarli farq qilmaydi.
- **Kutilayotgan natija:** test aniqligi `0.878` (2 belgi), `0.789` (4), `0.756` (12), `0.656` (52). Nisbat: 2 o'lchamda `0.02`, 100 da `0.71`, 1000 da `0.89`.

Ikkita tasodifiy ustun qo'shilishining o'zi aniqlikni 9 foizga tushirdi. Ikki o'lchamda eng yaqin nuqta eng uzoqdagidan 50 marta yaqin, 1000 o'lchamda esa farq atigi 11 foiz. Amaliy xulosa: k-NN oldidan keraksiz belgilarni olib tashlash yoki o'lchamni kamaytirish (PCA mavzusida ko'rasiz) foydali. Ko'p belgili ma'lumotda chiziqli modellar yoki daraxtlar ko'pincha yaxshiroq ishlaydi.

**k-NN qachon yaxshi tanlov:** belgilar soni kam va hammasi mazmunli, ma'lumot o'rtacha hajmda, sinflar chegarasi murakkab (chiziqli emas). Shuningdek, yangi misol qo'shilganda modelni "qayta o'qitish" kerak emas, uni shunchaki xotiraga qo'shish yetadi.

```quiz
question: 30 ta belgili jadvalga k-NN qo'llandi. Shundan 25 tasi nishonga aloqasiz ekani ma'lum bo'ldi. Ularni olib tashlash k-NN ga qanday ta'sir qiladi?
options:
  - Odatda yaxshilaydi, chunki masofa endi faqat mazmunli belgilardan hisoblanadi
  - Ta'sir qilmaydi, chunki k-NN aloqasiz belgilarga avtomatik kichik og'irlik beradi
  - Odatda yomonlashtiradi, chunki ma'lumot kamayadi
  - Faqat bashorat tezligi o'zgaradi, aniqlik bir xil qoladi
answer: A
explain: k-NN da belgilar uchun og'irlik o'rganilmaydi, har bir ustun masofaga teng qo'shiladi. Aloqasiz ustunlar haqiqiy qo'shnilarni yashiradi. Tajribada 2 ta tasodifiy ustunning o'zi aniqlikni 0.878 dan 0.789 ga tushirdi.
```

## A07 ga tayyorlov va mustaqil mashq

A07 "k-NN va qarorlar daraxti" topshirig'i qarorlar daraxti mavzusidan keyin beriladi. Uning k-NN qismi to'liq shu mavzuga tayanadi:

1. **k-NN qismi** — "Masshtablash amalda" qadami. Shartda `StandardScaler` faqat o'qitish qismida o'qitiladi va k-NN masshtablangan belgilarda o'qitiladi. Test aniqligi `score` bilan hisoblanadi.
2. **Daraxt qismi** — qarorlar daraxti mavzusida. Shartda daraxt **masshtablanmagan** belgilarda o'qitiladi. Nega bunday ekanini shu mavzuning masofa haqidagi qadamidan o'ylab ko'ring.
3. **Taqqoslash** — ikki modelning test aniqligini solishtirish. Teng bo'lgan holat uchun shartda qoida bor.
4. **Qo'shimcha topshiriq** — bir nechta toq `k` ni sinab, aniqliklarni lug'atga yozish. "k ni tekshiruv to'plami bilan tanlash" qadamidagi lug'at va `max(..., key=...)` usuli shu yerda kerak bo'ladi.
5. **Mustaqil topshiriq** — `k` bo'yicha o'qitish va test aniqligi chiziqlari. "k ning ta'siri" qadamidagi uch hudud (overfitting, muvozanat, underfitting) grafikda qanday ko'rinishini oldindan tasavvur qiling.

Boshlashdan oldin o'zingizni tekshiring:

- `scaler.fit` ni qaysi qismda chaqirasiz, `transform` ni esa qaysilarida?
- `k = 1` da o'qitish aniqligi nechaga teng bo'lishini hisoblamasdan ayta olasizmi? Nega?
- Test aniqligiga qarab `k` tanlasangiz, u aniqlikni yakuniy baho deb yozish mumkinmi?
- Uch sinfli datasetda `k = 4` olinsa, ovozlar teng bo'lishi mumkinmi?

**Mustaqil mashq (baholanmaydi):** `digits` datasetida (8×8 piksel, `digit` ustuni) k-NN ni `k = 1, 3, 5, 9, 15` bilan sinang. Piksellar bir xil o'lchovda (0–16), shuning uchun avval masshtablashsiz, keyin `StandardScaler` bilan ishlating. Bu safar farq katta chiqadimi? Natijani wine tajribasi bilan solishtirib, sababini bir gap bilan yozing.

## Xulosa va o'z-o'zini tekshirish

**Asosiy fikrlar:**

- k-NN `fit` da hech narsa o'rganmaydi, faqat ma'lumotni saqlaydi. Bashorat — eng yaqin `k` ta misolning ko'pchilik ovozi, `predict_proba` esa ovozlar ulushi.
- Masofa sonlarning kattaligiga qaraydi. Katta birlikdagi belgi masofani boshqarib qo'yadi, shuning uchun k-NN dan oldin standartlashtirish shart, scaler esa faqat o'qitish qismida o'qitiladi.
- Kichik `k` overfittingga (`k = 1` da o'qitish aniqligi doim 1.0), juda katta `k` underfittingga olib keladi.
- `k` tekshiruv to'plamida tanlanadi, test esa oxirida bir marta ochiladi. Kichik tekshiruv to'plamida tanlov bo'linishga qarab keskin o'zgaradi.
- Keraksiz belgilar va juda ko'p o'lcham k-NN ni zaiflashtiradi, katta datasetda esa bashorat sekin.

**O'zingizni tekshiring:**

1. Do'stingiz k-NN ni masshtablashsiz o'qitib, "aniqlik 0.68, demak bu ma'lumotda k-NN yomon" dedi. Unga qanday tajribani taklif qilasiz?
2. Nega k-NN da murakkablik `k` kamayganda ortadi, polinomda esa daraja oshganda ortadi? Ikkalasini qaror chegarasi orqali tushuntiring.
3. 2000 qatorli jadvalda `k` ni tekshiruv to'plami bilan tanladingiz va `k = 7` chiqdi. Bu tanlovga qanchalik ishonasiz va uni qanday tekshirasiz?

**Keyingi mavzu:** cross-validation. Bitta bo'linishning beqarorligini ko'rdik, endi ma'lumotni `k` ta bo'lakka bo'lib, har bir giperparametrni barcha bo'laklarda baholaymiz va k-NN ning `k` sini ham shu yo'l bilan ishonchli tanlaymiz.

**Manbalar:**

- G. James va boshq. *An Introduction to Statistical Learning*, 2-nashr, Springer, 2021 — 2.2.3-bo'lim (K-nearest neighbors), 4.7.6 (k-NN laboratoriyasi).
- T. Hastie, R. Tibshirani, J. Friedman. *The Elements of Statistical Learning*, 2-nashr, Springer, 2009 — 2.3.2 va 2.5-bo'limlar (eng yaqin qo'shnilar, yuqori o'lchamdagi lokal usullar), 13-bob.
- A. Géron. *Hands-On Machine Learning*, 3-nashr, O'Reilly, 2022 — 2-bob ("Feature Scaling and Transformation").
- scikit-learn hujjati: "Nearest Neighbors" (1.6-bo'lim), "Importance of Feature Scaling" misoli.

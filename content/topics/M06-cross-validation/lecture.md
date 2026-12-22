# Cross-validation

## Bu mavzuda nimani o'rganamiz

Avvalgi mavzularda bir nechta model qurdik: logistik regressiya, k-NN, Ridge va Lasso. Endi savol tug'iladi: qaysi biri yaxshiroq va uning giperparametrini qanday tanlaymiz? 5-mavzuda bu savolga tekshiruv to'plami bilan javob bergan edik, lekin u kichik bo'lsa tanlov tasodifga bog'liq bo'lib qolishini ham ko'rdik. Cross-validation shu muammoning standart yechimi va ML muhandisining kundalik vositasi.

Mavzu oxirida siz quyidagilarni bajara olasiz:

1. Bitta tasodifiy bo'linishga asoslangan baho nega ishonchsiz ekanini **tushuntirasiz**.
2. k-fold cross-validation natijasini o'rtacha ± standart og'ish ko'rinishida **hisoblaysiz va izohlaysiz**.
3. Masalaga mos bo'lish sxemasini (aralashtirish, stratifikatsiya, vaqt qatori, guruhlar) **tanlaysiz**.
4. Ishlov berish qadamlarini pipeline ichiga joylab, cross-validation dagi ma'lumot sizishini **oldini olasiz**.
5. GridSearchCV bilan giperparametr **tanlaysiz** va ikki modelni bir xil bo'linishlarda **adolatli solishtirasiz**.

**Oldingi bilim:** 5-mavzu (tekshiruv to'plami, giperparametr), logistik regressiya, k-NN va metrikalar mavzulari, 2-mavzudagi ma'lumot sizishi.

**Shu mavzuga bog'langan amaliy topshiriq:** A10 "k-fold va GridSearch".

## Bitta bo'linish nega yetarli emas

`train_test_split` qaysi qatorlarni testga yuborishni tasodifan tanlaydi. Testga "oson" misollar tushsa aniqlik baland chiqadi, chegaraviy misollar tushsa — past. Yuzlab qatorli datasetda bu tebranish bir necha foizga yetadi, ya'ni ikki model orasidagi haqiqiy farqdan ham katta bo'lishi mumkin.

Bitta modelni o'zgartirmasdan, faqat `random_state` ni almashtirib 10 marta baholab ko'raylik. Ishga tushirishdan oldin taxmin qiling: eng past va eng yuqori natija orasidagi farq qancha bo'ladi?

```python try
import mlab
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

df = mlab.load("wine")
X, y = df.drop(columns="cultivar"), df["cultivar"]
natijalar = []
for seed in range(10):
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=seed)
    model = make_pipeline(StandardScaler(), KNeighborsClassifier(5)).fit(X_tr, y_tr)
    natijalar.append(model.score(X_te, y_te))
print("10 ta bo'linish:", np.round(natijalar, 3))
print(f"Eng past: {min(natijalar):.3f} | eng yuqori: {max(natijalar):.3f}")
```

**Kod izohi:**
- Model va ma'lumot o'zgarmaydi, faqat `random_state` qaysi 36 ta vino testga tushishini belgilaydi.
- `make_pipeline(StandardScaler(), KNeighborsClassifier(5))` k-NN dan oldin belgilarni masshtablaydi, chunki k-NN masofaga tayanadi.
- **Kutilayotgan natija:** aniqlik `0.917` dan `1.000` gacha o'zgaradi. Bir xil model 8 foiz farq bilan baholanishi mumkin.

Agar boshqa model `random_state=3` bilan 0.944 olsa, u bu modeldan yaxshimi? Bitta bo'linishga qarab bunga javob berib bo'lmaydi.

## k-fold cross-validation qanday ishlaydi

[[k-fold cross-validation|cross-validation]] ma'lumotni `k` ta teng bo'lakka (fold) ajratadi va `k` marta tajriba o'tkazadi. Har safar bitta bo'lak [[tekshiruv|validation-set]] uchun chetga olinadi, model qolgan `k − 1` bo'lakda o'qitiladi. Natijada har bir misol aynan bir marta tekshiruvda qatnashadi va biz bitta emas, `k` ta baho olamiz.

**Qo'lda ko'raylik.** 10 ta misol (0..9) va `k = 5`. Aralashtirilgandan keyin bo'laklar quyidagicha bo'lishi mumkin: {2, 9}, {4, 6}, {0, 3}, {1, 7}, {5, 8}. Birinchi tajribada model 8 ta misolda o'qitilib, 2 va 9 da tekshiriladi, ikkinchisida 4 va 6 da, va hokazo. Baholar 0.90, 0.85, 0.95, 0.90, 0.80 chiqsa, natija o'rtacha 0.88 va standart og'ish 0.05 deb yoziladi: **0.88 ± 0.05**. Standart og'ish bahoning qanchalik barqarorligini ko'rsatadi.

```python try
import mlab
import numpy as np
from sklearn.model_selection import KFold, cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

for i, (tr, va) in enumerate(KFold(n_splits=5, shuffle=True, random_state=1).split(np.arange(10)), 1):
    print(f"{i}-tajriba | o'qitish: {tr} | tekshiruv: {va}")

df = mlab.load("wine")
X, y = df.drop(columns="cultivar"), df["cultivar"]
cv = KFold(n_splits=5, shuffle=True, random_state=0)
baholar = cross_val_score(make_pipeline(StandardScaler(), KNeighborsClassifier(5)), X, y, cv=cv)
print("5 ta bo'lak:", baholar.round(3))
print(f"Natija: {baholar.mean():.3f} ± {baholar.std():.3f}")
```

**Kod izohi:**
- `KFold(n_splits=5, shuffle=True, random_state=1)` bo'lish qoidasini yaratadi. `.split(...)` har tajriba uchun o'qitish va tekshiruv qatorlari raqamlarini beradi.
- `cross_val_score(model, X, y, cv=cv)` shu `cv` bo'yicha modelni 5 marta o'qitib, 5 ta baho massivini qaytaradi.
- **Kutilayotgan natija:** birinchi qismda tekshiruv bo'laklari `[2 9]`, `[4 6]`, `[0 3]`, `[1 7]`, `[5 8]`. Ikkinchi qismda baholar `[0.972 0.917 0.944 1. 1.]`, natija `0.967 ± 0.032`.

`k` qancha bo'lishi kerak? Amalda 5 yoki 10. `k` katta bo'lsa har bir model ko'proq ma'lumotda o'qitiladi, lekin hisob `k` marta uzoqroq davom etadi.

```quiz
question: 200 qatorli datasetda 5-fold cross-validation o'tkazildi. Har bir tajribada model nechta qatorda o'qitiladi?
options:
  - "40"
  - "160"
  - "200"
  - "195"
answer: B
explain: Har tajribada bitta bo'lak (200 / 5 = 40 qator) tekshiruvga olinadi, model qolgan 160 qatorda o'qitiladi.
```

## Aralashtirish va stratifikatsiya

Ko'p datasetlar biror tartibda saqlanadi. `iris` jadvalida avval 50 ta `setosa`, keyin 50 ta `versicolor`, keyin 50 ta `virginica` keladi. Uni aralashtirmasdan 3 bo'lakka bo'lsak, har bir tajribada model tekshiruvdagi gul turini umuman ko'rmagan bo'ladi. Natija qanday chiqishini taxmin qiling va tekshiring.

```python try
import mlab
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import KFold, StratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

df = mlab.load("iris")
X, y = df.drop(columns="species"), df["species"]
model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
for nom, cv in [
    ("KFold, aralashtirmasdan", KFold(n_splits=3)),
    ("KFold, aralashtirib", KFold(n_splits=3, shuffle=True, random_state=0)),
    ("StratifiedKFold", StratifiedKFold(n_splits=3, shuffle=True, random_state=0)),
]:
    print(f"{nom:<24} | {cross_val_score(model, X, y, cv=cv).round(3)}")
```

**Kod izohi:**
- `KFold(n_splits=3)` qatorlarni tartibi bo'yicha uchga bo'ladi: 0–49, 50–99, 100–149.
- `shuffle=True` bo'lishdan oldin qatorlarni aralashtiradi, `random_state` esa aralashtirishni takrorlanadigan qiladi.
- `StratifiedKFold` har bo'lakda sinflar ulushini butun datasetdagidek saqlaydi.
- **Kutilayotgan natija:** aralashtirmasdan `[0. 0. 0.]`, aralashtirib `[0.94 0.96 0.96]`, stratifikatsiya bilan `[0.96 0.96 0.94]`.

Nol aniqlik model yomonligidan emas, bo'lishning xatosidan. Shuning uchun ikki qoidani yodda tuting. Birinchi: ma'lumot tartiblangan bo'lishi mumkin bo'lsa, `shuffle=True` bering. Ikkinchi: tasniflashda, ayniqsa sinflar [[nomutanosib|class-imbalance]] bo'lsa, `StratifiedKFold` dan foydalaning. Qulay tomoni: `cross_val_score` va `GridSearchCV` ga `cv=5` deb son bersangiz, tasniflash modeli uchun ular o'zi stratifikatsiyalangan bo'lishni tanlaydi, lekin aralashtirmaydi.

## Pipeline va ma'lumot sizishi

2-mavzuda ko'rgan qoidamiz cross-validation da yanada muhim: ma'lumotdan biror narsa "o'rganadigan" har qanday qadam (masshtablash, bo'shliqlarni to'ldirish, belgi tanlash) faqat o'qitish qismida o'rganilishi kerak. CV da esa o'qitish qismi har tajribada boshqa. Demak, bu qadamlar har tajriba ichida qaytadan bajarilishi kerak. Buni [[pipeline]] avtomatik qiladi.

Xatoning qanchalik katta bo'lishi mumkinligini klassik tajribada ko'ramiz. 100 ta obyekt, 5000 ta **butunlay tasodifiy** belgi va tasodifiy sinflar. Bu ma'lumotdan hech narsa o'rganib bo'lmaydi, halol aniqlik taxminan 0.5 bo'lishi kerak. Avval butun ma'lumotdan eng "foydali" 20 ta belgini tanlab, keyin CV qilamiz, so'ng xuddi shu ishni pipeline ichida bajaramiz.

```python try
import numpy as np
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline

rng = np.random.default_rng(0)
X = rng.normal(size=(100, 5000))
y = rng.integers(0, 2, 100)

X_tanlangan = SelectKBest(f_classif, k=20).fit_transform(X, y)
xato = cross_val_score(LogisticRegression(max_iter=1000), X_tanlangan, y, cv=5).mean()
pipe = make_pipeline(SelectKBest(f_classif, k=20), LogisticRegression(max_iter=1000))
halol = cross_val_score(pipe, X, y, cv=5).mean()
print(f"Tanlov CV dan oldin: {xato:.2f}")
print(f"Tanlov pipeline ichida: {halol:.2f}")
```

**Kod izohi:**
- `SelectKBest(f_classif, k=20)` har bir belgining sinflar bilan bog'liqligini baholab, eng kuchli 20 tasini qoldiradi. 5000 ta tasodifiy belgi orasida tasodifan "bog'liq" ko'rinadiganlari doim topiladi.
- Birinchi holatda tanlov tekshiruv qatorlarini ham ko'rgan, ya'ni javob CV dan oldin "sizib" ketgan.
- Pipeline ichida esa tanlov har tajribada faqat o'qitish qismida qilinadi.
- **Kutilayotgan natija:** `0.85` va `0.48`. Birinchi son butunlay yolg'on: ma'lumotda o'rganadigan hech narsa yo'q.

Masshtablashdagi sizish odatda bunchalik katta farq bermaydi, lekin qoida bir xil va A10 topshirig'ida ham masshtablash har doim pipeline ichida turadi.

```quiz
question: Talaba avval StandardScaler().fit_transform(X) qildi, keyin natijaga cross_val_score qo'lladi. Asosiy muammo nima?
options:
  - Masshtablash k-NN ga umuman kerak emas
  - Har bir tekshiruv bo'lagining statistikasi masshtablash orqali o'qitishga sizib o'tdi
  - cross_val_score masshtablangan ma'lumotni qabul qilmaydi
  - Bo'laklar soni avtomatik ravishda 1 ga tushadi
answer: B
explain: O'rtacha va standart og'ish butun X dan, ya'ni tekshiruv qatorlaridan ham hisoblandi. To'g'ri yo'l — make_pipeline(StandardScaler(), model).
```

## GridSearchCV: giperparametrni tizimli tanlash

[[GridSearchCV|grid-search]] berilgan giperparametr qiymatlarining har birini cross-validation bilan baholaydi va eng yaxshi o'rtacha natijani berganini tanlaydi. So'ng eng yaxshi qiymat bilan modelni butun berilgan ma'lumotda qayta o'qitadi (`refit=True` standart holat), shuning uchun natija darhol bashoratga tayyor.

Model pipeline ichida bo'lsa, giperparametr nomi **qadam nomi + ikki pastki chiziq + parametr nomi** ko'rinishida yoziladi. `make_pipeline` qadamlarga klass nomini kichik harflarda beradi: `StandardScaler` → `standardscaler`, `LogisticRegression` → `logisticregression`. Demak, logistik regressiyaning `C` parametri `logisticregression__C` deb yoziladi.

To'g'ri tartib 5-mavzudagi bilan bir xil: avval test to'plami qulflanadi, GridSearchCV faqat o'qitish qismida ishlaydi, test esa oxirida bir marta ochiladi.

```python try
import mlab
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

df = mlab.load("breast_cancer")
X, y = df.drop(columns="diagnosis"), df["diagnosis"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=0, stratify=y)

pipe = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
print("Qadam nomlari:", list(pipe.named_steps))
qidiruv = GridSearchCV(
    pipe,
    param_grid={"logisticregression__C": [0.001, 0.01, 0.1, 1, 10, 100]},
    cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=0),
).fit(X_tr, y_tr)
print("Har C uchun o'rtacha CV:", qidiruv.cv_results_["mean_test_score"].round(3))
print("Eng yaxshi:", qidiruv.best_params_, "| CV:", round(qidiruv.best_score_, 3))
print("Yakuniy test aniqligi:", round(qidiruv.score(X_te, y_te), 3))
```

**Kod izohi:**
- `pipe.named_steps` pipeline qadamlarining nomlarini beradi. Parametr nomini adashtirsangiz, GridSearchCV `Invalid parameter` xatosini chiqaradi.
- `cv_results_["mean_test_score"]` har bir `C` qiymati uchun 5 ta bo'lak o'rtachasi. Bu yerda "test" so'zi tekshiruv bo'laklarini bildiradi, bizning qulflangan test to'plamimizni emas.
- `best_params_` va `best_score_` g'olib qiymat va uning o'rtacha CV natijasi. `qidiruv.score(X_te, y_te)` qayta o'qitilgan g'olib modelni test to'plamida baholaydi.
- **Kutilayotgan natija:** qadamlar `['standardscaler', 'logisticregression']`, CV natijalari `[0.88 0.944 0.974 0.977 0.974 0.96]`, eng yaxshi `C = 1` (CV `0.977`), yakuniy test `0.986`.

Natijalar qatoriga qarang: juda kichik `C` (kuchli regulyarizatsiya) underfitting beradi, juda katta `C` esa biroz overfitting. 5-mavzudagi U shakli bu yerda ham ko'rinadi, faqat teskari tomondan, chunki `C` jarimaga teskari.

```quiz
question: Pipeline make_pipeline(StandardScaler(), KNeighborsClassifier()) bo'lsa, k-NN dagi qo'shnilar sonini GridSearchCV da qanday nom bilan berish kerak?
options:
  - n_neighbors
  - kneighborsclassifier__n_neighbors
  - KNeighborsClassifier.n_neighbors
  - kneighborsclassifier_n_neighbors
answer: B
explain: Qadam nomi kichik harflarda, undan keyin ikkita pastki chiziq va parametr nomi. Bitta pastki chiziq yoki qadam nomisiz yozilsa, GridSearchCV xato beradi.
```

## Modellarni adolatli solishtirish

Ikki modelni solishtirishda uch qoidaga amal qilinadi:

1. **Bir xil bo'linishlar.** Ikkala model uchun bitta `cv` obyekti beriladi. Shunda ular aynan bir xil bo'laklarda baholanadi va natijalarni bo'lakma-bo'lak solishtirish mumkin.
2. **Masalaga mos metrika.** Sinflar nomutanosib bo'lsa, faqat aniqlikka qarash aldaydi. `cross_val_score` ga `scoring="f1"` kabi metrika berish mumkin.
3. **Farqni tarqalish bilan solishtirish.** O'rtachalar farqi standart og'ishdan ancha kichik bo'lsa, "g'olib" haqida qat'iy gapirib bo'lmaydi.

Quyidagi sun'iy masalada musbat sinf atigi 20%. Logistik regressiya va k-NN ni bir xil bo'laklarda ikki metrika bilan solishtiramiz.

```python try
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = make_classification(n_samples=300, n_features=8, n_informative=4, weights=[0.8, 0.2], random_state=3)
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
modellar = {
    "logreg": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
    "knn": make_pipeline(StandardScaler(), KNeighborsClassifier(5)),
}
for nom, model in modellar.items():
    for metrika in ("accuracy", "f1"):
        s = cross_val_score(model, X, y, cv=cv, scoring=metrika)
        print(f"{nom:<6} | {metrika:<8} | {s.round(3)} | {s.mean():.3f} ± {s.std():.3f}")
```

**Kod izohi:**
- `weights=[0.8, 0.2]` sinflar nisbatini 80:20 qiladi.
- Bitta `cv` obyekti ikkala modelga beriladi, shuning uchun har ikkalasining 1-bahosi aynan bir xil qatorlarda hisoblangan.
- `scoring="f1"` musbat sinf uchun F1 ni hisoblaydi (metrikalar mavzusi).
- **Kutilayotgan natija:** logreg — aniqlik `0.883 ± 0.030`, F1 `0.666 ± 0.123`; knn — aniqlik `0.937 ± 0.027`, F1 `0.826 ± 0.076`.

Bo'laklarni yonma-yon qo'ying: k-NN beshta bo'lakning beshtasida ham F1 bo'yicha yuqori. Bunday izchil ustunlik bitta o'rtacha sondan ko'ra ishonchliroq dalil. Yana bir kuzatuv: aniqlik bo'yicha farq 5 foiz, F1 bo'yicha esa 16 foiz. Kam uchraydigan sinf muhim bo'lsa, aynan F1 haqiqiy farqni ko'rsatadi.

## Ma'lumot turiga mos sxema

Cross-validation ning asosiy farazi: tekshiruv bo'lagi model uchun haqiqatan "yangi" bo'lishi kerak. Ba'zi ma'lumotlarda tasodifiy bo'lish bu farazni buzadi.

- **Vaqt qatorlari** (kunlik savdo, valyuta kursi): kelajak o'tmishni bashorat qilish uchun ishlatilmasligi kerak. `TimeSeriesSplit` har doim o'tmishda o'qitib, keyingi davrda tekshiradi.
- **Guruhlangan ma'lumot** (bir bemordan bir necha rentgen, bir talabadan bir necha topshiriq): bir guruh ham o'qitishga, ham tekshiruvga tushsa, model "odamni taniydi", kasallikni emas. `GroupKFold` bir guruhni to'liq bitta bo'lakka joylaydi.
- **Juda kichik datasetlar:** `k = 10` yoki bir necha marta takrorlangan k-fold (`RepeatedStratifiedKFold`) bahoni barqarorroq qiladi.
- **Katta datasetlar va og'ir modellar:** bitta yaxshi tekshiruv to'plami ham yetarli bo'lishi mumkin, chunki tebranish kichik, hisob esa qimmat.

```quiz
question: Klinikada har bir bemordan 5 tadan rentgen tasviri olingan. Model tasvir bo'yicha kasallikni aniqlashi kerak. Qaysi bo'lish sxemasi to'g'ri?
options:
  - Oddiy KFold, aralashtirib
  - StratifiedKFold, aralashtirib
  - GroupKFold, guruh sifatida bemor raqami bilan
  - TimeSeriesSplit
answer: C
explain: Bir bemorning tasvirlari o'qitishga ham, tekshiruvga ham tushsa, baho optimistik bo'ladi. GroupKFold bemorning barcha tasvirini bitta bo'lakda saqlaydi.
```

## Amaliy topshiriqqa ko'prik: A10

A10 da sizga dataset va bo'laklar soni beriladi. Topshiriqning har bir qismi shu mavzuning bitta qadamiga to'g'ri keladi:

1. **Cross-validation** — "k-fold cross-validation qanday ishlaydi" va "Aralashtirish va stratifikatsiya" qadamlari. Shartdagi `KFold` parametrlarini (aralashtirish va `random_state`) aynan berilganidek yozing, aks holda natija tekshiruvdagidan farq qiladi.
2. **GridSearch** — "GridSearchCV" qadami. Pipeline ichidagi parametr nomi qoidasi va `best_params_`, `best_score_` atributlari shu yerda.
3. **Taqqoslash** — "Modellarni adolatli solishtirish" qadami. Ikkala model bir xil `cv` obyekti bilan baholanishi shart.

Boshlashdan oldin o'zingizni tekshiring:

- Masshtablash har doim pipeline ichida ekanini tushunasizmi? Pipeline'dan tashqarida `fit_transform` qilsangiz natija boshqacha chiqadi va bu ma'lumot sizishi.
- `best_params_` lug'at qaytaradi. Undan sonni qanday olasiz?
- `best_score_` qaysi ma'lumotdagi natija: tekshiruv bo'laklari o'rtachasimi yoki alohida test to'plamimi?

Topshirgandan keyingi savollar sizning bo'laklar soningiz va `random_state` ingiz haqida bo'lishi mumkin: ular nimani o'zgartirishini bilib oling.

## Xulosa va o'z-o'zini tekshirish

**Asosiy fikrlar:**

- Bitta tasodifiy bo'linish bahosi bir necha foizga tebranadi. k-fold CV `k` ta baho beradi va natija o'rtacha ± standart og'ish ko'rinishida yoziladi.
- Tartiblangan ma'lumotda `shuffle=True` shart, tasniflashda stratifikatsiya, vaqt qatorida `TimeSeriesSplit`, guruhlangan ma'lumotda `GroupKFold`.
- Ma'lumotdan o'rganadigan har qanday ishlov berish qadami pipeline ichida bo'lishi kerak, aks holda CV bahosi yolg'on bo'lishi mumkin.
- GridSearchCV giperparametrni CV bilan tanlaydi. Pipeline ichidagi parametr `qadam__parametr` deb yoziladi.
- Modellar bir xil bo'laklarda, masalaga mos metrika bilan va tarqalishni hisobga olib solishtiriladi. Test to'plami bu jarayonda ishtirok etmaydi.

**O'zingizni tekshiring:**

1. Ikki model 5-fold CV da 0.912 ± 0.040 va 0.918 ± 0.045 natija berdi. Ikkinchisi yaxshiroq deyish mumkinmi? Qanday qo'shimcha dalil yordam beradi?
2. Nega iris jadvalida aralashtirmasdan qilingan 3-fold CV har bir bo'lakda nol aniqlik berdi?
3. Siz do'konning keyingi oylik savdosini bashorat qilasiz. Oddiy `KFold(shuffle=True)` ishlatsangiz qanday xato kelib chiqadi?

**Keyingi mavzu:** qarorlar daraxti. Daraxtning chuqurligini tanlashda shu mavzudagi GridSearchCV dan foydalanamiz.

**Manbalar:**

- G. James va boshq. *An Introduction to Statistical Learning*, 2-nashr, Springer, 2021 — 5.1-bo'lim.
- T. Hastie, R. Tibshirani, J. Friedman. *The Elements of Statistical Learning*, 2-nashr, Springer, 2009 — 7.10-bo'lim ("The Wrong and Right Way to Do Cross-validation", tasodifiy belgilar tajribasi shu yerdan).
- R. Kohavi. "A Study of Cross-Validation and Bootstrap for Accuracy Estimation and Model Selection", IJCAI, 1995.
- scikit-learn hujjati: "Cross-validation: evaluating estimator performance", "Tuning the hyper-parameters of an estimator", "Common pitfalls and recommended practices".

# Tayanch vektorlar mashinasi (SVM)

## Eng keng "ko'cha" g'oyasi

Ikki sinf nuqtalarini tekislikda bir-biridan ajratadigan cheksiz ko'p to'g'ri chiziq chizish mumkin. Oddiy chiziqli model ularning istalgan birini tanlashi mumkin, lekin yangi test nuqtasi kelganda chegaraga juda yaqin o'tgan chiziq oson xato qiladi. [[SVM (Support Vector Machine — tayanch vektorlar mashinasi)|svm]] barcha mumkin bo'lgan chiziqlar orasidan ikki sinfgacha masofasi — **margin ("ko'cha" kengligi)** eng katta bo'lgan chegarani topadi.

Eng qiziq jihati shundaki, bu optimal chegaraning joylashuvini hamma nuqtalar emas, balki faqat "ko'cha" chetida yotgan bir nechta eng yaqin nuqta — [[tayanch vektorlar (support vectors)|support-vector]] belgilaydi. Qolgan uzoq nuqtalarni olib tashlasangiz ham chegara joyidan siljimaydi.

## Chiziqli SVM amalda

`scikit-learn` da tasniflash uchun `SVC` (Support Vector Classifier) sinfi ishlatiladi. Chiziqli chegara olish uchun `kernel="linear"` beramiz. Model o'qitilgach, topilgan tayanch vektorlar `svm.support_vectors_` atributida saqlanadi.

Quyidagi kodda `iris` datasetidan ikki sinfni (`setosa` va `versicolor`) olib, chiziqli SVM o'qitamiz va tayanch vektorlarni halqalar bilan belgilab chizamiz. Grafikda chegaraning aynan o'sha oz sonli tayanch nuqtalarga suyanib turganini ko'rasiz:

```python try
import numpy as np
import matplotlib.pyplot as plt
import mlab
from sklearn.svm import SVC

iris = mlab.load("iris")
ikki = iris[iris["species"] != "virginica"]
X = ikki[["petal_length", "petal_width"]].to_numpy()
y = (ikki["species"] == "versicolor").astype(int).to_numpy()
svm = SVC(kernel="linear", C=1.0).fit(X, y)
print("Jami misollar:", len(X), "| Tayanch vektorlar soni:", len(svm.support_vectors_))
plt.scatter(X[:, 0], X[:, 1], c=y, cmap="coolwarm", s=18)
plt.scatter(svm.support_vectors_[:, 0], svm.support_vectors_[:, 1], s=90, facecolors="none", edgecolors="black")
w, b = svm.coef_[0], svm.intercept_[0]
xs = np.linspace(X[:, 0].min(), X[:, 0].max(), 20)
plt.plot(xs, -(w[0] * xs + b) / w[1], "k-")
plt.xlabel("Gulbarg uzunligi")
plt.ylabel("Gulbarg kengligi")
```

**Kod izohi:**
- `iris[iris["species"] != "virginica"]` — 2D tekislikda aniq chiziqli ajraladigan 2 ta sinfni (`setosa` va `versicolor`, 100 ta misol) ajratadi.
- `SVC(kernel="linear", C=1.0).fit(X, y)` — eng keng bo'shliq (margin) qoldiruvchi chiziqli ajratuvchi tekislikni topadi.
- `svm.support_vectors_` — chegarani belgilovchi tayanch nuqtalar koordinatalarini qaytaradi; ular grafikda qora halqa bilan belgilangan.
- `-(w[0] * xs + b) / w[1]` — $w_0 x_0 + w_1 x_1 + b = 0$ qaror chegarasi to'g'ri chizig'ining $y$ qiymatlarini hisoblaydi.
- **Kutilayotgan natija:** 100 ta nuqtadan atigi bir nechtasi tayanch vektor ekani va qora chiziq ikki sinfni toza ajratishi ko'rinadi.

```quiz
question: SVM'da "tayanch vektorlar" nima?
options:
  - Barcha o'qitish misollari
  - Ajratuvchi chegaraga eng yaqin misollar
  - Modelning koeffitsiyentlari
answer: B
explain: Chegara faqat shu nuqtalarga bog'liq — qolganlarini olib tashlasa ham o'zgarmaydi.
```

## Yumshoq margin va C parametri

Real ma'lumotlarda sinflar kamdan-kam hollarda ideal chiziq bilan xatosiz ajraladi — ular biroz ustma-ust tushadi yoki shovqinli nuqtalar bo'ladi. Shuning uchun SVM **yumshoq margin (soft margin)** ishlatadi va ba'zi nuqtalarning "ko'cha" ichiga kirishiga ruxsat beradi.

Xatoga beriladigan jarima kuchi **`C` parametri** bilan boshqariladi:
- **Katta `C` (masalan, 100):** xatoga qattiq jarima — model har bir nuqtani to'g'ri ajratishga urinadi, margin torayadi, [[overfitting]] xavfi ortadi.
- **Kichik `C` (masalan, 0.1):** ayrim chetki nuqtalarni kechirib, kengroq va barqarorroq margin quradi, ammo juda kichik `C` [[underfitting]] berishi mumkin.

## Yadro (kernel) hiylasi

Sinflar ikki o'lchovli tekislikda chiziq bilan umuman ajralmasa (masalan, halqalar yoki ikki yarim oy shaklida bo'lsa) nima qilamiz? SVM bu yerda matematik jihatdan nihoyatda go'zal [[yadro hiylasidan (kernel trick)|kernel]] foydalanadi: u nuqtalarni bilvosita yuqoriroq o'lchovli fazoga ko'taradi, u yerda esa sinflar oddiy tekislik bilan ajraladi.

Eng ko'p qo'llanadigan yadro — **RBF (Radial Basis Function)**. Unda `gamma` parametri har bir nuqtaning ta'sir radiusini boshqaradi: katta `gamma` chegarani egri-bugri qiladi (overfitting), kichik `gamma` esa silliq qiladi. Quyida `make_moons` ma'lumotida `linear` va `rbf` yadrolarini taqqoslang:

```python try
from sklearn.datasets import make_moons
from sklearn.model_selection import cross_val_score
from sklearn.svm import SVC

Xm, ym = make_moons(200, noise=0.2, random_state=0)
for yadro in ("linear", "poly", "rbf"):
    baho = cross_val_score(SVC(kernel=yadro), Xm, ym, cv=5).mean()
    print(f"kernel = {yadro:<6} | 5-fold CV: {baho:.3f}")
```

**Kod izohi:**
- `make_moons(200, noise=0.2, random_state=0)` — ikkita yarim oy shaklidagi chiziqli ajralmaydigan 200 ta sun'iy nuqta va yorliqlar qaytaradi.
- `SVC(kernel=yadro)` — `linear` (to'g'ri chiziq), `poly` (polinomial) va `rbf` (egri hudud) yadrolarini navbat bilan sinaydi.
- `cross_val_score(..., cv=5).mean()` — har bir yadro uchun 5-fold o'rtacha aniqlikni hisoblaydi.
- **Kutilayotgan natija:** `rbf` yadrosi egri chegara tuza olgani uchun `linear` va `poly` dan yuqori (`~0.95+`) aniqlik beradi.

## Masshtablash nima uchun majburiy?

SVM to'g'ridan-to'g'ri nuqtalar orasidagi [[Evklid masofasi|euclidean-distance]] va skalyar ko'paytmaga tayanadi. Agar bitta belgi minglab birlikda, boshqasi esa `0..1` oralig'ida bo'lsa, katta masshtabli belgi margin yo'nalishini butunlay egallab oladi va RBF yadrosidagi masofa hisoblari deyarli foydasiz bo'lib qoladi.

Shuning uchun SVM dan oldin [[Pipeline|pipeline]] ichida `StandardScaler` qo'yish qat'iy va majburiy amaliy qoida hisoblanadi — bu ham ma'lumot sizishining oldini oladi, ham model aniqligini sezilarli oshiradi. `breast_cancer` datasetida masshtablashning farqini o'zingiz ko'ring:

```python try
import mlab
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

bc = mlab.load("breast_cancer")
Xb, yb = bc.drop(columns="diagnosis"), bc["diagnosis"]
print("Masshtabsiz SVC CV:   ", round(cross_val_score(SVC(), Xb, yb, cv=5).mean(), 3))
print("Standartlangan SVC CV:", round(cross_val_score(make_pipeline(StandardScaler(), SVC()), Xb, yb, cv=5).mean(), 3))
```

**Kod izohi:**
- `SVC()` (default `kernel="rbf"`) — masofalarga tayanuvchi yadro bilan standartlanmagan belgilarda baholanadi.
- `make_pipeline(StandardScaler(), SVC())` — har fold ichida barcha belgilarni o'rtacha `0`, standart og'ish `1` ga keltirib keyin SVM o'qitadi.
- `cross_val_score(..., cv=5).mean()` — ikki yondashuvning 5-fold CV aniqligini qaytaradi.
- **Kutilayotgan natija:** standartlangan `SVC` (`~0.97+`) masshtabsiz `SVC` (`~0.91`) dan sezilarli yaxshi ishlaydi.

## C va gamma parametrlarini birga sozlash

RBF yadroli SVM da `C` (xatoga jarima kuchi) va `gamma` (har bir tayanch nuqtaning ta'sir doirasi) bir-biri bilan uzviy bog'liq. Agar ularni alohida-alohida tanlasak, eng yaxshi juftlikni o'tkazib yuborishimiz mumkin. Shuning uchun amaliyotda [[GridSearchCV|grid-search]] yordamida bu ikki [[giperparametrni|hyperparameter]] logarifmik qadamlar (`0.1, 1, 10` kabi) bo'ylab juftlik sifatida birgalikda qidirish tavsiya etiladi.

Quyidagi kodda `wine` datasetida `Pipeline` bilan birga `C` va `gamma` kombinatsiyalarini 5-fold cross-validation orqali sinab, eng yuqori aniqlik bergan sozlamani topamiz:

```python try
import mlab
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

wine = mlab.load("wine")
Xw, yw = wine.drop(columns="cultivar"), wine["cultivar"]
pipe = make_pipeline(StandardScaler(), SVC(kernel="rbf"))
qidiruv = GridSearchCV(pipe, {"svc__C": [0.1, 1, 10], "svc__gamma": ["scale", 0.01, 0.1]}, cv=5).fit(Xw, yw)
print("Eng yaxshi parametrlar:", qidiruv.best_params_)
print("Eng yaxshi CV aniqlik:", round(qidiruv.best_score_, 3))
```

**Kod izohi:**
- `make_pipeline(StandardScaler(), SVC(kernel="rbf"))` — standartlash va RBF-SVM ni zanjirga ulaydi; `svc__C` va `svc__gamma` zanjir ichidagi `svc` qadami parametrlariga murojaat qiladi.
- `GridSearchCV(pipe, {...}, cv=5).fit(Xw, yw)` — `C` va `gamma` ning `3 × 3 = 9` ta juftligini 5-fold CV da tekshiradi.
- `qidiruv.best_params_` va `qidiruv.best_score_` — eng yuqori natija bergan parametr juftligi va uning o'rtacha aniqligini qaytaradi.
- **Kutilayotgan natija:** optimal `svc__C`, `svc__gamma` va `~0.98` atrofidagi CV aniqlik chop etiladi.

## Interaktiv tajriba: C parametri va chiziqli chegara

Chiziqli tasniflagichlarda (SVM va logistik regressiya) `C` parametri xatolarga beriladigan jarima kuchini boshqaradi: kichik `C` kengroq va silliqroq chegarani (kuchli [[regulyarizatsiya|regularization]]), katta `C` esa o'qitish nuqtalariga qattiq moslashishni tanlaydi.

**Nimaga e'tibor bering:** `C` slayderini kichik va katta qiymatlar o'rtasida o'zgartirganda ajratuvchi chiziqning og'ishi va xato tasniflangan nuqtalar soni qanday o'zgarishini kuzating.

```visual
widget: decision-boundary
title: Chiziqli chegara va C regulyarizatsiyasi
seed: 33
```

```quiz
question: SVM da C parametri juda kichik tanlanganda model qanday xatti-harakat qiladi?
options:
  - Kengroq "ko'cha" (margin) tanlaydi va bir nechta xato nuqtaga ruxsat beradi (kuchli regulyarizatsiya)
  - Barcha nuqtalarni 100% xatosiz ajratishga urinadi
  - Chiziqli modeldan daraxtga o'tib ketadi
answer: A
explain: Kichik C xatolarga kamroq jarima beradi, shuning uchun model shovqinga berilmaydi va kengroq margin saqlaydi.
```

## SVM ning kuchli va zaif tomonlari

SVM kichik va o'rta hajmdagi (bir necha yuzdan o'n minglab qatorgacha), ayniqsa belgilar soni ko'p bo'lgan murakkab nochiziqli datasetlarda (masalan, matn tasnifi, bioinformatika, tibbiy tashxis) juda yuqori aniqlik beradi va xotirani tejamli ishlatadi, chunki [[qaror chegarasini|decision-boundary]] saqlash uchun faqat tayanch vektorlar yetarli.

Asosiy kamchiliklari: yuz minglab qatorli juda katta datasetlarda RBF yadroli SVM o'qitilishi sekinlashadi (`O(n²)`–`O(n³)`), standart holatda to'g'ridan-to'g'ri kalibrlangan ehtimol bermaydi (`probability=True` qo'shimcha hisob talab qiladi) hamda `C`, `gamma` va standartlashga juda sezgir.

```quiz
question: SVM da C parametri juda katta (masalan, 1000) tanlansa, odatda nima kuzatiladi?
options:
  - Margin kengayadi va model soddalashadi
  - Margin torayib, har bir shovqin nuqtasini ajratishga urinadi (overfitting xavfi)
  - RBF yadrosi avtomatik chiziqli yadroga aylanadi
answer: B
explain: Katta C xatolarga qattiq jarima qo'yadi, natijada chegara shovqinli nuqtalarga moslashib ketishi mumkin.
```

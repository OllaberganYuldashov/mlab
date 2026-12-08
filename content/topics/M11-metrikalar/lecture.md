# Model sifati metrikalari

## Nega aniqlik (accuracy) ko'pincha aldaydi?

Tasniflash modelini baholaganda birinchi bo'lib [[accuracy]] (to'g'ri topilganlar ulushi) esga keladi. Agar sinflar taxminan teng (50/50) bo'lsa, accuracy qulay ko'rsatkich. Lekin real masalalarning aksariyati [[nomutanosib (imbalanced)|class-imbalance]]: masalan, 1000 ta bank tranzaksiyasidan atigi 5 tasi firibgarlik yoki 100 bemordan 1 tasi og'ir kasal.

Bunday holatda hech narsani o'rganmasdan hammani "sog'" yoki "halol" deb belgilaydigan mutlaqo foydasiz model **99% accuracy** oladi! Demak, sinflar nomutanosib bo'lganda va har xil xatolarning oqibati turlicha bo'lganda, bizga chuqurroq metrikalar zarur.

## Chalkashlik matritsasi (Confusion Matrix)

Xatolarni turiga qarab ajratish uchun [[chalkashlik matritsasi|confusion-matrix]] tuziladi. Ikki sinfli masalada har bir bashorat to'rt katakdan biriga tushadi:

- **TP (True Positive):** haqiqatda musbat, model ham musbat dedi — to'g'ri ushlandi.
- **FN (False Negative):** haqiqatda musbat, model manfiy dedi — xavfli holat o'tkazib yuborildi.
- **FP (False Positive):** haqiqatda manfiy, model musbat dedi — soxta signal.
- **TN (True Negative):** haqiqatda manfiy, model ham manfiy dedi — to'g'ri rad etildi.

Quyidagi kodda `breast_cancer` datasetida xavfli (`malignant = 1`) o'smalarni aniqlash uchun chalkashlik matritsasini hisoblang:

```python try
import mlab
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

bc = mlab.load("breast_cancer")
X, y = bc.drop(columns="diagnosis"), (bc["diagnosis"] == "malignant").astype(int)
x_tr, x_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, stratify=y, random_state=0)
model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(x_tr, y_tr)
bashorat = model.predict(x_te)
cm = confusion_matrix(y_te, bashorat, labels=[1, 0])
print("Chalkashlik matritsasi [[TP, FN], [FP, TN]]:\n", cm)
```

**Kod izohi:**
- `(bc["diagnosis"] == "malignant").astype(int)` — xavfli (`malignant`) holatni `1`, xavfsizni `0` qilib binar nishonga aylantiradi.
- `confusion_matrix(y_te, bashorat, labels=[1, 0])` — `1` sinfini birinchi qator/ustunga qo'yib `[[TP, FN], [FP, TN]]` ko'rinishidagi `2×2` jadval qaytaradi.
- **Kutilayotgan natija:** asosiy diagonalda (`TP` va `TN`) ko'pchilik to'g'ri bashoratlar, qarama-qarshi diagonalda (`FN` va `FP`) esa juda kam xatolar ko'rinadi.

## Precision, Recall va F1

Chalkashlik matritsasidan uchta eng muhim tasniflash metrikasi kelib chiqadi:

- [[Precision (aniqlilik)|precision]]: `TP / (TP + FP)` — model "musbat" deb signal berganlarining qancha qismi haqiqatan musbat? Spam filtrida muhim xatni spamga tashlamaslik (FP ni kamaytirish) uchun precision yuqori bo'lishi shart.
- [[Recall (to'liqlik / sezgirlik)|recall]]: `TP / (TP + FN)` — haqiqiy musbatlarning qancha qismini topa oldik? Tibbiy tashxisda kasalni o'tkazib yubormaslik (FN ni kamaytirish) uchun recall ustuvor.
- [[F1-score|f1-score]]: `2 · (Precision · Recall) / (Precision + Recall)` — ikkalasining garmonik o'rtachasi; agar ikkalasidan biri juda past bo'lsa, F1 ham past chiqadi.

```python try
import mlab
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

bc = mlab.load("breast_cancer")
X, y = bc.drop(columns="diagnosis"), (bc["diagnosis"] == "malignant").astype(int)
x_tr, x_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, stratify=y, random_state=0)
model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(x_tr, y_tr)
bashorat = model.predict(x_te)
print(classification_report(y_te, bashorat, target_names=["benign", "malignant"], digits=3))
```

**Kod izohi:**
- `classification_report(y_te, bashorat, target_names=[...], digits=3)` — har bir sinf uchun `precision`, `recall`, `f1-score` va `support` (misollar soni) jadvalini matn shaklida qaytaradi.
- `target_names=["benign", "malignant"]` — `0` va `1` raqamlari o'rniga tushunarli sinf nomlarini yozadi; `digits=3` 3 kasr xonasini ko'rsatadi.
- **Kutilayotgan natija:** har ikki sinf uchun `0.95` dan yuqori Precision/Recall/F1 hamda `macro avg` va `weighted avg` satrlari chiqadi.

```quiz
question: Kasallikni aniqlashda eng xavfli xato qaysi va uni qaysi metrika nazorat qiladi?
options:
  - FP — precision
  - FN (kasalni sog' deyish) — recall
  - TN — accuracy
answer: B
explain: Recall past bo'lsa, haqiqiy kasallar o'tkazib yuboriladi.
```

## Precision–Recall murosasi

Precision va recall deyarli har doim bir-biriga qarama-qarshi yo'nalishda harakatlanadi. Agar tasniflash chegarasini yuqori (masalan, `0.9`) qo'ysak, model faqat eng ishonchli holatlarga "musbat" deydi — **precision** 100% ga yaqinlashadi, lekin ko'plab haqiqiy holatlar qolib ketib **recall** tushadi.

Chegarani past (masalan, `0.2`) qo'ysak, deyarli barcha haqiqiy musbatlar ushlanadi (**recall** yuqori), biroq soxta signallar ko'payib **precision** pasayadi. Shuning uchun avval soha talabini aniqlab, so'ng chegarani shunga moslab tanlash kerak.

## ROC egri chizig'i va AUC

Bitta aniq chegaraga bog'lanmasdan modelning umumiy ajratish qobiliyatini baholash uchun **ROC egri chizig'i** chiziladi. Chegarani `1` dan `0` gacha o'zgartirgan sari har bir nuqtada `TPR` (recall) va `FPR` (soxta signal ulushi `FP / (FP + TN)`) hisoblanadi.

Egri chiziq ostidagi yuza [[ROC-AUC|roc-auc]] deyiladi: `1.0` — mukammal ajratish, `0.5` — tanga tashlash (tasodifiy taxmin) darajasi. AUC ning qulayligi shundaki, u chegaraga bog'liq emas va ehtimol beradigan turli modellarni bevosita solishtirish imkonini beradi:

```python try
import matplotlib.pyplot as plt
import mlab
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

bc = mlab.load("breast_cancer")
X, y = bc.drop(columns="diagnosis"), (bc["diagnosis"] == "malignant").astype(int)
x_tr, x_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, stratify=y, random_state=0)
model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(x_tr, y_tr)
p = model.predict_proba(x_te)[:, 1]
fpr, tpr, _ = roc_curve(y_te, p)
auc = roc_auc_score(y_te, p)
plt.plot(fpr, tpr, label=f"LogisticRegression (AUC = {auc:.3f})")
plt.plot([0, 1], [0, 1], "--", color="gray", label="Tasodifiy (0.5)")
plt.xlabel("FPR (soxta signal ulushi)")
plt.ylabel("TPR (recall)")
plt.legend()
print("ROC-AUC:", round(auc, 4))
```

**Kod izohi:**
- `model.predict_proba(x_te)[:, 1]` — `1`-sinf (`malignant`) ehtimollari vektorini oladi (ROC chizish uchun qat'iy sinf emas, ehtimol kerak).
- `roc_curve(y_te, p)` — barcha mumkin bo'lgan chegaralar bo'yicha `(fpr, tpr, thresholds)` massivlarini qaytaradi.
- `roc_auc_score(y_te, p)` — ROC egri chizig'i ostidagi yuzani (`0.5` — tasodifiy, `1.0` — ideal) hisoblaydi.
- `plt.plot([0, 1], [0, 1], "--")` — tasodifiy modelning diagonal chizig'ini taqqoslash uchun chizadi.
- **Kutilayotgan natija:** chap yuqori burchakka yaqin egri chiziq va `0.99` ga yaqin `ROC-AUC` qiymati chiqadi.

## Ko'p sinfli masalada o'rtachalash

Uchta va undan ortiq sinf bo'lganda (masalan, `iris` dagi uch gul turi yoki `wine` dagi uch nav) precision, recall va F1 har bir sinf uchun alohida hisoblanadi ("shu sinf vs qolgan hammasi"), keyin esa yagona songa umumlashtiriladi:
- **Macro average:** barcha sinflar bahosining oddiy arifmetik o'rtachasi — kam sonli (kichik) sinfga ham katta sinf bilan mutlaqo teng ahamiyat beradi.
- **Weighted average:** har sinfning misollar soniga proporsional vaznli o'rtacha, shuning uchun katta sinf natijasi ustunlik qiladi.

Nomutanosib ko'p sinfli datasetlarda kichik sinf sifatini yashirmaslik uchun odatda **macro F1** asosiy ko'rsatkich sifatida kuzatiladi.

## Interaktiv tajriba: qaror chegarasi (threshold) va Precision–Recall murosasi

Tasniflash modelini qayta o'qitmasdan ham, faqat [[threshold (chegara)|threshold]] ni siljitish orqali Precision va Recall o'rtasidagi muvozanatni o'zgartirish mumkin.

**Nimaga e'tibor bering:** `threshold` ni pastga (`0.2`) tushirganingizda ko'proq nuqta ijobiy deb belgilanib Recall oshishini (ammo FP ko'payishini), yuqoriga (`0.8`) ko'targaningizda esa aksincha Precision kuchayishini kuzating.

```visual
widget: decision-boundary
title: Threshold o'zgarganda tasniflash natijasi
seed: 19
```

```quiz
question: Tibbiy skriningda kasallikni o'tkazib yubormaslik (Recall yuqori bo'lishi) uchun threshold qaysi tomonga siljitiladi?
options:
  - Pastga (masalan, 0.5 dan 0.25–0.3 ga)
  - Yuqoriga (masalan, 0.95 ga)
  - Threshold Recall ga ta'sir qilmaydi
answer: A
explain: Chegarani pasaytirish ehtimoli o'rtacha bo'lgan bemorlarni ham qo'shimcha tekshiruvga kiritadi va o'tkazib yuborishni (FN) kamaytiradi.
```

## Regressiya va tasniflash metrikalarini tanlash

Har bir masala turiga to'g'ri baholash metrikasini tanlash muvaffaqiyatning yarmidir, chunki noto'g'ri metrika sizni noto'g'ri model tanlashga yetaklaydi:
- **Muvozanatli tasniflash:** `accuracy`, `F1`, `ROC-AUC`.
- **Nomutanosib tasniflash:** `precision`, `recall`, `F1` va `PR-AUC` (juda kam uchraydigan musbat sinfda ROC-AUC dan ham aniqroq).
- **Regressiya (M04):** [[MAE|mae]] (chetlanuvchilarga chidamli, tushunish eng oson), [[RMSE|rmse]] (katta xatolarni qattiqroq jazolaydi) va [[R²|r2-score]] (tushuntirilgan dispersiya ulushi).

Modelni yaxshilashga kirishishdan oldin aynan qaysi bitta asosiy metrika sizning amaliy maqsadingizga mos kelishini qat'iy belgilab oling.

```quiz
question: 1000 ta xatdan atigi 10 tasi spam bo'lgan nomutanosib datasetda muhim xatlarni spamga tushirib yubormaslik birinchi o'rinda tursa, qaysi metrika ayniqsa muhim?
options:
  - Precision
  - Accuracy
  - RMSE
answer: A
explain: Muhim xatni spam deb belgilash — False Positive (FP); aynan Precision = TP / (TP + FP) soxta signallarni cheklaydi.
```

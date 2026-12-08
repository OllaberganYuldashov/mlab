# MLOps asoslari

## Notebook'dagi model hali mahsulot emas

Ko'plab talabalar model [[test to'plamida|test-set]] 95% aniqlik bergach ish tugadi deb o'ylaydi. Aslida esa haqiqiy hayotda modelni foydalanuvchilarga yetkazish va oylar davomida barqaror ishlatish — alohida katta muhandislik sohasi. **MLOps (Machine Learning Operations)** — dasturiy ta'minot muhandisligi (DevOps) va mashinali o'qitishni birlashtiruvchi amaliyotlar majmuasidir.

MLOps ning maqsadi oddiy: modelni har safar bir xil natija beradigan qilib o'qitish, xavfsiz saqlash, [[API orqali joylashtirish|deployment]], uning ishlab chiqarishdagi sifatini uzluksiz kuzatish va kerak bo'lganda avtomatik qayta o'qitish.

## Takrorlanuvchanlik (Reproducibility)

Agar ikki hafta oldin o'qitilgan a'lo modelni bugun qaytadan o'qitib bo'lmasa, bu jiddiy muammo. **Takrorlanuvchanlik** uchun to'rt narsa qat'iy qayd etilishi kerak: `random_state` (tasodifiy urug'), barcha kutubxonalar versiyasi (`uv.lock` / `requirements.txt`), aynan qaysi ma'lumot versiyasi ishlatilgani hamda barcha oldindan ishlov berish qadamlarining bitta [[Pipeline|pipeline]] da jamlanganligi.

`Pipeline` ishlatilsa, o'qitishda qo'llangan `StandardScaler` yoki kodlash qoidalari ishlab chiqarishda ham xuddi shunday xatosiz takrorlanadi:

```python try
import mlab
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

df = mlab.load("breast_cancer")
X, y = df.drop(columns="diagnosis"), df["diagnosis"]
x_tr, x_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, stratify=y, random_state=0)
pipe = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=0)).fit(x_tr, y_tr)
print("Pipeline qadamlari:", [nom for nom, _ in pipe.steps])
print("Test aniqligi:", round(pipe.score(x_te, y_te), 4))
```

**Kod izohi:**
- `make_pipeline(StandardScaler(), LogisticRegression(..., random_state=0))` — dastlabki ishlov va modelni bitta qayta takrorlanadigan artefaktga birlashtiradi.
- `pipe.steps` — zanjir ichidagi barcha qadamlarning `(nom, obyekt)` juftliklarini qaytaradi.
- `pipe.score(x_te, y_te)` — yangi ma'lumotga xuddi o'sha standartlash qoidasini qo'llab yakuniy test aniqligini hisoblaydi.
- **Kutilayotgan natija:** `['standardscaler', 'logisticregression']` qadamlari va `~0.96+` test aniqligi chop etiladi.

## Modelni saqlash, yuklash va xavfsizlik

O'qitilgan `Pipeline` har so'rovda qaytadan o'qitilmaydi — u diskka artefakt sifatida saqlanadi (scikit-learn uchun odatda **`joblib`**), veb-servis esa ishga tushganda uni bir marta xotiraga yuklab oladi. Model fayli yonida albatta metama'lumotlar (versiya, sana, ma'lumot xeshi, test metrikalari) saqlanishi kerak.

**Xavfsizlik ogohlantirishi:** [[pickle va joblib|serialization]] fayllarini yuklash paytida ixtiyoriy Python kodi bajarilishi mumkin! Shuning uchun noma'lum yoki tashqi manbadan kelgan `.pkl` / `.joblib` faylini hech qachon yuklamang — faqat o'zingizning ishonchli o'qitish tizimingiz yaratgan fayllardan foydalaning:

```python try
import io
import joblib
import mlab
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

df = mlab.load("breast_cancer")
X, y = df.drop(columns="diagnosis"), df["diagnosis"]
pipe = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=0)).fit(X, y)

buf = io.BytesIO()
joblib.dump(pipe, buf)
print("Saqlangan model hajmi:", len(buf.getvalue()), "bayt")
buf.seek(0)
yuklangan = joblib.load(buf)
print("Bashoratlar 100% mosmi:", bool((yuklangan.predict(X) == pipe.predict(X)).all()))
```

**Kod izohi:**
- `io.BytesIO()` — diskka fayl yozmasdan xotirada vaqtinchalik binar bufer yaratadi.
- `joblib.dump(pipe, buf)` — o'qitilgan butun `Pipeline` (scaler + model) ni baytlarga seriyalaydi; `buf.getvalue()` uning hajmini beradi.
- `buf.seek(0)` va `joblib.load(buf)` — o'qish kursorini boshiga qaytarib modelni xotiradan qayta tiklaydi.
- `(yuklangan.predict(X) == pipe.predict(X)).all()` — tiklangan model asl model bilan aynan bir xil bashorat berishini tasdiqlaydi.
- **Kutilayotgan natija:** bir necha kilobaytli model hajmi va `Bashoratlar 100% mosmi: True` chiqadi.

## Modelni API orqali joylashtirish

Saqlangan model foydalanuvchilarga odatda REST API (masalan, Django/FastAPI) orqali taqdim etiladi: mijoz JSON yuboradi → servis kirish ma'lumotini qat'iy tekshiradi (kerakli ustunlar bormi, sonli turdami, mantiqiy oraliqdami, `NaN` yo'qmi) → `pipe.predict_proba` chaqiriladi → natija qaytariladi.

Shuningdek, har bir so'rovning javob vaqti (latency), xatolar soni va model versiyasi strukturali loglarga yozib boriladi (shaxsiy ma'lumotlarsiz!). Kirish tekshiruvi bo'lmasa, bitta noto'g'ri satr butun servisni ishdan chiqarishi mumkin.

## Data Drift va Concept Drift

Model joylashtirilgach, dunyo to'xtab qolmaydi — vaqt o'tishi bilan real ma'lumot o'zgaradi va model sifati asta-sekin pasayadi. Ikki asosiy hodisa farqlanadi:

- [[Data drift|data-drift]]: kirish belgilari taqsimoti o'zgarishi (masalan, sensor almashgani yoki narxlar inflyatsiya sabab oshgani).
- **Concept drift:** kirish va nishon orasidagi bog'liqlikning o'zi o'zgarishi (masalan, yangi turdagi spam yoki xaridorlar didining o'zgarishi).

Quyidagi kodda o'qitish va yangi kelgan ma'lumotlar o'rtachasi orasidagi standartlashgan siljish orqali oddiy drift tekshiruvini sinab ko'ring:

```python try
import numpy as np
import mlab

df = mlab.load("breast_cancer")
rng = np.random.default_rng(0)
oqitish = df["mean_radius"].to_numpy()
yangi_normal = oqitish + rng.normal(0, 0.2, len(oqitish))
yangi_drift = oqitish * 1.15 + rng.normal(0, 0.5, len(oqitish))

for nom, namuna in [("Normal oqim", yangi_normal), ("Uskuna almashgan", yangi_drift)]:
    siljish = (namuna.mean() - oqitish.mean()) / oqitish.std()
    holat = "DRIFT ANIQLANDI!" if abs(siljish) > 0.3 else "Normal"
    print(f"{nom:18s} | siljish = {siljish:+.2f} → {holat}")
```

**Kod izohi:**
- `yangi_normal` va `yangi_drift` — ishlab chiqarishga keladigan ikki xil oqimni (barqaror va `15%` ga siljigan ma'lumot) taqlid qiladi.
- `(namuna.mean() - oqitish.mean()) / oqitish.std()` — yangi oqim o'rtachasi o'qitish taqsimotidan nechta [[standart og'ishga|standard-deviation]] siljiganini hisoblaydi.
- `abs(siljish) > 0.3` — belgilangan chegaradan oshsa ma'lumot siljishi (`DRIFT`) haqida ogohlantirish chiqaradi.
- **Kutilayotgan natija:** `Normal oqim` da siljish `~0.00` (`Normal`), `Uskuna almashgan` da esa `+0.60` atrofida (`DRIFT ANIQLANDI!`) chiqadi.

```quiz
question: Model joylashtirilgandan keyin sifati asta-sekin pasaydi. Eng ehtimolli sabab?
options:
  - Data drift — real ma'lumot o'qitishdagidan farq qila boshlagan
  - Model fayli eskirgan
  - Server soati noto'g'ri
answer: A
explain: Ma'lumot taqsimoti o'zgarsa, eski qonuniyatlar ishlamay qoladi va modelni qayta o'qitish kerak bo'ladi.
```

## Sinovlar, monitoring va yangilash

Ishonchli MLOps tizimida yangi model eski modelni ko'r-ko'rona almashtirmaydi. Avval avtomatik testlar (kod, ma'lumot sxemasi, minimal metrika chegarasi) o'tadi. Keyin yangi versiya xavfsiz sinovdan o'tkaziladi: masalan, **shadow mode** (yangi model fonda [[bashorat|inference]] yozadi, foydalanuvchi hali eskisini ko'radi) yoki **canary / A-B** (avval 10% trafik yangi modelga beriladi).

Agar yangi model real trafikda ham barqaror va sifatli bo'lsa, u to'liq yoqiladi; muammo chiqsa, darhol oldingi versiyaga qaytiladi (**rollback**).

## Interaktiv tajriba: ishlab chiqarishda qaror chegarasini (threshold) sozlash

Model API orqali ishlab chiqarishga chiqarilgach, biznes talabiga qarab [[qaror chegarasini|threshold]] (`threshold`) modelni qayta o'qitmasdan sozlash mumkin (masalan, firibgarlikni aniqlashda yoki spam filtrida).

**Nimaga e'tibor bering:** `threshold` slayderini surib, bitta o'qitilgan modelning o'zida xatolar turi (FP va FN) qanday o'zgarishini kuzating — shuning uchun MLOps da chegara va model metrikalari doimiy monitoring qilinadi.

```visual
widget: decision-boundary
title: Ishlab chiqarishda threshold sozlash va sifat nazorati
seed: 77
```

```quiz
question: Ishlab chiqarishdagi (production) tasniflash modelida noto'g'ri ogohlantirishlar (FP) haddan ko'p bo'lsa, modelni qayta o'qitmasdan qaysi parametrni sozlash mumkin?
options:
  - Qaror chegarasini (threshold) yuqoriroqqa ko'tarish
  - O'qitish ma'lumotini o'chirib tashlash
  - Server vaqt mintaqasini o'zgartirish
answer: A
explain: Threshold'ni ko'tarish modelni faqat yuqori ishonch bilan ijobiy qaror chiqarishga undaydi va noto'g'ri ogohlantirishlarni kamaytiradi.
```

## ML tizimining to'liq hayot sikli

Endi butun kursimiz — M01 dagi ML asoslaridan tortib neyron tarmoqlar va ishlab chiqarishgacha — bitta yaxlit muhandislik halqasiga bog'landi:
`Muammo qo'yish → Ma'lumot va EDA → Tozalash va Pipeline → O'qitish va CV baholash → Saqlash va versiyalash → API orqali joylashtirish → Monitoring va drift → Qayta o'qitish`.

Ushbu halqani avtomatlashtirish, sinovlar bilan himoyalash va har bir qadamni shaffof kuzatish — notebook prototipini ishonchli mahsulotga aylantiruvchi zamonaviy ML muhandisining asosiy mahoratidir.

```quiz
question: Yangi o'qitilgan model versiyasini foydalanuvchilarga ta'sir qilmasdan real trafikda yashirin sinab ko'rish usuli qanday ataladi?
options:
  - Shadow mode (soya rejimi)
  - Data augmentation
  - One-hot kodlash
answer: A
explain: Shadow mode da yangi model real so'rovlarga fonda javob hisoblaydi va natijasi eski model bilan solishtiriladi.
```

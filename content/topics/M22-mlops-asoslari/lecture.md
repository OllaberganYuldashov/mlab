# MLOps asoslari

## Bu mavzuda nimani o'rganamiz

Notebook'da model testda 0.95 aniqlik berdi. Bu hali mahsulot emas. Bank xodimi ertaga ilovaga bitta mijozning ma'lumotini kiritadi va bir soniyada javob kutadi. Bir oydan keyin model qayta o'qitiladi va hech kim eski natijani yo'qotmasligi kerak. Yarim yildan keyin narxlar o'zgaradi va model jimgina adashishni boshlaydi. Modelni shu yo'lda ishonchli olib borish amaliyotlari **MLOps** (Machine Learning Operations) deyiladi.

Mavzu oxirida siz quyidagilarni bajara olasiz:

1. Modelni qayta yaratib bo'ladigan qilish uchun nimalarni qayd etish kerakligini **asoslaysiz**.
2. Lug'at ko'rinishidagi bitta so'rovdan bashorat va uning ishonchini **hisoblaysiz**.
3. O'qitilgan pipeline'ni `pickle` va `joblib` bilan **saqlaysiz va tiklaysiz**, ishonchsiz faylni yuklash xavfini **tushuntirasiz**.
4. Foydalanuvchi kiritgan ma'lumotni **tekshirasiz** va xatoni tushunarli `ValueError` bilan qaytarasiz.
5. Ma'lumot siljishini (data drift) **aniqlaysiz** va yangi modelni xavfsiz joriy qilish usulini **tanlaysiz**.

**Oldingi bilim:** pipeline va masshtablash (M02, M06), `train_test_split` va `stratify` (M05), logistik regressiya va `predict_proba` (M07), metrikalar (M11).

**Shu mavzuga bog'langan amaliy topshiriq:** A15 "Modelni mini-veb ilovaga aylantirish".

## Takrorlanuvchanlik: modelning pasporti

Ikki hafta oldin o'qitilgan modelni bugun aynan qayta yarata olmasangiz, uning xatosini tekshira ham, tuzata ham olmaysiz. Takrorlanuvchanlik (reproducibility) uchun to'rt narsa qayd etiladi:

1. **Tasodif manbalari:** `train_test_split` va modellardagi `random_state`.
2. **Kod va kutubxonalar versiyasi:** `requirements.txt` yoki `uv.lock` faylida aniq versiyalar.
3. **Ma'lumot versiyasi:** qaysi fayl, qaysi sana, qaysi tozalash qoidalari.
4. **Barcha ishlov berish bitta** [[pipeline]] **ichida.** O'qitishda o'rganilgan masshtablash qoidasi bashoratda ham aynan qo'llanadi va uni alohida saqlash esdan chiqmaydi.

Bu mavzuda sun'iy "kredit" datasetidan foydalanamiz: mijozning oylik daromadi (mln so'm), yoshi va qarz ulushi, nishon esa "tasdiq" yoki "rad". Model yonida **pasport** (model card) saqlaymiz: versiya, kutubxona versiyasi, kutilgan ustunlar, sinflar va test natijasi.

Ishga tushirishdan oldin taxmin qiling: `model.feature_names_in_` qaysi ro'yxatni qaytaradi?

```python try
import json
import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

rng = np.random.default_rng(0)
n = 400
df = pd.DataFrame({"daromad": rng.normal(8, 2.5, n).round(1),
                   "yosh": rng.integers(21, 65, n),
                   "qarz_ulushi": rng.uniform(0, 0.8, n).round(2)})
ball = 0.6 * (df["daromad"] - 8) - 5 * (df["qarz_ulushi"] - 0.4) + rng.normal(0, 1, n)
df["qaror"] = np.where(ball > 0, "tasdiq", "rad")
print(df.head(3))

X, y = df.drop(columns=["qaror"]), df["qaror"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=1, stratify=y)
model = make_pipeline(StandardScaler(), LogisticRegression()).fit(X_tr, y_tr)

pasport = {
    "model": "kredit-logreg",
    "versiya": 1,
    "sklearn": sklearn.__version__,
    "ustunlar": list(model.feature_names_in_),
    "sinflar": [str(c) for c in model.classes_],
    "test_aniqligi": round(float(model.score(X_te, y_te)), 3),
}
print(json.dumps(pasport, ensure_ascii=False))
```

**Kod izohi:**
- Sun'iy dataset: daromad yuqori va qarz ulushi past bo'lsa, "tasdiq" ehtimoli katta. `rng` urug'i 0 bo'lgani uchun ma'lumot har safar bir xil.
- `model.feature_names_in_` pipeline qaysi ustunlar bilan o'qitilganini, `model.classes_` esa sinflarni alifbo tartibida saqlaydi. Bu ikkisi keyingi qadamlarda bitta so'rovni tekshirish va javobni o'qish uchun kerak.
- `json.dumps` lug'atni matnga aylantiradi, shu ko'rinishda u model fayli yonida saqlanadi. `ensure_ascii=False` o'zbekcha harflarni o'zgartirmaydi.
- **Kutilayotgan natija:** birinchi uch qator (`8.3, 42, 0.01, tasdiq` va h.k.), so'ng pasport: ustunlar `["daromad", "yosh", "qarz_ulushi"]`, sinflar `["rad", "tasdiq"]`, test aniqligi `0.81`. `sklearn` versiyasi muhitga bog'liq (bu yerda `1.10.0`, brauzerda boshqacha bo'lishi mumkin).

## Bitta so'rovga javob: lug'atdan bashoratgacha

O'qitishda model yuzlab qatorli jadvalni ko'rdi. Ishlab chiqarishda esa so'rov bitta mijoz haqida keladi va odatda lug'at (JSON) ko'rinishida bo'ladi: `{"daromad": 8.6, "yosh": 32, "qarz_ulushi": 0.22}`. Uni modelga berish uchun uch qadam kerak:

1. Lug'atni **bitta qatorli DataFrame** ga aylantirish: `pd.DataFrame([row])`. Kvadrat qavs muhim: lug'atlar ro'yxati jadval qatorlarini bildiradi. Pipeline DataFrame bilan o'qitilgani uchun u ustunlarni nomi bo'yicha tekshiradi.
2. `predict_proba` bilan har sinf ehtimolini olish (M07). Natija shakli `(1, sinflar soni)`, shuning uchun `[0]` bilan birinchi qator olinadi.
3. Eng katta ehtimolli sinfni topish: ehtimollar tartibi `model.classes_` tartibi bilan bir xil.

**Qo'lda ko'raylik.** `classes_ = ['rad', 'tasdiq']`, `predict_proba` natijasi `[0.113, 0.887]`. Eng katta ehtimol 1-o'rinda (0 dan sanaganda), demak qaror `classes_[1] = 'tasdiq'`, ishonch `0.887`.

Test qatoridan lug'at olish uchun `X.iloc[i].to_dict()` ishlatiladi: `iloc[i]` `i`-qatorni Series qilib beradi, `.to_dict()` uni "ustun nomi → qiymat" lug'atiga aylantiradi.

```python try
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

rng = np.random.default_rng(0)
n = 400
df = pd.DataFrame({"daromad": rng.normal(8, 2.5, n).round(1),
                   "yosh": rng.integers(21, 65, n),
                   "qarz_ulushi": rng.uniform(0, 0.8, n).round(2)})
ball = 0.6 * (df["daromad"] - 8) - 5 * (df["qarz_ulushi"] - 0.4) + rng.normal(0, 1, n)
df["qaror"] = np.where(ball > 0, "tasdiq", "rad")
X, y = df.drop(columns=["qaror"]), df["qaror"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=1, stratify=y)
model = make_pipeline(StandardScaler(), LogisticRegression()).fit(X_tr, y_tr)

row = X_te.iloc[0].to_dict()
print("So'rov:", row)
bitta = pd.DataFrame([row])
print("DataFrame shakli:", bitta.shape)
ehtimollar = model.predict_proba(bitta)[0]
print("Sinflar:", list(model.classes_), "| ehtimollar:", ehtimollar.round(3))
eng_katta = int(np.argmax(ehtimollar))
print("Qaror:", model.classes_[eng_katta], "| ishonch:", round(float(ehtimollar[eng_katta]), 3))
print("predict bilan mosmi:", model.predict(bitta)[0] == model.classes_[eng_katta])
```

**Kod izohi:**
- `X_te.iloc[0]` dagi `yosh` `32.0` bo'lib chiqdi: qatorni Series qilganda pandas barcha qiymatlarni umumiy turga (`float`) keltiradi. Model uchun bu farq qilmaydi.
- `np.argmax` eng katta elementning o'rnini (indeksini) qaytaradi, `model.classes_[...]` esa shu o'rindagi sinf nomini.
- `float(...)` NumPy sonini oddiy Python soniga aylantiradi. Javob JSON ga yoziladigan bo'lsa, oddiy `str` va `float` turlari xavfsiz: masalan, `numpy.int64` ni `json.dumps` qabul qilmaydi.
- **Kutilayotgan natija:** so'rov `{'daromad': 8.6, 'yosh': 32.0, 'qarz_ulushi': 0.22}`, shakl `(1, 3)`, ehtimollar `[0.113 0.887]`, qaror `tasdiq`, ishonch `0.887`, `predict` bilan mos: `True`.

**Ko'p uchraydigan xatolar:**
- `pd.DataFrame(row)` (kvadrat qavssiz). Qiymatlar skalyar bo'lgani uchun pandas `If using all scalar values, you must pass an index` xatosini beradi.
- Ehtimollarni sinflar bilan noto'g'ri bog'lash. Birinchi ehtimol har doim ham "ijobiy" sinfga tegishli emas: tartib faqat `model.classes_` da.
- `predict_proba(...)[0].max()` ni olib, sinfni alohida `predict` dan olish ishlaydi, lekin bir xil hisobni ikki marta bajaradi.

```quiz
question: model.classes_ = ['benign', 'malignant'] va predict_proba natijasi [[0.31, 0.69]]. Bashorat qilingan sinf va uning ishonchi qaysi?
options:
  - benign, 0.31
  - malignant, 0.69
  - benign, 0.69
  - malignant, 0.31
answer: B
explain: Ehtimollar classes_ tartibida, eng kattasi 2-o'rinda (0.69), shu o'rindagi sinf malignant. benign, 0.69 javobi eng katta ehtimolni birinchi sinfga bog'lab qo'ygan.
```

## Modelni saqlash va yuklash

Model har so'rovda qayta o'qitilmaydi. U bir marta o'qitiladi, baytlarga aylantiriladi ([[seriyalash|serialization]]) va saqlanadi. Veb servis ishga tushganda faylni bir marta yuklaydi va keyin faqat bashorat qiladi. Butun pipeline saqlanadi: masshtablash qoidasi model bilan birga ketadi.

Python'da ikki asosiy vosita bor:

1. **`pickle`** — standart kutubxona. `pickle.dumps(obyekt)` baytlar (`bytes`) qaytaradi, `pickle.loads(baytlar)` obyektni tiklaydi. Fayl bilan ishlashda `pickle.dump` va `pickle.load`.
2. **`joblib`** — scikit-learn bilan birga keladi, katta NumPy massivli modellarni samaraliroq saqlaydi. Odatda `joblib.dump(model, "model.joblib")` va `joblib.load("model.joblib")`.

Brauzerdagi Python'da doimiy disk yo'q, shuning uchun saqlashni xotirada ko'rsatamiz: `pickle` uchun baytlar, `joblib` uchun `io.BytesIO` — xotiradagi "fayl". Ishga tushirishdan oldin taxmin qiling: tiklangan modelning aniqligi aslidan farq qiladimi?

```python try
import io
import pickle
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

rng = np.random.default_rng(0)
n = 400
df = pd.DataFrame({"daromad": rng.normal(8, 2.5, n).round(1),
                   "yosh": rng.integers(21, 65, n),
                   "qarz_ulushi": rng.uniform(0, 0.8, n).round(2)})
ball = 0.6 * (df["daromad"] - 8) - 5 * (df["qarz_ulushi"] - 0.4) + rng.normal(0, 1, n)
df["qaror"] = np.where(ball > 0, "tasdiq", "rad")
X, y = df.drop(columns=["qaror"]), df["qaror"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=1, stratify=y)
model = make_pipeline(StandardScaler(), LogisticRegression()).fit(X_tr, y_tr)

blob = pickle.dumps(model)
print("pickle:", type(blob).__name__, len(blob), "bayt")
tiklangan = pickle.loads(blob)

buf = io.BytesIO()
joblib.dump(model, buf)
buf.seek(0)
tiklangan2 = joblib.load(buf)
print("joblib:", len(buf.getvalue()), "bayt")

for nom, m in [("pickle", tiklangan), ("joblib", tiklangan2)]:
    print(nom, "| bashoratlar bir xil:", bool((m.predict(X_te) == model.predict(X_te)).all()),
          "| aniqlik:", round(m.score(X_te, y_te), 3))
```

**Kod izohi:**
- `buf.seek(0)` o'qish "kursorini" boshiga qaytaradi. Usiz `joblib.load` bo'sh joydan o'qishga urinadi va xato beradi.
- `m.predict(X_te) == model.predict(X_te)` elementma-element solishtiradi va `True`/`False` massivini beradi. `.all()` hammasi `True` ekanini tekshiradi, `bool(...)` esa NumPy mantiqiy qiymatini oddiy Python `True`/`False` ga aylantiradi.
- **Kutilayotgan natija:** `pickle: bytes 1290 bayt`, `joblib: 1834 bayt` (baytlar soni kutubxona versiyasiga qarab biroz farq qilishi mumkin), ikkala holda `bashoratlar bir xil: True` va aniqlik `0.81`.

Bitta muhim cheklov: saqlangan fayl odatda **o'sha scikit-learn versiyasida** yuklanadi. Boshqa versiyada yuklansa, kutubxona ogohlantirish beradi va natija farq qilishi mumkin. Shuning uchun versiya pasportga yoziladi.

## Ishonchsiz faylni yuklamang

`pickle.loads` faqat ma'lumotni o'qimaydi: fayl ichida obyektni qanday tiklash bo'yicha ko'rsatma bor va u **ixtiyoriy Python funksiyasini chaqirishi mumkin**. `joblib.load` ham ichida `pickle` dan foydalanadi. Demak, internetdan yuklab olingan "tayyor model.pkl" faylini ochish — begona dasturni ishga tushirish bilan teng.

Quyidagi zararsiz misolda fayl yuklanganda `print` chaqiriladi. Uning o'rnida fayllarni o'chiradigan yoki parolni yuboradigan buyruq ham bo'lishi mumkin edi.

```python try
import hashlib
import pickle

class Tuzoq:
    def __reduce__(self):
        return (print, ("Bu matnni fayl ichidagi kod chiqardi!",))

xavfli_baytlar = pickle.dumps(Tuzoq())
natija = pickle.loads(xavfli_baytlar)
print("loads qaytargan qiymat:", natija)

asl = pickle.dumps({"model": "kredit", "versiya": 3})
saqlangan_xesh = hashlib.sha256(asl).hexdigest()
print("Xesh uzunligi:", len(saqlangan_xesh), "belgi")
for nom, kelgan in [("asl fayl", asl), ("bitta bayt qo'shilgan", asl + b"x")]:
    print(f"{nom}: xesh mosmi -> {hashlib.sha256(kelgan).hexdigest() == saqlangan_xesh}")
```

**Kod izohi:**
- `__reduce__` metodi `pickle` ga "meni tiklash uchun shu funksiyani shu argumentlar bilan chaqir" deydi. `loads` uni so'roqsiz bajaradi, natijada model emas, `print` ning qaytargan qiymati `None` keladi.
- `hashlib.sha256(...).hexdigest()` baytlarning 64 belgili "barmoq izi". Fayl bitta baytga o'zgarsa ham xesh butunlay boshqacha bo'ladi.
- **Kutilayotgan natija:** `Bu matnni fayl ichidagi kod chiqardi!`, `loads qaytargan qiymat: None`, `Xesh uzunligi: 64 belgi`, asl fayl uchun `True`, o'zgartirilgani uchun `False`.

Amaliy qoidalar:

1. Faqat o'zingizning o'qitish jarayoningiz yaratgan faylni yuklang.
2. Faylni saqlashda uning xeshini pasportga yozing va yuklashdan oldin solishtiring.
3. Begona modellar uchun xavfsizroq formatlar bor: ONNX yoki scikit-learn uchun `skops.io` (u ruxsat berilmagan turlarni yuklamaydi).

```quiz
question: Talaba forumdan model.joblib faylini yuklab oldi va joblib.load bilan ochmoqchi. Asosiy xavf nimada?
options:
  - Fayl juda katta bo'lib, xotirani to'ldirishi mumkin
  - Model boshqa datasetda o'qitilgan, aniqligi past bo'ladi
  - Yuklash paytida fayl ichidagi ixtiyoriy kod bajarilishi mumkin
  - joblib faylni faqat bir marta o'qiy oladi, keyin u o'chadi
answer: C
explain: joblib ichida pickle ishlatadi, u tiklash paytida istalgan funksiyani chaqira oladi. Past aniqlik ham muammo, lekin u kompyuteringizga zarar yetkazmaydi.
```

## Kirishni tekshirish

Veb ilovada foydalanuvchi maydonni bo'sh qoldirishi, son o'rniga "yetti" yozishi yoki eski ilova versiyasi bitta ustunni yubormasligi mumkin. Model bunday holatda inglizcha, foydalanuvchiga tushunarsiz xato chiqaradi yoki, yomonrog'i, jim turib noto'g'ri javob beradi. Shuning uchun kirish modelga yetib bormasdan tekshiriladi.

Avval tekshiruvsiz nima bo'lishini va tekshiruv uchun kerakli "g'ishtlar" ni ko'ramiz.

```python try
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

rng = np.random.default_rng(0)
n = 400
df = pd.DataFrame({"daromad": rng.normal(8, 2.5, n).round(1),
                   "yosh": rng.integers(21, 65, n),
                   "qarz_ulushi": rng.uniform(0, 0.8, n).round(2)})
ball = 0.6 * (df["daromad"] - 8) - 5 * (df["qarz_ulushi"] - 0.4) + rng.normal(0, 1, n)
y = np.where(ball > 0, "tasdiq", "rad")
model = make_pipeline(StandardScaler(), LogisticRegression()).fit(df, y)

for nom, row in [("ustun yetishmaydi", {"daromad": 7.5, "yosh": 30}),
                 ("matn kiritilgan", {"daromad": "yetti", "yosh": 30, "qarz_ulushi": 0.3})]:
    try:
        model.predict(pd.DataFrame([row]))
    except Exception as xato:
        print(f"{nom}: {type(xato).__name__} | {str(xato).splitlines()[0][:70]}")

kerakli = list(model.feature_names_in_)
row = {"daromad": 7.5, "yosh": 30}
print("Yetishmayotgan ustunlar:", sorted(set(kerakli) - set(row)))
for qiymat in ["7.5", "yetti", None, True, float("nan")]:
    try:
        print(repr(qiymat), "->", float(qiymat))
    except (TypeError, ValueError) as xato:
        print(repr(qiymat), "->", type(xato).__name__)
```

**Kod izohi:**
- `try: ... except Exception as xato:` xatoni ushlab, dastur to'xtab qolishining oldini oladi. `type(xato).__name__` xato turining nomi.
- `set(kerakli) - set(row)` to'plamlar ayirmasi: kerakli, lekin lug'atda yo'q ustunlar. `sorted` natijani tartiblangan ro'yxat qiladi.
- `float(qiymat)` sonni yoki sonli matnni songa aylantiradi, aks holda `ValueError` (noto'g'ri matn) yoki `TypeError` (`None` kabi tur) chiqaradi.
- **Kutilayotgan natija:** ustun yetishmasa `ValueError | The feature names should match those that were passed during fit.`, matn kiritilsa `ValueError | could not convert string to float: 'yetti'`; yetishmayotgan ustunlar `['qarz_ulushi']`; `'7.5' -> 7.5`, `'yetti' -> ValueError`, `None -> TypeError`, `True -> 1.0`, `nan -> nan`.

Oxirgi ikki qatorga e'tibor bering: `True` va `NaN` ham `float()` dan muammosiz o'tdi. Qaysi qiymatlarni rad etish kerakligini masala sharti belgilaydi: `isinstance(qiymat, (int, float))` turini tekshiradi (lekin `True` ham `int` hisoblanadi), `math.isfinite(qiymat)` esa `NaN` va cheksizlikni ushlaydi.

Tekshiruv natijasini foydalanuvchiga yetkazish uchun xatoni o'zimiz, tushunarli matn bilan chiqaramiz: `raise ValueError("...")`. Uni chaqirgan kod (masalan, veb ilova) `except ValueError` bilan ushlaydi va matnni ekranga chiqaradi.

```python try
def yoshni_tekshir(yosh):
    if not 18 <= yosh <= 100:
        raise ValueError(f"Yosh 18 dan 100 gacha bo'lishi kerak, siz {yosh} kiritdingiz")
    return yosh

for qiymat in (35, 7):
    try:
        print("Qabul qilindi:", yoshni_tekshir(qiymat))
    except ValueError as xato:
        print("Foydalanuvchiga xabar:", xato)
```

**Kod izohi:**
- `raise ValueError(matn)` funksiyani shu yerda to'xtatadi va xatoni chaqiruvchiga uzatadi. `return` ga yetib borilmaydi.
- `print(..., xato)` xatoning faqat matnini chiqaradi.
- **Kutilayotgan natija:** `Qabul qilindi: 35` va `Foydalanuvchiga xabar: Yosh 18 dan 100 gacha bo'lishi kerak, siz 7 kiritdingiz`.

```quiz
question: Veb ilovada tekshiruv funksiyasi qiymat son bo'lmaganda nima qilishi to'g'ri?
options:
  - Qiymatni 0 ga almashtirib, bashoratni davom ettirish
  - Tushunarli matnli ValueError chiqarish, ilova uni foydalanuvchiga ko'rsatadi
  - Xatoni print bilan chiqarib, None qaytarish
  - Hech narsa qilmaslik, model o'zi xato beradi
answer: B
explain: 0 ga almashtirish jim turib noto'g'ri javob beradi. None qaytarish keyingi kodda boshqa, tushunarsiz xatoga olib keladi. Modelning o'z xatosi foydalanuvchiga tushunarsiz.
```

## Joylashtirish, monitoring va yangilash

[[Joylashtirish|deployment]] — modelni boshqalar foydalana oladigan joyga chiqarish. Ikki keng tarqalgan yo'l:

1. **REST API** (FastAPI, Django): mijoz JSON yuboradi, servis kirishni tekshiradi, saqlangan pipeline bilan bashorat qiladi va `{"qaror": "tasdiq", "ishonch": 0.887}` qaytaradi.
2. **Kichik veb ilova** (Streamlit): forma, tugma va natija. A15 ning mustaqil qismi shunday ilova brauzerning o'zida ishlaydigan Streamlit varianti (stlite) bilan quriladi. Asosiy elementlar: `st.number_input("Daromad", value=8.0)` raqam maydoni va kiritilgan sonni qaytaradi, `st.button("Bashorat")` bosilganda `True` qaytaradi, `st.metric("Ishonch", "88.7%")` natijani katta raqam bilan ko'rsatadi.

Ishlayotgan servis kuzatiladi. Har so'rov uchun javob vaqti, xatolar soni va model versiyasi loglarga yoziladi (shaxsiy ma'lumotsiz). Bashoratlar taqsimoti ham kuzatiladi: kecha mijozlarning 50% i tasdiqlangan bo'lsa, bugun 72% i bo'lsa, nimadir o'zgargan.

Yangi model eskisini ko'r-ko'rona almashtirmaydi:

1. **Avtomatik testlar:** kod ishlaydi, kirish sxemasi o'zgarmagan, metrika belgilangan chegaradan past emas.
2. **Soya rejimi (shadow mode):** yangi model haqiqiy so'rovlarga fonda javob hisoblaydi, foydalanuvchi esa hali eski model javobini ko'radi. Ikkalasi solishtiriladi.
3. **Kanareyka (canary) joriy qilish:** trafikning kichik qismi (masalan, 5%) yangi modelga beriladi va asta-sekin oshiriladi.
4. **Orqaga qaytish (rollback):** muammo chiqsa, bir buyruq bilan oldingi versiyaga qaytiladi. Buning uchun eski model fayli va pasporti saqlanib qoladi.

Ba'zan modelni qayta o'qitmasdan ham sozlash mumkin: M11 dagi [[qaror chegarasi|threshold]] o'zgartirilsa, yolg'on ogohlantirishlar va o'tkazib yuborilgan holatlar nisbati o'zgaradi. Bu ham versiya sifatida qayd etiladi.

```quiz
question: Yangi kredit modeli tayyor. Jamoa uni foydalanuvchilarga hech qanday ta'sir qilmasdan haqiqiy so'rovlarda sinab ko'rmoqchi. Qaysi usul mos?
options:
  - Kanareyka, trafikning 5 foizini yangi modelga berish
  - Eski modelni o'chirib, yangisini darhol yoqish
  - Soya rejimi, yangi model fonda hisoblaydi va javobi ko'rsatilmaydi
  - Yangi modelni faqat test to'plamida qayta baholash
answer: C
explain: Kanareyka rejimida 5 foiz foydalanuvchi yangi model javobini oladi, ya'ni ta'sir bor. Test to'plami haqiqiy so'rovlar emas. Soya rejimida javob faqat solishtirish uchun yoziladi.
```

## Ma'lumot siljishi (data drift)

Model joylashtirilgandan keyin dunyo o'zgarishda davom etadi. Ikki hodisa farqlanadi:

1. [[Ma'lumot siljishi|data-drift]] (data drift): kirish belgilarining taqsimoti o'zgaradi. Masalan, inflyatsiya tufayli barcha daromadlar nominal jihatdan oshadi.
2. **Tushuncha siljishi** (concept drift): belgi va nishon orasidagi bog'liqlikning o'zi o'zgaradi. Masalan, bank kredit siyosatini qattiqlashtirdi, endi o'sha daromad bilan "rad" javobi beriladi.

Siljishni aniqlashning oddiy usullari:

1. **Standartlashtirilgan siljish:** `(yangi o'rtacha − o'qitish o'rtachasi) / o'qitish standart og'ishi`. Qo'lda: o'qitishda daromad o'rtachasi 8.0, standart og'ish 2.5, yangi oyda o'rtacha 10.4 bo'lsa, siljish `(10.4 − 8.0) / 2.5 = 0.96`, ya'ni deyarli bitta standart og'ish.
2. **Kolmogorov–Smirnov testi** (`scipy.stats.ks_2samp`): ikki namuna bir xil taqsimotdan olinganmi, degan savolga p-qiymat beradi. p kichik (masalan, 0.01 dan kichik) bo'lsa, taqsimotlar farq qiladi.
3. **Bashoratlar ulushini kuzatish:** haqiqiy javoblar kechikib kelsa ham, model qarorlari taqsimotining keskin o'zgarishi darhol ko'rinadi.

Quyidagi tajribada qoida "haqiqiy" daromadga bog'liq, lekin inflyatsiyadan keyin nominal daromad 30% oshgan. Ishga tushirishdan oldin taxmin qiling: model ko'proq tasdiqlaydimi yoki kamroq?

```python try
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

rng = np.random.default_rng(0)
n = 400
df = pd.DataFrame({"daromad": rng.normal(8, 2.5, n).round(1),
                   "yosh": rng.integers(21, 65, n),
                   "qarz_ulushi": rng.uniform(0, 0.8, n).round(2)})
ball = 0.6 * (df["daromad"] - 8) - 5 * (df["qarz_ulushi"] - 0.4) + rng.normal(0, 1, n)
df["qaror"] = np.where(ball > 0, "tasdiq", "rad")
X, y = df.drop(columns=["qaror"]), df["qaror"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=1, stratify=y)
model = make_pipeline(StandardScaler(), LogisticRegression()).fit(X_tr, y_tr)

def yangi_davr(inflyatsiya, seed):
    r = np.random.default_rng(seed)
    yangi = pd.DataFrame({"daromad": (r.normal(8, 2.5, 300) * inflyatsiya).round(1),
                          "yosh": r.integers(21, 65, 300),
                          "qarz_ulushi": r.uniform(0, 0.8, 300).round(2)})
    real = yangi["daromad"] / inflyatsiya
    ball = 0.6 * (real - 8) - 5 * (yangi["qarz_ulushi"] - 0.4) + r.normal(0, 1, 300)
    return yangi, np.where(ball > 0, "tasdiq", "rad")

for nom, k in [("Oddiy oy", 1.0), ("Inflyatsiyadan keyin", 1.3)]:
    yangi, y_yangi = yangi_davr(k, seed=5)
    siljish = (yangi["daromad"].mean() - X_tr["daromad"].mean()) / X_tr["daromad"].std()
    p = ks_2samp(X_tr["daromad"], yangi["daromad"]).pvalue
    tasdiq_model = (model.predict(yangi) == "tasdiq").mean()
    tasdiq_haqiqiy = (y_yangi == "tasdiq").mean()
    print(f"{nom:<20} | siljish {siljish:+.2f} | KS p = {p:.3f} | aniqlik {model.score(yangi, y_yangi):.3f}")
    print(f"{'':<20} | tasdiq ulushi: model {tasdiq_model:.2f}, haqiqatda {tasdiq_haqiqiy:.2f}")
```

**Kod izohi:**
- `yangi_davr` yangi oydagi 300 ta mijozni yaratadi: nominal daromad `inflyatsiya` ga ko'paytiriladi, haqiqiy qaror esa real daromadga (`daromad / inflyatsiya`) bog'liq.
- `ks_2samp(a, b).pvalue` o'qitishdagi va yangi daromadlar taqsimotini solishtiradi.
- **Kutilayotgan natija:** oddiy oyda siljish `−0.03`, KS p `0.654`, aniqlik `0.863`, tasdiq ulushi model `0.53`, haqiqatda `0.52`; inflyatsiyadan keyin siljish `+0.90`, KS p `0.000`, aniqlik `0.793`, model `0.72` ulushni tasdiqlaydi, haqiqatda esa `0.52`.

Model 20 foiz ortiqcha mijozni tasdiqladi. Haqiqiy javoblar (kredit qaytarildimi) oylar o'tib ma'lum bo'ladi, siljish va qarorlar ulushi esa birinchi kuniyoq signal berdi. Yechim: belgini real qiymatga keltirish (daromadni inflyatsiyaga bo'lish) yoki yangi ma'lumotda qayta o'qitish va yangi versiyani yuqoridagi tartibda joriy qilish.

## Amaliy topshiriqqa ko'prik: A15

A15 da sizga dataset, model, test ulushi va namuna qator raqami beriladi. Ma'ruzadagi kredit misoli o'rnida sizning datasetingiz bo'ladi, qadamlar esa bir xil:

1. **Model** — "Takrorlanuvchanlik" qadami: `make_pipeline`, `stratify` bilan bo'lish va `model.score`. `acc` oddiy `float` bo'lishi kerak.
2. **Bashorat funksiyasi** — "Bitta so'rovga javob" qadami: `X.iloc[i].to_dict()`, bitta qatorli DataFrame, `predict_proba`, `classes_` va `argmax`. Ma'ruzadagi hisobni `predict_one(row)` funksiyasiga o'rang va `(label, confidence)` juftligini `str` va `float` turlarida qaytaring.
3. **Saqlash** — "Modelni saqlash va yuklash" qadami: `pickle.dumps`, `pickle.loads` va bashoratlarni `.all()` bilan solishtirish.
4. **Qo'shimcha vazifa (challenge)** — "Kirishni tekshirish" qadami: yetishmayotgan ustunlar uchun to'plamlar ayirmasi, son emasligini aniqlash va `raise ValueError`.
5. **Mustaqil ish** — "Joylashtirish" qadamidagi Streamlit elementlari. Ilova saqlangan modeldan va siz yozgan `predict_one` dan foydalansin, modelni har bosishda qayta o'qitmasin.

Boshlashdan oldin o'zingizni tekshiring:

- Nega `pd.DataFrame(row)` emas, `pd.DataFrame([row])` yoziladi?
- Sizning datasetingizda `model.classes_` qanday tartibda? Ishonch sifatida aynan bashorat qilingan sinfning ehtimoli olinayotganiga ishonchingiz komilmi?
- `(a == b).all()` natijasi qaysi turda va uni nega `bool(...)` ga o'rash kerak?
- `pickle.loads` ni qaysi baytlarga qo'llash xavfsiz va qaysilariga yo'q?

Ko'rinadigan testlar o'zgaruvchilar nomi va turini tekshiradi. Yakuniy ball natijangiz mustaqil hisoblangan javob bilan solishtirilgandan keyin beriladi, topshirgandan keyin esa kodingiz haqida savollar bo'lishi mumkin.

## Xulosa va o'z-o'zini tekshirish

**Asosiy fikrlar:**

- Takrorlanuvchanlik uchun `random_state`, kutubxona versiyalari, ma'lumot versiyasi va bitta pipeline qayd etiladi. Model yonida pasport saqlanadi.
- Bitta so'rov: lug'at → `pd.DataFrame([row])` → `predict_proba` → `classes_[argmax]`. Javob oddiy `str` va `float` turlarida qaytariladi.
- `pickle` va `joblib` butun pipeline'ni saqlaydi. Ular yuklashda kod bajara oladi, shuning uchun faqat o'zingiz yaratgan va xeshi mos fayl yuklanadi.
- Kirish modelgacha tekshiriladi, xato tushunarli `ValueError` bilan qaytariladi.
- Joylashtirilgan model kuzatiladi: siljish, KS testi va qarorlar ulushi. Yangi versiya testlar, soya rejimi va kanareyka orqali kiradi, orqaga qaytish yo'li doim tayyor turadi.

**O'zingizni tekshiring:**

1. Hamkasbingiz faqat `LogisticRegression` ni saqlab, `StandardScaler` ni saqlamadi. Servisda nima bo'ladi va xato nega darhol ko'rinmasligi mumkin?
2. Model aniqligi o'zgarmagan, lekin daromad belgisi bo'yicha KS p-qiymati 0.001 chiqdi. Bu holatda nima qilasiz?
3. Kurs davomida o'rgangan bosqichlarni bitta halqaga joylang: masala qo'yishdan qayta o'qitishgacha. Har bosqichda qaysi mavzudagi vosita ishlatiladi?

**Kurs yakuni:** bu mavzu kursning so'nggisi. M01 dagi "ma'lumot + javoblar → qoidalar" g'oyasi endi to'liq halqaga aylandi: ma'lumot va EDA, pipeline, o'qitish va CV, saqlash, joylashtirish, monitoring va qayta o'qitish.

**Manbalar:**

- C. Huyen. *Designing Machine Learning Systems*, O'Reilly, 2022 — 7-bob (joylashtirish), 8-bob (taqsimot siljishi va monitoring).
- A. Géron. *Hands-On Machine Learning with Scikit-Learn, Keras and TensorFlow*, 3-nashr, O'Reilly, 2022 — 2-bob (modelni saqlash va ishga tushirish).
- D. Sculley va boshq. "Hidden Technical Debt in Machine Learning Systems", NeurIPS, 2015.
- M. Mitchell va boshq. "Model Cards for Model Reporting", FAT* konferensiyasi, 2019.
- scikit-learn hujjati: "Model persistence" bo'limi (pickle, joblib, skops va xavfsizlik).
- Python hujjati: `pickle` moduli, ogohlantirish ("The pickle module is not secure").

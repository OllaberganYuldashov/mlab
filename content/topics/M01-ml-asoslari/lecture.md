# ML asoslari

## Mashinali o'qitish nima?

[[Mashinali o'qitish|machine-learning]] (Machine Learning, ML) — kompyuter qoidalarni dasturchidan tayyor holda emas, balki **ma'lumotlardan** o'zi o'rganadigan yondashuv. Oddiy hayotda odam bolasi yuzlab mushuk va it rasmlarini ko'rib, ularning farqini hech qanday matematik formulasiz ajrata oladi. ML algoritmlari ham xuddi shunday ishlaydi: biz tizimga ko'plab misollar beramiz, kompyuter esa shu misollar orasidagi yashirin qonuniyatni topadi.

Bugungi kunda mashinali o'qitish deyarli har bir raqamli xizmat ortida ishlaydi: elektron pochtadagi spam filtri, telefon kamerasida yuzni tanish, onlayn do'kondagi tavsiyalar, bank kartasidagi shubhali o'tkazmalarni aniqlash va tibbiy tasvirlarni tahlil qilish shular jumlasidandir. Muhim jihati shundaki, [[model]] bitta aniq formulani yodlab qolmaydi, balki ilgari hech qachon ko'rmagan yangi misollarga ham to'g'ri javob berishga — ya'ni **umumlashtirishga** intiladi.

## An'anaviy dasturlash va ML

An'anaviy dasturlashda muhandis barcha mantiqiy qoidalarni qo'lda yozadi: *qoidalar + ma'lumot → javob*. Masalan, haroratni Selsiydan Farengeytga o'tkazishda aniq formula ma'lum bo'lgani uchun oddiy kod yetarli. Lekin "bu xat spammi?" yoki "bu rasm qaysi raqam?" degan masalalarda barcha holatlarni `if/else` shartlari bilan yozib chiqish deyarli imkonsiz, chunki spam yozuvchilar har kuni yangi so'zlar o'ylab topadi.

Mashinali o'qitish bu sxemani teskarisiga aylantiradi: *ma'lumot + javoblar → qoidalar (model)*. Biz tizimga minglab "spam" va "spam emas" deb belgilangan xatlarni beramiz, algoritm esa spamga xos belgilarni o'zi aniqlab oladi. Yangi turdagi spam paydo bo'lganda dasturni qaytadan yozish shart emas — yangi misollar bilan modelni qayta o'qitish kifoya. Shu sababli qoidalari murakkab va vaqt o'tib o'zgarib turadigan vazifalarda ML an'anaviy dasturlashdan ancha ustun turadi.

```quiz
question: Spam filtrini "spam" va "spam emas" deb belgilangan xatlarda o'qitish qaysi turga kiradi?
options:
  - Nazoratli (supervised)
  - Nazoratsiz (unsupervised)
  - Mustahkamlovchi (reinforcement)
answer: A
explain: Har xatning to'g'ri javobi (belgisi) bor — bu nazoratli o'qitish.
```

## O'qitish turlari

Mashinali o'qitish masalalari ma'lumotda to'g'ri javob bor-yo'qligiga qarab uchta asosiy guruhga bo'linadi:

- [[Nazoratli o'qitish (supervised learning)|supervised-learning]]: har bir o'qitish misolining to'g'ri javobi oldindan ma'lum. Agar javob uzluksiz son bo'lsa (uy narxi, ertangi harorat), bu [[regressiya|regression]]; agar javob sinf yoki toifa bo'lsa (spam/oddiy, kasal/sog'), bu [[tasniflash|classification]] deyiladi.
- [[Nazoratsiz o'qitish (unsupervised learning)|unsupervised-learning]]: to'g'ri javoblar berilmaydi. Algoritm ma'lumotlarning ichki tuzilishini o'zi topadi — masalan, xaridorlarni o'xshash odatlariga ko'ra guruhlash ([[klasterlash|clustering]]) yoki ko'p ustunli jadvalni ixchamlashtirish (**o'lchovni kamaytirish**).
- **Mustahkamlovchi o'qitish (reinforcement learning):** agent muhitda harakat qiladi va har bir qarori uchun mukofot yoki jarima oladi. Shaxmat o'ynaydigan dasturlar va robot boshqaruvi shu yondashuvga tayanadi.

## Asosiy atamalar

Kurs davomida deyarli har bir darsda uchraydigan to'rtta tayanch tushunchani aniq farqlab olish muhim:

- [[Belgi (feature)|feature]] (`X`) — obyektni tavsiflovchi kirish ustuni. Masalan, uy narxini baholashda maydon (m²), xonalar soni va qavat belgilar hisoblanadi.
- [[Nishon (target)|label]] (`y`) — model bashorat qilishi kerak bo'lgan chiqish qiymati, masalan, uyning haqiqiy narxi yoki gullarning turi.
- **Model** — belgilardan nishonni hisoblaydigan matematik funksiya va uning ma'lumotdan topilgan parametrlari.
- [[O'qitish to'plami|train-set]] va [[test to'plami|test-set]] — mavjud ma'lumot ikki qismga bo'linadi. Model o'qitish to'plamidan qonuniyatni o'rganadi, test to'plami esa model ilgari ko'rmagan misollarda qanchalik aniq ishlashini xolis tekshirish uchun ajratiladi.

Haqiqiy [[datasetda|dataset]] belgilar va nishon qanday ko'rinishini `mlab` yordamida tekshirib ko'raylik:

```python try
import mlab
df = mlab.load("iris")
belgilar = [u for u in df.columns if u != "species"]
print("Misollar soni:", len(df))
print("Belgilar (X):", belgilar)
print("Nishon (y) sinflari:", sorted(df["species"].unique()))
```

**Kod izohi:**
- `mlab.load("iris")` — `iris` datasetini `pandas.DataFrame` jadvali ko'rinishida yuklaydi.
- `df.columns` — jadvaldagi barcha ustun nomlarini beradi; ro'yxat generatori `"species"` nishon ustunidan boshqa 4 ta belgi nomini ajratadi.
- `len(df)` — jami qatorlar (misollar) sonini, `df["species"].unique()` esa takrorlanmas sinf nomlarini qaytaradi.
- **Kutilayotgan natija:** 150 ta misol, 4 ta raqamli belgi nomi va 3 ta sinf (`setosa`, `versicolor`, `virginica`) chop etiladi.

## Eng oddiy tayanch model (baseline)

Murakkab algoritmlarga o'tishdan oldin har doim juda sodda **tayanch model (baseline)** qurish foydali. Masalan, uylarning faqat narxlari berilgan bo'lsa, eng sodda [[bashorat|inference]] — barcha ma'lum narxlarning o'rtacha qiymatini aytishdir. Bu model uy maydoni yoki joylashuviga umuman qaramaydi, shuning uchun xatosi katta bo'ladi.

Biroq tayanch model bizga muhim solishtirish nuqtasini beradi: agar keyinroq qurgan murakkab modelimiz shu oddiy o'rtacha qiymatdan ham yaxshi ishlamasa, demak ma'lumotni tayyorlashda yoki model sozlashda xato qilganmiz. Quyidagi kodda o'rtacha narx bo'yicha bashorat va uning [[o'rtacha kvadrat xatosini (MSE)|mse]] hisoblab ko'ring:

```python try
narxlar = [120, 135, 150, 128]
bashorat = sum(narxlar) / len(narxlar)
mse = sum((y - bashorat) ** 2 for y in narxlar) / len(narxlar)
print(f"Yangi uy narxi taxminan: {bashorat:.1f}")
print(f"Tayanch model MSE xatosi: {mse:.2f}")
```

**Kod izohi:**
- `sum(narxlar) / len(narxlar)` — barcha narxlarning o'rtacha qiymatini hisoblab, doimiy tayanch bashoratni (`bashorat`) qaytaradi.
- `(y - bashorat) ** 2` — har bir haqiqiy qiymat va bashorat orasidagi kvadrat xatoni topadi; ularning o'rtachasi `mse` (o'rtacha kvadrat xato) bo'ladi.
- `f"...{bashorat:.1f}"` — natijani kasr qismini 1 va 2 xonagacha yaxlitlab chiqaradi.
- **Kutilayotgan natija:** taxminiy narx `133.2` va tayanch MSE xatosi `122.19` ko'rinadi.

**O'ylab ko'ring:** agar uy maydoni 40 m² bo'lsa ham, 160 m² bo'lsa ham bu model bir xil `133.2` narxni aytadi — demak bizga belgini hisobga oladigan model kerak.

## Model qanday "o'rganadi"?

Endi belgini (`x` — uy maydoni) hisobga oluvchi chiziqli modelni ko'raylik: `y = w·x + b`. Bu yerda `w` (qiyalik) maydon 1 birlikka oshganda narx qanchaga ko'tarilishini, `b` (siljish) esa boshlang'ich darajani bildiradi. Boshida `w` va `b` ning to'g'ri qiymatini bilmaymiz, shuning uchun har bir tanlovning sifatini [[yo'qotish funksiyasi|loss-function]] — o'rtacha kvadrat xato (MSE) bilan o'lchaymiz.

Modelning "o'rganishi" aslida sehrli jarayon emas: u MSE eng kichik bo'ladigan `w` va `b` juftligini topishdan iborat. **Nimaga e'tibor bering:** `w` va `b` slayderlarini surib, chiziq nuqtalardan uzoqlashganda MSE qanday tez oshishini, yaqinlashganda esa qanday kamayishini kuzating, so'ng "Eng yaxshi chiziq" tugmasini bosing.

```visual
widget: line-fit
title: Uy maydoni (x) va narxi (y)
```

```quiz
question: Model parametrlarini (w va b) moslaganda MSE ko'rsatkichi qaysi holatda eng yaxshi hisoblanadi?
options:
  - MSE imkon qadar katta bo'lganda
  - MSE imkon qadar kichik bo'lganda
  - MSE har doim 100 ga teng bo'lganda
answer: B
explain: MSE (o'rtacha kvadrat xato) bashorat bilan haqiqiy qiymat orasidagi farqni o'lchaydi — u qanchalik kichik bo'lsa, chiziq nuqtalarga shunchalik mos tushadi.
```

## O'qitish va testda baholash

Modelni faqat o'qitish to'plamida tekshirish imtihon savollarini oldindan ko'rib olgan talabani baholashga o'xshaydi: javoblarni yodlab olgan model o'qitish ma'lumotida a'lo natija berishi, ammo yangi ma'lumotda qo'pol xato qilishi mumkin. Shuning uchun ma'lumotni o'qitish (masalan, 75–80%) va test (20–25%) qismlariga ajratish ML da oltin qoida hisoblanadi. `random_state` parametri esa bo'linish har safar bir xil va takrorlanuvchi bo'lishini ta'minlaydi.

Quyidagi kodda oddiy chiziqli modelni o'qitish qismida o'qitib, model ilgari ko'rmagan test uylarida qanchalik aniq bashorat berishini hamda [[R²|r2-score]] sifat ko'rsatkichini sinab ko'ring:

```python try
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

maydon = np.array([[45], [60], [75], [90], [105], [120], [135], [150]])
narx = np.array([52, 68, 81, 97, 110, 126, 141, 155])
x_tr, x_te, y_tr, y_te = train_test_split(maydon, narx, test_size=0.25, random_state=0)
model = LinearRegression().fit(x_tr, y_tr)
print("Haqiqiy test narxlari:", y_te)
print("Model bashorati:", model.predict(x_te).round(1))
print("Test R²:", round(model.score(x_te, y_te), 4))
```

**Kod izohi:**
- `np.array(...)` — kirish belgisini 2D massiv (`(8, 1)` shakl — scikit-learn talabi) va nishonni 1D massiv sifatida tuzadi.
- `train_test_split(maydon, narx, test_size=0.25, random_state=0)` — ma'lumotning 25% ini testga, 75% ini o'qitishga takrorlanadigan tarzda ajratib 4 ta massiv qaytaradi.
- `LinearRegression().fit(x_tr, y_tr)` — o'qitish qismida eng mos chiziq parametrlarini o'rganadi va o'qitilgan modelni qaytaradi.
- `model.predict(x_te)` test uchun bashorat massivini, `model.score(x_te, y_te)` esa $R^2$ ko'rsatkichini beradi.
- **Kutilayotgan natija:** test narxlariga juda yaqin bashoratlar va `0.99` dan yuqori $R^2$ qiymati chiqadi.

## ML loyihasining asosiy bosqichlari

Haqiqiy ML tizimini qurish faqat model chaqirishdan iborat emas — u ketma-ket va takrorlanuvchi muhandislik jarayonidir. Avval biznes yoki ilmiy muammo aniq qo'yiladi (regressiyami, tasniflashmi yoki klasterlash?), so'ng ma'lumot yig'ilib tozalanadi va grafiklar bilan tahlil qilinadi. Keyin sodda tayanch model qurilib, turli algoritmlar test to'plamida xolis taqqoslanadi.

Eng muhim amaliy qoida: ma'lumot sifati ko'pincha algoritm murakkabligidan ko'ra katta rol o'ynaydi. Xatoli, yetishmayotgan yoki noto'g'ri belgilangan ma'lumotdan eng kuchli neyron tarmoq ham yaxshi natija bera olmaydi. Keyingi mavzuda aynan ma'lumotlarga dastlabki ishlov berish va tozalash usullarini batafsil ko'rib chiqamiz.

```quiz
question: Nega model sifatini o'qitish to'plamida emas, alohida test to'plamida baholash kerak?
options:
  - Test to'plamida kod tezroq ishlaydi
  - Model ilgari ko'rmagan yangi ma'lumotlarda qanchalik umumlashtirishini tekshirish uchun
  - O'qitish to'plamida xatoni hisoblab bo'lmaydi
answer: B
explain: Model o'qitish misollarini yodlab qolishi mumkin; haqiqiy sifat faqat ko'rmagan test ma'lumotida bilinadi.
```

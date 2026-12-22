# MLab ma'ruzalari va testlari: tahlil va namuna (pilot)

Repo holati: `main`, 63fbbdc (2026-12-22 00:19). Repoga hech narsa yozilmadi.

## Qisqacha

Hozirgi ma'ruzalar tuzilishi yaxshi (qadamlar, kod, izoh, vidjet), lekin uch joyda "a'lo" darajadan uzoq: mavzular tartibi amaliy topshiriqlar bilan to'qnashadi, ayrim kod natijalari va xulosalar noto'g'ri, testlar asosan yodlashni tekshiradi va javobni taxmin qilish oson. M01, M05 va M06 shu muammolarsiz qayta yozildi, har biriga 24–25 savollik yangi test banki tuzildi. Qolgan 19 mavzu shu standart bo'yicha tayyorlanadi.

## 1. Topilgan muammolar

### 1.1. Mavzular tartibi va amaliy topshiriqlar

1. **M06 (Cross-validation) 6-o'rinda**, lekin ma'ruzaning o'zi k-NN ni ishlatadi, k-NN esa 8-mavzuda o'rgatiladi.
2. **A10 laboratoriyasi M06 ga bog'langan**, lekin unda logistik regressiya (7-mavzu) va k-NN (8-mavzu) ishlatiladi.
3. **A07 (k-NN va qarorlar daraxti) M08 ga bog'langan**, `DecisionTreeClassifier` esa M09 da o'rgatiladi.
4. **A14 (konvolyutsiya va pooling) M18 ga bog'langan**, max pooling esa M19 da o'rgatiladi.
5. **A01 (pandas: o'rtacha, median, filtr, `reset_index`) M01 ga bog'langan**, M01 ma'ruzasida esa bu amallar yo'q.

Kichikroq bo'shliqlar (labda bor, ma'ruzada yo'q): A02 `ddof`, A03 `groupby` va `plt.subplots`, A05 `select_dtypes`, A08 `n_support_`, A13 `coefs_`/`intercepts_`, A15 `joblib.dumps/loads` va lug'atdan bashorat.

### 1.2. Kod natijalari va xulosalardagi xatolar

76 ta kod blokining hammasi ishga tushirildi (scikit-learn 1.10; platformada 1.8, sonlar ozgina farq qilishi mumkin). Xatolar:

- **M05:** Ridge bloki uchun "o'rtacha alpha da test MSE sezilarli pasayadi" deyilgan. Aslida MSE alpha bilan uzluksiz oshadi (0.031 → 0.069 → 0.115 → 0.164). Mavzuning asosiy g'oyasini ko'rsatishi kerak bo'lgan misol teskarisini ko'rsatadi.
- **M09:** "CV o'rtacha chuqurlikda (3–5) eng barqaror" deyilgan. Aslida chuqurlik 3 dan None gacha CV deyarli bir xil (0.916–0.917).
- **M01:** tayanch MSE 122.19 deb yozilgan, aslida 121.69.
- **M04:** MAE ~15 deyilgan, aslida 11.43. **M19:** 0.92+ deyilgan, aslida 0.917.
- **M03:** seaborn bloki sandbox'da ishlamaydi (seaborn faqat brauzerda bor).
- **Renderer:** ma'ruzalarda LaTeX (`$R^2$`, `$\alpha \sum w_i^2$`) ishlatilgan, platforma markdown'i esa formulani ko'rsatmaydi va `$` belgilari talabaga xom holda chiqadi.

### 1.3. Vidjetlar mavzuga mos emas

M15 (assotsiativ qoidalar) — `tree-depth`, M18 (CNN) — `neuron`, M19 (CNN) — `poly-fit`, M21 (LSTM) — `neuron`, M03 (EDA) — `pca-project`, M13 (ierarxik klasterlash) — `kmeans-steps`, M22 (MLOps) — `decision-boundary`. Mos vidjet bo'lmasa, uni qo'ymaslik yaxshiroq: zo'rlab qo'yilgan vidjet talabani chalg'itadi.

### 1.4. Testlar

220 savol (22 × 10):

- To'g'ri javob A yoki B — 88% (A 93, B 100, C 21, D 6). Talaba "C yoki D emas" deb taxmin qilsa ham ko'p ball oladi.
- To'g'ri javob eng uzun variant — 74%.
- 67 savolda 3 ta, qolganlarida 4 ta variant.
- Savollarning aksariyati ta'rif yoki formulani eslash. Distraktorlarning ko'pi bir qarashda tashlab yuboriladi ("Accuracy manfiy bo'lishi mumkin", "X o'qida precision, Y o'qida epoch").
- Bank 10 savoldan iborat, platforma ham 10 savol beradi: 3 urinishda talaba bir xil savollarni ko'radi.

### 1.5. Javoblar ochiq

`quiz.aiken` dagi `ANSWER:` qatorlari va lab variantlaridagi tushunish savollarining `answer` maydonlari public repoda turibdi. Bu auditdagi yashirin testlar muammosi bilan bir xil: talaba GitHub'dan javoblarni topa oladi. Shu sababli yangi test banklari repoga qo'shiladigan patch'ga kiritilmadi.

### 1.6. Keyingi versiyaga xavf

scikit-learn 1.10 da `LogisticRegression(C=...)` eskirgan deb belgilangan (1.14 da olib tashlanadi, o'rniga `alpha = 1/C`). Platforma hozir 1.8 da, muammo yo'q. Pyodide versiyasi ko'tarilganda A06, A09, A10 va logistik regressiya ishlatilgan ma'ruzalar yangilanishi kerak bo'ladi.

## 2. Taklif: yangi tartib

Faqat `meta.yaml` dagi `order` o'zgaradi, mavzu kodlari (M06, M07, ...) saqlanadi:

M01, M02, M03, M04, M05, **M07** (logistik regressiya), **M11** (metrikalar), **M08** (k-NN), **M06** (cross-validation), M09, M10, M12 ... M22.

Mantiq: logistik regressiyadan keyin darhol metrikalar keladi (chegara, precision/recall shu yerda kerak). Keyin k-NN, va k ni tanlash muammosi cross-validation ga tabiiy ko'prik bo'ladi. CV dan keyingi daraxt va SVM ma'ruzalari CV ni allaqachon o'rgatilgan vosita sifatida ishlatadi. Bu tartib Google ML Crash Course va ISLR dagi ketma-ketlikka yaqin.

Laboratoriyalarni qayta bog'lash: **A07 → M09**, **A14 → M19**. Qolganlari o'z joyida qoladi, A10 (M06) esa yangi tartibda logistik regressiya va k-NN dan keyin keladi.

**Muhim:** tartib o'zgarishi M08 ma'ruzasi qayta yozilgandan keyin qo'llanishi kerak, chunki hozirgi M08 `cross_val_score` ni ishlatadi, yangi tartibda esa CV undan keyin keladi.

## 3. Tayyor namunalar

| Mavzu | Ma'ruza | Test banki | Labga ko'prik |
| --- | --- | --- | --- |
| M01 ML asoslari | 10 qadam, 4 kod bloki, 6 tezkor savol | 25 savol | A01: pandas qadami qo'shildi |
| M05 Overfitting | 10 qadam, 4 kod bloki, 5 tezkor savol | 25 savol | A05 |
| M06 Cross-validation | 10 qadam, 6 kod bloki, 4 tezkor savol | 24 savol | A10 |

Har ma'ruzada: aniq o'quv natijalari, oldingi bilim, qo'lda hisoblangan misol, kod oldidan "taxmin qiling" savoli, ishga tushirib tekshirilgan natijalar, ko'p uchraydigan xatolar, lab bilan qadam-qadam bog'lanish (yechimsiz), o'z-o'zini tekshirish savollari va manbalar.

Asosiy o'zgarishlar:

- **M01:** labga kerak bo'lgan pandas amallari (o'rtacha va median farqi, ikki shartli filtr, `reset_index`) o'z qadamiga ega bo'ldi. Mitchell ta'rifi (T, P, E), MSE ni qo'lda hisoblash qo'shildi, MSE xatosi tuzatildi.
- **M05:** noto'g'ri Ridge misoli o'rniga U shaklidagi aniq natija beradigan misol (eng yaxshi alpha = 0.001). Tekshiruv to'plami alohida qadam bo'ldi, shunda CV ga ko'prik paydo bo'ldi. Lasso sun'iy ma'lumotda 10 belgidan aynan 3 ta foydalisini topishi ko'rsatiladi. Jarimani qo'lda hisoblash misoli bor.
- **M06:** endi faqat oldingi mavzularda o'rgatilgan modellar ishlatiladi. Uchta kuchli tajriba qo'shildi: tartiblangan iris da aralashtirmasdan CV `[0, 0, 0]` beradi; tasodifiy belgilarda noto'g'ri belgi tanlash 0.85 "aniqlik" beradi (halol natija 0.48); bir xil bo'laklarda modellarni metrika bilan solishtirish. Vaqt qatorlari va guruhlangan ma'lumot uchun sxemalar.

Testlar: kalitlar A–D bo'yicha teng, hamma savolda 4 variant, to'g'ri javob eng uzun variant bo'lgan savollar 74% dan 20% ga tushdi (tasodifiy holatda 25% bo'lardi), savollarning yarmi qo'llash va tahlil darajasida.

## 4. Fayllar

- `content/topics/M01-.../`, `M05-.../`, `M06-.../` — `lecture.md` va `quiz.aiken` (repo formatida).
- `oqituvchi/M01-test-kaliti.md` va boshqalar — har savol uchun Bloom darajasi, o'quv natijasi va izoh. Public repoga qo'yilmaydi.
- `pilot-va-tartib.patch` — uchta ma'ruza, yangi tartib va A07, A14 ning qayta bog'lanishi (test banklarisiz). `git apply` bilan qo'llanadi.
- `STANDART-va-PROMPT.md` — qolgan mavzular uchun standart, Claude va Gemini uchun yozish va tekshirish promptlari.

## 5. Tekshirilmagan joylar

- Fayllar `import_content` buyrug'i bilan sinab ko'rilmadi (buning uchun loyiha bog'liqliklarini o'rnatish kerak edi). O'rniga import qoidalarini takrorlaydigan tekshiruv skripti ishlatildi: sarlavha, qadamlar, YAML, vidjet, glossariy, Aiken formati.
- Kod scikit-learn 1.10 da ishga tushirildi. Brauzerdagi 1.8 da sonlarning oxirgi xonasi farq qilishi mumkin: kiritishdan oldin platformada bir marta ishga tushirib ko'rish kerak.

## 6. Keyingi qadamlar (tavsiya etilgan navbat)

1. M08 (yangi tartibda CV dan oldin turadi, shuning uchun birinchi), M07, M11, M02, M03, M04.
2. M09, M10, M12–M14 (A07, A08, A11, A12 laboratoriyalari bilan).
3. M15–M22 (CNN uchun A14 bog'lanishi, mos kelmagan vidjetlarni olib tashlash).
4. Lab shartlarining o'zi: hozir ko'p shartlar tayyor kodni aytib beradi (`model = LinearRegression().fit(...)`), talaba faqat ko'chirib yozadi. Bu alohida, labs va yashirin testlarga tegadigan ish.

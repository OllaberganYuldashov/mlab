# MLab: topshiriqlarni brauzerda tekshirish va yechimlarni himoyalash

Dec 21, 2026 · @Ollabergan

## 1. Qisqa xulosa

- **Brauzerga yuborilgan hamma narsa talabaning qo’lida.** Kod, test, yechim yoki to’g’ri javob brauzerga bir marta kelsa, uni DevTools, sahifani saqlash, brauzer menyusi yoki oddiy so’rov orqali olish mumkin. F12, o’ng tugma va Ctrl+S’ni JavaScript bilan bloklash faqat yengil to’siq: u bir necha daqiqada chetlab o’tiladi.
- **Yechimni himoyalashning yagona ishonchli yo’li — uni brauzerga umuman bermaslik.** MLab arxitekturasi aslida shunday qurilgan: yashirin testlar faqat server sandbox’ida ishlaydi. Eng katta teshik brauzerda emas, **public GitHub repoda**: yashirin testlar, namunaviy yechimlar va savollarning to’g’ri javoblari u yerda ochiq turibdi.
- **Topshirishni yengillatish uchun tavsiya: “natija paketi” gibridi.** Talaba kodi brauzerda (Pyodide) bajariladi. Serverga kod va kichik natija paketi (kerakli o’zgaruvchilar va yashirin kirishlardagi bashoratlar) boradi. Server ularni oldindan hisoblangan kutilgan qiymatlar bilan bir zumda solishtiradi. Docker sandbox esa har urinishda emas, faqat tasdiqlash uchun, fonda va tanlab ishlaydi.
- **Imtihon uchun haqiqiy blok:** Safe Exam Browser va kompyuter sinfidagi Chrome/Edge siyosatlari (DevTools, view-source va kengaytmalarni o’chirish). Bular ishlaydi, chunki sahifa emas, brauzerning o’zi sozlanadi.

## 2. Hozirgi oqim va nega “Topshirish” og’ir

Reponing `main` holati (2026-12-21) bo’yicha:

- **“Tekshirish”** — ko’rinadigan testlar brauzerdagi Pyodide worker’ida darhol ishlaydi (`frontend/src/lab/checker.ts`). Bu qism yaxshi.
- **“Topshirish”** — kod `POST /api/labs/{kod}/submissions` orqali serverga boradi → Celery navbati → `sandbox-launcher` har urinish uchun **yangi Docker konteyner** ko’taradi → konteyner ichida Python, pandas va scikit-learn qaytadan import qilinadi, talaba kodi qaytadan bajariladi (model qaytadan o’qitiladi), keyin ko’rinadigan va yashirin testlar ishlaydi. Bir vaqtda 2 ta slot (`concurrency=2`, server 4 GB), bitta urinish byudjeti 25 s (`apps/grading/queue.py`).

Nega og’ir:

1. **Ish ikki marta qilinadi.** Kod brauzerda bajarilgan bo’lsa ham, serverda yana noldan bajariladi.
2. **Har urinish qimmat.** Narxi = konteyner ishga tushishi + kutubxonalar importi + talaba kodi + testlar. Haqiqiy sandbox bilan bu vaqt hali o’lchanmagan: 2026-12-17 dagi yuklama sinovida fake sandbox ishlatilgan (`docs/loadtest/2026-12-17.md`, #662).
3. **Dars oxiridagi navbat.** 30 talaba bir vaqtda topshirsa, 2 slot bilan: bitta urinish 8 s bo’lsa oxirgi talaba taxminan 2 daqiqa, 15 s bo’lsa taxminan 4 daqiqa kutadi. Bu hisob taxmin, o’lchash kerak.

## 3. Asosiy qoida: brauzerga ishonib bo’lmaydi

CWE-602 shuni zaiflik deb ataydi: server o’zini himoya qilishni mijozga topshirsa. Tavsiya — har bir tekshiruv serverda takrorlanadi, mijozdagi tekshiruvlar faqat qulaylik va signal uchun qoladi. Jupyter ta’lim hamjamiyatidagi muhokamada ham amaliy kelishuv shu: ochiq testlar brauzerda ishlaydi, baholovchi va yashirin testlar serverda qoladi (Berkeley otter-grader’da ochiq testlar notebook ichida, yopiqlari Gradescope’da).

MLab uchun bundan uchta xulosa chiqadi:

- **Yashirin test kodini brauzerga berib bo’lmaydi**, chunki MLab’da yashirin test yechimning o’zini o’z ichiga oladi. Masalan, `A04/tests/hidden/fit.py` etalon `LinearRegression` modelini o’zi o’qitib, koeffitsientlarni solishtiradi. Testni bergan — yechimni bergan.
- **Testni shifrlash yoki obfuskatsiya ham ishlamaydi.** Kalit brauzerda bo’lishi kerak, test Pyodide ichida ochilgan paytda xotiradan o’qib olinadi.
- **Kutilgan qiymat xeshini berish ham xavfli.** Kam variantli javoblar (eng yaxshi daraja 1–5, R² to’rt xonagacha) brauzerning o’zida bir necha ming urinishda topiladi. Float’larning yaxlitlash farqi esa to’g’ri javobning xeshini ham buzadi. Xeshni faqat yuzlab bashoratlardan iborat vektor uchun “ehtimol to’g’ri” belgisi sifatida ishlatish mumkin, baho uchun emas.

## 4. Brauzerda Python va ML: imkoniyatlar

| Variant | ML paketlari | Hajm va tezlik | MLab uchun |
| --- | --- | --- | --- |
| Pyodide 314.0.7, Web Worker (hozir bor) | numpy 2.4.6, pandas 3.0.2, scikit-learn 1.8.0, scipy 1.18.0, matplotlib 3.10.8 rasmiy ro’yxatda bor; torch va tensorflow yo’q | \~50 MB birinchi yuklash (ADR-0006), keyin kesh; native Python’dan sekinroq, monoblok CPU’siga bog’liq | Asos bo’lib qoladi |
| JupyterLite (Pyodide ustidagi to’liq Jupyter) | Xuddi shu paketlar | Interfeysi og’irroq | Kerak emas: MLab’ning o’z notebook’i bor. otter-grader unda ishlaydi, lekin u ham yashirin testlarni serverda qoldiradi |
| Sof CPython WASM/WASI qurilmalari | ML paketlari yo’q | Yengil | Mos emas |

- A13 (MLP) va A14 (CNN) brauzerda torch’siz, numpy va scikit-learn bilan qolishi kerak. Og’ir o’qitish monoblokda sekin bo’lgani uchun bu lablarda ma’lumot hajmini kichik ushlash kerak.
- **Xulosa:** kodni brauzerda bajarish va ko’rinadigan testlar to’liq mumkin va allaqachon ishlaydi. Yakuniy bahoni brauzerning o’zida berish xavfsiz emas. Lekin serverdagi og’ir qismni, ya’ni kodni qaytadan bajarishni, har urinishdan olib tashlash mumkin (5-bo’lim).

## 5. Tavsiya: “natija paketi” gibridi

### 5.1 Oqim

1. **Tekshirish** (brauzer, darhol) — hozirgidek, ko’rinadigan testlar bilan.
2. **Topshirish** (brauzer + server, navbatsiz):
   - Brauzer talaba kodini bajaradi va topshiriqda e’lon qilingan chiqishlarni yig’adi. A04 uchun misol: `model.coef_`, `model.intercept_`, `r2`, `mse` va server bergan yashirin kirishlardagi bashoratlar.
   - Serverga kod va natija paketi (bir necha KB JSON) boradi.
   - Server paketni bazadagi kutilgan qiymatlar bilan tolerantlik bilan (`rtol=1e-6` kabi) solishtiradi. Sandbox kerak emas, javob millisekundlarda. Talaba darhol taxminiy ballni ko’radi.
3. **Tasdiqlash** (server sandbox, fonda) — kod sandbox’da yashirin testlar bilan qayta bajariladi, lekin faqat 5.4 dagi holatlarda.

### 5.2 Kutilgan qiymatlar qayerdan olinadi

- `import_content` paytida har variant uchun yechim sandbox’da bir marta bajariladi (`apps/grading/solutions.py` allaqachon shuni qiladi) va chiqishlar bazaga yoziladi: yangi `ExpectedOutput` jadvali (topshiriq, variant yoki talaba, kalit, qiymat, tolerantlik).
- Kutilgan qiymatlar va yechimlar talabaga hech qanday API orqali qaytmaydi. Javobda faqat qadam bo’yicha “o’tdi / o’tmadi” va ball bo’ladi.

### 5.3 Yashirin kirishlar (Kaggle uslubi)

- Server har urinish uchun challenge beradi: maqsad ustunisiz belgilar jadvali (masalan, 50 qator). Talaba modeli shu qatorlarga bashorat qiladi, server bashoratni etalon bilan solishtiradi.
- Talaba kirishlarni ko’radi, to’g’ri javoblarni ko’rmaydi. To’g’ri bashorat yuborish uchun to’g’ri modelga ega bo’lishi kerak, ya’ni vazifani bajarishi kerak.
- Challenge server tomonidan HMAC bilan imzolanadi (id, talaba, urinish, muddat). Shunda boshqa talabaning challenge’i yoki natijasini qayta ishlatib bo’lmaydi.
- Brauzerda natijani “imzolash” ma’nosiz: kalit brauzerda bo’lsa, talaba istalgan natijani imzolay oladi. Imzo faqat server kaliti bilan ma’noga ega.

### 5.4 Sandbox qachon ishlaydi

- Muddat tugagach, har topshiriqning yakuniy (yoki eng yaxshi) urinishi — bir marta.
- Nazorat va imtihon rejimidagi barcha urinishlar.
- Shubhali holatlar darhol: kod va natija mos kelmaydi (masalan, kodda model yo’q, lekin natija to’g’ri; kod brauzerda xato bergan, paket esa to’g’ri).
- Tasodifiy 10–20% urinishlar (talaba qaysi biri tekshirilishini bilmaydi).
- Sandbox natijasi taxminiy balldan farq qilsa: rasmiy ball sandbox’niki bo’ladi, yozuvga “nomuvofiqlik” belgisi qo’yiladi va o’qituvchi panelida ko’rinadi.

Natijada sandbox yuklamasi “har urinish”dan “har topshiriqqa bir-ikki marta”ga tushadi va dars oxiridagi navbat yo’qoladi.

### 5.5 Sandbox’ni tezlashtirish

- **Avval o’lchash:** konteyner starti, import, talaba kodi va testlar vaqtini alohida log qilish (#662 doirasida).
- **Iliq konteynerlar:** launcher oldindan 1–2 konteynerni ushlab turadi, ularda kutubxonalar import qilingan va runner stdin’ni kutyapti. So’rov kelganda payload shu konteynerga beriladi, ish tugagach konteyner o’chiriladi va o’rniga yangisi isitiladi. Har urinish baribir yangi konteynerda bo’ladi, izolyatsiya o’zgarmaydi; faqat start va import vaqti yo’qoladi. Iliq konteynerlar RAM’ni doimiy egallaydi, shuning uchun soni 4 GB serverda o’lchab tanlanadi.

### 5.6 Qoladigan xavflar va javoblari

- **Paketni qo’lda yasash.** Talaba konsoldan istalgan raqamni yuborishi mumkin, lekin to’g’ri raqamni bilish uchun baribir to’g’ri hisoblashi kerak. Boshqa talabadan raqam olishga qarshi — 5.7.
- **Taxmin qilib yaqinlashish.** Ko’p urinish bilan qiymatni topishga harakat. Javob: qattiq tolerantlik, soatiga urinishlar cheklovi, urinishlar soni o’qituvchiga ko’rinadi.
- **Kod bir narsa, natija boshqa narsa.** Tasdiqlash sandbox’i ushlaydi (5.4).

### 5.7 Har talabaga alohida parametrlar

- Hozir har labda 15 variant (3 daraja × 5). 30 talabalik guruhda bitta variant ikki talabaga tushadi va ular raqam almashishi mumkin.
- Taklif: variant shablonidan har talaba uchun alohida parametrlar (seed, test\_size, belgilar to’plami, dataset qismi). Kutilgan qiymatlar talabaga topshiriq tayinlanganda fonda sandbox’da hisoblanadi: 30 talaba × 15 lab ≈ 450 ishga tushirish, semestr davomida, yuklama yo’q paytda.
- Shunda “kimdandir raqam olish” ishlamaydi. Kod ko’chirishni esa o’xshashlik tekshiruvi va tushunish savollari ushlaydi (akademik halollik takliflari alohida hujjatda).

## 6. Yechim va testlar sizib chiqishi mumkin bo’lgan yo’llar

| Yo’l | Hozirgi holat | Chora | Qoldiq xavf |
| --- | --- | --- | --- |
| 1. Public GitHub repo | `content/labs/*/tests/hidden`, `solutions/`, `independent/solutions` va variant fayllaridagi savollarning `answer` maydoni ochiq | Bu fayllarni alohida private repoga yoki shifrlangan papkaga ko’chirish (kalit faqat serverda); `import_content` ularni serverdagi yo’ldan o’qiydi; yechimlar CI’si private repoda | Allaqachon ochiq bo’lgan hammasi oshkor bo’lgan deb hisoblanadi: yangi yashirin testlar va variantlar yoziladi. Git tarixini tozalash yordam beradi, lekin forklar va nusxalarni qaytarib bo’lmaydi |
| 2. Frontend bundle va source map | Bundle’da yechim yo’q, Vite prod build’da source map o’chiq | CI tekshiruvi: `dist` ichida yashirin test yoki yechim matni yo’qligi | Yo’q |
| 3. API javoblari | Talaba API’si faqat ko’rinadigan testni beradi; savollar javobsiz qaytadi (`_pending_questions`); o’qituvchi API’lari `STAFF_OR_INSTRUCTOR` bilan | Avtomatik test: talaba rolidagi har endpoint javobida yechim, yashirin test va `answer` kaliti yo’q | Yangi endpoint qo’shilganda test ushlaydi |
| 4. Natija xabarlari | Yashirin test nomi va xabari ko’rsatilmaydi (AGR-05) | Hozirgidek | Ballning o’zi signal: urinishlar cheklovi kerak |
| 5. Pyodide worker | Sahifa bilan bir origin’da; talaba kodi API’ni faqat o’z nomidan chaqira oladi (ADR-0006) | 1 va 3 bajarilsa, API’da yashirin narsa yo’q | Yo’q |
| 6. Sahifani saqlash, DevTools Network/Sources, kesh, IndexedDB | Brauzerda faqat shart, ko’rinadigan testlar va talabaning o’z kodi bor | 1–3 bajarilsa, bu yo’llarda yechim yo’q va ularni yopishga ehtiyoj qolmaydi | Yo’q |
| 7. O’qituvchi kompyuteri | Sinfda ochiq qolgan o’qituvchi sessiyasi | O’qituvchi sessiyasi qisqa muddatli; sinf kompyuterida o’qituvchi roli ishlatilmaydi | Inson omili |
| 8. Boshqa talabalar (Telegram, chat, ekran surati) | Bloklab bo’lmaydi | Har talabaga alohida parametrlar, o’xshashlik tekshiruvi, tushunish savollari | Kod ko’chirish qoladi, lekin aniqlanadi |
| 9. AI vositalari va brauzer kengaytmalari | F12 bilan aloqasi yo’q | Imtihonda SEB yoki sinf siyosati; mashg’ulotda jarayon qaydlari (paste va tab almashtirish qaydlari allaqachon bor) | Telefon va ikkinchi qurilma |
| 10. CI va server | Prod serverdagi self-hosted runner public repoga ulangan (audit, J2) | Yashirin fayllar serverga ko’chganda bu runner ham yopilishi shart, aks holda ular runner orqali yana ochiladi | Yo’q, agar ikkalasi birga qilinsa |

## 7. F12, o’ng tugma, Ctrl+S va boshqalar: halol baho

| Chora | Nimani to’sadi | Qanday chetlab o’tiladi | Tavsiya |
| --- | --- | --- | --- |
| F12, Ctrl+Shift+I/J/C ni JS bilan ushlash | Shu tugmalarni | Brauzer menyusi (More tools → Developer tools), DevTools’ni sahifa ochilishidan oldin ochish, boshqa brauzer | Faqat nazorat rejimida, yengil to’siq sifatida |
| DevTools ochilganini aniqlash (disable-devtool kabi kutubxonalar: oyna o’lchami, `debugger` vaqti, `toString` hiylalari) | Ba’zi muhitlarda DevTools ochilganini sezadi | Kutubxonaning o’zi hamma muhitda ishlamasligini tan oladi; tayyor userscript’lar uni o’chiradi; yolg’on signallar beradi (oyna o’lchami, sekin kompyuter) | Bloklash uchun emas: nazorat rejimida faqat “ehtimol DevTools” hodisasini qayd qilish, o’qituvchiga signal. Jazo uchun dalil emas |
| O’ng tugmani (contextmenu) taqiqlash | Kontekst menyusini | Klaviatura, brauzer menyusi, JS’ni o’chirish | Tavsiya etilmaydi: editorda nusxa/qo’yishga va maxsus imkoniyatlarga xalaqit beradi, himoyasi yo’q |
| Ctrl+S, Ctrl+U, Ctrl+P ni ushlash | Shu tugmalarni | Brauzer menyusi, `view-source:` manzili, `curl` | Faqat nazorat rejimida; sahifada sir bo’lmagani uchun ahamiyati kam |
| Nusxa/qo’yishni cheklash | Katta matn qo’yishni | Qo’lda terish | Allaqachon bor (chegara, nazorat rejimida taqiq, qayd) |
| JS yoki WASM obfuskatsiyasi | O’qishni qiyinlashtiradi | Vaqt va sabr; yechim brauzerda bo’lsa baribir topiladi | Yechimni himoya qilish uchun yaramaydi |
| Brauzer siyosatlari (Chromium: `DeveloperToolsAvailability = 2`, `URLBlocklist: view-source:*`, kengaytmalarni bloklash) kompyuter sinfida GPO orqali | DevTools, inspect va view-source butunlay o’chadi; bu sahifa emas, brauzerning o’zi | Boshqa yoki portable brauzer (Windows’da dastur ishga tushirishni AppLocker bilan cheklash kerak), shaxsiy telefon | Kompyuter sinfidagi imtihon uchun tavsiya, IT bo’limi bilan |
| Safe Exam Browser (SEB) | Imtihon uchun yopiq brauzer: boshqa ilova va oynalarga o’tish cheklanadi. Server har so’rovdagi `X-SafeExamBrowser-ConfigKeyHash` sarlavhasini (URL va Config Key’ning SHA-256 xeshi) tekshiradi va mos kelmasa imtihonni boshlamaydi | Ikkinchi qurilma (telefon); virtual mashina (SEB’da taqiqlash sozlamasi bor, lekin to’liq kafolat emas) | Imtihon va yakuniy nazorat uchun asosiy chora. Pyodide/WASM’ning SEB ichida ishlashini oldindan sinash kerak |

**Xulosa:** sahifadagi JS bloklar talabani emas, faqat sahifani boshqaradi. Brauzerni boshqarish faqat siyosat yoki SEB bilan mumkin. Shuning uchun asosiy kuch yechimni brauzerga bermaslikka sarflanadi, bloklar esa faqat imtihonda qo’shimcha qatlam bo’ladi.

## 8. Rejimlar bo’yicha yakuniy taklif

| Rejim | Kod qayerda bajariladi | Baho | Himoya |
| --- | --- | --- | --- |
| Mashg’ulot (laboratoriya) | Brauzer | Natija paketi darhol + tanlab sandbox | Ochiq testlar, alohida parametrlar, qaydlar |
| Muddatli topshiriq | Brauzer | Natija paketi + yakuniy urinish sandbox’da tasdiqlanadi | Yuqoridagilar + o’xshashlik tekshiruvi va tushunish savollari |
| Nazorat va imtihon | Brauzer, SEB ichida | Har urinish sandbox’da | SEB Config Key, sinf siyosatlari, JS to’siqlari va DevTools qaydi |

## 9. Amalga oshirish rejasi

Tartib muhimlik bo’yicha. Har bosqich alohida PR, repodagi `CLAUDE.md` qoidalari bilan; `deploy/`, launcher va workflow o’zgarishlari `needs:owner`.

**0-bosqich. Kontentni ajratish (eng muhimi, boshqalardan oldin)**

- Yashirin testlar, yechimlar va savol javoblarini private repoga yoki shifrlangan papkaga ko’chirish; public repoda shartlar va ko’rinadigan testlar qoladi.
- `import_content` ga serverdagi private yo’l parametri; yechimlar tekshiruvi (`check_lab_solutions`) private CI’da.
- Oshkor bo’lgan yashirin testlar va variantlarni yangilash (materiallar sifati bo’yicha ish bilan birga).
- Self-hosted runner masalasini (J2) shu bilan birga yopish.
- Qabul mezoni: public repoda `tests/hidden`, `solutions/` va `answer:` qolmagan; CI’da grep tekshiruvi buni ushlab turadi.

**1-bosqich. Natija paketi va darhol tekshiruv**

- `assignment.yaml` ga `outputs:` bo’limi (kalit, tur, tolerantlik).
- `ExpectedOutput` modeli va migratsiya; import paytida hisoblash.
- Topshirish API’siga ixtiyoriy `outputs`; `apps/grading/instant.py` solishtirish moduli.
- Frontend: Pyodide’dan chiqishlarni yig’ish (`checker.ts` yonida).
- Topshiriq bo’yicha bayroq (`instant_check: true`), eski oqim zaxira bo’lib qoladi.
- Qabul mezoni: navbatsiz javob; namunaviy yechim va `wrong.py` bo’yicha natija sandbox bilan 100% mos.

**2-bosqich. Tanlab tasdiqlash va iliq konteynerlar**

- 5.4 dagi siyosat, `verified` holati, nomuvofiqlik belgisi, o’qituvchi panelida ko’rsatish.
- Launcher’da iliq konteynerlar va vaqt o’lchovlari.

**3-bosqich. Yashirin kirishlar va alohida parametrlar**

- HMAC bilan imzolangan challenge endpoint’i.
- Talaba bo’yicha parametr generatori va fonda kutilgan qiymatlarni hisoblash.

**4-bosqich. Imtihon rejimi**

- Guruh sozlamasi orqali yoqiladigan SEB Config Key tekshiruvi (middleware) va SEB konfiguratsiya fayli.
- Nazorat rejimida JS to’siqlari (F12, Ctrl+U, Ctrl+S) va `devtools_suspected` hodisasi; o’ng tugma taqiqlanmaydi.
- Kompyuter sinflari uchun IT bo’limiga yo’riqnoma: `DeveloperToolsAvailability`, `URLBlocklist`, kengaytmalarni bloklash, portable brauzerlarni cheklash.

## 10. Ochiq savollar va o’lchovlar

- Haqiqiy sandbox’da bitta urinish necha soniya (start, import, kod, testlar alohida)?
- Monoblokda Pyodide’da eng og’ir lablar (A13, A14) necha soniya ishlaydi?
- SEB’ning Windows versiyasida Pyodide/WASM ishlaydimi va kompyuter sinflariga SEB o’rnatish mumkinmi?
- Kompyuter sinflari domen va guruh siyosatlari (GPO) bilan boshqariladimi?

## 11. Manbalar

- Pyodide’dagi paketlar ro’yxati (314.0.8): https://pyodide.org/en/stable/usage/packages-in-pyodide.html
- CWE-602, mijoz tomonidagi himoyaga tayanish: https://cwe.mitre.org/data/definitions/602
- Jupyter ta’lim hamjamiyati, WASM’da notebook baholashni himoyalash muhokamasi: https://groups.google.com/g/jupyter-education/c/ZReN0IgWBzs
- Avtobaholovchilar xavfsizligi (Gradescope tajribasi): https://saligrama.pages.dev/blog/gradescope-autograder-security
- Safe Exam Browser, Config Key: https://www.safeexambrowser.org/developer/seb-config-key.html
- DeveloperToolsAvailability siyosati (Edge hujjati; Chromium’da xuddi shu nomli siyosat): https://learn.microsoft.com/en-us/deployedge/microsoft-edge-policies/developertoolsavailability
- disable-devtool kutubxonasi va uning cheklovlari: https://github.com/theajack/disable-devtool
- MLab repo: `docs/adr/0006-pyodide-delivery.md`, `docs/adr/0007-sandbox-grading.md`, `docs/loadtest/2026-12-17.md`, `apps/grading/`, `sandbox/`

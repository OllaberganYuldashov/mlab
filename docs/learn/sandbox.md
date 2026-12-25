# Sandbox: talaba kodi serverda qanday xavfsiz tekshiriladi

> Kim uchun: loyiha egasi. Qaror: ADR-0007. O'qish vaqti: ~10 daqiqa.

## 1. Nega sandbox?

"Tekshirish" brauzerda ishlaydi — lekin u yerda talaba hamma narsani ko'radi va o'zgartira oladi. Rasmiy ball uchun
kod **serverda**, talaba ko'rmaydigan **yashirin testlar** bilan tekshirilishi kerak. Ammo talaba kodi — begona kod:
u fayllarni o'chirishga, tarmoqqa chiqishga yoki serverni "qotirib" qo'yishga urinishi mumkin. Shuning uchun u
**sandbox** — har safar yangi yaratilib, keyin o'chiriladigan, qattiq cheklangan konteynerda bajariladi.

## 2. Bitta topshirish yo'li

```text
Talaba "Topshirish" → Django: Submission (queued) → Redis navbati → Celery worker (2 ta parallel)
   → sandbox-launcher: yangi konteyner (tarmoqsiz, 512 MB, 60 s) → runner.py testlarni bajaradi → JSON natija
   → worker: ball saqlanadi (done) → WebSocket: talabaga natija
```

## 3. Konteyner cheklovlari va nima uchun

| Cheklov | Nimadan himoya |
| --- | --- |
| Tarmoq yo'q | Ma'lumot o'g'irlash, tashqi hujum, javob yuklab olish |
| Faqat o'qiladigan fayl tizimi | Image yoki tizimni buzish |
| Root'siz foydalanuvchi, `cap-drop ALL`, `no-new-privileges` | Konteynerdan chiqishga urinishlar |
| 512 MB xotira, 1 CPU | Serverning boshqa qismlarini bo'g'ib qo'yish |
| 60 soniya | Cheksiz sikl |
| Jarayonlar soni (64) | "Fork-bomba" |

## 4. Nega alohida "launcher"?

Docker'ni boshqarish huquqi = serverda root huquqi. Agar bu huquq Celery worker'da bo'lsa va worker buzilsa — butun
server xavf ostida. Shuning uchun Docker'ga faqat kichik `sandbox-launcher` xizmati kiradi va u tashqariga **bitta**
amal beradi: "shu kodni shu testlar bilan ishga tushir". Konteyner sozlamalari uning kodida qotirilgan — hech kim
"imtiyozli konteyner yarat" deb so'ray olmaydi.

## 5. Brauzer va server natijasi bir xil bo'lishi uchun

Sandbox image'dagi Python paketlari Pyodide'dagi bilan aynan bir xil versiyada (numpy 2.4.6, pandas 3.0.2,
scikit-learn 1.8.0 ...). Aks holda talaba "Tekshirish"da o'tib, "Topshirish"da yiqilishi mumkin edi.

## 6. Image va runner amalda (I3-05)

- `sandbox/Dockerfile`: Python 3.14.10 (digest bilan qotirilgan), paketlar `sandbox/requirements.txt` dan —
  versiya **va hash** bilan (`pip install --require-hashes --only-binary`), pip o'chirilgan, foydalanuvchi UID 10003.
  Datasetlar image ichida, `mlab.load("iris")` brauzerdagidek ishlaydi.
- `sandbox/runner.py`: stdin'dan JSON (kod, testlar, parametrlar), stdout'ga JSON (har test: o'tdi/o'tmadi, vaqt).
  Talaba `print()` lari alohida buferga ketadi — natijani soxtalashtira olmaydi. Yashirin test nomi
  "yashirin test N", xabar faqat "O'tmadi" — test kodi va assert matni chiqmaydi (AGR-05).
- Har kod va test uchun vaqt chegarasi (`signal.alarm`); talabaning `except Exception` bloki uni yuta olmaydi.
- Hujum testlari (`sandbox/tests/test_image_attacks.py`) haqiqiy Docker'da: tarmoq yo'q, fayl yozib bo'lmaydi,
  `/tmp` dan dastur ishga tushmaydi, fork-bomba 64 jarayonda to'xtaydi, xotira 512 MB, cheksiz sikl to'xtatiladi.
- **Ikki jarayon (#204).** Avval runner talaba kodi bilan bitta jarayonda edi va ikki hujum ishlardi:
  `os.write(1, soxta_json)` + `os._exit(0)` (100 ball) va `sys._getframe(1).f_locals` orqali yashirin
  testlarni o'qish. Endi:
  - **ota jarayon** kirishni, testlarni va natija kanalini (asl stdout) ushlaydi, talaba kodini bajarmaydi;
    test funksiyalari nomlarini faqat `ast` bilan oladi (test kodi otada bajarilmaydi);
  - **bola jarayon** — yangi interpretator (`fork` emas: ota xotirasi, demak testlar ham meros qolmaydi).
    Avval faqat kod va parametrlarni oladi; testlar kod tugagandan keyin **bittadan** keladi — avval
    ko'rinadiganlar, keyin yashirinlar;
  - bolaning stdout'i alohida pipe: ota uni faqat talaba kodi ishlayotganda o'qiydi va keyin yopadi —
    testlar paytida talaba hech narsa chop eta olmaydi (yashirin qiymatni ham);
  - har test fayliga tasodifiy **nonce**; bola javobi qat'iy tekshiriladi (nonce, qatorlar soni = test
    funksiyalari soni). Soxta qator, ortiqcha javob yoki jarayon kutilmaganda tugashi — `code_error`,
    barcha testlar o'tmagan. Yashirin test nomi va xabarini ota qo'yadi: bola faqat `passed` beradi;
  - talaba kodi fonda **thread** (`sys._current_frames()`) yoki tirik **jarayon** qoldirsa (ota —
    `PR_SET_CHILD_SUBREAPER`, `setsid` bilan qochgan nevara ham ko'rinadi) — `code_error`;
  - ota `PR_SET_DUMPABLE=0`: bir xil uid'dagi bola `/proc/<ota>/fd/1` ga yoza olmaydi, `/proc/<ota>/mem` ni
    o'qiy olmaydi, `ptrace` qila olmaydi; launcher runner 0/2 dan boshqa kod bilan tugasa JSON'ni qabul qilmaydi
    (ota o'ldirilgan bo'lishi mumkin); yashirin testning `ms` i ham 0 (sizdirish kanali);
  - `_Timeout` ni `except BaseException` bilan yutgan kod — ota `time_limit + 5 s` da o'ldiradi;
  - worker (`service._valid_result`) natijadagi (step, kind) to'plami so'rovdagi test fayllari bilan aynan
    bir xilligini tekshiradi — ortiqcha yoki yetishmayotgani `bad_result`.
- **Qoldiq xavf (#211, egasining qarori — A: qabul qilish + aniqlash, 2026-11-30):** testlar talaba kodi ishlagan
  interpretatorda bajariladi. Python ichki mexanizmlarini biladigan talaba oldindan "hook" (`json.dumps` ni
  almashtirish, `sys.settrace`) qo'yib bola javobini soxtalashtirishi mumkin — nonce buni to'xtatmaydi. Shuningdek,
  testlar talaba obyektlarini chaqiradi (`ns["model"].predict(X)`), shuning uchun ataylab yozilgan obyekt (`__eq__`
  doim `True`, test ichida frame'larni o'zgartirish) testni aldashi mumkin. Bu to'liq yopilmaydi, balki **aniqlanadi**
  (to'liq himoya — B varianti, #496, R2):
  - `apps/grading/code_flags.py` topshirilgan kodni `ast.parse` qiladi (**bajarmaydi**, AGR-03) va naqshlarni
    7 belgiga ajratadi: `trace` (`sys.settrace`, `setprofile`, `sys.monitoring`), `audit_hook`, `signal`
    (`setitimer`, `alarm`, `signal.signal`), `frame_access` (`sys._getframe`, `inspect.stack`, `gc.get_referrers`,
    `.f_back`, `__globals__`), `monkeypatch` (`json`/`builtins`/`sys`/`unittest` ... ga yozish, `setattr`,
    `sys.modules`, runner moduli `__main__` ga har qanday murojaat — #167), `process` (`os._exit`, `os.write`, `ctypes`, `subprocess`, `/proc/`), `dynamic_code`
    (`exec`, `eval`, `__import__` — naqshni yashirish usuli). Import taxalluslari (`import sys as s`,
    `from sys import settrace as st`) va `getattr(sys, "settrace")` ham yechiladi;
  - belgilar `Submission.code_flags` ga topshirish paytida yoziladi va o'qituvchining "Shubhali holatlar" panelida
    (INT-04) "Koddagi xavfli naqshlar" ustunida ko'rinadi. **Ball o'zgarmaydi** — qarorni o'qituvchi kodni ko'rib,
    tushunish savollari (INT-02) natijasi bilan birga qabul qiladi;
  - tahlil iterativ (`ast.walk`): juda chuqur ifoda bilan tahlilni yiqitib bo'lmaydi; parser rad etgan kod
    sandbox'da ham kompilyatsiya bo'lmaydi, demak hook ham ishlamaydi;
  - **#545 (S-02, 2026-12-11):** ikki qatlam qo'shildi.
    - *Himoya:* bola jarayon talaba kodidan **oldin** `builtins` lug'atining nusxasini oladi; test fayllari shu
      toza nusxa bilan kompilyatsiya qilinadi va bajariladi (har faylga yangi nusxa). Talaba kodi umumiy
      `builtins` modulini o'zgartirsa ham, test yuklash va **test manbasidagi** `abs`, `len`, `sum` ... asl
      holida qoladi. Testlar chaqiradigan kutubxona kodi (numpy, sklearn) esa jonli `builtins` ni ko'radi.
    - *Aniqlash:* `monkeypatch` endi import'siz yo'llarni ham ushlaydi — `__self__`, `__dict__`, `__builtins__`,
      `__setattr__` atributlari (o'qish ham; `self.__dict__` — ruxsat), `vars(x)`, nishoni oddiy zanjir bo'lmagan
      yozish yoki `setattr` (`f().x = ...`), tuple/`for`/`with` nishonlari, modulni oddiy nomga bog'lash
      (`b = builtins`). Import qilingan **har qanday** modulga yozish belgilanadi; ruxsat ro'yxati — `os.environ`,
      `pandas.options`, `matplotlib` `rcParams`.
      `frame_access` ga `f_code`, `tb_next`, `__func__` qo'shildi.
    - *Nima qoladi (#496):* testlar baribir talaba kodi bilan bitta jarayonda — talaba import qilingan modullarni
      (masalan, `json`) yoki runner'ning o'zini o'zgartira oladi; bu faqat belgi bilan aniqlanadi. To'liq yopish —
      testlarni talaba kodisiz jarayonda bajarish (B varianti).
  - cheklov: bu aniqlash, himoya emas — `exec(base64...)` kabi yashirish `dynamic_code` bilan belgilanadi, lekin
    mazmuni ochilmaydi. Kuchli himoya (**B**: talaba jarayoni faqat ma'lumot qaytaradi, assert'lar talaba kodisiz
    jarayonda) — R2/R3 backlog'i.

O'zingiz sinash (Docker Desktop, repo ildizida):

```powershell
docker build -f sandbox/Dockerfile -t mlab-sandbox:dev .
echo '{"code": "x = 2 + 2", "tests": []}' | docker run --rm -i --network none mlab-sandbox:dev
```

## 6b. Umumiy vaqt byudjeti va cooldown (#547, S-06)

Muammo: launcher'da faqat **2 ta slot** bor. `time_limit` (10 s) talaba kodi va **har test** uchun
alohida edi — 5 ta osilib qoladigan test 50 s, umumiy chegara esa konteyner umri (60 s). Ikki talaba
butun guruhning baholash navbatini bir daqiqaga to'xtatishi mumkin edi.

- **Byudjet** (`budget`, default 25 s, `service.GRADING_BUDGET`): ota jarayon butun topshiriq uchun
  bitta muddat qo'yadi; har `read` shundan oshmaydi. Muddat tugasa bola o'ldiriladi:
  `code_error` "Vaqt tugadi (umumiy 25 s)", tugagan test fayllari natijasi saqlanadi, qolganlari
  o'tmagan. Kontent yechimlari sig'adi: `check_lab_solutions` eng sekin urinishni chiqaradi
  (2026-12-11: 5.7 s, 225 variant).
- **`timed_out`**: natijadagi belgi — talaba kodi yoki test vaqti tugadimi, byudjet yoki launcher'ning
  60 s chegarasi. Ota **o'zi o'lchaydi** (bola "Vaqt tugadi" xabarini yashirsa ham).
- **Cooldown** (talaba bo'yicha, barcha topshiriqlar): oxirgi 2 ta baholangan urinishda vaqt tugagan
  bo'lsa, keyingi topshirish 60 s dan keyin — `429 submission_cooldown`, `Retry-After` sarlavhasi va
  `retry_after` maydoni. Ikkinchi ketma-ket vaqt tugashi urinishga `repeated_timeout` belgisini
  qo'yadi — o'qituvchi uni halollik panelida ko'radi (ballga ta'sir yo'q).

## 6a. Launcher amalda (I3-18a, #202)

`sandbox/launcher.py` — ~250 qator, faqat Python standart kutubxonasi (yangi paket yo'q):

- Ikki yo'l: `POST /run` (runner JSON'i) va `GET /healthz`. Boshqa hamma narsa — 404/405; 2 MB dan katta so'rov — 413
  (tana o'qilmaydi ham).
- Har so'rov uchun `docker run --rm -i --name mlab-sbx-<tasodifiy> <ADR cheklovlari> <SANDBOX_IMAGE>`. Image va
  cheklovlar kodda — so'rovdagi hech bir maydon `docker` argumentiga tushmaydi (test: `--privileged` so'rasa ham yo'q).
  Cheklovlar ro'yxati hujum testlaridagi bilan aynan bir xilligini alohida test tekshiradi.
- 60 s dan keyin CLI o'ldiriladi va **har holatda** `docker rm -f` — konteyner "osilib" qolmaydi.
- Chiqish 512 KB dan oshsa — to'xtatiladi. Talaba aybi bo'lgan holatlar (vaqt, 512 MB xotira, juda katta chiqish)
  `code_error` bo'lib qaytadi — worker qayta urinmaydi, ball 0. Docker ishlamasa yoki 2 ta konteyner band bo'lsa —
  503: worker keyinroq qayta urinadi (`SandboxUnavailable`). **Busy** (2 slot band, `launcher.busy` logi) — `SandboxBusy`:
  15 daqiqa (`BUSY_GRACE`) ichida urinish sanalmaydi va Celery 12 martagacha kutadi (#488) — vaqtinchalik ortiqcha
  yuklama doimiy xatoga aylanmaydi. Invariant: **worker `--concurrency` ≤ launcher slotlari (2)**; ikkinchi worker
  replikasi qo'shilsa, slotlar ham oshiriladi, aks holda busy doimiy bo'ladi.
- Celery retry'dan keyin yozuv qayta egallanganda `requeued_at` tozalanadi (#487): shu urinishda worker o'lsa,
  sweeper 180 s (`STALE_RUNNING`) dan keyin darhol qayta yuboradi, 10 daqiqa kutmaydi.
- Logga faqat natija turi, vaqt va so'rov hajmi yoziladi — kod va yashirin testlar hech qachon (test bilan).
- Image: `sandbox/launcher.Dockerfile` (`docker` CLI + python3, root emas). Soket guruhi va compose — #203.
- **Kim chaqira oladi (#490).** Ikki qatlam (defence in depth):
  1. *Tarmoq:* prod'da launcher faqat `sandbox` tarmog'ida (`internal: true` — internetga chiqmaydi). Unga faqat
     `worker` (`/run`) va `web` (holat sahifasi, `/healthz`) ulangan; db, redis, caddy, beat uni ko'rmaydi.
  2. *Token:* `POST /run` faqat `Authorization: Bearer <SANDBOX_LAUNCHER_TOKEN>` bilan. Taqqoslash
     `hmac.compare_digest` (doimiy vaqt — javob vaqtidan tokenni harfma-harf taxmin qilib bo'lmaydi). Tokensiz so'rov
     tanasi o'qilmaydi va slot olinmaydi — web'dagi SSRF ham 2 slotni band qilib baholashni to'xtata olmaydi.
     `/healthz` ochiq (Docker healthcheck va holat sahifasi). Token kamida 32 ko'rinadigan ASCII belgi; yo'q bo'lsa
     launcher ham, prod Django ham ishga tushmaydi (fail fast). Yaratish:
     `python3 -c "import secrets;print(secrets.token_urlsafe(32))"` → server `.env`.
  Nega faqat tarmoq emas? Web holat sahifasi uchun launcher'ni ko'rishi kerak, web esa internetga eng ochiq servis.

## 6v. Iliq konteynerlar (#727)

Muammo: bitta topshirishning ~1,7 soniyasidan 1,5 tasi tayyorgarlikka ketardi — konteyner ochish, Python'ni ishga
tushirish, numpy/pandas/sklearn'ni yuklash. Yechim — taksi bekati kabi: bitta mashina doim motori yoqilgan holda turadi.

- **Qanday ishlaydi.** Launcher bitta konteynerni oldindan ochadi. Runner kutubxonalarni yuklaydi va kodni kutadi.
  So'rov kelganda kod shu konteynerga beriladi, ishdan keyin u **o'chiriladi** va o'rniga yangisi isitiladi.
- **Xavfsizlik o'zgarmaydi.** Har urinish baribir o'z konteynerida: oldingi talabaning fayli yoki o'zgartirgan moduli
  keyingisiga o'tmaydi (haqiqiy Docker testi bor). Cheklovlar bir xil. Kutayotgan konteynerda na kod, na test bor;
  yashirin testlar avvalgidek talaba kodi tugagandan keyin beriladi.
- **RAM o'zgarmaydi.** Ishlayotgan + iliq konteynerlar ≤ 2. O'chirilgani tasdiqlanmagan konteyner ham hisobda qoladi.
- **`go` signali.** So'rov kelganda yuklash tugamagan bo'lsa, bola qolgan kutubxonalarni tashlab, darhol kodga o'tadi.
  Aks holda uzluksiz navbatda har talaba o'ziga kerak bo'lmagan matplotlib'ni ham kutardi (o'lchovda ko'ringan).
- **Nosozlik.** Iliq konteyner kutish paytida o'lsa (Docker qayta ishga tushdi, xotira yetmadi), launcher yangisini ochadi.
  Bola o'lgan bo'lsa, runner 3 kodi bilan tugaydi, launcher 503 qaytaradi va worker qayta urinadi — talaba 0 ball olmaydi.
  Launcher o'lsa, iliq konteynerning stdin'i yopiladi va u o'zi tugaydi.
- **Sozlama:** `SANDBOX_WARM_CONTAINERS` — 0 (o'chiq), 1 (default) yoki 2.
- **O'lchov:** har urinish uchun `launcher.timings` logi: `warm`, `total_ms` (worker kutgan vaqt), `start_ms` (konteyner),
  `import_ms` (oldindan yuklash), `ready_wait_ms` (so'rovdan keyin tayyor bo'lishni kutish), `code_ms`, `tests_ms`.
  Iliq konteynerda start va import so'rovdan oldin o'tgan, `total_ms` ga kirmaydi. Natijalar: `docs/loadtest/2026-12-23-sandbox.md`.
- **Qoldiq farq:** iliq konteynerda kutubxonalar xotirada turadi (~160 MB). 350 MB dan ko'p xotira so'raydigan va shu
  kutubxonalarni ishlatmaydigan kod sovuqda o'tib, iliqda chegaraga urilishi mumkin. Bizning lablarda bunday kod yo'q.

## 7. Brauzerdagi "Tekshirish" (I3-04)

"Tekshirish" tugmasi serverga hech narsa yubormaydi: ko'rinadigan testlar talabaning o'z brauzerida, Pyodide'da ishlaydi
(`frontend/src/lab/checker.ts`). Runner `sandbox/runner.py` ning nusxasi — bir xil qoidalar:

- talaba kodi (notebook'ning kod kataklari tartib bilan) **yangi** nomlar fazosida bajariladi — notebook'da qo'lda
  yaratilgan, lekin kodda yo'q o'zgaruvchi testga "sirg'alib" o'tmaydi;
- har `test_*(ns, params)` alohida; `assert` matni talabaga ko'rinadi (bu ko'rinadigan test);
- vaqt chegarasi (30 s) JS tomonda: oshsa worker o'ldiriladi va yangisi ochiladi (cheksiz sikl sahifani qotirmaydi).
  Paketlarni yuklash vaqti chegaraga kirmaydi — avval talaba kodi importlari bo'yicha paketlar yuklanadi;
- talaba kodi va testlar Python dasturiga **JSON satr literali** sifatida qo'yiladi: kod ichidagi `"""` yoki
  `\` dastur tuzilishini buza olmaydi.

Nega bu xavfsiz? Brauzerdagi natija baho emas: talaba uni xohlagancha "soxtalashtira" oladi — bu faqat o'ziga ta'sir
qiladi. Baho faqat serverda, yashirin testlar bilan (AGR-05) — yashirin testlar `GET .../assignment` javobiga umuman
kirmaydi (testda tekshirilgan).

## 8. Natija talabaga qanday ko'rsatiladi (I3-08)

Runner javobiga baribir to'liq ishonilmaydi (chuqur himoya; 6-bo'limdagi qoldiq xavf). Shuning uchun serverda (`apps/grading/results.py`) natija qayta "tozalanadi":

- yashirin test nomi har doim "yashirin test N", xabari — "O'tmadi", hatto runner javobida test kodi yoki kutilgan
  qiymat bo'lsa ham;
- talabaning `print()` chiqishi umuman ko'rsatilmaydi: u yashirin testlar ishlayotganda ham yig'iladi va talaba kodi
  test ichidagi qiymatni (masalan, kutilgan javobni) chop etib yuborishi mumkin edi;
- ball qadamlar bo'yicha butun son (`qadam bali × o'tgan / jami`, pastga yaxlitlash), rasmiy ball — eng yuqori
  urinish (mashq urinishlari hisobga kirmaydi), kechikish jarimasi bilan — `Decimal`.

## 8a. Baholash nosozligi — runbook (#489)

**Belgi:** tizim holati sahifasida (ADM-03) "Sandbox" qizil, talabalarda "Tekshirish vaqtincha ishlamayapti",
loglarda `launcher.docker_unhealthy` yoki `grading.failed` (`sandbox_unavailable`).

1. **Tekshirish.** Worker konteyneridan: `curl -s http://sandbox-launcher:8080/healthz?deep=1`.
   `{"docker": "unavailable"}` (503) — Docker daemon javob bermayapti; oddiy `/healthz` 200 bo'lsa ham
   launcher jarayoni tirik, lekin konteyner ochib bo'lmaydi. Deep natija 5 s keshlanadi.
2. **Tiklash.** Serverda `systemctl status docker` → kerak bo'lsa `systemctl restart docker`, so'ng
   `docker compose -f deploy/compose.prod.yaml up -d sandbox-launcher`. Deep healthz yana 200 bo'lishini kuting.
3. **Qayta baholash.** Nosozlik vaqtida `error/sandbox_unavailable` bo'lib qolgan topshiriqlar o'zi qaytmaydi:
   ```bash
   # avval ro'yxat (hech narsa o'zgarmaydi)
   docker compose -f deploy/compose.prod.yaml exec web \
     python manage.py regrade_submissions --since 2026-12-08T09:00:00+05:00 --dry-run
   # so'ng haqiqiy ishga tushirish
   docker compose -f deploy/compose.prod.yaml exec web \
     python manage.py regrade_submissions --since 2026-12-08T09:00:00+05:00
   ```
   `--since` — nosozlik boshlangan vaqt (vaqt zonasi majburiy). Har yozuv `queued`, `attempts=0` bo'ladi, audit
   jurnalida `submission_regraded` (aktor — tizim), vazifa commit'dan keyin navbatga tushadi. Talabaning shu
   topshiriqda yangi ochiq urinishi bo'lsa — o'tkazib yuboriladi (bir vaqtda bitta ochiq urinish).
   Boshqa xato kodi uchun: `--error worker_lost`.
4. **Hisobot.** Nosozlik 15 daqiqadan oshsa — `docs/incidents/` ga qisqa yozuv.

## 9. Atamalar

| Atama | Ma'nosi |
| --- | --- |
| Konteyner | Alohida, cheklangan muhitda ishlaydigan dastur (Docker) |
| Image | Konteynerning "andozasi" — qaysi Python va paketlar bor |
| Navbat (queue) | Topshirishlar ketma-ket bajarilishi uchun ro'yxat |
| Celery worker | Navbatdan vazifa olib bajaradigan jarayon |
| Idempotent | Bir xil vazifa ikki marta kelsa ham natija bir marta yoziladi |

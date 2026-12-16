# Locust: yuklama sinovi (#318, ADR-0012)

## Nima uchun kerak
SRS NFR-01–05: 100 talaba bir vaqtda ishlaganda sahifa javobi p95 ≤ 500 ms, server tekshiruvi ≤ 30 s,
monitoring ≤ 5 s. Buni "o'zimda tez ishlayapti" bilan emas, o'lchov bilan isbotlash kerak. Locust — Python'da
yozilgan "virtual foydalanuvchilar": har biri haqiqiy talabadek kiradi, lab ochadi, yozadi, topshiradi.

## Asosiy tushunchalar
- **User klassi** — bitta virtual foydalanuvchi turi (`StudentUser`, `InstructorUser`). `on_start` — kirish;
  `@task(n)` — harakat, `n` — og'irligi (avtosaqlash 6 marta, topshirish 1 marta tez-tez).
- **wait_time** — harakatlar orasidagi "o'ylash vaqti" (`between(3, 8)` s). Busiz 100 user = 100 ta to'xtovsiz
  bot, bu dars emas — DoS.
- **-u / -r** — foydalanuvchilar soni va sekundiga nechtadan qo'shilishi (ramp-up). `-r 10` — 100 ta talaba
  10 s ichida kiradi (dars boshi), `-r 2` — 50 s.
- **p95** — so'rovlarning 95% shu vaqtdan tez. O'rtacha emas — o'rtacha sekin 5% ni yashiradi.
- **Maxsus metrika** — `events.request.fire(request_type="SUBMIT", ...)`: topshirishdan natijagacha bo'lgan vaqt
  (NFR-03) HTTP so'rovi emas, lekin hisobotda alohida qator bo'lib chiqadi.

## Ishga tushirish (lokal yoki staging, **prod'da emas**)
```bash
cd backend
uv sync --group load                                   # locust faqat shu guruhda
uv run python manage.py seed_loadtest --students 101   # 100 yuklama + 1 zond talaba
# server: prod'dagidek uvicorn --workers 2 va celery worker (DEBUG=false)
LOAD_SECTION_ID=<id> uv run locust -f loadtest/locustfile.py --headless \
    -u 101 -r 2 -t 6m -H http://127.0.0.1:8000 --csv /tmp/load --only-summary
uv run python -m loadtest.ws_probe --section <id> --samples 30   # parallel, NFR-04
```
Brauzer interfeysi kerak bo'lsa `--headless` siz: `http://localhost:8089` da grafiklar.

## Natijani o'qish
- `Aggregated` qatoridagi 95% ustuni — NFR-01. Locust oxirida p95 > 500 ms yoki xato > 1% bo'lsa chiqish kodi 1.
- `SUBMIT navbat→natija` — NFR-03 (lokalda `SANDBOX_BACKEND=fake`: konteyner vaqtisiz, faqat navbat + Celery).
- Ramp-up paytidagi sekinlik ko'pincha **login**: argon2 parol xeshi ataylab qimmat (~0,1–0,3 s CPU).
- Generator va server bitta mashinada bo'lsa, Locust ham CPU yeydi — natija "yuqori chegara".

## Xatolar va saboqlar
- Hamma virtual foydalanuvchi bitta akkauntda bo'lsa — AUTH-10 sessiyalarni yopadi, lockout ishlaydi: har user'ga
  alohida soxta talaba (`98…` Hemis ID).
- Login IP chegarasi (`AUTH_LOGIN_RATE` 120/min): butun sinf bitta NAT IP orqali chiqsa, 100 kishi bir daqiqada
  sig'adi, 120+ da yo'q.
- Ssenariy yo'llari `loadtest/scenario.py` da — pytest ularni haqiqiy URL va serializer'larga solishtiradi.

## Qo'shimcha o'qish
- Locust hujjatlari: "Writing a locustfile", "Event hooks".
- `docs/learn/connection-pooling.md` — yuklama ostida ulanish puli (ADR-0010).

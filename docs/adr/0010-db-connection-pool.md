# ADR-0010: PostgreSQL ulanish puli (psycopg pool)

- **Sana:** 2026-12-10
- **Holat:** Qabul qilindi (#543, audit #536 ARX-02; egasining 2026-12-10 qarori 7 — A)

## Kontekst
Ilova uvicorn (ASGI, `--workers 2`) ostida ishlaydi. Django ASGI'da har so'rovning sinxron qismi alohida
thread'da bajariladi, `CONN_MAX_AGE=60` esa ulanishni thread'ga bog'lab 60 s ochiq qoldiradi. Natija (audit o'lchovi):
3× yuklamada `pg_stat_activity` 97 ulanishga yetdi (`max_connections=100`), 2985 so'rovdan 1520 tasi HTTP 500
(`too many clients already`), yuklamadan keyin 2 daqiqa davomida 97 ta `idle` ulanish qoldi. Lokal takrorlash
(`tests/db_pool_probe.py`): 30 parallel so'rov → 30 ta ochiq ulanish.

## Variantlar

| Variant | Afzallik | Kamchilik |
| --- | --- | --- |
| A. Django 5.2 psycopg pool (`OPTIONS["pool"]`, `psycopg[pool]`) | Har jarayonda ulanishlar soni `max_size` bilan cheklanadi; ulanish qayta ishlatiladi (har so'rovda yangi TCP + auth yo'q); yangi servis yo'q; Django rasmiy qo'llaydi | Yangi bog'liqlik `psycopg-pool` (~50 KB, sof Python, LGPL-3.0 — psycopg bilan bir xil); pool jarayon ichida — jami byudjetni qo'lda hisoblash kerak |
| B. pgbouncer (transaction mode) | Butun server bo'yicha bitta chegara; jarayonlar sonidan qat'i nazar | Yangi konteyner, konfiguratsiya, monitoring; transaction mode'da server-side cursor va `SET` cheklovlari; 4 GB serverda ortiqcha murakkablik |
| C. Faqat `CONN_MAX_AGE=0` | Eng oddiy, bog'liqliksiz | Har so'rov yangi ulanish ochadi: audit o'lchovida p95 1,6–1,9 s (3× yuklama); ulanishlar soni baribir cheklanmaydi (58 tagacha) |

## Qaror
**A.** `DATABASES["default"]`: `CONN_MAX_AGE=0` (pool talabi), `OPTIONS["pool"] = {min_size, max_size, timeout: 10}`,
`CONN_HEALTH_CHECKS=True` (Django uni pool'ga `check=ConnectionPool.check_connection` qilib uzatadi — DB restart'dan
keyin uzilgan ulanish berilmaydi, #435). Hajmi env'dan: `DB_POOL_MIN_SIZE` (default 1), `DB_POOL_MAX_SIZE`
(default 10); noto'g'ri qiymat — ilova ishga tushmaydi. Bo'sh ulanish 10 s da topilmasa — `OperationalError`
(cheksiz navbat emas).

## Ulanish byudjeti (prod, `deploy/compose.prod.yaml`, PostgreSQL `max_connections=100`)

| Jarayon | Soni | Har biri ko'pi bilan | Jami |
| --- | --- | --- | --- |
| web (uvicorn worker) | 2 | `DB_POOL_MAX_SIZE` = 10 | 20 |
| worker (celery prefork: asosiy + 2 bola) | 3 | 1 (bir thread — pool'dan bittadan ortiq olinmaydi) | 3 |
| beat | 1 | 1 | 1 |
| migrate (bir martalik) | 1 | 1 | 1 |
| Zaxira: `psql`, zaxira nusxa (`pg_dump`), admin | — | — | 10 |
| **Jami** | | | **35 ≤ 100** |

`DB_POOL_MAX_SIZE` ni 30 gacha oshirsa ham (web 60) byudjet 75 da qoladi. Uvicorn worker soni o'zgarsa —
jadval qayta hisoblanadi: `workers × DB_POOL_MAX_SIZE + 15 ≤ max_connections`.

## Oqibatlar
- Regressiya testi `tests/test_nfr_01_db_pool.py` alohida jarayonda ASGI ilovasiga 30 parallel so'rov yuboradi va
  `pg_stat_activity` (o'z `application_name` bilan) ulanishlar soni `DB_POOL_MAX_SIZE` dan oshmasligini tekshiradi
  (oldin: 30, keyin: ≤ 4).
- Celery prefork: pool ulanishlari birinchi so'rovda (fork'dan keyin) ochiladi; Django celery fixup'i bola jarayon
  boshida ulanishlarni yopadi. Deploy'dan keyin `pg_stat_activity` da worker ulanishlari ko'rinishini tekshirish
  (`docs/learn/connection-pooling.md`).
- Testlar ham pool bilan ishlaydi (prod bilan bir xil yo'l).

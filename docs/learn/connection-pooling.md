# Ulanish puli (connection pool) — PostgreSQL va Django

> Qaror: `docs/adr/0010-db-connection-pool.md` (#543). Sozlama: `backend/config/settings/base.py` (`DATABASES`).

## Muammo: nega ulanishlar "oqadi"?
PostgreSQL har ulanish uchun alohida jarayon ochadi (~5–10 MB xotira) va ularning soni `max_connections` bilan
cheklangan (default 100). Ulanish ochish ham arzon emas: TCP, autentifikatsiya, sozlamalar — bir necha millisekund.

Django ilgari `CONN_MAX_AGE=60` bilan ulanishni **thread'ga** bog'lab 60 soniya ochiq saqlardi. WSGI'da thread'lar
soni oz va doimiy — bu yaxshi ishlaydi. Lekin ASGI (uvicorn) da har so'rovning sinxron qismi **o'z thread'ida**
bajariladi: 30 ta parallel so'rov → 30 ta thread → 30 ta ochiq ulanish, va ular 60 s davomida bo'sh turadi.
Dars boshida 100 talaba bir vaqtda kirsa, ulanishlar 100 ga yetadi va yangi so'rovlar `too many clients` bilan
500 qaytaradi (audit #536 ARX-02).

## Yechim: pool
Pool — jarayon ichidagi tayyor ulanishlar "havzasi":

```text
so'rov (thread) ──getconn──► [ ulanish 1 | ulanish 2 | ... | max_size ] ──► PostgreSQL
               ◄──putconn──  (so'rov tugagach ulanish yopilmaydi, havzaga qaytadi)
```

- Ulanishlar soni har jarayonda `max_size` dan **oshmaydi**. Hammasi band bo'lsa, so'rov navbatda kutadi
  (`timeout` = 10 s), keyin xato — server yiqilmaydi.
- Ulanish qayta ishlatiladi — har so'rovda yangi ulanish ochish narxi yo'q.
- `CONN_HEALTH_CHECKS=True`: pool ulanishni berishdan oldin tekshiradi (PostgreSQL qayta ishga tushgan bo'lsa,
  o'lik ulanish berilmaydi).

Django 5.1+ buni o'zi qo'llaydi:

```python
DATABASES = {"default": {
    ...,
    "CONN_MAX_AGE": 0,  # pool bilan majburiy: ulanishni pool boshqaradi
    "CONN_HEALTH_CHECKS": True,
    "OPTIONS": {"pool": {"min_size": 1, "max_size": 10, "timeout": 10}},
}}
```

## Byudjet: qancha ulanish kerak?
Pool **jarayon ichida** — demak jami = jarayonlar soni × `max_size`. Prod'da: 2 uvicorn worker × 10 = 20,
celery va beat ~4, zaxira 10 → 35 ≤ 100. Formula: `workers × DB_POOL_MAX_SIZE + 15 ≤ max_connections`.

## Tekshirish
- Test: `cd backend && uv run pytest tests/test_nfr_01_db_pool.py --no-cov` — 30 parallel ASGI so'rovdan keyin
  ulanishlar ≤ `DB_POOL_MAX_SIZE`.
- Serverda:
  ```bash
  docker compose -f deploy/compose.prod.yaml exec db \
    psql -U mlab -c "SELECT application_name, state, count(*) FROM pg_stat_activity GROUP BY 1, 2;"
  ```
  Yuklama ostida ham jami ulanishlar byudjetdan oshmasligi kerak.

## Muqobillar (nega olinmadi)
- **pgbouncer** — butun server uchun bitta pool, lekin yangi konteyner va konfiguratsiya; bitta 4 GB server uchun ortiqcha.
- **Faqat `CONN_MAX_AGE=0`** — oddiy, lekin har so'rov yangi ulanish: 3× yuklamada p95 1,6–1,9 s.

## O'qish uchun
- Django: "Connection pool" (`docs.djangoproject.com/en/5.2/ref/databases/#connection-pool`).
- psycopg: `psycopg.org/psycopg3/docs/advanced/pool.html`.

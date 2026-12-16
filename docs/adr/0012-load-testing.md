# ADR-0012: Yuklama sinovi vositasi — Locust

- **Sana:** 2026-12-17
- **Holat:** Qabul qilindi (#318, tungi run; NFR-01–NFR-05)
- **Raqam:** 0011 — ochiq PR #658 (zaxira shifrlash) da band.

## Kontekst
R1 qabul mezoni (SRS 9): "Yuklama sinovi: 100 virtual talaba, NFR-01–04 bajariladi". Ssenariy darsdagi talabani
takrorlashi kerak: kirish (CSRF + sessiya cookie), ma'ruza, laboratoriya, avtosaqlash (optimistik versiya),
faollik, topshirish va natijani kutish (Celery + sandbox), o'qituvchi monitoring paneli (WebSocket).
Vosita bir martalik emas — har katta o'zgarishdan va pilotdan oldin serverda qayta ishlatiladi.

## Variantlar

| Variant | Afzallik | Kamchilik |
| --- | --- | --- |
| A. **Locust** (Python, `uv` dependency group) | Ssenariy Python'da — backend bilan bir til, umumiy konstantalar (`loadtest/scenario.py`) pytest bilan haqiqiy URL va serializer'larga qarshi tekshiriladi; cookie/CSRF `requests` sessiyasida tabiiy; maxsus metrika (`SUBMIT` — navbatdan natijagacha) bir qator; CSV hisobot; MIT | gevent — ko'p bog'liqlik (~20 paket); bitta jarayon ~1 CPU yadrosi (100 foydalanuvchiga yetarli, 1000+ uchun `--processes`); WebSocket ichida yo'q |
| B. k6 (Go binari, JS ssenariy) | Juda tejamkor generator; WebSocket va `thresholds` ichida | Yangi til (JS ssenariy) va alohida binar o'rnatish; API konstantalari backend testlari bilan bo'lishilmaydi; ssenariy eskirganini pytest ushlamaydi |
| C. Python skripti (`asyncio` + `httpx`) | Bog'liqlik deyarli yo'q | Statistika, ramp-up, hisobot, foizliklar — hammasini o'zimiz yozamiz va qo'llaymiz |

## Qaror
**A — Locust.** `backend/pyproject.toml` da alohida `load` dependency group: oddiy `uv sync` (CI, Docker image)
uni o'rnatmaydi, shuning uchun prod va CI bog'liqliklari (va `pip-audit` doirasi) o'zgarmaydi.
WebSocket (NFR-04) uchun Locust'ga plagin qo'shilmaydi: `loadtest/ws_probe.py` mavjud `websockets` bog'liqligi bilan
o'qituvchi soketini ochib, talaba faolligidan plitkagacha kechikishni Locust yuklamasi bilan parallel o'lchaydi.

- `loadtest/scenario.py` — yo'llar, tanalar, foizlik (Locust'siz; pytest tekshiradi).
- `loadtest/locustfile.py` — `StudentUser` (100) va `InstructorUser` (1); oxirida NFR-01 darvozasi (p95 > 500 ms
  yoki xato > 1% — chiqish kodi 1).
- `manage.py seed_loadtest --students 101` — soxta guruh (prod'da ishlamaydi).

## Oqibatlar
- Natijalar `docs/loadtest/<sana>.md` da (CSV — faqat xulosa jadvali; xom fayllar repoga tushmaydi).
- CI'da yuklama sinovi yo'q (bulut runner'lari o'lchov uchun ishonchsiz); serverda qo'lda, pilotdan oldin.
- Yo'llar o'zgarsa `tests/test_nfr_01_loadtest_scenario.py` yiqiladi — ssenariy jim eskirmaydi.

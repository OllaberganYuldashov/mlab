# Email ogohlantirish — muammo haqida talabalardan oldin bilish

> Talab: NFR-17, ADM-03 (#551, audit ARX-03). Kod: `backend/apps/monitoring/alerts.py`, beat — `config/settings/base.py`
> (`check-alerts`), buyruq — `manage.py send_test_alert`. Testlar: `backend/tests/monitoring/test_nfr_17_alerts.py`.

## Muammo
Server xato bersa yoki baholash navbati osilib qolsa, egasi buni faqat talabalar shikoyat qilganda bilardi.
"Tizim holati" sahifasi (ADM-03) bor, lekin uni kimdir ochib qarashi kerak. Ogohlantirish — tizim o'zi xabar beradi.

## Qanday ishlaydi
```text
so'rov ──► ServerErrorCounterMiddleware ── 5xx? ──► Redis: mlab:alerts:5xx:<daqiqa>  (+1, 10 daqiqa yashaydi)

beat (har 60 s) ──► check_alerts ──► 5xx (so'nggi 5 daqiqa)  ≥ ALERT_5XX_THRESHOLD (10)?
                                 ├─► navbat: kutayotganlar ≥ ALERT_QUEUE_DEPTH (30) yoki eng eskisi ≥ 600 s?
                                 ├─► sandbox launcher /healthz?deep=1 javob beryaptimi?
                                 └─► disk bo'sh joyi < ALERT_DISK_FREE_PERCENT (10%)?
                ──► yangi muammolar ──► Redis: mlab:alerts:sent:<tur> (30 daqiqa) ──► BITTA email
```
- **Takrorlanmaslik:** bir tur (masalan `queue`) uchun 30 daqiqada (`ALERT_REPEAT_MINUTES`) bitta email. Muammo
  davom etsa — yarim soatda yana bitta (unutilmasin), lekin har daqiqada emas (spam bo'lmasin).
- **Bir nechta muammo** bir daqiqada — bitta email, ro'yxat bilan.
- **SMTP ishlamasa** — ogohlantirish "yuborildi" deb belgilanmaydi, keyingi daqiqada qayta urinadi; logda
  `alerts.send_failed` (faqat xato turi).
- **Maxfiylik:** email'da faqat raqam va holat. Launcher manzili, parol, talaba ismi — yo'q.
- Middleware Redis ishlamasa ham javobni buzmaydi (hisoblagich jim o'tkazib yuboradi, logga yozadi).

## SMTP sozlash (masalan Gmail)
1. Ogohlantirish yuboradigan alohida Gmail hisobi oching (shaxsiy pochtangiz emas).
2. Google hisobi → Xavfsizlik → **2 bosqichli tekshiruv** yoqing → **Ilova parollari** → "MLab" → 16 belgili parol.
   Asosiy parol ishlatilmaydi; ilova paroli istalgan vaqtda bekor qilinadi.
3. Serverdagi `/opt/mlab/.env` ga (chmod 600):
   ```text
   ALERT_EMAIL_TO=siz@example.uz            # vergul bilan bir nechta manzil mumkin
   EMAIL_HOST=smtp.gmail.com
   EMAIL_PORT=587
   EMAIL_USE_TLS=true
   EMAIL_HOST_USER=mlab.alerts@gmail.com
   EMAIL_HOST_PASSWORD=<ilova paroli>       # chatga, issue'ga, repoga YOZILMAYDI
   ```
   Universitet SMTP serveri bo'lsa — uning manzili va porti; parolsiz relay bo'lsa `EMAIL_HOST_USER`/`PASSWORD` bo'sh.
4. Sinov:
   `docker compose -f deploy/compose.prod.yaml --env-file /opt/mlab/.env run --rm migrate python manage.py send_test_alert`
   "Yuborildi" va pochtada "[MLab] Sinov ogohlantirishi" — tayyor. Xato bo'lsa faqat xato turi chiqadi
   (`SMTPAuthenticationError` — parol, `TimeoutError` — port yoki tarmoq).

`ALERT_EMAIL_TO` yoki `EMAIL_HOST` bo'lmasa prod ishga tushmaydi (fail fast) — ogohlantirishsiz pilot bo'lmasin.

## Email kelganda nima qilish kerak
| Tur | Birinchi qadam |
| --- | --- |
| `5xx` | `docker compose ... logs web --since 15m \| grep '"status": 5'` — `request_id` bo'yicha xatoni toping |
| `queue` | `docker compose ... ps worker` — worker ishlayaptimi? `logs worker --since 15m`; launcher ham tekshiring |
| `sandbox` | `docker compose ... ps sandbox-launcher`, `logs sandbox-launcher`; Docker daemon ishlayaptimi |
| `disk` | `df -h`, `du -sh /opt/mlab/backups /var/lib/docker`; eski zaxiralar, `docker image prune` (ehtiyot bilan) |

## Asosiy tushunchalar
1. **Daqiqalik hisoblagich (sliding window):** har daqiqa alohida kalit; "so'nggi 5 daqiqa" = 5 kalit yig'indisi.
   Eski kalitlar TTL bilan o'zi o'chadi — tozalash vazifasi kerak emas.
2. **Dedup kaliti:** `cache.add` — kalit yo'q bo'lsagina yozadi (atomar), shuning uchun ikki tekshiruv bir vaqtda
   ikki email yubormaydi.
3. **Ogohlantirish charchog'i (alert fatigue):** juda ko'p email — e'tiborsiz qoldiriladi. Chegara va 30 daqiqa shu uchun.
4. **Fail fast:** sozlama bo'lmasa ilova ishga tushmaydi — "jim" ishlamay qolgan ogohlantirishdan yaxshiroq.

## Rasmiy hujjat va yaxshi manbalar
- https://docs.djangoproject.com/en/5.2/topics/email/ — `send_mail`, SMTP sozlamalari
- https://support.google.com/accounts/answer/185833 — Gmail ilova paroli
- https://sre.google/sre-book/monitoring-distributed-systems/ — nimani kuzatish va qachon ogohlantirish

## Kichik mashq
Nega email yuborilmasa dedup kaliti o'chiriladi? (Javob: `test_nfr_17_failed_send_is_retried_next_minute`.)

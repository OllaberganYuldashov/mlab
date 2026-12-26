# SECURITY — L1 · MLab: secret'lar, shaxsiy ma'lumotlar, sandbox

## Qoida

Secret faqat uch joyda: parol menejeri, GitHub Secrets, serverdagi `.env` (chmod 600).
Chat, repo, log, PR, issue, bulut muhiti o'zgaruvchilari va scheduled task promptida — hech qachon.

## Sozlamalar ro'yxati

> Har yangi sozlama shu jadvalga qo'shiladi (qiymatsiz).

| Nomi | Nima uchun | Dev/test qiymati | Prod qiymati qayerda |
| --- | --- | --- | --- |
| SECRET_KEY | Django kriptografiyasi (prod: ≥ 50 belgi, dev/test qiymati rad etiladi) | .env.example (soxta) | Server .env |
| DATABASE_URL | PostgreSQL | .env.example (soxta) | Server .env |
| REDIS_URL | Channels, Celery, kesh. Prod'da compose o'zi yig'adi: `redis://:${REDIS_PASSWORD}@redis:6379/0` (#544) | .env.example | compose.prod.yaml |
| ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS | Domen (prod'da `*` taqiqlangan) | localhost | Server .env |
| DEBUG | Faqat dev (prod'da doim false) | .env.example | — |
| TIME_ZONE | Vaqt zonasi (default Asia/Tashkent) | .env.example | Server .env |
| TRUSTED_PROXY_COUNT | Mijoz IP'sini aniqlash (Caddy ortida 1; prod'da 0 bo'lsa ilova ishga tushmaydi). Haqiqiydan katta — X-Forwarded-For soxtalashtiriladi; ilova porti faqat ichki tarmoqda | .env.example (0) | Server .env (1) |
| AUTH_REGISTER_RATE | Ro'yxatdan o'tish cheklovi (IP bo'yicha, IPv6 — /64; default 60/hour) | .env.example | Server .env |
| AUTH_REGISTER_GLOBAL_RATE | Umumiy ro'yxatdan o'tish chegarasi (default 300/hour) | .env.example | Server .env |
| SECTION_JOIN_PREVIEW_RATE | Havola bo'yicha guruhni ko'rish, IP bo'yicha (default 600/hour) | .env.example | Server .env |
| SECTION_JOIN_RATE | A'zolik so'rovi, talaba bo'yicha (default 30/hour) | .env.example | Server .env |
| LAB_SAVE_RATE | Laboratoriya avtosaqlashi, talaba bo'yicha (default 60/min) | .env.example | Server .env |
| VARIANT_SECRET | Variant tanlash HMAC kaliti (AGR-08); bo'sh bo'lsa SECRET_KEY dan hosil qilinadi. Almashsa yangi talabalar varianti o'zgaradi, berilganlari saqlanadi | Parol menejeri | Server .env |
| MLAB_CONTENT_PUBLIC_ONLY | Yopiq kontentsiz import (ADR-0014): yashirin test, variant va javob yo'q bo'lishi mumkin. Faqat CI va lokal; prod'da yoqilsa ilova ishga tushmaydi. Secret emas | .env.example (false) | — (qo'yilmaydi) |
| SANDBOX_BACKEND | Sandbox chaqiruvi: `launcher` (prod) yoki `fake` (faqat testlar; prod'da taqiq — ilova ishga tushmaydi) | .env.example | Server .env |
| SANDBOX_LAUNCHER_URL | `sandbox-launcher` ichki manzili (faqat ichki tarmoq, tashqariga port yo'q; ADR-0007); prod'da majburiy `http(s)://host:port`, aks holda ilova ishga tushmaydi (#435) | .env.example | Server .env |
| SANDBOX_LAUNCHER_TOKEN | Worker → `sandbox-launcher` `POST /run` umumiy secret'i (`Authorization: Bearer`, `hmac.compare_digest`; #490). Kamida 32 belgi. #544: compose'da faqat `worker` va `sandbox-launcher` muhitida (web, beat, migrate'da yo'q — test); worker (`MLAB_PROCESS=worker`) va launcher tokensiz ishga tushmaydi, boshqa jarayonda berilgan bo'lsa ham kuchliligi tekshiriladi. `/healthz` tokensiz. Launcher alohida `sandbox` tarmog'ida (faqat worker va web) | Parol menejeri | Server .env |
| MLAB_PROCESS | Jarayon roli: `web` (default), `worker`, `beat`, `migrate` (#544). Secret emas; compose `worker` ga o'zi qo'yadi. Noma'lum qiymat — ilova ishga tushmaydi | — | compose.prod.yaml |
| REDIS_PASSWORD | Redis `requirepass` (#544, S-05); `REDIS_URL` ga compose qo'shadi, healthcheck `REDISCLI_AUTH` orqali. Faqat hex (`openssl rand -hex 32`) — URL ichida | .env.example (bo'sh) | Server .env |
| DOCKER_GID | Docker soketi guruhi — faqat `sandbox-launcher` ga beriladi (#203; ADR-0007). Secret emas, lekin soketga kirish = xostda root: boshqa servisga qo'shilmaydi (test) | .env.example | Server .env |
| CELERY_BROKER_URL | Celery broker (bo'sh — REDIS_URL). Parol bo'lsa — secret | .env.example (bo'sh) | Server .env |
| LAB_SUBMIT_RATE | "Topshirish", talaba bo'yicha (default 10/min; bir vaqtda bitta ochiq urinish — baza cheklovi) | .env.example | Server .env |
| LAB_EVENT_RATE | Laboratoriya hodisalari (paste qaydi), talaba bo'yicha (default 120/min) | .env.example | Server .env |
| LAB_ACTIVITY_RATE | Laboratoriyadagi faollik (heartbeat, qadam, xato — MON-06), talaba bo'yicha (default 30/min) | .env.example | Server .env |
| PRESENCE_RATE | Onlayn holat heartbeat'i va sahifa almashishi (MON-09, `POST /api/me/presence`), talaba bo'yicha (default 30/min) | .env.example | Server .env |
| SECTION_CREATE_RATE | Guruh yaratish, o'qituvchi bo'yicha (default 30/hour) | .env.example | Server .env |
| AUTH_LOGIN_RATE | Login so'rovlari IP bo'yicha (default 120/minute); lockout (5 xato → 15 daqiqa, Hemis ID + IP) kodda qat'iy | .env.example | Server .env |
| AUTH_LOGIN_GLOBAL_RATE | Umumiy XATO loginlar chegarasi (default 600/minute) — bloklamaydi, `auth.global_rate_exceeded` ogohlantirishi (#546) | .env.example | Server .env |
| AUTH_LOGIN_HEMIS_ID_RATE | Hemis ID bo'yicha xato loginlar, IP'dan qat'i nazar (default 30/hour; #546) — ko'p IP'dan bitta akkauntni taxminlashga qarshi | .env.example | Server .env |
| AUTH_CHANGE_PASSWORD_RATE | Parol almashtirish urinishlari, foydalanuvchi bo'yicha (default 10/hour) | .env.example | Server .env |
| AUTH_RESET_PASSWORD_RATE | Parol tiklash, tiklovchi bo'yicha (default 60/hour) | .env.example | Server .env |
| AUTH_INSTRUCTOR_CREATE_RATE | O'qituvchi yaratish, yaratuvchi bo'yicha (default 30/hour) | .env.example | Server .env |
| GRADE_CONFIRM_RATE | Yakuniy ballni tasdiqlash/o'zgartirish, o'qituvchi bo'yicha (default 120/hour) | .env.example | Server .env |
| GRADEBOOK_EXPORT_RATE | Baholash jurnali Excel eksporti, o'qituvchi bo'yicha (default 60/hour; GRD-04) | .env.example | Server .env |
| QUIZ_START_RATE, QUIZ_ANSWERS_RATE, QUIZ_SUBMIT_RATE | Mavzu testi boshlash/saqlash/topshirish, talaba bo'yicha (default 30/hour, 60/min, 30/hour) | .env.example | Server .env |
| LECTURE_PROGRESS_RATE | Ma'ruza qadami progressi (CNT-12, `POST /api/course/topics/{code}/lecture/progress`), talaba bo'yicha (default 60/min) | .env.example | Server .env |
| SUBMISSION_ANSWERS_RATE | Tushunish savollariga javob, talaba bo'yicha (default 30/hour) | .env.example | Server .env |
| INSTRUCTOR_LIMIT_RATE | O'qituvchi talaba limitini o'zgartirish, admin bo'yicha (default 60/hour) | .env.example | Server .env |
| SECTION_MESSAGE_RATE, SECTION_ANNOUNCEMENT_RATE, SECTION_CHAT_RATE | O'qituvchi shaxsiy xabar, e'lon va chat yozish (POST) cheklovlari (default 60/min, 60/hour, 60/min) | .env.example | Server .env |
| PROFILE_UPDATE_RATE | Profil va profil rasmini o'zgartirish (PATCH/PUT/DELETE), foydalanuvchi bo'yicha (default 30/hour) | .env.example | Server .env |
| AI_RETENTION_DAYS | AI murojaatlari saqlash muddati (default 183 kun, `created_at` dan; SRS 7, #552) | .env.example | Server .env |
| ACTIVITY_EVENT_RATE, ACTIVITY_RETENTION_DAYS | Sahifa ko'rish hodisalari cheklovi (default 60/min) va faollik jurnali va faol vaqt saqlash muddati (default 365 kun, SRS 7) | .env.example | Server .env |
| CERTIFICATE_DOWNLOAD_RATE | Sertifikat PDF yuklash, talaba bo'yicha (default 30/hour; GRD-05 — PDF yaratish CPU talab qiladi) | .env.example | Server .env |
| CERTIFICATE_VERIFY_RATE | Sertifikatni ochiq tekshirish, IP bo'yicha (default 300/hour; GRD-06 — kalit 192 bit, cheklov yukdan himoya) | .env.example | Server .env |
| DB_POOL_MIN_SIZE, DB_POOL_MAX_SIZE | Jarayon ichidagi PostgreSQL ulanish puli (default 1 va 10; ADR-0010) — secret emas | .env.example | Server .env |
| POSTGRES_PASSWORD, POSTGRES_USER, POSTGRES_DB | Prod PostgreSQL (compose.prod.yaml; parol majburiy, kamida 24 belgi tasodifiy) | .env.example (soxta) | Server .env |
| SITE_ADDRESS | Caddy domeni (masalan `mlab.example.uz`; sinov uchun `:80`) — secret emas | .env.example | Server .env |
| ADMIN_ALLOWED_CIDRS | Caddy: Django `/admin` ga ruxsat etilgan tarmoqlar (bo'sh joy bilan CIDR'lar; default `private_ranges`), boshqalarga 403 (#550) — secret emas | .env.example | Server .env |
| MLAB_PROFILE | Deploy skriptlari profili: bo'sh/`prod` yoki `lan` (`compose.lan.yaml` qo'shiladi, HTTP; #575) — secret emas | deploy/lan.env.example | Server .env |
| MLAB_VERSION | Image tegi (deploy workflow qo'yadi, `good-*` teg) — secret emas | — | Server .env / workflow |
| LOG_LEVEL | Log darajasi (default INFO), secret emas | .env.example | Server .env |
| SECURE_SSL_REDIRECT | Prod: HTTP → HTTPS yo'naltirish (default true) | — | Server .env |
| EMAIL_HOST_PASSWORD | SMTP paroli (masalan Gmail **ilova paroli**, asosiy parol emas) — email ogohlantirish (#551). Xato bo'lsa faqat xato turi loglanadi | bo'sh | Server .env |
| ALERT_EMAIL_TO, EMAIL_HOST, EMAIL_PORT, EMAIL_HOST_USER, EMAIL_USE_TLS, DEFAULT_FROM_EMAIL | Ogohlantirish manzili va SMTP (secret emas; prod'da `ALERT_EMAIL_TO` va `EMAIL_HOST` majburiy — fail fast; NFR-17, #551) | .env.example (bo'sh) | Server .env |
| ALERT_5XX_THRESHOLD, ALERT_QUEUE_DEPTH, ALERT_QUEUE_WAIT_SECONDS, ALERT_DISK_FREE_PERCENT, ALERT_REPEAT_MINUTES | Ogohlantirish chegaralari (default 10 ta 5xx / 5 daqiqa, 30 ta navbat yoki 600 s kutish, disk < 10%, takror 30 daqiqa) | .env.example | Server .env |
| GEMINI_API_KEY | AI tutor (prod compose'da majburiy, #542) | bo'sh (AI_PROVIDER=fake) | Server .env |
| AI_LEAK_THRESHOLD | AI-11 (#724): ustoz javobi namunaviy yechimning shu ulushini (0 dan katta, 1 gacha) ochsa, talabaga ko'rsatilmaydi. Secret emas; bo'sh — koddagi default. Prod'da o'zgartirish uchun `compose.prod.yaml` ga ham qo'shiladi | .env.example (bo'sh) | Server .env |
| AI_PROVIDER, GEMINI_MODEL, AI_DAILY_LIMIT_PER_STUDENT, AI_DAILY_LIMIT_TOTAL, AI_TUTOR_RATE | AI sozlamalari (prod: `gemini`, `fake` taqiqlangan; `compose.prod.yaml` `x-backend-env` orqali web/worker/beat/migrate'ga uzatiladi, launcher'ga emas) | .env.example | Server .env |
| SANDBOX_WARM_CONTAINERS | Oldindan isitilgan sandbox konteynerlari soni: 0..2, default 1, 0 — o'chiq (#727). Boshqa qiymatda launcher ishga tushmaydi | .env.example | Server .env |
| SANDBOX_* | Sandbox cheklovlari | .env.example | Server .env |
| PUBLIC_BASE_URL | Sertifikat QR havolasi | localhost | Server .env |
| DEPLOY_HOST, DEPLOY_USER, DEPLOY_SSH_KEY, DEPLOY_KNOWN_HOSTS | Deploy (faqat SSH usuli tanlansa; self-hosted runner usulida kerak emas) | — | GitHub Secrets |
| BACKUP_AGE_RECIPIENT | Zaxira shifrlash uchun `age` **ochiq** kaliti (`age1...`, vergul bilan bir nechta; secret emas). Yo'q bo'lsa `backup.sh`/`deploy.sh` to'xtaydi. Yopiq kalit (`AGE-SECRET-KEY-...`) serverda saqlanmaydi — parol menejeri va USB'da, tiklashda `--identity` (ADR-0011, #549) | .env.example (soxta) | Server .env |
| MLAB_ENV_FILE, MLAB_BACKUP_DIR, MLAB_BACKUP_KEEP_DAYS, MLAB_REPO_DIR | Deploy/zaxira skriptlari yo'llari (secret emas; default `/opt/mlab/...`, 14 kun) | — | Server muhiti / GitHub variables |

## Yopiq kontent (ADR-0014, AGR-05)

- Yashirin testlar, yechimlar, ustoz eslatmalari (`tutor.yaml`), variantlar va mavzu testlari javoblari — `MLab-content-private` (private repo). `content/` ustiga
  `scripts/content-private.sh` bilan qo'yiladi. Ularning matni public PR, issue, izoh va logga yozilmaydi.
- Public Actions loglari hammaga ochiq: yopiq kontent bilan ishlaydigan tekshiruv faqat yopiq repo CI'sida. Public `mlab` ga yopiq
  repo tokeni yoki kaliti berilmaydi.
- `scripts/check-public-content.sh` yopiq fayl git'da kuzatilsa xato beradi (`ci` ga PR-2 da ulanadi).
- 2026-12-22 gacha public bo'lgan yopiq fayllar tarixda qoladi — oshkor bo'lgan deb hisoblanadi va yangilanadi.

## Secret oqib ketsa

1. Darhol yangi qiymat yaratiladi va eskisi bekor qilinadi (rotate).
2. Yangi qiymat parol menejeri, GitHub Secrets va server `.env`ga yoziladi.
3. Hodisa `docs/incidents/` va LESSONS.md'ga yoziladi.

## Shaxsiy ma'lumotlar (SRS 7-bo'lim)

- FIO, Hemis ID, IP, qurilma — shaxsiy ma'lumot. Faqat universitet serverida (O'zbekiston).
- Testda faqat factory/Faker. Haqiqiy ro'yxatlar, baholar va loglar repoga, bulut sessiyasiga va promptga tushmaydi.
- Ma'lum xavf: ro'yxatdan o'tishda "bu Hemis ID band" xabari Hemis ID mavjudligini oshkor qiladi (foydalanuvchiga aniq xabar kerak); `AUTH_REGISTER_RATE` IP bo'yicha cheklaydi, login esa umumiy javob beradi. R3 da faollashtirish kodi (#41) bilan kamayadi.
- Qo'shilish tokeni URL yo'lida keladi: so'rov logida yo'l niqoblanadi (`/api/join/[REDACTED]`), bazada faqat xeshi.
- Loglarda Hemis ID va IP maskalanadi; parol, token, cookie hech qachon loglanmaydi.
  Bu `backend/config/observability.py` dagi `JsonFormatter` da majburiy (har log qatori undan o'tadi),
  testlar: `backend/tests/test_nfr_17_observability.py`.
- Gemini'ga faqat savol, kod va mavzu konteksti; FIO va Hemis ID yuborilmaydi (AI-04). Kontekst (AI-10, `apps/tutor/context.py`):
  talaba ochgan topshiriq sharti, joriy qadam, xato va vaqt, ochilgan maslahatlar, oxirgi tekshiruv natijasi, oxirgi 3
  savol-javob (qayta tozalanadi) va o'qituvchi eslatmasi. Ochilmagan topshiriq sharti yuborilmaydi.
- O'qituvchi eslatmasi (`grading.AssignmentStep.tutor`) — faqat AI provayderiga: API, admin, log va `TutorRequest` da yo'q; model uni
  aynan takrorlasa javob to'siladi. Prompt injection (AI-10): talaba matni tasodifiy `nonce` li teg ichida, tizim xabarida emas;
  model baribir aldansa — JSON shakli, daraja, kod qatorlari va yechim tekshiruvi (`guard.py`). Qoldiq xavf: eslatmani o'z so'zlari
  bilan qayta aytish aniqlanmaydi; `errors_on_step` ni brauzer yuboradi, talaba yuqori darajani tezroq ochishi mumkin.
- Namunaviy yechimlar bazada `grading.SolutionFile` da (yashirin testlar kabi faqat serverda): API, admin, log va AI so'roviga
  chiqmaydi. Yagona o'quvchi — ustoz javobini tekshirish (`apps/tutor/guard.py`, AI-11). Qoldiq xavf: yechimni oddiy so'zlar bilan
  tasvirlash yoki butunlay boshqa algoritm aniqlanmaydi; `leak_score` o'qituvchi jurnalida ko'rinadi.
  Talaba o'zi yozgan FIO qismlari, Hemis ID va email yuborishdan oldin almashtiriladi (`apps/tutor/privacy.py`);
  kalit faqat `x-goog-api-key` sarlavhasida (URL va loglarda yo'q).
  #495: guruh o'qituvchisi va a'zolari ismlari ham — lotin va kirill yozuvida, o'zbek qo'shimchalari bilan
  ("Bekzodga", "Бекзоднинг"); AI panelida "shaxsiy ma'lumot yozmang" eslatmasi.
  **Qoldiq xavf (qabul qilingan, best-effort):** erkin matndagi boshqa odamlar (boshqa guruh, laqab, kamdan-kam
  transliteratsiya) ismi tozalanmaydi; Python builtin'iga teng ism qismi (`len`, `range`) kodni buzmaslik uchun
  olinmaydi. Xom (tozalanmagan) savol `TutorRequest` da saqlanadi va faqat o'z guruhi o'qituvchisiga ko'rinadi
  (AI-06, mo'ljallangan); saqlash muddati — pastdagi 6 oy qoidasi.
- Saqlash muddatlari: faollik jurnali 12 oy, AI murojaatlari 6 oy — Celery vazifalari har kuni tozalaydi:
  `purge_old_tutor_requests` `AI_RETENTION_DAYS` (183 kun, `created_at` dan) dan eski `TutorRequest` ni
  1000 talik partiyalarda o'chiradi (#552).
- Faollik jurnali (RPT-03, #312): sessiya (qurilma, brauzer, OS, IP, onlayn vaqt), kirish/chiqish va ko'rilgan sahifa.
  Sessiya kaliti saqlanmaydi (faqat SHA-256 xeshi); sahifa yo'lidan so'rov satri tashlanadi, `/join/` tokeni va uzun
  token-segmentlar niqoblanadi. Ko'radi: talabaning o'zi (`/api/me/activity`), guruh o'qituvchisi va admin.
  `purge_old_activity` har kuni `ACTIVITY_RETENTION_DAYS` dan eskisini o'chiradi.
- Faol vaqt (MON-11, #726): `ActiveTime` — kun x mavzu x faoliyat turi bo'yicha faqat jami soniya (bosilgan tugma yoki harakat
  tafsiloti yo'q). Saqlash muddati va tozalash — faollik jurnali bilan bir xil (12 oy). Talaba "Mening ma'lumotlarim" da ko'radi.
  Sonni brauzer bayrog'i belgilaydi, soxtalashtirish mumkin — ballga ta'sir qilmaydi. Yig'ish interfeys (#732) chiqquncha
  boshlanmaydi; undan oldin rozilik matni kelishiladi (egasiga savol).
- Parolni hech kim ko'rmaydi: faqat bir martalik vaqtinchalik parol va majburiy almashtirish (AUTH-04).
- Profil (AUTH-09, #365): rasm, bio, email, telefon — ixtiyoriy, foydalanuvchi istalgan vaqtda tozalaydi.
  To'liq profilni faqat o'zi, admin va talabani o'qitadigan o'qituvchi ko'radi; kursdoshlar — faqat ism va rasm
  (chatda). Rasm qayta kodlanadi (EXIF/GPS o'chadi, ≤ 512 px), URL tasodifiy token (har yangi rasmda yangisi) va
  baribir ruxsat bilan tekshiriladi. Audit'ga email/telefon qiymati emas, faqat maydon nomi yoziladi.
  Profil AI tutor kontekstiga qo'shilmaydi (`apps/accounts/profiles.py`). Saqlash — akkaunt bilan birga.

## Login cheklovlari (AUTH-02, #546)

| Qatlam | Kalit | Oshsa | Qoldiq xavf |
| --- | --- | --- | --- |
| Lockout | Hemis ID + IP, 5 xato | 15 daqiqa 429 (`code: lockout`) | — |
| IP chegarasi (`AUTH_LOGIN_RATE`) | IP (IPv6 — /64) | 429 (`code: ip`), parol tekshirilmaydi | Botnet ko'p IP bilan aylanib o'tadi |
| Hemis ID chegarasi (`AUTH_LOGIN_HEMIS_ID_RATE`) | Hemis ID, IP'dan qat'i nazar | 429 (`code: hemis_id`) ≤ 1 soat | **Akkaunt egasini bloklash:** Hemis ID ma'lum bo'lsa, 2+ IP'dan 30 xato egasini ham (to'g'ri parol bilan) 1 soatgacha kiritmaydi. Qabul qilingan murosa (#546): akkauntni taxminlashdan himoya ustun. Staff akkauntlari bloklansa — `auth` loglarida `hemis_id` 429 ko'rinadi. |
| Umumiy (`AUTH_LOGIN_GLOBAL_RATE`) | Butun platforma, faqat xatolar | Bloklamaydi — `auth.global_rate_exceeded` ogohlantirishi | Argon2 yuklamasini faqat IP chegarasi cheklaydi; ogohlantirish kelsa — `AUTH_LOGIN_RATE`ni pasaytirish |

Hisoblagichlar Redis'da Lua skripti bilan atomik (TTL'siz yoki manfiy qiymat qolmaydi); kalitlar SHA-256 xeshi.

## Nazorat oynasida bitta sessiya (AUTH-10, #574)

- Talabaning tasdiqlangan guruhida `proctored` kirish oynasi **ochiq** bo'lsa, har yangi kirish `User.session_epoch`ni
  oshiradi: sessiya xeshi (`get_session_auth_hash`) o'zgaradi, boshqa barcha sessiyalar keyingi HTTP so'rovida
  403 `{"code": "not_authenticated"}`, WebSocket qayta ulanishida 4403 oladi; ochiq soketlar darhol `force.close`.
  Audit: `session_replaced_proctored` (guruh, mavzu, maskalangan IP; sessiya kaliti yozilmaydi).
- `session_epoch = 0` da xesh Django'nikiga teng — deploy mavjud sessiyalarni bekor qilmaydi.
- Qoldiq xavf (tanlov #574): oyna ochilishidan **oldin** ikki joyda kirgan talabaning ikkala sessiyasi oyna paytidagi
  keyingi kirishigacha amal qiladi. Nazorat ishi boshida talabalar qayta kirsa (yoki o'qituvchi kompyuterlarda
  kirishni so'rasa) — faqat oxirgisi qoladi. O'qituvchi va admin cheklanmaydi.

## Sandbox tahdidlar modeli (SRS 8-bo'lim)

| Tahdid | Himoya |
| --- | --- |
| Server yoki boshqa foydalanuvchilarga hujum | Kod faqat brauzerda yoki sandbox'da; konteyner `--network none`, `--read-only`, root'siz, Docker soketisiz |
| Cheksiz sikl, xotira, fork-bomba | 60 s, 512 MB, 1 CPU, `--pids-limit`, bir vaqtda 2 ta |
| Yashirin testlarni o'g'irlash | Yashirin testlar faqat serverda; natijada faqat ball va qisqa xabar |
| Brauzer natijasini soxtalashtirish | Rasmiy ball faqat server tekshiruvidan |
| Natija orqali XSS | Chiqishlar izolyatsiyalangan iframe va qat'iy CSP ichida |

Sandbox bilan bog'liq har PR `security-reviewer` agenti bilan tekshiriladi.

## Har PR uchun minimal tekshiruv

- Yangi endpoint: autentifikatsiya, rol va obyekt darajasidagi ruxsat (begona foydalanuvchi testi).
- Kiritilgan ma'lumot serializer'da tekshiriladi; mass assignment yo'q (`fields` aniq ro'yxat).
- Xom SQL yo'q yoki parametrlangan.
- Fayl yuklash: hajm va tur cheklangan.
- gitleaks, pip-audit, npm audit yashil.

## Vaqtincha qabul qilingan zaifliklar

> Har istisno `ci.yml` da aniq bitta CVE uchun, egasining qarori bilan. Tuzatilgan versiya chiqqach olib tashlanadi.

| CVE | Paket | Nega qabul qilindi | Qachon olib tashlanadi |
| --- | --- | --- | --- |
| CVE-2026-137940 (GHSA-rr9w-vmjp-9cg9) | pillow 13.0.0 | `ImageMath` da butun son bo'linishi jarayonni to'xtatadi (DoS). Backend `ImageMath` ni chaqirmaydi. Sandbox'da talaba kodi faqat o'z urinishini to'xtata oladi. 2026-12-22 da tuzatilgan versiya yo'q | Tuzatilgan Pillow chiqqach: versiya ko'tariladi, `--ignore-vuln` va shu qator o'chiriladi |

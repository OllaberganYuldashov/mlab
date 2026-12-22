# docs/learn — egasi uchun darslar

Loyihaga har yangi texnologiya kirganda Claude shu papkaga alohida dars yozadi: `<texnologiya>.md`.
Har run oxirida `JOURNAL.md`ga qisqa yozuv qo'shiladi.

## Dars shabloni

```markdown
# <Texnologiya nomi>

## Bu nima (2–3 gap, oddiy tilda)
## Nega aynan u tanlandi (va muqobillari)
## Bizning loyihada qayerda ishlatilgan (fayl havolalari)
## Asosiy tushunchalar (3–7 ta)
## Rasmiy hujjat va yaxshi manbalar
## Kichik mashq (o'zingiz bajarib ko'rish uchun)
```

## L1 · MLab uchun rejalashtirilgan darslar

| Dars | Qachon | Nima uchun kerak |
| --- | --- | --- |
| `django.md` ✅, `drf.md` ✅ | R0 | Backend va API asosi |
| `custom-user-argon2.md` | R0 | Foydalanuvchi modeli, DB cheklovlari, parol xeshi |
| `content-format.md` | R0 | Kontent kod sifatida: Markdown + YAML, import |
| `openapi.md` | R0 | API shartnomasi: OpenAPI va drf-spectacular |
| `sessions-csrf.md` | R0 | Kirish: sessiya cookie, CSRF, lockout |
| `roles-permissions.md` | R0 | Rollar, DRF ruxsatlari, Django Admin'ga kirish |
| `react-typescript.md` ✅ | R0 | Talaba va o'qituvchi interfeysi |
| `css-design-tokens.md` ✅ | R1 (UI) | Dizayn tizimi: CSS tokenlari, WCAG AA kontrast, umumiy komponentlar |
| `docker.md` ✅, `caddy.md` ✅, `server.md` (R0-16) | R0 | Universitet serverida ishga tushirish, zaxira |
| `celery-channels.md` ✅ | R0–I1 | Fon vazifalari va real vaqt (WebSocket) |
| `connection-pooling.md` ✅ | I6 | PostgreSQL ulanish puli: nega ASGI'da ulanishlar oqardi, byudjet (ADR-0010) |
| `locust.md` ✅ | I5 | Yuklama sinovi: virtual talabalar, p95, ramp-up, NFR-04 zondi (ADR-0012) |
| `backup-encryption.md` ✅ | I6 | Zaxirani `age` bilan shifrlash: ochiq/yopiq kalit, tiklash, oylik sinov (ADR-0011) |
| `alerting.md` ✅ | I6 | Email ogohlantirish: 5xx hisoblagichi, beat tekshiruvi, SMTP (ilova paroli), `send_test_alert` (#551) |
| `sections.md` ✅ | I1 | Guruhlar, a'zolik invariantlari, oynalar va vaqt, real vaqt |
| `sandbox.md` ✅ | I3 | Talaba kodi serverda xavfsiz tekshirilishi (konteyner, navbat, launcher) |
| `pyodide.md` ✅ | I2 | Python brauzerda qanday ishlaydi |
| `lan-pilot.md` ✅ | I6 | **LAN pilot: o'z kompyuteringiz server** — HTTP profili, soat (NTP), firewall, smoke test (#575) |
| `local-run.md` ✅ | I3 | **Loyihani o'z kompyuteringizda (Windows) bitta buyruq bilan ishlatish** |
| `sandbox.md` | I3 | Begona kodni xavfsiz bajarish |
| `autograder.md` | I3 | Ko'rinadigan va yashirin testlar |
| `stlite.md` (qoralama) | I4 | Streamlit ilovasi brauzerda (A15) |
| `gemini-tutor.md` | I4 | AI tutor, promptlar, limitlar, maxfiylik |
| `testing-playwright.md` | I1 | E2E testlar |

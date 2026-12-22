# LAN pilot: o'z kompyuteringizni lokal tarmoqda server qilish (ADM-05, #575)

> Kimga: egasi — pilotni universitet serverisiz, auditoriyadagi lokal tarmoqda o'tkazish uchun.
> Natija: talabalar brauzerda `http://192.168.1.10` (sizning IP) ni ochadi va MLab bilan ishlaydi.

## Nima o'zgaradi va nima o'zgarmaydi

LAN'da domen va HTTPS sertifikati yo'q. Shuning uchun alohida profil bor:

| Qism | Prod (server) | LAN pilot |
| --- | --- | --- |
| Compose | `deploy/compose.prod.yaml` | shu fayl **+** `deploy/compose.lan.yaml` (override) |
| Django sozlamasi | `config.settings.prod` | `config.settings.lan` (prod'dan meros) |
| Manzil | `https://domen` (443) | `http://<LAN IP>` (faqat 80-port) |
| SSL yo'naltirish, `Secure` cookie, HSTS | yoqilgan | **o'chiq** (HTTP'da cookie aks holda ishlamaydi) |
| read_only, cap_drop, ichki tarmoqlar, sandbox, mem_limit | bor | **bir xil** (override ularga tegmaydi — test tekshiradi) |
| Fail-fast (kuchli SECRET_KEY, ALLOWED_HOSTS, sandbox tokeni, AI, email) | bor | **bir xil** |

Nega faqat shu uchtasi? HTTP orqali `Secure` cookie brauzerga umuman qaytarilmaydi — login ishlamaydi; SSL
yo'naltirish esa yo'q HTTPS'ga yuboradi. Qolgan himoya HTTPS'ga bog'liq emas, shuning uchun o'zgarmaydi.

`check --deploy --settings=config.settings.lan` aynan 4 ta **kutilgan** ogohlantirish beradi: `security.W004` (HSTS),
`W008` (SSL yo'naltirish), `W012` (session cookie), `W016` (CSRF cookie). Boshqa ogohlantirish chiqsa — nimadir buzilgan
(test `backend/tests/test_adm_05_575_lan_pilot.py` shuni tekshiradi).

**Xavf:** HTTP'da parol tarmoqda shifrlanmay boradi. Shuning uchun faqat **yopiq** tarmoq (auditoriya switch'i yoki
alohida Wi-Fi, parolli), internetga port ochilmaydi, pilotdan keyin talabalar parolni almashtiradi.

## 1. Docker Desktop + WSL2 o'rnatish (Windows)

1. PowerShell (administrator): `wsl --install` → kompyuterni qayta yoqing (WSL2 va Ubuntu o'rnatiladi).
2. Docker Desktop'ni o'rnating, Settings → General → "Use the WSL 2 based engine" yoqilgan bo'lsin;
   Settings → Resources → WSL integration → Ubuntu ni yoqing.
3. Ubuntu terminalida: `docker compose version` — versiya chiqsa tayyor.
4. Repo WSL ichida bo'lsin (tezroq): `git clone ... ~/mlab` (`/mnt/c/...` ham ishlaydi, lekin sekin).

## 2. Kompyuter soati (majburiy)

Kirish oynalari (ACC-*), test taymeri va muddatlar **server soatiga** tayanadi. Soat 5 daqiqa orqada bo'lsa, oyna
talabalar uchun 5 daqiqa kech ochiladi; test taymeri esa erta tugaydi.

- PowerShell (administrator): `w32tm /resync` (internet bo'lsa). Tekshirish: `w32tm /query /status`.
- Internet yo'q bo'lsa — soatni telefon bo'yicha qo'lda to'g'rilang (Settings → Time & language).
- WSL soati Windows'dan orqada qolishi mumkin (uyqudan keyin): `wsl --shutdown` va qayta ishga tushirish.
- Tekshiruv: super admin → **Tizim holati** → "Server soati" kartochkasi. Farq **1 daqiqadan** oshsa — sariq va
  `w32tm /resync` maslahati. Yoki `curl http://127.0.0.1/readyz` — javobda `server_time` (UTC).

## 3. Tarmoq: kabel/switch va firewall

- Eng ishonchlisi: server kompyuter va talabalar bitta switch'da (kabel) yoki alohida parolli Wi-Fi routerda.
- Server IP'si o'zgarmasin: routerda DHCP reservation yoki Windows'da statik IP (`ipconfig` → IPv4 Address).
- **Windows firewall**: faqat 80-port va faqat lokal tarmoq uchun (PowerShell, administrator):
  `New-NetFirewallRule -DisplayName "MLab HTTP (LAN)" -Direction Inbound -Protocol TCP -LocalPort 80 -RemoteAddress LocalSubnet -Action Allow`.
  Tarmoq profili "Private" bo'lsin. 443, 5432, 6379 ochilmaydi (compose ularni tashqariga chiqarmaydi ham).

## 4. `.env` (secret'lar faqat sizning kompyuteringizda)

```bash
sudo mkdir -p /opt/mlab && sudo cp deploy/lan.env.example /opt/mlab/.env && sudo chmod 600 /opt/mlab/.env
```

Namuna — `deploy/lan.env.example` (faqat soxta qiymatlar). Har `change-me` ni almashtiring:
`SECRET_KEY` (`python3 -c 'import secrets; print(secrets.token_urlsafe(48))'`), `POSTGRES_PASSWORD`,
`REDIS_PASSWORD` (`openssl rand -hex 32`), `SANDBOX_LAUNCHER_TOKEN` (32+ belgi), `DOCKER_GID`
(`stat -c %g /var/run/docker.sock`). `ALLOWED_HOSTS` va `CSRF_TRUSTED_ORIGINS` — sizning LAN IP (`http://` bilan).
`MLAB_PROFILE=lan` — `deploy.sh`, `smoke.sh` va `backup.sh` shu bo'yicha `compose.lan.yaml` ni o'zi qo'shadi.

## 5. Ishga tushirish va smoke test

```bash
docker compose -f deploy/compose.prod.yaml -f deploy/compose.lan.yaml --env-file /opt/mlab/.env up -d --build
MLAB_ENV_FILE=/opt/mlab/.env bash deploy/smoke.sh
```

`smoke.sh` tekshiradi: `/healthz`, `/readyz` (DB va Redis), `/login` (frontend), Celery worker va sandbox-launcher.
Qo'lda: `curl -fsS http://127.0.0.1/readyz` va boshqa kompyuterdan brauzerda `http://192.168.1.10/login`.
Prod'dagi kabi: `docker compose ... down` ga volume bayrog'ini **qo'shmang** — baza o'chadi.

## 6. Pyodide'ni oldindan yuklash

Pyodide (~30 MB) har brauzerda birinchi ochilganda serverdan yuklanadi, keyin keshda qoladi. Darsdan oldin har
kompyuterda bir marta istalgan laboratoriyani ochib "Ishga tushirish" ni bosing — 30 ta kompyuter bir vaqtda
yuklasa, Wi-Fi sekinlashadi. Kabel tarmog'ida bu muammo kichik.

## 7. AI va internet

Ustoz-AI (Gemini) internet talab qiladi. Internet bo'lmasa: guruh sozlamasida AI ni o'chiring (**SET-02**) — talabalar
xato emas, "o'chirilgan" holatini ko'radi. `GEMINI_API_KEY` baribir `.env` da bo'lishi kerak (prod tekshiruvi).
Email ogohlantirish (`ALERT_EMAIL_TO`) ham internetsiz yetib bormaydi — Tizim holati sahifasini qo'lda kuzating.

## 8. Zaxira

Har dars kunidan keyin: `MLAB_ENV_FILE=/opt/mlab/.env bash deploy/backup.sh backup` (shifrlangan, `age`;
`docs/learn/backup-encryption.md`). Zaxirani boshqa diskka (USB) ham nusxalang — kompyuter bitta.

## 9. Pilotdan keyin

1. Oxirgi zaxira → USB va universitet serveriga ko'chirish uchun saqlang (`backup.sh restore` bilan tiklanadi).
2. Talabalarga parolni almashtirishni ayting (HTTP'da ishlatilgan).
3. Firewall qoidasini o'chiring: `Remove-NetFirewallRule -DisplayName "MLab HTTP (LAN)"`.
4. Server tayyor bo'lgach — `docs/learn/server.md` (HTTPS, domen, `MLAB_PROFILE` siz).

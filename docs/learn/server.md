# Server: birinchi deploy, zaxira va tiklash

> Bu yo'riqnoma server tayyor bo'lganda ishlatiladi (R0-16). Hozircha serversiz tayyorlangan; haqiqiy sinov server kelgach.

## Bu nima (2–3 gap, oddiy tilda)
Platforma bitta serverda Docker konteynerlarida ishlaydi: `caddy` (eshik, HTTPS), `web` (Django), `db` (PostgreSQL), `redis`.
Yangi versiya "deploy" qilinganda server tanlangan `good-*` tegdagi kodni oladi, konteynerlarni yangilaydi va
tekshiradi (smoke test). Har kuni bazaning zaxirasi olinadi.

## Nega aynan shunday (va muqobillari)
ADR-0004: konteynerlar (bir xil muhit), deploy mantig'i `deploy/deploy.sh` da (workflow faqat chaqiradi), shuning uchun
SSH yoki self-hosted runner usuli tanlansa ham mantiq o'zgarmaydi. Muqobil — qo'lda `git pull` (takrorlanmaydi).

## Bizning loyihada qayerda
- `deploy/compose.prod.yaml`, `deploy/Caddyfile`, `backend/Dockerfile`, `frontend/Dockerfile` (R0-15)
- `deploy/deploy.sh <teg>`, `deploy/smoke.sh`, `deploy/backup.sh`, `.github/workflows/deploy.yml` (R0-16)

## Birinchi deploy (egasi uchun, taxminan 1–2 soat)
1. **Serverga Docker o'rnating** (Docker Engine + Compose plagini) va foydalanuvchini `docker` guruhiga qo'shing.
   Zaxira shifrlash uchun `age` ham: `sudo apt install age` (ADR-0011).
2. **Repo nusxasi:** `sudo mkdir -p /opt/mlab && sudo chown $USER /opt/mlab && git clone <repo-url> /opt/mlab/app`.
3. **Sozlamalar fayli** `/opt/mlab/.env` (secret'lar faqat shu yerda; repoga hech qachon):
   ```text
   SECRET_KEY=<uzun tasodifiy qator: python3 -c "import secrets;print(secrets.token_urlsafe(50))">
   ALLOWED_HOSTS=mlab.sizning-domen.uz
   CSRF_TRUSTED_ORIGINS=https://mlab.sizning-domen.uz
   SITE_ADDRESS=mlab.sizning-domen.uz
   POSTGRES_PASSWORD=<kamida 24 belgi tasodifiy>
   TRUSTED_PROXY_COUNT=1
   SANDBOX_LAUNCHER_TOKEN=<python3 -c "import secrets;print(secrets.token_urlsafe(32))">
   REDIS_PASSWORD=<openssl rand -hex 32>
   DOCKER_GID=<stat -c %g /var/run/docker.sock>
   AI_PROVIDER=gemini
   GEMINI_API_KEY=<Google AI Studio kaliti>
   ```
   `AI_PROVIDER`/`GEMINI_API_KEY` yoki boshqa majburiy qiymat bo'lmasa, `docker compose` hech narsani boshlamaydi va
   qaysi o'zgaruvchi yetishmasligini aytadi (#542). Tekshirish: `docker compose -f deploy/compose.prod.yaml --env-file /opt/mlab/.env config >/dev/null`.
   Keyin `chmod 600 /opt/mlab/.env`. (Domen tayyor bo'lmasa sinov uchun `SITE_ADDRESS=:80` va `SECURE_SSL_REDIRECT=false`.)
4. **Domen:** DNS'da `A` yozuvi serverning IP'siga; 80 va 443 portlar tashqaridan ochiq (Caddy sertifikatni o'zi oladi).
5. **Deploy:** repo ildizida `deploy/deploy.sh good-<oxirgi teg>` (teglar GitHub'dagi "Tags" bo'limida). Skript: tegni oladi,
   konteynerlarni yig'adi va ishga tushiradi, migratsiya qiladi, smoke test o'tkazadi.
6. **Birinchi super admin:** `docker compose -f deploy/compose.prod.yaml --env-file /opt/mlab/.env run --rm migrate python manage.py createsuperuser`
   (Hemis ID — 12 raqam; parolni parol menejeriga saqlang).
7. Brauzerda `https://<domen>/` va `https://<domen>/healthz` ni tekshiring.

## Keyingi deploy'lar
- **Workflow orqali:** GitHub → Actions → "deploy" → Run workflow → teg. (Serverda self-hosted runner kerak: yorlig'i
  `mlab-prod`; GitHub'da "production" environment'iga o'zingizni tasdiqlovchi qilib qo'ying.)
- **Qo'lda:** serverda `deploy/deploy.sh <teg>`. **Orqaga qaytish** ham shu: oldingi `good-*` tegni bering.
- Skript har deploy'dan oldin bazaning zaxirasini oladi; smoke test yiqilsa deploy "qizil" hisoblanadi va oldingi tegni ko'rsatadi.

## Zaxira (ADM-04; RPO ≤ 24 soat)
- `deploy/backup.sh backup` — `/opt/mlab/backups/db-<sana>.dump.age` (**age bilan shifrlangan**, ADR-0011), 14 kundan eskilari
  o'chadi (`MLAB_BACKUP_KEEP_DAYS`). Oldindan: serverda `sudo apt install age` va `.env` da `BACKUP_AGE_RECIPIENT=age1...`
  (faqat ochiq kalit; kalit yaratish va saqlash — `docs/learn/backup-encryption.md`). Yo'q bo'lsa zaxira ham, deploy ham to'xtaydi.
- **Kunlik avtomatik:** serverda `crontab -e` ga: `30 2 * * * /opt/mlab/app/deploy/backup.sh backup >> /opt/mlab/backup.log 2>&1`
  (02:30, server vaqti Asia/Tashkent bo'lsin: `timedatectl set-timezone Asia/Tashkent`).
- **Muhim:** zaxira shu serverning o'zida turadi — server disk'i buzilsa u ham yo'qoladi. Haftada bir zaxirani boshqa joyga
  (universitetning boshqa kompyuteri yoki tashqi disk) nusxalang: `scp` yoki `rsync`. Bu ochiq qaror: qayerga (SRS 12).
  Fayllar shifrlangan — tashqi diskda ham xavfsiz; **yopiq kalit** esa serverda emas, parol menejeri va USB'da (kamida 2 joyda).

## Tiklash (RTO ≤ 4 soat)
1. Zaxirani tanlang: `deploy/backup.sh list`.
2. `deploy/backup.sh restore /opt/mlab/backups/db-<sana>.dump.age --identity /media/usb/mlab-backup.key --yes` — avval
   fayl yopiq kalit bilan tekshiriladi (noto'g'ri kalitda hech narsa o'zgarmaydi), joriy holatning zaxirasi olinadi, `caddy`, `web`,
   `worker` va `beat` to'xtatiladi (#548 — tiklash paytida bazaga hech kim yozmaydi), baza tiklanadi, servislar qayta ishga tushadi va smoke test o'tadi.
3. Butunlay yangi serverda: 1–5 qadamlar (Docker, repo, `.env`), keyin `deploy.sh`, so'ng 2-qadam.
4. **Oyda bir marta tiklash sinovi** (ADM-04): zaxirani **alohida sinov muhitida** yopiq kalit bilan tiklab, `/readyz` va
   bir nechta jadvalni tekshiring (`docs/learn/backup-encryption.md`, "Oylik tiklash sinovi") — bu kalitni ham sinaydi.
   Sinovsiz zaxira — zaxira emas.

## Xotira va loglar (#548, NFR-18, ARX-04/05/13)
- `mem_limit` (yuqori chegara): db 896 + web 768 + redis 256 + caddy 128 + worker 256 + beat 128 + sandbox-launcher 64
  + sandbox konteynerlari 2 × 512 = **3 520 MB (3,44 GB)**. 4 GB serverda OS va Docker uchun ≥ 500 MB qoladi (NFR-18).
  Iliq sandbox konteyneri (#727, `SANDBOX_WARM_CONTAINERS`) ham shu 2 tasining ichida: ishlayotgan + iliq ≤ 2.
  `migrate` (512 MB) va `sandbox-image` (64 MB) darhol tugaydi — hisobga kirmaydi. Test: `test_adm_04_548_memory_limits_leave_500mb_for_os`.
- Loglar: har servisda `x-logging` (`json-file`, `max-size: 20m`, `max-file: 5`) — servis boshiga ≤ 100 MB,
  jami ≤ ~1 GB (oldin cheksiz, semestrda ~10 GB). Ko'rish: `docker compose -f deploy/compose.prod.yaml logs --tail 200 web`.

## Tarmoqlar va xost himoyasi (#544, S-05)
Compose beshta tarmoq yaratadi. `internal: true` tarmoqdan tashqariga (internet, universitet tarmog'i) chiqib bo'lmaydi:

| Tarmoq | Kimlar | Tashqariga chiqish |
| --- | --- | --- |
| `data` (internal) | db, redis, web, worker, beat, migrate | yo'q |
| `edge` (internal) | caddy ↔ web | yo'q |
| `sandbox` (internal) | worker, web ↔ sandbox-launcher | yo'q |
| `egress` (ko'prik `mlab-egress`) | faqat web — Gemini API | bor |
| `public` (ko'prik `mlab-public`) | faqat caddy — 80/443 portlari va sertifikat (ACME) | bor |

Natija: db va redis'ga faqat ilova yetadi (Redis bundan tashqari parol bilan — `REDIS_PASSWORD`); worker talaba kodini
baholaydi, lekin internetga chiqa olmaydi; `SANDBOX_LAUNCHER_TOKEN` faqat worker va launcher'da.

**Xostni qo'shimcha yopish (ixtiyoriy, lekin tavsiya; root bilan).** Docker `internal` bo'lmagan tarmoqdagi konteynerga
xostning o'z portlariga (SSH, boshqa servislar) va universitet ichki tarmog'iga ham yo'l ochiq qoldiradi. Ikki zanjir kerak:
`INPUT` — konteynerdan xostning o'ziga, `DOCKER-USER` — konteynerdan boshqa tarmoqlarga (Docker bu zanjirni o'chirmaydi).
```bash
# 1) Konteynerdan xostning o'z portlariga yangi ulanish yo'q (javob paketlari o'tadi):
iptables -I INPUT -i mlab-egress -m conntrack --ctstate NEW -j DROP
iptables -I INPUT -i mlab-public -m conntrack --ctstate NEW -j DROP
# 2) Konteynerdan xususiy tarmoqlarga (universitet LAN, CGNAT, bulut metadata) yo'q, internet ochiq qoladi:
for net in 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 100.64.0.0/10 169.254.0.0/16; do
  iptables -I DOCKER-USER -i mlab-egress -d "$net" -j DROP
  iptables -I DOCKER-USER -i mlab-public -d "$net" -j DROP
done
# 2a) Server DNS'i xususiy manzilda bo'lsa (resolvectl status; masalan 10.0.0.2) — unga ruxsat. `-I` qoidani
#     zanjir TEPASIGA qo'yadi, shuning uchun bu DROP'lardan KEYIN yoziladi (aks holda DNS, Gemini va ACME ishlamaydi):
# for br in mlab-egress mlab-public; do for proto in udp tcp; do
#   iptables -I DOCKER-USER -i "$br" -d 10.0.0.2 -p "$proto" --dport 53 -j RETURN; done; done
iptables -I DOCKER-USER -m conntrack --ctstate ESTABLISHED,RELATED -j RETURN   # oxirida — eng tepada turadi
# Natijaviy tartib: iptables -L DOCKER-USER -n --line-numbers → 1) ESTABLISHED, 2) DNS RETURN (bo'lsa), 3) DROP'lar.
# 3) Saqlash (qayta yuklanishdan keyin ham): apt install iptables-persistent && netfilter-persistent save
```
Tekshirish: `docker compose -f deploy/compose.prod.yaml --env-file /opt/mlab/.env exec web python -c "import urllib.request;urllib.request.urlopen('http://<xost-IP>:22', timeout=3)"`
xato berishi, `https://<domen>/healthz` va Ustoz-AI esa ishlashi kerak. Muammo bo'lsa qoidani `iptables -D ...` bilan olib tashlang.
Qoidalar faqat IPv4 uchun: Docker ko'priklarida IPv6 yoqilgan bo'lsa (`docker network inspect`), xuddi shunday `ip6tables`
qoidalari kerak (`fc00::/7`, `fe80::/10`).

## Asosiy tushunchalar
1. **Idempotent deploy:** bir xil tegni ikki marta deploy qilish zarar qilmaydi.
2. **Smoke test:** deploy'dan keyin foydalanuvchi yo'li (Caddy → web → DB/Redis) ishlayotganini tekshiradi.
3. **Faqat `good-*` teglar:** CI yashil bo'lgan commit'lar; "main" deploy qilinmaydi.
4. **Volume'lar:** `down` buyrug'iga volume bayrog'i qo'shilsa baza yo'qoladi — hech qachon qo'shmang.
5. **Keep-alive zanjiri (#661):** orqadagi server (uvicorn, `--timeout-keep-alive 150`) bo'sh ulanishni oldidagi proksidan (Caddy, 2 daqiqa) **keyin** yopishi kerak. Aks holda Caddy yopilayotgan ulanishga so'rov yuboradi — foydalanuvchi tasodifiy 502 ko'radi (yuklama sinovida 0,06%).

## Rasmiy hujjat va yaxshi manbalar
- https://docs.docker.com/compose/ — `up`, `ps`, healthcheck
- https://www.postgresql.org/docs/16/app-pgdump.html va `pg_restore`
- https://docs.github.com/actions/hosting-your-own-runners

## Kichik mashq
`deploy/backup.sh` ni o'qing: nega zaxira avval `.part` fayliga yoziladi va keyin `mv` qilinadi? (Javob: `backend/tests/test_adm_04_backup_deploy_scripts.py`
dagi `test_adm_04_failed_dump_leaves_no_file`.)

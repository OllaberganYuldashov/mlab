# MLab: yopiq kontentni ajratish bo’yicha Claude Code uchun yo’riqnoma

Dec 22, 2026 · @Ollabergan

Bu yo’riqnoma “Brauzerda tekshirish va yechimlarni himoyalash” rejasining 0-bosqichi uchun. Ijrochi — Claude Code, merge va sozlamalar — egasi. Oxirida Claude Code’ga to’g’ridan-to’g’ri beriladigan tayyor prompt bor.

## 1. Maqsad va natija

- Yashirin testlar, namunaviy yechimlar, variant savollarining to’g’ri javoblari va mavzu testlarining javoblari public `OllaberganYuldashov/MLab` reposidan yopiq `OllaberganYuldashov/MLab-content-private` reposiga ko’chadi.
- Platforma xuddi avvalgidek ishlaydi: server, CI va lokal muhit yopiq kontentni `content/` ustiga qo’yib (overlay) ishlatadi.
- Public repoga yashirin fayl qaytib tushmasligini avtomatik tekshiruv ushlab turadi.

## 2. Nima ko’chadi (2026-12-21 holati, `main` 63fbbdc)

| Yo’l (repo ildizidan) | Soni | Nima uchun yopiq |
| --- | --- | --- |
| `content/labs/*/tests/hidden/**` | 45 | Yashirin testlar etalon yechimni o’z ichiga oladi |
| `content/labs/*/independent/tests/hidden/**` | 45 | Xuddi shunday, mustaqil topshiriqlar |
| `content/labs/*/solutions/**` | 15 | Namunaviy yechimlar |
| `content/labs/*/independent/solutions/**` | 30 | Namunaviy va ataylab noto’g’ri yechimlar |
| `content/labs/*/variants/*.yaml` | 225 | Tushunish savollarining `answer` maydoni |
| `content/topics/*/quiz.aiken` | 22 | Har savolda `ANSWER:` qatori |

Jami 382 fayl. Public qoladiganlar: `assignment.yaml`, `independent/task.yaml`, `tests/visible/**`, `datasets/`, `lecture.md` (undagi tezkor savollar baholanmaydi), `meta.yaml`, `course.yaml`, `glossary.yaml`.

## 3. Arxitektura qarorlari

1. **Bir xil tuzilma va overlay.** Yopiq repo ildizida `content/` bilan bir xil nisbiy yo’llar bo’ladi (`labs/A04-.../tests/hidden/fit.py`, `topics/M04-.../quiz.aiken`). Yangi `scripts/content-private.sh` skripti yopiq repo nusxasidan fayllarni public repodagi `content/` ga ko’chiradi. Avval shu yo’llardagi eski overlay fayllarini o’chiradi, keyin nusxalaydi. Kontentni o’qiydigan kod (`load_labs`, `import_content`, `check_lab_solutions`, Dockerfile, testlar) o’zgarmaydi.
2. **`.gitignore`.** 2-bo’limdagi yo’llar public repoda `.gitignore` ga qo’shiladi, overlay fayllari tasodifan commit bo’lmasin. `.dockerignore` ga qo’shilmaydi: backend image `COPY content/` bilan ularni olishi kerak.
3. **Versiyani mahkamlash.** Public repoda `content/PRIVATE_REF` fayli yopiq repodagi commit SHA’sini saqlaydi. Deploy aynan shu SHA’ni oladi, shunda har `good-*` tegi aniq bir kontent versiyasiga bog’lanadi. SHA hech narsani oshkor qilmaydi.
4. **Yopiq kontentni tekshirish yopiq repoda.** Public repoda Actions loglari va artefaktlari hammaga ochiq: test xatosi yashirin test yoki yechim qismini logga chiqarishi mumkin. Shuning uchun `check_lab_solutions`, real kontentni o’qiydigan backend testlari va `labs-content` e2e testi yopiq repodagi workflow’da ishlaydi. U public MLab’ni (token kerak emas) va o’zini checkout qiladi, overlay qiladi va testlarni yuritadi.
5. **Public CI uchun “public-only” rejim.** Public CI’da yopiq fayllar yo’q. `load_labs` hozir yashirin test fayli yo’q bo’lsa `ContentError` beradi. Yangi muhit o’zgaruvchisi `MLAB_CONTENT_PUBLIC_ONLY=1` bo’lganda loader yo’q yashirin testlar, yechimlar va javoblarga ruxsat beradi (javob o’rniga to’ldiruvchi, yashirin testlarsiz qadam). Bu rejim faqat CI va lokal ishlab chiqish uchun. Prod sozlamasida u yoqilgan bo’lsa ilova ishga tushmaydi (fail fast). Real kontentga bog’liq testlar public CI’dan yopiq CI’ga ko’chadi, `skip` yoki `xfail` ishlatilmaydi (CLAUDE.md 5.1).
6. **Tarix qayta yozilmaydi.** Fayllar public repo tarixida qoladi va allaqachon oshkor bo’lgan deb hisoblanadi. Tarixni tozalash (`git filter-repo` + force push) forklar va nusxalarni qaytarmaydi, `good-*` teglari va agentlarning branch’larini buzadi. Buning o’rniga yashirin testlar, variantlar va mavzu testlari yangilanadi (materiallar sifati bo’yicha ish bilan birga).
7. **Yangi texnologiya yo’q,** lekin muhim qaror: `docs/adr/0014-private-content.md`.

## 4. Bajarish tartibi

| # | Kim | Qadam | Natija |
| --- | --- | --- | --- |
| 1 | Claude Code (egasi tasdiqlaydi) | `MLab-content-private` ni private qilib yaratish; `main` dagi 382 faylni tarixsiz, bitta commit bilan, bir xil nisbiy yo’llarda qo’shish; README (overlay qoidasi) | Yopiq repo tayyor |
| 2 | Claude Code | Yopiq repoga workflow: public MLab + o’zini checkout, overlay, `check_lab_solutions` (launcher bilan, hozirgi `sandbox` job’idagi kabi), real kontent testlari, `labs-content` e2e. Ishga tushish: push, kuniga bir marta (cron), `workflow_dispatch` (`mlab_ref` kirishi bilan) | Yopiq CI yashil |
| 3 | Claude Code | PR-1 (public MLab, `claude/` branch): `scripts/content-private.sh`, `MLAB_CONTENT_PUBLIC_ONLY` rejimi va uning testlari, real kontent testlarini yopiq CI’ga ko’chirish, guard skript `scripts/check-public-content.sh` (yashirin yo’llar, `ANSWER:` va variantlardagi `answer` kuzatilsa xato), ADR-0014, `docs/SECURITY.md` ga yangi sozlamalar, `docs/CODEMAP.md`. Fayllar hali o’chirilmaydi | PR-1, `ci` yashil, egasi merge qiladi |
| 4 | Egasi | Serverda yopiq repo uchun faqat o’qiladigan deploy key (5-bo’lim) | Server yopiq repoga kira oladi |
| 5 | Claude Code | PR-2 (`needs:owner`): 382 faylni `git rm`, `.gitignore`, `content/PRIVATE_REF`, `deploy/deploy.sh` ga overlay qadami, `ci.yml` ga guard job va `MLAB_CONTENT_PUBLIC_ONLY=1`, `compose.yaml` lokal importi uchun izoh, `CLAUDE.md`/`AGENTS.md` ga “yopiq kontent” bo’limi. PR tavsifida “Nega himoyalangan fayl o’zgardi” | PR-2 tayyor |
| 6 | Egasi | PR-2 ni merge qilish, `good-*` teg bilan deploy | Prod yangi tartibda |
| 7 | Claude Code + egasi | Deploydan keyin tekshiruv: lab ochiladi, topshirish ball beradi, tushunish savollari ishlaydi, mavzu testi ishlaydi | 0-bosqich yopildi |
| 8 | Alohida ish | Oshkor bo’lgan yashirin testlar, variantlar va mavzu testlarini yangilash (yopiq repoda) | Eski javoblar yaroqsiz |

## 5. Egasi qiladigan sozlamalar

Bu qadamlar kirish huquqini o’zgartiradi, shuning uchun ularni siz qilasiz yoki Claude Code’ga aniq ruxsat berasiz.

1. **Serverda deploy key** (yopiq repoga faqat o’qish):
   - serverda: `sudo -u <deploy foydalanuvchisi> ssh-keygen -t ed25519 -f ~/.ssh/mlab_content_private -N "" -C mlab-prod-content`
   - ochiq kalitni (`.pub`) GitHub’da `MLab-content-private` → Settings → Deploy keys → Add deploy key ga qo’shing, **Allow write access belgilanmasin**;
   - `~/.ssh/config` da `Host github-mlab-content` → `HostName github.com`, `IdentityFile ~/.ssh/mlab_content_private`, `IdentitiesOnly yes`;
   - `git clone git@github-mlab-content:OllaberganYuldashov/MLab-content-private.git /opt/mlab/content-private`.
2. **Self-hosted runner (audit J2).** Kalit serverga qo’yilgach, public repodagi istalgan job shu runner’da ishlasa, kalitni o’qiy oladi. Kalitni qo’yishdan oldin: Settings → Actions → General da tashqi hissa qo’shuvchilar workflow’lari uchun tasdiqlashni majburiy qiling; kalit fayli faqat deploy foydalanuvchisiga o’qiladigan bo’lsin (`chmod 600`); J2 ni audit hujjatidagi tavsiya bo’yicha yoping.
3. **Yopiq repo CI daqiqalari.** Private repolarda bepul Actions daqiqalari cheklangan. Og’ir e2e va sandbox job’larini push va kunlik cron bilan cheklash yetarli.
4. **Gemini va Claude Code sessiyalari** yopiq repoga ham kirishi kerak: Claude Code sessiyasida ikkala repo ulanadi, Gemini (Antigravity) uchun ham yopiq repo ochiladi.

## 6. Qabul mezonlari

- Public `main` da 2-bo’limdagi yo’llarda birorta fayl yo’q; `scripts/check-public-content.sh` `ci` ichida ishlaydi va bitta yashirin fayl qo’shilsa xato beradi (test bilan isbotlangan).
- `content/` dagi kuzatiladigan fayllarda `ANSWER:` qatori va variantlarda `answer` kaliti yo’q.
- Public `ci` yashil, coverage ≥ 85% (backend va frontend), `skip`/`xfail` qo’shilmagan.
- Yopiq repo CI’sida `check_lab_solutions` barcha variantlar uchun yashil, ko’chirilgan real kontent testlari va `labs-content` e2e yashil.
- `MLAB_CONTENT_PUBLIC_ONLY=1` prod sozlamasida ilovani to’xtatadi (test bor).
- `deploy/deploy.sh` `content/PRIVATE_REF` dagi SHA’ni oladi, overlay qiladi, eski overlay fayllarini tozalaydi; ikki marta chaqirilsa natija bir xil; yopiq repo yo’q bo’lsa aniq xabar bilan to’xtaydi.
- Deploydan keyin talaba API javoblarida yashirin test, yechim va `answer` yo’q (mavjud AGR-05 testlari yashil).

## 7. Xavflar

- **Public loglar.** Yopiq kontent bilan ishlaydigan har qanday tekshiruv faqat yopiq repo CI’sida. Public CI’ga yopiq repo tokeni berilmaydi.
- **Overlay fayllari commit bo’lib qolishi.** `.gitignore` va guard skript ikki qatlam bo’lib ushlaydi.
- **Versiya nomuvofiqligi.** Public kod yangilanib, yopiq kontent eski qolsa yoki aksincha. `PRIVATE_REF` va yopiq CI’ning `mlab_ref` kirishi buni ko’rsatadi; kontent formati o’zgaradigan PR’larda ikkala repo birga yangilanadi.
- **Allaqachon oshkor bo’lgan kontent.** Ko’chirish faqat kelajakni himoyalaydi, eski fayllar tarixda va nusxalarda bor. 4-bo’limdagi 8-qadam majburiy.

## 8. Claude Code uchun tayyor prompt

Quyidagi matnni MLab reposi ochilgan Claude Code sessiyasiga yuboring.

```text
Vazifa: MLab'ning yopiq kontentini public repodan alohida private repoga ko'chirish (0-bosqich).
Avval CLAUDE.md, docs/PLAYBOOK.md, docs/adr/0002-content-format.md, docs/adr/0007-sandbox-grading.md,
.github/workflows/ci.yml, deploy/deploy.sh, backend/Dockerfile, compose.yaml,
backend/apps/grading/content.py, backend/apps/courses/content.py va kontentni o'qiydigan testlarni o'qi.
CLAUDE.md qoidalari to'liq amal qiladi: main'ga push yo'q, claude/ branch, PR, skip/xfail yo'q,
coverage >= 85%, secret'lar bilan ishlamaysan. PR'larni merge qilmaysan: merge egasida.

Yopiq fayllar (repo ildizidan):
- content/labs/*/tests/hidden/**
- content/labs/*/independent/tests/hidden/**
- content/labs/*/solutions/**
- content/labs/*/independent/solutions/**
- content/labs/*/variants/*.yaml
- content/topics/*/quiz.aiken
Avval ularni sanab, ro'yxatni menga ko'rsat (kutilgan son: 382).

Qarorlar:
1. Private repo: OllaberganYuldashov/MLab-content-private. Yaratishdan oldin mendan bir qatorda tasdiq so'ra.
   Fayllarni content/ ichidagi bilan bir xil nisbiy yo'llarda (labs/..., topics/...), tarixsiz,
   bitta commit bilan qo'sh. README: tuzilma va overlay qoidasi.
2. Overlay: scripts/content-private.sh <yopiq repo papkasi> - avval content/ dagi yuqoridagi
   yo'llardagi gitignore qilingan fayllarni o'chiradi, keyin yopiq repodan nusxalaydi. Kontent o'quvchi kod o'zgarmaydi.
3. .gitignore ga yuqoridagi yo'llar. .dockerignore ga qo'shilmaydi.
4. content/PRIVATE_REF - yopiq repo commit SHA'si. deploy/deploy.sh shu SHA'ni
   MLAB_CONTENT_PRIVATE_DIR (default /opt/mlab/content-private) da checkout qilib overlay qiladi;
   papka yo'q bo'lsa aniq xabar bilan to'xtaydi; takroriy chaqirish xavfsiz.
5. MLAB_CONTENT_PUBLIC_ONLY=1: loader yo'q yashirin testlar, yechimlar va javoblarga ruxsat beradi
   (faqat CI va lokal). Prod sozlamasida yoqilsa ilova ishga tushmaydi. Unit testlar bilan.
6. Real kontentdan yashirin testlar/yechimlarni o'qiydigan testlar (masalan,
   backend/tests/grading/test_agr_07_course_labs.py, test_agr_07_independent_a06_a10.py,
   test_agr_07_independent_a11_a15.py, frontend/e2e/labs-content.spec.ts va check_lab_solutions qadami)
   public CI'dan yopiq repo workflow'iga ko'chadi. Ro'yxatni grep bilan to'liq aniqla.
   Yopiq workflow: public MLab'ni (mlab_ref kirishi, default main) va o'zini checkout qiladi,
   overlay qiladi, ko'chirilgan testlar va check_lab_solutions'ni launcher orqali yuritadi.
   Ishga tushish: push, kunlik cron, workflow_dispatch. Public CI'ga yopiq repo tokeni BERILMAYDI
   (public Actions loglari hammaga ochiq).
7. scripts/check-public-content.sh: kuzatiladigan fayllarda yuqoridagi yo'llar, quiz.aiken,
   'ANSWER:' qatori yoki variants'dagi answer kaliti bo'lsa xato. ci.yml ga alohida qadam. O'z testi bilan.
8. docs/adr/0014-private-content.md (muqobillar: private repo + overlay, git-crypt, faqat serverda saqlash;
   nega birinchisi), docs/SECURITY.md ga yangi sozlamalar, docs/CODEMAP.md, CLAUDE.md va AGENTS.md ga
   qisqa "Yopiq kontent" bo'limi.
9. Git tarixini qayta yozma.

Tartib:
A) Private repo (tasdiqdan keyin) + uning workflow'i; yopiq CI yashil bo'lsin.
B) PR-1: overlay skripti, public-only rejimi, guard skripti, testlarni ko'chirish, ADR va hujjatlar.
   Fayllar hali o'chirilmaydi.
C) Menga server sozlamasi qadamlarini yoz va kut: deploy key (faqat o'qish), ~/.ssh/config,
   /opt/mlab/content-private klon. Self-hosted runner xavfini (audit J2) eslat.
   Deploy key, secret yoki repo sozlamasini o'zing qo'shma - har biri uchun mendan alohida ruxsat so'ra.
D) PR-2 (needs:owner): git rm 382 fayl, .gitignore, content/PRIVATE_REF, deploy/deploy.sh,
   ci.yml, compose.yaml izohi, CLAUDE.md/AGENTS.md. Tavsifda "Nega himoyalangan fayl o'zgardi".
E) Deploydan keyingi tekshiruv ro'yxati.

Har bosqich oxirida qisqa hisobot ber: nima qilindi, qaysi CI yashil, mendan nima kerak.
Yakunda eslat: fayllar git tarixida qoladi va allaqachon oshkor bo'lgan, shuning uchun yashirin testlar,
variantlar va mavzu testlarini yangilash kerak.
```

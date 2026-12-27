# CODEMAP — kod xaritasi

> Avtomatik: `python3 scripts/codemap.py`. Qo'lda tahrirlanmaydi. Har qator — fayl izohining birinchi qatori.
> Run boshida kerakli faylni shu yerdan toping va faqat o'shani o'qing (docs/prompts/nightly-run.md).

## backend/apps/accounts

- `backend/apps/accounts/admin.py` — Django Admin: foydalanuvchilar va yo'nalishlar (R0-05, SRS 2.2).
- `backend/apps/accounts/admin_access.py` — Django Admin'da rolga asoslangan kirish (SRS 2.2).
- `backend/apps/accounts/apps.py`
- `backend/apps/accounts/backends.py` — Yagona autentifikatsiya backend'i: API va Django Admin login'i shu yerdan o'tadi (lockout).
- `backend/apps/accounts/limits.py` — SEC-08: o'qituvchi bo'yicha umumiy talaba limiti (I1 guruhlari a'zolikni tasdiqlashdan oldin).
- `backend/apps/accounts/lockout.py` — AUTH-02: 5 ta xato urinish → 15 daqiqa blok. Kalit — Hemis ID + IP (egasining qarori, #11).
- `backend/apps/accounts/middleware.py` — AUTH-04: vaqtinchalik parol bilan kirgan foydalanuvchi parolni almashtirmaguncha boshqa
- `backend/apps/accounts/models.py` — Foydalanuvchi va yo'nalish (AUTH-01, AUTH-03; SRS 2.2 rollar).
- `backend/apps/accounts/net.py` — Mijoz IP manzilini aniqlash (Caddy ortida — `X-Forwarded-For`, `TRUSTED_PROXY_COUNT`).
- `backend/apps/accounts/permissions.py` — Rolga asoslangan DRF ruxsatlari (SRS 2.2).
- `backend/apps/accounts/policies.py` — Obyekt darajasidagi qoidalar (CLAUDE.md 5.6): kim kimning parolini tiklaydi (AUTH-04, SRS 2.2).
- `backend/apps/accounts/profile_views.py` — AUTH-09 (#365): profil API — o'z profili, rasm yuklash, boshqa foydalanuvchi profili, rasm.
- `backend/apps/accounts/profiles.py` — AUTH-09 (#365): profil qoidalari — kim nimani ko'radi, rasm qayta kodlash, rasm URL'i.
- `backend/apps/accounts/serializers.py` — Ro'yxatdan o'tish (AUTH-01) va yo'nalishlar ro'yxati serializer'lari.
- `backend/apps/accounts/signals.py` — Kirish hodisalari audit jurnaliga (ADM-02): API va Django Admin login'i uchun bir xil.
- `backend/apps/accounts/urls.py`
- `backend/apps/accounts/views.py` — Ochiq (autentifikatsiyasiz) accounts endpoint'lari — har biri aniq `AllowAny` (CLAUDE.md 5.6).

## backend/apps/audit

- `backend/apps/audit/admin.py` — Django Admin: audit jurnali — faqat super admin ko'radi (SRS 2.2), hech kim o'zgartirmaydi.
- `backend/apps/audit/apps.py`
- `backend/apps/audit/models.py` — Audit jurnali (ADM-02): kim, nima, qachon, qaysi obyekt, oldingi va yangi qiymat.

## backend/apps/certificates

- `backend/apps/certificates/admin.py` — GRD-05, GRD-07 (#307): sertifikatlar Django Admin'da — ko'rish va bekor qilish (sabab bilan).
- `backend/apps/certificates/apps.py`
- `backend/apps/certificates/models.py` — GRD-05 (#306): sertifikat — 90+ ball tasdiqlanganda bir marta yaratiladigan hujjat yozuvi.
- `backend/apps/certificates/pdf.py` — GRD-05 (#306, #521): sertifikat PDF'i (ReportLab canvas, Noto Sans/Serif, QR — ADR-0009).
- `backend/apps/certificates/service.py` — GRD-05 (#306): sertifikat berish — idempotent (talaba + kurs uchun bitta faol); GRD-07 (#307).
- `backend/apps/certificates/signals.py` — GRD-05 (#306): `FinalGrade` saqlanganda (API, admin, shell) — 90+ bo'lsa sertifikat beriladi.
- `backend/apps/certificates/urls.py`
- `backend/apps/certificates/views.py` — GRD-05 (#306): talabaning o'z sertifikatlari — ro'yxat va PDF; GRD-06 (#307) — tekshirish.

## backend/apps/chat

- `backend/apps/chat/apps.py`
- `backend/apps/chat/consumers.py` — O'qituvchi va adminning chat ulanishi (COM-01): `ws/sections/<id>/chat`.
- `backend/apps/chat/images.py` — Chat rasmlarini tekshirish va qayta kodlash (COM-04, #367).
- `backend/apps/chat/models.py` — Guruh chati (COM-01) va e'lonlar (COM-03): guruh a'zolari va o'qituvchining xabarlari.
- `backend/apps/chat/realtime.py` — Chat xabarlari, chat holati va e'lonlarni real vaqtda yetkazish (COM-01..03).
- `backend/apps/chat/routing.py`
- `backend/apps/chat/serializers.py` — Chat API shakllari: xabar, tarix, lab izohlari, qabul qiluvchilar (OpenAPI; #674).
- `backend/apps/chat/service.py` — Chat yordamchilari: xabar chiqishi, keyset tarix, yuborish, yumshoq o'chirish (#674).
- `backend/apps/chat/threads.py` — Suhbatlar ro'yxati va shaxsiy holat (COM-07, COM-08; #573): o'qilmaganlar, mute, pin, yashirish.
- `backend/apps/chat/throttles.py` — Chat va e'lonlar flood limitlari (COM-01..03; #674 da `views.py` dan ajratildi).
- `backend/apps/chat/urls.py`
- `backend/apps/chat/views.py` — Guruh chati API (COM-01, COM-02, SET-05); e'lonlar va lab izohlari — alohida modullarda (#674).
- `backend/apps/chat/views_announcements.py` — E'lonlar API (COM-03; #674 da `views.py` dan ajratildi).
- `backend/apps/chat/views_lab_comments.py` — Laboratoriya izohlari kanali API (COM-05; #674 da `views.py` dan ajratildi).
- `backend/apps/chat/views_threads.py` — Suhbatlar ro'yxati va shaxsiy holat API (COM-07, COM-08; #573). Hisob — `apps.chat.threads`.

## backend/apps/courses

- `backend/apps/courses/admin.py` — Django Admin: kurs kontenti (I2-09; CNT-07, ADM-02).
- `backend/apps/courses/aiken.py` — Aiken formatidagi test fayllarini o'qish (CNT-05). Sof funksiya — bazaga tegmaydi.
- `backend/apps/courses/apps.py`
- `backend/apps/courses/checks.py` — LAB-14 (#723): ma'ruzadagi tezkor savol va "avval taxmin qil" bloki — birinchi javob serverda.
- `backend/apps/courses/checks_views.py` — LAB-14 (#723): `POST /api/course/topics/{code}/lecture/checks {key, chosen}`.
- `backend/apps/courses/content.py` — `content/` papkasini o'qish, tekshirish va bazaga yuklash (CNT-01, ADR-0002).
- `backend/apps/courses/management/commands/import_content.py` — `manage.py import_content <papka>` — kurs kontentini bazaga yuklaydi (CNT-01, ADR-0002).
- `backend/apps/courses/models.py` — Kurs kontenti (CNT-01, ADR-0002): Course → Topic → Lecture → LectureStep.
- `backend/apps/courses/progress.py` — Ma'ruza progressi (CNT-12, #570): talaba qaysi qadamgacha yetgani — monoton, idempotent.
- `backend/apps/courses/progress_views.py` — Ma'ruza progressi API (CNT-12, #570): `POST /api/course/topics/{code}/lecture/progress`.
- `backend/apps/courses/quiz.py` — Mavzu testi (I2-07; CNT-06): urinish boshlash, topshirish, muddati o'tganini yakunlash.
- `backend/apps/courses/quiz_preview_views.py` — O'qituvchining ko'rib chiqish rejimi (AGR-10, #650): mavzu testini talaba kabi ishlash.
- `backend/apps/courses/quiz_views.py` — Mavzu testi API (I2-07; CNT-06). Faqat kursga a'zo talaba; boshqa talabaning urinishi — 404.
- `backend/apps/courses/tasks.py` — Kurs Celery vazifalari (CNT-06; #421): muddati o'tgan test urinishlarini yopish.
- `backend/apps/courses/urls.py`
- `backend/apps/courses/views.py` — Ma'ruza API (I2-03; CNT-02, ACC-01, SEC-05).

## backend/apps/gamification

- `backend/apps/gamification/admin.py` — Django Admin: XP hodisalari va nishonlar — faqat ko'rish (ADR-0013).
- `backend/apps/gamification/apps.py`
- `backend/apps/gamification/leaderboard.py` — Guruh reytingi (GAM-04..07, #578; ADR-0013 "Guruh reytingi").
- `backend/apps/gamification/management/commands/backfill_xp.py` — `manage.py backfill_xp` (GAM-01, #576; ADR-0013): mavjud ma'lumotdan XP — idempotent.
- `backend/apps/gamification/models.py` — XP hisobi (GAM-01, #576; ADR-0013): append-only ledger — bitta hodisa uchun bitta qator.
- `backend/apps/gamification/rules.py` — Darajalar, ML unvonlari va nishonlar (GAM-02, GAM-03, #577; ADR-0013): chegara va shartlar.
- `backend/apps/gamification/schema.py` — OpenAPI sxemasi (GAM-01..03): XP, daraja va nishonlar bloki — `GET /api/me/xp` va talaba kartasi
- `backend/apps/gamification/service.py` — XP berish (GAM-01, #576; ADR-0013): server tasdiqlagan hodisalardan, bir marta, kunlik chegara
- `backend/apps/gamification/urls.py`
- `backend/apps/gamification/views.py` — Mening XP'im (GAM-01, #576; GAM-02/03, #577): `GET /api/me/xp` — jami, bugungi, kunlik chegaradan

## backend/apps/grading

- `backend/apps/grading/activity.py` — Faollik balli (GRD-02; I5-03, #302): qatnashish, muddatida topshirish va muntazamlik.
- `backend/apps/grading/apps.py`
- `backend/apps/grading/code_flags.py` — Talaba kodidagi "hook" naqshlari (AGR-05, INT-04; #211, egasining A qarori 2026-11-30).
- `backend/apps/grading/content.py` — `content/labs/` — amaliy topshiriqlar importi (AGR-07, AGR-05; I3-02).
- `backend/apps/grading/final.py` — 100 ballik yakuniy natija (GRD-01; I5-02, #301): komponentlar va kurs vaznlari bitta joyda.
- `backend/apps/grading/gradebook.py` — Baholash jurnali (GRD-04; I5-05, #304): guruh x topshiriqlar jadvali va Excel eksport.
- `backend/apps/grading/hints.py` — LAB-13 (#722): maslahat zinapoyasi — keyingi maslahat qachon ochilishini server hal qiladi.
- `backend/apps/grading/levels.py` — Moslashuvchan daraja (I3-10; ADP-01).
- `backend/apps/grading/management/commands/check_lab_solutions.py` — `manage.py check_lab_solutions ../content` + `--python <venv python>`, `--docker <image>`
- `backend/apps/grading/management/commands/regrade_submissions.py` — #489 (AGR-02, ADM-02): infratuzilma xatosidan keyin topshiriqlarni qayta baholash.
- `backend/apps/grading/models.py` — Amaliy topshiriqlar (AGR-07; I3-02). Manba — `content/labs/<A##>-<slug>/`.
- `backend/apps/grading/queue.py` — Baholash navbati: chegaralar, holat va talabaga xabarlar (AGR-04; ADR-0007, #675).
- `backend/apps/grading/recovery.py` — Navbatni tiklash: osilgan yozuvlar sweeper'i va infratuzilma xatosidan keyin qayta baholash.
- `backend/apps/grading/results.py` — Talabaga ko'rsatiladigan natija (I3-08; AGR-05, AGR-06).
- `backend/apps/grading/sandbox.py` — Sandbox chaqiruvi interfeysi (ADR-0007; AGR-03, I3-06).
- `backend/apps/grading/score_schema.py` — Yakuniy natija javobining shakli (GRD-01): serializer va `FinalScore` → JSON (#635).
- `backend/apps/grading/service.py` — Baholash navbati — ommaviy kirish (I3-06; AGR-02, AGR-04, AGR-06; ADR-0007).
- `backend/apps/grading/solutions.py` — Kontent yechimlari tekshiruvi (I3-15; AGR-07): har variantda yechim barcha testlardan o'tadimi.
- `backend/apps/grading/submit.py` — Topshirish: yangi urinish, ochiq urinish cheklovi va cooldown (AGR-02, AGR-06; #547, #675).
- `backend/apps/grading/tasks.py` — Celery vazifalari (I3-06; AGR-04).
- `backend/apps/grading/throttles.py` — Jurnal va hisobot eksporti tezlik cheklovi (RPT-01, #635).
- `backend/apps/grading/understanding.py` — Tushunish savollariga javob (INT-02; #675): bir marta, noto'g'ri bo'lsa ball yarmiga kamayadi.
- `backend/apps/grading/urls.py`
- `backend/apps/grading/variants.py` — Deterministik variant tanlash (AGR-08, INT-03; I3-03).
- `backend/apps/grading/views_gradebook.py` — Baholash jurnali API (GRD-04; I5-05, #304). Hisob — `apps.grading.gradebook`.
- `backend/apps/grading/views_hints.py` — LAB-13 (#722): maslahatlar API (talaba).
- `backend/apps/grading/views_independent.py` — Mustaqil topshiriq (AGR-07, ACC-10, #376): shart, topshirish, avtobaholash va tarix.
- `backend/apps/grading/views_instructor.py` — O'qituvchining talaba topshirig'i endpoint'lari (AGR-06, ADP-02).
- `backend/apps/grading/views_preview.py` — O'qituvchining ko'rib chiqish rejimi (AGR-10, #649): lab'ni talaba kabi ochish va topshirish.
- `backend/apps/grading/views_score.py` — 100 ballik yakuniy natija API (GRD-01, GRD-03; I5-02, I5-04). Hisob - `apps.grading.final`.
- `backend/apps/grading/views_student.py` — Talaba endpoint'lari: topshiriq, urinishlar, tushunish savollari (I3-04; AGR-01, AGR-05).
- `backend/apps/grading/worker.py` — Baholash (worker'da): egallash, sandbox, natijani tekshirish va yozish (AGR-02..06; #675).

## backend/apps/labs

- `backend/apps/labs/apps.py`
- `backend/apps/labs/dataset_views.py` — Dataset bo'yicha erkin laboratoriya API (LAB-04, LAB-05; #354).
- `backend/apps/labs/integrity.py` — Shubhali holatlar (I3-14; INT-04, INT-05, ACC-09).
- `backend/apps/labs/models.py` — Laboratoriya ishi (LAB-05): talaba x guruh x mavzu uchun bitta yozuv.
- `backend/apps/labs/notebook.py` — Notebook holatining shakli (LAB-01, LAB-05); NUL va juftsiz surrogat — 400 `invalid_text` (#561).
- `backend/apps/labs/progress.py` — Laboratoriyalar progressi (LAB-05, AGR-05, MON-01; #352): talaba va o'qituvchi uchun.
- `backend/apps/labs/throttles.py` — Laboratoriya API throttle'lari (LAB-05, INT-01): talaba bo'yicha, IP emas (sinf — bitta NAT).
- `backend/apps/labs/urls.py`
- `backend/apps/labs/views.py` — Laboratoriya ishi API (I2-16; LAB-05, ACC-06).

## backend/apps/monitoring

- `backend/apps/monitoring/active_time.py` — MON-11 (#726): faol vaqt (time-on-task) — ikki heartbeat orasidagi vaqtni yig'ish.
- `backend/apps/monitoring/activity.py` — RPT-03 (#312): faollik hodisalarini yig'ish — sessiya, qurilma, IP, onlayn vaqt, sahifa.
- `backend/apps/monitoring/alerts.py` — Email ogohlantirish (NFR-17, ADM-03; #551, ARX-03): 5xx, navbat, sandbox va disk.
- `backend/apps/monitoring/apps.py`
- `backend/apps/monitoring/colors.py` — Plitka rangi (MON-01) — sof funksiya, vaqt tashqaridan beriladi (testlar soatsiz).
- `backend/apps/monitoring/consumers.py` — O'qituvchining jonli monitoring ulanishi (MON-06): `ws/sections/<id>/monitoring`.
- `backend/apps/monitoring/management/commands/send_test_alert.py` — NFR-17 (#551): SMTP sozlamasini sinash — `ALERT_EMAIL_TO` ga sinov email.
- `backend/apps/monitoring/models.py` — Jonli monitoring (MON-01, MON-02): talaba x guruh x mavzu uchun joriy holat — bitta yozuv.
- `backend/apps/monitoring/presence.py` — Onlayn holat va joriy faoliyat (MON-09, MON-10; #569).
- `backend/apps/monitoring/realtime.py` — O'qituvchi paneliga jonli yangilanish (MON-06): `monitor-<section_id>` kanali.
- `backend/apps/monitoring/routing.py`
- `backend/apps/monitoring/service.py` — Talaba holatini yangilash (MON-02, MON-06): heartbeat, qadam va xato bitta funksiyada.
- `backend/apps/monitoring/signals.py` — RPT-03 (#312): kirish/chiqish faollik jurnaliga (API va Django Admin login'i uchun bir xil).
- `backend/apps/monitoring/snapshot.py` — O'qituvchi paneli plitkalari (MON-01, MON-02): guruh x mavzu bo'yicha talabalar holati.
- `backend/apps/monitoring/system_status.py` — Tizim holati (ADM-03; I5-16, #315): super admin uchun bitta sahifada asosiy ko'rsatkichlar.
- `backend/apps/monitoring/tasks.py` — RPT-03 (#312): faollik jurnalini saqlash muddati (SRS 7: 12 oy) o'tgach o'chirish.
- `backend/apps/monitoring/urls.py`
- `backend/apps/monitoring/views.py` — Monitoring API (MON-01, MON-02, MON-06, MON-07).
- `backend/apps/monitoring/views_activity.py` — RPT-03 (#312): faollik hodisalari API.
- `backend/apps/monitoring/views_messages.py` — Shaxsiy xabar (MON-05, I4-07): o'qituvchi plitkadan talabaga qisqa xabar yoki maslahat yuboradi.
- `backend/apps/monitoring/views_presence.py` — Onlayn holat API (MON-09, MON-10; #569). Mantiq — `apps.monitoring.presence`.
- `backend/apps/monitoring/views_system.py` — Tizim holati API (ADM-03; I5-16, #315): `GET /api/admin/system-status` — faqat super admin.

## backend/apps/reports

- `backend/apps/reports/apps.py`
- `backend/apps/reports/card.py` — RPT-06 (#568): o'qituvchi uchun "Talaba kartasi" va faollik lentasi.
- `backend/apps/reports/my_data.py` — RPT-05 (#313, #567): "Mening ma'lumotlarim" — foydalanuvchining o'z ma'lumotlari, 5 bo'lim.
- `backend/apps/reports/pdf.py` — O'qituvchi hisobotlari PDF formatida (RPT-02; I5-11, #310; ADR-0009).
- `backend/apps/reports/progress.py` — Talabaning mavzular bo'yicha progressi (CNT-12, #570): ma'ruza, test, laboratoriya, mustaqil.
- `backend/apps/reports/tables.py` — O'qituvchi hisobotlari (RPT-01; I5-10, #309): ma'lumot jadvallari formatdan alohida.
- `backend/apps/reports/urls.py`
- `backend/apps/reports/views.py` — O'qituvchi hisobotlari API (RPT-01, RPT-02; I5-10 #309, I5-11 #310).
- `backend/apps/reports/views_card.py` — RPT-06 (#568): "Talaba kartasi" va faollik lentasi API.
- `backend/apps/reports/views_my_data.py` — RPT-05 (#313): "Mening ma'lumotlarim" API — faqat o'z ma'lumotlari (`apps.reports.my_data`).
- `backend/apps/reports/views_progress.py` — Mening progressim (CNT-12, #570): `GET /api/me/progress` — har mavzu bo'yicha holat.

## backend/apps/sections

- `backend/apps/sections/access.py` — Kirish qoidalari servisi (SEC-05, ARX-08): view'lar va WS consumer'lar uchun umumiy yordamchilar.
- `backend/apps/sections/apps.py`
- `backend/apps/sections/consumers.py` — Talabaning WebSocket ulanishi (ACC-05). Faqat serverdan xabar; mijoz yozgani o'qilmaydi.
- `backend/apps/sections/deadline_views.py` — Mustaqil topshiriq muddatlari API (I1-10; ACC-10). Begona guruh — 404, talaba — 403.
- `backend/apps/sections/join_views.py` — Havola orqali qo'shilish (I1-04; SEC-03, SEC-06, SEC-07) va talabaning a'zolik holati.
- `backend/apps/sections/management/commands/seed_demo.py` — Lokal demo ma'lumot (#173): `docker compose up` dan keyin darhol kirib ko'rish uchun.
- `backend/apps/sections/management/commands/seed_loadtest.py` — Yuklama sinovi uchun soxta guruh (#318, NFR-01..05): bitta o'qituvchi va N talaba.
- `backend/apps/sections/member_views.py` — A'zolar ro'yxati va qaror (I1-05; SEC-04, SEC-06, SEC-08).
- `backend/apps/sections/models.py` — Guruhlar va a'zolik (SEC, I1-01).
- `backend/apps/sections/planning.py` — ACC-04: takroriy jadval yordamchisi — haftalik slotlar bo'yicha mavzularni joylashtirish.
- `backend/apps/sections/policy.py` — Topshirish siyosati (I1-10; ACC-06..08, ACC-10). I3 topshirish va baholash shuni chaqiradi.
- `backend/apps/sections/proctoring.py` — Nazorat oynasi paytida bitta faol sessiya (AUTH-10, ACC-09; #574).
- `backend/apps/sections/realtime.py` — Real vaqt xabarlari (ACC-05). Xabar tranzaksiya tasdiqlangandan keyin ketadi (`on_commit`).
- `backend/apps/sections/routing.py`
- `backend/apps/sections/sequence.py` — Qat'iy ketma-ketlik (ACC-13, #571): ma'ruza → laboratoriya → test → keyingi mavzu.
- `backend/apps/sections/serializers.py` — Guruh API serializer'lari (I1-02).
- `backend/apps/sections/services.py` — Guruh a'zoligi bo'yicha servis funksiyalari (I1-04 dan). Yozuvlar faqat shu yerdan o'tadi.
- `backend/apps/sections/settings.py` — Ikki darajali sozlamalar (SET-01..05, ARCHITECTURE): kurs default → guruh override.
- `backend/apps/sections/settings_views.py` — Guruh sozlamalari API (I1-07; SET-01..05). Begona guruh — 404, talaba — 403.
- `backend/apps/sections/signals.py` — #95: akkaunt nofaol qilinganda yoki paroli o'zgarganda (tiklash) ochiq WebSocket darhol yopiladi.
- `backend/apps/sections/tokens.py` — Qo'shilish tokeni (SEC-02, I1-03).
- `backend/apps/sections/urls.py`
- `backend/apps/sections/views.py` — Guruh API (I1-02; SEC-01, SEC-08, SET-03).
- `backend/apps/sections/window_views.py` — Kirish oynalari API (I1-08; ACC-02, ACC-03, ACC-09, ACC-11). Begona guruh — 404, talaba — 403.
- `backend/apps/sections/windows.py` — Kirish oynalari holati (ACC-02, ACC-03). Sof funksiyalar: vaqt tashqaridan beriladi.

## backend/apps/tutor

- `backend/apps/tutor/apps.py`
- `backend/apps/tutor/context.py` — AI-10 (#728): ustoz nimani biladi — topshiriq, joriy qadam, urinishlar va o'qituvchi eslatmasi.
- `backend/apps/tutor/guard.py` — AI-10, AI-11 (#728, #724): ustoz javobini talabaga ko'rsatishdan oldin tekshirish.
- `backend/apps/tutor/hearts.py` — AI-12 (#725): "yuraklar" — sig'imi `CAPACITY`, har `HEART_EVERY` da bittadan to'ladi.
- `backend/apps/tutor/ladder.py` — AI-10 (#728): yordam darajasi — ustoz qanchalik ochiq yordam berishini server hisoblaydi.
- `backend/apps/tutor/leak.py` — AI-11 (#724): ustoz javobida namunaviy yechim sizib chiqqanini aniqlash.
- `backend/apps/tutor/models.py` — Ustoz-AI murojaatlari va kunlik limit hisoblagichlari (AI-05, AI-06; I4-14, #230).
- `backend/apps/tutor/privacy.py` — AI-04: provayderga shaxsiy ma'lumot ketmasin.
- `backend/apps/tutor/prompts.py` — Ustoz-AI tizim ko'rsatmasi (AI-01, AI-02, AI-10). Versiyalangan (`VERSION`).
- `backend/apps/tutor/providers.py` — AI provayder qatlami (AI-07, AI-04; I4-12, ADR-0001).
- `backend/apps/tutor/quota.py` — AI kunlik limitlari (AI-05; I4-14, #230): talaba va platforma bo'yicha, Asia/Tashkent kuni.
- `backend/apps/tutor/service.py` — Ustoz-AI savoli servisi (AI-05, AI-06, AI-07; #632): tayyorlash, chaqirish, yakunlash — HTTP'siz.
- `backend/apps/tutor/tasks.py` — AI-06 (#552): AI murojaatlarini saqlash muddati (SRS 7: 6 oy) o'tgach o'chirish.
- `backend/apps/tutor/urls.py`
- `backend/apps/tutor/views.py` — Ustoz-AI proksisi (AI-04, AI-07; I4-12).

## backend/config

- `backend/config/api.py` — API darajasidagi umumiy yordamchilar.
- `backend/config/asgi.py` — ASGI: HTTP (Django) va WebSocket (Channels, ACC-05). uvicorn shu `application` ni ishlatadi.
- `backend/config/celery.py` — Celery ilovasi (ADR-0001, ADR-0007; I3-06).
- `backend/config/env.py` — Muhit o'zgaruvchilarini qat'iy o'qish (NFR-16, fail fast).
- `backend/config/images.py` — Yuklangan rasmni tekshirish va metadatasiz qayta kodlash (AUTH-09 profil rasmi).
- `backend/config/middleware.py` — API javoblari brauzer va proksi keshida qolmaydi (SRS 7; #320 xavfsizlik ko'rigi).
- `backend/config/observability.py` — Kuzatuvchanlik (NFR-17) va loglarda maxfiylik (NFR-11, docs/SECURITY.md).
- `backend/config/po.py` — NFR-14 (#562): `.po` → `.mo` kompilyatori (GNU gettext `msgfmt` o'rniga, bog'liqliksiz).
- `backend/config/settings/base.py` — Umumiy sozlamalar. Muhitga xos fayllar: dev.py, test.py, prod.py.
- `backend/config/settings/dev.py` — Lokal ishlab chiqish. Qiymatlar .env.example asosida (soxta).
- `backend/config/settings/lan.py` — LAN pilot sozlamalari (ADM-05, #575): prod'dan meros, faqat HTTPS'ga bog'liq qismlar o'chadi.
- `backend/config/settings/prod.py` — Prod sozlamalari: universitet serveri, Caddy ortida (HTTPS Caddy'da tugaydi).
- `backend/config/settings/test.py` — Test sozlamalari (pytest).
- `backend/config/text.py` — NFR-07, LAB-05, COM-01 (#561): matnda saqlab bo'lmaydigan belgilar — bitta umumiy tekshiruv.
- `backend/config/urls.py`
- `backend/config/views.py` — Tizim darajasidagi endpoint'lar (biznes mantiqisiz).
- `backend/config/wsgi.py`

## backend/tests

- `backend/tests/` — 24 fayl
- `backend/tests/accounts/` — 14 fayl
- `backend/tests/audit/` — 3 fayl
- `backend/tests/certificates/` — 4 fayl
- `backend/tests/chat/` — 8 fayl
- `backend/tests/courses/` — 19 fayl
- `backend/tests/gamification/` — 3 fayl
- `backend/tests/grading/` — 24 fayl
- `backend/tests/labs/` — 7 fayl
- `backend/tests/monitoring/` — 15 fayl
- `backend/tests/reports/` — 4 fayl
- `backend/tests/sandbox/` — 5 fayl
- `backend/tests/sections/` — 20 fayl
- `backend/tests/tutor/` — 19 fayl

## frontend/src

- `frontend/src/App.tsx` — #596 (NFR-12): kirish talab qilmaydigan ommaviy sahifalarda birinchi yuklanishda
- `frontend/src/Avatar.tsx` — AUTH-09 (#366): foydalanuvchi avatari — rasm bo'lsa `<img>`, bo'lmasa yoki xato bo'lsa bosh harflar.
- `frontend/src/Breadcrumbs.tsx` — UI-07 (#347; NFR-12): sahifa yo'li (breadcrumbs) — har ichki sahifadan bosh sahifaga aniq qaytish.
- `frontend/src/ConfirmDialog.tsx` — NFR-12 / NFR-15: xavfli amallar uchun umumiy tasdiq oynasi (focus trap, Escape, fokusni qaytarish).
- `frontend/src/ErrorBoundary.tsx` — NFR-12 (#444): ilova darajasidagi ErrorBoundary — kutilmagan render xatolarini tutib, o'zbekcha xabar ko'rsatadi.
- `frontend/src/GlossaryPopover.tsx` — CNT-02 (#357): ma'ruza ichidagi glossariy atamasi va qalqib chiquvchi ta'rif oynasi (popover).
- `frontend/src/Link.tsx`
- `frontend/src/LogoMark.tsx` — MLab logotipi belgisi (#515): "M" — neyron tarmoq grafi, o'rtadagi urg'u tugun "o'rganish" nuqtasi.
- `frontend/src/Markdown.view.tsx` — Ma'ruza Markdown'i komponenti — qoidalar va xavfsizlik `markdown.tsx` da.
- `frontend/src/PreviewBanner.tsx` — AGR-10 (#604): o'qituvchi ko'rib chiqish rejimi doimiy banneri (lab va test sahifalarida).
- `frontend/src/SequenceLockedView.tsx` — ACC-13 (#603): qulflangan bosqich ekrani — qulf belgisi, sabab va zarur bosqichga havola.
- `frontend/src/SiteHeader.tsx` — UI-06 (#346; NFR-12, NFR-13, COM-03): standart yuqori panel — navigatsiya, e'lonlar, mavzu, avatar menyusi.
- `frontend/src/activity/usePageView.ts` — RPT-03 (#508): sahifa ko'rish va onlayn vaqt hodisalarini `/api/me/activity` ga yuborish.
- `frontend/src/api.ts` — Backend bilan aloqa (ARCHITECTURE: sessiya cookie + CSRF).
- `frontend/src/chat/AnnouncementsPanel.tsx` — COM-03: guruh e'lonlari. Talaba — `/api/me/announcements` (bosh sahifa va laboratoriya, faqat
- `frontend/src/chat/ChatComposer.tsx` — COM-04 (#368), COM-07 (#606): matn va rasm (fayl, Ctrl+V screenshot yoki sudrab tashlash) yuborish
- `frontend/src/chat/ChatPanel.tsx` — COM-01, COM-02, COM-04, SET-05 (#368): messenjer uslubidagi chat — chapda suhbatlar (Guruh,
- `frontend/src/chat/ImageLightbox.tsx` — COM-04 (#368): chatdagi rasmni kattalashtirib ko'rish oynasi (Escape va WCAG AA).
- `frontend/src/chat/LabCommentsPanel.tsx` — COM-04 (#368): laboratoriya izohlari paneli. Talaba sahifasida kanal ochiq bo'lsa ko'rinadi
- `frontend/src/chat/PythonCodeBlock.tsx` — COM-09 (#607): chat xabaridagi Python kod bloki — statik sintaksis ranglash va
- `frontend/src/chat/chat.ts` — Guruh chati (COM-01, COM-04): xabar turlari, suhbatlar ro'yxati, o'qilmaganlar soni, rasm tekshiruvi.
- `frontend/src/chat/chatToLab.ts` — COM-09, INT-01, ACC-09 (#607): chatdagi Python kod blokini faol laboratoriyaga o'tkazish.
- `frontend/src/chat/codeBlocks.ts` — COM-09 (#607): chat xabarlaridagi ```python / ```py kod bloklarini ajratish va
- `frontend/src/datetime.ts` — Vaqtlar Asia/Tashkent'da kk.oo.yyyy SS:DD (24 soat) ko'rsatiladi (SRS, UI-11 #355).
- `frontend/src/gamification/BadgeList.tsx` — GAM-03 (#608): profildagi nishonlar — belgi, nom va shart; olinmaganlari xira.
- `frontend/src/gamification/LeaderboardPrivacy.tsx` — GAM-07 (#609): profildagi "Reytingdan yashirinish" switch'i — `GET/PATCH /api/me/gamification`.
- `frontend/src/gamification/MyRankCard.tsx` — GAM-04, GAM-05 (#609): "Sizning o'rningiz" kartochkasi — o'rin, XP, keyingi o'ringacha farq va
- `frontend/src/gamification/XpChip.tsx` — GAM-02 (#608): yuqori paneldagi daraja va XP chipi; keyingi darajagacha — tooltip va progress.
- `frontend/src/gamification/leaderboard.ts` — Guruh reytingi (GAM-04..07; #609): `GET /api/sections/{id}/leaderboard` — davr, top-3, ±5 oyna.
- `frontend/src/gamification/xp.ts` — XP, daraja va nishonlar (GAM-02, GAM-03; #608): `GET /api/me/xp` — faqat talaba uchun.
- `frontend/src/glossary.ts` — CNT-02 (#357): kurs glossariysi ma'lumotlari va tezkor qidiruv xaritasi.
- `frontend/src/hooks/useDialogFocus.ts` — NFR-13 (#586): modal dialog uchun umumiy focus trap va yopilganda fokusni qaytarish hook'i.
- `frontend/src/i18n/index.ts` — Interfeys matnlari (NFR-14). Hamma ko'rinadigan matn faqat shu yerdan olinadi.
- `frontend/src/lab/AssignmentPanel.tsx` — Topshiriq paneli (I3-04, UI-10 #351; AGR-01, LAB-07): shart (talaba varianti bilan),
- `frontend/src/lab/CodeEditor.tsx` — CodeMirror'ni dangasa yuklaydigan muharrir. Boshqaruv bir tomonlama: boshlang'ich qiymat, keyin `onChange`.
- `frontend/src/lab/HelpButton.tsx` — MON-04: "✋ Yordam so'rash" — talaba qo'l ko'taradi yoki bekor qiladi. Server: `/api/labs/{code}/help`.
- `frontend/src/lab/LabActionBar.tsx` — D-01, D-19 (#580; LAB-01, LAB-05, LAB-07, NFR-12):
- `frontend/src/lab/LabTabs.tsx` — UI-10 (#767): chap paneldagi tab'lar qatori — topshiriq, izohlar, urinishlar (klaviatura bilan ham).
- `frontend/src/lab/NotebookView.tsx` — Chiqish 1 MB dan oshsa qisqartiriladi (ADR-0006: xotira byudjeti).
- `frontend/src/lab/RunnableCode.tsx` — CNT-02 "O'zing sinab ko'r": kod brauzerdagi Pyodide'da bajariladi (LAB-02, AGR-03).
- `frontend/src/lab/SaveIndicator.tsx` — Avtosaqlash holati indikatori (LAB-04, LAB-05).
- `frontend/src/lab/StreamlitPanel.tsx` — LAB-08 (ADR-0008): "Veb ilova" — notebook'dagi `# app.py` katagini brauzerdagi Streamlit'da (stlite) ishga tushiradi.
- `frontend/src/lab/SubmitPanel.tsx` — "Topshirish" paneli (I3-09; AGR-02, AGR-04, AGR-05, AGR-06): kod serverga, navbatdagi o'rin va holat real vaqtda,
- `frontend/src/lab/TeacherMessages.tsx` — MON-05: o'qituvchidan kelgan shaxsiy xabarlar (laboratoriya sahifasida). Manba — `GET /api/labs/{code}/messages`
- `frontend/src/lab/TutorPanel.tsx` — AI-01, AI-03, LAB-07 (I4-15, #231): laboratoriyadagi Ustoz-AI paneli.
- `frontend/src/lab/activity.ts` — Laboratoriyadagi faollik (I4-02; MON-02, MON-06). Server: `POST /api/labs/{code}/activity` (204).
- `frontend/src/lab/autosave.ts` — Laboratoriya avtosaqlashi (I2-17; LAB-05). Server: `PUT /api/labs/{code}/work` (optimistik `version`).
- `frontend/src/lab/checker.ts` — "Tekshirish" (I3-04; AGR-01, LAB-07): ko'rinadigan testlar brauzerdagi Python'da (Pyodide worker).
- `frontend/src/lab/codemirror.ts` — CodeMirror 6 sozlamasi (ADR-0006, UI-02b #262, UI-05 #248). Faqat laboratoriya sahifasida dinamik `import()` bilan yuklanadi.
- `frontend/src/lab/mlab.ts` — LAB-04: `mlab` yordamchi moduli (Python manbasi) — laboratoriya worker'i va stlite ilovasi (ADR-0008) uchun bitta manba.
- `frontend/src/lab/notebook.ts` — Notebook holati (LAB-01) — server `apps/labs/notebook.py` bilan bir xil shakl: faqat kataklar manbasi.
- `frontend/src/lab/paste.ts` — INT-01, ACC-09: laboratoriyadagi paste qoidalari (server `GET /api/labs/{code}/work` beradi).
- `frontend/src/lab/protocol.ts` — Sahifa ↔ Pyodide worker xabarlari (I2-13; LAB-02). Kod faqat worker'da bajariladi (AGR-03 — serverda emas).
- `frontend/src/lab/pyodide.worker.ts` — Pyodide Web Worker (I2-13; LAB-02, LAB-03, ADR-0006). Python shu oqimda ishlaydi — sahifa qotmaydi.
- `frontend/src/lab/runtime.ts` — Sahifa tomonidagi Python muhiti (I2-13). Bitta worker — bitta Python (NFR-02: bir tab, bir interpretator).
- `frontend/src/lab/stlite.ts` — LAB-08, ADR-0008: brauzerdagi Streamlit (stlite). Ilova kodi — notebook'dagi birinchi qatori `# app.py` bo'lgan katak.
- `frontend/src/lab/submissions.ts` — "Topshirish" (I3-09; AGR-02, AGR-04, AGR-05, AGR-06): server API va urinish holatini kuzatish.
- `frontend/src/lab/traceback.ts` — D-10 (#580; LAB-01): Pyodide Python traceback'ini talaba uchun tushunarli ko'rinishga keltirish.
- `frontend/src/lab/useAssignment.ts` — Topshiriq va ko'rinadigan testlarni boshqarish hook'i (AGR-01, LAB-07; Variant B #580).
- `frontend/src/lab/useKernelStatus.ts` — D-19 (#580; LAB-02): Python muhiti holati (loading / ready / busy).
- `frontend/src/lab/useLabActivity.ts` — MON-06, INT-05 (#767): laboratoriyadagi faollik — heartbeat, qadam, xato va nazoratda tab almashtirish.
- `frontend/src/lab/useLabHelp.ts` — MON-04: yordam so'rash holati va toggle hook'i (Variant B #580).
- `frontend/src/lab/useLabNotebook.ts` — LAB-05, ACC-06 (#767): laboratoriya notebook'i — yuklash, avtosaqlash, oyna kuzatuvi va joriy holat.
- `frontend/src/lab/useLabPanels.ts` — UI-10 (#767): laboratoriya panellari — topshiriq paneli kengligi, ikkala panelni yig'ish holati.
- `frontend/src/lab/useLabPaste.ts` — INT-01, ACC-09, COM-09 (#767): paste qoidasi va chatdan "Laboratoriyaga nusxalash" orqali kelgan kod.
- `frontend/src/lab/useSubmissions.ts` — AGR-02, AGR-04, AGR-05, AGR-06: topshirish, navbat va urinishlar tarixi hook'i (Variant B #580).
- `frontend/src/lab/windowWatch.ts` — #594 (ACC-06, LAB-05): laboratoriya oynasi holatini kuzatish. `/ws/student` dagi `window.changed`
- `frontend/src/live/ConnectionIndicator.tsx` — #582 (MON-10, J1): ulanish indikatori — yashil (jonli), sariq (qayta ulanmoqda / polling), qizil (uzilgan).
- `frontend/src/live/LiveChip.tsx` — #582 (MON-10, J2): o'qituvchi yuqori panelida "Jonli (N)" — `GET /api/me/live-count` (har 30 s).
- `frontend/src/live/connection.ts` — #582 (MON-10, J1): ulanish holati — WS ochiqmi va brauzer tarmoqdami.
- `frontend/src/live/presence.ts` — #582 (MON-09, MON-10): talaba sahifasi faoliyat kontekstini `POST /api/me/presence` ga yuboradi —
- `frontend/src/main.tsx`
- `frontend/src/markdown.tsx` — Ma'ruza matni uchun kichik Markdown renderer (CNT-02). Natija — React elementlari, `innerHTML` yo'q:
- `frontend/src/monitor/HelpQueue.tsx` — MON-04: yordam navbati — so'ralgan vaqt bo'yicha (birinchi so'ragan — birinchi). Manba — plitkalardagi
- `frontend/src/monitor/MessageForm.tsx` — MON-05: o'qituvchi talabaga shaxsiy xabar yoki maslahat yuboradi (talaba kodi paneli ostida).
- `frontend/src/monitor/StepChart.tsx` — MON-07: qadamlar bo'yicha taqsimot — jadval (ekran o'quvchi uchun) va unda CSS ustun (yangi kutubxonasiz).
- `frontend/src/monitor/StudentCode.tsx` — MON-03: o'qituvchi talaba kodini kuzatadi — faqat o'qish (Variant B doimiy o'ng drawer).
- `frontend/src/monitor/live.ts` — Jonli monitoring (I4-04; MON-01, MON-06): snapshot `GET /api/sections/{id}/monitoring?topic=` va
- `frontend/src/monitor/model.ts` — MON-09 (#581, Variant B): jonli panel uchun sof mantiq — ustuvor saralash, 3 guruhga bo'lish,
- `frontend/src/monitor/queue.ts` — MON-04: yordam navbati tartibi — so'raganlar, birinchi so'ragan birinchi (plitkalardan, so'rovsiz).
- `frontend/src/monitor/steps.ts` — MON-07: guruh grafigi — nechta talaba qaysi qadamda. Faqat snapshot ma'lumotidan (qo'shimcha so'rovsiz).
- `frontend/src/nav.ts` — Kirish/ro'yxatdan keyin qaytish manzili va himoyalangan yo'llar (#595, AUTH-02).
- `frontend/src/pages/ChangePasswordPage.tsx`
- `frontend/src/pages/ChatPage.tsx` — COM-07, COM-08, COM-09 (#606, #607): talabaning alohida "Chat" sahifasi — Telegram uslubi: chapda suhbatlar
- `frontend/src/pages/DatasetLabPage.tsx` — LAB-04 (#354): dataset bo'yicha erkin laboratoriya — topshiriqsiz, avtosaqlanuvchi notebook.
- `frontend/src/pages/DatasetsPage.tsx` — DAT-02, LAB-04 (#353, #354): datasetlar — vizual sxema, ustun izohlari, head(5) jadvali va erkin laboratoriya.
- `frontend/src/pages/GlossaryPage.tsx` — CNT-02 (#357): glossariy sahifasi — alifbo bo'yicha guruhlangan atamalar va qidiruv.
- `frontend/src/pages/IndependentPage.tsx` — ACC-10, AGR-07, GRD-01 (#593): talabaning mustaqil topshiriq sahifasi — shart, muddat (Asia/Tashkent),
- `frontend/src/pages/JoinPage.tsx` — SEC-03: havola yoki QR orqali qo'shilish. Token URL'da; javobda faqat guruh nomi va o'qituvchi.
- `frontend/src/pages/LabPage.tsx` — LAB-08: veb ilova paneli doim ko'rinadigan mavzu (A15, M22); boshqalarida — `# app.py` katagi bo'lsa.
- `frontend/src/pages/LabsPage.tsx` — CNT-12, LAB-12, ACC-05, NFR-12 (#602, D-09): alohida /labs sahifasi — holat, ball, muddat, "Ochish".
- `frontend/src/pages/LecturePage.tsx` — `LectureStepOut.question` OpenAPI'da JSONField (`unknown`) — tezkor savol tuzilmasi shu yerda beriladi.
- `frontend/src/pages/LoginPage.tsx`
- `frontend/src/pages/MonitorPage.tsx` — MON-01..07, MON-09 (#581, Variant B): o'qituvchining jonli paneli — ustuvor guruhlangan ro'yxat,
- `frontend/src/pages/MyCertificates.tsx` — GRD-05, GRD-07 (I5-09, #308): talabaning sertifikatlari — "Mening ballarim" sahifasidagi bo'lim.
- `frontend/src/pages/MyDataPage.tsx` — RPT-05 (I5-15, #314; #567, #599): "Mening ma'lumotlarim" — 5 bo'lim (`GET /api/me/data`), JSON eksport yo'q.
- `frontend/src/pages/MyScoresPage.tsx` — GRD-01, GRD-03 (I5-18, #317): talabaning "Mening ballarim" sahifasi (`GET /api/me/score`).
- `frontend/src/pages/PolicyPage.tsx` — SRS 7-bo'lim siyosat tarkibi. Matn faqat `uz.json` da; versiya backend'dan (`Consent` bilan bir manba).
- `frontend/src/pages/ProfilePage.tsx` — AUTH-09 (#366): foydalanuvchi profil sahifasi — ma'lumotlarni ko'rish, tahrirlash va rasm yuklash.
- `frontend/src/pages/QuizPage.tsx` — CNT-06 (#349), AGR-10 (#604): mavzu testi (talaba va o'qituvchi ko'rib chiqish rejimi).
- `frontend/src/pages/RatingPage.tsx` — GAM-04..07 (#609): guruh reytingi sahifasi — "Sizning o'rningiz", top-3 medallari, davr filtri
- `frontend/src/pages/RegisterPage.tsx`
- `frontend/src/pages/ReportsPage.tsx` — O'qituvchi hisobotlari sahifasi (RPT-01, RPT-02; I5-12, #311): guruh va talaba Excel/PDF eksporti.
- `frontend/src/pages/SectionGradebookPanel.tsx` — Baholash jurnali (GRD-04, GRD-03, GRD-07; #305, #560, #598): guruh x topshiriqlar, filtrlar, Excel va ballni tasdiqlash.
- `frontend/src/pages/SectionIntegrityPanel.tsx` — AGR-05 (#211): koddagi "hook" naqshlari — backend `apps/grading/code_flags.py`.
- `frontend/src/pages/SectionMembers.tsx` — SectionPage qismi: guruh a'zolari ro'yxati va ular bilan amallar (SEC-07, UI-11 #355, NFR-12 #585).
- `frontend/src/pages/SectionPage.tsx`
- `frontend/src/pages/SectionRequests.tsx` — SectionPage qismi: a'zolik so'rovlarini tasdiqlash yoki rad etish (SEC-04, NFR-12 #585).
- `frontend/src/pages/SectionSchedule.tsx` — Haftalik jadval va mustaqil muddatlar (ACC-04, ACC-10, NFR-12 #585) — SectionWindowsPanel qismlari.
- `frontend/src/pages/SectionSettingsPanel.tsx` — OpenAPI `SectionSettings` ichki lug'atlarini `PatchedOverridesRequest` kalitlariga toraytiradi.
- `frontend/src/pages/SectionWindowsPanel.tsx` — `AccessWindowRow.topic` va `state` OpenAPI'da umumiy `Record<string, unknown>` — shu yerda toraytiriladi.
- `frontend/src/pages/SectionsPage.tsx`
- `frontend/src/pages/StudentCardPage.tsx` — RPT-06 (#600): o'qituvchi uchun "Talaba kartasi" — profil, a'zolik, ballar, mavzular, topshirishlar, testlar,
- `frontend/src/pages/StudentHome.tsx` — `MyMembership.status` OpenAPI'da `string` — `StatusEnum` ga toraytiriladi (`t("membership.*")`).
- `frontend/src/pages/SystemStatusPage.tsx` — ADM-03 (I5-17, #316): super admin uchun tizim holati kartochkalari (`GET /api/admin/system-status`).
- `frontend/src/pages/TeacherHome.tsx` — MON-01, SEC, NFR-12 (UI-12 #356): o'qituvchi bosh sahifasi — guruhlar xulosasi va jonli panelga o'tish.
- `frontend/src/pages/TopicsPage.tsx` — CNT-02, CNT-12, ACC-01, ACC-13, LAB-05, LAB-12 (#352, #601 D-09, #603): mavzular ro'yxati — holat belgilari, qulflar va alohida harakat tugmalari.
- `frontend/src/pages/VerifyCertificatePage.tsx` — GRD-06 (I5-09, #308): ochiq sertifikat tekshirish sahifasi — QR havolasi `/verify/<token>`.
- `frontend/src/pages/clockSkew.ts` — #575 (ADM-05): server va brauzer soati farqi shundan oshsa — ogohlantirish (oynalar, test taymeri).
- `frontend/src/pages/datasetsMeta.ts` — DAT (#353): 4 ta kurs dataseti uchun vizual sxema, o'zbekcha ustun izohlari va haqiqiy head(5) jadvali.
- `frontend/src/pages/errorText.ts` — API xatosi matni: `detail` (409) yoki birinchi maydon xatosi (DRF 400).
- `frontend/src/pages/tashkentTime.ts` — ACC-03, ACC-04 (#605): `<input type="datetime-local">` (`YYYY-MM-DDTHH:mm`) va
- `frontend/src/pages/topicProgress.ts` — Serverdan kelgan o'nlik ballni (`"90.00"`, `"85.50"`) qisqa ko'rinishga keltiradi.
- `frontend/src/qr.ts` — Qo'shilish havolasi uchun QR (ADR-0005: qrcode-generator). SVG `data:` URL — innerHTML ishlatilmaydi.
- `frontend/src/router.ts` — Kichik router (history API): bitta bog'liqlik kam. Sahifalar soni ko'paysa ADR bilan react-router'ga o'tiladi.
- `frontend/src/sequenceLock.ts` — ACC-13 (#603): 403 `sequence_locked` javobini ajratib oladi; boshqa xatolarda `null`.
- `frontend/src/storageKeys.ts` — Brauzer xotirasidagi (`localStorage`, `sessionStorage`) barcha kalitlar — yagona ro'yxat (#764).
- `frontend/src/studentContinue.ts` — CNT-12, LAB-12, ACC-05 (#602, D-03): talaba bosh sahifasi "Davom ettirish" maqsadini aniqlash.
- `frontend/src/test-setup.ts`
- `frontend/src/test-utils.ts` — Testlar uchun soxta backend: `fetch` ni almashtiradi va so'rovlarni yozib boradi.
- `frontend/src/theme.ts` — Mavzu boshqaruvi (UI-02b, #262; NFR-13, NFR-15): Tizim / Yorug' (A) / Qorong'i (C) rejimi.
- `frontend/src/time.ts` — Qolgan vaqt matni (uz.json formatlari). Manfiy — 0.
- `frontend/src/ui/EmptyState.tsx` — NFR-12 (#588): umumiy bo'sh / topilmadi holati — belgi, sarlavha, izoh va bitta asosiy harakat.
- `frontend/src/ui/ErrorState.tsx` — NFR-12 (#588): umumiy xato holati — role="alert", belgi, sarlavha, izoh va bitta asosiy harakat.
- `frontend/src/ui/Skeleton.tsx` — NFR-12 (#588): maket sakramasligi uchun yuklanish skeleti.
- `frontend/src/ui/index.ts`
- `frontend/src/usePageTitle.ts` — NFR-13 (WCAG 2.4.2; #584): marshrutga qarab sahifa sarlavhasi (`{sahifa} — MLab`).
- `frontend/src/visual/DecisionBoundary.tsx` — CNT-03 `decision-boundary` (#358): logistik regressiya — C va chegara (threshold) slayderlari.
- `frontend/src/visual/GradientDescent.tsx` — CNT-03 `gradient-descent` (#358): o'rganish tezligi va qadamlar — yo'qotish egri chizig'ida nuqta harakati.
- `frontend/src/visual/KMeansSteps.tsx` — CNT-03 `kmeans-steps` (#359): k-means klasterlash — k slayderi va "Keyingi qadam" bilan markazlar siljishi.
- `frontend/src/visual/Knn.tsx` — CNT-03 `knn`: k slayderi — qaror hududlari qanday o'zgaradi (kichik k — shovqinga sezgir, katta k — silliq).
- `frontend/src/visual/LineFit.tsx` — CNT-03 `line-fit`: qiyalik (w) va siljish (b) slayderlari, chiziq va o'rtacha kvadrat xato (MSE).
- `frontend/src/visual/Neuron.tsx` — CNT-03 `neuron` (#359): og'irlik (w), siljish (b) va aktivatsiya funksiyasi — chiqish grafigi.
- `frontend/src/visual/PcaProject.tsx` — CNT-03 `pca-project` (#359): 2D nuqtalar, bosh komponent o'qi va proyeksiya dispersiyasi.
- `frontend/src/visual/PolyFit.tsx` — CNT-03 `poly-fit` (#358): polinom darajasi slayderi — underfitting/overfitting, o'qitish va test MSE.
- `frontend/src/visual/TreeDepth.tsx` — CNT-03 `tree-depth` (#359): qarorlar daraxti chuqurligi slayderi va qaror hududlari.
- `frontend/src/visual/VisualBlock.tsx` — CNT-03: ```visual bloki (backend importda tekshirib JSON qilgan) → mos vidjet.
- `frontend/src/visual/math.ts` — Vizual qadamlar uchun sof hisoblar (CNT-03). Pyodide kerak emas — hammasi TS'da, darhol.
- `frontend/src/visual/mathWidgets.ts` — CNT-03 (#358): gradient tushish, polinom regressiya va logistik chegara uchun sof hisoblar.
- `frontend/src/visual/mathWidgets2.ts` — CNT-03 (#359): k-means, PCA, qarorlar daraxti va neyron uchun sof hisoblar.
- `frontend/src/ws/studentSocket.ts` — NFR-01, NFR-12 (#449): talaba uchun yagona umumiy `/ws/student` WebSocket menejeri (ref-counted).

## frontend/e2e

- `frontend/e2e/activity.spec.ts` — MON-02, MON-06 (I4-02): laboratoriya ochilganda heartbeat va joriy qadam serverga ketadi; katak xatosi —
- `frontend/e2e/auth.spec.ts` — AUTH-01/02: ro'yxatdan o'tish → chiqish → kirish. Backend'ning o'zi `backend/tests` da real PostgreSQL bilan
- `frontend/e2e/autosave-reopen.spec.ts` — #594 (ACC-06, LAB-05): oyna yopilib qayta ochilsa — sahifani yangilamasdan avtosaqlash davom etadi.
- `frontend/e2e/autosave.spec.ts` — LAB-05: ishga tushirishda saqlanadi; tarmoq uzilsa — "oflayn", qaytganda yuboriladi; sahifa yangilansa ish joyida.
- `frontend/e2e/certificates.spec.ts` — GRD-06 (#308): mehmon QR havolasi orqali haqiqiy va bekor qilingan sertifikatni yorug' va qorong'i rejimda tekshiradi.
- `frontend/e2e/chat-messenger.spec.ts` — COM-04 (#368): messenjer chat (suhbatlar, shaxsiy xabar, rasm/lightbox) va laboratoriya izohlari (yorug' va qorong'i).
- `frontend/e2e/chat-page.spec.ts` — COM-07, COM-08 (#606): /chat sahifasi — suhbat tanlash, o'qildi, pin va Enter bilan xabar yuborish.
- `frontend/e2e/chat.spec.ts` — COM-01, SET-05 (I4-09): talaba bosh sahifasidagi va o'qituvchi guruh sahifasidagi chat bitta tarixni
- `frontend/e2e/check.spec.ts` — AGR-01, LAB-07 (I3-04): "Tekshirish" — ko'rinadigan testlar haqiqiy Pyodide'da. Talaba kodi numpy import
- `frontend/e2e/content-code.spec.ts` — CNT-04: `content/topics/*` dagi har bir "O'zing sinab ko'r" (```python try) bloki haqiqiy Pyodide'da xatosiz
- `frontend/e2e/danger-actions.spec.ts` — NFR-12, COM-02, COM-03, ACC-03, SEC-02 (#585):
- `frontend/e2e/dataset-lab.spec.ts` — LAB-04 (#354): datasetdan erkin laboratoriyaga o'tish, boshlang'ich kod, saqlash va tema.
- `frontend/e2e/datasets.spec.ts` — DAT (#353): datasetlar sahifasida rasmlar (<= 500 KB, naturalWidth > 0), head(5) jadvali, yorug' va qorong'i rejim.
- `frontend/e2e/flow.spec.ts` — I1 uchidan-uchiga oqimi (SEC-01..04, ACC-01/05/07): o'qituvchi guruh yaratadi → talaba havola orqali
- `frontend/e2e/glossary.spec.ts` — CNT-02 (#357): ma'ruzada atama popoveri, Esc, mobil va Glossariy sahifasi (yorug' va qorong'i rejim).
- `frontend/e2e/gradebook.spec.ts` — GRD-04, GRD-03 (I5-06, #305): o'qituvchi baholash jurnalini filtr bilan ko'radi, ballni tasdiqlaydi va Excel yuklab oladi.
- `frontend/e2e/header.spec.ts` — UI-06 (#346; NFR-12, NFR-13, COM-03): yuqori panel — navigatsiya, e'lonlar, mavzu, avatar menyusi (Esc/Tab).
- `frontend/e2e/help.spec.ts` — MON-04 (I4-06): talaba laboratoriyada "✋ Yordam so'rash" ni bosadi → o'qituvchi panelida plitka qizil va
- `frontend/e2e/i2-flow.spec.ts` — I2 uchidan-uchiga (CNT-02, CNT-06, LAB-01, LAB-04, LAB-05): talaba mavzular ro'yxatidan ma'ruzani ochadi, "O'zing
- `frontend/e2e/independent.spec.ts` — ACC-10, AGR-07 (#593): talaba lab sahifasidan mustaqil topshiriqqa o'tadi, kod yozadi va topshiradi
- `frontend/e2e/integrity.spec.ts` — INT-04, INT-05 (I3-14), AGR-05 (#211): o'qituvchi mavzu bo'yicha shubhali holatlarni (koddagi hook
- `frontend/e2e/join.spec.ts` — SEC-03/04: havola → kirish → shu havolaga qaytish → so'rov → bosh sahifada "kutilmoqda". Soxta API.
- `frontend/e2e/lab-switch.spec.ts` — LAB-03 / LAB-05 (#417): bir laboratoriyadan ikkinchisiga o'tganda kod aralashmaydi; logout'da mlab:* qoralamalar tozalanadi.
- `frontend/e2e/lecture.spec.ts` — CNT-02: talaba mavzular ro'yxatidan ma'ruzani ochadi, klaviatura bilan qadamlarni o'tadi va tezkor savolga javob beradi.
- `frontend/e2e/live.spec.ts` — #582 (MON-10): o'qituvchi "Jonli (N)" chipi va ro'yxati; talaba lab sahifasida ulanish indikatori va presence.
- `frontend/e2e/mobile-375.spec.ts` — NFR-15 (#591, D-17, #540 F7): 375 px mobil ekran kengligida `/datasets`, `/profile`, `/glossary`
- `frontend/e2e/monitor.spec.ts` — MON-01..07, MON-09 (#581, Variant B): o'qituvchi guruh sahifasidan jonli panelni ochadi;
- `frontend/e2e/mvp-flow.spec.ts` — SRS 10 (#320): R1 (MVP) qabul oqimi bitta brauzer hikoyasida — ro'yxatdan o'tish → guruh → oyna → topshirish → ball →
- `frontend/e2e/my-data.spec.ts` — RPT-05 (I5-15, #314; #599): talaba o'z ma'lumotlarini aynan 5 bo'limda ko'radi; JSON eksport yo'q.
- `frontend/e2e/my-scores.spec.ts` — GRD-01, GRD-03 (I5-18, #317): talaba /my-scores sahifasida 4 komponent va tavsiya/tasdiqlangan belgilarni yorug' va qorong'i rejimda ko'radi.
- `frontend/e2e/navigation.spec.ts` — UI-07 (#347; NFR-12): barcha ichki sahifalarda breadcrumbs, ma'ruza yakuni va 404 dan 1 bosishda qaytish.
- `frontend/e2e/notebook.spec.ts` — LAB-01: haqiqiy CodeMirror va Pyodide — yozish, Shift+Enter, o'zgaruvchi kataklar orasida, grafik, matn katagi.
- `frontend/e2e/paste.spec.ts` — INT-01, ACC-09: haqiqiy CodeMirror'da paste ushlanadi — chegaradan katta rad etiladi, har paste qayd qilinadi.
- `frontend/e2e/perf.spec.ts` — NFR-02 (I2-20): laboratoriya ochilishi (taxminiy o'lchov). Sahifa ochilgandan pandas bilan birinchi katak natijasigacha:
- `frontend/e2e/preview-mode.spec.ts` — AGR-10 (#604): O'qituvchi ko'rib chiqish rejimi (lab va test).
- `frontend/e2e/profile.spec.ts` — AUTH-09 (#366): profil sahifasi — ma'lumot tahrirlash, rasm yuklash, yuqori panelda avatar (yorug'/qorong'i).
- `frontend/e2e/pyodide.spec.ts` — LAB-02, LAB-03, ADR-0006: haqiqiy Pyodide (o'z serverdan, `/pyodide/<versiya>/`) prod CSP ostida — chiqish,
- `frontend/e2e/quiz.spec.ts` — CNT-06 (#349): talaba mavzu testini boshlaydi, javoblar saqlanadi, sahifa yangilansa davom etadi.
- `frontend/e2e/rating.spec.ts` — GAM-04..07 (#609): bosh sahifadagi "Sizning o'rningiz" va reyting sahifasi (top-3, davr, ±5).
- `frontend/e2e/reports.spec.ts` — RPT-01, RPT-02 (I5-12, #311): o'qituvchi hisobotlar sahifasidan guruh va talaba Excel/PDF yuklab oladi.
- `frontend/e2e/sections.spec.ts` — SEC-01, SEC-02, SEC-04: o'qituvchi guruh yaratadi → havola va QR → so'rovni tasdiqlaydi.
- `frontend/e2e/session.spec.ts` — #595 (AUTH-02, #540 F3): mehmon chuqur havolasi va sessiya tugashi — login'ga `?next=` bilan.
- `frontend/e2e/smoke.spec.ts`
- `frontend/e2e/stlite.spec.ts` — LAB-08 (ADR-0008): A15 — `# app.py` katagi brauzerdagi Streamlit'da (stlite) prod CSP bilan ishga tushadi.
- `frontend/e2e/strict-sequence.spec.ts` — ACC-13 (#603): o'qituvchi guruhda "Qat'iy ketma-ketlik"ni yoqadi;
- `frontend/e2e/student-card.spec.ts` — RPT-06 (#600): o'qituvchi guruh a'zolaridan talaba kartasiga o'tadi va lentani davom ettiradi.
- `frontend/e2e/student-home-labs.spec.ts` — CNT-12, LAB-12, ACC-05, NFR-12 (#602, D-03, D-09):
- `frontend/e2e/submit.spec.ts` — AGR-02, AGR-04, AGR-05, AGR-06 (I3-09): "Topshirish" oqimi soxta backend bilan. WebSocket ataylab yopiq —
- `frontend/e2e/system-status.spec.ts` — ADM-03 (I5-17, #316): super admin tizim holati kartochkalari (yorug' va qorong'i rejim) va yangilash.
- `frontend/e2e/teacher-home.spec.ts` — UI-12 (#356; MON-01, SEC, NFR-12): o'qituvchi bosh sahifasi — guruhlar xulosasi (yorug' va qorong'i rejim).
- `frontend/e2e/teacher-wide-layout.spec.ts` — NFR-15, GRD-04, ACC-02 (#583, D-02):
- `frontend/e2e/theme.spec.ts` — NFR-13, NFR-15 (#262, #346): dark rejim (C palitrasi) almashtirgich menyusi ishlaydi va qayta yuklashda saqlanadi.
- `frontend/e2e/tutor-panel.spec.ts` — AI-01, AI-03, LAB-07 (#231): laboratoriyadagi AI paneli — rejim, limit, paste/copy cheklovi (yorug'/qorong'i).
- `frontend/e2e/ui-lab-monitor.spec.ts` — UI-03 (#246; LAB-07, MON-01, MON-02, NFR-12, NFR-13): laboratoriya va jonli panel maketi (1280 va 1920 px).
- `frontend/e2e/ui-wcag.spec.ts` — UI-05 (#248; NFR-12, NFR-13, NFR-15): asosiy sahifalarda yorug' va qorong'i rejimda
- `frontend/e2e/visual-widgets-2.spec.ts` — CNT-03 (#359): k-means, PCA, daraxt chuqurligi va neyron vidjetlari (yorug' va qorong'i rejim).
- `frontend/e2e/visual-widgets.spec.ts` — CNT-03 (#358): gradient tushish, polinom darajasi va qaror chegarasi vidjetlari (yorug' va qorong'i rejim).
- `frontend/e2e/windows.spec.ts` — ACC-03/04/09 (#605): haftalik jadval, Sozlash dialogi bilan nazorat rejimida hozir ochish va jadvalga qo'yish.
- `frontend/e2e/xp.spec.ts` — GAM-02, GAM-03 (#608): yuqori panelda daraja va XP chipi → profilda nishonlar.

## sandbox

- `sandbox/launcher.py` — sandbox-launcher (ADR-0007 2-band; AGR-03, I3-18a): Docker'ga kiradigan yagona xizmat.
- `sandbox/mlab.py` — Sandbox'dagi `mlab` moduli: brauzerdagi (Pyodide worker) bilan bir xil API, tarmoqsiz.
- `sandbox/runner.py` — Sandbox runner (ADR-0007 4-band; AGR-03, AGR-05; I3-05, #204).

## scripts

- `scripts/changelog.py` — `docs/CHANGELOG.md` ning [Unreleased] bo'limini merge bo'lgan PR sarlavhalaridan yig'adi (#276).
- `scripts/codemap.py` — docs/CODEMAP.md ni yasaydi: har modul uchun bitta qator (fayl izohining birinchi qatori).
- `scripts/generate_dataset_images.py` — DAT (#353): datasetlar uchun vizual sxema rasmlarini generatsiya qiladi (PNG <= 500 KB).
- `scripts/sync_status.py` — Dashboard holatini GitHub Milestones va Issues'dan olib `build.py` ni chaqiradi (#267).

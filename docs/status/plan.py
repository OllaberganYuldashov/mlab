"""Loyiha rejasi — dashboard manbai. Holatlar: done, in_progress, ready, planned, blocked.

Issue'li task holati va PR'i qo'lda yangilanmaydi: `scripts/sync_status.py` ularni GitHub'dan oladi (live.json).
Bu yerdagi `status`/`pr` — faqat zaxira qiymat (issue'siz task, status label'siz ochiq issue).

Issue raqami bor task — GitHub issue; `E-...` — hali issue'larga bo'linmagan epik (taxminiy ball).
"""

META = {
    "as_of": "2026-11-28",  # zaxira; sync_status.py bugungi sanani (Asia/Tashkent) qo'yadi
    "velocity_per_day": 9,  # ball/kun: kuniga 2 tungi run x ~4-5 ball (haftalik review aniqlaydi)
    "velocity_note": "Kuniga 2 tungi run, har biri ~4-5 ball (M=2, S=1). Yakshanba — 1 run + review.",
    "current_release": "R1",
    "current_iteration": "I3",
    "next_task": "#203 deploy (PR #210, needs:owner) → #167 I3 yakuni; #211 — egasining qarori",  # bo'sh — avtomatik (eng kichik status:ready issue); matn yozilsa o'shani ko'rsatadi
}

RELEASES = [
    {"release": "R0", "order": 0, "name": "Poydevor", "goal": "Xavfsiz va avtomatlashtirilgan asos",
     "outcome": "Ro'yxatdan o'tish, kirish, rollar, parol tiklash, audit jurnali, kontent importi, prod konteynerlari, deploy va zaxira skriptlari.",
     "size_text": "1 iteratsiya"},
    {"release": "R1", "order": 1, "name": "MVP", "goal": "Bir guruh bilan to'liq semestr o'tkazish",
     "outcome": "Guruhlar va kirish oynalari, brauzerdagi Python laboratoriyasi, avtobaholovchi, jonli monitoring, AI tutor, baholash va sertifikat.",
     "size_text": "5 iteratsiya"},
    {"release": "R2", "order": 2, "name": "Faollik va o'yin", "goal": "Jamoaviy ish, chuqur individuallashtirish, kengaytirilgan tahlil",
     "outcome": "Jamoaviy topshiriqlar, kengaytirilgan monitoring va tahlil, gVisor baholash.",
     "size_text": "3 iteratsiya"},
    {"release": "R3", "order": 3, "name": "Kengayish", "goal": "Ko'proq o'qituvchi va foydalanuvchi",
     "outcome": "Rus tili, o'qituvchi darajasida sozlash, Hemis ID faollashtirish kodi, 250 faol foydalanuvchi.",
     "size_text": "3 iteratsiya"},
    {"release": "R4", "order": 4, "name": "Ilg'or ML va mahsulot", "goal": "Chuqur o'rganish va pullik model",
     "outcome": "TensorFlow.js (CNN/RNN), GPU imkoniyati, bir nechta OTM, to'lov.",
     "size_text": "pilot natijalariga qarab"},
]

ITERATIONS = [
    {"iteration": "I0", "release": "R0", "order": 0, "name": "Poydevor", "est_points": 29,
     "outcome": "Backend va frontend skeleti, CI, auth, rollar, audit, kontent formati, deploy tayyorgarligi."},
    {"iteration": "I1", "release": "R1", "order": 1, "name": "Guruhlar va kirish oynalari", "est_points": 27,
     "outcome": "O'qituvchi guruh yaratadi, havola/QR beradi, so'rovlarni tasdiqlaydi; sozlamalar; mavzular bo'yicha kirish oynalari va jadval."},
    {"iteration": "I2", "release": "R1", "order": 2, "name": "Kontent va laboratoriya", "est_points": 36,
     "outcome": "22 ma'ruza qadamlari, Aiken testlari, Pyodide notebook (brauzerda Python), datasetlar, monoblokda sinov."},
    {"iteration": "I3", "release": "R1", "order": 3, "name": "Avtobaholovchi va topshiriqlar", "est_points": 34,
     "outcome": "Sandbox baholash, A1–A15 topshiriqlari va variantlar, moslashuvchan daraja, akademik halollik."},
    {"iteration": "I4", "release": "R1", "order": 4, "name": "Monitoring, chat, AI tutor", "est_points": 50,
     "outcome": "Jonli monitoring paneli, yordam navbati, guruh chati, Gemini AI tutor (cheklovli)."},
    {"iteration": "I5", "release": "R1", "order": 5, "name": "Baholash va qabul", "est_points": 40,
     "outcome": "100 ballik baholash, Excel jurnal, sertifikat va QR, hisobotlar, yuklama sinovi, sinov darsi."},
    {"iteration": "KONTENT", "release": "R1", "order": 6, "name": "Kurs kontenti (parallel)", "est_points": 112,
     "outcome": "M01–M22 ma'ruzalar va A1–A15 amaliy topshiriqlar matni — kod bilan parallel, I2–I5 davomida."},
    {"iteration": "R2", "release": "R2", "order": 7, "name": "R2 iteratsiyalari", "est_points": None,
     "outcome": "R1 dan keyin rejalashtiriladi."},
    {"iteration": "R3", "release": "R3", "order": 8, "name": "R3 iteratsiyalari", "est_points": None,
     "outcome": "R2 dan keyin rejalashtiriladi."},
    {"iteration": "R4", "release": "R4", "order": 9, "name": "R4", "est_points": None,
     "outcome": "Pilot natijalariga qarab."},
]


def _t(iteration, key, issue, title, req, size, status, outcome, pr=""):
    release = next(i["release"] for i in ITERATIONS if i["iteration"] == iteration)
    return {"release": release, "iteration": iteration, "key": key, "issue": issue, "title": title,
            "req": req, "size": size, "status": status, "outcome": outcome, "pr": pr}


TASKS = [
    # --- R0 ---
    _t("I0", "R0-01", "#5", "Backend skeleti va CI", "NFR-16, NFR-17", "M", "done", "Django loyihasi, testlar va CI avtomatik ishlaydi", "#22"),
    _t("I0", "R0-02", "#6", "Frontend skeleti", "NFR-14, NFR-15", "M", "done", "React ilova, o'zbekcha matnlar fayli, testlar", "#23"),
    _t("I0", "R0-03", "#7", "Lokal servislar (compose)", "—", "S", "done", "PostgreSQL va Redis bitta buyruq bilan", "#29"),
    _t("I0", "R0-04", "#8", "Foydalanuvchi modeli (Hemis ID, Argon2)", "AUTH-01, AUTH-03", "M", "done", "Hemis ID bilan kirish, xavfsiz parol saqlash", "#28"),
    _t("I0", "R0-05", "#9", "Rollar va ruxsatlar, Django Admin", "SRS 2.2", "M", "done", "4 rol, admin panel, rol o'zgarishi auditda", "#33"),
    _t("I0", "R0-06", "#10", "Ro'yxatdan o'tish API va rozilik", "AUTH-01, SRS 7", "M", "done", "Talaba rozilik bilan ro'yxatdan o'tadi", "#37"),
    _t("I0", "R0-07", "#11", "Kirish/chiqish, 5 xato → blok", "AUTH-02", "M", "done", "Parolni taxmin qilishga qarshi himoya", "#39"),
    _t("I0", "R0-08", "#12", "Parolni tiklash", "AUTH-04, ADM-02", "M", "done", "Vaqtinchalik parol, majburiy almashtirish", "#44"),
    _t("I0", "R0-09", "#13", "O'qituvchi akkaunti va talaba limiti", "AUTH-05, SEC-08", "S", "done", "Admin o'qituvchi yaratadi, limit belgilaydi", "#45"),
    _t("I0", "R0-10", "#14", "Kirish va ro'yxatdan o'tish sahifalari", "AUTH-01..04", "M", "done", "Brauzerda ro'yxatdan o'tish, kirish, parol almashtirish", "#48"),
    _t("I0", "R0-11", "#15", "Siyosat sahifasi", "SRS 7", "S", "done", "Ochiq /policy sahifasi", "#49"),
    _t("I0", "R0-12", "#16", "Audit jurnali", "ADM-02", "S", "done", "Muhim harakatlar o'chirilmaydigan jurnalda", "#31"),
    _t("I0", "R0-13", "#17", "Kontent formati va import", "CNT-01", "M", "done", "Ma'ruzalar fayldan bazaga", "#35"),
    _t("I0", "R0-14", "#18", "JSON loglar, /readyz", "NFR-17", "S", "done", "Kuzatuv: request id, shaxsiy ma'lumot maskalanadi", "#30"),
    _t("I0", "R0-15", "#19", "Prod konteynerlari, Caddy, ADR-0004", "NFR-08", "M", "done", "Serverga tayyor Docker sozlamalari", "#53"),
    _t("I0", "R0-16", "#20", "Deploy, smoke test, zaxira skriptlari", "ADM-04, NFR-08", "M", "done", "Bir buyruqli deploy, kunlik zaxira va tiklash", "#56"),
    _t("I0", "R0-16b", "", "Birinchi haqiqiy deploy va tiklash sinovi", "ADM-04", "S", "blocked", "Server va domen tayyor bo'lgach (egasi)"),
    _t("I0", "R0-17", "#21", "Darslar (docs/learn)", "—", "S", "done", "Egasi uchun texnologiya darslari", "#46"),
    # --- R1 / I1 ---
    _t("I1", "I1-01", "#57", "Guruh va a'zolik modellari", "SEC-01, SEC-07", "M", "done", "Bitta faol guruh qoidasi bazada", "#73"),
    _t("I1", "I1-02", "#58", "Guruh API", "SEC-01, SEC-08, SET-03", "M", "done", "O'qituvchi guruh yaratadi va tahrirlaydi", "#74"),
    _t("I1", "I1-03", "#59", "Qo'shilish havolasi (token)", "SEC-02", "S", "done", "Yangilanadigan maxfiy havola", "#75"),
    _t("I1", "I1-04", "#60", "Havola orqali so'rov", "SEC-03, SEC-06, SEC-07", "M", "done", "Talaba havola orqali guruhga so'rov yuboradi", "#76"),
    _t("I1", "I1-05", "#61", "So'rovlarni tasdiqlash (ommaviy)", "SEC-04..06, SEC-08", "M", "done", "O'qituvchi bir tugmada tasdiqlaydi; sig'im va limit", "#78"),
    _t("I1", "I1-06", "#62", "Boshqa guruhga o'tkazish", "SEC-07", "S", "done", "Talaba ishlari saqlanib o'tkaziladi", "#79"),
    _t("I1", "I1-07", "#63", "Guruh sozlamalari, AI o'chirish", "SET-01..05", "M", "done", "Kurs default → guruh sozlamasi; AI bir tugmada", "#80"),
    _t("I1", "I1-08", "#64", "Kirish oynalari", "ACC-01..03, ACC-09, ACC-11", "M", "done", "Laboratoriya yopiq/hozir/jadval bo'yicha ochiladi", "#81"),
    _t("I1", "I1-09", "#65", "Haftalik jadval yordamchisi", "ACC-04", "M", "done", "Mavzular haftalik slotlarga avtomatik", "#83"),
    _t("I1", "I1-10", "#66", "Topshirish siyosati, muddatlar", "ACC-06..08, ACC-10", "M", "done", "O'z vaqtida / kechikkan / mashq / yopiq", "#84"),
    _t("I1", "I1-11", "#67", "Real vaqt: 'oyna ochildi' xabari", "ACC-05", "M", "done", "Talaba sahifani yangilamasdan xabar oladi", "#87"),
    _t("I1", "I1-12", "#68", "Frontend: o'qituvchi guruhlari, QR", "SEC-01..05", "M", "done", "Guruh yaratish, havola va QR, so'rovlar", "#89"),
    _t("I1", "I1-13", "#69", "Frontend: talaba qo'shilishi", "SEC-03, ACC-05", "M", "done", "Havola → so'rov → holat, keyingi mavzu vaqti", "#91"),
    _t("I1", "I1-14", "#70", "Frontend: sozlamalar va oynalar", "SET, ACC-03, ACC-04", "M", "done", "Oynalarni ochish/yopish, jadval, AI tugmasi", "#92"),
    _t("I1", "I1-15", "#71", "I1 yakuni: ko'rik va e2e", "I1", "S", "done", "Xavfsizlik ko'rigi, uchidan-uchiga test, dars", "#94"),
    # --- I2: Kontent va laboratoriya (2026-11-24 da issue'larga bo'lindi) ---
    _t("I2", "I2-01", "#96", "ADR-0006: Pyodide va CodeMirror versiyalari, paketlar o'z serverdan, xotira byudjeti", "LAB-02, LAB-03, NFR-02", "S", "done", "Laboratoriya texnologiyasini (ADR-0001 dagi Pyodide va CodeMirror 6) aniq versiya, yetkazish usuli va monoblok byudjeti bilan qayd etish.", "#117"),
    _t("I2", "I2-02", "#97", "Ma'ruza qadamlari formati: matn va rasm, \"O'zing sinab ko'r\" kod bloki, tezkor savol", "CNT-02, CNT-01", "M", "done", "`lecture.md` qadamlarida rasm, sinab ko'riladigan kod bloki va tezkor savolni qo'llab-quvvatlash (ADR-0002 kengaytmasi).", "#118"),
    _t("I2", "I2-03", "#98", "Ma'ruza API: mavzular ro'yxati va ma'ruza qadamlari (a'zo talabaga, ACC-01)", "CNT-02, ACC-01, SEC-05", "M", "done", "Talaba va o'qituvchi ma'ruzalarni API orqali oladi; ruxsat `can_access_course` bo'yicha.", "#121"),
    _t("I2", "I2-04", "#99", "Frontend: ma'ruza sahifasi — qadamlar bo'yicha yurish, rasm, tezkor savol", "CNT-02, NFR-13", "M", "done", "Talaba mavzular ro'yxatidan ma'ruzani ochadi va qadamma-qadam o'qiydi.", "#124"),
    _t("I2", "I2-05", "#100", "Interaktiv vizual qadam: slayder bilan parametr o'zgartirish", "CNT-03", "M", "done", "Ma'ruzada slayderni surib grafik qanday o'zgarishini ko'rsatish (masalan, regressiya chizig'i qiyaligi, k-NN dagi k).", "#139"),
    _t("I2", "I2-06", "#101", "Aiken formatidagi testlarni import qilish va savollar banki", "CNT-05, CNT-06", "M", "done", "Egasining Aiken testlari `content/topics/<M>/quiz.txt` dan mavzu savollar bankiga yuklanadi.", "#120"),
    _t("I2", "I2-07", "#102", "Mavzu testi: tasodifiy savollar, vaqt va urinishlar (kurs darajasida), backend", "CNT-06", "M", "done", "Talaba mavzu testini boshlaydi, savollar bankdan tasodifiy tanlanadi, vaqt va urinish chegarasi serverda.", "#125"),
    _t("I2", "I2-08", "#103", "Frontend: mavzu testi sahifasi — taymer, javoblar, natija", "CNT-06, NFR-13", "M", "done", "Talaba testni ishlaydi va natijasini ko'radi.", "#127"),
    _t("I2", "I2-09", "#104", "Django Admin: kontentni ko'rish va kichik tuzatish", "CNT-07, ADM-02", "S", "done", "Super admin ma'ruza qadamlari va savollarni admin'da ko'radi va matndagi kichik xatoni tuzatadi.", "#130"),
    _t("I2", "I2-10", "#105", "Kontent: M02–M08 minimal ma'ruzalar (5–10 qadam)", "CNT-04, CNT-02", "M", "done", "M02–M08 uchun sodda va minimal ma'ruzalar (`content/README.md` jadvali).", "#141"),
    _t("I2", "I2-11", "#106", "Kontent: M09–M15 minimal ma'ruzalar", "CNT-04, CNT-02", "M", "done", "M09–M15 uchun minimal ma'ruzalar.", "#142"),
    _t("I2", "I2-12", "#107", "Kontent: M16–M22 minimal ma'ruzalar", "CNT-04, CNT-02", "M", "done", "M16–M22 uchun minimal ma'ruzalar.", "#144"),
    _t("I2", "I2-13", "#108", "Pyodide Web Worker: kod bajarish protokoli, stdout/stderr, grafiklar", "LAB-02, LAB-03, AGR-03", "M", "done", "Brauzerda alohida Web Worker'da Python bajarish; asosiy oqim bloklanmaydi.", "#129"),
    _t("I2", "I2-14", "#109", "Notebook interfeysi: kod va matn kataklari, Shift+Enter, chiqishlar", "LAB-01", "M", "done", "Laboratoriya sahifasida Jupyter'ga o'xshash notebook.", "#134"),
    _t("I2", "I2-15", "#110", "\"To'xtatish\": uzoq bajarilishni to'xtatib, muhitni qayta ishga tushirish", "LAB-06", "S", "done", "Cheksiz sikl yoki uzoq hisobda talaba to'xtatish tugmasini bosadi.", "#132"),
    _t("I2", "I2-16", "#111", "Laboratoriya ishi modeli va avtosaqlash API (versiya bilan)", "LAB-05, ACC-06, ACC-02", "M", "done", "Talabaning notebook holati serverda saqlanadi; eski versiya yangisini ustidan yozmaydi.", "#123"),
    _t("I2", "I2-17", "#112", "Frontend avtosaqlash: har 10 soniyada va ishga tushirishda, oflayn navbat", "LAB-05", "M", "done", "Tarmoq uzilsa ish yo'qolmaydi va tiklanganda yuboriladi.", "#136"),
    _t("I2", "I2-18", "#113", "Laboratoriya sahifasi: chapda shart va qadamlar, o'ngda AI tutor joyi", "LAB-07, ACC-05", "S", "done", "Laboratoriya sahifasining umumiy ko'rinishi.", "#135"),
    _t("I2", "I2-19", "#114", "Datasetlar: `content/datasets`, manba va litsenziya, `mlab.load()`", "DAT-01, DAT-02, DAT-03, LAB-04", "M", "done", "Kichik datasetlar platformadan yuklanadi va har birining manbasi ko'rinadi.", "#138"),
    _t("I2", "I2-20", "#115", "Monoblokda erta sinov: birinchi va keyingi ochilish vaqti, xotira", "NFR-02", "S", "done", "Laboratoriya monoblok profilida (8 GB, Chrome) talabga mos ekanini o'lchash.", "#146"),
    _t("I2", "I2-21", "#116", "I2 yakuni: ko'rik va e2e", "CNT-02..07, LAB-01..07, DAT-01..03, NFR-02 (iteratsiya qabuli)", "S", "done", "I2 ni yopish.", "#148"),
    # --- R1 keyingi iteratsiyalar (epiklar, taxminiy) ---
    # --- I3: Avtobaholovchi va topshiriqlar (2026-11-24 da issue'larga bo'lindi) ---
    _t("I3", "I3-01", "#149", "ADR-0007: sandbox va navbat — Docker cheklovlari, Celery, docker soketiga kirish", "AGR-02, AGR-03, AGR-04", "S", "done", "Avtobaholovchi arxitekturasini qaror sifatida yozish: talaba kodi faqat izolyatsiyalangan konteynerda.", "#168"),
    _t("I3", "I3-02", "#150", "Topshiriq formati: assignment.yaml, variantlar, ko'rinadigan va yashirin testlar, import", "AGR-07, AGR-05, CNT-01", "M", "done", "`content/labs/<A##>-<slug>/` dan topshiriqlarni bazaga yuklash; yashirin testlar faqat serverda.", "#170"),
    _t("I3", "I3-03", "#151", "Deterministik variant tanlash (talaba ID asosida) va StudentAssignment", "AGR-08, INT-03", "M", "done", "Har talabaga topshiriq va daraja bo'yicha barqaror variant.", "#176"),
    _t("I3", "I3-04", "#152", "\"Tekshirish\": ko'rinadigan testlar brauzerda (Pyodide)", "AGR-01, LAB-07", "M", "done", "Talaba \"Tekshirish\" bossa, ko'rinadigan testlar darhol brauzerda ishlaydi.", "#179"),
    _t("I3", "I3-05", "#153", "Sandbox image va runner (sandbox/)", "AGR-03, AGR-05", "M", "done", "Talaba kodi va yashirin testlarni izolyatsiyada bajaradigan konteyner.", "#177"),
    _t("I3", "I3-06", "#154", "Celery va baholash vazifasi: Submission, navbat (2 parallel), qayta urinish", "AGR-02, AGR-04, AGR-06", "M", "done", "Topshirilgan kod navbat orqali sandbox'da baholanadi.", "#180"),
    _t("I3", "I3-07", "#155", "\"Topshirish\" API va real vaqtda navbat holati", "AGR-02, AGR-04, ACC-06, ACC-07", "M", "done", "Talaba \"Topshirish\" bosadi va navbatdagi o'rnini real vaqtda ko'radi.", "#182"),
    _t("I3", "I3-08", "#156", "Natija: qadamlar bo'yicha ball, eng yuqori ball, yashirin testlar oshkor emas", "AGR-05, AGR-06", "M", "done", "Talaba natijani tushunarli ko'radi; rasmiy ball — eng yuqorisi.", "#183"),
    _t("I3", "I3-09", "#157", "Frontend: topshiriq paneli, Tekshirish/Topshirish, navbat va natija", "AGR-01, AGR-02, AGR-04, AGR-05, LAB-07", "M", "done", "Laboratoriya sahifasida to'liq baholash oqimi.", "#185"),
    _t("I3", "I3-10", "#158", "Moslashuvchan daraja: qoida bo'yicha tanlash va o'qituvchi o'zgartirishi", "ADP-01, ADP-02", "M", "done", "Har talabaga mos daraja (asosiy, o'rta, ilg'or).", "#188"),
    _t("I3", "I3-11", "#159", "Tez tugatganga challenge taklifi", "ADP-03", "S", "done", "Topshiriqni tez va to'liq bajargan talabaga qo'shimcha challenge.", "#189"),
    _t("I3", "I3-12", "#160", "Paste cheklovi va qaydi (laboratoriya)", "INT-01, INT-04", "M", "done", "Tashqaridan katta matn joylashtirish cheklanadi va qayd qilinadi.", "#171"),
    _t("I3", "I3-13", "#161", "Tushunish savollari: topshirgandan keyin 2 ta, noto'g'ri bo'lsa ball yarmiga kamayadi", "INT-02", "M", "done", "Talaba o'z kodini tushunganini tekshirish.", "#190, #195"),
    _t("I3", "I3-14", "#162", "Shubhali holatlar o'qituvchiga va nazorat rejimida tab almashtirish qaydi", "INT-04, INT-05, ACC-09", "M", "done", "O'qituvchi shubhali holatlarni ko'radi; avtomatik jazo yo'q.", "#197"),
    _t("I3", "I3-15", "#163", "Kontent: A1–A5 topshiriqlari (3 daraja × 5 variant, challenge, mustaqil)", "AGR-07, AGR-08", "M", "done", "A1–A5 amaliy topshiriqlari.", "#186"),
    _t("I3", "I3-16", "#164", "Kontent: A6–A10 topshiriqlari", "AGR-07, AGR-08", "M", "done", "A6–A10 amaliy topshiriqlari.", "#196"),
    _t("I3", "I3-17", "#165", "Kontent: A11–A15 topshiriqlari", "AGR-07, AGR-08", "M", "done", "A11–A15 amaliy topshiriqlari.", "#201"),
    _t("I3", "I3-18a", "#202", "sandbox-launcher xizmati (ADR-0007 C)", "AGR-03, AGR-05", "M", "done", "Docker'ga faqat launcher kiradi; cheklovlar kodda qotirilgan.", "#205"),
    _t("I3", "I3-18b", "#203", "Deploy: worker, beat, sandbox-launcher va sandbox image compose'da (needs:owner)", "AGR-03, AGR-04, NFR-08", "S", "ready", "Prod'da baholash ishlashi."),
    _t("I3", "I3-18c", "#204", "Runner: talaba kodi testlardan alohida jarayonda", "AGR-05, AGR-03", "M", "ready", "Natijani soxtalashtirib va yashirin testlarni o'qib bo'lmaydi."),
    _t("I3", "I3-18d", "#211", "Runner: bir interpretatordagi hook'lar orqali soxtalashtirish (egasining qarori)", "AGR-05", "M", "blocked", "Qoldiq xavf qarori: A (aniqlash) yoki B (testlar faqat ma'lumot bilan)."),
    _t("I3", "I3-18e", "#214", "Sandbox baholash zanjiri CI'da uchidan-uchiga (Docker job, needs:owner)", "AGR-03, AGR-04, AGR-05", "S", "ready", "Sandbox regressiyasi CI'da ushlanadi."),
    _t("I3", "TD-1", "#213", "CI tejash o'zgarishlari — 1-dekabrdan private (egasining qarori)", "NFR-08", "S", "blocked", "Actions daqiqalari yana tugamaydi."),
    _t("I3", "TD-2", "#215", "Katta modullarni I4 dan oldin bo'lish (refactor)", "—", "S", "ready", "I4 paneli konfliktsiz qo'shiladi."),
    _t("I3", "I3-00", "#173", "Lokal demo: docker compose up bilan butun ilova (Windows)", "NFR-08", "M", "done", "Egasi har merge'dan keyin o'zgarishlarni o'z kompyuterida ko'radi.", "#174"),
    _t("I3", "I3-19", "#167", "I3 yakuni: ko'rik va e2e", "AGR-01..08, ADP-01..03, INT-01..05 (iteratsiya qabuli)", "S", "ready", "I3 ni yopish."),
    _t("I4", "E-I4-1", "", "Jonli monitoring, yordam navbati", "MON-01..07", "", "planned", "O'qituvchi sinfni real vaqtda ko'radi", ""),
    _t("I4", "E-I4-2", "", "Guruh chati va e'lonlar", "COM-01..03", "", "planned", "Moderatsiyali chat", ""),
    _t("I4", "E-I4-3", "", "AI tutor (Gemini, cheklovli)", "AI-01..07, LAB-08", "", "planned", "Yechimsiz yo'naltiruvchi yordamchi", ""),
    _t("I5", "I1-H", "#95", "I1 qattiqlashtirish: WS chegarasi, cheklov", "NFR", "S", "done", "security-reviewer takliflari", "#145"),
    _t("I5", "E-I5-1", "", "Baholash, jurnal, Excel", "GRD-01..04", "", "planned", "100 ball, faollik, tasdiqlash", ""),
    _t("I5", "E-I5-2", "", "Sertifikat, QR, tekshirish", "GRD-05..07", "", "planned", "Tekshiriladigan sertifikat", ""),
    _t("I5", "E-I5-3", "", "Hisobotlar, tizim holati, yuklama sinovi, sinov darsi", "RPT, ADM, SRS 10", "", "planned", "MVP qabul mezonlari", ""),
    _t("KONTENT", "E-K-1", "", "M01–M22 ma'ruzalar, A1–A15 matnlari", "CNT", "", "planned", "Kurs kontenti", ""),
]

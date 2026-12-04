"""Loyiha rejasi — reliz/iteratsiya metadatasi va hali issue'larga bo'linmagan epiklar (#267).

Reja va holatning yagona manbai — GitHub Milestones va Issues (`scripts/sync_status.py` → `live.json`).
Bu faylda GitHub issue'lari qo'lda ro'yxatga olinmaydi: faqat reliz/iteratsiya nomlari, taxminiy ballar,
tezlik va hali issue ochilmagan kelajakdagi epiklar (`EPICS`) turadi.
"""

META = {
    "as_of": "2026-12-03",  # zaxira; sync_status.py bugungi sanani (Asia/Tashkent) qo'yadi
    "velocity_per_day": 9,  # ball/kun: kuniga 2 tungi run x ~4-5 ball (haftalik review aniqlaydi)
    "velocity_note": "Kuniga 2 tungi run + Gemini kunduzgi run (M=2, S=1). Yakshanba — haftalik review.",
    "current_release": "R1",
    "current_iteration": "I4",
    "next_task": "",  # bo'sh — avtomatik (eng kichik status:ready issue); matn yozilsa o'shani ko'rsatadi
}

RELEASES = [
    {
        "release": "R0",
        "order": 0,
        "name": "Poydevor",
        "goal": "Xavfsiz va avtomatlashtirilgan asos",
        "outcome": "Ro'yxatdan o'tish, kirish, rollar, parol tiklash, audit jurnali, kontent importi, prod konteynerlari, deploy va zaxira skriptlari.",
        "size_text": "1 iteratsiya",
    },
    {
        "release": "R1",
        "order": 1,
        "name": "MVP",
        "goal": "Bir guruh bilan to'liq semestr o'tkazish",
        "outcome": "Guruhlar va kirish oynalari, brauzerdagi Python laboratoriyasi, avtobaholovchi, jonli monitoring, AI tutor, baholash va sertifikat.",
        "size_text": "5 iteratsiya",
    },
    {
        "release": "R2",
        "order": 2,
        "name": "Faollik va o'yin",
        "goal": "Jamoaviy ish, chuqur individuallashtirish, kengaytirilgan tahlil",
        "outcome": "Jamoaviy topshiriqlar, kengaytirilgan monitoring va tahlil, gVisor baholash.",
        "size_text": "3 iteratsiya",
    },
    {
        "release": "R3",
        "order": 3,
        "name": "Kengayish",
        "goal": "Ko'proq o'qituvchi va foydalanuvchi",
        "outcome": "Rus tili, o'qituvchi darajasida sozlash, Hemis ID faollashtirish kodi, 250 faol foydalanuvchi.",
        "size_text": "3 iteratsiya",
    },
    {
        "release": "R4",
        "order": 4,
        "name": "Ilg'or ML va mahsulot",
        "goal": "Chuqur o'rganish va pullik model",
        "outcome": "TensorFlow.js (CNN/RNN), GPU imkoniyati, bir nechta OTM, to'lov.",
        "size_text": "pilot natijalariga qarab",
    },
]

ITERATIONS = [
    {
        "iteration": "I0",
        "release": "R0",
        "order": 0,
        "name": "Poydevor",
        "est_points": 29,
        "outcome": "Backend va frontend skeleti, CI, auth, rollar, audit, kontent formati, deploy tayyorgarligi.",
    },
    {
        "iteration": "I1",
        "release": "R1",
        "order": 1,
        "name": "Guruhlar va kirish oynalari",
        "est_points": 27,
        "outcome": "O'qituvchi guruh yaratadi, havola/QR beradi, so'rovlarni tasdiqlaydi; sozlamalar; mavzular bo'yicha kirish oynalari va jadval.",
    },
    {
        "iteration": "I2",
        "release": "R1",
        "order": 2,
        "name": "Kontent va laboratoriya",
        "est_points": 36,
        "outcome": "22 ma'ruza qadamlari, Aiken testlari, Pyodide notebook (brauzerda Python), datasetlar, monoblokda sinov.",
    },
    {
        "iteration": "I3",
        "release": "R1",
        "order": 3,
        "name": "Avtobaholovchi va topshiriqlar",
        "est_points": 34,
        "outcome": "Sandbox baholash, A1–A15 topshiriqlari va variantlar, moslashuvchan daraja, akademik halollik.",
    },
    {
        "iteration": "I4",
        "release": "R1",
        "order": 4,
        "name": "Monitoring, chat, AI tutor",
        "est_points": 50,
        "outcome": "Jonli monitoring paneli, yordam navbati, guruh chati, Gemini AI tutor (cheklovli).",
    },
    {
        "iteration": "UI",
        "release": "R1",
        "order": 5,
        "name": "UI dizayn",
        "est_points": 8,
        "outcome": "Egasi tanlagan vizual uslub: dizayn tizimi, laboratoriya va jonli panel, qolgan sahifalar, WCAG AA tekshiruvi.",
    },
    {
        "iteration": "I5",
        "release": "R1",
        "order": 6,
        "name": "Baholash va qabul",
        "est_points": 40,
        "outcome": "100 ballik baholash, Excel jurnal, sertifikat va QR, hisobotlar, yuklama sinovi, sinov darsi.",
    },
    {
        "iteration": "KONTENT",
        "release": "R1",
        "order": 7,
        "name": "Kurs kontenti (parallel)",
        "est_points": 112,
        "outcome": "M01–M22 ma'ruzalar va A1–A15 amaliy topshiriqlar matni — kod bilan parallel, I2–I5 davomida.",
    },
    {
        "iteration": "R2",
        "release": "R2",
        "order": 8,
        "name": "R2 iteratsiyalari",
        "est_points": None,
        "outcome": "R1 dan keyin rejalashtiriladi.",
    },
    {
        "iteration": "R3",
        "release": "R3",
        "order": 9,
        "name": "R3 iteratsiyalari",
        "est_points": None,
        "outcome": "R2 dan keyin rejalashtiriladi.",
    },
    {
        "iteration": "R4",
        "release": "R4",
        "order": 10,
        "name": "R4 iteratsiyalari",
        "est_points": None,
        "outcome": "Pilot natijalariga qarab.",
    },
]


def _epic(
    iteration: str,
    key: str,
    title: str,
    req: str,
    size: str,
    status: str,
    outcome: str,
) -> dict[str, str]:
    release = next(i["release"] for i in ITERATIONS if i["iteration"] == iteration)
    return {
        "release": release,
        "iteration": iteration,
        "key": key,
        "issue": "",
        "title": title,
        "req": req,
        "size": size,
        "status": status,
        "outcome": outcome,
        "pr": "",
        "agent": "",
        "closed": "",
        "planned": "",
    }


# Faqat hali GitHub issue'larga bo'linmagan kelajakdagi epiklar va serverga bog'liq kutilayotgan ish.
EPICS = [
    _epic(
        "I0",
        "R0-16b",
        "Birinchi haqiqiy deploy va tiklash sinovi",
        "ADM-04",
        "S",
        "blocked",
        "Server va domen tayyor bo'lgach (egasi)",
    ),
    _epic(
        "I5",
        "E-I5-1",
        "Baholash, jurnal, Excel",
        "GRD-01..04",
        "",
        "planned",
        "100 ball, faollik, tasdiqlash",
    ),
    _epic(
        "I5",
        "E-I5-2",
        "Sertifikat, QR, tekshirish",
        "GRD-05..07",
        "",
        "planned",
        "Tekshiriladigan sertifikat",
    ),
    _epic(
        "I5",
        "E-I5-3",
        "Hisobotlar, tizim holati, yuklama sinovi, sinov darsi",
        "RPT, ADM, SRS 10",
        "",
        "planned",
        "MVP qabul mezonlari",
    ),
    _epic(
        "KONTENT",
        "E-K-1",
        "M01–M22 ma'ruzalar, A1–A15 matnlari",
        "CNT",
        "",
        "planned",
        "Kurs kontenti",
    ),
]

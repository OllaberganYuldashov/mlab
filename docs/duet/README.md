# docs/duet — Claude Duet'da tayyorlangan hujjatlar va materiallar

Bu papkadagi hamma narsa Claude Duet'dagi "mlab" kanalida tayyorlangan va 2026-12-22 da `duet` branchiga
qo'yilgan. Maqsad: Claude Code ularni o'rganib chiqib, kerakli qismlarini repo qoidalari (`CLAUDE.md`,
`docs/PLAYBOOK.md`) bo'yicha alohida issue/PR'larga aylantiradi va merge qiladi.

> Bu fayllar kod emas, reja va material. Hech biri hozircha `content/`, `backend/` yoki `frontend/`ga
> qo'llanmagan. `materiallar/pilot-va-tartib.patch` ham faqat fayl sifatida turibdi, qo'llanmagan.

## Hujjatlar

| Fayl | Nima | Qachon ishlatiladi |
| --- | --- | --- |
| `01a-brauzerda-tekshirish-va-himoya-tavsiya.md` | Asosiy tavsiya: brauzerga berilgan narsani to'liq yashirib bo'lmasligi, yechimlarni himoyalash va gibrid tekshirish yo'li | Avval o'qiladi: 01 va 02 shu tavsiyaga tayanadi |
| `01-kontentni-ajratish-yoriqnoma.md` | 0-bosqich: yashirin testlar, namunaviy yechimlar va test javoblarini yopiq kontentga ajratish bo'yicha Claude Code uchun yo'riqnoma va tayyor prompt | Birinchi bajariladigan ish |
| `02-natija-paketi-gibridi-yoriqnoma.md` | 1–3-bosqichlar: topshiriqni brauzerda tekshirish + serverda natija paketini tasdiqlash (gibrid), har PR uchun promptlar | 01 tugagandan keyin |
| `materiallar/` | Ma'ruza materiallari va testlar (pastda batafsil) | 01 bilan parallel bo'lishi mumkin; test javoblari 01 dagi yopiq kontent qoidasiga mos joylashtiriladi |
| `04-yetti-yonalish-texnik-yechim-va-promptlar.md` | Tanlangan 7 yo'nalish (1, 3, 4, 6, 8, 10, 11) bo'yicha texnik yechim: ma'lumotlar modeli, API, interfeys, qabul mezonlari, bosqichlar va Claude/Gemini promptlari | 01–02 dan keyin, bosqichma-bosqich |

## Tavsiya etilgan tartib

1. `01a` ni o'qish (kontekst).
2. `01` bo'yicha yopiq kontentni ajratish.
3. `02` bo'yicha natija paketi gibridini qurish.
4. `materiallar/HISOBOT.md` va `materiallar/STANDART-va-PROMPT.md` ni o'qib, tayyor ma'ruza va testlarni
   `content/topics/` ga ko'chirish (mavzu tartibi va lab bog'lanishlari uchun `pilot-va-tartib.patch` ni ko'rib chiqish).
5. `04` dagi bosqichlar jadvali bo'yicha 7 yo'nalishni issue'larga bo'lib bajarish.

## materiallar/ tarkibi

- `HISOBOT.md` — hozirgi ma'ruza va testlar tahlili: topilgan muammolar (mavzu tartibi, noto'g'ri kod natijalari,
  mos kelmaydigan vidjetlar, test sifati) va yechim.
- `STANDART-va-PROMPT.md` — ma'ruza va test yozish standarti va qolgan mavzular uchun prompt.
- `pilot-va-tartib.patch` — mavzular tartibi, `meta.yaml` va lab bog'lanishlari bo'yicha taklif qilingan o'zgarishlar
  (10 fayl). Qo'llanmagan.
- `content/topics/<mavzu>/lecture.md` — qayta yozilgan ma'ruzalar.
- `content/topics/<mavzu>/quiz.aiken` — yangi test banklari (Aiken formati, to'g'ri javoblar ichida).
- `oqituvchi/<mavzu>-test-kaliti.md` — o'qituvchi uchun test kalitlari va izohlar.

Bu ish hali davom etmoqda: push paytidagi holat.

| | Mavzular |
| --- | --- |
| Ma'ruza tayyor (16) | M01, M02, M03, M05, M06, M07, M08, M09, M10, M13, M14, M16, M17, M18, M20, M21 |
| Test + kalit tayyor (14) | M01, M02, M03, M05, M06, M08, M09, M13, M14, M16, M17, M18, M20, M21 |
| Hali yo'q | Ma'ruza: M04, M11, M12, M15, M19, M22. Test: yuqoridagilar va M07, M10 |

Qolgan mavzular tayyor bo'lgach, shu branchga qo'shimcha commit bilan qo'shiladi.

## Ochiqlik haqida eslatma

MLab reposi public. Egasi buni bilgan holda shu papkadagi hamma narsani, jumladan test javoblari
(`quiz.aiken`, `oqituvchi/`) va 04-hujjatdagi akademik halollik mexanizmlari hamda AI yordamchi promptlarini
public branchga qo'yishga ruxsat bergan. `01` bo'yicha yopiq kontent ajratilganda bu fayllarni ham yopiq
joyga ko'chirish va public tarixdan chiqarish masalasini alohida hal qilish tavsiya etiladi.

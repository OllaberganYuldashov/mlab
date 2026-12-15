# Rollar, DRF ruxsatlari va Django Admin

## Bu nima (2–3 gap, oddiy tilda)
Har foydalanuvchining bitta **roli** bor: super admin, admin, o'qituvchi yoki talaba (SRS 2.2). Server har
so'rovda "bu odam bu amalni qila oladimi?" deb tekshiradi — buni **ruxsat (permission)** sinflari qiladi.
**Django Admin** — tayyor boshqaruv paneli (`/admin/`), unga faqat super admin va admin kiradi.

## Nega aynan u tanlandi (va muqobillari)
- DRF'ning o'z `BasePermission` mexanizmi — yangi kutubxona kerak emas. Muqobillari: `django-guardian`
  (obyekt ruxsatlari jadvalda — bizga ortiqcha), `django-rules` (qoidalar kutubxonasi — hozircha kerak emas).
- Django'ning `Group`/`Permission` jadvallari ishlatilmaydi: rol bitta maydonda, qoidalar kodda — tushunish va
  test qilish oson.

## Bizning loyihada qayerda ishlatilgan
- `backend/apps/accounts/permissions.py` — `IsSuperAdmin`, `IsAdmin`, `IsInstructor`, `IsStudent`.
- `backend/apps/accounts/admin_access.py` — `RoleAccessAdmin`: har model uchun kim ko'radi/o'zgartiradi.
- `backend/apps/accounts/admin.py`, `backend/apps/audit/admin.py` — foydalanuvchilar, yo'nalishlar, audit.

## Asosiy tushunchalar
1. **Autentifikatsiya va avtorizatsiya farqi.** Birinchisi — "sen kimsan?" (login), ikkinchisi — "senga
   mumkinmi?" (ruxsat). Default: har API faqat tizimga kirganlarga (`IsAuthenticated`).
2. **Ierarxiya yo'q.** Super admin avtomatik ravishda talaba yoki o'qituvchi amallarini qila olmaydi.
   Ikki rolga ruxsat kerak bo'lsa: `permission_classes = [IsAdmin | IsSuperAdmin]`.
3. **Rol darajasi yetarli emas.** O'qituvchi "o'qituvchi" bo'lgani uchun hamma guruhni ko'rmaydi — faqat
   o'zinikini. Bu **obyekt darajasidagi** tekshiruv har endpoint'da alohida yoziladi va "begona foydalanuvchi"
   testi bilan tekshiriladi (IDOR — birovning ma'lumotini id'ni almashtirib olish).
4. **Admin'da parol yo'q.** Formada `password` maydoni umuman yo'q — xesh ham ko'rinmaydi.
5. **Rol o'zgarishi — audit.** Rolni faqat super admin o'zgartiradi; har o'zgarish "kim, kimni, nimadan nimaga"
   ko'rinishida audit jurnaliga yoziladi.

## O'qituvchining ko'rib chiqish rejimi (AGR-10, #649)
O'qituvchi o'z guruhi lab'ini talaba kabi ochadi: `GET /api/sections/{id}/preview/labs/{mavzu}/assignment`,
`GET|POST .../submissions`, `GET .../submissions/{sid}` (`apps/grading/views_preview.py`).
- **Yozuv o'qituvchining o'zida** — `StudentAssignment.preview = true`. Talabaning yozuviga tegilmaydi.
- **DB darajasidagi invariant.** CHECK cheklovi boshqa jadvalga (foydalanuvchi roliga) qaray olmaydi, shuning
  uchun PostgreSQL **trigger** ishlatilgan (`grading_sa_preview_staff_only`, migratsiya `grading/0014`):
  `preview = true` qator faqat instructor/admin/super_admin uchun yoziladi, aks holda `IntegrityError`.
- **Rasmiy hisobdan tashqarida.** Urinishlar `practice` siyosati bilan; yakuniy ball, jurnal, faollik,
  monitoring plitkalari va halollik paneli `preview=False` filtri bilan ham himoyalangan (ikki qavat).
- **Kod qayta ishlatiladi:** shart, topshirish va natija talaba bilan umumiy funksiyalarda
  (`assignment_payload`, `submit`, `submission_detail`) — yashirin testlar ikkala yo'lda ham oshkor emas.
- **Mavzu testi (#650)** — xuddi shu naqsh: `GET /api/sections/{id}/preview/topics/{mavzu}/quiz`,
  `POST .../quiz/attempts`, `GET|PATCH|POST /api/sections/{id}/preview/quiz/attempts/{aid}` (`/answers`,
  `/submit`) — `apps/courses/quiz_preview_views.py`. `QuizAttempt.preview` + trigger
  `courses_quiz_preview_staff_only` (`courses/0015`). Tanlov: preview urinishlari **limitsiz** (o'qituvchi
  testni xohlagancha qayta ishlaydi), raqamlari o'zining preview urinishlari bo'yicha; xodimning talaba
  davridagi oddiy urinishi bo'lsa — 409 `preview_unavailable` (raqamlar aralashmasin). To'g'ri javoblar
  talaba kabi faqat topshirilgandan keyin. Yakuniy ball, faollik, hisobotlar, talaba kartasi va progress
  `preview=False` bilan.

## Rasmiy hujjat va yaxshi manbalar
- DRF: "Permissions" bo'limi.
- Django: "The Django admin site" — `has_*_permission` metodlari.
- OWASP: Broken Object Level Authorization (API Security Top 10, API1).

## Kichik mashq
`backend/tests/accounts/test_srs_2_2_roles_permissions.py` dagi `MATRIX` ro'yxatini o'qing va jadval chizing:
qatorlar — ruxsat sinflari, ustunlar — rollar, kataklarda 200 yoki 403.

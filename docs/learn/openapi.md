# OpenAPI va drf-spectacular

## Bu nima (2–3 gap, oddiy tilda)
**OpenAPI** — API'ning "pasporti": qaysi manzillar bor, qanday ma'lumot qabul qiladi va qaytaradi.
**drf-spectacular** bu pasportni Django REST Framework kodidan avtomatik yaratadi. Bizda u
`docs/openapi.yaml` faylida saqlanadi va har API o'zgarishida yangilanadi.

## Nega aynan u tanlandi (va muqobillari)
ADR-0003: DRF uchun eng keng tarqalgan va yuritiladigan vosita. Muqobillar: DRF'ning eski o'z generatori
(eskirgan), qo'lda yozish (kod bilan tez farqlanib qoladi).

## Bizning loyihada qayerda ishlatilgan
- `docs/openapi.yaml` — repodagi shartnoma (PR diff'ida ko'rinadi).
- `backend/config/settings/base.py` — `SPECTACULAR_SETTINGS`; `/api/schema/` faqat super admin va admin.
- `backend/tests/accounts/test_auth_01_register_api.py` — fayl eskirgan bo'lsa test yiqiladi.
- `frontend/src/api/schema.d.ts` — `docs/openapi.yaml` dan `openapi-typescript` bilan generatsiya qilingan TypeScript tiplari (#268).
- `frontend/src/api.ts` — `ApiSchema<"Me">`, `Direction`, `PolicyVersion`, `DatasetOut` kabi tiplarni eksport qiladi.
- `frontend/src/api/schema.test.ts` — `schema.d.ts` `docs/openapi.yaml` bilan sinxronligini Vitest'da tekshiradi.

## Frontend tiplarini yangilash (`openapi-typescript`, #268)
Backend API o'zgarganda:
1. Avval OpenAPI sxemasini yangilang: `cd backend && uv run python manage.py spectacular --validate --file ../docs/openapi.yaml`.
2. So'ng frontend tiplarini qayta yarating: `cd frontend && npm run gen:api` (`frontend/src/api/schema.d.ts`).
3. Komponentlarda qo'lda interfeys yozish o'rniga `ApiSchema<"...">` (yoki `api.ts` dagi alias) dan foydalaning — shunda backend maydon nomi yoki tipi o'zgarsa `npm run typecheck` xatoni darhol ko'rsatadi.
4. `schema.d.ts` qo'lda tahrirlanmaydi va runtime bundle'ga kirmaydi (faqat kompilyatsiya vaqti tiplari); agar uni yangilash esdan chiqsa, `schema.test.ts` CI'da qizil bo'ladi.

## Asosiy tushunchalar
1. **Shartnoma (contract).** Frontend va backend shu fayl bo'yicha kelishadi.
2. **Generatsiya + tekshiruv.** `spectacular --validate` sxema OpenAPI standartiga mosligini tekshiradi.
3. **Diff — ko'rib chiqish.** API javobi o'zgarsa, PR'da `openapi.yaml` ham o'zgaradi: buni sezmaslik qiyin.
4. **Yopiq sxema.** Platforma yopiq, shuning uchun jonli sxema faqat xodimlarga ko'rinadi.
5. **Sxema "to'g'ri" bo'lishi — "yaroqli" bo'lishidan boshqa narsa (#414).** `--validate` faqat standartga
   mosligini ko'radi. Bitta DRF `Field` obyekti ikki joyda e'lon qilinsa (`{"db": _CHECK, "redis": _CHECK}`)
   drf-spectacular maydonni jim tashlab yuborardi — sxema yaroqli, lekin `db` yo'q edi. Qoida: har maydonga yangi
   obyekt (fabrika funksiya), bir xil komponent ko'p joyda kerak bo'lsa — `config.api.inline_factory`.
   Ro'yxat/null ham sxemada aytilsin: `many=True`, `allow_null=True`.
6. **Shartnoma testi.** `tests/test_nfr_08_openapi_contract.py` haqiqiy javobni sxemaga solishtiradi
   (`jsonschema`, ortiqcha maydon ham xato). Yangi endpoint qo'shsangiz — shu ro'yxatga bitta qator.

## Rasmiy hujjat va yaxshi manbalar
- https://drf-spectacular.readthedocs.io/
- https://spec.openapis.org/oas/latest.html

## Kichik mashq
`docs/openapi.yaml` dan `/api/auth/register` ni toping: qaysi maydonlar majburiy (`required`)?
So'ng https://editor.swagger.io saytiga faylni qo'yib (faqat bu ochiq fayl — secret yo'q), sahifada ko'ring.

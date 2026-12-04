# Loyiha holati dashboard'i

Egasi uchun doimiy sahifa: relizlar, iteratsiyalar, tasklar va ularning natijasi, qancha qismi tayyor va taxminiy
tugash sanalari. Reja va holatning yagona manbai — **GitHub Milestones va Issues** (#267).

## GitHub Milestones
Har faol iteratsiya va R0 server qismi uchun alohida Milestone yuritiladi:
- `R0 — Server va deploy` (I0 serverga bog'liq deploy va tiklash sinovi)
- `I3 — Avtobaholovchi va topshiriqlar`
- `I4 — Monitoring, chat, AI tutor`
- `UI — Dizayn tizimi`
- `I5 — Baholash va qabul`

Yangi ochiladigan iteratsiya issue'lari tegishli Milestone'ga biriktiriladi (`iter:*` label'i bilan mos holda).

## Fayllar
- `plan.py` — **faqat metadata va kelajakdagi epiklar**: `META` (joriy reliz/iteratsiya, kunlik tezlik), `RELEASES`,
  `ITERATIONS` (nomlar, tartib va taxminiy ballar) va hali issue'larga bo'linmagan `EPICS` (hozir faqat `R0-16b`; I5 va KONTENT 2026-12-04 da #300–#332 ga bo'lingan).
  GitHub issue'lari bu faylda qo'lda ro'yxatga olinmaydi.
- `live.json` — GitHub Milestones, Issues va merge bo'lgan PR'lardan olingan jonli holat (`tasks`, `milestones`,
  `as_of`, `next_task`). Uni `scripts/sync_status.py` yozadi.
- `build.py` — `live.json` (GitHub issue'lari) va `plan.py` (`EPICS`) dan `tasks.json`, `iterations.json`,
  `releases.json`, `meta.json` yasaydi.
- `index.html` — dashboard sahifasi.

## Holat qayerdan olinadi (`scripts/sync_status.py`)
GitHub REST API (`gh api --paginate`: `milestones`, `issues?state=all`, `pulls?state=closed`).
GraphQL ishlatilmaydi: Claude Code sessiyalarida u bloklangan (2026-11-30).

- **Iteratsiya aniqlash:** avval issue biriktirilgan Milestone sarlavhasi boshi (`I3 — ...` → `I3`, `R0 — ...` → `I0`),
  so'ng `iter:*` label'i, so'ng `release:R0` → `I0`. Iteratsiyaga tegishli bo'lmagan issue'lar (masalan, `#4` hisobot,
  `alert:*`) dashboard task jadvaliga kirmaydi.
- **Holat jadvali:**

| GitHub | Dashboard |
| --- | --- |
| issue yopiq | `done`; `pr` — sarlavha yoki tavsifida `Closes #N` (`fixes`, `resolves`) bo'lgan **merge bo'lgan** PR'lar |
| `status:blocked` | `blocked` |
| `status:review` yoki `status:in-progress` | `in_progress` |
| `status:ready` | `ready` |
| ochiq, status label'i yo'q | `planned` |

- **Ijrochi AI (`agent`):** `agent:gemini` → Gemini, qolganlari → Claude.
- **Sana:** yopiq issue → `closed` (yopilgan kun, Asia/Tashkent). Claude'ning ochiq taski → `planned` — taxminiy tungi
  run vaqti: navbat dispetcher kabi (jarayondagi → `ready` eng kichik raqam → `planned`), bir run ~4 ball, jadval
  triggerlar bilan mos (1/2 — har kuni 23:23, 2/2 — 03:23 dushanba–shanba). `blocked` va Gemini tasklarida bo'sh.
- **Iteratsiya foizi** faqat o'z tasklari bali bo'yicha; kurs kontenti (`KONTENT`) alohida qator, prognozda esa
  uning qolgan bali I2–I5 ga ulushiga qarab qo'shiladi.
- **Hajm va talab ID:** `size:S` → 1 ball, `size:M` → 2 ball; sarlavha boshidagi `[REQ-ID]` → `req`; tavsifdagi `## Maqsad`
  ostidagi birinchi qator → `outcome`.
- `META.as_of` — bugungi sana (`Asia/Tashkent`).
- `next_task` — **avtomatik**: eng kichik raqamli `status:ready` ochiq issue (`run:day` tashlanadi).
- Test: `backend/tests/test_sync_status.py` (`gh` javobi soxta — tarmoqqa chiqilmaydi).

## Yangilash
1. `python3 scripts/sync_status.py` (GitHub Milestones/Issues → `live.json` → `build.py` → `*.json`).
   Oflayn tekshiruv: `python3 scripts/sync_status.py --offline` (mavjud `live.json` bilan `build.py`).
2. Haftalik review `META.velocity_per_day` ni haqiqiy tezlik bo'yicha yangilaydi.

## Hisob
Ball: S = 1, M = 2. Epik bali = iteratsiya taxmini / epiklar soni. Kontent (`iter:KONTENT`) alohida qator; prognozda uning qolgan bali I2–I5 ga ulushiga qarab qo'shiladi.
Tugash sanasi = holat sanasi + yig'ilgan qolgan ball / kunlik tezlik. Serverni kutayotgan task prognozga kirmaydi.

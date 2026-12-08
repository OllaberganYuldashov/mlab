# Avtomatik merge: merge-gate qanday ishlaydi

## Bu nima
Claude o'z PR'ini o'zi merge qiladi, lekin qaror Claude'ning fikriga emas, GitHub'dagi qat'iy tekshiruvlarga tayanadi.
Siz kunlik hisobotni o'qiysiz, savollarga javob berasiz va kamdan-kam hollarda (`needs:owner`) bitta tugmani bosasiz
(2026-11-22: egasi "B" variantini tanladi — himoyalangan fayllar egasida qoladi).

## Nega shunday
Egasi har kuni merge qilishga ulgurmasligi mumkin — ish to'xtab qolmasligi kerak (2026-11-22 qarori).
Lekin "o'zi yozdi, o'zi tekshirdi, o'zi qabul qildi" xavfli. Shuning uchun uchta qatlam bor:

| Qatlam | Nima qiladi |
| --- | --- |
| `merge-gate` (workflow) | Branch `claude/`, PR draft emas, `needs:owner`/`hold` yo'q, himoyalangan fayllar o'zgarmagan |
| `auto-merge` (workflow, #278) | Actions'ning o'zi: ci, merge-gate yoki secret-scan tugaganda `scripts/merge_policy.py` qaror qiladi (merge / wait / stop) va aniq `sha` bilan merge qiladi — Claude CI'ni kutmaydi |
| `scripts/merge-if-green.sh` | Zaxira (qo'lda) yo'l: xuddi o'sha shartlar — merge-gate, ci, secret-scan va boshqa barcha tekshiruvlar yashil bo'lsagina merge; aniq commit (`sha`) bilan |
| Kuzatuv | main-guard (skriptsiz merge yoki PR'siz commit bo'lsa issue), known-good (yashil nuqtalar), haftalik review (avto-merge PR'lar auditi) |

## Himoyalangan fayllar (faqat siz merge qilasiz)
`.github/workflows/*`, `.claude/settings.json`, `scripts/merge-if-green.sh`, `scripts/merge_policy.py` (siyosatning
o'zi to'xtatadi; merge-gate ro'yxatiga qo'shishni egasi qiladi), `CLAUDE.md`, `docs/SRS.md`, `docs/RECOVERY.md`, `deploy/`.
Bular "o'yin qoidalari": testlar, xavfsizlik taqiqlari, talablar, prod server. Ularni o'zgartirgan PR avtomatik
`needs:owner` label va izoh oladi. Bunday PR R0 da bir necha marta (CI, deploy), keyin juda kam bo'ladi.

## Siz nima qilasiz
1. Har kuni "📋 Kunlik hisobotlar" issue'sidagi yangi izohni o'qing (GitHub ilovasi bildirishnoma yuboradi).
2. Hisobotda `needs:owner` PR bo'lsa — ochib, tavsifini o'qing va **Merge pull request** (istalgan vaqtda).
3. `status:blocked` savol bo'lsa — javob yozing.
4. PR'ni to'xtatmoqchi bo'lsangiz — unga `hold` label qo'ying; Claude uni merge qilmaydi.

## Qachon Claude merge qilmaydi
Biror tekshiruv qizil; tekshiruvlar tugamagan; konflikt; `needs:owner`, `hold` yoki `alert:*` label; loyiha Qizil holatda.

## Actions auto-merge (#278) — bir martalik sozlash (egasi)
1. `auto-merge` PR'ini (`needs:owner`) merge qiling.
2. GitHub → Settings → Developer settings → Fine-grained tokens → **Generate**: faqat `mlab` repo;
   Permissions: **Contents — Read and write**, **Pull requests — Read and write**; muddati ≤ 1 yil (eslatma qo'ying).
3. Repo → Settings → Secrets and variables → Actions → **New repository secret**: nom `AUTO_MERGE_TOKEN`.
4. Tayyor: keyingi yashil `claude/` PR'ni Actions o'zi merge qiladi (merge commit: "Merge PR #N (auto-merge: actions)").

**Nega `GITHUB_TOKEN` emas?** GitHub qoidasi: `GITHUB_TOKEN` bilan qilingan merge main'ga push hodisasini yaratmaydi —
`ci`, `main-guard`, `secret-scan` main'da ishlamaydi, `known-good` yashil nuqta qo'ymaydi. Token bilan merge oddiy
merge kabi: main-guard uni egasining merge'i deb ko'radi (ruxsat etilgan), barcha tekshiruvlar ishlaydi.
Token bo'lmasa workflow faqat qarorni logga yozadi — Claude avvalgidek skript bilan merge qiladi.

**Nega xavfsiz?** `workflow_run` va `pull_request_target` main'dagi workflow va main'dagi `merge_policy.py` bilan
ishlaydi — PR kodi checkout ham, bajarilmaydi ham: PR o'z qoidasini o'zgartirib o'zini merge qila olmaydi.
`merge_policy.py` yoki `auto-merge.yml` ni o'zgartirgan PR'ni siyosat o'zi to'xtatadi (egasi merge qiladi).
Token faqat merge qadamida o'qiladi; boshqa qadamlar read-only `GITHUB_TOKEN` bilan.

## Kichik mashq
GitHub'da istalgan PR'ning **Checks** yorlig'ini oching va `merge-gate` qatorini toping: u yashilmi yoki qizil — va nega?

# Gemini: arxitekturani qayta ko'rib chiqish (bir martalik)

> Egasining 2026-12-02 qarori, 1-qadam: Gemini loyiha arxitekturasini mustaqil ko'rib chiqadi; egasi xulosani
> Claude'ga beradi (yoki Gemini issue'ga yozadi), shu asosda jarayon va reja optimallashtiriladi.

```text
Sen L1 · MLab loyihasining arxitekturasini mustaqil ko'rib chiqayapsan. Kod yozma, PR ochma. Hammasi o'zbek tilida.
Maqsad: MVP'ni sifat va xavfsizlikni pasaytirmasdan tezroq tugatish uchun nimani soddalashtirish yoki o'zgartirish kerak.

1. O'qi: CLAUDE.md, AGENTS.md, docs/SRS.md (9-bo'lim — relizlar), docs/ARCHITECTURE.md, docs/adr/*.md,
   docs/PROGRESS.md, docs/BACKLOG.md, docs/CODEMAP.md. Kerak bo'lsa kodga qara (backend/apps, frontend/src).
2. Baholang (har biri: holat, xavf, taklif):
   a) Arxitektura: Django ilovalari chegarasi, Channels/Redis, Celery, sandbox (ADR-0007), Pyodide/stlite (ADR-0006/0008),
      AI qatlami (#228–#231 rejasi). Ortiqcha murakkab yoki yetishmayotgan joylar.
   b) Xavfsizlik: avtorizatsiya (IDOR), sandbox izolyatsiyasi, secret'lar, shaxsiy ma'lumot, CSP.
   c) Qolgan reja: R1 (I4, UI, I5) issue'lari — nimani birlashtirish, keyinga surish yoki olib tashlash mumkin.
   d) Jarayon: hujjatlar, run protokoli, CI — ortiqcha og'ir joylar (egasi: "mukammallik emas, tezroq bitirish").
3. Xulosa: eng muhim 5–10 ta taklif ustuvorlik bo'yicha (nima, nega, taxminiy tejash, xavfi), va Gemini uchun
   mos keladigan task turlari ro'yxati.
4. Natijani yangi GitHub issue qilib yoz: sarlavha "[Gemini] Arxitektura ko'rigi — <sana>", label `needs:claude`
   (label bo'lmasa — matnni egasiga qaytar). Claude keyingi run'da uni ko'rib, reja va issue'larni yangilaydi.
```

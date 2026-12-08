# Faollik balli (GRD-02) — qanday hisoblanadi

> Kod: `backend/apps/grading/activity.py` (formula) va `apps/grading/final.py` (100 ballik natijaga ulanishi).
> Testlar: `backend/tests/grading/test_grd_02_activity.py`. Issue: #302.

Faollik — 100 ballik natijaning bir komponenti (default vazn 10, kurs `course.yaml` da o'zgartiradi).
Foiz uchta qismning **teng vaznli o'rtachasi** (har biri 0..1):

| Qism | Surat | Maxraj |
| --- | --- | --- |
| Qatnashish | talaba qatnashgan o'tkazilgan oynalar | guruhda o'tkazilgan oynalar (tugagan + talaba qatnashgan davom etayotgani) |
| Muddatida topshirish | kamida bitta `on_time` topshiruvi bor topshiriqlar | talaba rasmiy (`on_time` yoki `late`) topshirgan topshiriqlar |
| Muntazamlik | talaba faol bo'lgan haftalar | guruhdagi birinchi oyna haftasidan joriy haftagacha |

**Misol.** 4 hafta o'tdi, guruhda 4 ta oyna bo'lgan. Talaba 3 tasida qatnashgan (0,75), topshirgan 3 ta ishidan
2 tasi muddatida (0,67), 4 haftadan 3 tasida faol (0,75). Faollik = (0,75 + 0,67 + 0,75) / 3 ≈ 72,2% →
vazn 10 bo'lsa 7,22 ball.

## Qoidalar va nega shunday

- **O'tkazilgan oyna** — `AccessWindow` (rejim "Yopiq" emas, `opens_at <= hozir`) **yoki** guruhning biror a'zosi
  shu mavzuda `on_time` topshirgan. Ikkinchi belgi kerak, chunki o'qituvchi oynani "Yopiq" qilganda vaqtlari
  o'chadi — tarix yo'qolmasin.
- **Qatnashgan** — shu mavzuda `on_time` topshiruv (siyosat topshirish paytida oyna ochiqligini qayd qiladi) yoki
  laboratoriyada ishlagan (`LiveStatus` yozuvi).
- **Davom etayotgan oyna** talaba unda qatnashmaguncha maxrajga kirmaydi — dars ketayotganda ball tushmaydi.
- **Topshirilmagan ish** "muddatida" qismida emas — u amaliy va mustaqil komponentlarda 0 sifatida hisoblanadi
  (ikki marta jazolanmaydi).
- **Hafta** — dushanbadan, `TIME_ZONE` (Asia/Tashkent) bo'yicha. Faollik: istalgan topshiruv (mashq ham) yoki
  mavzu testiga urinish. Birinchi oynadan oldingi faollik hisobga kirmaydi.
- Qism maxraji 0 bo'lsa — u o'rtachaga kirmaydi. Hech biri bo'lmasa (talaba guruhda emas yoki guruhda hali
  oyna o'tkazilmagan) — `available: false`, UI "hali hisoblanmaydi" deb ko'rsatadi.
- Hisob `Fraction` da (float yo'q), yaxlitlash faqat oxirida. Ko'p talaba uchun so'rovlar soni doimiy (≤ 6).

## O'qituvchi uchun

Bu **tavsiya** ball: o'qituvchi yakuniy natijani tasdiqlaydi yoki sabab bilan o'zgartiradi (GRD-03, audit).

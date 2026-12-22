"""LAN pilot sozlamalari (ADM-05, #575): prod'dan meros, faqat HTTPS'ga bog'liq qismlar o'chadi.

Lokal tarmoqda domen va sertifikat yo'q — sayt `http://<LAN IP>` da ochiladi. Shuning uchun:
SSL yo'naltirish, `Secure` cookie va HSTS o'chiriladi (aks holda brauzer login cookie'sini
yubormaydi). Qolgan barcha prod tekshiruvlari (kuchli SECRET_KEY, ALLOWED_HOSTS, sandbox tokeni,
AI va email) `prod.py` dan o'zgarmay ishlaydi. `check --deploy` dagi kutilgan ogohlantirishlar
(W004, W008, W012, W016) — docs/learn/lan-pilot.md. Faqat yopiq tarmoqda ishlatiladi.
"""

from config.settings.prod import *  # noqa: F403

SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_HSTS_SECONDS = 0

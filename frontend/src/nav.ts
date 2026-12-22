/**
 * Kirish/ro'yxatdan keyin qaytish manzili va himoyalangan yo'llar (#595, AUTH-02).
 *
 * Ro'yxat teskari: faqat ommaviy yo'llar sanaladi — qolgan hamma yo'l kirishni talab qiladi va
 * mehmon `/login?next=<yo'l>` ga yuboriladi. `?next=` esa faqat ilovaning ma'lum sahifasi bo'lsa
 * qabul qilinadi (open redirect'ga qarshi). Yangi sahifa qo'shilsa — `NEXT_ROUTES` ga ham.
 */

const PUBLIC_ROUTES: RegExp[] = [
  /^\/(login|register|policy)?$/,
  /^\/verify\/[^/]{1,128}$/, // GRD-06: QR havolasi
  /^\/join\/[A-Za-z0-9_-]{1,64}$/, // sahifaning o'zi mehmonga "kirish/ro'yxat" ni ko'rsatadi
];

/** App.tsx marshrutlari bilan bir xil (faqat kirgandan keyin ochiladiganlari). */
const NEXT_ROUTES: RegExp[] = [
  /^\/(topics|labs|datasets|glossary|sections|reports|system-status|my-data|profile|my-scores|chat|rating)$/,
  /^\/topics\/[A-Z][0-9]{2}(\/quiz)?$/,
  /^\/labs\/[A-Z][0-9]{2}$/,
  /^\/datasets\/[a-z0-9_]{1,64}\/lab$/,
  /^\/sections\/\d{1,10}(\/(members|settings|windows|chat|gradebook|integrity|monitor))?$/,
  /^\/sections\/\d{1,10}\/preview\/labs\/[A-Z][0-9]{2}$/,
  /^\/sections\/\d{1,10}\/preview\/topics\/[A-Z][0-9]{2}\/quiz$/,
  /^\/join\/[A-Za-z0-9_-]{16,64}$/,
];

export function isPublicPath(path: string): boolean {
  return PUBLIC_ROUTES.some((re) => re.test(path));
}

/** Kirish/ro'yxatdan keyin qaytish manzili: faqat ichki yo'l (open redirect'ga qarshi). */
export function safeNext(raw: string | null): string | null {
  if (!raw || !raw.startsWith("/") || raw.startsWith("//") || raw.includes("\\")) return null;
  return NEXT_ROUTES.some((re) => re.test(raw)) ? raw : null;
}

export function nextParam(): string | null {
  return safeNext(new URLSearchParams(window.location.search).get("next"));
}

/** Login sahifasi, qaytish manzili bilan (`?next=`; `/` so'rov qatorida ruxsat — o'qilishi oson). */
export function loginUrl(path: string): string {
  return `/login?next=${encodeURIComponent(path).replace(/%2F/gi, "/")}`;
}

/** Vaqtlar Asia/Tashkent'da kk.oo.yyyy SS:DD (24 soat) ko'rsatiladi (SRS, UI-11 #355). */
const PARTS = new Intl.DateTimeFormat("en-GB", {
  timeZone: "Asia/Tashkent",
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
});

const UZ_DT_RE = /^(\d{2})\.(\d{2})\.(\d{4})\s+(\d{2}):(\d{2})$/;
const UZ_DATE_RE = /^(\d{2})\.(\d{2})\.(\d{4})$/;
const ISO_DATE_RE = /^(\d{4})-(\d{2})-(\d{2})$/;

export function showTime(iso: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  const map: Record<string, string> = {};
  for (const p of PARTS.formatToParts(d)) map[p.type] = p.value;
  const hour = map.hour === "24" ? "00" : map.hour;
  return `${map.day}.${map.month}.${map.year} ${hour}:${map.minute}`;
}

/** O'zbekcha `kk.oo.yyyy SS:DD` (24 soat, Asia/Tashkent) yoki ISO `YYYY-MM-DDTHH:MM` → ISO; bo'sh — null. */
export function localToIso(value: string): string | null {
  const trimmed = value.trim();
  if (!trimmed) return null;
  const uz = UZ_DT_RE.exec(trimmed);
  if (uz) {
    const [, dd, mm, yyyy, hh, min] = uz;
    const day = Number(dd);
    const month = Number(mm);
    const hour = Number(hh);
    const minute = Number(min);
    if (month < 1 || month > 12 || day < 1 || day > 31 || hour > 23 || minute > 59) return null;
    const d = new Date(`${yyyy}-${mm}-${dd}T${hh}:${min}:00+05:00`);
    if (Number.isNaN(d.getTime())) return null;
    if (showTime(d.toISOString()) !== `${dd}.${mm}.${yyyy} ${hh}:${min}`) return null;
    return d.toISOString();
  }
  const d = new Date(trimmed);
  return Number.isNaN(d.getTime()) ? null : d.toISOString();
}

/** O'zbekcha `kk.oo.yyyy` yoki `YYYY-MM-DD` → backend `YYYY-MM-DD`. */
export function uzDateToIso(value: string): string {
  const trimmed = value.trim();
  const uz = UZ_DATE_RE.exec(trimmed);
  if (uz) {
    const [, dd, mm, yyyy] = uz;
    return `${yyyy}-${mm}-${dd}`;
  }
  if (ISO_DATE_RE.test(trimmed)) return trimmed;
  return trimmed;
}

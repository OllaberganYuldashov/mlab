/**
 * ACC-03, ACC-04 (#605): `<input type="datetime-local">` (`YYYY-MM-DDTHH:mm`) va
 * ISO-8601 UTC (`...Z`) o'rtasida qat'iy `Asia/Tashkent` (`UTC+05:00`) konvertatsiyasi.
 * Host qurilma vaqt zonasidan qat'i nazar bir xil ishlaydi.
 */
const TASHKENT_PARTS = new Intl.DateTimeFormat("en-GB", {
  timeZone: "Asia/Tashkent",
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
});

const LOCAL_DT_RE = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?$/;

/** ISO-8601 (har qanday ofset) → `Asia/Tashkent` `YYYY-MM-DDTHH:mm`; yaroqsiz/bo'sh bo'lsa `""`. */
export function isoToTashkentLocal(iso: string | null | undefined): string {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  const map: Record<string, string> = {};
  for (const part of TASHKENT_PARTS.formatToParts(date)) {
    map[part.type] = part.value;
  }
  const hour = map.hour === "24" ? "00" : map.hour;
  return `${map.year}-${map.month}-${map.day}T${hour}:${map.minute}`;
}

/** `Asia/Tashkent` `YYYY-MM-DDTHH:mm[:ss]` → ISO-8601 UTC (`...Z`); noto'g'ri bo'lsa `null`. */
export function tashkentLocalToIso(localValue: string): string | null {
  const trimmed = localValue.trim();
  if (!trimmed) return null;
  const match = LOCAL_DT_RE.exec(trimmed);
  if (!match) return null;
  const [, yyyy, mm, dd, hh, min, ss] = match;
  const month = Number(mm);
  const day = Number(dd);
  const hour = Number(hh);
  const minute = Number(min);
  const second = ss ? Number(ss) : 0;
  if (
    month < 1 ||
    month > 12 ||
    day < 1 ||
    day > 31 ||
    hour > 23 ||
    minute > 59 ||
    second > 59
  ) {
    return null;
  }
  const date = new Date(
    `${yyyy}-${mm}-${dd}T${hh}:${min}:${ss ?? "00"}+05:00`,
  );
  if (Number.isNaN(date.getTime())) return null;
  if (
    isoToTashkentLocal(date.toISOString()) !== `${yyyy}-${mm}-${dd}T${hh}:${min}`
  ) {
    return null;
  }
  return date.toISOString();
}

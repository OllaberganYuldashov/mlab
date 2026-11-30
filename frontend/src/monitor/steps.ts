/**
 * MON-07: guruh grafigi — nechta talaba qaysi qadamda. Faqat snapshot ma'lumotidan (qo'shimcha so'rovsiz).
 * Topshirgan talaba alohida qatorda (qadami hisoblanmaydi); topshiriqda yo'q qadam (masalan, eski) — oxirida.
 */
import type { MonitorStep, MonitorTile } from "./live";

export const NOT_STARTED = "";
export const SUBMITTED = "*submitted";

export interface StepRow {
  key: string;
  title: string;
  count: number;
}

export function stepCounts(
  steps: MonitorStep[],
  tiles: MonitorTile[],
): StepRow[] {
  const counts = new Map<string, number>();
  for (const tile of tiles) {
    const key = tile.submitted ? SUBMITTED : tile.step;
    counts.set(key, (counts.get(key) ?? 0) + 1);
  }
  const known = new Set(steps.map((s) => s.key));
  const extra = [...counts.keys()].filter(
    (k) => k !== NOT_STARTED && k !== SUBMITTED && !known.has(k),
  );
  return [
    { key: NOT_STARTED, title: "", count: counts.get(NOT_STARTED) ?? 0 },
    ...steps.map((s) => ({
      key: s.key,
      title: s.title,
      count: counts.get(s.key) ?? 0,
    })),
    ...extra.map((k) => ({ key: k, title: k, count: counts.get(k) ?? 0 })),
    { key: SUBMITTED, title: "", count: counts.get(SUBMITTED) ?? 0 },
  ];
}

/**
 * Guruh reytingi (GAM-04..07; #609): `GET /api/sections/{id}/leaderboard` — davr, top-3, ±5 oyna.
 * Javobda faqat ko'rinadigan ism, XP va o'rin (maxfiylik — server, #578).
 */
import type { ApiSchema } from "../api";

export type Leaderboard = ApiSchema<"Leaderboard">;
export type LeaderboardPeriod = Leaderboard["period"];
export type LeaderboardRow = ApiSchema<"LeaderboardRow">;

export const PERIODS: readonly LeaderboardPeriod[] = ["week", "month", "semester"];

const MEDALS: Record<number, string> = { 1: "🥇", 2: "🥈", 3: "🥉" };

export function medal(rank: number): string | null {
  return MEDALS[rank] ?? null;
}

export function leaderboardUrl(sectionId: number, period: LeaderboardPeriod, around: boolean): string {
  return `/api/sections/${sectionId}/leaderboard?period=${period}${around ? "&around=me" : ""}`;
}

/** `2026-12-21` → `21.12.2026` (sana zonasiz — server Asia/Tashkent kunlari). */
function uzDate(iso: string): string {
  const [y, m, d] = iso.split("-");
  return `${d ?? ""}.${m ?? ""}.${y ?? ""}`;
}

export function windowLabel(startsOn: string, endsOn: string): string {
  return `${uzDate(startsOn)} – ${uzDate(endsOn)}`;
}

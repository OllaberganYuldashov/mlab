/**
 * MON-09 (#581, Variant B): jonli panel uchun sof mantiq — ustuvor saralash, 3 guruhga bo'lish,
 * holat va "Faqat onlayn" filtrlari, onlayn holat muddati, faoliyat matni va ochiq oynani tanlash.
 */
import type { ApiSchema } from "../api";
import { t, type MessageKey } from "../i18n";
import type { MonitorTile, PresenceEntry, TileColor } from "./live";

export type TopicRef = ApiSchema<"TopicRef">;

export interface WindowSummary {
  topic: TopicRef;
  state?: {
    status?: string;
    opens_at?: string | null;
    closes_at?: string | null;
  };
}

export interface PresenceRecord {
  entry: PresenceEntry;
  receivedAt: number;
}

export type PriorityGroupKey = "attention" | "active" | "rest";

export interface TileGroup {
  key: PriorityGroupKey;
  titleKey: MessageKey;
  tiles: MonitorTile[];
}

export interface TileFilters {
  status: TileColor | null;
  onlineOnly: boolean;
}

export interface StatusCounts {
  all: number;
  online: number;
  red: number;
  yellow: number;
  blue: number;
  gray: number;
  green: number;
}

/** Qat'iy ustuvorlik tartibi: yordam (red) -> qiynalmoqda (yellow) -> ishlayapti (blue) -> faol emas (gray) -> topshirdi (green). */
export const PRIORITY_COLORS: readonly TileColor[] = [
  "red",
  "yellow",
  "blue",
  "gray",
  "green",
];

const PRIORITY_RANK: Record<TileColor, number> = {
  red: 0,
  yellow: 1,
  blue: 2,
  gray: 3,
  green: 4,
};

export const DEFAULT_ONLINE_WINDOW_SECONDS = 60;

export function isEntryOnline(
  record: PresenceRecord | undefined,
  nowMs: number,
  windowSeconds = DEFAULT_ONLINE_WINDOW_SECONDS,
): boolean {
  if (!record || !record.entry.online) return false;
  return nowMs - record.receivedAt <= windowSeconds * 1000;
}

export function sortTiles(
  tiles: readonly MonitorTile[],
  presence?: ReadonlyMap<number, PresenceRecord>,
  nowMs = Date.now(),
  windowSeconds = DEFAULT_ONLINE_WINDOW_SECONDS,
): MonitorTile[] {
  return [...tiles].sort((a, b) => {
    const rankDiff = PRIORITY_RANK[a.color] - PRIORITY_RANK[b.color];
    if (rankDiff !== 0) return rankDiff;

    if (a.color === "red" && b.color === "red") {
      const aHasHelp = a.help_requested_at !== null;
      const bHasHelp = b.help_requested_at !== null;
      if (aHasHelp !== bHasHelp) return aHasHelp ? -1 : 1;
      if (a.help_requested_at && b.help_requested_at) {
        const helpDiff = a.help_requested_at.localeCompare(b.help_requested_at);
        if (helpDiff !== 0) return helpDiff;
      }
    }

    if (presence) {
      const aOnline = isEntryOnline(
        presence.get(a.student.id),
        nowMs,
        windowSeconds,
      );
      const bOnline = isEntryOnline(
        presence.get(b.student.id),
        nowMs,
        windowSeconds,
      );
      if (aOnline !== bOnline) return aOnline ? -1 : 1;
    }

    const nameDiff = a.student.full_name.localeCompare(
      b.student.full_name,
      "uz",
    );
    return nameDiff !== 0 ? nameDiff : a.student.id - b.student.id;
  });
}

export function filterTiles(
  tiles: readonly MonitorTile[],
  filters: TileFilters,
  presence: ReadonlyMap<number, PresenceRecord>,
  nowMs: number,
  windowSeconds = DEFAULT_ONLINE_WINDOW_SECONDS,
): MonitorTile[] {
  return tiles.filter((tile) => {
    if (
      filters.onlineOnly &&
      !isEntryOnline(presence.get(tile.student.id), nowMs, windowSeconds)
    ) {
      return false;
    }
    if (filters.status !== null && tile.color !== filters.status) return false;
    return true;
  });
}

export function countByColor(
  tiles: readonly MonitorTile[],
  onlineOnly: boolean,
  presence: ReadonlyMap<number, PresenceRecord>,
  nowMs: number,
  windowSeconds = DEFAULT_ONLINE_WINDOW_SECONDS,
): StatusCounts {
  const counts: StatusCounts = {
    all: 0,
    online: 0,
    red: 0,
    yellow: 0,
    blue: 0,
    gray: 0,
    green: 0,
  };
  for (const tile of tiles) {
    const online = isEntryOnline(
      presence.get(tile.student.id),
      nowMs,
      windowSeconds,
    );
    if (online) counts.online += 1;
    if (onlineOnly && !online) continue;
    counts.all += 1;
    counts[tile.color] += 1;
  }
  return counts;
}

const GROUP_META: readonly {
  key: PriorityGroupKey;
  titleKey: MessageKey;
  colors: readonly TileColor[];
}[] = [
  {
    key: "attention",
    titleKey: "monitor.group.attention",
    colors: ["red", "yellow"],
  },
  { key: "active", titleKey: "monitor.group.active", colors: ["blue"] },
  { key: "rest", titleKey: "monitor.group.rest", colors: ["gray", "green"] },
];

export function groupTiles(tiles: readonly MonitorTile[]): TileGroup[] {
  const groups: TileGroup[] = [];
  for (const meta of GROUP_META) {
    const items = tiles.filter((tile) => meta.colors.includes(tile.color));
    if (items.length > 0) {
      groups.push({ key: meta.key, titleKey: meta.titleKey, tiles: items });
    }
  }
  return groups;
}

export function formatActivity(
  entry: PresenceEntry | undefined,
  online: boolean,
): string {
  if (!online || !entry?.activity) return "";
  const { kind, topic, step } = entry.activity;
  const kindLabel = t(`monitor.activity.${kind}` as MessageKey);
  const head = topic ? `${kindLabel} ${topic}` : kindLabel;
  if (!step) return head;
  const stepLabel = /^\d+$/.test(step)
    ? t("monitor.activity.stepNum", { n: step })
    : step;
  return `${head} · ${stepLabel}`;
}

/** Ochiq oynali mavzuni avtomatik tanlaydi; ochiq oyna bo'lmasa birinchi mavzuni qaytaradi. */
export function pickInitialTopic(windows: readonly WindowSummary[]): string {
  const open = windows.find((w) => w.state?.status === "open");
  if (open) return open.topic.code;
  return windows[0]?.topic.code ?? "";
}

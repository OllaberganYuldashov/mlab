/** MON-04: yordam navbati tartibi — so'raganlar, birinchi so'ragan birinchi (plitkalardan, so'rovsiz). */
import type { MonitorTile } from "./live";

export function helpQueue(tiles: readonly MonitorTile[]): MonitorTile[] {
  return tiles
    .filter((tile) => tile.help_requested_at !== null)
    .sort((a, b) =>
      (a.help_requested_at ?? "").localeCompare(b.help_requested_at ?? ""),
    );
}

/**
 * Jonli monitoring (I4-04; MON-01, MON-06): snapshot `GET /api/sections/{id}/monitoring?topic=` va
 * `ws/sections/{id}/monitoring` dagi `monitor.tile` xabarlari (bitta talabaning yangi plitkasi).
 * Rang server soati bilan hisoblanadi va vaqt o'tishi bilan o'zgaradi (ko'k → sariq → kulrang), shuning uchun
 * ulanish bor paytda ham snapshot har `RESYNC_MS` da olinadi. Ulanish yo'q (Redis, proksi) — har `POLL_MS` da.
 */
import { api, type ApiResult, type ApiSchema } from "../api";

export type TileColor = ApiSchema<"ColorEnum">;
export type MonitorTile = ApiSchema<"MonitorTile">;
export type MonitorStep = ApiSchema<"MonitorStep">;
export type MonitorSnapshot = ApiSchema<"MonitorSnapshot">;
export type PresenceEntry = ApiSchema<"PresenceEntry">;
export type SectionPresence = ApiSchema<"SectionPresence">;

/** #596 (NFR-12): talaba laboratoriyani hali ochmagan bo'lsa (plitkada faollik yo'q) 404 yubormaymiz. */
export function tileHasActivity(
  tile: Pick<
    MonitorTile,
    "last_seen" | "step" | "variant" | "attempts" | "submitted"
  >,
): boolean {
  return Boolean(
    tile.last_seen ||
      tile.step ||
      tile.variant !== null ||
      tile.attempts > 0 ||
      tile.submitted,
  );
}

export interface SocketLike {
  onopen?: (() => void) | null;
  onmessage: ((event: { data: string }) => void) | null;
  onclose: (() => void) | null;
  close(): void;
}

/** MON-06: yangilanish ≤ 5 s — ulanish bo'lmaganda ham. */
export const POLL_MS = 5000;
export const RESYNC_MS = 30000;

export function getSnapshot(
  sectionId: number,
  topic: string,
): Promise<ApiResult<MonitorSnapshot>> {
  return api<MonitorSnapshot>(
    `/api/sections/${sectionId}/monitoring?topic=${encodeURIComponent(topic)}`,
  );
}

export function getPresence(
  sectionId: number,
): Promise<ApiResult<SectionPresence>> {
  return api<SectionPresence>(`/api/sections/${sectionId}/presence`);
}

function defaultSocket(sectionId: number): SocketLike | null {
  if (typeof WebSocket === "undefined") return null;
  const scheme = window.location.protocol === "https:" ? "wss" : "ws";
  return new WebSocket(
    `${scheme}://${window.location.host}/ws/sections/${sectionId}/monitoring`,
  ) as unknown as SocketLike;
}

/** Talaba plitkasini almashtiradi (tartib saqlanadi); ro'yxatda yo'q bo'lsa — oxiriga (yangi a'zo). */
export function mergeTile(
  tiles: MonitorTile[],
  tile: MonitorTile,
): MonitorTile[] {
  const index = tiles.findIndex((t) => t.student.id === tile.student.id);
  if (index < 0) return [...tiles, tile];
  return tiles.map((t, i) => (i === index ? tile : t));
}

/** Panelni kuzatadi; `stop()` ulanish va taymerni yopadi. Bir vaqtda bitta so'rov. */
export function watchMonitor(
  sectionId: number,
  topic: string,
  onTiles: (tiles: MonitorTile[], steps: MonitorStep[]) => void,
  options: {
    fetch?: (
      sectionId: number,
      topic: string,
    ) => Promise<ApiResult<MonitorSnapshot>>;
    fetchPresence?: (sectionId: number) => Promise<ApiResult<SectionPresence>>;
    socket?: (sectionId: number) => SocketLike | null;
    onConnection?: (live: boolean) => void;
    onError?: (failed: boolean) => void;
    onPresence?: (entries: PresenceEntry[], windowSeconds: number) => void;
    onPresenceChange?: (entry: PresenceEntry) => void;
  } = {},
): () => void {
  const fetchOne = options.fetch ?? getSnapshot;
  const fetchPresenceOne = options.fetchPresence ?? getPresence;
  let tiles: MonitorTile[] | null = null;
  let steps: MonitorStep[] = [];
  let socket: SocketLike | null = null;
  let stopped = false;
  let inFlight = false;
  let sinceSync = 0;

  const refresh = async () => {
    if (stopped || inFlight) return;
    inFlight = true;
    sinceSync = 0;
    try {
      const presenceTask = options.onPresence
        ? fetchPresenceOne(sectionId).catch(() => null)
        : Promise.resolve(null);
      const [res, presenceRes] = await Promise.all([
        fetchOne(sectionId, topic),
        presenceTask,
      ]);
      if (stopped) return;
      options.onError?.(!res.ok);
      if (res.ok) {
        tiles = res.data.tiles;
        steps = res.data.steps;
        onTiles(tiles, steps);
      }
      if (presenceRes?.ok && options.onPresence) {
        options.onPresence(
          presenceRes.data.students,
          presenceRes.data.online_window_seconds,
        );
      }
    } finally {
      inFlight = false;
    }
  };

  const connect = () => {
    socket = (options.socket ?? defaultSocket)(sectionId);
    if (!socket) {
      options.onConnection?.(false);
      return;
    }
    socket.onopen = () => {
      if (!stopped) options.onConnection?.(true);
    };
    socket.onmessage = (event) => {
      let message: {
        type?: string;
        topic?: string;
        tile?: MonitorTile;
        presence?: PresenceEntry;
      };
      try {
        message = JSON.parse(event.data) as typeof message;
      } catch {
        return; // Tushunarsiz xabar — e'tiborsiz (snapshot baribir keladi).
      }
      if (stopped) return;
      if (message.type === "presence.changed" && message.presence) {
        options.onPresenceChange?.(message.presence);
        return;
      }
      if (
        message.type !== "monitor.tile" ||
        message.topic !== topic ||
        !message.tile
      )
        return;
      if (tiles === null) return;
      tiles = mergeTile(tiles, message.tile);
      onTiles(tiles, steps);
    };
    // Uzilsa (server 15 daqiqada yopadi, Redis yo'q) — polling, keyingi taktda qayta ulanish.
    socket.onclose = () => {
      socket = null;
      if (!stopped) options.onConnection?.(false);
    };
  };

  const timer = setInterval(() => {
    sinceSync += POLL_MS;
    if (!socket) {
      connect();
      void refresh();
    } else if (sinceSync >= RESYNC_MS) void refresh();
  }, POLL_MS);
  connect();
  void refresh();

  return () => {
    if (stopped) return;
    stopped = true;
    clearInterval(timer);
    if (socket) {
      socket.onopen = null;
      socket.onclose = null;
      socket.close();
    }
  };
}

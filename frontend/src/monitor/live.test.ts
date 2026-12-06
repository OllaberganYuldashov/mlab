import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { ApiResult } from "../api";
import {
  type MonitorSnapshot,
  type MonitorTile,
  mergeTile,
  watchMonitor,
} from "./live";

function tile(id: number, patch: Partial<MonitorTile> = {}): MonitorTile {
  return {
    student: { id, full_name: `Talaba ${id}` },
    color: "blue",
    step: "s1",
    step_since: null,
    errors_on_step: 0,
    last_error: "",
    ai_requests: 0,
    last_seen: null,
    help_requested_at: null,
    level: null,
    variant: 3,
    attempts: 0,
    submitted: false,
    ...patch,
  };
}

function snapshot(tiles: MonitorTile[]): ApiResult<MonitorSnapshot> {
  return {
    ok: true,
    status: 200,
    data: {
      topic: "M07",
      server_time: "2026-12-01T05:00:00Z",
      steps: [],
      tiles,
    },
  };
}

function fakeSocket() {
  const sockets: {
    onopen: (() => void) | null;
    onmessage: ((e: { data: string }) => void) | null;
    onclose: (() => void) | null;
    closed: boolean;
    close: () => void;
  }[] = [];
  const factory = () => {
    const s = {
      onopen: null as (() => void) | null,
      onmessage: null as ((e: { data: string }) => void) | null,
      onclose: null as (() => void) | null,
      closed: false,
      close() {
        s.closed = true;
      },
    };
    sockets.push(s);
    return s;
  };
  return { sockets, factory };
}

beforeEach(() => vi.useFakeTimers());
afterEach(() => vi.useRealTimers());

describe("mergeTile (MON-06)", () => {
  it("bor talabani almashtiradi, tartib saqlanadi; yangisi oxiriga", () => {
    const list = [tile(1), tile(2)];
    expect(
      mergeTile(list, tile(2, { color: "red" })).map((t) => t.color),
    ).toEqual(["blue", "red"]);
    expect(mergeTile(list, tile(9)).map((t) => t.student.id)).toEqual([
      1, 2, 9,
    ]);
    expect(list[1]?.color).toBe("blue");
  });
});

describe("watchMonitor (MON-01, MON-06)", () => {
  it("snapshot, keyin WebSocket xabari faqat shu mavzu plitkasini yangilaydi", async () => {
    const fetch = vi.fn(async () => snapshot([tile(1), tile(2)]));
    const { sockets, factory } = fakeSocket();
    const seen: MonitorTile[][] = [];
    const stop = watchMonitor(5, "M07", (tiles) => seen.push(tiles), {
      fetch,
      socket: factory,
    });
    await vi.advanceTimersByTimeAsync(0);
    expect(fetch).toHaveBeenCalledWith(5, "M07");
    expect(seen.at(-1)?.map((t) => t.color)).toEqual(["blue", "blue"]);
    const ws = sockets[0];
    ws?.onmessage?.({
      data: JSON.stringify({
        type: "monitor.tile",
        topic: "M01",
        tile: tile(1, { color: "red" }),
      }),
    });
    ws?.onmessage?.({ data: "buzuq" });
    expect(seen).toHaveLength(1);
    ws?.onmessage?.({
      data: JSON.stringify({
        type: "monitor.tile",
        topic: "M07",
        tile: tile(1, { color: "red" }),
      }),
    });
    expect(seen.at(-1)?.map((t) => t.color)).toEqual(["red", "blue"]);
    stop();
    expect(ws?.closed).toBe(true);
  });

  it("ulanish bor — snapshot sekin (rang vaqtga bog'liq); uzilsa — 5 s polling va qayta ulanish", async () => {
    const fetch = vi.fn(async () => snapshot([tile(1)]));
    const { sockets, factory } = fakeSocket();
    const onState = vi.fn();
    const stop = watchMonitor(5, "M07", () => undefined, {
      fetch,
      socket: factory,
      onConnection: onState,
    });
    await vi.advanceTimersByTimeAsync(0);
    // NFR-12: ulanish ochilmasdan live=true bo'lmaydi; faqat onopen da true.
    expect(onState).not.toHaveBeenCalledWith(true);
    sockets[0]?.onopen?.();
    expect(onState).toHaveBeenLastCalledWith(true);
    await vi.advanceTimersByTimeAsync(5000);
    expect(fetch).toHaveBeenCalledTimes(1);
    await vi.advanceTimersByTimeAsync(25000);
    expect(fetch).toHaveBeenCalledTimes(2);
    sockets[0]?.onclose?.();
    expect(onState).toHaveBeenLastCalledWith(false);
    await vi.advanceTimersByTimeAsync(5000);
    expect(fetch).toHaveBeenCalledTimes(3);
    expect(sockets).toHaveLength(2);
    stop();
    await vi.advanceTimersByTimeAsync(60000);
    expect(fetch).toHaveBeenCalledTimes(3);
  });

  it("WebSocket yo'q (Redis/proksi) — faqat REST polling; xato javob jim o'tkaziladi", async () => {
    const fetch = vi
      .fn<() => Promise<ApiResult<MonitorSnapshot>>>()
      .mockResolvedValueOnce({
        ok: false,
        status: 500,
        data: {} as MonitorSnapshot,
      })
      .mockResolvedValue(snapshot([tile(4)]));
    const seen: MonitorTile[][] = [];
    const onError = vi.fn();
    const stop = watchMonitor(5, "M07", (t) => seen.push(t), {
      fetch,
      socket: () => null,
      onError,
    });
    await vi.advanceTimersByTimeAsync(0);
    expect(seen).toHaveLength(0);
    expect(onError).toHaveBeenCalledWith(true);
    await vi.advanceTimersByTimeAsync(5000);
    expect(seen.at(-1)?.[0]?.student.id).toBe(4);
    expect(onError).toHaveBeenLastCalledWith(false);
    stop();
  });
});

/** #582 (MON-10): talaba sahifasi faoliyat kontekstini `POST /api/me/presence` ga yuboradi. */
import { renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { mockApi } from "../test-utils";
import { HEARTBEAT_MS, usePresence } from "./presence";

beforeEach(() => vi.useFakeTimers());
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

const posts = (calls: { path: string; method: string; body?: unknown }[]) =>
  calls
    .filter((c) => c.method === "POST" && c.path === "/api/me/presence")
    .map((c) => c.body);

describe("usePresence (#582)", () => {
  it("ochilganda, kontekst o'zgarganda va har HEARTBEAT_MS da yuboradi", async () => {
    const calls = mockApi({ "POST /api/me/presence": () => ({ status: 204 }) });
    const { rerender, unmount } = renderHook(
      ({ step }: { step: string }) =>
        usePresence({ kind: "lecture", topic: "M01", step }),
      { initialProps: { step: "1" } },
    );
    await vi.advanceTimersByTimeAsync(0);
    expect(posts(calls)).toEqual([
      { kind: "lecture", topic: "M01", step: "1" },
    ]);
    rerender({ step: "2" });
    await vi.advanceTimersByTimeAsync(0);
    expect(posts(calls).at(-1)).toEqual({
      kind: "lecture",
      topic: "M01",
      step: "2",
    });
    await vi.advanceTimersByTimeAsync(HEARTBEAT_MS);
    expect(posts(calls)).toHaveLength(3);
    unmount();
    await vi.advanceTimersByTimeAsync(HEARTBEAT_MS * 2);
    expect(posts(calls)).toHaveLength(3);
  });

  it("null — hech narsa yubormaydi; yashirin tabda heartbeat o'tkaziladi; xato sahifani buzmaydi", async () => {
    const calls = mockApi({ "POST /api/me/presence": () => ({ status: 403 }) });
    const { rerender } = renderHook(
      ({ ctx }: { ctx: Parameters<typeof usePresence>[0] }) => usePresence(ctx),
      { initialProps: { ctx: null as Parameters<typeof usePresence>[0] } },
    );
    await vi.advanceTimersByTimeAsync(HEARTBEAT_MS);
    expect(posts(calls)).toEqual([]);
    rerender({ ctx: { kind: "quiz", topic: "M02" } });
    await vi.advanceTimersByTimeAsync(0);
    expect(posts(calls)).toEqual([{ kind: "quiz", topic: "M02" }]);
    const spy = vi
      .spyOn(document, "visibilityState", "get")
      .mockReturnValue("hidden");
    await vi.advanceTimersByTimeAsync(HEARTBEAT_MS);
    expect(posts(calls)).toHaveLength(1);
    spy.mockRestore();
  });
});

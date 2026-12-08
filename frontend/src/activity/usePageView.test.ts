import { act, cleanup, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { mockApi } from "../test-utils";
import { ACTIVITY_HEARTBEAT_MS, usePageView } from "./usePageView";

function setVisibility(state: DocumentVisibilityState): void {
  Object.defineProperty(document, "visibilityState", {
    configurable: true,
    get: () => state,
  });
}

describe("RPT-03: usePageView", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    document.cookie = "csrftoken=test-csrf";
    setVisibility("visible");
  });

  afterEach(() => {
    cleanup();
    vi.useRealTimers();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
    setVisibility("visible");
  });

  it("kirgan foydalanuvchida boshlang'ich render va route o'zgarishida so'rov satrisiz POST yuboradi", async () => {
    const calls = mockApi({
      "POST /api/me/activity": () => ({ status: 204 }),
    });

    const { rerender } = renderHook(
      ({ path, enabled }) => usePageView(path, enabled),
      { initialProps: { path: "/topics/M01?foo=1&secret=abc#step-2", enabled: true } },
    );

    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    expect(calls).toHaveLength(1);
    expect(calls[0]).toMatchObject({
      method: "POST",
      path: "/api/me/activity",
      body: { path: "/topics/M01" },
    });

    // Faqat query o'zgarsa qayta yubormaydi
    rerender({ path: "/topics/M01?foo=2", enabled: true });
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    expect(calls).toHaveLength(1);

    // Yangi route — bitta yangi so'rov
    rerender({ path: "/labs/M01?tab=2", enabled: true });
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    expect(calls).toHaveLength(2);
    expect(calls[1]).toMatchObject({
      method: "POST",
      path: "/api/me/activity",
      body: { path: "/labs/M01" },
    });
  });

  it("ko'rinib turgan tabda har 60 soniyada joriy yo'l bilan qayta yuboradi", async () => {
    const calls = mockApi({
      "POST /api/me/activity": () => ({ status: 204 }),
    });

    renderHook(() => usePageView("/labs/M02", true));
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    expect(calls).toHaveLength(1);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(ACTIVITY_HEARTBEAT_MS - 1);
    });
    expect(calls).toHaveLength(1);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(1);
    });
    expect(calls).toHaveLength(2);
    expect(calls[1]?.body).toEqual({ path: "/labs/M02" });

    await act(async () => {
      await vi.advanceTimersByTimeAsync(ACTIVITY_HEARTBEAT_MS);
    });
    expect(calls).toHaveLength(3);
  });

  it("yashirin tabda route o'zgarishida ham, intervalda ham yubormaydi; yana ko'ringanda davom etadi", async () => {
    setVisibility("hidden");
    const calls = mockApi({
      "POST /api/me/activity": () => ({ status: 204 }),
    });

    const { rerender } = renderHook(
      ({ path }) => usePageView(path, true),
      { initialProps: { path: "/topics" } },
    );

    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    expect(calls).toHaveLength(0);

    rerender({ path: "/datasets" });
    await act(async () => {
      await vi.advanceTimersByTimeAsync(ACTIVITY_HEARTBEAT_MS * 2);
    });
    expect(calls).toHaveLength(0);

    // Tab yana ko'rinadigan bo'lganda interval normal davom etadi
    setVisibility("visible");
    document.dispatchEvent(new Event("visibilitychange"));
    await act(async () => {
      await vi.advanceTimersByTimeAsync(ACTIVITY_HEARTBEAT_MS);
    });
    expect(calls).toHaveLength(1);
    expect(calls[0]?.body).toEqual({ path: "/datasets" });
  });

  it("429, 500 va tarmoq xatosida exception chiqarmaydi va console.error yozmaydi", async () => {
    const errorSpy = vi.spyOn(console, "error").mockImplementation(() => {});

    // 429 Too Many Requests
    mockApi({
      "POST /api/me/activity": () => ({ status: 429, body: { detail: "rate limit" } }),
    });
    const first = renderHook(() => usePageView("/topics", true));
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    first.unmount();

    // 500 Server Error
    mockApi({
      "POST /api/me/activity": () => ({ status: 500, body: { detail: "error" } }),
    });
    const second = renderHook(() => usePageView("/datasets", true));
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    second.unmount();

    // Tarmoq reject
    vi.stubGlobal("fetch", vi.fn(() => Promise.reject(new Error("offline"))));
    const third = renderHook(() => usePageView("/glossary", true));
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    third.unmount();

    expect(errorSpy).not.toHaveBeenCalled();
  });

  it("chiqqan foydalanuvchida (enabled=false) so'rov yubormaydi va interval ishlamaydi", async () => {
    const calls = mockApi({
      "POST /api/me/activity": () => ({ status: 204 }),
    });

    const { rerender } = renderHook(
      ({ path, enabled }) => usePageView(path, enabled),
      { initialProps: { path: "/login", enabled: false } },
    );

    await act(async () => {
      await vi.advanceTimersByTimeAsync(ACTIVITY_HEARTBEAT_MS * 3);
    });
    rerender({ path: "/register", enabled: false });
    await act(async () => {
      await vi.advanceTimersByTimeAsync(ACTIVITY_HEARTBEAT_MS);
    });
    expect(calls).toHaveLength(0);
  });

  it("unmount va chiqishda interval tozalanadi, bo'sh yo'l '/' ga normallashtiriladi", async () => {
    const calls = mockApi({
      "POST /api/me/activity": () => ({ status: 204 }),
    });

    const mounted = renderHook(
      ({ path, enabled }) => usePageView(path, enabled),
      { initialProps: { path: "", enabled: true } },
    );

    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    expect(calls).toHaveLength(1);
    expect(calls[0]?.body).toEqual({ path: "/" });

    // Logout (enabled -> false) intervalni to'xtatadi
    mounted.rerender({ path: "/topics", enabled: false });
    await act(async () => {
      await vi.advanceTimersByTimeAsync(ACTIVITY_HEARTBEAT_MS * 2);
    });
    expect(calls).toHaveLength(1);

    // Qayta yoqib unmount qilish ham intervalni tozalaydi
    mounted.rerender({ path: "/topics", enabled: true });
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    expect(calls).toHaveLength(2);

    mounted.unmount();
    await act(async () => {
      await vi.advanceTimersByTimeAsync(ACTIVITY_HEARTBEAT_MS * 3);
    });
    expect(calls).toHaveLength(2);
  });
});

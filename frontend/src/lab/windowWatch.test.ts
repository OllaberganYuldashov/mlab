import { describe, expect, it, vi } from "vitest";
import { type LabPolicy, POLL_MS, watchLabWindow } from "./windowWatch";
import type { StudentWsMessage } from "../ws/studentSocket";

function setup(policies: (LabPolicy | null)[], closed = true) {
  let listener: ((m: StudentWsMessage) => void) | null = null;
  const ticks: (() => void)[] = [];
  const onClosing = vi.fn();
  const onOpened = vi.fn();
  const fetchPolicy = vi.fn(async () => policies.shift() ?? null);
  const state = { closed };
  const stop = watchLabWindow(
    "M01",
    { isClosed: () => state.closed, onClosing, onOpened },
    {
      fetchPolicy,
      subscribe: (fn) => {
        listener = fn;
        return () => {
          listener = null;
        };
      },
      every: (fn, ms) => {
        expect(ms).toBe(POLL_MS);
        ticks.push(fn);
        return () => ticks.splice(0);
      },
    },
  );
  const flush = () => new Promise((r) => setTimeout(r, 0));
  return {
    send: (m: StudentWsMessage) => listener?.(m),
    tick: () => ticks.forEach((fn) => fn()),
    hasListener: () => listener !== null,
    onClosing,
    onOpened,
    fetchPolicy,
    state,
    stop,
    flush,
  };
}

describe("watchLabWindow (#594, ACC-06)", () => {
  it("shu mavzuning window.changed hodisasi: avval flush, keyin ochiq bo'lsa onOpened", async () => {
    const h = setup(["late"]);
    h.send({ type: "window.changed", topic: "M02" });
    h.send({ type: "chat.message", topic: "M01" });
    expect(h.onClosing).not.toHaveBeenCalled();
    h.send({ type: "window.changed", topic: "M01" });
    expect(h.onClosing).toHaveBeenCalledTimes(1);
    await h.flush();
    expect(h.fetchPolicy).toHaveBeenCalledWith("M01");
    expect(h.onOpened).toHaveBeenCalledWith("late");
  });

  it("hali yopiq yoki tarmoq xatosi — onOpened chaqirilmaydi", async () => {
    const h = setup(["closed", null]);
    h.send({ type: "window.changed", topic: "M01" });
    await h.flush();
    h.tick();
    await h.flush();
    expect(h.fetchPolicy).toHaveBeenCalledTimes(2);
    expect(h.onOpened).not.toHaveBeenCalled();
  });

  it("davriy tekshiruv faqat yopiq holatda so'raydi; ochiq bo'lsa onOpened", async () => {
    const h = setup(["on_time"], false);
    h.tick();
    await h.flush();
    expect(h.fetchPolicy).not.toHaveBeenCalled();
    h.state.closed = true;
    h.tick();
    await h.flush();
    expect(h.onOpened).toHaveBeenCalledWith("on_time");
  });

  it("javob kelguncha boshqa yo'l bilan ochilgan bo'lsa — takror onOpened yo'q; stop() obunani bekor qiladi", async () => {
    const h = setup(["on_time"]);
    h.send({ type: "window.changed", topic: "M01" });
    h.state.closed = false;
    await h.flush();
    expect(h.onOpened).not.toHaveBeenCalled();
    h.stop();
    expect(h.hasListener()).toBe(false);
  });
});

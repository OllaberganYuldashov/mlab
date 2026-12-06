import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  isStudentSocketOpen,
  resetStudentSocket,
  subscribeStudentSocket,
} from "./studentSocket";

class FakeWs {
  static instances: FakeWs[] = [];
  url: string;
  onopen: (() => void) | null = null;
  onmessage: ((e: { data: string }) => void) | null = null;
  onclose: (() => void) | null = null;
  closed = false;

  constructor(url: string) {
    this.url = url;
    FakeWs.instances.push(this);
  }

  close() {
    this.closed = true;
  }
}

beforeEach(() => {
  FakeWs.instances = [];
  vi.stubGlobal("WebSocket", FakeWs);
  resetStudentSocket();
});

afterEach(() => {
  resetStudentSocket();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("NFR-01 / NFR-12: umumiy /ws/student menejeri (#449)", () => {
  it("bir nechta tinglovchi bitta WebSocket ulanishini bo'lishadi va oxirgisi chiqqanda yopiladi", () => {
    const a = vi.fn();
    const b = vi.fn();
    const stateA = vi.fn();

    const unsubA = subscribeStudentSocket(a, stateA);
    const unsubB = subscribeStudentSocket(b);

    expect(FakeWs.instances).toHaveLength(1);
    expect(FakeWs.instances[0]?.url).toMatch(/\/ws\/student$/);
    expect(isStudentSocketOpen()).toBe(false);
    expect(stateA).toHaveBeenLastCalledWith(false);

    FakeWs.instances[0]?.onopen?.();
    expect(isStudentSocketOpen()).toBe(true);
    expect(stateA).toHaveBeenLastCalledWith(true);

    // Buzuq JSON va primitiv qiymat e'tiborsiz
    FakeWs.instances[0]?.onmessage?.({ data: "buzuq" });
    FakeWs.instances[0]?.onmessage?.({ data: "123" });
    expect(a).not.toHaveBeenCalled();
    expect(b).not.toHaveBeenCalled();

    // Haqiqiy xabar barcha obunachilarga yetadi
    const payload = { type: "window.changed", topic: "M01" };
    FakeWs.instances[0]?.onmessage?.({ data: JSON.stringify(payload) });
    expect(a).toHaveBeenCalledWith(payload);
    expect(b).toHaveBeenCalledWith(payload);

    // Bitta obunachi chiqsa ulanish ochiq qoladi
    unsubA();
    expect(FakeWs.instances[0]?.closed).toBe(false);
    expect(isStudentSocketOpen()).toBe(true);

    // Oxirgi obunachi chiqsa ulanish yopiladi
    unsubB();
    expect(FakeWs.instances[0]?.closed).toBe(true);
    expect(isStudentSocketOpen()).toBe(false);
  });

  it("uzilsa eksponensial backoff bilan qayta ulanadi va onopen backoff ni tiklaydi", () => {
    vi.useFakeTimers();
    const onState = vi.fn();
    const unsub = subscribeStudentSocket(vi.fn(), onState);
    expect(FakeWs.instances).toHaveLength(1);

    // 1-uzilish -> 1000 ms
    FakeWs.instances[0]?.onclose?.();
    expect(isStudentSocketOpen()).toBe(false);
    vi.advanceTimersByTime(999);
    expect(FakeWs.instances).toHaveLength(1);
    vi.advanceTimersByTime(1);
    expect(FakeWs.instances).toHaveLength(2);

    // 2-uzilish (onopen siz) -> 2000 ms
    FakeWs.instances[1]?.onclose?.();
    vi.advanceTimersByTime(1999);
    expect(FakeWs.instances).toHaveLength(2);
    vi.advanceTimersByTime(1);
    expect(FakeWs.instances).toHaveLength(3);

    // onopen -> backoff 1000 ms ga qaytadi
    FakeWs.instances[2]?.onopen?.();
    expect(onState).toHaveBeenLastCalledWith(true);
    FakeWs.instances[2]?.onclose?.();
    vi.advanceTimersByTime(1000);
    expect(FakeWs.instances).toHaveLength(4);

    // Unsubscribe taymerni bekor qiladi
    FakeWs.instances[3]?.onclose?.();
    unsub();
    vi.advanceTimersByTime(60_000);
    expect(FakeWs.instances).toHaveLength(4);
  });

  it("WebSocket mavjud bo'lmagan muhitda xatosiz ishlaydi", () => {
    vi.stubGlobal("WebSocket", undefined);
    const onState = vi.fn();
    const unsub = subscribeStudentSocket(vi.fn(), onState);
    expect(isStudentSocketOpen()).toBe(false);
    expect(onState).toHaveBeenCalledWith(false);
    unsub();
  });
});

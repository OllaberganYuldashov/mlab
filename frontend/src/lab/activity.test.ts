import {
  type Mock,
  afterEach,
  beforeEach,
  describe,
  expect,
  it,
  vi,
} from "vitest";
import {
  Activity,
  DEBOUNCE_MS,
  HEARTBEAT_MS,
  currentStep,
  sendActivity,
  type Send,
  shortError,
} from "./activity";
import type { CheckResult } from "./checker";

const steps = [{ key: "s1" }, { key: "s2" }, { key: "s3" }];

function result(
  tests: [string, boolean][],
  status: CheckResult["status"] = "ok",
): CheckResult {
  return {
    status,
    error: null,
    stdout: "",
    tests: tests.map(([step, passed]) => ({
      step,
      name: "t",
      passed,
      message: "",
      ms: 1,
    })),
  };
}

describe("joriy qadam (MON-02)", () => {
  it("tekshirishdan oldin — birinchi qadam; qadam yo'q — null", () => {
    expect(currentStep(steps, null)).toBe("s1");
    expect(currentStep([], null)).toBeNull();
  });

  it("to'liq o'tmagan birinchi qadam; hammasi o'tsa — oxirgisi", () => {
    expect(
      currentStep(
        steps,
        result([
          ["s1", true],
          ["s2", false],
          ["s3", true],
        ]),
      ),
    ).toBe("s2");
    expect(
      currentStep(
        steps,
        result([
          ["s1", true],
          ["s2", true],
        ]),
      ),
    ).toBe("s3");
    expect(
      currentStep(
        steps,
        result([
          ["s1", true],
          ["s2", true],
          ["s3", true],
        ]),
      ),
    ).toBe("s3");
  });

  it("kod xatosi yoki vaqt tugashi — qadam oldinga siljimaydi", () => {
    expect(currentStep(steps, result([["s1", true]], "timeout"))).toBe("s1");
  });
});

describe("xato matni", () => {
  it("traceback'ning oxirgi qatori, 300 belgigacha", () => {
    expect(
      shortError("Traceback:\n  File \"x\"\nNameError: name 'a'\n\n"),
    ).toBe("NameError: name 'a'");
    expect(Array.from(shortError("oʻ".repeat(400))).length).toBe(300);
    expect(shortError("  \n ")).toBe("");
  });
});

describe("Activity (MON-06)", () => {
  let send: Mock<Send>;
  let shown: boolean;
  let activity: Activity;

  beforeEach(() => {
    vi.useFakeTimers();
    send = vi.fn<Send>();
    shown = true;
    activity = new Activity("M01", send, () => shown);
  });
  afterEach(() => {
    activity.stop();
    vi.useRealTimers();
  });

  it("ochilganda darhol heartbeat", () => {
    activity.start();
    expect(send).toHaveBeenCalledWith("M01", {});
  });

  it("qadam va xatolar debounce bilan bitta so'rovga yig'iladi", () => {
    activity.step("s1");
    activity.error("A: 1");
    activity.error("B: 2");
    expect(send).not.toHaveBeenCalled();
    vi.advanceTimersByTime(DEBOUNCE_MS);
    expect(send.mock.calls).toEqual([["M01", { step: "s1", error: "B: 2" }]]);
    activity.step("s1"); // o'sha qadam — qayta yuborilmaydi
    vi.advanceTimersByTime(DEBOUNCE_MS);
    expect(send).toHaveBeenCalledTimes(1);
  });

  it("#565: xatosiz ishga tushirish ok yuboradi va kutilayotgan xatoni bekor qiladi", () => {
    activity.error("NameError: x");
    activity.ok();
    vi.advanceTimersByTime(DEBOUNCE_MS);
    expect(send.mock.calls).toEqual([["M01", { ok: true }]]);
    activity.ok();
    activity.error("ValueError: y"); // keyingi xato ok'ni bekor qiladi
    vi.advanceTimersByTime(DEBOUNCE_MS);
    expect(send.mock.calls[1]).toEqual(["M01", { error: "ValueError: y" }]);
  });

  it("heartbeat faqat ko'rinib turganda va oraliqda boshqa xabar bo'lmasa", () => {
    activity.start();
    activity.tick(Date.now() + 1000);
    expect(send).toHaveBeenCalledTimes(1);
    activity.tick(Date.now() + HEARTBEAT_MS);
    expect(send).toHaveBeenCalledTimes(2);
    shown = false;
    activity.tick(Date.now() + 3 * HEARTBEAT_MS);
    expect(send).toHaveBeenCalledTimes(2);
  });

  it("to'xtatilgach hech narsa yuborilmaydi", () => {
    activity.step("s2");
    activity.stop();
    vi.advanceTimersByTime(DEBOUNCE_MS);
    activity.tick(Date.now() + HEARTBEAT_MS);
    expect(send).not.toHaveBeenCalled();
  });
});

describe("sendActivity", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("POST /activity, tarmoq xatosi jim", async () => {
    document.cookie = "csrftoken=t";
    const fetch = vi.fn().mockRejectedValue(new Error("offline"));
    vi.stubGlobal("fetch", fetch);
    sendActivity("M01", { step: "s1" });
    await vi.waitFor(() => expect(fetch).toHaveBeenCalled());
    const [url, init] = fetch.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/labs/M01/activity");
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body as string)).toEqual({ step: "s1" });
  });
});

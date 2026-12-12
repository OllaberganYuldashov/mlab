/**
 * Laboratoriyadagi faollik (I4-02; MON-02, MON-06). Server: `POST /api/labs/{code}/activity` (204).
 *
 * - Heartbeat — har 15 s, faqat sahifa ko'rinib turganda va shu oraliqda boshqa xabar ketmagan bo'lsa.
 * - Qadam va xato — 1 s debounce bilan bitta so'rovga yig'iladi (ketma-ket xatolar serverni bosmaydi).
 * - Faqat matn va holat yuboriladi (kod emas — AGR-03); xato — traceback'ning oxirgi qatori.
 * - Xatosiz ishga tushirish — `ok: true` (#565): plitkadagi "oxirgi xato" tozalanadi.
 * - Tarmoq yoki server xatosi jim: monitoring laboratoriya ishini hech qachon buzmaydi.
 */
import { api, type ApiSchema } from "../api";
import type { CheckResult } from "./checker";

export const HEARTBEAT_MS = 15_000;
export const DEBOUNCE_MS = 1_000;
const ERROR_MAX = 300;

export type ActivityPayload = ApiSchema<"ActivityInRequest">;

export type Send = (code: string, payload: ActivityPayload) => void;

export const sendActivity: Send = (code, payload) => {
  void api(`/api/labs/${encodeURIComponent(code)}/activity`, {
    method: "POST",
    body: payload,
  }).catch(() => undefined);
};

/** Traceback'ning oxirgi bo'sh bo'lmagan qatori ("NameError: ..."), 300 belgigacha (kod nuqtalari). */
export function shortError(text: string): string {
  const lines = text.split("\n").map((l) => l.trim());
  const last = lines.filter((l) => l.length > 0).pop() ?? "";
  return Array.from(last).slice(0, ERROR_MAX).join("");
}

/**
 * Talabaning joriy qadami: tartib bo'yicha ko'rinadigan testlari to'liq o'tmagan birinchi qadam;
 * hammasi o'tgan bo'lsa — oxirgisi. "Tekshirish"dan oldin — birinchi qadam.
 */
export function currentStep(
  steps: readonly { key: string }[],
  result: CheckResult | null,
): string | null {
  if (steps.length === 0) return null;
  const tests = result?.status === "ok" ? result.tests : [];
  for (const { key } of steps) {
    const own = tests.filter((x) => x.step === key);
    if (own.length === 0 || own.some((x) => !x.passed)) return key;
  }
  return steps[steps.length - 1]?.key ?? null;
}

function visible(): boolean {
  return (
    typeof document === "undefined" || document.visibilityState !== "hidden"
  );
}

export class Activity {
  private pending: ActivityPayload | null = null;
  private timer: ReturnType<typeof setTimeout> | null = null;
  private lastSentAt = Number.NEGATIVE_INFINITY;
  private sentStep: string | null = null;
  private stopped = false;

  constructor(
    private readonly code: string,
    private readonly send: Send = sendActivity,
    private readonly isVisible: () => boolean = visible,
  ) {}

  /** Laboratoriya ochildi — darhol "onlayn". */
  start(): void {
    this.flush({});
  }

  step(key: string): void {
    if (key === (this.pending?.step ?? this.sentStep)) return;
    this.queue({ step: key });
  }

  error(text: string): void {
    const error = shortError(text);
    if (error) this.queue({ error, ok: undefined });
  }

  /** #565: katak yoki "Tekshirish" xatosiz tugadi — kutilayotgan xato ham bekor bo'ladi. */
  ok(): void {
    if (this.pending?.ok) return;
    this.queue({ ok: true, error: undefined });
  }

  /** Har HEARTBEAT_MS da chaqiriladi (LabPage). */
  tick(now: number = Date.now()): void {
    if (this.stopped || this.pending || !this.isVisible()) return;
    if (now - this.lastSentAt >= HEARTBEAT_MS - DEBOUNCE_MS)
      this.flush({}, now);
  }

  stop(): void {
    this.stopped = true;
    if (this.timer) clearTimeout(this.timer);
    this.timer = null;
    this.pending = null;
  }

  private queue(part: ActivityPayload): void {
    if (this.stopped) return;
    const merged: ActivityPayload = { ...this.pending, ...part };
    if (merged.error === undefined) delete merged.error;
    if (merged.ok === undefined) delete merged.ok;
    this.pending = merged;
    this.timer ??= setTimeout(() => {
      this.timer = null;
      const payload = this.pending ?? {};
      this.pending = null;
      this.flush(payload);
    }, DEBOUNCE_MS);
  }

  private flush(payload: ActivityPayload, now: number = Date.now()): void {
    if (this.stopped) return;
    if (payload.step) this.sentStep = payload.step;
    this.lastSentAt = now;
    this.send(this.code, payload);
  }
}

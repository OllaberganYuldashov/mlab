/** #764 (COM-09): chiqishda foydalanuvchining hamma kaliti o'chadi; kalitlar bitta ro'yxatda. */
import { readdirSync, readFileSync } from "node:fs";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { consumePendingChatCode, sendCodeToLab } from "./chat/chatToLab";
import { readSeenMap, writeSeenMap } from "./chat/chat";
import { clearLabDrafts, clearLabDraftsUnlessOwner, keepDraftsFor } from "./lab/autosave";
import { CHAT_SEEN_PREFIX, TASK_COLLAPSED_KEY, THEME_STORAGE_KEY } from "./storageKeys";

const SEEN = `${CHAT_SEEN_PREFIX}/api/chat/1`;

function leaveChatTraces(): void {
  sendCodeToLab({ code: "begona = 1", authorRole: "student" });
  writeSeenMap(SEEN, { section: 7 });
}

function clear(): void {
  window.localStorage.clear();
  window.sessionStorage.clear();
}

beforeEach(clear);
afterEach(() => {
  vi.restoreAllMocks();
  clear();
});

describe("umumiy kompyuter: chat izlari (#764)", () => {
  it("chiqishda kutilayotgan kod va o'qilgan xabarlar holati o'chadi", () => {
    leaveChatTraces();
    clearLabDrafts();
    expect(consumePendingChatCode()).toBeNull();
    expect(readSeenMap(SEEN)).toEqual({});
    expect(window.localStorage).toHaveLength(0);
    expect(window.sessionStorage).toHaveLength(0);
  });

  it("sessiyasi tugagan o'sha foydalanuvchi qaytsa — qoladi, boshqasi kirsa — o'chadi", () => {
    leaveChatTraces();
    keepDraftsFor("111111111111");
    clearLabDraftsUnlessOwner("111111111111");
    expect(readSeenMap(SEEN)).toEqual({ section: 7 });
    expect(consumePendingChatCode()?.code).toBe("begona = 1");

    leaveChatTraces();
    keepDraftsFor("111111111111");
    clearLabDraftsUnlessOwner("222222222222");
    expect(readSeenMap(SEEN)).toEqual({});
    expect(consumePendingChatCode()).toBeNull();
  });

  it("qurilma sozlamalari qoladi", () => {
    window.localStorage.setItem(THEME_STORAGE_KEY, "dark");
    window.localStorage.setItem(TASK_COLLAPSED_KEY, "1");
    clearLabDrafts();
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe("dark");
    expect(window.localStorage.getItem(TASK_COLLAPSED_KEY)).toBe("1");
  });

  it("localStorage bloklangan bo'lsa ham sessionStorage tozalanadi", () => {
    leaveChatTraces();
    vi.spyOn(window, "localStorage", "get").mockImplementation(() => {
      throw new DOMException("blocked", "SecurityError");
    });
    clearLabDrafts();
    expect(consumePendingChatCode()).toBeNull();
  });
});

describe("kalitlar ro'yxati bir joyda", () => {
  // Xotira kaliti bo'lmagan `mlab` nomlari: hodisalar va BroadcastChannel.
  const NOT_STORAGE = new Set(["mlab:session-expired", "mlab:navigate", "mlab-chat-to-lab"]);
  const PY_MODULE = /^mlab\.(py|ts|load\()/; // `mlab` Python moduli haqidagi matnlar

  it("`mlab` bilan boshlanadigan kalit faqat storageKeys.ts da yoziladi", () => {
    const files = (readdirSync("src", { recursive: true }) as string[]).filter(
      (f) => /\.tsx?$/.test(f) && !/\.(test|d)\.tsx?$/.test(f) && f !== "storageKeys.ts",
    );
    expect(files.length).toBeGreaterThan(50);
    const stray = files.flatMap((f) =>
      [...(readFileSync(`src/${f}`, "utf-8") as string).matchAll(/["'`](mlab[:.-][^"'`\s]*)["'`]/g)]
        .map((m) => m[1] ?? "")
        .filter((k) => !PY_MODULE.test(k) && !NOT_STORAGE.has(k))
        .map((k) => `${f}: ${k}`),
    );
    expect(stray).toEqual([]);
  });
});

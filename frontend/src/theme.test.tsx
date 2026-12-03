import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import messages from "./i18n/uz.json";
import SiteHeader from "./SiteHeader";
import { applyTheme, isDarkActive, readTheme, saveTheme, subscribeTheme, THEME_STORAGE_KEY } from "./theme";

beforeEach(() => {
  localStorage.clear();
  delete document.documentElement.dataset.theme;
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("mavzu boshqaruvi va almashtirgich (NFR-13, NFR-15, #262)", () => {
  it("readTheme, saveTheme va applyTheme localStorage bilan ishlaydi", () => {
    expect(readTheme()).toBe("system");

    saveTheme("dark");
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe("dark");
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(readTheme()).toBe("dark");
    expect(isDarkActive("dark")).toBe(true);

    saveTheme("light");
    expect(document.documentElement.dataset.theme).toBe("light");
    expect(isDarkActive("light")).toBe(false);

    saveTheme("system");
    expect(document.documentElement.dataset.theme).toBeUndefined();
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe("system");
  });

  it("localStorage xato bersa (yopiq brauzer rejimi) ilova qulab tushmaydi", () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new DOMException("blocked", "SecurityError");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new DOMException("blocked", "SecurityError");
    });

    expect(readTheme()).toBe("system");
    expect(() => saveTheme("dark")).not.toThrow();
    expect(document.documentElement.dataset.theme).toBe("dark");
  });

  it("subscribeTheme mavzu o'zgarganda tinglovchilarni xabardor qiladi", () => {
    const seen: boolean[] = [];
    const unsubscribe = subscribeTheme((dark) => seen.push(dark));
    applyTheme("dark");
    applyTheme("light");
    unsubscribe();
    applyTheme("dark");
    expect(seen).toEqual([true, false]);
  });

  it("SiteHeader almashtirgichi: Tizim / Yorug' / Qorong'i tugmalari ishlaydi", async () => {
    const user = userEvent.setup();
    render(<SiteHeader />);

    const group = screen.getByRole("group", { name: messages["theme.label"] });
    expect(group).toBeInTheDocument();

    const sysBtn = screen.getByRole("button", { name: messages["theme.system"] });
    const lightBtn = screen.getByRole("button", { name: messages["theme.light"] });
    const darkBtn = screen.getByRole("button", { name: messages["theme.dark"] });

    expect(sysBtn).toHaveAttribute("aria-pressed", "true");

    await user.click(darkBtn);
    expect(darkBtn).toHaveAttribute("aria-pressed", "true");
    expect(sysBtn).toHaveAttribute("aria-pressed", "false");
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe("dark");

    await user.click(lightBtn);
    expect(lightBtn).toHaveAttribute("aria-pressed", "true");
    expect(document.documentElement.dataset.theme).toBe("light");
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe("light");

    await user.click(sysBtn);
    expect(sysBtn).toHaveAttribute("aria-pressed", "true");
    expect(document.documentElement.dataset.theme).toBeUndefined();
  });
});

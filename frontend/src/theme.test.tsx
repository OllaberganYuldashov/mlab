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

  it("SiteHeader almashtirgichi: Tizim / Yorug' / Qorong'i menyusi ishlaydi", async () => {
    const user = userEvent.setup();
    render(<SiteHeader />);

    const trigger = screen.getByRole("button", { name: messages["theme.label"] });
    expect(trigger).toBeInTheDocument();

    await user.click(trigger);
    expect(screen.getByRole("menuitemradio", { name: messages["theme.system"] })).toHaveAttribute(
      "aria-checked",
      "true",
    );

    await user.click(screen.getByRole("menuitemradio", { name: messages["theme.dark"] }));
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe("dark");

    await user.click(trigger);
    expect(screen.getByRole("menuitemradio", { name: messages["theme.dark"] })).toHaveAttribute(
      "aria-checked",
      "true",
    );
    await user.click(screen.getByRole("menuitemradio", { name: messages["theme.light"] }));
    expect(document.documentElement.dataset.theme).toBe("light");
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe("light");

    await user.click(trigger);
    await user.click(screen.getByRole("menuitemradio", { name: messages["theme.system"] }));
    expect(document.documentElement.dataset.theme).toBeUndefined();
  });
});

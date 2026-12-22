import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { Me } from "./api";
import messages from "./i18n/uz.json";
import SiteHeader from "./SiteHeader";
import { mockApi } from "./test-utils";

const STUDENT: Me = {
  hemis_id: "300000000001",
  full_name: "Aliyev Vali",
  role: "student",
  direction: 1,
  must_change_password: false,
      photo_url: null,
};

const INSTRUCTOR: Me = {
  hemis_id: "100000000001",
  full_name: "Karimova Dilnoza",
  role: "instructor",
  direction: null,
  must_change_password: false,
      photo_url: null,
};

const ANNOUNCEMENTS = [
  {
    id: 11,
    author: "Karimova Dilnoza",
    text: "Ertaga nazorat ishi bor.",
    created_at: "2026-12-05T04:00:00Z",
    updated_at: "2026-12-05T04:00:00Z",
  },
  {
    id: 10,
    author: "Karimova Dilnoza",
    text: "A04 topshirig'i ochildi.",
    created_at: "2026-12-04T04:00:00Z",
    updated_at: "2026-12-04T04:00:00Z",
  },
];

beforeEach(() => {
  window.localStorage.clear();
  document.documentElement.removeAttribute("data-theme");
});

afterEach(() => cleanup());

describe("UI-06: yuqori panel (#346)", () => {
  it("talaba uchun navigatsiya, o'qilmagan e'lonlar qo'ng'irog'i va avatar menyusi ishlaydi", async () => {
    mockApi({
      "GET /api/me/membership": () => ({
        status: 200,
        body: { membership: { status: "approved", section: "ML-21", instructor: "Karimova Dilnoza" } },
      }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: ANNOUNCEMENTS } }),
    });
    const onLogout = vi.fn();
    render(<SiteHeader me={STUDENT} path="/topics" onLogout={onLogout} />);

    const nav = screen.getByRole("navigation", { name: messages["nav.main"] });
    expect(within(nav).getByRole("link", { name: messages["nav.lectures"] })).toHaveAttribute(
      "aria-current",
      "page",
    );
    expect(within(nav).getByRole("link", { name: messages["nav.labs"] })).toHaveAttribute(
      "href",
      "/labs",
    );
    expect(within(nav).getByRole("link", { name: messages["datasets.title"] })).toBeInTheDocument();
    expect(within(nav).queryByRole("link", { name: messages["nav.sections"] })).toBeNull();
    expect(within(nav).queryByRole("link", { name: messages["nav.reports"] })).toBeNull();

    // O'qilmagan e'lonlar soni ko'rinadi
    expect(await screen.findByTestId("unread-count")).toHaveTextContent("2");

    const user = userEvent.setup();
    const bell = screen.getByRole("button", { name: new RegExp(messages["header.announcements"]) });
    await user.click(bell);
    expect(screen.queryByTestId("unread-count")).toBeNull();
    expect(screen.getByText("Ertaga nazorat ishi bor.")).toBeInTheDocument();

    // Escape bosilganda yopiladi va fokus tugmaga qaytadi
    await user.keyboard("{Escape}");
    expect(screen.queryByText("Ertaga nazorat ishi bor.")).toBeNull();
    expect(document.activeElement).toBe(bell);

    // Avatar menyusi: ism, rol, parol, chiqish
    const avatarBtn = screen.getByRole("button", { name: messages["header.userMenu"] });
    await user.click(avatarBtn);
    const menu = screen.getByRole("menu", { name: messages["header.userMenu"] });
    expect(within(menu).getByText("Aliyev Vali")).toBeInTheDocument();
    expect(within(menu).getByText(messages["role.student"])).toBeInTheDocument();
    expect(within(menu).getByRole("menuitem", { name: messages["password.title"] })).toHaveAttribute(
      "href",
      "/change-password",
    );
    await user.click(within(menu).getByRole("menuitem", { name: messages["nav.logout"] }));
    expect(onLogout).toHaveBeenCalledTimes(1);
  });

  it("o'qituvchi Guruhlarim havolasini ko'radi va mavzu menyusini almashtira oladi", async () => {
    render(<SiteHeader me={INSTRUCTOR} path="/sections" />);
    const nav = screen.getByRole("navigation", { name: messages["nav.main"] });
    expect(within(nav).getByRole("link", { name: messages["nav.sections"] })).toHaveAttribute(
      "aria-current",
      "page",
    );
    expect(within(nav).getByRole("link", { name: messages["nav.reports"] })).toHaveAttribute(
      "href",
      "/reports",
    );
    expect(screen.queryByRole("button", { name: new RegExp(messages["header.announcements"]) })).toBeNull();

    const user = userEvent.setup();
    const themeBtn = screen.getByRole("button", { name: messages["theme.label"] });
    await user.click(themeBtn);
    await user.click(screen.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }));
    expect(document.documentElement.getAttribute("data-theme")).toBe("dark");
  });

  it("admin va super_admin ham yuqori panelda Guruhlarim havolasini ko'radi (#420)", () => {
    for (const role of ["admin", "super_admin"] as const) {
      render(<SiteHeader me={{ ...INSTRUCTOR, role }} path="/sections" />);
      const nav = screen.getByRole("navigation", { name: messages["nav.main"] });
      expect(within(nav).getByRole("link", { name: messages["nav.sections"] })).toHaveAttribute(
        "aria-current",
        "page",
      );
      cleanup();
    }
  });

  it("ixcham mobil menyu tugmasi klaviatura bilan ochiladi, Escape va navigatsiyada yopiladi (NFR-15, #591)", async () => {
    mockApi({
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
    });
    const user = userEvent.setup();
    const { rerender } = render(<SiteHeader me={STUDENT} path="/topics" />);

    const nav = screen.getByRole("navigation", { name: messages["nav.main"] });
    expect(nav).toHaveAttribute("id", "site-main-nav");
    expect(nav).not.toHaveClass("site-nav-open");

    const toggleBtn = screen.getByRole("button", { name: messages["header.menuOpen"] });
    expect(toggleBtn).toHaveAttribute("aria-expanded", "false");
    expect(toggleBtn).toHaveAttribute("aria-controls", "site-main-nav");

    // Klaviatura (Enter) orqali ochish
    toggleBtn.focus();
    await user.keyboard("{Enter}");
    expect(toggleBtn).toHaveAttribute("aria-expanded", "true");
    expect(toggleBtn).toHaveAccessibleName(messages["header.menuClose"]);
    expect(nav).toHaveClass("site-nav-open");

    // Escape bosilganda yopiladi va fokus tugmaga qaytadi
    const firstLink = within(nav).getByRole("link", { name: messages["nav.lectures"] });
    firstLink.focus();
    await user.keyboard("{Escape}");
    expect(toggleBtn).toHaveAttribute("aria-expanded", "false");
    expect(toggleBtn).toHaveAccessibleName(messages["header.menuOpen"]);
    expect(nav).not.toHaveClass("site-nav-open");
    expect(document.activeElement).toBe(toggleBtn);

    // Space orqali ochish va havola bosilganda yopilishi
    await user.keyboard(" ");
    expect(toggleBtn).toHaveAttribute("aria-expanded", "true");
    expect(nav).toHaveClass("site-nav-open");
    await user.click(within(nav).getByRole("link", { name: messages["datasets.title"] }));
    expect(toggleBtn).toHaveAttribute("aria-expanded", "false");
    expect(nav).not.toHaveClass("site-nav-open");

    // Ochilgan holatda marshrut (path) o'zgarganda ham menyu yopiladi
    await user.click(toggleBtn);
    expect(nav).toHaveClass("site-nav-open");
    rerender(<SiteHeader me={STUDENT} path="/glossary" />);
    expect(toggleBtn).toHaveAttribute("aria-expanded", "false");
    expect(nav).not.toHaveClass("site-nav-open");
  });

  it("mehmon (me=null) uchun mobil menyu tugmasi ko'rsatilmaydi (#591)", () => {
    render(<SiteHeader me={null} path="/login" />);
    expect(screen.queryByRole("button", { name: messages["header.menuOpen"] })).toBeNull();
  });

  it("/labs sahifasida Laboratoriyalar havolasi faol (aria-current='page') bo'ladi (#602)", () => {
    render(<SiteHeader me={STUDENT} path="/labs" />);
    const nav = screen.getByRole("navigation", { name: messages["nav.main"] });
    const labsLink = within(nav).getByRole("link", { name: messages["nav.labs"] });
    expect(labsLink).toHaveAttribute("href", "/labs");
    expect(labsLink).toHaveAttribute("aria-current", "page");
  });

  it("NFR-12 (#596): mehmon va o'qituvchi /api/me/announcements va /api/me/membership chaqirmaydi", async () => {
    const guestCalls = mockApi({
      "GET /api/me/membership": () => ({ status: 403, body: {} }),
      "GET /api/me/announcements": () => ({ status: 403, body: {} }),
    });
    render(<SiteHeader me={null} path="/" />);
    await screen.findByRole("banner");
    expect(guestCalls.some((c) => c.path === "/api/me/announcements")).toBe(false);
    expect(guestCalls.some((c) => c.path === "/api/me/membership")).toBe(false);
    cleanup();

    const staffCalls = mockApi({
      "GET /api/me/membership": () => ({ status: 403, body: {} }),
      "GET /api/me/announcements": () => ({ status: 403, body: {} }),
    });
    render(<SiteHeader me={INSTRUCTOR} path="/sections" />);
    await screen.findByRole("banner");
    expect(staffCalls.some((c) => c.path === "/api/me/announcements")).toBe(false);
    expect(staffCalls.some((c) => c.path === "/api/me/membership")).toBe(false);
  });

  it.each([
    ["a'zo emas (null)", null],
    ["tasdiq kutmoqda (pending)", { status: "pending", section: "ML-21", instructor: "Karimova Dilnoza" }],
  ])("NFR-12 (#596): tasdiqlanmagan talaba (%s) /api/me/announcements chaqirmaydi", async (_label, membership) => {
    const calls = mockApi({
      "GET /api/me/membership": () => ({ status: 200, body: { membership } }),
      "GET /api/me/announcements": () => ({ status: 403, body: {} }),
    });
    render(<SiteHeader me={STUDENT} path="/" />);
    await vi.waitFor(() => expect(calls.some((c) => c.path === "/api/me/membership")).toBe(true));
    expect(calls.some((c) => c.path === "/api/me/announcements")).toBe(false);
    expect(screen.queryByRole("button", { name: new RegExp(messages["header.announcements"]) })).toBeNull();
  });
});

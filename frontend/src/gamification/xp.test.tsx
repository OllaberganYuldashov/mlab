/**
 * #608 (GAM-02, GAM-03): yuqori panelda XP va daraja chipi, profilda nishonlar.
 * Manba — `GET /api/me/xp` (faqat talaba; o'qituvchiga so'rov ham ketmaydi).
 */
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { ApiSchema } from "../api";
import messages from "../i18n/uz.json";
import SiteHeader from "../SiteHeader";
import { mockApi } from "../test-utils";
import BadgeList from "./BadgeList";
import { xpProgress } from "./xp";

type MyXp = ApiSchema<"MyXp">;

const STUDENT = {
  hemis_id: "123456789012",
  full_name: "Test Talaba",
  role: "student" as const,
  direction: null,
  must_change_password: false,
  photo_url: null,
};

const XP: MyXp = {
  total: 340,
  today: 20,
  daily_cap: 200,
  remaining_today: 180,
  level: 3,
  title: "Junior ML Engineer",
  level_xp: 300,
  next_level_xp: 500,
  badges: [
    {
      code: "first_lab",
      name: "Birinchi laboratoriya",
      condition: "Birinchi laboratoriyani topshiring",
      awarded_at: "2026-12-10T10:00:00+05:00",
    },
    {
      code: "perfect_quiz",
      name: "A'lo test",
      condition: "Testdan 100% oling",
      awarded_at: null,
    },
  ],
};

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("xpProgress", () => {
  it("keyingi darajagacha foiz va qolgan XP", () => {
    expect(xpProgress(XP)).toEqual({ percent: 20, left: 160 });
  });
  it("oxirgi daraja — 100%, qolgani yo'q", () => {
    expect(xpProgress({ ...XP, next_level_xp: null })).toEqual({ percent: 100, left: null });
  });
  it("chegaradan oshmaydi va manfiy bo'lmaydi", () => {
    expect(xpProgress({ ...XP, total: 900 }).percent).toBe(100);
    expect(xpProgress({ ...XP, total: 100 }).percent).toBe(0);
  });
});

describe("SiteHeader XP chipi (GAM-02)", () => {
  it("talabaga daraja, XP va keyingi darajagacha progress (tooltip)", async () => {
    mockApi({ "GET /api/me/xp": () => ({ status: 200, body: XP }) });
    render(<SiteHeader me={STUDENT} path="/" />);
    const chip = await screen.findByRole("link", { name: /Daraja 3/ });
    expect(chip).toHaveAttribute("href", "/profile");
    expect(chip).toHaveTextContent("340 XP");
    const hint = "Junior ML Engineer — keyingi darajagacha 160 XP";
    expect(chip).toHaveAttribute("title", hint);
    expect(within(chip).getByRole("progressbar", { hidden: true })).toHaveAttribute("aria-valuenow", "20");
    expect(messages["xp.chip"]).toBeDefined();
  });

  it("o'qituvchiga chip yo'q va so'rov ketmaydi", async () => {
    const calls = mockApi({ "GET /api/me/xp": () => ({ status: 200, body: XP }) });
    render(<SiteHeader me={{ ...STUDENT, role: "instructor" }} path="/" />);
    await screen.findByRole("banner");
    expect(calls.some((c) => c.path === "/api/me/xp")).toBe(false);
    expect(screen.queryByText(/XP/)).not.toBeInTheDocument();
  });

  it("xato bo'lsa chip ko'rsatilmaydi (panel buzilmaydi)", async () => {
    const calls = mockApi({ "GET /api/me/xp": () => ({ status: 500, body: {} }) });
    render(<SiteHeader me={STUDENT} path="/" />);
    await vi.waitFor(() => expect(calls.some((c) => c.path === "/api/me/xp")).toBe(true));
    expect(screen.queryByText(/XP/)).not.toBeInTheDocument();
  });
});

describe("BadgeList (GAM-03)", () => {
  it("har nishon: belgi, nom, shart; olinganlari ajratilgan", () => {
    render(<BadgeList xp={XP} />);
    const items = screen.getAllByRole("listitem");
    expect(items).toHaveLength(2);
    expect(items[0]).toHaveTextContent("Birinchi laboratoriya");
    expect(items[0]).toHaveTextContent("Birinchi laboratoriyani topshiring");
    expect(items[0]).toHaveTextContent(messages["xp.badgeEarned"]);
    expect(items[1]).toHaveTextContent(messages["xp.badgeLocked"]);
    expect(screen.getByRole("heading", { name: messages["xp.badgesTitle"] })).toBeInTheDocument();
    expect(screen.getByText(/1 \/ 2/)).toBeInTheDocument();
  });
});

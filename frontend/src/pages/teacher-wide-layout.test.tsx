/** NFR-15, GRD-04, ACC-02 (#583, D-02): o'qituvchi sahifalari keng layout va ixcham guruh sarlavhasi. */
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import type { Me } from "../api";
import messages from "../i18n/uz.json";
import SiteHeader from "../SiteHeader";
import { mockApi } from "../test-utils";
import ReportsPage from "./ReportsPage";
import type { SectionTab } from "./SectionPage";

const TEACHER: Me = {
  hemis_id: "100000000001",
  full_name: "Ustoz Sinov",
  role: "instructor",
  direction: null,
  must_change_password: false,
  photo_url: null,
};

const SECTION = {
  id: 5,
  name: "ML-21",
  direction: 1,
  capacity: 40,
  join_enabled: true,
  approved_count: 26,
  has_join_token: false,
};

const SETTINGS = {
  course_defaults: {
    ai_enabled: true,
    ai_max_mode: "explain",
    practice_after_close: false,
    late_hours: 0,
    chat_enabled: true,
    late_penalty_percent: 0,
  },
  overrides: {
    ai_enabled: null,
    ai_max_mode: null,
    practice_after_close: null,
    late_hours: null,
    chat_enabled: null,
  },
  effective: {
    ai_enabled: true,
    ai_max_mode: "explain",
    practice_after_close: false,
    late_hours: 0,
    chat_enabled: true,
    late_penalty_percent: 0,
  },
};

function setupSectionMocks() {
  mockApi({
    "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
    "GET /api/me/live-count": () => ({ status: 200, body: { count: 0, students: [] } }),
    "GET /api/sections": () => ({ status: 200, body: { results: [SECTION] } }),
    "GET /api/sections/5": () => ({ status: 200, body: SECTION }),
    "GET /api/sections/5/members?status=pending": () => ({ status: 200, body: { results: [] } }),
    "GET /api/sections/5/members?status=approved": () => ({ status: 200, body: { results: [] } }),
    "GET /api/sections/5/settings": () => ({ status: 200, body: SETTINGS }),
    "GET /api/sections/5/windows": () => ({
      status: 200,
      body: { server_time: "2026-12-01T05:00:00Z", windows: [] },
    }),
    "GET /api/sections/5/deadlines": () => ({ status: 200, body: { deadlines: [] } }),
    "GET /api/sections/5/announcements": () => ({ status: 200, body: { announcements: [] } }),
    "GET /api/sections/5/chat": () => ({
      status: 200,
      body: { messages: [], next_before: null, chat_enabled: true },
    }),
    "GET /api/sections/5/gradebook?page=1": () => ({
      status: 200,
      body: { columns: [], count: 0, page: 1, num_pages: 1, results: [] },
    }),
  });
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

describe("o'qituvchi keng layout va ixcham sarlavha (NFR-15, #583)", () => {
  const tabs: SectionTab[] = ["members", "settings", "windows", "chat", "gradebook", "integrity"];

  for (const tab of tabs) {
    it(`/sections/5/${tab} keng konteyner (.app.app-wide) ishlatadi`, async () => {
      setupSectionMocks();
      window.history.replaceState(null, "", `/sections/5/${tab}`);
      const { container } = render(<App />);
      await screen.findByRole("heading", { name: "ML-21" });
      const main = container.querySelector("main");
      expect(main).toHaveClass("app", "app-wide");
    });
  }

  it("guruh sarlavha kartasi ixcham: nom, talaba soni va Jonli panel bir qatorda, tablar ostida", async () => {
    setupSectionMocks();
    window.history.replaceState(null, "", "/sections/5/windows");
    const { container } = render(<App />);
    await screen.findByRole("heading", { name: "ML-21" });

    const header = container.querySelector("header.card.section-header.section-header-compact");
    expect(header).not.toBeNull();
    if (!header) return;

    const row = header.querySelector(".section-header-row");
    expect(row).not.toBeNull();
    if (!row) return;

    const meta = row.querySelector(".section-header-meta");
    expect(meta).not.toBeNull();
    if (!meta) return;

    expect(within(meta as HTMLElement).getByRole("heading", { name: "ML-21" })).toBeInTheDocument();
    expect(meta.querySelector(".section-header-count")).toHaveTextContent("26 / 40 talaba");

    const monitorLink = within(row as HTMLElement).getByRole("link", {
      name: messages["monitor.open"],
    });
    expect(monitorLink).toHaveClass("btn", "btn-primary");
    expect(monitorLink).toHaveAttribute("href", "/sections/5/monitor");

    const tablist = within(header as HTMLElement).getByRole("tablist");
    expect(tablist).toHaveClass("section-tabs");
    expect(row.nextElementSibling).toBe(tablist);
  });

  it("ReportsPage keng konteyner (.app.app-wide) ishlatadi", async () => {
    mockApi({
      "GET /api/sections": () => ({ status: 200, body: { results: [SECTION] } }),
      "GET /api/sections/5/members?status=approved": () => ({ status: 200, body: { results: [] } }),
    });
    window.history.replaceState(null, "", "/reports");
    const { container } = render(<ReportsPage />);
    await screen.findByRole("heading", { name: messages["reports.title"] });
    const main = container.querySelector("main");
    expect(main).toHaveClass("app", "app-wide");
  });

  it("SiteHeader keng o'qituvchi sahifalarida site-header-inner-wide klassini qo'shadi", () => {
    mockApi({
      "GET /api/me/live-count": () => ({ status: 200, body: { count: 0, students: [] } }),
    });
    const { container: sectionHeader } = render(
      <SiteHeader me={TEACHER} path="/sections/5/windows" />,
    );
    expect(sectionHeader.querySelector(".site-header-inner")).toHaveClass("site-header-inner-wide");

    cleanup();
    const { container: reportsHeader } = render(<SiteHeader me={TEACHER} path="/reports" />);
    expect(reportsHeader.querySelector(".site-header-inner")).toHaveClass("site-header-inner-wide");

    cleanup();
    const { container: topicsHeader } = render(<SiteHeader me={TEACHER} path="/topics" />);
    expect(topicsHeader.querySelector(".site-header-inner")).not.toHaveClass(
      "site-header-inner-wide",
    );
  });
});

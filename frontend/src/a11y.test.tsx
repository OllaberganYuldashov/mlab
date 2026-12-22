import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import type { Me } from "./api";
import messages from "./i18n/uz.json";
import SiteHeader from "./SiteHeader";
import { mockApi } from "./test-utils";
import { pageTitleForPath } from "./usePageTitle";
import DecisionBoundary from "./visual/DecisionBoundary";
import GradientDescent from "./visual/GradientDescent";
import KMeansSteps from "./visual/KMeansSteps";
import Knn from "./visual/Knn";
import LineFit from "./visual/LineFit";
import Neuron from "./visual/Neuron";
import PcaProject from "./visual/PcaProject";
import PolyFit from "./visual/PolyFit";
import TreeDepth from "./visual/TreeDepth";

const TEACHER: Me = {
  hemis_id: "100000000001",
  full_name: "Ustoz Karimov",
  role: "instructor",
  direction: null,
  must_change_password: false,
      photo_url: null,
};

const STUDENT: Me = {
  hemis_id: "300000000001",
  full_name: "Aliyev Vali",
  role: "student",
  direction: 1,
  must_change_password: false,
      photo_url: null,
};

const SECTION = {
  id: 5,
  name: "ML-21",
  direction: 1,
  capacity: 30,
  join_enabled: true,
  approved_count: 1,
  has_join_token: false,
};

beforeEach(() => {
  vi.stubGlobal("WebSocket", undefined);
  window.localStorage.clear();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("NFR-15 / NFR-13: A11y — focus trap, klaviatura, aria-live, token ranglar (#445)", () => {
  it("SectionMembers modal focus trap ishlaydi va yopilganda fokus tugmaga qaytadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections": () => ({ status: 200, body: { results: [SECTION] } }),
      "GET /api/sections/5": () => ({ status: 200, body: SECTION }),
      "GET /api/sections/5/members?status=pending": () => ({ status: 200, body: { results: [] } }),
      "GET /api/sections/5/members?status=approved": () => ({
        status: 200,
        body: {
          results: [
            { id: 13, status: "approved", student: { id: 3, hemis_id: "333333333333", full_name: "Hasan Husanov" } },
          ],
        },
      }),
    });
    window.history.replaceState(null, "", "/sections/5");
    render(<App />);
    const user = userEvent.setup();
    const removeBtn = await screen.findByRole("button", { name: messages["section.members.remove"] });
    await user.click(removeBtn);

    const dialog = await screen.findByRole("dialog");
    const confirmBtn = within(dialog).getByRole("button", { name: messages["section.members.removeConfirmOk"] });
    const cancelBtn = within(dialog).getByRole("button", { name: messages["announcements.cancel"] });

    // Modal ochilganda fokus ichkariga kiradi va Tab sikl bilan aylanadi
    expect(dialog.contains(document.activeElement)).toBe(true);
    confirmBtn.focus();
    await user.tab();
    expect(document.activeElement).toBe(cancelBtn);
    await user.tab();
    expect(document.activeElement).toBe(confirmBtn);
    await user.tab({ shift: true });
    expect(document.activeElement).toBe(cancelBtn);

    // Escape yopadi va fokus ochgan tugmaga qaytadi
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(document.activeElement).toBe(removeBtn);
  });

  it("SiteHeader menyulari ArrowLeft/Right/Up/Down/Home/End bilan boshqariladi", async () => {
    render(<SiteHeader me={TEACHER} path="/sections" onLogout={vi.fn()} />);
    const user = userEvent.setup();

    const themeBtn = screen.getByRole("button", { name: messages["theme.label"] });
    await user.click(themeBtn);
    const items = screen.getAllByRole("menuitemradio");
    expect(items).toHaveLength(3);
    expect(items.includes(document.activeElement as HTMLElement)).toBe(true);

    items[0]?.focus();
    await user.keyboard("{ArrowRight}");
    expect(document.activeElement).toBe(items[1]);
    await user.keyboard("{End}");
    expect(document.activeElement).toBe(items[2]);
    await user.keyboard("{ArrowRight}");
    expect(document.activeElement).toBe(items[0]);
    await user.keyboard("{ArrowLeft}");
    expect(document.activeElement).toBe(items[2]);
    await user.keyboard("{Home}");
    expect(document.activeElement).toBe(items[0]);

    // Avatar menyusida ham ishlaydi
    await user.click(screen.getByRole("button", { name: messages["header.userMenu"] }));
    const userItems = within(screen.getByRole("menu", { name: messages["header.userMenu"] })).getAllByRole("menuitem");
    expect(document.activeElement).toBe(userItems[0]);
    await user.keyboard("{End}");
    expect(document.activeElement).toBe(userItems[userItems.length - 1]);
    await user.keyboard("{Home}");
    expect(document.activeElement).toBe(userItems[0]);
  });

  it("SectionPage tablari ArrowLeft/Right/Home/End bilan almashadi va fokusni ko'chiradi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections": () => ({ status: 200, body: { results: [SECTION] } }),
      "GET /api/sections/5": () => ({ status: 200, body: SECTION }),
      "GET /api/sections/5/members?status=pending": () => ({ status: 200, body: { results: [] } }),
      "GET /api/sections/5/members?status=approved": () => ({ status: 200, body: { results: [] } }),
      "GET /api/sections/5/settings": () => ({
        status: 200,
        body: {
          course_defaults: { ai_enabled: true, ai_max_mode: "explain", practice_after_close: false, late_hours: 0, chat_enabled: true, late_penalty_percent: 0 },
          overrides: { ai_enabled: null, ai_max_mode: null, practice_after_close: null, late_hours: null, chat_enabled: null },
          effective: { ai_enabled: true, ai_max_mode: "explain", practice_after_close: false, late_hours: 0, chat_enabled: true, late_penalty_percent: 0 },
        },
      }),
      "GET /api/sections/5/integrity": () => ({ status: 200, body: { paste_limit: 200, summary: [], events: [] } }),
    });
    window.history.replaceState(null, "", "/sections/5");
    render(<App />);
    const user = userEvent.setup();

    const membersTab = await screen.findByRole("tab", { name: messages["section.tab.members"] });
    const settingsTab = screen.getByRole("tab", { name: messages["section.tab.settings"] });
    const integrityTab = screen.getByRole("tab", { name: messages["section.tab.integrity"] });

    expect(membersTab).toHaveAttribute("tabindex", "0");
    expect(settingsTab).toHaveAttribute("tabindex", "-1");

    membersTab.focus();
    await user.keyboard("{ArrowRight}");
    await waitFor(() => expect(window.location.pathname).toBe("/sections/5/settings"));
    expect(document.activeElement).toBe(settingsTab);

    await user.keyboard("{End}");
    await waitFor(() => expect(window.location.pathname).toBe("/sections/5/integrity"));
    expect(document.activeElement).toBe(integrityTab);

    await user.keyboard("{Home}");
    await waitFor(() => expect(window.location.pathname).toBe("/sections/5/members"));
    expect(document.activeElement).toBe(membersTab);

    await user.keyboard("{ArrowLeft}");
    await waitFor(() => expect(window.location.pathname).toBe("/sections/5/integrity"));
    expect(document.activeElement).toBe(integrityTab);
  });

  it("StudentHome 1 s taymer aria-live ichida emas", async () => {
    const now = Date.now();
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/membership": () => ({
        status: 200,
        body: { membership: { status: "approved", section: "ML-21", instructor: "Ustoz" } },
      }),
      "GET /api/me/next-window": () => ({
        status: 200,
        body: {
          server_time: new Date(now).toISOString(),
          open: [
            {
              topic: { code: "M01", title: "Kirish" },
              state: { opens_at: new Date(now).toISOString(), closes_at: new Date(now + 3600_000).toISOString() },
            },
          ],
          next: {
            topic: { code: "M02", title: "Regressiya" },
            state: { opens_at: new Date(now + 7200_000).toISOString(), closes_at: null },
          },
        },
      }),
    });
    window.history.replaceState(null, "", "/");
    render(<App />);
    const closingTimer = await screen.findByText(/yopilishiga/);
    const upcomingTimer = screen.getByText(/ochilishiga/);
    expect(closingTimer.closest("[aria-live]")).toBeNull();
    expect(upcomingTimer.closest("[aria-live]")).toBeNull();
  });

  it("barcha vizual vidjetlarda qattiq hex ranglar o'rniga --chart-* dizayn token'lari ishlatiladi (#584)", () => {
    const hex = /#[0-9a-f]{3,8}\b/i;
    const widgets = [
      <Knn key="knn" />,
      <LineFit key="line-fit" />,
      <GradientDescent key="gd" />,
      <PolyFit key="poly" />,
      <DecisionBoundary key="boundary" />,
      <KMeansSteps key="kmeans" />,
      <PcaProject key="pca" />,
      <TreeDepth key="tree" />,
      <Neuron key="neuron" />,
    ];
    for (const widget of widgets) {
      const { container } = render(widget);
      expect(hex.test(container.innerHTML), `hardcoded hex in ${widget.key}`).toBe(false);
      expect(container.innerHTML, `missing --chart-* token in ${widget.key}`).toMatch(/var\(--chart-[1-6]\)/);
      cleanup();
    }
  });

  it("marshrutga mos document.title har sahifada '{sahifa} — MLab', noma'lum yo'lda 'MLab' (#584)", async () => {
    const cases: [string, string][] = [
      ["/", `${messages["home.title"]} — MLab`],
      ["/login", `${messages["login.title"]} — MLab`],
      ["/register", `${messages["register.title"]} — MLab`],
      ["/policy", `${messages["policy.title"]} — MLab`],
      ["/change-password", `${messages["password.title"]} — MLab`],
      ["/my-data", `${messages["myData.title"]} — MLab`],
      ["/profile", `${messages["profile.title"]} — MLab`],
      ["/datasets", `${messages["datasets.title"]} — MLab`],
      ["/datasets/iris/lab", `iris — ${messages["datasetLab.title"]} — MLab`],
      ["/glossary", `${messages["glossary.title"]} — MLab`],
      ["/topics", `${messages["topics.title"]} — MLab`],
      ["/topics/M01", "M01 — ma'ruza — MLab"],
      ["/topics/M01/quiz", "M01 — mavzu testi — MLab"],
      ["/labs", `${messages["labs.title"]} — MLab`],
      ["/labs/M01", "M01 — laboratoriya — MLab"],
      ["/my-scores", `${messages["score.title"]} — MLab`],
      ["/sections", `${messages["sections.title"]} — MLab`],
      ["/sections/5", `${messages["section.tab.members"]} — ${messages["sections.title"]} — MLab`],
      ["/sections/5/settings", `${messages["section.tab.settings"]} — ${messages["sections.title"]} — MLab`],
      ["/sections/5/windows", `${messages["section.tab.windows"]} — ${messages["sections.title"]} — MLab`],
      ["/sections/5/chat", `${messages["section.tab.chat"]} — ${messages["sections.title"]} — MLab`],
      ["/sections/5/gradebook", `${messages["section.tab.gradebook"]} — ${messages["sections.title"]} — MLab`],
      ["/sections/5/integrity", `${messages["section.tab.integrity"]} — ${messages["sections.title"]} — MLab`],
      ["/sections/5/monitor", `${messages["nav.monitor"]} — MLab`],
      ["/reports", `${messages["reports.title"]} — MLab`],
      ["/system-status", `${messages["system.title"]} — MLab`],
      ["/join/abc123", `${messages["join.title"]} — MLab`],
      ["/verify/cert-tok", `${messages["cert.verify.title"]} — MLab`],
      ["/unknown-page", "MLab"],
    ];
    for (const [route, expected] of cases) {
      expect(pageTitleForPath(route)).toBe(expected);
    }

    mockApi({ "GET /api/auth/me": () => ({ status: 403, body: {} }) });
    window.history.replaceState(null, "", "/login");
    render(<App />);
    await screen.findByRole("heading", { level: 1 });
    expect(document.title).toBe(`${messages["login.title"]} — MLab`);
  });

  it("headerda skip-link (#main) va sahifada fokuslanadigan <main id='main'> bor (#584)", async () => {
    mockApi({ "GET /api/auth/me": () => ({ status: 403, body: {} }) });
    window.history.replaceState(null, "", "/");
    render(<App />);
    await screen.findByRole("heading", { level: 1 });

    const skip = screen.getByRole("link", { name: messages["nav.skipToMain"] });
    expect(skip).toHaveClass("skip-link");
    expect(skip).toHaveAttribute("href", "#main");

    const main = screen.getByRole("main");
    expect(main).toHaveAttribute("id", "main");
    expect(main).toHaveAttribute("tabindex", "-1");
  });

  it("SectionRequests jadvalida bo'sh th yo'q (sr-only matn bor) (#584)", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections": () => ({ status: 200, body: { results: [SECTION] } }),
      "GET /api/sections/5": () => ({ status: 200, body: SECTION }),
      "GET /api/sections/5/members?status=pending": () => ({
        status: 200,
        body: {
          results: [
            { id: 11, status: "pending", student: { id: 1, hemis_id: "111111111111", full_name: "Ali Valiyev" } },
          ],
        },
      }),
      "GET /api/sections/5/members?status=approved": () => ({ status: 200, body: { results: [] } }),
    });
    window.history.replaceState(null, "", "/sections/5");
    const { container } = render(<App />);
    await screen.findByText("Ali Valiyev");

    const headers = Array.from(container.querySelectorAll("th"));
    expect(headers.length).toBeGreaterThan(0);
    for (const th of headers) {
      expect(th.textContent?.trim().length ?? 0).toBeGreaterThan(0);
    }
    expect(headers[0]?.querySelector(".sr-only")).toHaveTextContent(messages["section.col.actions"]);
  });

  it("pending talaba /topics/M01 sahifasida h1 ko'rinadi va ichma-ich aside yo'q (#584)", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics/M01/lecture": () => ({ status: 403, body: { detail: "pending" } }),
    });
    window.history.replaceState(null, "", "/topics/M01");
    const { container } = render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["topics.noAccess"]);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("M01 — ma'ruza");
    expect(container.querySelectorAll("main aside")).toHaveLength(0);
  });
});

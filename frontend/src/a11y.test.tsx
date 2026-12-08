import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import type { Me } from "./api";
import messages from "./i18n/uz.json";
import SiteHeader from "./SiteHeader";
import { mockApi } from "./test-utils";
import Knn from "./visual/Knn";
import LineFit from "./visual/LineFit";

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

  it("Knn va LineFit vidjetlarida qattiq hex ranglar o'rniga dizayn token'lari ishlatiladi", () => {
    const hex = /#[0-9a-f]{3,8}\b/i;
    const knn = render(<Knn />);
    expect(hex.test(knn.container.innerHTML)).toBe(false);
    expect(knn.container.innerHTML).toContain("var(--primary)");
    expect(knn.container.innerHTML).toContain("var(--info-bg)");

    cleanup();
    const lf = render(<LineFit />);
    expect(hex.test(lf.container.innerHTML)).toBe(false);
    expect(lf.container.innerHTML).toContain("var(--primary)");
    expect(lf.container.innerHTML).toContain("var(--ok)");
  });
});

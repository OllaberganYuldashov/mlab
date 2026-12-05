import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";

const TEACHER = {
  hemis_id: "100000000001",
  full_name: "Ustoz Karimov",
  role: "instructor",
  direction: null,
  must_change_password: false,
};

const STUDENT = {
  hemis_id: "123456789012",
  full_name: "Talaba Ali",
  role: "student",
  direction: 1,
  must_change_password: false,
};

beforeEach(() => {
  window.history.replaceState(null, "", "/");
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("o'qituvchi bosh sahifasi (UI-12 #356)", () => {
  it("guruh kartochkalari: talabalar, kutilayotgan, ochiq oynalar, yordam navbati va Jonli panel tugmasi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections": () => ({
        status: 200,
        body: {
          results: [
            {
              id: 5,
              name: "ML-21",
              direction: 1,
              capacity: 30,
              join_enabled: true,
              approved_count: 18,
              pending_count: 3,
              open_windows_count: 2,
              help_queue_count: 1,
              has_join_token: true,
            },
            {
              id: 6,
              name: "ML-22",
              direction: 1,
              capacity: 25,
              join_enabled: true,
              approved_count: 0,
              has_join_token: false,
            },
          ],
        },
      }),
    });

    render(<App />);
    const panel = (
      await screen.findByRole("heading", { name: messages["teacherHome.title"] })
    ).closest("section") as HTMLElement;
    const scope = within(panel);

    const card1 = (await scope.findByRole("heading", { name: "ML-21" })).closest(
      "li",
    ) as HTMLElement;
    expect(card1).toHaveTextContent("18 / 30 talaba");
    expect(within(card1).getByText("3")).toHaveClass("badge-warn");
    expect(within(card1).getByText("2")).toHaveClass("badge-open");
    expect(within(card1).getByText("1")).toHaveClass("badge-bad");
    expect(within(card1).getByRole("link", { name: messages["monitor.open"] })).toHaveAttribute(
      "href",
      "/sections/5/monitor",
    );
    expect(within(card1).getByRole("link", { name: messages["sections.open"] })).toHaveAttribute(
      "href",
      "/sections/5",
    );

    const card2 = scope.getByRole("heading", { name: "ML-22" }).closest("li") as HTMLElement;
    expect(card2).toHaveTextContent("0 / 25 talaba");
    expect(within(card2).getAllByText("0").every((el) => el.classList.contains("badge-idle"))).toBe(
      true,
    );
  });

  it("guruh bo'lmasa — yaratishga yo'naltiradi; xato bo'lsa — alert", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections": () => ({ status: 200, body: { results: [] } }),
    });
    render(<App />);
    expect(await screen.findByText(messages["teacherHome.empty"])).toBeInTheDocument();
    expect(screen.getByRole("link", { name: messages["sections.create.title"] })).toHaveAttribute(
      "href",
      "/sections",
    );
    cleanup();

    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections": () => ({ status: 500 }),
    });
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["sections.loadError"]);
  });

  it("tarmoq xatosi ushlanadi; talaba bosh sahifasida o'qituvchi paneli ko'rinmaydi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections": () => {
        throw new TypeError("network");
      },
    });
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["sections.loadError"]);
    cleanup();

    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/membership": () => ({ status: 200, body: { membership: null } }),
      "GET /api/me/lab-status": () => ({ status: 200, body: { server_time: "2026-12-01T05:00:00Z", open: null, next: null } }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/me/chat": () => ({ status: 200, body: { messages: [], next_before: null, chat_enabled: true } }),
    });
    render(<App />);
    await screen.findByText(messages["membership.none"]);
    expect(screen.queryByRole("heading", { name: messages["teacherHome.title"] })).not.toBeInTheDocument();
  });
});

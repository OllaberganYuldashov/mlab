import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";

const STUDENT = {
  hemis_id: "123456789012",
  full_name: "Test Talaba",
  role: "student",
  direction: 1,
  must_change_password: false,
};

const TEACHER = {
  hemis_id: "100000000001",
  full_name: "Ustoz Sinov",
  role: "instructor",
  direction: null,
  must_change_password: false,
};

const SECTION = {
  id: 5,
  name: "ML-21",
  direction: 1,
  capacity: 30,
  join_enabled: true,
  approved_count: 1,
  has_join_token: true,
};

const SETTINGS_VALUES = {
  ai_enabled: true,
  ai_max_mode: "explain",
  practice_after_close: false,
  late_hours: 0,
  chat_enabled: true,
};

function visit(path: string) {
  window.history.replaceState(null, "", path);
}

beforeEach(() => {
  vi.stubGlobal("WebSocket", undefined);
  document.cookie = "csrftoken=tok";
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("UI-04 (#247): qolgan sahifalar dizayn tizimida", () => {
  it("kirish, ro'yxatdan o'tish, parol va siyosat sahifalari karta va alert uslubida", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 403, body: {} }),
      "POST /api/auth/login": () => ({ status: 400, body: {} }),
      "GET /api/directions": () => ({
        status: 200,
        body: [{ id: 1, name: "DI" }],
      }),
      "GET /api/policy": () => ({
        status: 200,
        body: { version: "2026-11-22" },
      }),
    });
    const user = userEvent.setup();

    visit("/login");
    const { container } = render(<App />);
    await screen.findByRole("heading", { name: messages["login.title"] });
    expect(container.querySelector(".card.auth-card")).not.toBeNull();
    await user.type(screen.getByLabelText(messages["field.hemisId"]), "1");
    await user.type(screen.getByLabelText(messages["field.password"]), "x");
    await user.click(
      screen.getByRole("button", { name: messages["login.submit"] }),
    );
    expect(await screen.findByRole("alert")).toHaveClass(
      "alert",
      "alert-error",
    );

    cleanup();
    visit("/register");
    const reg = render(<App />);
    await screen.findByRole("heading", { name: messages["register.title"] });
    expect(reg.container.querySelector(".card.auth-card")).not.toBeNull();
    expect(reg.container.querySelector(".field-hint")).not.toBeNull();

    cleanup();
    visit("/policy");
    const pol = render(<App />);
    await screen.findByRole("heading", { name: messages["policy.title"] });
    expect(pol.container.querySelector(".card.policy-doc")).not.toBeNull();

    cleanup();
    mockApi({
      "GET /api/auth/me": () => ({
        status: 200,
        body: { ...STUDENT, must_change_password: true },
      }),
    });
    visit("/change-password");
    const pw = render(<App />);
    await screen.findByRole("heading", { name: messages["password.title"] });
    expect(pw.container.querySelector(".card.auth-card")).not.toBeNull();
    expect(screen.getByRole("status")).toHaveClass("alert", "alert-warn");
  });

  it("talaba bosh sahifasi: guruh kartochkasi, ochiq laboratoriyalar kartochkalar ko'rinishida, chat kartasi", async () => {
    const now = Date.now();
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/membership": () => ({
        status: 200,
        body: {
          membership: {
            status: "approved",
            section: "ML-21",
            instructor: "Ustoz",
          },
        },
      }),
      "GET /api/me/next-window": () => ({
        status: 200,
        body: {
          server_time: new Date(now).toISOString(),
          open: [
            {
              topic: { code: "M01", title: "ML asoslari" },
              state: {
                opens_at: new Date(now).toISOString(),
                closes_at: new Date(now + 3600_000).toISOString(),
              },
            },
          ],
          next: null,
        },
      }),
      "GET /api/me/announcements": () => ({
        status: 200,
        body: { announcements: [] },
      }),
      "GET /api/me/chat": () => ({
        status: 200,
        body: { messages: [], next_before: null, chat_enabled: true },
      }),
    });
    visit("/");
    const { container } = render(<App />);
    await screen.findByText(/Hozir ochiq: M01 ML asoslari/);
    expect(container.querySelector(".card.student-group")).not.toBeNull();
    const cards = container.querySelector(".cards .card.lab-card");
    expect(cards).not.toBeNull();
    expect(cards).toHaveTextContent("M01 ML asoslari");
    expect(container.querySelector("section.chat.card")).not.toBeNull();
  });

  it("mavzular, ma'ruza, test va datasetlar dizayn tizimi kartochkalari bilan", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics": () => ({
        status: 200,
        body: {
          course: { slug: "ml", title: "ML" },
          topics: [
            {
              code: "M01",
              title: "ML asoslari",
              order: 1,
              steps: 3,
              questions: 5,
              lab: { status: "open", opens_at: null, closes_at: null },
            },
          ],
        },
      }),
      "GET /api/course/topics/M01/lecture": () => ({
        status: 200,
        body: {
          topic: { code: "M01", title: "ML asoslari" },
          title: "ML asoslari",
          prev: null,
          next: "M02",
          steps: [
            { order: 1, title: "Kirish", body: "Salom", question: null },
            { order: 2, title: "Davomi", body: "Matn", question: null },
          ],
        },
      }),
      "GET /api/course/topics/M01/quiz": () => ({
        status: 200,
        body: {
          settings: { questions: 5, minutes: 10, attempts: 2 },
          available_questions: 5,
          used_attempts: 0,
          active_attempt: null,
          attempts: [],
        },
      }),
      "GET /api/datasets": () => ({
        status: 200,
        body: [
          {
            name: "iris",
            title: "Iris",
            description: "Gullar",
            source_url: "https://example.org",
            license: "CC0",
            license_url: "https://example.org/cc0",
            rows: 150,
            columns: ["a", "b"],
            size: 1000,
          },
        ],
      }),
    });

    visit("/topics");
    const tView = render(<App />);
    await screen.findByRole("link", { name: "M01. ML asoslari" });
    expect(tView.container.querySelector(".topic-item")).not.toBeNull();

    cleanup();
    visit("/topics/M01");
    const lView = render(<App />);
    await screen.findByRole("heading", { name: "Kirish" });
    expect(lView.container.querySelector(".card.lecture-step")).not.toBeNull();
    expect(
      screen.getByRole("button", { name: messages["lecture.next"] }),
    ).toHaveClass("btn-primary");

    cleanup();
    visit("/topics/M01/quiz");
    const qView = render(<App />);
    await screen.findByRole("heading", { name: messages["quiz.info"] });
    expect(qView.container.querySelector(".card.quiz-card")).not.toBeNull();
    expect(
      screen.getByRole("button", { name: messages["quiz.start"] }),
    ).toHaveClass("btn-primary");

    cleanup();
    visit("/datasets");
    const dView = render(<App />);
    await screen.findByRole("heading", { name: "Iris" });
    expect(dView.container.querySelector(".dataset-list .card")).not.toBeNull();
  });

  it("o'qituvchi guruh sahifasi: bo'limlar ajralgan kartalar, ixcham jadvallar, xavfli tugmalar", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections": () => ({ status: 200, body: { results: [SECTION] } }),
      "GET /api/sections/5": () => ({ status: 200, body: SECTION }),
      "GET /api/sections/5/members?status=pending": () => ({
        status: 200,
        body: {
          results: [
            {
              id: 11,
              status: "pending",
              student: {
                id: 1,
                hemis_id: "111111111111",
                full_name: "Ali Valiyev",
              },
            },
          ],
        },
      }),
      "GET /api/sections/5/members?status=approved": () => ({
        status: 200,
        body: {
          results: [
            {
              id: 13,
              status: "approved",
              student: {
                id: 3,
                hemis_id: "333333333333",
                full_name: "Hasan Husanov",
              },
            },
          ],
        },
      }),
      "GET /api/sections/5/settings": () => ({
        status: 200,
        body: {
          course_defaults: SETTINGS_VALUES,
          overrides: {
            ai_enabled: null,
            ai_max_mode: null,
            practice_after_close: null,
            late_hours: null,
            chat_enabled: null,
          },
          effective: SETTINGS_VALUES,
        },
      }),
      "GET /api/sections/5/windows": () => ({
        status: 200,
        body: {
          server_time: "2026-12-03T06:00:00Z",
          windows: [
            {
              topic: { code: "M01", title: "Kirish", order: 1 },
              mode: "open_now",
              proctored: false,
              state: { status: "open", opens_at: null, closes_at: null },
            },
          ],
        },
      }),
      "GET /api/sections/5/deadlines": () => ({
        status: 200,
        body: { deadlines: [] },
      }),
      "GET /api/sections/5/announcements": () => ({
        status: 200,
        body: { announcements: [] },
      }),
      "GET /api/sections/5/chat": () => ({
        status: 200,
        body: { messages: [], next_before: null, chat_enabled: true },
      }),
    });

    visit("/sections/5");
    const { container } = render(<App />);
    const user = userEvent.setup();
    await screen.findByRole("heading", { name: "ML-21" });
    await screen.findByText("Ali Valiyev");
    await screen.findByText("Hasan Husanov");

    // Sarlavha, tablar va jonli panel tugmasi.
    expect(container.querySelector(".card.section-header")).not.toBeNull();
    expect(screen.getAllByRole("tab")).toHaveLength(5);
    expect(
      screen.getByRole("link", { name: messages["monitor.open"] }),
    ).toHaveClass("btn", "btn-primary");

    // A'zolar tabidagi bo'limlar (.section-panel.card) va ixcham jadvallar.
    expect(container.querySelectorAll(".section-panel.card").length).toBe(3);
    expect(container.querySelectorAll("table.table-compact").length).toBe(2);
    const membersRegion = screen.getByRole("region", {
      name: messages["section.members.title"],
    });
    expect(
      within(membersRegion).getByRole("button", {
        name: messages["section.members.remove"],
      }),
    ).toHaveClass("btn-danger");

    // Kirish oynalari tabiga o'tilganda mavzu jadvali ko'rinadi.
    await user.click(screen.getByRole("tab", { name: messages["section.tab.windows"] }));
    await screen.findByText(/M01 Kirish/);
    expect(container.querySelectorAll("table.table-compact").length).toBeGreaterThanOrEqual(1);
  });
});

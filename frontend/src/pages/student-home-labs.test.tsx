import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import type { ApiSchema } from "../api";
import messages from "../i18n/uz.json";
import {
  resolveContinueTarget,
  type NextWindowData,
} from "../studentContinue";
import { mockApi } from "../test-utils";

const STUDENT = {
  hemis_id: "123456789012",
  full_name: "Abdullayev Sardorbek",
  role: "student",
  direction: 1,
  must_change_password: false,
};

const TEACHER = {
  hemis_id: "100000000001",
  full_name: "Ustoz Karimov",
  role: "instructor",
  direction: null,
  must_change_password: false,
};

type TopicProgress = ApiSchema<"TopicProgress">;
type MyProgress = ApiSchema<"MyProgress">;
type LabProgress = ApiSchema<"MyLabProgressResponse">;

function makeTopic(overrides: Partial<TopicProgress> & { code: string; title: string; order: number }): TopicProgress {
  return {
    lecture: { step: 0, total: 5, completed: false },
    quiz: { attempted: false, best: null },
    lab: { status: "not_started", score: null },
    independent: null,
    locked: false,
    lock_reason: null,
    locks: { topic: null, lab: null, quiz: null },
    ...overrides,
  };
}

function visit(path: string) {
  window.history.replaceState(null, "", path);
}

beforeEach(() => {
  vi.stubGlobal("WebSocket", undefined);
  window.localStorage.clear();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("CNT-12 / D-03 (#602): resolveContinueTarget", () => {
  it("ochiq laboratoriya oynasini ustuvor tanlaydi", () => {
    const windows: NextWindowData = {
      server_time: "2026-12-22T08:00:00Z",
      open: [
        {
          topic: { code: "M04", title: "Logistik regressiya" },
          mode: "open_now",
          proctored: false,
          state: {
            status: "open",
            opens_at: "2026-12-22T07:00:00Z",
            closes_at: "2026-12-22T12:00:00Z",
          },
        },
      ],
      next: null,
    };
    const progress: MyProgress = {
      topics: [
        makeTopic({
          code: "M02",
          title: "Chiziqli regressiya",
          order: 2,
          lecture: { step: 3, total: 5, completed: false },
        }),
      ],
    };

    const target = resolveContinueTarget(windows, progress, null);
    expect(target).toEqual({
      kind: "open_lab",
      to: "/labs/M04",
      code: "M04",
      title: "Logistik regressiya",
      closesAt: "2026-12-22T12:00:00Z",
    });
  });

  it("ochiq oyna 100 ball bilan tugatilgan bo'lsa, jarayondagi ma'ruza qadamini tanlaydi", () => {
    const windows: NextWindowData = {
      server_time: "2026-12-22T08:00:00Z",
      open: [
        {
          topic: { code: "M01", title: "ML asoslari" },
          mode: "open_now",
          proctored: false,
          state: { status: "open", opens_at: null, closes_at: null },
        },
      ],
      next: null,
    };
    const progress: MyProgress = {
      topics: [
        makeTopic({
          code: "M01",
          title: "ML asoslari",
          order: 1,
          lecture: { step: 4, total: 4, completed: true },
          lab: { status: "submitted", score: "100.00" },
        }),
        makeTopic({
          code: "M02",
          title: "Regressiya",
          order: 2,
          lecture: { step: 2, total: 5, completed: false },
        }),
      ],
    };
    const labProgress: LabProgress = {
      total: 2,
      completed: 1,
      submitted: 1,
      percent: 50,
      items: [
        {
          topic_code: "M01",
          assignment_code: "A01",
          title: "ML asoslari",
          status: "completed",
          best_score: "100.00",
        },
      ],
    };

    const target = resolveContinueTarget(windows, progress, labProgress);
    expect(target).toEqual({
      kind: "lecture_step",
      to: "/topics/M02?step=2",
      code: "M02",
      title: "Regressiya",
      step: 2,
      total: 5,
    });
  });

  it("ochiq oyna yo'q bo'lsa, oxirgi jarayondagi ma'ruza qadamiga (/topics/{code}?step={N}) yo'naltiradi", () => {
    const progress: MyProgress = {
      topics: [
        makeTopic({
          code: "M01",
          title: "ML asoslari",
          order: 1,
          lecture: { step: 1, total: 3, completed: false },
        }),
        makeTopic({
          code: "M03",
          title: "Klassifikatsiya",
          order: 3,
          lecture: { step: 3, total: 6, completed: false },
        }),
      ],
    };
    const target = resolveContinueTarget(null, progress, null);
    expect(target).toEqual({
      kind: "lecture_step",
      to: "/topics/M03?step=3",
      code: "M03",
      title: "Klassifikatsiya",
      step: 3,
      total: 6,
    });
  });

  it("jarayondagi ma'ruza yo'q bo'lsa, jarayondagi laboratoriyaga (/labs/{code}) yo'naltiradi", () => {
    const progress: MyProgress = {
      topics: [
        makeTopic({
          code: "M01",
          title: "ML asoslari",
          order: 1,
          lecture: { step: 3, total: 3, completed: true },
          lab: { status: "in_progress", score: null },
        }),
      ],
    };
    const target = resolveContinueTarget(null, progress, null);
    expect(target).toEqual({
      kind: "in_progress_lab",
      to: "/labs/M01",
      code: "M01",
      title: "ML asoslari",
    });
  });

  it("jarayondagi hech narsa bo'lmasa, keyingi tugallanmagan mavzuni tanlaydi; bo'shda /topics", () => {
    const progress: MyProgress = {
      topics: [
        makeTopic({
          code: "M01",
          title: "ML asoslari",
          order: 1,
          lecture: { step: 3, total: 3, completed: true },
          lab: { status: "submitted", score: "95.00" },
        }),
        makeTopic({
          code: "M02",
          title: "Chiziqli regressiya",
          order: 2,
          lecture: { step: 0, total: 4, completed: false },
        }),
      ],
    };
    expect(resolveContinueTarget(null, progress, null)).toEqual({
      kind: "next_topic",
      to: "/topics/M02",
      code: "M02",
      title: "Chiziqli regressiya",
    });

    expect(resolveContinueTarget(null, null, null)).toEqual({
      kind: "topics",
      to: "/topics",
    });
  });

  it("ma'ruzalar tugagan bo'lsa keyingi topshirilmagan labni, labProgress fallback va barchasi tugaganda ochiq oynani tanlaydi", () => {
    const allLecturesDone: MyProgress = {
      topics: [
        makeTopic({
          code: "M01",
          title: "ML asoslari",
          order: 1,
          lecture: { step: 3, total: 3, completed: true },
          lab: { status: "not_started", score: null },
        }),
      ],
    };
    expect(resolveContinueTarget(null, allLecturesDone, null)).toEqual({
      kind: "next_lab",
      to: "/labs/M01",
      code: "M01",
      title: "ML asoslari",
    });

    const labProgOnly: LabProgress = {
      total: 1,
      completed: 0,
      submitted: 0,
      percent: 0,
      items: [
        {
          topic_code: "M05",
          assignment_code: "A05",
          title: "Daraxtlar",
          status: "in_progress",
          best_score: null,
        },
      ],
    };
    expect(resolveContinueTarget(null, null, labProgOnly)).toEqual({
      kind: "in_progress_lab",
      to: "/labs/M05",
      code: "M05",
      title: "Daraxtlar",
    });

    const completedOpenWindow: NextWindowData = {
      server_time: "2026-12-22T08:00:00Z",
      open: [
        {
          topic: { code: "M01", title: "ML asoslari" },
          mode: "open_now",
          proctored: false,
          state: { status: "open", opens_at: null, closes_at: null },
        },
      ],
      next: null,
    };
    const allDone: MyProgress = {
      topics: [
        makeTopic({
          code: "M01",
          title: "ML asoslari",
          order: 1,
          lecture: { step: 3, total: 3, completed: true },
          lab: { status: "submitted", score: "100.00" },
        }),
      ],
    };
    expect(resolveContinueTarget(completedOpenWindow, allDone, null)).toEqual({
      kind: "open_lab",
      to: "/labs/M01",
      code: "M01",
      title: "ML asoslari",
      closesAt: null,
    });
  });
});

describe("CNT-12 / D-03 (#602): StudentHome 'Davom ettirish' va ochiq/yopiq laboratoriyalar", () => {
  it("takroriy hero o'rniga 'Davom ettirish' kartasi ko'rinadi va ma'ruza qadamiga olib boradi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/membership": () => ({
        status: 200,
        body: { membership: { id: 1, status: "approved", section: "ML-21", section_id: 5, instructor: "Ustoz Karimov" } },
      }),
      "GET /api/me/next-window": () => ({
        status: 200,
        body: {
          server_time: "2026-12-22T08:00:00Z",
          open: [],
          next: {
            topic: { code: "M03", title: "Klassifikatsiya" },
            mode: "scheduled",
            proctored: false,
            state: {
              status: "upcoming",
              opens_at: "2026-12-22T10:00:00Z",
              closes_at: null,
            },
          },
        },
      }),
      "GET /api/me/progress": () => ({
        status: 200,
        body: {
          topics: [
            makeTopic({
              code: "M01",
              title: "ML asoslari",
              order: 1,
              lecture: { step: 4, total: 4, completed: true },
              lab: { status: "submitted", score: "92.00" },
            }),
            makeTopic({
              code: "M02",
              title: "Chiziqli regressiya",
              order: 2,
              lecture: { step: 2, total: 5, completed: false },
              lab: { status: "in_progress", score: null },
            }),
          ],
        },
      }),
      "GET /api/me/labs/progress": () => ({
        status: 200,
        body: {
          total: 2,
          completed: 0,
          submitted: 1,
          percent: 50,
          items: [
            { topic_code: "M01", assignment_code: "A01", title: "ML asoslari", status: "submitted", best_score: "92.00" },
            { topic_code: "M02", assignment_code: "A02", title: "Chiziqli regressiya", status: "in_progress", best_score: null },
          ],
        },
      }),
      "GET /api/course/topics/M02/lecture": () => ({
        status: 200,
        body: {
          topic: { code: "M02", title: "Chiziqli regressiya" },
          title: "Chiziqli regressiya",
          prev: "M01",
          next: "M03",
          steps: [
            { order: 1, title: "Kirish", body: "Matn", question: null },
            { order: 2, title: "Gradient tushish", body: "Davomi", question: null },
            { order: 3, title: "Xulosa", body: "Oxiri", question: null },
          ],
        },
      }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/me/chat": () => ({ status: 200, body: { messages: [], next_before: null, chat_enabled: true } }),
    });

    visit("/");
    const { container } = render(<App />);

    // Takroriy marketing hero (app.tagline) talabaga chiqmaydi
    const continueCard = await screen.findByRole("region", {
      name: messages["studentHome.continue.title"],
    });
    expect(screen.queryByText(messages["app.tagline"])).toBeNull();
    expect(container.querySelector(".home-hero")).toBeNull();

    // Ma'ruza qadami ma'lumoti va progress
    expect(within(continueCard).getByText(/M02\. Chiziqli regressiya/)).toBeInTheDocument();
    expect(within(continueCard).getByText(/2 \/ 5-qadam/)).toBeInTheDocument();
    expect(within(continueCard).getByText("Ma'ruzalar: 1 / 2 ko'rildi")).toBeInTheDocument();

    // Yopiq/boshqa laboratoriyalar ixcham ro'yxatda holat va ball bilan
    expect(screen.getByText(messages["studentHome.labs.otherTitle"])).toBeInTheDocument();
    expect(screen.getByText("92 / 100")).toBeInTheDocument();

    // "Davom ettirish" tugmasini bosish /topics/M02?step=2 ga olib boradi
    const cta = within(continueCard).getByRole("link", {
      name: messages["studentHome.continue.cta"],
    });
    expect(cta).toHaveAttribute("href", "/topics/M02?step=2");
    await userEvent.setup().click(cta);

    await waitFor(() => {
      expect(window.location.pathname).toBe("/topics/M02");
      expect(window.location.search).toBe("?step=2");
    });
    expect(
      await screen.findByRole("heading", { name: "Gradient tushish" }, { timeout: 5000 }),
    ).toBeInTheDocument();
  });

  it("ochiq va yopiq laboratoriyalarni alohida bo'limlarda ko'rsatadi va ochiq labga olib boradi", async () => {
    const now = Date.now();
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/membership": () => ({
        status: 200,
        body: { membership: { id: 1, status: "approved", section: "ML-21", section_id: 5, instructor: "Ustoz" } },
      }),
      "GET /api/me/next-window": () => ({
        status: 200,
        body: {
          server_time: new Date(now).toISOString(),
          open: [
            {
              topic: { code: "M01", title: "ML asoslari" },
              mode: "open_now",
              proctored: false,
              state: {
                status: "open",
                opens_at: new Date(now - 600_000).toISOString(),
                closes_at: new Date(now + 3600_000).toISOString(),
              },
            },
          ],
          next: null,
        },
      }),
      "GET /api/me/labs/progress": () => ({
        status: 200,
        body: {
          total: 2,
          completed: 0,
          submitted: 1,
          percent: 50,
          items: [
            { topic_code: "M01", assignment_code: "A01", title: "ML asoslari", status: "in_progress", best_score: null },
            { topic_code: "M02", assignment_code: "A02", title: "Regressiya", status: "submitted", best_score: "85.00" },
          ],
        },
      }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/me/chat": () => ({ status: 200, body: { messages: [], next_before: null, chat_enabled: true } }),
    });

    visit("/");
    render(<App />);

    const continueCard = await screen.findByRole("region", {
      name: messages["studentHome.continue.title"],
    });
    const cta = within(continueCard).getByRole("link", {
      name: messages["studentHome.continue.cta"],
    });
    expect(cta).toHaveAttribute("href", "/labs/M01");

    // Ochiq va yopiq bo'limlar ajratilgan
    expect(screen.getByRole("heading", { name: messages["studentHome.labs.openTitle"] })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: messages["studentHome.labs.otherTitle"] })).toBeInTheDocument();
    expect(screen.getByText("85 / 100")).toBeInTheDocument();
  });
});

describe("CNT-12 / D-09 (#602): /labs sahifasi (LabsPage)", () => {
  it("yuklanishda Skeleton ko'rsatadi, so'ng holat (belgi+matn), ball, muddat va 'Ochish' tugmasini chiqaradi", async () => {
    let releaseTopics = () => {};
    const topicsGate = new Promise<void>((resolve) => {
      releaseTopics = resolve;
    });

    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: string) => {
        const json = (body: unknown, status = 200) =>
          new Response(JSON.stringify(body), {
            status,
            headers: { "Content-Type": "application/json" },
          });
        if (input === "/api/auth/me") return json(STUDENT);
        if (input === "/api/course/topics") {
          await topicsGate;
          return json({
            course: { slug: "ml", title: "Machine Learning" },
            topics: [
              {
                code: "M01",
                title: "ML asoslari",
                order: 1,
                steps: 3,
                questions: 5,
                lab: { status: "closed", opens_at: null, closes_at: null },
              },
              {
                code: "M02",
                title: "Regressiya",
                order: 2,
                steps: 4,
                questions: 5,
                lab: {
                  status: "open",
                  opens_at: "2026-12-22T07:00:00Z",
                  closes_at: "2026-12-22T12:00:00Z",
                },
              },
              {
                code: "M03",
                title: "Klassifikatsiya",
                order: 3,
                steps: 4,
                questions: 5,
                lab: {
                  status: "upcoming",
                  opens_at: "2026-12-23T09:00:00Z",
                  closes_at: null,
                },
              },
            ],
          });
        }
        if (input === "/api/me/labs/progress") {
          return json({
            total: 3,
            completed: 1,
            submitted: 1,
            percent: 33,
            items: [
              { topic_code: "M01", assignment_code: "A01", title: "ML asoslari", status: "completed", best_score: "100.00" },
              { topic_code: "M02", assignment_code: "A02", title: "Regressiya", status: "in_progress", best_score: null },
              { topic_code: "M03", assignment_code: "A03", title: "Klassifikatsiya", status: "not_started", best_score: null },
            ],
          });
        }
        if (input === "/api/me/progress") {
          return json({
            topics: [
              makeTopic({ code: "M01", title: "ML asoslari", order: 1, lab: { status: "submitted", score: "100.00" } }),
              makeTopic({ code: "M02", title: "Regressiya", order: 2, lab: { status: "in_progress", score: null } }),
              makeTopic({ code: "M03", title: "Klassifikatsiya", order: 3, lab: { status: "not_started", score: null } }),
            ],
          });
        }
        if (input === "/api/labs/M02/work") {
          return json({ version: 1, notebook: null, saved_at: null, policy: "on_time", paste_limit: 200, proctored: false });
        }
        if (input === "/api/labs/M02/help") return json({ requested_at: null, seen_at: null });
        if (input === "/api/labs/M02/messages") return json({ messages: [] });
        if (input === "/api/labs/M02/activity") return new Response(null, { status: 204 });
        return new Response(null, { status: 404 });
      }),
    );

    visit("/labs");
    const { container } = render(<App />);

    // Yuklanishda Skeleton ko'rinadi
    await waitFor(() => {
      expect(container.querySelector(".skeleton-table[aria-busy='true']")).not.toBeNull();
    });

    releaseTopics();

    // Ochiq va yopiq bo'limlar yuklanadi
    const openSection = await screen.findByRole(
      "region",
      { name: messages["labs.openSection"] },
      { timeout: 5000 },
    );
    const otherSection = screen.getByRole("region", { name: messages["labs.otherSection"] });

    expect(screen.getByRole("heading", { level: 1, name: messages["labs.title"] })).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: messages["nav.breadcrumbs"] })).toContainElement(
      screen.getByRole("link", { name: messages["nav.home"] }),
    );

    // Ochiq lab: M02, Jarayonda (icon+text), muddat, "Ochish"
    expect(within(openSection).getByText(/M02/)).toBeInTheDocument();
    expect(within(openSection).getByText(messages["labs.status.in_progress"])).toBeInTheDocument();
    expect(within(openSection).getByText(/Muddat:/)).toBeInTheDocument();
    const openBtn = within(openSection).getByRole("link", { name: messages["labs.open"] });
    expect(openBtn).toHaveAttribute("href", "/labs/M02");

    // Yopiq/rejalashtirilgan lablar: M01 (Topshirilgan, 100 / 100), M03 (Boshlanmagan, Ochiladi:)
    expect(within(otherSection).getByText(messages["labs.status.submitted"])).toBeInTheDocument();
    expect(within(otherSection).getByText("100 / 100")).toBeInTheDocument();
    expect(within(otherSection).getByText(messages["labs.status.not_started"])).toBeInTheDocument();
    expect(within(otherSection).getByText(/Ochiladi:/)).toBeInTheDocument();

    // "Ochish" tugmasi /labs/M02 ga olib boradi
    await userEvent.setup().click(openBtn);
    await waitFor(() => expect(window.location.pathname).toBe("/labs/M02"));
  });

  it("bo'sh ro'yxatda EmptyState ko'rsatadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics": () => ({
        status: 200,
        body: { course: { slug: "ml", title: "ML" }, topics: [] },
      }),
      "GET /api/me/labs/progress": () => ({
        status: 200,
        body: { total: 0, completed: 0, submitted: 0, percent: 0, items: [] },
      }),
      "GET /api/me/progress": () => ({ status: 200, body: { topics: [] } }),
    });

    visit("/labs");
    render(<App />);
    expect(await screen.findByRole("heading", { name: messages["labs.emptyTitle"] })).toBeInTheDocument();
    expect(screen.getByText(messages["labs.emptyHint"])).toBeInTheDocument();
  });

  it("403 va tarmoq xatosida ErrorState hamda Qayta urinish ishlaydi", async () => {
    let fail = true;
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics": () =>
        fail
          ? { status: 500, body: {} }
          : {
              status: 200,
              body: {
                course: { slug: "ml", title: "ML" },
                topics: [
                  {
                    code: "M01",
                    title: "ML asoslari",
                    order: 1,
                    steps: 2,
                    questions: 0,
                    lab: { status: "open", opens_at: null, closes_at: null },
                  },
                ],
              },
            },
      "GET /api/me/labs/progress": () => ({
        status: 200,
        body: { total: 0, completed: 0, submitted: 0, percent: 0, items: [] },
      }),
      "GET /api/me/progress": () => ({ status: 200, body: { topics: [] } }),
    });

    visit("/labs");
    render(<App />);
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(messages["labs.errorTitle"]);

    fail = false;
    await userEvent.setup().click(within(alert).getByRole("button", { name: messages["common.retry"] }));
    expect(await screen.findByText(/M01/)).toBeInTheDocument();

    // 403 holati (guruhga a'zo emas)
    cleanup();
    const calls = mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics": () => ({ status: 403, body: {} }),
      "GET /api/me/labs/progress": () => ({ status: 403, body: {} }),
      "GET /api/me/progress": () => ({ status: 403, body: {} }),
    });
    visit("/labs");
    render(<App />);
    const denied = await screen.findByRole("alert");
    expect(denied).toHaveTextContent(messages["labs.noAccessTitle"]);
    expect(denied).toHaveTextContent(messages["topics.noAccess"]);
    // NFR-12 (#596): a'zo bo'lmagan talaba progress so'ramaydi (konsolda 403 yo'q)
    expect(calls.some((c) => c.path.endsWith("/progress"))).toBe(false);
  });

  it("o'qituvchi ham /labs sahifasini xatosiz ochadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/course/topics": () => ({
        status: 200,
        body: {
          course: { slug: "ml", title: "ML" },
          topics: [
            { code: "M01", title: "ML asoslari", order: 1, steps: 2, questions: 3, lab: null },
          ],
        },
      }),
    });

    visit("/labs");
    render(<App />);
    expect(await screen.findByRole("heading", { level: 1, name: messages["labs.title"] })).toBeInTheDocument();
    expect(await screen.findByText(/M01/)).toBeInTheDocument();
  });
});

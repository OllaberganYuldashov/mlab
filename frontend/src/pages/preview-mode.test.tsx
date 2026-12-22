import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import messages from "../i18n/uz.json";
import { safeNext } from "../nav";
import { mockApi } from "../test-utils";
import { pageTitleForPath } from "../usePageTitle";

vi.mock("../lab/CodeEditor", () => ({
  default: ({
    value,
    label,
    onChange,
  }: {
    value: string;
    label: string;
    onChange?: (value: string) => void;
  }) => (
    <textarea
      aria-label={label}
      defaultValue={value}
      onChange={(e) => onChange?.(e.target.value)}
    />
  ),
}));

const TEACHER = {
  hemis_id: "100000000001",
  full_name: "Ustoz Karimov",
  role: "instructor",
  direction: null,
  must_change_password: false,
  photo_url: null,
};

const STUDENT = {
  hemis_id: "123456789012",
  full_name: "Test Talaba",
  role: "student",
  direction: 1,
  must_change_password: false,
  photo_url: null,
};

const SECTION_5 = {
  id: 5,
  name: "ML-21",
  direction: 1,
  capacity: 30,
  join_enabled: true,
  approved_count: 10,
  has_join_token: false,
};

const SECTION_6 = {
  id: 6,
  name: "ML-22",
  direction: 1,
  capacity: 25,
  join_enabled: true,
  approved_count: 8,
  has_join_token: false,
};

const TOPICS_DATA = {
  course: { slug: "ml", title: "Machine Learning" },
  topics: [
    {
      code: "M01",
      title: "ML asoslari",
      order: 1,
      steps: 3,
      questions: 4,
      lab: null,
    },
    {
      code: "M02",
      title: "Ma'lumotlar",
      order: 2,
      steps: 2,
      questions: 0,
      lab: null,
    },
  ],
};

const ASSIGNMENT = {
  code: "A01",
  title: "Yig'indi",
  level: "basic",
  statement: "`x` ga **3** yozing.",
  params: { n: 3 },
  steps: [
    {
      key: "s1",
      title: "Yig'indi",
      points: 100,
      visible_test: "def test_x(ns, p): assert ns['x'] == p['n']",
    },
  ],
  has_challenge: false,
  challenge: null,
};

function quizSummary(over: Record<string, unknown> = {}) {
  return {
    settings: { questions: 10, minutes: 15, attempts: 2 },
    available_questions: 2,
    used_attempts: 0,
    active_attempt: null,
    attempts: [],
    ...over,
  };
}

function quizAttempt(over: Record<string, unknown> = {}) {
  const now = new Date();
  return {
    id: 77,
    number: 1,
    deadline: new Date(now.getTime() + 15 * 60 * 1000).toISOString(),
    server_time: now.toISOString(),
    submitted_at: null,
    score: null,
    max_score: 2,
    questions: [
      { position: 1, text: "2 + 2?", options: ["3", "4"] },
      { position: 2, text: "ML nima?", options: ["O'rganish", "Qoida"] },
    ],
    ...over,
  };
}

function visit(path: string) {
  window.history.replaceState(null, "", path);
}

beforeEach(() => {
  window.localStorage.clear();
  document.cookie = "csrftoken=tok";
  vi.stubGlobal("WebSocket", undefined);
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

describe("O'qituvchi ko'rib chiqish rejimi — marshrutlar va ruxsat (AGR-10, #604)", () => {
  it("talaba preview marshrutlarini ocha olmaydi (404 NotFound, preview API chaqirilmaydi)", async () => {
    const calls = mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
    });
    visit("/sections/5/preview/labs/M01");
    render(<App />);
    expect(
      await screen.findByRole("heading", { name: messages["notFound.title"] }),
    ).toBeInTheDocument();
    expect(calls.some((c) => c.path.includes("/preview/"))).toBe(false);

    cleanup();
    visit("/sections/5/preview/topics/M01/quiz");
    render(<App />);
    expect(
      await screen.findByRole("heading", { name: messages["notFound.title"] }),
    ).toBeInTheDocument();
    expect(calls.some((c) => c.path.includes("/preview/"))).toBe(false);
  });

  it("sahifa sarlavhalari va safeNext preview marshrutlarini qo'llab-quvvatlaydi", () => {
    expect(pageTitleForPath("/sections/5/preview/labs/M01")).toContain(
      messages["preview.badge"],
    );
    expect(pageTitleForPath("/sections/5/preview/labs/M01")).toContain("M01");
    expect(pageTitleForPath("/sections/5/preview/topics/M01/quiz")).toContain(
      messages["preview.badge"],
    );
    expect(pageTitleForPath("/sections/5/preview/topics/M01/quiz")).toContain(
      "M01",
    );
    expect(safeNext("/sections/5/preview/labs/M01")).toBe(
      "/sections/5/preview/labs/M01",
    );
    expect(safeNext("/sections/5/preview/topics/M01/quiz")).toBe(
      "/sections/5/preview/topics/M01/quiz",
    );
  });
});

describe("Lab ko'rib chiqish rejimi (AGR-10, #604)", () => {
  it("doimiy banner ko'rinadi, preview API'lar chaqiriladi, talaba endpoint'lari chaqirilmaydi va topshirish ishlaydi", async () => {
    const doneSubmission = {
      id: 42,
      kind: "lab",
      status: "done",
      position: 0,
      policy: "practice",
      score: 100,
      final_score: "100.00",
      created_at: "2026-12-20T05:00:00Z",
      finished_at: "2026-12-20T05:00:05Z",
      understanding: "none",
      result: {
        code_error: null,
        steps: [
          {
            key: "s1",
            title: "Yig'indi",
            points: 100,
            score: 100,
            passed: 2,
            total: 2,
            tests: [
              { name: "test_x", visible: true, passed: true, message: "" },
              {
                name: "yashirin test 1",
                visible: false,
                passed: true,
                message: "",
              },
            ],
          },
        ],
      },
    };
    let submitted = false;
    const calls = mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/me/live-count": () => ({
        status: 200,
        body: { count: 0, students: [] },
      }),
      "GET /api/course/topics": () => ({ status: 200, body: TOPICS_DATA }),
      "GET /api/sections/5/preview/labs/M01/assignment": () => ({
        status: 200,
        body: ASSIGNMENT,
      }),
      "GET /api/sections/5/preview/labs/M01/submissions": () => ({
        status: 200,
        body: {
          best_final_score: submitted ? "100.00" : null,
          submissions: submitted ? [doneSubmission] : [],
        },
      }),
      "POST /api/sections/5/preview/labs/M01/submissions": () => {
        submitted = true;
        return {
          status: 202,
          body: {
            ...doneSubmission,
            status: "queued",
            position: 1,
            score: null,
            final_score: null,
            finished_at: null,
            result: undefined,
          },
        };
      },
      "GET /api/sections/5/preview/labs/M01/submissions/42": () => ({
        status: 200,
        body: doneSubmission,
      }),
    });

    visit("/sections/5/preview/labs/M01");
    render(<App />);

    const banner = await screen.findByTestId("preview-banner", {}, { timeout: 5000 });
    expect(banner).toHaveAttribute("role", "status");
    expect(banner).toHaveTextContent(messages["preview.banner"]);
    expect(
      within(banner).getByRole("link", {
        name: messages["preview.backToSection"],
      }),
    ).toHaveAttribute("href", "/sections/5/windows");
    expect(
      within(banner).getByRole("link", {
        name: messages["preview.backToTopics"],
      }),
    ).toHaveAttribute("href", "/topics");

    expect(
      await screen.findByRole("heading", { name: "A01. Yig'indi" }),
    ).toBeInTheDocument();

    // Kod yozib topshirish (poll taymerini fake timers bilan tezlashtiramiz)
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const cell = screen.getByRole("textbox", { name: "Kod katagi 1" });
    fireEvent.change(cell, { target: { value: "x = 3" } });
    fireEvent.click(
      screen.getByRole("button", { name: messages["lab.submit.button"] }),
    );

    expect(
      await screen.findByText("Navbatda: 1-o'rin", { exact: false }),
    ).toBeInTheDocument();

    await act(async () => {
      await vi.advanceTimersByTimeAsync(5500);
    });

    expect(await screen.findByText(/Ball: 100\.00 \/ 100/)).toBeInTheDocument();
    expect(screen.getByText("yashirin test 1")).toBeInTheDocument();

    // Preview endpointlari ishlatildi
    expect(
      calls.some(
        (c) =>
          c.method === "GET" &&
          c.path === "/api/sections/5/preview/labs/M01/assignment",
      ),
    ).toBe(true);
    expect(
      calls.some(
        (c) =>
          c.method === "POST" &&
          c.path === "/api/sections/5/preview/labs/M01/submissions",
      ),
    ).toBe(true);
    expect(
      calls.some(
        (c) =>
          c.method === "GET" &&
          c.path === "/api/sections/5/preview/labs/M01/submissions/42",
      ),
    ).toBe(true);

    // Talaba endpointlarining birortasi chaqirilmadi!
    const forbidden = [
      "/api/labs/M01/work",
      "/api/labs/M01/assignment",
      "/api/labs/M01/submissions",
      "/api/labs/M01/help",
      "/api/labs/M01/messages",
      "/api/labs/M01/comments",
      "/api/labs/M01/activity",
      "/api/labs/M01/events",
      "/api/labs/M01/tutor/status",
      "/api/me/announcements",
      "/api/me/presence",
    ];
    for (const path of forbidden) {
      expect(
        calls.some((c) => c.path === path),
        `talaba endpointi chaqirilmasligi kerak: ${path}`,
      ).toBe(false);
    }
  });

  it("oddiy talabada lab sahifasida preview banner ko'rinmaydi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/labs/M01/work": () => ({
        status: 200,
        body: {
          version: 0,
          notebook: null,
          saved_at: null,
          policy: "on_time",
          paste_limit: 200,
          proctored: false,
        },
      }),
      "GET /api/course/topics": () => ({ status: 200, body: TOPICS_DATA }),
    });
    visit("/labs/M01");
    render(<App />);
    await screen.findByRole("textbox", { name: "Kod katagi 1" });
    expect(screen.queryByTestId("preview-banner")).toBeNull();
    expect(screen.queryByText(messages["preview.banner"])).toBeNull();
  });

  it("409 preview_unavailable, 404 topilmadi va submit 409/429 xatolari tushunarli ko'rsatiladi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/me/live-count": () => ({
        status: 200,
        body: { count: 0, students: [] },
      }),
      "GET /api/course/topics": () => ({ status: 200, body: TOPICS_DATA }),
      "GET /api/sections/5/preview/labs/M01/assignment": () => ({
        status: 409,
        body: {
          code: "preview_unavailable",
          detail:
            "Bu hisobda shu topshiriqning talaba yozuvi bor — ko'rib chiqish mumkin emas.",
        },
      }),
    });
    visit("/sections/5/preview/labs/M01");
    render(<App />);
    expect(
      await screen.findByText(/talaba yozuvi bor — ko'rib chiqish mumkin emas/),
    ).toBeInTheDocument();

    // 404 (guruh/mavzu topilmadi)
    cleanup();
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/me/live-count": () => ({
        status: 200,
        body: { count: 0, students: [] },
      }),
      "GET /api/course/topics": () => ({ status: 200, body: TOPICS_DATA }),
      "GET /api/sections/99/preview/labs/M01/assignment": () => ({
        status: 404,
        body: { detail: "Not found." },
      }),
    });
    visit("/sections/99/preview/labs/M01");
    render(<App />);
    expect(
      await screen.findByText(messages["lecture.notFound"]),
    ).toBeInTheDocument();

    // Submit 409 preview_unavailable va 429 submission_cooldown
    cleanup();
    let mode: "unavailable" | "cooldown" = "unavailable";
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/me/live-count": () => ({
        status: 200,
        body: { count: 0, students: [] },
      }),
      "GET /api/course/topics": () => ({ status: 200, body: TOPICS_DATA }),
      "GET /api/sections/5/preview/labs/M01/assignment": () => ({
        status: 200,
        body: ASSIGNMENT,
      }),
      "GET /api/sections/5/preview/labs/M01/submissions": () => ({
        status: 200,
        body: { best_final_score: null, submissions: [] },
      }),
      "POST /api/sections/5/preview/labs/M01/submissions": () =>
        mode === "unavailable"
          ? {
              status: 409,
              body: {
                code: "preview_unavailable",
                detail: "Ko'rib chiqish mumkin emas.",
              },
            }
          : {
              status: 429,
              body: {
                code: "submission_cooldown",
                detail: "10 soniyadan keyin qayta urining.",
              },
            },
    });
    visit("/sections/5/preview/labs/M01");
    render(<App />);
    await screen.findByRole("heading", { name: "A01. Yig'indi" });
    fireEvent.change(screen.getByRole("textbox", { name: "Kod katagi 1" }), {
      target: { value: "x = 3" },
    });
    fireEvent.click(
      screen.getByRole("button", { name: messages["lab.submit.button"] }),
    );
    expect(
      await screen.findByText("Ko'rib chiqish mumkin emas."),
    ).toBeInTheDocument();

    mode = "cooldown";
    fireEvent.click(
      screen.getByRole("button", { name: messages["lab.submit.button"] }),
    );
    expect(
      await screen.findByText("10 soniyadan keyin qayta urining."),
    ).toBeInTheDocument();
  });
});

describe("Test ko'rib chiqish rejimi (AGR-10, #604)", () => {
  it("doimiy banner ko'rinadi, preview quiz API'lar ishlaydi va urinish limiti cheklamaydi", async () => {
    let used = 3; // settings.attempts = 2 bo'lsa ham preview'da cheklov yo'q!
    const calls = mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/me/live-count": () => ({
        status: 200,
        body: { count: 0, students: [] },
      }),
      "GET /api/sections/5/preview/topics/M01/quiz": () => ({
        status: 200,
        body: quizSummary({ used_attempts: used }),
      }),
      "POST /api/sections/5/preview/topics/M01/quiz/attempts": () => ({
        status: 201,
        body: quizAttempt(),
      }),
      "PATCH /api/sections/5/preview/quiz/attempts/77/answers": () => ({
        status: 200,
        body: { saved: 1, server_time: new Date().toISOString() },
      }),
      "POST /api/sections/5/preview/quiz/attempts/77/submit": () => {
        used = 4;
        return {
          status: 200,
          body: quizAttempt({
            submitted_at: new Date().toISOString(),
            score: 2,
            questions: [
              {
                position: 1,
                text: "2 + 2?",
                options: ["3", "4"],
                chosen: 1,
                answer: 1,
                correct: true,
              },
              {
                position: 2,
                text: "ML nima?",
                options: ["O'rganish", "Qoida"],
                chosen: 0,
                answer: 0,
                correct: true,
              },
            ],
          }),
        };
      },
    });
    const user = userEvent.setup();
    visit("/sections/5/preview/topics/M01/quiz");
    render(<App />);

    const banner = await screen.findByTestId("preview-banner");
    expect(banner).toHaveTextContent(messages["preview.banner"]);

    // Urinish limiti oshgan bo'lsa ham boshlash/qayta urinish tugmasi bor
    const retryBtn = await screen.findByRole("button", {
      name: messages["quiz.retry"],
    });
    await user.click(retryBtn);

    expect(await screen.findByText("2 + 2?", { exact: false })).toBeInTheDocument();
    expect(screen.getByTestId("preview-banner")).toBeInTheDocument();

    await user.click(screen.getByRole("radio", { name: "B) 4" }));
    await user.click(screen.getByRole("radio", { name: "A) O'rganish" }));
    await user.click(
      screen.getByRole("button", { name: messages["quiz.submit"] }),
    );

    expect(await screen.findByText("Natija: 2 / 2")).toBeInTheDocument();
    expect(screen.getByTestId("preview-banner")).toBeInTheDocument();

    expect(
      calls.some(
        (c) =>
          c.method === "GET" &&
          c.path === "/api/sections/5/preview/topics/M01/quiz",
      ),
    ).toBe(true);
    expect(
      calls.some(
        (c) =>
          c.method === "POST" &&
          c.path === "/api/sections/5/preview/topics/M01/quiz/attempts",
      ),
    ).toBe(true);
    expect(
      calls.some(
        (c) =>
          c.method === "PATCH" &&
          c.path === "/api/sections/5/preview/quiz/attempts/77/answers",
      ),
    ).toBe(true);
    expect(
      calls.some(
        (c) =>
          c.method === "POST" &&
          c.path === "/api/sections/5/preview/quiz/attempts/77/submit",
      ),
    ).toBe(true);
    expect(calls.some((c) => c.path.startsWith("/api/course/"))).toBe(false);
    expect(calls.some((c) => c.path === "/api/me/presence")).toBe(false);
  });

  it("oddiy talabada test sahifasida preview banner ko'rinmaydi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics/M01/quiz": () => ({
        status: 200,
        body: quizSummary(),
      }),
    });
    visit("/topics/M01/quiz");
    render(<App />);
    await screen.findByRole("button", { name: messages["quiz.start"] });
    expect(screen.queryByTestId("preview-banner")).toBeNull();
  });
});

describe("Kirish tugmalari — Guruh va Mavzular sahifalari (AGR-10, #604)", () => {
  it("SectionPage va SectionWindowsPanel o'qituvchiga 'Talaba kabi sinab ko'rish' havolalarini beradi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/me/live-count": () => ({
        status: 200,
        body: { count: 0, students: [] },
      }),
      "GET /api/sections": () => ({
        status: 200,
        body: { results: [SECTION_5] },
      }),
      "GET /api/sections/5": () => ({ status: 200, body: SECTION_5 }),
      "GET /api/sections/5/windows": () => ({
        status: 200,
        body: {
          server_time: "2026-12-20T05:00:00Z",
          windows: [
            {
              topic: { code: "M01", title: "Kirish", order: 1 },
              mode: "closed",
              proctored: false,
              state: { status: "closed", opens_at: null, closes_at: null },
            },
          ],
        },
      }),
      "GET /api/sections/5/deadlines": () => ({
        status: 200,
        body: { deadlines: [] },
      }),
    });

    visit("/sections/5/windows");
    render(<App />);

    // Sarlavhada "Talaba kabi sinab ko'rish" havolasi
    expect(
      await screen.findByRole("link", { name: messages["preview.cta"] }),
    ).toHaveAttribute("href", "/sections/5/windows");

    // Oynalar jadvalida yopiq mavzu uchun ham lab va test sinab ko'rish havolalari
    const table = await screen.findByRole("table");
    const row = within(table).getByText("M01 Kirish").closest("tr") as HTMLElement;
    const labLink = within(row).getByRole("link", {
      name: /Labni sinab ko'rish/,
    });
    expect(labLink).toHaveAttribute("href", "/sections/5/preview/labs/M01");
    const quizLink = within(row).getByRole("link", {
      name: /Testni sinab ko'rish/,
    });
    expect(quizLink).toHaveAttribute(
      "href",
      "/sections/5/preview/topics/M01/quiz",
    );
  });

  it("TopicsPage o'qituvchiga guruh tanlash va 'Talaba kabi sinab ko'rish' tugmalarini ko'rsatadi, talabaga — yo'q", async () => {
    const teacherCalls = mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/me/live-count": () => ({
        status: 200,
        body: { count: 0, students: [] },
      }),
      "GET /api/course/topics": () => ({ status: 200, body: TOPICS_DATA }),
      "GET /api/sections": () => ({
        status: 200,
        body: { results: [SECTION_5, SECTION_6] },
      }),
    });

    visit("/topics");
    render(<App />);
    const user = userEvent.setup();

    const items = await screen.findAllByRole("listitem");
    const m01 = within(items[0] as HTMLElement);
    const m02 = within(items[1] as HTMLElement);

    await waitFor(() => {
      expect(
        m01.getByRole("link", { name: messages["preview.tryLab"] }),
      ).toHaveAttribute("href", "/sections/5/preview/labs/M01");
    });
    expect(
      m01.getByRole("link", { name: messages["preview.tryQuiz"] }),
    ).toHaveAttribute("href", "/sections/5/preview/topics/M01/quiz");
    // M02 da savollar yo'q — faqat lab preview
    expect(
      m02.getByRole("link", { name: messages["preview.tryLab"] }),
    ).toHaveAttribute("href", "/sections/5/preview/labs/M02");
    expect(
      m02.queryByRole("link", { name: messages["preview.tryQuiz"] }),
    ).toBeNull();

    // Boshqa guruh tanlansa — barcha preview havolalari yangilanadi
    await user.selectOptions(
      screen.getByLabelText(messages["preview.sectionSelect"]),
      "6",
    );
    expect(
      m01.getByRole("link", { name: messages["preview.tryLab"] }),
    ).toHaveAttribute("href", "/sections/6/preview/labs/M01");
    expect(
      m01.getByRole("link", { name: messages["preview.tryQuiz"] }),
    ).toHaveAttribute("href", "/sections/6/preview/topics/M01/quiz");
    expect(teacherCalls.some((c) => c.path === "/api/sections")).toBe(true);

    // Talabada "Talaba kabi sinab ko'rish" yo'q va /api/sections chaqirilmaydi
    cleanup();
    const studentCalls = mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics": () => ({
        status: 200,
        body: {
          course: { slug: "ml", title: "Machine Learning" },
          topics: [
            {
              code: "M01",
              title: "ML asoslari",
              order: 1,
              steps: 3,
              questions: 4,
              lab: { status: "open", opens_at: null, closes_at: null },
            },
          ],
        },
      }),
    });
    visit("/topics");
    render(<App />);
    await screen.findByRole("link", { name: "M01. ML asoslari" });
    expect(
      screen.queryByRole("link", { name: messages["preview.tryLab"] }),
    ).toBeNull();
    expect(
      screen.queryByRole("link", { name: messages["preview.tryQuiz"] }),
    ).toBeNull();
    expect(studentCalls.some((c) => c.path === "/api/sections")).toBe(false);
  });
});

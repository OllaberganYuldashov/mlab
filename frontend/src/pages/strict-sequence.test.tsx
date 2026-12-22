import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import messages from "../i18n/uz.json";
import { parseSequenceLock } from "../sequenceLock";
import { mockApi } from "../test-utils";
import SectionSettingsPanel from "./SectionSettingsPanel";

const TEACHER = {
  hemis_id: "100000000001",
  full_name: "Ustoz Karimov",
  role: "instructor",
  direction: null,
  must_change_password: false,
};

const STUDENT = {
  hemis_id: "123456789012",
  full_name: "Sinov Talaba",
  role: "student",
  direction: 1,
  must_change_password: false,
};

const SETTINGS_DEFAULTS = {
  ai_enabled: true,
  ai_max_mode: "explain",
  practice_after_close: false,
  late_hours: 0,
  chat_enabled: true,
  late_penalty_percent: 0,
};

const SETTINGS_OVERRIDES = {
  ai_enabled: null,
  ai_max_mode: null,
  practice_after_close: null,
  late_hours: null,
  chat_enabled: null,
};

function makeSettings(strictSequence = false) {
  return {
    course_defaults: SETTINGS_DEFAULTS,
    overrides: SETTINGS_OVERRIDES,
    effective: { ...SETTINGS_DEFAULTS, strict_sequence: strictSequence },
  };
}

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((res) => {
    resolve = res;
  });
  return { promise, resolve };
}

function visit(path: string) {
  window.history.replaceState(null, "", path);
}

beforeEach(() => {
  document.cookie = "csrftoken=tok";
  vi.stubGlobal("WebSocket", undefined);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("parseSequenceLock (ACC-13, #603)", () => {
  it("403 sequence_locked javobini o'qiydi va detail bo'lmasa uz.json zaxirasini beradi", () => {
    expect(
      parseSequenceLock({
        status: 403,
        data: {
          code: "sequence_locked",
          reason: "previous_topic",
          topic: "M01",
          detail: "Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.",
        },
      }),
    ).toEqual({
      reason: "previous_topic",
      topic: "M01",
      detail: "Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.",
    });

    expect(
      parseSequenceLock({
        status: 403,
        data: { code: "sequence_locked", reason: "lecture" },
      }),
    ).toEqual({
      reason: "lecture",
      topic: null,
      detail: messages["sequence.lecture"],
    });

    expect(
      parseSequenceLock({
        status: 403,
        data: { code: "sequence_locked", reason: "lab" },
      }),
    ).toEqual({
      reason: "lab",
      topic: null,
      detail: messages["sequence.lab"],
    });

    expect(
      parseSequenceLock({
        status: 403,
        data: { code: "sequence_locked", reason: "previous_topic", topic: "M01" },
      }),
    ).toEqual({
      reason: "previous_topic",
      topic: "M01",
      detail: messages["sequence.previous_topic"].replace("{title}", "M01"),
    });

    expect(
      parseSequenceLock({
        status: 403,
        data: { code: "sequence_locked", reason: "unknown" },
      }),
    ).toEqual({
      reason: null,
      topic: null,
      detail: messages["sequence.lockedTitle"],
    });
  });

  it("oddiy 403 yoki boshqa xatolarda null qaytaradi", () => {
    expect(parseSequenceLock({ status: 403, data: { detail: "Ruxsat yo'q" } })).toBeNull();
    expect(parseSequenceLock({ status: 404, data: { code: "sequence_locked" } })).toBeNull();
    expect(parseSequenceLock({ status: 403, data: null })).toBeNull();
  });
});

describe("SectionSettingsPanel — qat'iy ketma-ketlik switch (ACC-13, #603)", () => {
  it("switch strict_sequence ni PATCH qiladi, tushuntirishni ko'rsatadi va dblclick'dan himoyalangan", async () => {
    const gate = deferred<Response>();
    const patches: unknown[] = [];
    let current = false;

    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const method = (init?.method ?? "GET").toUpperCase();
      const url = new URL(typeof input === "string" ? input : input.toString(), window.location.origin);
      if (method === "GET" && url.pathname === "/api/sections/5/settings") {
        return new Response(JSON.stringify(makeSettings(current)), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      if (method === "PATCH" && url.pathname === "/api/sections/5/settings") {
        const body = init?.body ? JSON.parse(String(init.body)) : null;
        patches.push(body);
        if (patches.length === 1) {
          return gate.promise;
        }
        current = Boolean(body?.strict_sequence);
        return new Response(JSON.stringify(makeSettings(current)), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      return new Response("{}", { status: 404, headers: { "Content-Type": "application/json" } });
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<SectionSettingsPanel sectionId={5} />);
    const sw = await screen.findByRole("switch", {
      name: messages["settings.strict_sequence"],
    });
    expect(sw).toHaveAttribute("aria-checked", "false");
    expect(screen.getByText(messages["settings.strict_sequence.help"])).toBeInTheDocument();
    expect(screen.getByText("Qat'iy ketma-ketlik hozir: O'chirilgan")).toBeInTheDocument();

    const user = userEvent.setup();
    await user.dblClick(sw);
    expect(sw).toBeDisabled();
    expect(patches).toEqual([{ strict_sequence: true }]);

    current = true;
    gate.resolve(
      new Response(JSON.stringify(makeSettings(true)), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );

    await waitFor(() => expect(sw).toHaveAttribute("aria-checked", "true"));
    expect(sw).not.toBeDisabled();
    expect(screen.getByText("Qat'iy ketma-ketlik hozir: Yoqilgan")).toBeInTheDocument();

    await user.click(sw);
    await waitFor(() => expect(sw).toHaveAttribute("aria-checked", "false"));
    expect(patches).toEqual([{ strict_sequence: true }, { strict_sequence: false }]);
  });
});

describe("TopicsPage — qulf belgisi va sabab (ACC-13, #603)", () => {
  const TOPICS = {
    course: { slug: "ml", title: "Machine Learning" },
    topics: [
      {
        code: "M01",
        title: "ML asoslari",
        order: 1,
        steps: 3,
        questions: 5,
        lab: { status: "open", opens_at: null, closes_at: null },
      },
      {
        code: "M02",
        title: "Chiziqli regressiya",
        order: 2,
        steps: 4,
        questions: 5,
        lab: { status: "open", opens_at: null, closes_at: null },
      },
      {
        code: "M03",
        title: "Tasniflash",
        order: 3,
        steps: 4,
        questions: 5,
        lab: { status: "open", opens_at: null, closes_at: null },
      },
    ],
  };

  it("ochiq, qisman qulflangan (lab/test) va to'liq qulflangan mavzularni belgi + sabab bilan ko'rsatadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics": () => ({ status: 200, body: TOPICS }),
      "GET /api/me/progress": () => ({
        status: 200,
        body: {
          topics: [
            {
              code: "M01",
              title: "ML asoslari",
              order: 1,
              lecture: { max_step: 3, total_steps: 3, done: true },
              quiz: { attempted: false, best: null },
              lab: { status: "not_started", score: null },
              independent: null,
              locked: false,
              lock_reason: null,
              locks: {
                topic: null,
                lab: null,
                quiz: {
                  reason: "lab",
                  topic: null,
                  detail: "Avval shu mavzu laboratoriyasini topshiring.",
                },
              },
            },
            {
              code: "M02",
              title: "Chiziqli regressiya",
              order: 2,
              lecture: { max_step: 1, total_steps: 4, done: false },
              quiz: { attempted: false, best: null },
              lab: { status: "not_started", score: null },
              independent: null,
              locked: false,
              lock_reason: null,
              locks: {
                topic: null,
                lab: {
                  reason: "lecture",
                  topic: null,
                  detail: "Avval shu mavzu ma'ruzasini oxirigacha ko'ring.",
                },
                quiz: {
                  reason: "lecture",
                  topic: null,
                  detail: "Avval shu mavzu ma'ruzasini oxirigacha ko'ring.",
                },
              },
            },
            {
              code: "M03",
              title: "Tasniflash",
              order: 3,
              lecture: { max_step: 0, total_steps: 4, done: false },
              quiz: { attempted: false, best: null },
              lab: { status: "not_started", score: null },
              independent: null,
              locked: true,
              lock_reason: "Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.",
              locks: {
                topic: {
                  reason: "previous_topic",
                  topic: "M01",
                  detail: "Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.",
                },
                lab: {
                  reason: "previous_topic",
                  topic: "M01",
                  detail: "Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.",
                },
                quiz: {
                  reason: "previous_topic",
                  topic: "M01",
                  detail: "Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.",
                },
              },
            },
          ],
        },
      }),
    });

    visit("/topics");
    render(<App />);
    await screen.findByRole("heading", { name: "Machine Learning" });

    const items = screen.getAllByRole("listitem");
    const m01 = items[0] as HTMLElement;
    const m02 = items[1] as HTMLElement;
    const m03 = items[2] as HTMLElement;

    // M01: mavzu va lab ochiq, faqat test yopiq
    expect(m01).not.toHaveAttribute("data-locked", "true");
    expect(within(m01).getByRole("link", { name: messages["topics.action.lab"] })).toHaveAttribute("href", "/labs/M01");
    expect(within(m01).queryByRole("link", { name: messages["topics.quiz"] })).toBeNull();
    expect(within(m01).getByText(messages["sequence.quizLocked"])).toBeInTheDocument();
    expect(within(m01).getByText("Avval shu mavzu laboratoriyasini topshiring.")).toBeInTheDocument();
    expect(m01.querySelector("[data-lock-icon]")).not.toBeNull();

    // M02: ma'ruza tugamagan -> lab ham, test ham yopiq, sabab bitta marta chiqadi
    expect(within(m02).queryByRole("link", { name: messages["topics.action.lab"] })).toBeNull();
    expect(within(m02).getByText(messages["sequence.labLocked"])).toBeInTheDocument();
    expect(within(m02).getByText(messages["sequence.quizLocked"])).toBeInTheDocument();
    expect(within(m02).getAllByText("Avval shu mavzu ma'ruzasini oxirigacha ko'ring.")).toHaveLength(1);

    // M03: butunlay qulflangan
    expect(m03).toHaveAttribute("data-locked", "true");
    expect(within(m03).getByText(messages["sequence.locked"])).toBeInTheDocument();
    expect(
      within(m03).getByText("Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test."),
    ).toBeInTheDocument();
    expect(m03.querySelector("[data-lock-icon]")).not.toBeNull();
  });

  it("o'qituvchi uchun /api/me/progress so'ralmaydi va mavzular odatdagidek ochiladi", async () => {
    const calls = mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/course/topics": () => ({ status: 200, body: TOPICS }),
    });
    visit("/topics");
    render(<App />);
    await screen.findByRole("heading", { name: "Machine Learning" });
    expect(calls.some((c) => c.path === "/api/me/progress")).toBe(false);
    expect(screen.queryByText(messages["sequence.locked"])).toBeNull();
  });
});

describe("403 sequence_locked sahifalarda qulf holati (ACC-13, #603)", () => {
  it("LabPage: 403 sequence_locked (previous_topic va lecture) qulf belgisi, sabab va havola ko'rsatadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/labs/M02/work": () => ({
        status: 403,
        body: {
          code: "sequence_locked",
          reason: "previous_topic",
          topic: "M01",
          detail: "Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.",
        },
      }),
      "GET /api/course/topics": () => ({ status: 200, body: { course: { slug: "ml", title: "ML" }, topics: [] } }),
    });
    visit("/labs/M02");
    render(<App />);
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveAttribute("data-sequence-locked", "true");
    expect(alert.querySelector("[data-lock-icon]")).not.toBeNull();
    expect(alert).toHaveTextContent(messages["sequence.lockedTitle"]);
    expect(alert).toHaveTextContent("Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.");
    expect(within(alert).getByRole("link", { name: "M01 mavzusiga o'tish" })).toHaveAttribute("href", "/topics/M01");

    cleanup();
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/labs/M01/work": () => ({
        status: 403,
        body: {
          code: "sequence_locked",
          reason: "lecture",
          detail: "Avval shu mavzu ma'ruzasini oxirigacha ko'ring.",
        },
      }),
      "GET /api/course/topics": () => ({ status: 200, body: { course: { slug: "ml", title: "ML" }, topics: [] } }),
    });
    visit("/labs/M01");
    render(<App />);
    const lectureLock = await screen.findByRole("alert");
    expect(lectureLock).toHaveTextContent("Avval shu mavzu ma'ruzasini oxirigacha ko'ring.");
    expect(within(lectureLock).getByRole("link", { name: messages["sequence.goLecture"] })).toHaveAttribute(
      "href",
      "/topics/M01",
    );
  });

  it("QuizPage: GET yoki POST 403 sequence_locked qulf belgisi, sabab va lab havolasini ko'rsatadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics/M01/quiz": () => ({
        status: 403,
        body: {
          code: "sequence_locked",
          reason: "lab",
          detail: "Avval shu mavzu laboratoriyasini topshiring.",
        },
      }),
    });
    visit("/topics/M01/quiz");
    render(<App />);
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveAttribute("data-sequence-locked", "true");
    expect(alert.querySelector("[data-lock-icon]")).not.toBeNull();
    expect(alert).toHaveTextContent("Avval shu mavzu laboratoriyasini topshiring.");
    expect(within(alert).getByRole("link", { name: messages["sequence.goLab"] })).toHaveAttribute("href", "/labs/M01");

    // POST /attempts 403 sequence_locked holati
    cleanup();
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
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
      "POST /api/course/topics/M01/quiz/attempts": () => ({
        status: 403,
        body: {
          code: "sequence_locked",
          reason: "lab",
          detail: "Avval shu mavzu laboratoriyasini topshiring.",
        },
      }),
    });
    visit("/topics/M01/quiz");
    render(<App />);
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: messages["quiz.start"] }));
    const postAlert = await screen.findByRole("alert");
    expect(postAlert).toHaveAttribute("data-sequence-locked", "true");
    expect(postAlert).toHaveTextContent("Avval shu mavzu laboratoriyasini topshiring.");
  });

  it("LecturePage va IndependentPage: 403 sequence_locked qulf holatini ko'rsatadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics/M02/lecture": () => ({
        status: 403,
        body: {
          code: "sequence_locked",
          reason: "previous_topic",
          topic: "M01",
          detail: "Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.",
        },
      }),
    });
    visit("/topics/M02");
    render(<App />);
    const lecAlert = await screen.findByRole("alert");
    expect(lecAlert).toHaveAttribute("data-sequence-locked", "true");
    expect(lecAlert.querySelector("[data-lock-icon]")).not.toBeNull();
    expect(lecAlert).toHaveTextContent("Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.");
    expect(within(lecAlert).getByRole("link", { name: "M01 mavzusiga o'tish" })).toHaveAttribute("href", "/topics/M01");

    cleanup();
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/labs/M02/independent": () => ({
        status: 403,
        body: {
          code: "sequence_locked",
          reason: "previous_topic",
          topic: "M01",
          detail: "Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.",
        },
      }),
    });
    visit("/labs/M02/independent");
    render(<App />);
    const indAlert = await screen.findByRole("alert");
    expect(indAlert).toHaveAttribute("data-sequence-locked", "true");
    expect(indAlert.querySelector("[data-lock-icon]")).not.toBeNull();
    expect(indAlert).toHaveTextContent("Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.");
    expect(within(indAlert).getByRole("link", { name: "M01 mavzusiga o'tish" })).toHaveAttribute("href", "/topics/M01");
  });
});

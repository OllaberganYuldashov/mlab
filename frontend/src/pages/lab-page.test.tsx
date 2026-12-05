import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";

vi.mock("../lab/CodeEditor", () => ({
  default: ({
    value,
    label,
    onPaste,
  }: {
    value: string;
    label: string;
    onPaste?: (size: number) => boolean;
  }) => (
    <textarea
      aria-label={label}
      defaultValue={value}
      onPaste={(e) => {
        if (onPaste && !onPaste(e.clipboardData.getData("text/plain").length))
          e.preventDefault();
      }}
    />
  ),
}));

const STUDENT = {
  hemis_id: "123456789012",
  full_name: "Test Talaba",
  role: "student",
  direction: 1,
  must_change_password: false,
};
const topics = (lab: Record<string, unknown>) => ({
  status: 200,
  body: {
    course: { slug: "ml", title: "ML" },
    topics: [
      {
        code: "M01",
        title: "ML asoslari",
        order: 1,
        steps: 1,
        questions: 0,
        lab,
      },
    ],
  },
});

function visit(path: string) {
  window.history.replaceState(null, "", path);
}

beforeEach(() => vi.stubGlobal("WebSocket", undefined));
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("laboratoriya sahifasi (LAB-07)", () => {
  it("ochiq: topshiriq paneli, saqlangan notebook, AI joyi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/labs/M01/work": () => ({
        status: 200,
        body: {
          version: 3,
          notebook: {
            format: 1,
            cells: [{ id: "a", type: "code", source: "print('saqlangan')" }],
          },
          saved_at: "2026-11-24T05:00:00Z",
          policy: "on_time",
        },
      }),
      "GET /api/course/topics": () =>
        topics({ status: "open", opens_at: null, closes_at: null }),
    });
    visit("/labs/M01");
    render(<App />);
    expect(
      await screen.findByRole("heading", {
        name: "M01. ML asoslari — laboratoriya",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("complementary", { name: messages["lab.task.title"] }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("complementary", { name: messages["lab.tutor.title"] }),
    ).toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: "Kod katagi 1" })).toHaveValue(
      "print('saqlangan')",
    );
  });

  it("yopiq: keyingi ochilish vaqti, notebook yo'q", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/labs/M01/work": () => ({
        status: 200,
        body: { version: 0, notebook: null, saved_at: null, policy: "closed" },
      }),
      "GET /api/course/topics": () =>
        topics({
          status: "upcoming",
          opens_at: "2026-12-01T05:00:00Z",
          closes_at: "2026-12-01T06:20:00Z",
        }),
    });
    visit("/labs/M01");
    render(<App />);
    expect(
      await screen.findByText(/Laboratoriya hozir yopiq. Ochiladi:/),
    ).toHaveTextContent("10:00");
    expect(
      screen.queryByRole("region", { name: messages["lab.notebook"] }),
    ).toBeNull();
  });

  it("mashq rejimi belgisi va yopiq (vaqtsiz)", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/labs/M01/work": () => ({
        status: 200,
        body: {
          version: 0,
          notebook: null,
          saved_at: null,
          policy: "practice",
        },
      }),
      "GET /api/course/topics": () => ({ status: 500, body: {} }),
    });
    visit("/labs/M01");
    render(<App />);
    expect(
      await screen.findByText(messages["lab.policy.practice"]),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "M01 — laboratoriya" }),
    ).toBeInTheDocument();
  });

  it("a'zo emas va noma'lum mavzu", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/labs/M01/work": () => ({ status: 403, body: {} }),
      "GET /api/course/topics": () => ({ status: 403, body: {} }),
    });
    visit("/labs/M01");
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      messages["topics.noAccess"],
    );
  });

  it("INT-01: chegaradan katta paste rad etiladi va qayd qilinadi; nazorat rejimi", async () => {
    const events: unknown[] = [];
    const work = (proctored: boolean) => ({
      status: 200,
      body: {
        version: 0,
        notebook: null,
        saved_at: null,
        policy: "on_time",
        paste_limit: 5,
        proctored,
      },
    });
    let proctored = false;
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/labs/M01/work": () => work(proctored),
      "GET /api/course/topics": () =>
        topics({ status: "open", opens_at: null, closes_at: null }),
      "POST /api/labs/M01/events": (call) => {
        events.push(call.body);
        return { status: 201, body: { blocked: false } };
      },
    });
    visit("/labs/M01");
    render(<App />);
    const cell = await screen.findByRole("textbox", { name: "Kod katagi 1" });
    fireEvent.paste(cell, { clipboardData: { getData: () => "abc" } });
    expect(screen.queryByRole("alert")).toBeNull();
    fireEvent.paste(cell, { clipboardData: { getData: () => "abcdef" } });
    expect(screen.getByRole("alert")).toHaveTextContent("ko'pi bilan 5 belgi");
    await waitFor(() => expect(events).toHaveLength(2));
    expect(events[1]).toMatchObject({ kind: "paste", size: 6 });

    cleanup();
    proctored = true;
    render(<App />);
    const again = await screen.findByRole("textbox", { name: "Kod katagi 1" });
    expect(screen.getByText(messages["lab.proctored"])).toBeInTheDocument();
    fireEvent.paste(again, { clipboardData: { getData: () => "a" } });
    expect(screen.getByRole("alert")).toHaveTextContent(
      messages["lab.paste.proctored"],
    );
  });

  it("INT-05: nazorat rejimida tab almashtirish qayd qilinadi, oddiy rejimda — yo'q", async () => {
    const events: unknown[] = [];
    let proctored = false;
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
          proctored,
        },
      }),
      "GET /api/course/topics": () =>
        topics({ status: "open", opens_at: null, closes_at: null }),
      "PUT /api/labs/M01/work": () => ({
        status: 200,
        body: { version: 1, saved_at: "2026-11-27T10:00:00Z", policy: "on_time" },
      }),
      "POST /api/labs/M01/events": (call) => {
        events.push(call.body);
        return { status: 201, body: { blocked: false, recorded: true } };
      },
    });
    const hide = () => {
      Object.defineProperty(document, "visibilityState", { configurable: true, value: "hidden" });
      try {
        fireEvent(document, new Event("visibilitychange"));
      } finally {
        Object.defineProperty(document, "visibilityState", { configurable: true, value: "visible" });
      }
    };
    // React 19 passive useEffect (visibilitychange tinglovchisi) DOM commit'dan keyin asinxron
    // birikadi (#401): yuklamada `findByRole` effekt ishga tushmasidan oldin tugashi mumkin.
    const addListener = vi.spyOn(document, "addEventListener");
    const visibilityAdds = () =>
      addListener.mock.calls.filter(([name]) => name === "visibilitychange").length;
    try {
      visit("/labs/M01");
      render(<App />);
      await screen.findByRole("textbox", { name: "Kod katagi 1" });
      await waitFor(() => expect(visibilityAdds()).toBe(1));
      hide();
      expect(events).toEqual([]);

      cleanup();
      addListener.mockClear();
      proctored = true;
      render(<App />);
      await screen.findByText(messages["lab.proctored"]);
      await waitFor(() => expect(visibilityAdds()).toBe(2));
      hide();
      await waitFor(() => expect(events).toEqual([{ kind: "tab_hidden" }]));
    } finally {
      addListener.mockRestore();
    }
  });

  it("UI-10 (#351): chap va o'ng panellarni yig'ib-ochish va localStorage saqlanishi", async () => {
    window.localStorage.removeItem("mlab.lab.taskCollapsed");
    window.localStorage.removeItem("mlab.lab.tutorCollapsed");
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
      "GET /api/course/topics": () =>
        topics({ status: "open", opens_at: null, closes_at: null }),
    });
    visit("/labs/M01");
    render(<App />);
    const user = userEvent.setup();
    await screen.findByRole("heading", { name: messages["lab.task.title"] });
    expect(screen.getByRole("heading", { name: messages["lab.tutor.title"] })).toBeInTheDocument();

    // Chap panelni yig'ish.
    await user.click(screen.getByRole("button", { name: `« ${messages["lab.panel.collapseTask"]}` }));
    expect(screen.queryByRole("heading", { name: messages["lab.task.title"] })).not.toBeInTheDocument();
    expect(window.localStorage.getItem("mlab.lab.taskCollapsed")).toBe("1");

    // O'ng panelni yig'ish.
    await user.click(screen.getByRole("button", { name: `${messages["lab.panel.collapseTutor"]} »` }));
    expect(screen.queryByRole("heading", { name: messages["lab.tutor.title"] })).not.toBeInTheDocument();
    expect(window.localStorage.getItem("mlab.lab.tutorCollapsed")).toBe("1");

    // Qayta ochish.
    await user.click(screen.getByRole("button", { name: new RegExp(messages["lab.panel.expandTask"]) }));
    await user.click(screen.getByRole("button", { name: new RegExp(messages["lab.panel.expandTutor"]) }));
    expect(screen.getByRole("heading", { name: messages["lab.task.title"] })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: messages["lab.tutor.title"] })).toBeInTheDocument();
  });
});

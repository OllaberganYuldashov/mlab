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
    onChange,
    onRun,
    onPaste,
  }: {
    value: string;
    label: string;
    onChange?: (value: string) => void;
    onRun?: (action?: "stay" | "next" | "insert") => void;
    onPaste?: (size: number) => boolean;
  }) => (
    <textarea
      aria-label={label}
      defaultValue={value}
      onChange={(e) => onChange?.(e.target.value)}
      onKeyDown={(e) => {
        if (e.key === "Enter" && e.shiftKey) {
          e.preventDefault();
          onRun?.("next");
        }
      }}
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
      await screen.findByRole(
        "heading",
        {
          name: "M01. ML asoslari — laboratoriya",
        },
        { timeout: 3000 },
      ),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("region", { name: messages["lab.task.title"] }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("region", { name: messages["lab.tutor.title"] }),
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
    // LAB-04 (#597): saqlangan ish bo'lmasa bo'sh laboratoriya `import mlab` katagi bilan ochiladi.
    expect(screen.getByRole("textbox", { name: "Kod katagi 1" })).toHaveValue(
      "import mlab\n",
    );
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

  it("NFR-14 (#446): SaveIndicator holatlari (saved, conflict, closed, error, offline), resize, insertCode va StreamlitPanel", async () => {
    window.localStorage.clear();
    let putMode: "ok" | "conflict" | "closed" | "error" | "offline" = "ok";
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/labs/M01/work": () => ({
        status: 200,
        body: {
          version: 1,
          notebook: { format: 1, cells: [{ id: "c1", type: "code", source: "x = 1" }] },
          saved_at: "2026-12-05T05:00:00Z",
          policy: "on_time",
          paste_limit: 200,
          proctored: false,
        },
      }),
      "GET /api/course/topics": () =>
        topics({ status: "open", opens_at: null, closes_at: null }),
      "GET /api/labs/M01/assignment": () => ({
        status: 200,
        body: {
          code: "A01",
          title: "Topshiriq 1",
          level: "basic",
          statement: "Sinov\n```python\nprint('snippet')\n```",
          params: {},
          steps: [{ key: "s1", title: "Qadam 1", points: 100, visible_test: null }],
          has_challenge: false,
          challenge: null,
        },
      }),
      "GET /api/labs/M01/submissions": () => ({
        status: 200,
        body: { best_final_score: null, submissions: [] },
      }),
      "GET /api/labs/M01/help": () => ({
        status: 200,
        body: { requested_at: null, seen_at: null },
      }),
      "GET /api/labs/M01/messages": () => ({ status: 200, body: { messages: [] } }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/labs/M01/tutor/status": () => ({
        status: 200,
        body: { enabled: true, mode: "guide", limit: 30, used: 0, remaining: 30, reason: null },
      }),
      "POST /api/labs/M01/tutor": () => ({
        status: 200,
        body: { answer: "Yo'nalish", remaining: 29, limit: 30 },
      }),
      "PUT /api/labs/M01/work": () => {
        if (putMode === "offline") throw new TypeError("network");
        if (putMode === "conflict") {
          return {
            status: 409,
            body: {
              code: "version_conflict",
              current_version: 2,
              notebook: { format: 1, cells: [{ id: "srv", type: "code", source: "# server" }] },
            },
          };
        }
        if (putMode === "closed") return { status: 403, body: { code: "lab_closed" } };
        if (putMode === "error") return { status: 400, body: {} };
        return {
          status: 200,
          body: { version: 2, saved_at: "2026-12-05T06:00:00Z", policy: "on_time" },
        };
      },
      "POST /api/labs/M01/activity": () => ({ status: 204 }),
    });

    visit("/labs/M01");
    render(<App />);
    const user = userEvent.setup();
    const cell = await screen.findByRole("textbox", { name: "Kod katagi 1" });

    // Panel o'lchamini pointer va klaviatura bilan o'zgartirish
    const sep = screen.getByRole("separator", { name: messages["lab.task.resize"] });
    fireEvent.pointerDown(sep, { clientX: 300 });
    fireEvent.pointerMove(window, { clientX: 340 });
    fireEvent.pointerUp(window);
    expect(sep).toHaveAttribute("aria-valuenow", "330");
    fireEvent.keyDown(sep, { key: "ArrowRight" });
    expect(sep).toHaveAttribute("aria-valuenow", "354");
    fireEvent.keyDown(sep, { key: "ArrowLeft" });
    expect(sep).toHaveAttribute("aria-valuenow", "330");

    // Topshiriqdan kod qo'yish (insertCode) + StreamlitPanel paydo bo'lishi
    const insertBtn = await screen.findByRole("button", { name: messages["lab.task.insertCode"] });
    await user.click(insertBtn);
    await waitFor(() => expect(screen.getAllByRole("textbox", { name: /Kod katagi/ })).toHaveLength(2));

    // `# app.py` yozilganda StreamlitPanel chiqadi
    fireEvent.change(screen.getByRole("textbox", { name: "Kod katagi 1" }), {
      target: { value: "# app.py\nimport streamlit as st" },
    });
    expect(await screen.findByRole("heading", { name: messages["lab.app.title"] })).toBeInTheDocument();

    // TutorPanel getCode chaqiruvi
    await user.type(screen.getByLabelText(messages["lab.tutor.questionLabel"]), "Yordam bering");
    await user.click(screen.getByRole("button", { name: messages["lab.tutor.send"] }));
    expect(await screen.findByText("Yo'nalish")).toBeInTheDocument();

    // Avtosaqlash: online event -> saved
    fireEvent(window, new Event("online"));
    expect(await screen.findByText(/Saqlandi:/)).toBeInTheDocument();

    // Conflict holati va "Serverdagisini olish"
    putMode = "conflict";
    fireEvent.change(screen.getByRole("textbox", { name: "Kod katagi 1" }), { target: { value: "x = 2" } });
    fireEvent(window, new Event("online"));
    expect(await screen.findByText(messages["save.conflict"])).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: messages["save.useServer"] }));
    await waitFor(() => expect(screen.getByRole("textbox", { name: "Kod katagi 1" })).toHaveValue("# server"));

    // Error, offline va oxirida closed holatlari (closed avtosaqlashni to'xtatadi)
    putMode = "error";
    fireEvent.change(screen.getByRole("textbox", { name: "Kod katagi 1" }), { target: { value: "x = 4" } });
    fireEvent(window, new Event("online"));
    expect(await screen.findByText(messages["save.error"])).toBeInTheDocument();

    putMode = "offline";
    fireEvent.change(screen.getByRole("textbox", { name: "Kod katagi 1" }), { target: { value: "x = 5" } });
    fireEvent(window, new Event("online"));
    expect(await screen.findByText(messages["save.offline"])).toBeInTheDocument();

    putMode = "closed";
    fireEvent.change(screen.getByRole("textbox", { name: "Kod katagi 1" }), { target: { value: "x = 3" } });
    fireEvent(window, new Event("online"));
    expect(await screen.findByText(messages["save.closed"])).toBeInTheDocument();

    // 404 mavzu xatosi (/labs/A01 va /labs/M99): ErrorState + "Ma'ruzalarga qaytish"
    cleanup();
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/labs/A01/work": () => ({ status: 404, body: {} }),
      "GET /api/course/topics": () => ({ status: 200, body: { course: { slug: "ml", title: "ML" }, topics: [] } }),
    });
    visit("/labs/A01");
    render(<App />);
    const missingAlert = await screen.findByRole("alert");
    expect(missingAlert).toHaveTextContent(messages["lecture.notFound"]);
    expect(screen.getByRole("link", { name: messages["notFound.backToTopics"] })).toHaveAttribute(
      "href",
      "/topics",
    );
    expect(screen.queryByRole("button", { name: messages["common.retry"] })).toBeNull();

    // 403 ruxsat yo'q holati: ErrorState + bosh sahifaga qaytish
    cleanup();
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/labs/M01/work": () => ({ status: 403, body: {} }),
      "GET /api/course/topics": () => ({ status: 403, body: {} }),
    });
    visit("/labs/M01");
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["topics.noAccess"]);
    expect(screen.getByRole("link", { name: messages["notFound.back"] })).toHaveAttribute("href", "/");

    // 500 server xatosi: ErrorState + qayta urinish
    cleanup();
    let failedOnce = true;
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/labs/M01/work": () => {
        if (failedOnce) {
          failedOnce = false;
          return { status: 500, body: {} };
        }
        return {
          status: 200,
          body: {
            version: 1,
            notebook: null,
            saved_at: null,
            policy: "closed",
            paste_limit: 200,
            proctored: false,
          },
        };
      },
      "GET /api/course/topics": () => ({ status: 200, body: { course: { slug: "ml", title: "ML" }, topics: [] } }),
    });
    visit("/labs/M01");
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["common.unexpectedError"]);
    await user.click(screen.getByRole("button", { name: messages["common.retry"] }));
    expect(await screen.findByText(messages["lab.closed.now"])).toBeInTheDocument();
    expect(cell).toBeDefined();
  });

  it("Variant B (#580; D-01, D-19): sticky amallar paneli, chap panel tablari (Topshiriq/Izohlar/Urinishlar) va o'ng AI tutor", async () => {
    window.localStorage.removeItem("mlab.lab.taskCollapsed");
    window.localStorage.removeItem("mlab.lab.tutorCollapsed");
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/labs/M01/work": () => ({
        status: 200,
        body: {
          version: 1,
          notebook: { format: 1, cells: [{ id: "c1", type: "code", source: "x = 1" }] },
          saved_at: "2026-12-05T05:00:00Z",
          policy: "on_time",
          paste_limit: 200,
          proctored: false,
        },
      }),
      "GET /api/course/topics": () =>
        topics({ status: "open", opens_at: null, closes_at: null }),
      "GET /api/labs/M01/assignment": () => ({
        status: 200,
        body: {
          code: "A01",
          title: "Chiziqli regressiya",
          level: "medium",
          statement: "Modelni o'qiting.",
          params: { test_size: 0.2 },
          steps: [
            {
              key: "s1",
              title: "Yuklash",
              points: 50,
              visible_test: "def test_ok(ns, p): assert True",
            },
            { key: "s2", title: "Baholash", points: 50, visible_test: null },
          ],
          has_challenge: false,
          challenge: null,
        },
      }),
      "GET /api/labs/M01/submissions": () => ({
        status: 200,
        body: {
          best_final_score: "80.00",
          submissions: [
            {
              id: 11,
              kind: "lab",
              status: "done",
              position: 0,
              policy: "on_time",
              score: 80,
              final_score: "80.00",
              created_at: "2026-12-05T05:10:00Z",
              finished_at: "2026-12-05T05:11:00Z",
              understanding: "none",
            },
          ],
        },
      }),
      "GET /api/labs/M01/comments": () => ({
        status: 200,
        body: {
          messages: [
            {
              id: 1,
              text: "Salom izoh",
              author: { id: 2, full_name: "Ustoz Karimov", role: "instructor", photo_url: null },
              created_at: "2026-12-05T05:05:00Z",
              deleted: false,
              scope: "lab",
              topic: "M01",
              recipient_ids: [],
              image_url: null,
            },
          ],
          next_before: null,
          is_open: true,
        },
      }),
      "GET /api/labs/M01/help": () => ({
        status: 200,
        body: { requested_at: null, seen_at: null },
      }),
      "GET /api/labs/M01/messages": () => ({
        status: 200,
        body: {
          messages: [
            { id: 9, sender: "Ustoz Karimov", text: "2-qadamga qarang", created_at: "2026-12-05T05:06:00Z" },
          ],
        },
      }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/labs/M01/tutor/status": () => ({
        status: 200,
        body: { mode: "guide", remaining: 25, limit: 30, reason: null },
      }),
      "POST /api/labs/M01/activity": () => ({ status: 204 }),
    });

    visit("/labs/M01");
    render(<App />);
    const user = userEvent.setup();

    // Sticky amallar paneli 4 ta asosiy amal va Python holati bilan
    const toolbar = await screen.findByRole("toolbar", {
      name: messages["lab.actions.toolbar"],
    });
    expect(toolbar).toContainElement(
      screen.getByRole("button", { name: messages["lab.runAll"] }),
    );
    expect(
      await screen.findByRole("button", { name: messages["lab.check.button"] }),
    ).toBeInTheDocument();
    expect(toolbar).toContainElement(
      screen.getByRole("button", { name: messages["lab.check.button"] }),
    );
    expect(toolbar).toContainElement(
      screen.getByRole("button", { name: messages["lab.submit.button"] }),
    );
    expect(toolbar).toContainElement(
      screen.getByRole("button", { name: messages["lab.help.ask"] }),
    );
    expect(screen.getByTestId("kernel-status")).toBeInTheDocument();

    // Chap panel tablari: Topshiriq (default) -> Izohlar -> Urinishlar -> Topshiriq
    const taskTab = screen.getByRole("tab", { name: new RegExp(messages["lab.tabs.task"]) });
    const commentsTab = screen.getByRole("tab", {
      name: new RegExp(messages["lab.tabs.comments"]),
    });
    const attemptsTab = screen.getByRole("tab", {
      name: new RegExp(messages["lab.tabs.attempts"]),
    });
    expect(taskTab).toHaveAttribute("aria-selected", "true");
    expect(screen.getByText("A01. Chiziqli regressiya")).toBeInTheDocument();

    await user.click(commentsTab);
    expect(commentsTab).toHaveAttribute("aria-selected", "true");
    expect(await screen.findByText("Salom izoh")).toBeInTheDocument();

    await user.click(attemptsTab);
    expect(attemptsTab).toHaveAttribute("aria-selected", "true");
    expect(await screen.findByText("Eng yuqori rasmiy ball: 80.00")).toBeInTheDocument();
    // MON-05: o'qituvchining shaxsiy xabari har tabda ko'rinadi
    expect(screen.getByText("2-qadamga qarang")).toBeInTheDocument();

    await user.click(taskTab);
    expect(screen.getByText("A01. Chiziqli regressiya")).toBeInTheDocument();

    // O'ng AI tutor paneli 1 bosishda yig'iladi va ochiladi
    const tutorRegion = screen.getByRole("region", { name: messages["lab.tutor.title"] });
    expect(tutorRegion).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: messages["lab.panel.collapseTutor"] }));
    expect(screen.queryByRole("region", { name: messages["lab.tutor.title"] })).toBeNull();
    await user.click(screen.getByRole("button", { name: `« ${messages["lab.panel.expandTutor"]}` }));
    expect(screen.getByRole("region", { name: messages["lab.tutor.title"] })).toBeInTheDocument();
  });
});

import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "./api";
import ChatPanel from "./chat/ChatPanel";
import messages from "./i18n/uz.json";
import HelpButton from "./lab/HelpButton";
import SubmitPanel from "./lab/SubmitPanel";
import HelpQueue from "./monitor/HelpQueue";
import MessageForm from "./monitor/MessageForm";
import DatasetsPage from "./pages/DatasetsPage";
import LabPage from "./pages/LabPage";
import LecturePage from "./pages/LecturePage";
import QuizPage from "./pages/QuizPage";
import TopicsPage from "./pages/TopicsPage";

vi.mock("./lab/CodeEditor", () => ({
  default: ({ value, label }: { value: string; label: string }) => (
    <textarea aria-label={label} defaultValue={value} />
  ),
}));

beforeEach(() => {
  window.localStorage.clear();
  document.cookie = "csrftoken=testtoken";
  vi.stubGlobal("WebSocket", undefined);
});

afterEach(() => {
  cleanup();
  window.localStorage.clear();
  vi.unstubAllGlobals();
});

const rejectFetch = () => Promise.reject(new TypeError("Failed to fetch"));

describe("tarmoq xatolari va QuizPage chidamliligi (#418)", () => {
  it("api() fetch xatosini tipli networkError natijasiga aylantiradi", async () => {
    vi.stubGlobal("fetch", vi.fn(rejectFetch));
    expect(await api("/api/x")).toEqual({
      ok: false,
      status: 0,
      data: null,
      networkError: true,
    });
    expect(await api("/api/x", { method: "POST", body: { a: 1 } })).toEqual({
      ok: false,
      status: 0,
      data: null,
      networkError: true,
    });
  });

  it("HelpButton, HelpQueue, MessageForm va ChatPanel tarmoq xatosida tugmani qotirib qo'ymaydi", async () => {
    const user = userEvent.setup();

    // 1. HelpButton
    vi.stubGlobal(
      "fetch",
      vi.fn(async (_url: string, init?: RequestInit) => {
        if (init?.method === "POST") return rejectFetch();
        return new Response(JSON.stringify({ requested_at: null, seen_at: null }), { status: 200 });
      }),
    );
    const help = render(<HelpButton code="M01" />);
    const helpBtn = screen.getByRole("button", { name: messages["lab.help.ask"] });
    await waitFor(() => expect(helpBtn).toBeEnabled());
    await user.click(helpBtn);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["common.networkError"]);
    expect(helpBtn).toBeEnabled();
    help.unmount();

    // 2. HelpQueue
    vi.stubGlobal("fetch", vi.fn(rejectFetch));
    const queue = render(
      <HelpQueue
        sectionId={5}
        topic="M01"
        tiles={[
          {
            student: { id: 7, full_name: "Ali Valiyev" },
            color: "red",
            step: "load",
            step_since: "2026-12-05T06:00:00Z",
            errors_on_step: 0,
            last_error: "",
            ai_requests: 0,
            hints_used: 0,
            last_seen: "2026-12-05T06:00:00Z",
            help_requested_at: "2026-12-05T06:00:00Z",
            level: "basic",
            variant: 1,
            attempts: 0,
            submitted: false,
          },
        ]}
        onSeen={() => undefined}
      />,
    );
    const seenBtn = screen.getByRole("button", { name: /ko'rildi/i });
    await user.click(seenBtn);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["monitor.queue.failed"]);
    expect(seenBtn).toBeEnabled();
    queue.unmount();

    // 3. MessageForm
    const msg = render(
      <MessageForm sectionId={5} topic="M01" student={{ id: 7, full_name: "Ali Valiyev" }} />,
    );
    await user.type(screen.getByRole("textbox"), "Salom");
    const msgBtn = screen.getByRole("button", { name: messages["monitor.message.send"] });
    await user.click(msgBtn);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["monitor.message.failed"]);
    expect(msgBtn).toBeEnabled();
    msg.unmount();

    // 4. ChatPanel
    vi.stubGlobal(
      "fetch",
      vi.fn(async (_url: string, init?: RequestInit) => {
        if (init?.method === "POST") return rejectFetch();
        return new Response(
          JSON.stringify({ chat_enabled: true, next_before: null, messages: [] }),
          { status: 200 },
        );
      }),
    );
    const chat = render(<ChatPanel url="/api/me/chat" socketPath="/ws/student" />);
    await user.type(screen.getByRole("textbox"), "Test xabar");
    const chatBtn = screen.getByRole("button", { name: messages["chat.send"] });
    await user.click(chatBtn);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["common.networkError"]);
    expect(chatBtn).toBeEnabled();
    chat.unmount();
  });

  it("SubmitPanel topshirish va tushunish savollarida tarmoq xatosini ko'rsatib tugmani tiklaydi", async () => {
    const user = userEvent.setup();
    const pendingSub = {
      id: 11,
      status: "done",
      position: null,
      policy: "on_time",
      score: "100.00",
      final_score: "100.00",
      created_at: "2026-12-05T06:00:00Z",
      finished_at: "2026-12-05T06:01:00Z",
      understanding: "pending",
      result: null,
      questions: [{ text: "Nima qaytaradi?", options: ["1", "2"] }],
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        if (init?.method === "POST") return rejectFetch();
        if (url === "/api/labs/M01/submissions") {
          return new Response(
            JSON.stringify({ best_final_score: null, submissions: [pendingSub] }),
            { status: 200 },
          );
        }
        return new Response(JSON.stringify(pendingSub), { status: 200 });
      }),
    );

    render(<SubmitPanel code="M01" getCode={() => "x = 1"} />);
    const submitBtn = screen.getByRole("button", { name: messages["lab.submit.button"] });
    await user.click(submitBtn);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["common.networkError"]);
    expect(submitBtn).toBeEnabled();

    await user.click(await screen.findByLabelText("1"));
    const answerBtn = screen.getByRole("button", { name: messages["lab.understanding.send"] });
    await user.click(answerBtn);
    expect(await screen.findAllByRole("alert")).not.toHaveLength(0);
    expect(answerBtn).toBeEnabled();
  });

  it("QuizPage 500, 429 va tarmoq xatosida faol urinishni yo'qotmaydi va qayta topshirishga ruxsat beradi", async () => {
    const user = userEvent.setup();
    const attempt = {
      id: 55,
      number: 1,
      deadline: new Date(Date.now() + 600_000).toISOString(),
      server_time: new Date().toISOString(),
      submitted_at: null,
      score: null,
      max_score: 1,
      questions: [{ position: 1, text: "2 + 2?", options: ["3", "4"] }],
    };
    const summary = {
      settings: { questions: 1, minutes: 10, attempts: 2 },
      available_questions: 1,
      used_attempts: 1,
      active_attempt: 55,
      attempts: [],
    };
    let submitTry = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        if (url === "/api/course/topics/M01/quiz") {
          return new Response(JSON.stringify(summary), { status: 200 });
        }
        if (url === "/api/course/quiz/attempts/55" && (!init?.method || init.method === "GET")) {
          return new Response(JSON.stringify(attempt), { status: 200 });
        }
        if (url === "/api/course/quiz/attempts/55/answers") {
          return new Response(JSON.stringify({ ok: true }), { status: 200 });
        }
        if (url === "/api/course/quiz/attempts/55/submit") {
          submitTry += 1;
          if (submitTry === 1) return new Response(JSON.stringify({}), { status: 500 });
          if (submitTry === 2) return new Response(JSON.stringify({}), { status: 429 });
          if (submitTry === 3) return rejectFetch();
          return new Response(
            JSON.stringify({
              ...attempt,
              submitted_at: new Date().toISOString(),
              score: 1,
              questions: [{ position: 1, text: "2 + 2?", options: ["3", "4"], chosen: 1, answer: 1, correct: true }],
            }),
            { status: 200 },
          );
        }
        return new Response(null, { status: 404 });
      }),
    );

    render(<QuizPage code="M01" />);
    const opt = await screen.findByLabelText("B) 4");
    await user.click(opt);
    const submitBtn = screen.getByRole("button", { name: messages["quiz.submit"] });

    // 500, 429, network error -> faol test saqlanib qoladi!
    await user.click(submitBtn);
    expect(await screen.findByRole("alert")).toBeInTheDocument();
    expect(screen.getByLabelText("B) 4")).toBeChecked();

    await user.click(submitBtn);
    expect(screen.getByLabelText("B) 4")).toBeChecked();

    await user.click(submitBtn);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["common.networkError"]);
    expect(screen.getByLabelText("B) 4")).toBeChecked();

    // 4-urinishda muvaffaqiyatli topshiriladi
    await user.click(submitBtn);
    expect(await screen.findByText(/1 \/ 1/)).toBeInTheDocument();
  });

  it("LabPage, LecturePage, TopicsPage va DatasetsPage tarmoq xatosida Qayta urinish tugmasini ko'rsatadi", async () => {
    const user = userEvent.setup();
    let fail = true;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        if (fail) return rejectFetch();
        if (url === "/api/datasets") return new Response(JSON.stringify([]), { status: 200 });
        if (url === "/api/course/topics") {
          return new Response(
            JSON.stringify({ course: { slug: "ml", title: "ML" }, topics: [] }),
            { status: 200 },
          );
        }
        if (url === "/api/me/labs/progress") {
          return new Response(
            JSON.stringify({ total: 0, completed: 0, submitted: 0, percent: 0, items: [] }),
            { status: 200 },
          );
        }
        if (url === "/api/course/topics/M01/lecture") {
          return new Response(
            JSON.stringify({
              topic: { code: "M01", title: "ML" },
              title: "ML",
              prev: null,
              next: null,
              steps: [{ order: 1, title: "Kirish", body: "Salom", question: null }],
            }),
            { status: 200 },
          );
        }
        if (url === "/api/labs/M01/work") {
          return new Response(
            JSON.stringify({ version: 1, notebook: null, saved_at: null, policy: "closed", paste_limit: 200, proctored: false }),
            { status: 200 },
          );
        }
        return new Response(null, { status: 404 });
      }),
    );

    for (const [Comp, readyText] of [
      [() => <DatasetsPage />, messages["datasets.empty"]],
      [() => <TopicsPage />, "ML"],
      [() => <LecturePage code="M01" />, "Kirish"],
      [() => <LabPage code="M01" />, messages["lab.closed.now"]],
    ] as const) {
      fail = true;
      const view = render(<Comp />);
      expect(await screen.findByRole("alert")).toHaveTextContent(messages["common.networkError"]);
      fail = false;
      await user.click(screen.getByRole("button", { name: messages["common.retry"] }));
      expect(await screen.findByText(readyText)).toBeInTheDocument();
      view.unmount();
    }
  });
});

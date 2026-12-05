import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import ChatPanel from "../chat/ChatPanel";
import messages from "../i18n/uz.json";
import { Autosave, clearLabDrafts, readLocal, type SaveOutcome } from "../lab/autosave";
import HelpButton from "../lab/HelpButton";
import { navigate } from "../router";
import { mockApi } from "../test-utils";

vi.mock("../lab/CodeEditor", () => ({
  default: ({ value, label }: { value: string; label: string }) => (
    <textarea aria-label={label} defaultValue={value} />
  ),
}));

const STUDENT = {
  hemis_id: "123456789012",
  full_name: "Test Talaba",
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

beforeEach(() => {
  window.localStorage.clear();
  vi.stubGlobal("WebSocket", undefined);
});

afterEach(() => {
  cleanup();
  window.localStorage.clear();
  vi.unstubAllGlobals();
});

describe("sahifa parametrlari almashishi va qoralama tozalash (#417)", () => {
  it("M01 → M02 labga o'tganda M01 qoralamasi M02 ga yozilmaydi", async () => {
    window.localStorage.setItem(
      "mlab:lab:M01",
      JSON.stringify({
        base: 1,
        notebook: { format: 1, cells: [{ id: "m1", type: "code", source: "# M01_DIRTY" }] },
      }),
    );
    const puts: { path: string; body: unknown }[] = [];
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics": () => ({
        status: 200,
        body: {
          course: { slug: "ml", title: "ML" },
          topics: [
            { code: "M01", title: "Birinchi", order: 1, steps: 1, questions: 0, lab: { status: "open", opens_at: null, closes_at: null } },
            { code: "M02", title: "Ikkinchi", order: 2, steps: 1, questions: 0, lab: { status: "open", opens_at: null, closes_at: null } },
          ],
        },
      }),
      "GET /api/labs/M01/work": () => ({
        status: 200,
        body: {
          version: 1,
          notebook: { format: 1, cells: [{ id: "m1", type: "code", source: "# M01_SERVER" }] },
          saved_at: "2026-12-05T05:00:00Z",
          policy: "on_time",
          paste_limit: 200,
          proctored: false,
        },
      }),
      "GET /api/labs/M02/work": () => ({
        status: 200,
        body: {
          version: 2,
          notebook: { format: 1, cells: [{ id: "m2", type: "code", source: "# M02_SERVER" }] },
          saved_at: "2026-12-05T06:00:00Z",
          policy: "on_time",
          paste_limit: 200,
          proctored: false,
        },
      }),
      "PUT /api/labs/M01/work": (call) => {
        puts.push({ path: call.path, body: call.body });
        return { status: 200, body: { version: 2, saved_at: "2026-12-05T06:01:00Z", policy: "on_time" } };
      },
      "PUT /api/labs/M02/work": (call) => {
        puts.push({ path: call.path, body: call.body });
        return { status: 200, body: { version: 3, saved_at: "2026-12-05T06:02:00Z", policy: "on_time" } };
      },
    });

    window.history.replaceState(null, "", "/labs/M01");
    render(<App />);
    expect(await screen.findByRole("textbox", { name: "Kod katagi 1" })).toHaveValue("# M01_DIRTY");

    act(() => navigate("/labs/M02"));
    expect(await screen.findByRole("heading", { name: /M02\. Ikkinchi/ })).toBeInTheDocument();
    expect(await screen.findByRole("textbox", { name: "Kod katagi 1" })).toHaveValue("# M02_SERVER");
    expect(puts.filter((p) => p.path === "/api/labs/M02/work")).toEqual([]);
    expect(readLocal("M02")).toBeNull();
  });

  it("Autosave.flush() stop() dan keyin tugasa localStorage ga yozmaydi va retry qo'ymaydi", async () => {
    let resolveSave!: (outcome: SaveOutcome) => void;
    const scheduled: number[] = [];
    const statuses: string[] = [];
    const nb1 = { format: 1 as const, cells: [{ id: "a", type: "code" as const, source: "x = 1" }] };
    const nb2 = { format: 1 as const, cells: [{ id: "a", type: "code" as const, source: "x = 2" }] };

    const saver = new Autosave(
      "M01",
      { notebook: nb1, version: 1, dirty: true },
      (s) => statuses.push(s.kind),
      {
        save: () => new Promise<SaveOutcome>((r) => { resolveSave = r; }),
        schedule: (_fn, ms) => {
          scheduled.push(ms);
          return () => undefined;
        },
      },
    );

    const inflight = saver.flush();
    saver.change(nb2);
    clearLabDrafts();
    saver.stop();
    resolveSave({ kind: "saved", version: 2, savedAt: "2026-12-05T07:00:00Z" });
    await inflight;

    expect(readLocal("M01")).toBeNull();
    expect(scheduled).toEqual([]);
    expect(statuses).toEqual(["saving"]);
  });

  it("clearLabDrafts() mlab:lab:*, mlab:quiz:queue:* va mlab:announcements:seen ni tozalaydi, mavzuni saqlaydi", () => {
    window.localStorage.setItem("mlab:lab:M01", "{}");
    window.localStorage.setItem("mlab:quiz:queue:42", '{"1":0}');
    window.localStorage.setItem("mlab:announcements:seen", "15");
    window.localStorage.setItem("mlab-theme", "dark");

    clearLabDrafts();

    expect(window.localStorage.getItem("mlab:lab:M01")).toBeNull();
    expect(window.localStorage.getItem("mlab:quiz:queue:42")).toBeNull();
    expect(window.localStorage.getItem("mlab:announcements:seen")).toBeNull();
    expect(window.localStorage.getItem("mlab-theme")).toBe("dark");
  });

  it("SectionPage va MonitorPage 404 guruhdan haqiqiy guruhga o'tganda tiklanadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections": () => ({ status: 200, body: { results: [] } }),
      "GET /api/sections/999": () => ({ status: 404 }),
      "GET /api/sections/999/windows": () => ({ status: 404 }),
      "GET /api/sections/5": () => ({
        status: 200,
        body: { id: 5, name: "ML-21", direction: 1, capacity: 30, join_enabled: true, approved_count: 3, has_join_token: false },
      }),
      "GET /api/sections/5/members": () => ({ status: 200, body: { results: [] } }),
      "GET /api/sections/5/requests": () => ({ status: 200, body: { results: [] } }),
      "GET /api/sections/5/windows": () => ({ status: 200, body: { server_time: "2026-12-05T06:00:00Z", windows: [] } }),
    });

    window.history.replaceState(null, "", "/sections/999");
    render(<App />);
    expect(await screen.findByRole("heading", { name: messages["section.notFound"] })).toBeInTheDocument();

    act(() => navigate("/sections/5"));
    expect(await screen.findByRole("heading", { name: "ML-21" })).toBeInTheDocument();

    act(() => navigate("/sections/999/monitor"));
    expect(await screen.findByRole("heading", { name: messages["section.notFound"] })).toBeInTheDocument();

    act(() => navigate("/sections/5/monitor"));
    expect(await screen.findByRole("heading", { name: /ML-21/ })).toBeInTheDocument();
  });

  it("LecturePage M01 → M02 o'tganda tezkor savol tanlovi tozalanadi", async () => {
    const q = { question: "Savol?", options: ["Bir", "Ikki"], answer: 0, explain: "" };
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics/M01/lecture": () => ({
        status: 200,
        body: { topic: { code: "M01", title: "Birinchi" }, title: "Birinchi", prev: null, next: "M02", steps: [{ order: 1, title: "Q1", body: "Matn 1", question: q }] },
      }),
      "GET /api/course/topics/M02/lecture": () => ({
        status: 200,
        body: { topic: { code: "M02", title: "Ikkinchi" }, title: "Ikkinchi", prev: "M01", next: null, steps: [{ order: 1, title: "Q1", body: "Matn 2", question: q }] },
      }),
    });

    window.history.replaceState(null, "", "/topics/M01");
    render(<App />);
    const user = userEvent.setup();
    const opt = await screen.findByLabelText("A) Bir");
    await user.click(opt);
    expect(opt).toBeChecked();

    act(() => navigate("/topics/M02"));
    expect(await screen.findByRole("heading", { name: "M02. Ikkinchi" })).toBeInTheDocument();
    expect(screen.getByLabelText("A) Bir")).not.toBeChecked();
  });

  it("ChatPanel va HelpButton prop almashganda eski guruh/lab holatini aralashtirmaydi", async () => {
    mockApi({
      "GET /api/sections/1/chat": () => ({
        status: 200,
        body: {
          chat_enabled: true,
          next_before: null,
          messages: [{ id: 1, text: "1-guruh xabari", created_at: "2026-12-05T06:00:00Z", author: { id: 1, full_name: "A", role: "student" } }],
        },
      }),
      "GET /api/sections/2/chat": () => ({
        status: 200,
        body: {
          chat_enabled: true,
          next_before: null,
          messages: [{ id: 2, text: "2-guruh xabari", created_at: "2026-12-05T06:01:00Z", author: { id: 2, full_name: "B", role: "student" } }],
        },
      }),
      "GET /api/labs/M01/help": () => ({ status: 200, body: { requested_at: "2026-12-05T06:00:00Z", seen_at: null } }),
      "GET /api/labs/M02/help": () => ({ status: 200, body: { requested_at: null, seen_at: null } }),
    });

    const chat = render(<ChatPanel url="/api/sections/1/chat" socketPath="/ws/sections/1/chat" />);
    expect(await screen.findByText("1-guruh xabari")).toBeInTheDocument();

    chat.rerender(<ChatPanel url="/api/sections/2/chat" socketPath="/ws/sections/2/chat" />);
    expect(await screen.findByText("2-guruh xabari")).toBeInTheDocument();
    expect(screen.queryByText("1-guruh xabari")).toBeNull();
    chat.unmount();

    const help = render(<HelpButton code="M01" />);
    await waitFor(() =>
      expect(screen.getByRole("button", { name: messages["lab.help.cancel"] })).toBeEnabled(),
    );
    help.rerender(<HelpButton code="M02" />);
    await waitFor(() =>
      expect(screen.getByRole("button", { name: messages["lab.help.ask"] })).toBeEnabled(),
    );
  });
});

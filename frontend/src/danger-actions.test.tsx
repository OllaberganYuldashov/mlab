import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import AnnouncementsPanel from "./chat/AnnouncementsPanel";
import ChatPanel from "./chat/ChatPanel";
import type { Announcement, ChatMessage } from "./chat/chat";
import messages from "./i18n/uz.json";
import SectionSettingsPanel from "./pages/SectionSettingsPanel";
import SectionWindowsPanel from "./pages/SectionWindowsPanel";
import { mockApi } from "./test-utils";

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

const PENDING = [
  {
    id: 11,
    status: "pending",
    student: { id: 1, hemis_id: "111111111111", full_name: "Ali Valiyev" },
  },
];

const APPROVED = [
  {
    id: 13,
    status: "approved",
    student: { id: 3, hemis_id: "333333333333", full_name: "Hasan Husanov" },
  },
];

const SETTINGS_VALUES = {
  ai_enabled: true,
  ai_max_mode: "explain",
  practice_after_close: false,
  late_hours: 0,
  chat_enabled: true,
};

const SETTINGS = {
  course_defaults: { ...SETTINGS_VALUES, late_penalty_percent: 0 },
  overrides: {
    ai_enabled: null,
    ai_max_mode: null,
    practice_after_close: null,
    late_hours: null,
    chat_enabled: null,
  },
  effective: { ...SETTINGS_VALUES, late_penalty_percent: 0 },
};

const WINDOW_ROWS = [
  {
    topic: { code: "M01", title: "Kirish", order: 1 },
    mode: "closed",
    proctored: false,
    state: { status: "closed", opens_at: null, closes_at: null },
  },
  {
    topic: { code: "M02", title: "Regressiya", order: 2 },
    mode: "open_now",
    proctored: false,
    state: {
      status: "open",
      opens_at: "2026-12-01T05:00:00Z",
      closes_at: "2026-12-01T06:20:00Z",
    },
  },
];

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((res) => {
    resolve = res;
  });
  return { promise, resolve };
}

function makeDeferredFetch(
  routes: Record<
    string,
    (init?: RequestInit) => Promise<Response> | Response
  >,
) {
  const counts: Record<string, number> = {};
  const fn = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const method = (init?.method ?? "GET").toUpperCase();
    const raw = typeof input === "string" ? input : input.toString();
    const url = new URL(raw, window.location.origin);
    const key = `${method} ${url.pathname}${url.search}`;
    const shortKey = `${method} ${url.pathname}`;
    counts[shortKey] = (counts[shortKey] ?? 0) + 1;
    const handler = routes[key] ?? routes[shortKey];
    if (!handler) {
      return new Response("{}", {
        status: 404,
        headers: { "Content-Type": "application/json" },
      });
    }
    return await handler(init);
  });
  vi.stubGlobal("fetch", fn);
  return { fn, counts };
}

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(status === 204 ? null : JSON.stringify(body), {
    status,
    headers: status === 204 ? undefined : { "Content-Type": "application/json" },
  });
}

function ann(id: number, text: string): Announcement {
  return {
    id,
    text,
    author: "Ustoz",
    created_at: "2026-12-01T05:00:00Z",
    updated_at: "2026-12-01T05:00:00Z",
  };
}

function msg(id: number, text: string): ChatMessage {
  return {
    id,
    text,
    author: {
      id: 1,
      full_name: "Aliyev Vali",
      role: "student",
      photo_url: null,
    },
    created_at: "2026-12-01T05:00:00Z",
    deleted: false,
    scope: "section",
    topic: null,
    recipient_ids: [],
    image_url: null,
  };
}

beforeEach(() => {
  document.cookie = "csrftoken=tok";
  vi.stubGlobal("WebSocket", undefined);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("NFR-12 (#585): xavfli tugmalar uslubi, tasdiq dialoglari va AI switch", () => {
  it("qatordagi xavfli tugmalar konturli (btn-danger-outline), to'liq qizil (btn-danger) faqat tasdiq dialogida", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections": () => ({ status: 200, body: { results: [SECTION] } }),
      "GET /api/sections/5": () => ({ status: 200, body: SECTION }),
      "GET /api/sections/5/members?status=pending": () => ({
        status: 200,
        body: { results: PENDING },
      }),
      "GET /api/sections/5/members?status=approved": () => ({
        status: 200,
        body: { results: APPROVED },
      }),
      "GET /api/sections/5/windows": () => ({
        status: 200,
        body: { server_time: "2026-12-01T05:10:00Z", windows: WINDOW_ROWS },
      }),
      "GET /api/sections/5/deadlines": () => ({
        status: 200,
        body: {
          deadlines: [{ assignment: "A01", due_at: "2026-12-10T18:59:00Z" }],
        },
      }),
    });
    window.history.replaceState(null, "", "/sections/5");
    render(<App />);
    const user = userEvent.setup();

    const disableLinkBtn = await screen.findByRole("button", {
      name: messages["section.link.disable"],
    });
    expect(disableLinkBtn).toHaveClass("btn-danger-outline");
    expect(disableLinkBtn).not.toHaveClass("btn-danger");

    const rejectBtn = await screen.findByRole("button", {
      name: messages["section.requests.reject"],
    });
    expect(rejectBtn).toHaveClass("btn-danger-outline");
    expect(rejectBtn).not.toHaveClass("btn-danger");

    const removeBtn = await screen.findByRole("button", {
      name: messages["section.members.remove"],
    });
    expect(removeBtn).toHaveClass("btn-danger-outline");
    expect(removeBtn).not.toHaveClass("btn-danger");

    await user.click(removeBtn);
    const dialog = await screen.findByRole("dialog");
    expect(
      within(dialog).getByRole("button", {
        name: messages["section.members.removeConfirmOk"],
      }),
    ).toHaveClass("btn-danger");
    await user.keyboard("{Escape}");

    await user.click(
      screen.getByRole("tab", { name: messages["section.tab.windows"] }),
    );
    const m02Row = (await screen.findByText("M02 Regressiya")).closest(
      "tr",
    ) as HTMLElement;
    const configureBtn = within(m02Row).getByRole("button", {
      name: messages["windows.configure"],
    });
    expect(configureBtn).not.toHaveClass("btn-danger");

    const removeDeadlineBtn = await screen.findByRole("button", {
      name: messages["deadlines.remove"],
    });
    expect(removeDeadlineBtn).toHaveClass("btn-danger-outline");
    expect(removeDeadlineBtn).not.toHaveClass("btn-danger");
  });

  it("AI tutor switch role='switch' bilan chiqadi va holatni almashtiradi", async () => {
    const gate = deferred<Response>();
    const { counts } = makeDeferredFetch({
      "GET /api/sections/5/settings": () => jsonResponse(SETTINGS),
      "POST /api/sections/5/ai/disable": () => gate.promise,
      "POST /api/sections/5/ai/enable": () => jsonResponse(SETTINGS),
    });

    render(<SectionSettingsPanel sectionId={5} />);
    const sw = await screen.findByRole("switch", {
      name: messages["settings.ai_enabled"],
    });
    expect(sw).toHaveAttribute("aria-checked", "true");

    const user = userEvent.setup();
    await user.dblClick(sw);
    expect(sw).toBeDisabled();
    expect(counts["POST /api/sections/5/ai/disable"]).toBe(1);

    gate.resolve(
      jsonResponse({
        ...SETTINGS,
        overrides: { ...SETTINGS.overrides, ai_enabled: false },
        effective: { ...SETTINGS.effective, ai_enabled: false },
      }),
    );

    await waitFor(() => expect(sw).toHaveAttribute("aria-checked", "false"));
    expect(sw).not.toBeDisabled();

    await user.click(sw);
    await waitFor(() => expect(sw).toHaveAttribute("aria-checked", "true"));
    expect(counts["POST /api/sections/5/ai/enable"]).toBe(1);
  });

  it("oynani yopish: tasdiqsiz fetch bo'lmaydi, bekor qilishda yuborilmaydi, tasdiqlashda yuboriladi", async () => {
    const calls = mockApi({
      "GET /api/sections/5/windows": () => ({
        status: 200,
        body: { server_time: "2026-12-01T05:10:00Z", windows: WINDOW_ROWS },
      }),
      "GET /api/sections/5/deadlines": () => ({
        status: 200,
        body: { deadlines: [] },
      }),
      "POST /api/sections/5/windows/M02/close": () => ({
        status: 200,
        body: WINDOW_ROWS[0],
      }),
    });

    render(<SectionWindowsPanel sectionId={5} />);
    const user = userEvent.setup();
    const m02Row = (await screen.findByText("M02 Regressiya")).closest(
      "tr",
    ) as HTMLElement;
    const configureBtn = within(m02Row).getByRole("button", {
      name: messages["windows.configure"],
    });

    await user.click(configureBtn);
    const configDialog = await screen.findByRole("dialog");
    await user.click(
      within(configDialog).getByRole("radio", { name: messages["windows.closed"] }),
    );
    await user.click(
      within(configDialog).getByRole("button", { name: messages["windows.dialog.save"] }),
    );
    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveTextContent("M02");
    expect(calls.some((c) => c.path.endsWith("/close"))).toBe(false);

    await user.click(
      within(dialog).getByRole("button", {
        name: messages["announcements.cancel"],
      }),
    );
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(calls.some((c) => c.path.endsWith("/close"))).toBe(false);

    await user.click(configureBtn);
    const configDialog2 = await screen.findByRole("dialog");
    await user.click(
      within(configDialog2).getByRole("radio", { name: messages["windows.closed"] }),
    );
    await user.click(
      within(configDialog2).getByRole("button", { name: messages["windows.dialog.save"] }),
    );
    const dialog2 = await screen.findByRole("dialog");
    const confirmBtn = within(dialog2).getByRole("button", {
      name: messages["windows.closeConfirmOk"],
    });
    expect(confirmBtn).toHaveClass("btn-danger");
    await user.click(confirmBtn);
    await waitFor(() =>
      expect(calls.filter((c) => c.path.endsWith("/M02/close"))).toHaveLength(1),
    );
  });

  it("e'lonni o'chirish: tasdiq dialogi talab qilinadi va tugma konturli", async () => {
    let list = [ann(7, "Muhim e'lon")];
    const calls = mockApi({
      "GET /api/sections/5/announcements": () => ({
        status: 200,
        body: { announcements: list },
      }),
      "DELETE /api/sections/5/announcements/7": () => {
        list = [];
        return { status: 204 };
      },
    });

    render(
      <AnnouncementsPanel
        url="/api/sections/5/announcements"
        socketPath="/ws/sections/5/chat"
        staff
        socket={() => null}
      />,
    );
    const user = userEvent.setup();
    await screen.findByText("Muhim e'lon");
    const delBtn = screen.getByRole("button", {
      name: messages["announcements.delete"],
    });
    expect(delBtn).toHaveClass("btn-danger-outline");
    expect(delBtn).not.toHaveClass("btn-danger");

    await user.click(delBtn);
    const dialog = await screen.findByRole("dialog");
    expect(calls.some((c) => c.method === "DELETE")).toBe(false);

    await user.click(
      within(dialog).getByRole("button", {
        name: messages["announcements.cancel"],
      }),
    );
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(calls.some((c) => c.method === "DELETE")).toBe(false);

    await user.click(delBtn);
    const confirmBtn = within(await screen.findByRole("dialog")).getByRole(
      "button",
      { name: messages["announcements.deleteConfirmOk"] },
    );
    expect(confirmBtn).toHaveClass("btn-danger");
    await user.click(confirmBtn);
    await waitFor(() =>
      expect(calls.filter((c) => c.method === "DELETE")).toHaveLength(1),
    );
  });

  it("chat xabarini o'chirish: tasdiq dialogi talab qilinadi va tugma konturli", async () => {
    const calls = mockApi({
      "GET /api/sections/5/chat": () => ({
        status: 200,
        body: {
          messages: [msg(9, "O'chiriladigan xabar")],
          next_before: null,
          chat_enabled: true,
        },
      }),
      "DELETE /api/sections/5/chat/9": () => ({ status: 204 }),
    });

    render(
      <ChatPanel
        url="/api/sections/5/chat"
        socketPath="/ws/sections/5/chat"
        staff
        socket={() => null}
      />,
    );
    const user = userEvent.setup();
    await screen.findByText("O'chiriladigan xabar");
    const delBtn = screen.getByRole("button", {
      name: messages["chat.delete"].replace("{name}", "Aliyev Vali"),
    });
    expect(delBtn).toHaveClass("btn-danger-outline");
    expect(delBtn).not.toHaveClass("btn-danger");

    await user.click(delBtn);
    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveTextContent("Aliyev Vali");
    expect(calls.some((c) => c.method === "DELETE")).toBe(false);

    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(calls.some((c) => c.method === "DELETE")).toBe(false);

    await user.click(delBtn);
    const confirmBtn = within(await screen.findByRole("dialog")).getByRole(
      "button",
      { name: messages["chat.deleteConfirmOk"] },
    );
    expect(confirmBtn).toHaveClass("btn-danger");
    await user.click(confirmBtn);
    await waitFor(() =>
      expect(calls.filter((c) => c.method === "DELETE")).toHaveLength(1),
    );
  });

  it("qo'shilish havolasini o'chirish: tasdiqsiz DELETE bo'lmaydi", async () => {
    const calls = mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections": () => ({ status: 200, body: { results: [SECTION] } }),
      "GET /api/sections/5": () => ({ status: 200, body: SECTION }),
      "GET /api/sections/5/members?status=pending": () => ({
        status: 200,
        body: { results: [] },
      }),
      "GET /api/sections/5/members?status=approved": () => ({
        status: 200,
        body: { results: [] },
      }),
      "DELETE /api/sections/5/join-token": () => ({ status: 204 }),
    });
    window.history.replaceState(null, "", "/sections/5");
    render(<App />);
    const user = userEvent.setup();

    const disableBtn = await screen.findByRole("button", {
      name: messages["section.link.disable"],
    });
    await user.click(disableBtn);
    const dialog = await screen.findByRole("dialog");
    expect(calls.some((c) => c.method === "DELETE")).toBe(false);

    await user.click(
      within(dialog).getByRole("button", {
        name: messages["announcements.cancel"],
      }),
    );
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(calls.some((c) => c.method === "DELETE")).toBe(false);

    await user.click(disableBtn);
    const confirmBtn = within(await screen.findByRole("dialog")).getByRole(
      "button",
      { name: messages["section.link.disableConfirmOk"] },
    );
    expect(confirmBtn).toHaveClass("btn-danger");
    await user.click(confirmBtn);
    await waitFor(() =>
      expect(calls.filter((c) => c.method === "DELETE")).toHaveLength(1),
    );
  });
});

describe("NFR-12 (#585): takroriy bosishdan (dblclick) busy himoyasi", () => {
  it("e'lon berish dblclick -> faqat bitta POST fetch va tugma disabled", async () => {
    const gate = deferred<Response>();
    const { counts } = makeDeferredFetch({
      "GET /api/sections/5/announcements": () =>
        jsonResponse({ announcements: [] }),
      "POST /api/sections/5/announcements": () => gate.promise,
    });

    render(
      <AnnouncementsPanel
        url="/api/sections/5/announcements"
        socketPath="/ws/sections/5/chat"
        staff
        socket={() => null}
      />,
    );
    const user = userEvent.setup();
    const box = await screen.findByRole("textbox", {
      name: messages["announcements.label"],
    });
    await user.type(box, "Ikki marta bosma");
    const submitBtn = screen.getByRole("button", {
      name: messages["announcements.publish"],
    });

    await user.dblClick(submitBtn);
    expect(submitBtn).toBeDisabled();
    expect(counts["POST /api/sections/5/announcements"]).toBe(1);

    gate.resolve(jsonResponse(ann(1, "Ikki marta bosma"), 201));
    await waitFor(() => expect(box).toHaveValue(""));
  });

  it("havola yaratish va a'zoni tasdiqlash dblclick -> faqat bitta fetch", async () => {
    const linkGate = deferred<Response>();
    const decideGate = deferred<Response>();
    const { counts } = makeDeferredFetch({
      "GET /api/auth/me": () => jsonResponse(TEACHER),
      "GET /api/sections": () => jsonResponse({ results: [SECTION] }),
      "GET /api/sections/5": () => jsonResponse(SECTION),
      "GET /api/sections/5/members?status=pending": () =>
        jsonResponse({ results: PENDING }),
      "GET /api/sections/5/members?status=approved": () =>
        jsonResponse({ results: APPROVED }),
      "POST /api/sections/5/join-token": () => linkGate.promise,
      "POST /api/sections/5/members/decide": () => decideGate.promise,
    });

    window.history.replaceState(null, "", "/sections/5");
    render(<App />);
    const user = userEvent.setup();

    const rotateBtn = await screen.findByRole("button", {
      name: messages["section.link.rotate"],
    });
    await user.dblClick(rotateBtn);
    expect(rotateBtn).toBeDisabled();
    expect(counts["POST /api/sections/5/join-token"]).toBe(1);

    linkGate.resolve(
      jsonResponse({ token: "t", join_path: "/join/tok1234567890" }, 201),
    );
    await waitFor(() => expect(rotateBtn).not.toBeDisabled());

    await user.click(await screen.findByLabelText("Ali Valiyev"));
    const approveBtn = screen.getByRole("button", {
      name: messages["section.requests.approve"],
    });
    await user.dblClick(approveBtn);
    expect(approveBtn).toBeDisabled();
    expect(counts["POST /api/sections/5/members/decide"]).toBe(1);

    decideGate.resolve(
      jsonResponse({ approved: [11], rejected: [], skipped: [] }),
    );
    await waitFor(() =>
      expect(
        screen.getByText("Tasdiqlandi: 1, rad etildi: 0."),
      ).toBeInTheDocument(),
    );
  });

  it("oyna ochish va yopish dblclick -> faqat bitta fetch", async () => {
    const openGate = deferred<Response>();
    const closeGate = deferred<Response>();
    const { counts } = makeDeferredFetch({
      "GET /api/sections/5/windows": () =>
        jsonResponse({
          server_time: "2026-12-01T05:10:00Z",
          windows: WINDOW_ROWS,
        }),
      "GET /api/sections/5/deadlines": () => jsonResponse({ deadlines: [] }),
      "POST /api/sections/5/windows/M01/open-now": () => openGate.promise,
      "POST /api/sections/5/windows/M02/close": () => closeGate.promise,
    });

    render(<SectionWindowsPanel sectionId={5} />);
    const user = userEvent.setup();

    const m01Row = (await screen.findByText("M01 Kirish")).closest(
      "tr",
    ) as HTMLElement;
    await user.click(
      within(m01Row).getByRole("button", {
        name: messages["windows.configure"],
      }),
    );
    const m01Dialog = await screen.findByRole("dialog");
    await user.click(
      within(m01Dialog).getByRole("radio", { name: messages["windows.openNow"] }),
    );
    const saveBtn = within(m01Dialog).getByRole("button", {
      name: messages["windows.dialog.save"],
    });
    await user.dblClick(saveBtn);
    expect(saveBtn).toBeDisabled();
    expect(counts["POST /api/sections/5/windows/M01/open-now"]).toBe(1);

    openGate.resolve(jsonResponse(WINDOW_ROWS[1]));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());

    const m02Row = (await screen.findByText("M02 Regressiya")).closest(
      "tr",
    ) as HTMLElement;
    await user.click(
      within(m02Row).getByRole("button", { name: messages["windows.configure"] }),
    );
    const m02Dialog = await screen.findByRole("dialog");
    await user.click(
      within(m02Dialog).getByRole("radio", { name: messages["windows.closed"] }),
    );
    await user.click(
      within(m02Dialog).getByRole("button", { name: messages["windows.dialog.save"] }),
    );
    const confirmBtn = within(await screen.findByRole("dialog")).getByRole(
      "button",
      { name: messages["windows.closeConfirmOk"] },
    );
    await user.dblClick(confirmBtn);
    expect(confirmBtn).toBeDisabled();
    expect(counts["POST /api/sections/5/windows/M02/close"]).toBe(1);

    closeGate.resolve(jsonResponse(WINDOW_ROWS[0]));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  });

  it("sozlamalarni saqlash dblclick (SectionSettingsPanel va SectionPage Settings) -> faqat bitta PATCH", async () => {
    const sectionGate = deferred<Response>();
    const panelGate = deferred<Response>();
    const { counts } = makeDeferredFetch({
      "GET /api/auth/me": () => jsonResponse(TEACHER),
      "GET /api/sections": () => jsonResponse({ results: [SECTION] }),
      "GET /api/sections/5": () => jsonResponse(SECTION),
      "GET /api/sections/5/settings": () => jsonResponse(SETTINGS),
      "PATCH /api/sections/5": () => sectionGate.promise,
      "PATCH /api/sections/5/settings": () => panelGate.promise,
    });

    window.history.replaceState(null, "", "/sections/5/settings");
    render(<App />);
    const user = userEvent.setup();

    const basicSave = await screen.findByRole("button", {
      name: messages["section.save"],
    });
    await user.dblClick(basicSave);
    expect(basicSave).toBeDisabled();
    expect(counts["PATCH /api/sections/5"]).toBe(1);
    sectionGate.resolve(jsonResponse(SECTION));
    await waitFor(() => expect(basicSave).not.toBeDisabled());

    const panelSave = await screen.findByRole("button", {
      name: messages["settings.save"],
    });
    await user.dblClick(panelSave);
    expect(panelSave).toBeDisabled();
    expect(counts["PATCH /api/sections/5/settings"]).toBe(1);
    panelGate.resolve(jsonResponse(SETTINGS));
    await waitFor(() => expect(panelSave).not.toBeDisabled());
  });
});

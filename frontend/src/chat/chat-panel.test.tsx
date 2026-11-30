import { act, cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";
import ChatPanel from "./ChatPanel";
import { type ChatMessage, mergeMessages } from "./chat";

function msg(
  id: number,
  text: string,
  patch: Partial<ChatMessage> = {},
): ChatMessage {
  return {
    id,
    text,
    author: { id: 1, full_name: "Aliyev Vali", role: "student" },
    created_at: "2026-12-01T05:00:00Z",
    deleted: false,
    ...patch,
  };
}

function fakeSocket() {
  return {
    onmessage: null as ((e: { data: string }) => void) | null,
    onclose: null as (() => void) | null,
    close: vi.fn(),
  };
}

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("COM-01: guruh chati", () => {
  it("mergeMessages: ID bo'yicha tartib, takrorsiz, yangisi ustun", () => {
    const merged = mergeMessages(
      [msg(2, "b"), msg(1, "a")],
      [msg(2, "", { deleted: true }), msg(3, "c")],
    );
    expect(merged.map((m) => [m.id, m.deleted])).toEqual([
      [1, false],
      [2, true],
      [3, false],
    ]);
  });

  it("tarix, oldingilari, yuborish va WebSocket xabari; HTML matn sifatida", async () => {
    const calls = mockApi({
      "GET /api/me/chat": () => ({
        status: 200,
        body: {
          messages: [
            msg(3, "<b>salom</b>"),
            msg(2, "ikkinchi", {
              author: { id: 9, full_name: "Ustoz", role: "instructor" },
            }),
          ],
          next_before: 2,
          chat_enabled: true,
        },
      }),
      "GET /api/me/chat?before=2": () => ({
        status: 200,
        body: {
          messages: [msg(1, "birinchi")],
          next_before: null,
          chat_enabled: true,
        },
      }),
      "POST /api/me/chat": () => ({ status: 201, body: msg(4, "yangi") }),
    });
    const ws = fakeSocket();
    render(
      <ChatPanel
        url="/api/me/chat"
        socketPath="/ws/student"
        socket={() => ws}
      />,
    );
    const user = userEvent.setup();
    const log = await screen.findByRole("list", { name: messages["chat.log"] });
    expect(
      within(log)
        .getAllByRole("listitem")
        .map((li) => li.textContent),
    ).toEqual([
      expect.stringContaining("ikkinchi"),
      expect.stringContaining("<b>salom</b>"),
    ]);
    expect(log).toHaveTextContent(messages["chat.instructor"]);
    expect(log.querySelector("b")).toBeNull();

    await user.click(
      screen.getByRole("button", { name: messages["chat.older"] }),
    );
    expect(await within(log).findByText("birinchi")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: messages["chat.older"] }),
    ).toBeNull();

    await user.type(
      screen.getByRole("textbox", { name: messages["chat.label"] }),
      "yangi",
    );
    await user.click(
      screen.getByRole("button", { name: messages["chat.send"] }),
    );
    expect(await within(log).findByText("yangi")).toBeInTheDocument();
    expect(calls.find((c) => c.method === "POST")?.body).toEqual({
      text: "yangi",
    });

    act(() => {
      ws.onmessage?.({ data: "buzuq" });
      ws.onmessage?.({ data: JSON.stringify({ type: "window.changed" }) });
      ws.onmessage?.({
        data: JSON.stringify({
          type: "chat.message",
          message: msg(3, "", { deleted: true }),
        }),
      });
    });
    expect(
      await within(log).findByText(messages["chat.deleted"]),
    ).toBeInTheDocument();
    expect(within(log).getAllByRole("listitem")).toHaveLength(4);
  });

  it("chat yopiq: talaba yoza olmaydi, o'qituvchi yozadi", async () => {
    mockApi({
      "GET /api/sections/5/chat": () => ({
        status: 200,
        body: { messages: [], next_before: null, chat_enabled: false },
      }),
    });
    render(
      <ChatPanel
        url="/api/sections/5/chat"
        socketPath="/ws/sections/5/chat"
        staff
        socket={() => null}
      />,
    );
    expect(
      await screen.findByText(messages["chat.disabledStaff"]),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("textbox", { name: messages["chat.label"] }),
    ).toBeInTheDocument();
    cleanup();
    mockApi({
      "GET /api/me/chat": () => ({
        status: 200,
        body: { messages: [], next_before: null, chat_enabled: false },
      }),
    });
    render(
      <ChatPanel
        url="/api/me/chat"
        socketPath="/ws/student"
        socket={() => null}
      />,
    );
    expect(
      await screen.findByText(messages["chat.disabled"]),
    ).toBeInTheDocument();
    expect(screen.queryByRole("textbox")).toBeNull();
  });

  it("server xatolari: flood (429), chat yopildi (403), boshqa", async () => {
    let reply: { status: number; body?: unknown } = { status: 429 };
    mockApi({
      "GET /api/me/chat": () => ({
        status: 200,
        body: { messages: [], next_before: null, chat_enabled: true },
      }),
      "POST /api/me/chat": () => reply,
    });
    render(
      <ChatPanel
        url="/api/me/chat"
        socketPath="/ws/student"
        socket={() => null}
      />,
    );
    const user = userEvent.setup();
    const box = await screen.findByRole("textbox", {
      name: messages["chat.label"],
    });
    await user.type(box, "x");
    await user.click(
      screen.getByRole("button", { name: messages["chat.send"] }),
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      messages["chat.tooFast"],
    );
    reply = { status: 500 };
    await user.click(
      screen.getByRole("button", { name: messages["chat.send"] }),
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      messages["chat.failed"],
    );
    reply = { status: 403, body: { code: "chat_disabled" } };
    await user.click(
      screen.getByRole("button", { name: messages["chat.send"] }),
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      messages["chat.disabled"],
    );
    expect(screen.queryByRole("textbox")).toBeNull();
  });

  it("ulanish bo'lmasa polling bilan yangilanadi va qayta ulanadi; unmount — yopadi", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    let list = [msg(1, "a")];
    const calls = mockApi({
      "GET /api/me/chat": () => ({
        status: 200,
        body: { messages: list, next_before: null, chat_enabled: true },
      }),
    });
    const ws = fakeSocket();
    let opened = 0;
    const { unmount } = render(
      <ChatPanel
        url="/api/me/chat"
        socketPath="/ws/student"
        socket={() => {
          opened += 1;
          return opened === 1 ? null : ws;
        }}
      />,
    );
    expect(await screen.findByText("a")).toBeInTheDocument();
    list = [msg(2, "b"), msg(1, "a")];
    await act(async () => {
      await vi.advanceTimersByTimeAsync(5000);
    });
    expect(await screen.findByText("b")).toBeInTheDocument();
    expect(opened).toBe(2);
    const before = calls.length;
    await act(async () => {
      await vi.advanceTimersByTimeAsync(5000);
    });
    expect(calls.length).toBe(before);
    act(() => ws.onclose?.());
    unmount();
    expect(ws.close).not.toHaveBeenCalled();
  });
});

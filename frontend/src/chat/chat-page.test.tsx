import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import messages from "../i18n/uz.json";
import ChatPage from "../pages/ChatPage";
import { mockApi } from "../test-utils";
import ChatComposer from "./ChatComposer";
import ChatPanel from "./ChatPanel";
import { type ChatMessage, type ChatThreadState, applyThreadState } from "./chat";

function msg(id: number, text: string, patch: Partial<ChatMessage> = {}): ChatMessage {
  return {
    id,
    text,
    author: { id: 1, full_name: "Aliyev Vali", role: "student", photo_url: null },
    created_at: "2026-12-08T10:00:00Z",
    deleted: false,
    scope: "section",
    topic: null,
    recipient_ids: [],
    image_url: null,
    ...patch,
  };
}

function state(key: string, patch: Partial<ChatThreadState> = {}): ChatThreadState {
  return {
    key,
    kind: key.split(":")[0] ?? "section",
    peer_ids: key.startsWith("direct:") ? key.slice(7).split(",").map(Number) : [],
    topic: null,
    last_read_id: 0,
    unread: 0,
    muted: false,
    pinned: false,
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

function imageFile(name = "shot.png", type = "image/png") {
  return new File(["png"], name, { type });
}

beforeEach(() => {
  window.localStorage.clear();
  Object.defineProperty(URL, "createObjectURL", { value: vi.fn(() => "blob:x"), configurable: true });
  Object.defineProperty(URL, "revokeObjectURL", { value: vi.fn(), configurable: true });
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("COM-07 (#606): ixcham composer — Enter, Shift+Enter va sudrab tashlash", () => {
  it("Enter yuboradi, Shift+Enter yangi qator qo'shadi", async () => {
    const onSend = vi.fn(async () => true);
    const user = userEvent.setup();
    render(<ChatComposer label="Xabar:" busy={false} onSend={onSend} />);
    const box = screen.getByRole("textbox", { name: "Xabar:" });
    await user.type(box, "Birinchi{Shift>}{Enter}{/Shift}ikkinchi");
    expect(onSend).not.toHaveBeenCalled();
    expect(box).toHaveValue("Birinchi\nikkinchi");
    await user.keyboard("{Enter}");
    expect(onSend).toHaveBeenCalledWith({ text: "Birinchi\nikkinchi", image: null });
    await waitFor(() => expect(box).toHaveValue(""));
  });

  it("bo'sh matnda Enter hech narsa yubormaydi; IME tarkibida ham yubormaydi", async () => {
    const onSend = vi.fn(async () => true);
    render(<ChatComposer label="Xabar:" busy={false} onSend={onSend} />);
    const box = screen.getByRole("textbox", { name: "Xabar:" });
    fireEvent.keyDown(box, { key: "Enter" });
    fireEvent.change(box, { target: { value: "salom" } });
    fireEvent.keyDown(box, { key: "Enter", isComposing: true });
    expect(onSend).not.toHaveBeenCalled();
  });

  it("rasm sudrab tashlansa ko'rinish chiqadi; noto'g'ri fayl — xato", async () => {
    const onSend = vi.fn(async () => true);
    render(<ChatComposer label="Xabar:" busy={false} onSend={onSend} />);
    const form = screen.getByRole("textbox", { name: "Xabar:" }).closest("form") as HTMLFormElement;
    fireEvent.dragEnter(form, { dataTransfer: { types: ["Files"], files: [] } });
    expect(form).toHaveClass("chat-drop-active");
    expect(screen.getByText(messages["chat.dropHint"])).toBeInTheDocument();
    fireEvent.dragLeave(form, { dataTransfer: { types: ["Files"], files: [] } });
    expect(form).not.toHaveClass("chat-drop-active");

    fireEvent.drop(form, { dataTransfer: { types: ["Files"], files: [new File(["x"], "a.txt", { type: "text/plain" })] } });
    expect(screen.getByRole("alert")).toHaveTextContent(messages["chat.imageBadType"]);

    fireEvent.dragOver(form, { dataTransfer: { types: ["Files"], files: [] } });
    fireEvent.drop(form, { dataTransfer: { types: ["Files"], files: [imageFile()] } });
    expect(screen.getByAltText(messages["chat.imagePreviewAlt"])).toBeInTheDocument();
    expect(form).not.toHaveClass("chat-drop-active");

    fireEvent.click(screen.getByRole("button", { name: messages["chat.send"] }));
    await waitFor(() => expect(onSend).toHaveBeenCalledWith({ text: "", image: expect.any(File) }));
  });
});

describe("COM-08 (#606): server holati — o'qilmaganlar, pin, mute", () => {
  it("applyThreadState: pin tepada, server o'qilmaganlari va mute qo'shiladi", () => {
    const threads = applyThreadState(
      [
        { id: "section", kind: "section", title: "Guruh", recipientIds: [], lastId: 5, unread: 0 },
        { id: "direct:2", kind: "direct", title: "Bobur", recipientIds: [2], lastId: 4, unread: 1 },
        { id: "direct:3", kind: "direct", title: "Dilnoza", recipientIds: [3], lastId: 3, unread: 0 },
      ],
      {
        "direct:3": state("direct:3", { pinned: true, unread: 4 }),
        "direct:2": state("direct:2", { muted: true, unread: 0 }),
      },
      "section",
    );
    expect(threads.map((th) => th.id)).toEqual(["direct:3", "section", "direct:2"]);
    expect(threads[0]).toMatchObject({ pinned: true, unread: 4 });
    expect(threads[2]).toMatchObject({ muted: true, unread: 1 });
    // faol suhbatda o'qilmagan ko'rsatilmaydi
    const active = applyThreadState(threads, { "direct:3": state("direct:3", { unread: 4 }) }, "direct:3");
    expect(active.find((th) => th.id === "direct:3")?.unread).toBe(0);
  });

  it("suhbatlar serverdan: o'qilmaganlar belgisi, pin/mute so'rovlari, o'qildi va faqat menda o'chirish", async () => {
    let threadList = [
      state("section", { last_read_id: 2, unread: 0 }),
      state("direct:9", { unread: 3, last_read_id: 0 }),
      state("direct:2", { pinned: true, muted: true, unread: 0, last_read_id: 7 }),
    ];
    const calls = mockApi({
      "GET /api/me/chat/recipients": () => ({
        status: 200,
        body: {
          recipients: [
            { id: 9, full_name: "Ustoz Olim", role: "instructor", photo_url: null },
            { id: 2, full_name: "Bobur Karimov", role: "student", photo_url: null },
          ],
        },
      }),
      "GET /api/me/chat": () => ({
        status: 200,
        body: {
          messages: [
            msg(1, "Guruh xabari"),
            msg(2, "Ikkinchi guruh xabari", {
              author: { id: 2, full_name: "Bobur Karimov", role: "student", photo_url: null },
            }),
            msg(3, "Ustozdan", {
              scope: "direct",
              author: { id: 9, full_name: "Ustoz Olim", role: "instructor", photo_url: null },
              recipient_ids: [1],
            }),
          ],
          next_before: null,
          chat_enabled: true,
        },
      }),
      "GET /api/me/chat/threads": () => ({ status: 200, body: { threads: threadList } }),
      "PUT /api/me/chat/threads/direct%3A9": (call) => ({
        status: 200,
        body: state("direct:9", { ...(call.body as object), unread: 0 }),
      }),
      "PUT /api/me/chat/threads/direct%3A2": (call) => ({
        status: 200,
        body: state("direct:2", { pinned: true, muted: true, ...(call.body as object) }),
      }),
      "POST /api/me/chat/messages/2/hide": () => ({ status: 204, body: undefined }),
    });
    const ws = fakeSocket();
    const user = userEvent.setup();
    render(
      <ChatPanel
        url="/api/me/chat"
        socketPath="/ws/student"
        recipientsUrl="/api/me/chat/recipients"
        socket={() => ws}
        threadState
      />,
    );

    expect(await screen.findByText("Guruh xabari")).toBeInTheDocument();
    const list = screen.getByRole("complementary", { name: messages["chat.threads"] });
    // pin tepada (Bobur), keyin Guruh; Ustoz — serverdagi 3 ta o'qilmagan
    await waitFor(() => {
      const titles = within(list)
        .getAllByRole("button", { name: /^(Guruh|Ustoz Olim|Bobur Karimov)/ })
        .map((b) => b.textContent ?? "");
      expect(titles[0]).toMatch(/Bobur Karimov/);
    });
    const teacher = within(list).getByRole("button", { name: /^Ustoz Olim/ });
    expect(teacher).toHaveTextContent("3");
    expect(within(list).getByLabelText(messages["chat.mutedIcon"])).toBeInTheDocument();

    // Ustoz suhbati tanlansa — o'qildi so'rovi (oxirgi xabar ID'si)
    await user.click(teacher);
    expect(await screen.findByText("Ustozdan")).toBeInTheDocument();
    await waitFor(() =>
      expect(calls).toContainEqual(
        expect.objectContaining({ method: "PUT", path: "/api/me/chat/threads/direct%3A9", body: { last_read_id: 3 } }),
      ),
    );
    expect(teacher).not.toHaveTextContent("3");

    // Bobur suhbati menyusi: mute o'chiriladi, pin olinadi
    await user.click(within(list).getByRole("button", { name: messages["chat.threadMenu"].replace("{name}", "Bobur Karimov") }));
    await user.click(screen.getByRole("menuitem", { name: messages["chat.unmute"] }));
    await waitFor(() =>
      expect(calls).toContainEqual(
        expect.objectContaining({ method: "PUT", path: "/api/me/chat/threads/direct%3A2", body: { muted: false } }),
      ),
    );
    await waitFor(() => expect(within(list).queryByLabelText(messages["chat.mutedIcon"])).not.toBeInTheDocument());
    await user.click(within(list).getByRole("button", { name: messages["chat.threadMenu"].replace("{name}", "Bobur Karimov") }));
    await user.click(screen.getByRole("menuitem", { name: messages["chat.unpin"] }));
    await waitFor(() =>
      expect(calls).toContainEqual(
        expect.objectContaining({ method: "PUT", path: "/api/me/chat/threads/direct%3A2", body: { pinned: false } }),
      ),
    );

    // Guruhga qaytib, xabarni faqat menda o'chirish
    await user.click(within(list).getByRole("button", { name: /^Guruh/ }));
    expect(await screen.findByText("Ikkinchi guruh xabari")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: messages["chat.messageMenu"].replace("{name}", "Bobur Karimov") }));
    await user.click(screen.getByRole("menuitem", { name: messages["chat.hideForMe"] }));
    await waitFor(() => expect(screen.queryByText("Ikkinchi guruh xabari")).not.toBeInTheDocument());
    expect(calls).toContainEqual(expect.objectContaining({ method: "POST", path: "/api/me/chat/messages/2/hide" }));

    // Boshqa tab'dan: chat.hidden va chat.read hodisalari
    act(() => {
      ws.onmessage?.({ data: JSON.stringify({ type: "chat.hidden", message_id: 1 }) });
    });
    await waitFor(() => expect(screen.queryByText("Guruh xabari")).not.toBeInTheDocument());
    threadList = [];
  });

  it("chat.read hodisasi boshqa tab'da o'qilganini belgilaydi; xato — xabar", async () => {
    mockApi({
      "GET /api/me/chat/recipients": () => ({
        status: 200,
        body: { recipients: [{ id: 9, full_name: "Ustoz Olim", role: "instructor", photo_url: null }] },
      }),
      "GET /api/me/chat": () => ({
        status: 200,
        body: {
          messages: [
            msg(3, "Ustozdan", {
              scope: "direct",
              author: { id: 9, full_name: "Ustoz Olim", role: "instructor", photo_url: null },
              recipient_ids: [1],
            }),
          ],
          next_before: null,
          chat_enabled: true,
        },
      }),
      "GET /api/me/chat/threads": () => ({
        status: 200,
        body: { threads: [state("section"), state("direct:9", { unread: 1 })] },
      }),
      "PUT /api/me/chat/threads/direct%3A9": () => ({ status: 500, body: {} }),
    });
    const ws = fakeSocket();
    const user = userEvent.setup();
    render(
      <ChatPanel
        url="/api/me/chat"
        socketPath="/ws/student"
        recipientsUrl="/api/me/chat/recipients"
        socket={() => ws}
        threadState
      />,
    );
    const list = await screen.findByRole("complementary", { name: messages["chat.threads"] });
    const teacher = await within(list).findByRole("button", { name: /^Ustoz Olim/ });
    await waitFor(() => expect(teacher).toHaveTextContent("1"));
    act(() => {
      ws.onmessage?.({ data: JSON.stringify({ type: "chat.read", thread: "direct:9", last_read_id: 3 }) });
    });
    await waitFor(() => expect(teacher).not.toHaveTextContent("1"));

    await user.click(within(list).getByRole("button", { name: messages["chat.threadMenu"].replace("{name}", "Ustoz Olim") }));
    await user.click(screen.getByRole("menuitem", { name: messages["chat.mute"] }));
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["chat.moderationFailed"]);
    // Escape menyuni yopadi
    await user.click(within(list).getByRole("button", { name: messages["chat.threadMenu"].replace("{name}", "Ustoz Olim") }));
    expect(screen.getByRole("menu")).toBeInTheDocument();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
  });
});

describe("COM-07 (#606): /chat sahifasi", () => {
  it("sarlavha, ikki ustunli maket va suhbatlar holati yoqilgan", async () => {
    const calls = mockApi({
      "GET /api/me/chat/recipients": () => ({ status: 200, body: { recipients: [] } }),
      "GET /api/me/chat": () => ({
        status: 200,
        body: { messages: [msg(1, "Salom")], next_before: null, chat_enabled: true },
      }),
      "GET /api/me/chat/threads": () => ({ status: 200, body: { threads: [state("section")] } }),
    });
    const { container } = render(<ChatPage />);
    expect(screen.getByRole("heading", { level: 1, name: messages["chat.pageTitle"] })).toBeInTheDocument();
    expect(await screen.findByText("Salom")).toBeInTheDocument();
    expect(container.querySelector(".chat-page")).not.toBeNull();
    expect(calls.some((c) => c.path === "/api/me/chat/threads")).toBe(true);
  });

  it("guruhga a'zo bo'lmagan talaba — tushuntirish", async () => {
    mockApi({
      "GET /api/me/chat/recipients": () => ({ status: 404, body: {} }),
      "GET /api/me/chat": () => ({ status: 404, body: { code: "no_membership" } }),
    });
    render(<ChatPage />);
    expect(await screen.findByText(messages["chat.unavailable"])).toBeInTheDocument();
  });
});

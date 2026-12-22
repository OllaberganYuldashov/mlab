import {
  act,
  cleanup,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import messages from "../i18n/uz.json";
import ChatPage from "../pages/ChatPage";
import LabPage from "../pages/LabPage";
import { mockApi } from "../test-utils";
import ChatPanel from "./ChatPanel";
import LabCommentsPanel from "./LabCommentsPanel";
import { ChatMessageBody, PythonCodeBlock } from "./PythonCodeBlock";
import type { ChatMessage } from "./chat";
import {
  CHAT_TO_LAB_CHANNEL,
  CHAT_TO_LAB_STORAGE_KEY,
  consumePendingChatCode,
  evaluateChatCopy,
  isStaffAuthorRole,
  sendCodeToLab,
} from "./chatToLab";
import { highlightPython, parseMessageSegments } from "./codeBlocks";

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

function msg(
  id: number,
  text: string,
  patch: Partial<ChatMessage> = {},
): ChatMessage {
  return {
    id,
    text,
    author: {
      id: 1,
      full_name: "Aliyev Vali",
      role: "student",
      photo_url: null,
    },
    created_at: "2026-12-20T09:00:00Z",
    deleted: false,
    scope: "section",
    topic: null,
    recipient_ids: [],
    image_url: null,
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

beforeEach(() => {
  window.localStorage.clear();
  window.sessionStorage.clear();
});

afterEach(() => {
  cleanup();
  window.sessionStorage.clear();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("COM-09 (#607): Python kod bloklarini ajratish va statik ranglash", () => {
  it("oddiy matn, python/py bloklar va bir nechta blokni to'g'ri ajratadi", () => {
    expect(parseMessageSegments("Oddiy xabar")).toEqual([
      { kind: "text", text: "Oddiy xabar" },
    ]);

    const mixed = [
      "Mana yechim:",
      "```python",
      "def f(x):",
      "    return x + 1",
      "```",
      "Yoki qisqasi:",
      "```py",
      "print(42)",
      "```",
      "Omad!",
    ].join("\n");

    expect(parseMessageSegments(mixed)).toEqual([
      { kind: "text", text: "Mana yechim:" },
      { kind: "python", code: "def f(x):\n    return x + 1" },
      { kind: "text", text: "Yoki qisqasi:" },
      { kind: "python", code: "print(42)" },
      { kind: "text", text: "Omad!" },
    ]);

    // Boshqa til yoki yopilmagan blok oddiy matn bo'lib qoladi
    const jsBlock = "```js\nconsole.log(1)\n```";
    expect(parseMessageSegments(jsBlock)).toEqual([
      { kind: "text", text: jsBlock },
    ]);
    const unclosed = "```python\nx = 1";
    expect(parseMessageSegments(unclosed)).toEqual([
      { kind: "text", text: unclosed },
    ]);
  });

  it("CodeMirror/Lezer parseri orqali kalit so'z, satr, izoh, son va funksiyani ranglaydi", () => {
    const code = [
      "import math",
      "# yig'indi",
      "def calc(n):",
      "    msg = 'salom'",
      "    return n + 42 if True else None",
    ].join("\n");

    const spans = highlightPython(code);
    expect(spans.map((s) => s.text).join("")).toBe(code);
    expect(spans).toContainEqual({ text: "import", className: "py-kw" });
    expect(spans).toContainEqual({ text: "# yig'indi", className: "py-cmt" });
    expect(spans).toContainEqual({ text: "def", className: "py-kw" });
    expect(spans).toContainEqual({ text: "calc", className: "py-fn" });
    expect(spans).toContainEqual({ text: "'salom'", className: "py-str" });
    expect(spans).toContainEqual({ text: "return", className: "py-kw" });
    expect(spans).toContainEqual({ text: "42", className: "py-num" });
    expect(spans).toContainEqual({ text: "True", className: "py-num" });
    expect(spans).toContainEqual({ text: "None", className: "py-num" });
  });

  it("HTML/XSS injeksiyasidan xavfsiz — faqat React matn va span elementlari", () => {
    const text = [
      "<b>salom</b>",
      "```python",
      'x = "<script>alert(1)</script>"',
      "```",
    ].join("\n");

    const { container } = render(
      <ChatMessageBody
        text={text}
        authorRole="student"
        messageId={1}
        canCopyToLab
      />,
    );

    expect(container.querySelector("b")).toBeNull();
    expect(container.querySelector("script")).toBeNull();
    expect(container).toHaveTextContent("<b>salom</b>");
    expect(container).toHaveTextContent('<script>alert(1)</script>');
    expect(container.querySelector(".py-str")).toHaveTextContent(
      '"<script>alert(1)</script>"',
    );
  });
});

describe("COM-09, ACC-09 (#607): 'Laboratoriyaga nusxalash' tugmasi ko'rinishi", () => {
  const codeMsg = "Sinab ko'ring:\n```python\nx = 10\nprint(x)\n```";

  it("oddiy rejimda talabaga ko'rinadi, nazorat rejimida va o'qituvchida yo'q", async () => {
    mockApi({
      "GET /api/me/chat": () => ({
        status: 200,
        body: {
          messages: [
            msg(1, codeMsg, {
              author: {
                id: 9,
                full_name: "Ustoz Olim",
                role: "instructor",
                photo_url: null,
              },
            }),
          ],
          next_before: null,
          chat_enabled: true,
        },
      }),
    });

    const { rerender } = render(
      <ChatPanel
        url="/api/me/chat"
        socketPath="/ws/student"
        socket={() => fakeSocket()}
      />,
    );

    expect(
      await screen.findByRole("button", {
        name: messages["chat.code.copyToLab"],
      }),
    ).toBeInTheDocument();

    // Nazorat rejimida tugma umuman chiqmaydi
    rerender(
      <ChatPanel
        url="/api/me/chat"
        socketPath="/ws/student"
        socket={() => fakeSocket()}
        proctored
      />,
    );
    expect(
      screen.queryByRole("button", { name: messages["chat.code.copyToLab"] }),
    ).toBeNull();

    // O'qituvchi (staff) uchun tugma chiqmaydi
    rerender(
      <ChatPanel
        url="/api/me/chat"
        socketPath="/ws/student"
        socket={() => fakeSocket()}
        staff
      />,
    );
    expect(
      screen.queryByRole("button", { name: messages["chat.code.copyToLab"] }),
    ).toBeNull();
  });

  it("ChatPage ochiq nazorat oynasini /api/me/next-window dan aniqlab tugmani yashiradi", async () => {
    vi.stubGlobal("WebSocket", undefined);
    mockApi({
      "GET /api/me/chat/recipients": () => ({
        status: 200,
        body: { recipients: [] },
      }),
      "GET /api/me/chat": () => ({
        status: 200,
        body: {
          messages: [msg(1, codeMsg)],
          next_before: null,
          chat_enabled: true,
        },
      }),
      "GET /api/me/chat/threads": () => ({
        status: 200,
        body: { threads: [] },
      }),
      "GET /api/me/next-window": () => ({
        status: 200,
        body: {
          server_time: "2026-12-20T09:00:00Z",
          open: [
            {
              topic: { code: "M01", title: "ML" },
              mode: "manual",
              proctored: true,
              state: { status: "open", opens_at: null, closes_at: null },
            },
          ],
          next: null,
        },
      }),
    });

    render(<ChatPage />);
    expect(await screen.findByText(/Sinab ko'ring:/)).toBeInTheDocument();
    await waitFor(() =>
      expect(
        screen.queryByRole("button", { name: messages["chat.code.copyToLab"] }),
      ).toBeNull(),
    );
  });

  it("bo'sh kod blokida nusxalash tugmasi chiqmaydi", () => {
    render(
      <PythonCodeBlock code="   " authorRole="student" canCopyToLab />,
    );
    expect(
      screen.queryByRole("button", { name: messages["chat.code.copyToLab"] }),
    ).toBeNull();
  });
});

describe("COM-09, INT-01, ACC-09 (#607): paste qoidasi va laboratoriyaga o'tkazish", () => {
  it("evaluateChatCopy: talaba uzun kodi bloklanadi, o'qituvchi istisno, nazoratda hammasi bloklanadi", () => {
    expect(isStaffAuthorRole("instructor")).toBe(true);
    expect(isStaffAuthorRole("admin")).toBe(true);
    expect(isStaffAuthorRole("super_admin")).toBe(true);
    expect(isStaffAuthorRole("student")).toBe(false);

    const normal = { limit: 10, proctored: false };
    expect(evaluateChatCopy("x = 1", "student", normal)).toEqual({
      allowed: true,
      size: 5,
      exempt: false,
    });
    expect(evaluateChatCopy("x = 'uzun matn 12345'", "student", normal)).toEqual({
      allowed: false,
      size: 21,
      reason: "too_large",
    });
    expect(
      evaluateChatCopy("x = 'uzun ustoz kodi 12345'", "instructor", normal),
    ).toEqual({
      allowed: true,
      size: 27,
      exempt: true,
    });
    expect(
      evaluateChatCopy("x = 'uzun admin kodi 12345'", "admin", normal),
    ).toEqual({
      allowed: true,
      size: 27,
      exempt: true,
    });

    const proctored = { limit: 200, proctored: true };
    expect(evaluateChatCopy("x = 1", "student", proctored)).toEqual({
      allowed: false,
      size: 5,
      reason: "proctored",
    });
    expect(evaluateChatCopy("x = 1", "instructor", proctored)).toEqual({
      allowed: false,
      size: 5,
      reason: "proctored",
    });
  });

  it("sessionStorage orqali saqlaydi, bir marta iste'mol qiladi va eskirganini e'tiborsiz qoldiradi", () => {
    const sent = sendCodeToLab({
      code: "print(1)",
      authorRole: "student",
      messageId: 7,
    });
    expect(window.sessionStorage.getItem(CHAT_TO_LAB_STORAGE_KEY)).toBeTruthy();

    const got = consumePendingChatCode(sent.createdAt + 1000);
    expect(got).toMatchObject({
      id: sent.id,
      code: "print(1)",
      authorRole: "student",
      messageId: 7,
    });
    expect(consumePendingChatCode()).toBeNull();

    const stale = sendCodeToLab({ code: "x = 2", authorRole: "student" });
    expect(consumePendingChatCode(stale.createdAt + 15 * 60 * 1000)).toBeNull();
  });

  it("boshqa tab'dagi lab kodni olsa, shu tab'dagi kutilayotgan nusxa o'chadi (ikki marta qo'shilmaydi)", async () => {
    // Boshqa tab `sessionStorage` ni ko'rmaydi — faqat kanal orqali tasdiqlaydi.
    const otherTab = new BroadcastChannel(CHAT_TO_LAB_CHANNEL);
    otherTab.onmessage = (e: MessageEvent<{ id?: string }>) =>
      otherTab.postMessage({ ack: e.data.id });
    sendCodeToLab({ code: "x = 1", authorRole: "student", messageId: 3 });
    expect(window.sessionStorage.getItem(CHAT_TO_LAB_STORAGE_KEY)).toBeTruthy();
    await waitFor(() =>
      expect(window.sessionStorage.getItem(CHAT_TO_LAB_STORAGE_KEY)).toBeNull(),
    );
    otherTab.close();
  });

  it("LabPage: BroadcastChannel orqali qisqa talaba kodi, uzun talaba kodi (blok) va uzun ustoz kodi (istisno)", async () => {
    vi.stubGlobal("WebSocket", undefined);
    const events: unknown[] = [];
    mockApi({
      "GET /api/labs/M01/work": () => ({
        status: 200,
        body: {
          version: 1,
          notebook: {
            format: 1,
            cells: [{ id: "c1", type: "code", source: "# boshlang'ich" }],
          },
          saved_at: "2026-12-20T09:00:00Z",
          policy: "on_time",
          paste_limit: 12,
          proctored: false,
        },
      }),
      "GET /api/course/topics": () => ({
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
              lab: { status: "open", opens_at: null, closes_at: null },
            },
          ],
        },
      }),
      "POST /api/labs/M01/events": (call) => {
        events.push(call.body);
        return { status: 201, body: { blocked: false, recorded: true } };
      },
      "POST /api/labs/M01/activity": () => ({ status: 204 }),
    });

    render(<LabPage code="M01" />);
    expect(
      await screen.findByRole("textbox", { name: "Kod katagi 1" }),
    ).toHaveValue("# boshlang'ich");

    // 1. Qisqa talaba kodi — ruxsat, yangi katak va INT-01 paste hodisasi
    act(() => {
      sendCodeToLab({ code: "x = 42", authorRole: "student", messageId: 10 });
    });
    expect(
      await screen.findByRole("textbox", { name: "Kod katagi 2" }),
    ).toHaveValue("x = 42");
    expect(screen.getByText(messages["lab.chatCopy.added"])).toBeInTheDocument();
    await waitFor(() => expect(events).toHaveLength(1));
    expect(events[0]).toMatchObject({ kind: "paste", size: 6 });

    // 2. Uzun talaba kodi — bloklanadi, yangi katak qo'shilmaydi, paste hodisasi yoziladi
    const longStudentCode = "print('juda uzun talaba kodi')";
    act(() => {
      sendCodeToLab({
        code: longStudentCode,
        authorRole: "student",
        messageId: 11,
      });
    });
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "ko'pi bilan 12 belgi",
    );
    expect(screen.queryByRole("textbox", { name: "Kod katagi 3" })).toBeNull();
    await waitFor(() => expect(events).toHaveLength(2));
    expect(events[1]).toMatchObject({
      kind: "paste",
      size: Array.from(longStudentCode).length,
      cell: "chat",
    });

    // 3. Uzun o'qituvchi kodi — istisno: ruxsat beriladi, katak qo'shiladi va paste qayd qilinadi
    const longTeacherCode = "for i in range(10):\n    print(i)";
    act(() => {
      sendCodeToLab({
        code: longTeacherCode,
        authorRole: "instructor",
        messageId: 12,
      });
    });
    expect(
      await screen.findByRole("textbox", { name: "Kod katagi 3" }),
    ).toHaveValue(longTeacherCode);
    await waitFor(() => expect(events).toHaveLength(3));
    // Server istisnoni xabar raqami bo'yicha o'zi tekshiradi (aks holda "rad etilgan paste" yozilardi).
    expect(events[2]).toMatchObject({
      kind: "paste",
      size: Array.from(longTeacherCode).length,
      message_id: 12,
    });
  });

  it("LabPage: sessionStorage orqali oldindan yuborilgan kodni yuklanganda katak qilib qo'shadi", async () => {
    vi.stubGlobal("WebSocket", undefined);
    const events: unknown[] = [];

    // Avval chatda tugma bosildi (BroadcastChannel eshituvchisi hali yo'q)
    sendCodeToLab({ code: "y = 99", authorRole: "student", messageId: 20 });

    mockApi({
      "GET /api/labs/M01/work": () => ({
        status: 200,
        body: {
          version: 1,
          notebook: {
            format: 1,
            cells: [{ id: "c1", type: "code", source: "a = 1" }],
          },
          saved_at: null,
          policy: "on_time",
          paste_limit: 200,
          proctored: false,
        },
      }),
      "GET /api/course/topics": () => ({
        status: 200,
        body: { course: { slug: "ml", title: "ML" }, topics: [] },
      }),
      "POST /api/labs/M01/events": (call) => {
        events.push(call.body);
        return { status: 201, body: { blocked: false, recorded: true } };
      },
      "POST /api/labs/M01/activity": () => ({ status: 204 }),
    });

    render(<LabPage code="M01" />);
    expect(
      await screen.findByRole("textbox", { name: "Kod katagi 2" }),
    ).toHaveValue("y = 99");
    await waitFor(() =>
      expect(events).toContainEqual(
        expect.objectContaining({ kind: "paste", size: 6 }),
      ),
    );
  });

  it("LabPage nazorat rejimida kelgan kodni rad etadi (o'qituvchidan bo'lsa ham) va Izohlar tabida tugma yo'q", async () => {
    vi.stubGlobal("WebSocket", undefined);
    const events: unknown[] = [];
    mockApi({
      "GET /api/labs/M01/work": () => ({
        status: 200,
        body: {
          version: 1,
          notebook: {
            format: 1,
            cells: [{ id: "c1", type: "code", source: "a = 1" }],
          },
          saved_at: null,
          policy: "on_time",
          paste_limit: 200,
          proctored: true,
        },
      }),
      "GET /api/course/topics": () => ({
        status: 200,
        body: { course: { slug: "ml", title: "ML" }, topics: [] },
      }),
      "GET /api/labs/M01/comments": () => ({
        status: 200,
        body: {
          messages: [
            msg(5, "```python\nprint(1)\n```", {
              scope: "lab",
              topic: "M01",
              author: {
                id: 9,
                full_name: "Ustoz",
                role: "instructor",
                photo_url: null,
              },
            }),
          ],
          next_before: null,
          is_open: true,
        },
      }),
      "POST /api/labs/M01/events": (call) => {
        events.push(call.body);
        return { status: 201, body: { blocked: true, recorded: true } };
      },
      "POST /api/labs/M01/activity": () => ({ status: 204 }),
    });

    const user = userEvent.setup();
    render(<LabPage code="M01" />);
    expect(
      await screen.findByRole("textbox", { name: "Kod katagi 1" }),
    ).toBeInTheDocument();

    // Izohlar tabida nazorat rejimida tugma ko'rinmaydi
    await user.click(
      screen.getByRole("tab", { name: messages["lab.tabs.comments"] }),
    );
    expect(await screen.findByText("print")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: messages["chat.code.copyToLab"] }),
    ).toBeNull();

    // Tashqaridan BroadcastChannel orqali kelgan kod ham bloklanadi
    act(() => {
      sendCodeToLab({ code: "z = 1", authorRole: "instructor" });
    });
    expect(await screen.findByRole("alert")).toHaveTextContent(
      messages["lab.paste.proctored"],
    );
    expect(screen.queryByRole("textbox", { name: "Kod katagi 2" })).toBeNull();
    await waitFor(() =>
      expect(events).toContainEqual({ kind: "paste", size: 5, cell: "chat" }),
    );
  });

  it("LabCommentsPanel: talaba tugmani bossa onCopyToLab chaqiriladi va status ko'rinadi", async () => {
    mockApi({
      "GET /api/labs/M01/comments": () => ({
        status: 200,
        body: {
          messages: [
            msg(8, "```python\nprint('hi')\n```", {
              scope: "lab",
              topic: "M01",
              author: {
                id: 9,
                full_name: "Ustoz",
                role: "instructor",
                photo_url: null,
              },
            }),
          ],
          next_before: null,
          is_open: true,
        },
      }),
    });

    const onCopy = vi.fn();
    const user = userEvent.setup();
    render(
      <LabCommentsPanel
        code="M01"
        url="/api/labs/M01/comments"
        socketPath="/ws/student"
        socket={() => fakeSocket()}
        onCopyToLab={onCopy}
      />,
    );

    const log = await screen.findByRole("list", {
      name: messages["labComments.log"],
    });
    const btn = within(log).getByRole("button", {
      name: messages["chat.code.copyToLab"],
    });
    await user.click(btn);
    expect(onCopy).toHaveBeenCalledWith("print('hi')", "instructor", 8);
    expect(
      within(log).getByText(messages["chat.code.sentToLab"]),
    ).toBeInTheDocument();
  });
});

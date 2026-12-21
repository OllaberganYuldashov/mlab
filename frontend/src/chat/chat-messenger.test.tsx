import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";
import ChatPanel from "./ChatPanel";
import {
  type ChatMessage,
  MAX_IMAGE_BYTES,
  extractPastedImage,
  isSafeChatImageUrl,
  messageThreadId,
  readSeenMap,
} from "./chat";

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

function fakeSocket() {
  return {
    onmessage: null as ((e: { data: string }) => void) | null,
    onclose: null as (() => void) | null,
    close: vi.fn(),
  };
}

beforeEach(() => {
  window.localStorage.clear();
  Object.defineProperty(URL, "createObjectURL", {
    value: vi.fn(() => "blob:preview-img"),
    configurable: true,
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    value: vi.fn(),
    configurable: true,
  });
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("COM-04 (#368): messenjer suhbatlari, shaxsiy xabarlar va rasmlar", () => {
  it("chapda Guruh, O'qituvchi va shaxsiy suhbatlar, o'qilmaganlar soni hamda yangi qabul qiluvchilarni tanlash", async () => {
    const sentBodies: unknown[] = [];
    mockApi({
      "GET /api/me/chat/recipients": () => ({
        status: 200,
        body: {
          recipients: [
            { id: 9, full_name: "Ustoz Olim", role: "instructor", photo_url: null },
            { id: 2, full_name: "Bobur Karimov", role: "student", photo_url: null },
            { id: 3, full_name: "Dilnoza Saidova", role: "student", photo_url: null },
          ],
        },
      }),
      "GET /api/me/chat": () => ({
        status: 200,
        body: {
          messages: [
            msg(1, "Guruh xabari"),
            msg(2, "Ustozdan shaxsiy", {
              scope: "direct",
              author: { id: 9, full_name: "Ustoz Olim", role: "instructor", photo_url: null },
              recipient_ids: [1],
            }),
          ],
          next_before: null,
          chat_enabled: true,
        },
      }),
      "POST /api/me/chat": (call) => {
        sentBodies.push(call.body);
        const body = call.body as { text: string; recipient_ids?: number[] };
        return {
          status: 201,
          body: msg(10 + sentBodies.length, body.text, {
            scope: body.recipient_ids?.length ? "direct" : "section",
            recipient_ids: body.recipient_ids ?? [],
          }),
        };
      },
    });

    const ws = fakeSocket();
    const user = userEvent.setup();
    render(
      <ChatPanel
        url="/api/me/chat"
        socketPath="/ws/student"
        recipientsUrl="/api/me/chat/recipients"
        socket={() => ws}
      />,
    );

    // Guruh suhbati ochiq va faqat guruh xabari ko'rinadi
    expect(await screen.findByText("Guruh xabari")).toBeInTheDocument();
    expect(screen.queryByText("Ustozdan shaxsiy")).not.toBeInTheDocument();

    // O'qituvchi suhbatida 1 ta o'qilmagan xabar belgisi bo'lishi kerak
    const teacherThread = screen.getByRole("button", { name: /Ustoz Olim/i });
    expect(teacherThread).toHaveTextContent("1");

    // WebSocket orqali Boburdan yangi shaxsiy xabar kelsa suhbat va unread paydo bo'ladi
    act(() => {
      ws.onmessage?.({
        data: JSON.stringify({
          type: "chat.message",
          message: msg(3, "Salom Boburdan", {
            scope: "direct",
            author: { id: 2, full_name: "Bobur Karimov", role: "student", photo_url: null },
            recipient_ids: [1],
          }),
        }),
      });
    });
    const boburThread = await screen.findByRole("button", { name: /Bobur Karimov/i });
    expect(boburThread).toHaveTextContent("1");

    // O'qituvchi suhbatiga o'tilganda xabari ko'rinadi va unread tozalanadi
    await user.click(teacherThread);
    expect(await screen.findByText("Ustozdan shaxsiy")).toBeInTheDocument();
    expect(teacherThread).not.toHaveTextContent("1");

    // O'qituvchiga javob yuborish (recipient_ids: [9])
    await user.type(screen.getByRole("textbox", { name: messages["chat.label"] }), "Rahmat ustoz");
    await user.click(screen.getByRole("button", { name: messages["chat.send"] }));
    await waitFor(() =>
      expect(sentBodies[0]).toEqual({ text: "Rahmat ustoz", recipient_ids: [9] }),
    );

    // Yangi shaxsiy suhbat: 2 qabul qiluvchini tanlash (Bobur + Dilnoza)
    await user.click(screen.getByRole("button", { name: /Yangi shaxsiy/i }));
    await user.click(screen.getByLabelText(/Bobur Karimov/i));
    await user.click(screen.getByLabelText(/Dilnoza Saidova/i));
    await user.click(screen.getByRole("button", { name: /Suhbatni ochish/i }));

    await user.type(screen.getByRole("textbox", { name: messages["chat.label"] }), "Jamoa salom");
    await user.click(screen.getByRole("button", { name: messages["chat.send"] }));
    await waitFor(() =>
      expect(sentBodies[1]).toEqual({ text: "Jamoa salom", recipient_ids: [2, 3] }),
    );
  });

  it("rasmni Ctrl+V bilan biriktiradi, FormData bilan yuboradi va lightbox'da ko'rsatadi", async () => {
    const postedForms: FormData[] = [];
    mockApi({
      "GET /api/me/chat": () => ({
        status: 200,
        body: {
          messages: [
            msg(1, "Skreenshot", { image_url: "/api/chat/images/1" }),
          ],
          next_before: null,
          chat_enabled: true,
        },
      }),
      "POST /api/me/chat": (call) => {
        if (call.body instanceof FormData) postedForms.push(call.body);
        return {
          status: 201,
          body: msg(2, "", { image_url: "/api/chat/images/2" }),
        };
      },
    });

    const user = userEvent.setup();
    render(<ChatPanel url="/api/me/chat" socketPath="/ws/student" socket={() => fakeSocket()} />);

    // Mavjud rasmni bosib lightbox ochish va Escape bilan yopish
    const imgBtn = await screen.findByRole("button", { name: /Rasmni kattalashtirish/i });
    await user.click(imgBtn);
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByRole("img")).toHaveAttribute("src", "/api/chat/images/1");
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

    // Noto'g'ri fayl turi rad etiladi
    const fileInput = screen.getByLabelText(messages["chat.attachImage"]);
    const badFile = new File(["<svg/>"], "x.svg", { type: "image/svg+xml" });
    fireEvent.change(fileInput, { target: { files: [badFile] } });
    expect(await screen.findByRole("alert")).toHaveTextContent(/PNG, JPEG/i);

    // Ctrl+V (paste) orqali rasm biriktirish, olib tashlash va qayta biriktirib yuborish
    const file = new File(["pngbytes"], "shot.png", { type: "image/png" });
    const textarea = screen.getByRole("textbox", { name: messages["chat.label"] });
    fireEvent.paste(textarea, {
      clipboardData: {
        items: [{ type: "image/png", getAsFile: () => file }],
        files: [file],
      },
    });

    expect(await screen.findByAltText(/Biriktirilgan rasm/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: messages["chat.removeImage"] }));
    expect(screen.queryByAltText(/Biriktirilgan rasm/i)).not.toBeInTheDocument();

    fireEvent.paste(textarea, {
      clipboardData: {
        items: [{ type: "image/png", getAsFile: () => file }],
        files: [file],
      },
    });
    expect(await screen.findByAltText(/Biriktirilgan rasm/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: messages["chat.send"] }));

    await waitFor(() => expect(postedForms).toHaveLength(1));
    expect(postedForms[0]?.get("image")).toBe(file);
  });

  it("o'qituvchi guruh a'zolari ro'yxatidan shaxsiy qabul qiluvchi tanlab rasm bilan xabar yuboradi", async () => {
    const postedForms: FormData[] = [];
    mockApi({
      "GET /api/sections/5/members?status=approved": () => ({
        status: 200,
        body: {
          results: [
            { id: 100, status: "approved", student: { id: 11, hemis_id: "900000000011", full_name: "Aziza Karimova" } },
          ],
        },
      }),
      "GET /api/sections/5/chat": () => ({
        status: 200,
        body: { messages: [], next_before: null, chat_enabled: true },
      }),
      "POST /api/sections/5/chat": (call) => {
        if (call.body instanceof FormData) postedForms.push(call.body);
        return {
          status: 201,
          body: msg(5, "Izoh", { scope: "direct", recipient_ids: [11], image_url: "/api/chat/images/5" }),
        };
      },
    });

    const user = userEvent.setup();
    render(
      <ChatPanel
        url="/api/sections/5/chat"
        socketPath="/ws/sections/5/chat"
        recipientsUrl="/api/sections/5/members?status=approved"
        staff
        socket={() => fakeSocket()}
      />,
    );

    await user.click(await screen.findByRole("button", { name: /Yangi shaxsiy/i }));
    await user.click(screen.getByLabelText(/Aziza Karimova/i));
    await user.click(screen.getByRole("button", { name: /Suhbatni ochish/i }));

    const file = new File(["jpg"], "pic.jpg", { type: "image/jpeg" });
    fireEvent.change(screen.getByLabelText(messages["chat.attachImage"]), {
      target: { files: [file] },
    });
    await user.type(screen.getByRole("textbox", { name: messages["chat.label"] }), "Izoh");
    await user.click(screen.getByRole("button", { name: messages["chat.send"] }));

    await waitFor(() => expect(postedForms).toHaveLength(1));
    expect(postedForms[0]?.get("recipient_ids")).toBe("[11]");
    expect(postedForms[0]?.get("text")).toBe("Izoh");
  });

  it("2 MB dan katta rasmni rad etadi, yordamchi funksiyalar chetki holatlarni to'g'ri ishlaydi", async () => {
    expect(isSafeChatImageUrl("/api/chat/images/42")).toBe(true);
    expect(isSafeChatImageUrl("https://evil.example/a.png")).toBe(false);
    expect(isSafeChatImageUrl(null)).toBe(false);

    expect(extractPastedImage(null)).toBeNull();
    const imgFile = new File(["x"], "p.png", { type: "image/png" });
    expect(
      extractPastedImage({ items: [], files: [imgFile] } as unknown as DataTransfer),
    ).toBe(imgFile);
    expect(
      extractPastedImage({ items: [], files: [new File(["t"], "a.txt", { type: "text/plain" })] } as unknown as DataTransfer),
    ).toBeNull();

    window.localStorage.setItem("bad-key", "{broken-json");
    expect(readSeenMap("bad-key")).toEqual({});
    window.localStorage.setItem("valid-key", JSON.stringify({ section: 5, bad: "x" }));
    expect(readSeenMap("valid-key")).toEqual({ section: 5 });

    expect(messageThreadId(msg(1, "d", { scope: "direct", recipient_ids: [7] }), new Set())).toBe(
      "direct:7",
    );
    expect(messageThreadId(msg(2, "d", { scope: "direct", recipient_ids: [] }), new Set())).toBe(
      "direct:1",
    );

    mockApi({
      "GET /api/me/chat": () => ({
        status: 200,
        body: { messages: [], next_before: null, chat_enabled: true },
      }),
    });
    render(<ChatPanel url="/api/me/chat" socketPath="/ws/student" socket={() => fakeSocket()} />);
    await screen.findByText(messages["chat.empty"]);

    const huge = new File([new Uint8Array(10)], "big.png", { type: "image/png" });
    Object.defineProperty(huge, "size", { value: MAX_IMAGE_BYTES + 1 });
    fireEvent.change(screen.getByLabelText(messages["chat.attachImage"]), {
      target: { files: [huge] },
    });
    expect(await screen.findByRole("alert")).toHaveTextContent(/2 MB/i);
  });

  it("ChatComposer o'zbekcha fayl tanlash label.btn va tanlangan fayl nomini ko'rsatadi (#587 D-13)", async () => {
    mockApi({
      "GET /api/me/chat": () => ({
        status: 200,
        body: { messages: [], next_before: null, chat_enabled: true },
      }),
    });
    const { container } = render(
      <ChatPanel url="/api/me/chat" socketPath="/ws/student" socket={() => fakeSocket()} />,
    );
    await screen.findByText(messages["chat.empty"]);

    const fileInput = screen.getByLabelText(messages["chat.attachImage"]) as HTMLInputElement;
    expect(fileInput.type).toBe("file");
    expect(fileInput).toHaveClass("sr-only");
    expect(fileInput.id).not.toBe("");

    const label = container.querySelector(
      `label[for="${fileInput.id}"]`,
    ) as HTMLLabelElement | null;
    expect(label).not.toBeNull();
    if (!label) throw new Error("Fayl tanlash label topilmadi");
    expect(label).toHaveClass("btn");
    expect(label.textContent).toBe(messages["chat.attachImage"]);
    expect(label.control).toBe(fileInput);

    expect(screen.getByText(messages["file.noneSelected"])).toBeInTheDocument();

    // Label bosilganda bog'langan input'ga click hodisasi boradi
    const onInputClick = vi.fn();
    fileInput.addEventListener("click", onInputClick);
    const user = userEvent.setup();
    await user.click(label);
    expect(onInputClick).toHaveBeenCalledTimes(1);

    // Fayl tanlanganda nomi ko'rinadi; olib tashlanganda boshlang'ich matnga qaytadi
    const img = new File(["pngbytes"], "grafik.png", { type: "image/png" });
    await user.upload(fileInput, img);
    expect(screen.getByText("grafik.png")).toBeInTheDocument();
    expect(screen.queryByText(messages["file.noneSelected"])).toBeNull();

    await user.click(screen.getByRole("button", { name: messages["chat.removeImage"] }));
    expect(screen.queryByText("grafik.png")).toBeNull();
    expect(screen.getByText(messages["file.noneSelected"])).toBeInTheDocument();
  });
});

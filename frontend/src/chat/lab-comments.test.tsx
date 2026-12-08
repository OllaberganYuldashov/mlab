import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";
import LabCommentsPanel from "./LabCommentsPanel";
import type { ChatMessage } from "./chat";

function comment(id: number, text: string, patch: Partial<ChatMessage> = {}): ChatMessage {
  return {
    id,
    text,
    author: { id: 1, full_name: "Aliyev Vali", role: "student", photo_url: null },
    created_at: "2026-12-08T10:00:00Z",
    deleted: false,
    scope: "lab",
    topic: "M01",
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
  Object.defineProperty(URL, "createObjectURL", {
    value: vi.fn(() => "blob:lab-preview"),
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

describe("COM-04 (#368): laboratoriya izohlari paneli", () => {
  it("ochiq bo'lsa izohlarni ko'rsatadi, yangi izoh yuboradi va WebSocket holatini yangilaydi", async () => {
    const calls = mockApi({
      "GET /api/labs/M01/comments": () => ({
        status: 200,
        body: {
          messages: [comment(1, "Birinchi savol")],
          next_before: null,
          is_open: true,
        },
      }),
      "POST /api/labs/M01/comments": (call) => ({
        status: 201,
        body: comment(2, (call.body as { text: string }).text),
      }),
    });

    const ws = fakeSocket();
    const user = userEvent.setup();
    render(
      <LabCommentsPanel
        code="M01"
        url="/api/labs/M01/comments"
        socketPath="/ws/student"
        socket={() => ws}
      />,
    );

    expect(await screen.findByText("Birinchi savol")).toBeInTheDocument();
    await user.type(screen.getByRole("textbox"), "Ikkinchi izoh");
    await user.click(screen.getByRole("button", { name: /Yuborish/i }));

    expect(await screen.findByText("Ikkinchi izoh")).toBeInTheDocument();
    expect(calls.find((c) => c.method === "POST")?.body).toEqual({ text: "Ikkinchi izoh" });

    // O'qituvchi kanalni yopsa real vaqtda forma yashiriladi
    act(() => {
      ws.onmessage?.({
        data: JSON.stringify({ type: "chat.lab_state", topic: "M01", is_open: false }),
      });
    });
    await waitFor(() => expect(screen.queryByRole("textbox")).not.toBeInTheDocument());
  });

  it("yopiq va bo'sh bo'lsa talabaga panelni ko'rsatmaydi", async () => {
    mockApi({
      "GET /api/labs/M01/comments": () => ({
        status: 200,
        body: { messages: [], next_before: null, is_open: false },
      }),
    });

    const { container } = render(
      <LabCommentsPanel
        code="M01"
        url="/api/labs/M01/comments"
        socketPath="/ws/student"
        socket={() => fakeSocket()}
      />,
    );
    await waitFor(() => expect(container).toBeEmptyDOMElement());
  });

  it("kutilmagan javob (messages yo'q) sahifani yiqitmaydi — panel yashirin qoladi", async () => {
    const calls = mockApi({
      "GET /api/labs/M01/comments": () => ({ status: 200, body: {} }),
    });

    render(
      <div>
        <p>Laboratoriya sahifasi</p>
        <LabCommentsPanel
          code="M01"
          url="/api/labs/M01/comments"
          socketPath="/ws/student"
          socket={() => fakeSocket()}
        />
      </div>,
    );
    await waitFor(() => expect(calls.length).toBeGreaterThan(0));
    await act(async () => {
      await Promise.resolve();
    });
    // Panel xatosi butun daraxtni yiqitsa, qo'shni matn ham yo'qoladi.
    expect(screen.getByText("Laboratoriya sahifasi")).toBeInTheDocument();
    expect(screen.queryByRole("region")).not.toBeInTheDocument();
  });

  it("o'qituvchi izohni o'chiradi va kanalni yopadi/ochadi", async () => {
    let isOpen = true;
    const calls = mockApi({
      "GET /api/sections/5/labs/M01/comments": () => ({
        status: 200,
        body: { messages: [comment(7, "Ortiqcha izoh")], next_before: null, is_open: isOpen },
      }),
      "DELETE /api/sections/5/labs/M01/comments/7": () => ({ status: 204 }),
      "PATCH /api/sections/5/labs/M01/comments/state": (call) => {
        isOpen = (call.body as { is_open: boolean }).is_open;
        return { status: 200, body: { topic: "M01", is_open: isOpen } };
      },
    });

    const user = userEvent.setup();
    render(
      <LabCommentsPanel
        code="M01"
        url="/api/sections/5/labs/M01/comments"
        socketPath="/ws/sections/5/chat"
        stateUrl="/api/sections/5/labs/M01/comments/state"
        staff
        socket={() => fakeSocket()}
      />,
    );

    expect(await screen.findByText("Ortiqcha izoh")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /O'chirish|xabarini o'chirish/i }));
    expect(await screen.findByText(/o'chirilgan/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Izohlarni yopish/i }));
    await waitFor(() =>
      expect(calls.find((c) => c.method === "PATCH")?.body).toEqual({ is_open: false }),
    );
  });

  it("oldingi izohlar, rasm + lightbox, WS xabari va 429/closed/moderatsiya xatolari", async () => {
    let postStatus = 201;
    let postBody: unknown = comment(10, "Rasm bilan", { image_url: "/api/chat/images/10" });
    mockApi({
      "GET /api/labs/M01/comments": () => ({
        status: 200,
        body: {
          messages: [comment(5, "Yangi izoh", { image_url: "/api/chat/images/5" })],
          next_before: 5,
          is_open: true,
        },
      }),
      "GET /api/labs/M01/comments?before=5": () => ({
        status: 200,
        body: { messages: [comment(1, "Eski izoh")], next_before: null, is_open: true },
      }),
      "POST /api/labs/M01/comments": () => ({ status: postStatus, body: postBody }),
    });

    const ws = fakeSocket();
    const user = userEvent.setup();
    render(
      <LabCommentsPanel
        code="M01"
        url="/api/labs/M01/comments"
        socketPath="/ws/student"
        socket={() => ws}
      />,
    );

    expect(await screen.findByText("Yangi izoh")).toBeInTheDocument();

    // Oldingi izohlarni yuklash
    await user.click(screen.getByRole("button", { name: messages["labComments.older"] }));
    expect(await screen.findByText("Eski izoh")).toBeInTheDocument();

    // WS orqali yangi lab izohi (M01) keladi, boshqa mavzu (M02) e'tiborsiz qoladi
    act(() => {
      ws.onmessage?.({ data: "not-json" });
      ws.onmessage?.({
        data: JSON.stringify({ type: "chat.message", message: comment(8, "M02 xabar", { topic: "M02" }) }),
      });
      ws.onmessage?.({
        data: JSON.stringify({ type: "chat.message", message: comment(9, "WS izoh", { topic: "M01" }) }),
      });
    });
    expect(await screen.findByText("WS izoh")).toBeInTheDocument();
    expect(screen.queryByText("M02 xabar")).not.toBeInTheDocument();

    // Lightbox ochish va yopish
    await user.click(screen.getByRole("button", { name: messages["chat.imageOpen"] }));
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByRole("img")).toHaveAttribute("src", "/api/chat/images/5");
    await user.click(within(dialog).getByRole("button", { name: messages["chat.lightboxClose"] }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

    // Rasm bilan izoh yuborish
    const file = new File(["png"], "c.png", { type: "image/png" });
    fireEvent.change(screen.getByLabelText(messages["chat.attachImage"]), {
      target: { files: [file] },
    });
    await user.click(screen.getByRole("button", { name: messages["chat.send"] }));
    expect(await screen.findByText("Rasm bilan")).toBeInTheDocument();

    // 429 xatosi
    postStatus = 429;
    postBody = { detail: "limit" };
    await user.type(screen.getByRole("textbox"), "tez");
    await user.click(screen.getByRole("button", { name: messages["chat.send"] }));
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["chat.tooFast"]);

    // lab_comments_closed xatosi
    postStatus = 403;
    postBody = { code: "lab_comments_closed" };
    await user.click(screen.getByRole("button", { name: messages["chat.send"] }));
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["labComments.closed"]);
  });
});

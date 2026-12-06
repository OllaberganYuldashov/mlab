import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";
import TeacherMessages, { type TeacherMessage } from "./TeacherMessages";

const URL = "GET /api/labs/M01/messages";
const FIRST: TeacherMessage = {
  id: 1,
  text: "<b>Qadam 2</b>: X ni normallashtiring",
  sender: "Ustoz",
  created_at: "2026-12-01T05:05:00Z",
};

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("MON-05: o'qituvchidan xabar (talaba)", () => {
  it("saqlangan xabarlar ochilganda ko'rinadi; HTML matn sifatida", async () => {
    mockApi({ [URL]: () => ({ status: 200, body: { messages: [FIRST] } }) });
    render(<TeacherMessages code="M01" socket={() => null} />);
    expect(
      await screen.findByRole("heading", {
        name: messages["lab.messages.title"],
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByText("<b>Qadam 2</b>: X ni normallashtiring"),
    ).toBeInTheDocument();
    expect(document.querySelector(".teacher-messages b")).toBeNull();
  });

  it("WebSocket xabari darhol qo'shiladi; boshqa mavzu va takror — e'tiborsiz", async () => {
    mockApi({ [URL]: () => ({ status: 200, body: { messages: [] } }) });
    const ws = {
      onopen: null as (() => void) | null,
      onmessage: null as ((e: { data: string }) => void) | null,
      onclose: null as (() => void) | null,
      close: vi.fn(),
    };
    const { unmount } = render(
      <TeacherMessages code="M01" socket={() => ws} />,
    );
    expect(screen.queryByRole("heading")).toBeNull();
    const send = (data: unknown) =>
      act(() => {
        ws.onmessage?.({
          data: typeof data === "string" ? data : JSON.stringify(data),
        });
      });
    send("buzuq");
    send({
      type: "monitor.message",
      topic: "M02",
      message: { ...FIRST, id: 9 },
    });
    send({ type: "monitor.message", topic: "M01", message: FIRST });
    send({ type: "monitor.message", topic: "M01", message: FIRST });
    expect(await screen.findAllByRole("listitem")).toHaveLength(1);
    unmount();
    expect(ws.close).toHaveBeenCalled();
  });

  it("NFR-12: WebSocket uzilsa eksponensial backoff bilan qayta ulanadi va unmount'da to'xtaydi", async () => {
    vi.useFakeTimers();
    try {
      mockApi({ [URL]: () => ({ status: 200, body: { messages: [] } }) });
      const sockets: {
        onopen: (() => void) | null;
        onmessage: ((e: { data: string }) => void) | null;
        onclose: (() => void) | null;
        close: ReturnType<typeof vi.fn>;
      }[] = [];
      const factory = vi.fn(() => {
        const ws = {
          onopen: null as (() => void) | null,
          onmessage: null as ((e: { data: string }) => void) | null,
          onclose: null as (() => void) | null,
          close: vi.fn(),
        };
        sockets.push(ws);
        return ws;
      });
      const { unmount } = render(
        <TeacherMessages code="M01" socket={factory} />,
      );
      expect(sockets).toHaveLength(1);

      // 1-uzilish: 1000 ms keyin qayta ulanadi
      act(() => sockets[0]?.onclose?.());
      await act(async () => {
        await vi.advanceTimersByTimeAsync(999);
      });
      expect(sockets).toHaveLength(1);
      await act(async () => {
        await vi.advanceTimersByTimeAsync(1);
      });
      expect(sockets).toHaveLength(2);

      // 2-uzilish (ochilmasdan): 2000 ms backoff
      act(() => sockets[1]?.onclose?.());
      await act(async () => {
        await vi.advanceTimersByTimeAsync(1999);
      });
      expect(sockets).toHaveLength(2);
      await act(async () => {
        await vi.advanceTimersByTimeAsync(1);
      });
      expect(sockets).toHaveLength(3);

      // onopen retry ni 1000 ms ga qaytaradi
      act(() => sockets[2]?.onopen?.());
      act(() => sockets[2]?.onclose?.());
      await act(async () => {
        await vi.advanceTimersByTimeAsync(1000);
      });
      expect(sockets).toHaveLength(4);

      // Unmount'da qayta ulanish to'xtaydi
      act(() => sockets[3]?.onclose?.());
      unmount();
      await act(async () => {
        await vi.advanceTimersByTimeAsync(60_000);
      });
      expect(sockets).toHaveLength(4);
    } finally {
      vi.useRealTimers();
    }
  });
});

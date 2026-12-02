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
      onmessage: null as ((e: { data: string }) => void) | null,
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
});

import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";
import MessageForm from "./MessageForm";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("MON-05: shaxsiy xabar formasi (o'qituvchi)", () => {
  it("yuboradi, maydonni tozalaydi; xato — xabar", async () => {
    let ok = true;
    const calls = mockApi({
      "POST /api/sections/5/monitoring/messages": () =>
        ok ? { status: 201, body: {} } : { status: 404 },
    });
    render(
      <MessageForm
        sectionId={5}
        topic="M07"
        student={{ id: 3, full_name: "Toshev Bek" }}
      />,
    );
    const user = userEvent.setup();
    const box = screen.getByRole("textbox", { name: /Toshev Bek/ });
    const send = screen.getByRole("button", {
      name: messages["monitor.message.send"],
    });
    expect(send).toBeDisabled();
    await user.type(box, "Qadam 2 ni qayta ko'ring");
    await user.click(send);
    expect(await screen.findByRole("status")).toHaveTextContent(
      messages["monitor.message.sent"],
    );
    expect(calls.find((c) => c.method === "POST")?.body).toEqual({
      student: 3,
      topic: "M07",
      text: "Qadam 2 ni qayta ko'ring",
    });
    expect(box).toHaveValue("");
    ok = false;
    await user.type(box, "yana");
    await user.click(send);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      messages["monitor.message.failed"],
    );
    expect(box).toHaveAttribute("maxLength", "500");
  });
});

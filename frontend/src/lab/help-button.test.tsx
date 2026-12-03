import { act, cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";
import HelpButton from "./HelpButton";
import { HEARTBEAT_MS } from "./activity";

const URL = "/api/labs/M01/help";
const NONE = { requested_at: null, seen_at: null };
const WAITING = { requested_at: "2026-12-01T05:05:00Z", seen_at: null };

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("MON-04: qo'l ko'tarish (talaba)", () => {
  it("so'raydi, navbat holatini ko'radi va bekor qiladi", async () => {
    const calls = mockApi({
      [`GET ${URL}`]: () => ({ status: 200, body: NONE }),
      [`POST ${URL}`]: () => ({ status: 200, body: WAITING }),
      [`DELETE ${URL}`]: () => ({ status: 200, body: NONE }),
    });
    render(<HelpButton code="M01" />);
    const user = userEvent.setup();
    const ask = await screen.findByRole("button", {
      name: messages["lab.help.ask"],
    });
    expect(ask).toHaveClass("btn-help");
    await vi.waitFor(() => expect(ask).toBeEnabled());
    await user.click(ask);
    const cancel = await screen.findByRole("button", {
      name: messages["lab.help.cancel"],
    });
    expect(cancel).toHaveClass("btn-danger");
    expect(screen.getByText(/Navbatdasiz/)).toBeInTheDocument();
    await user.click(cancel);
    expect(
      await screen.findByRole("button", { name: messages["lab.help.ask"] }),
    ).toBeInTheDocument();
    await vi.waitFor(() =>
      expect(calls.filter((c) => c.path === URL).map((c) => c.method)).toEqual([
        "GET",
        "POST",
        "DELETE",
        "GET",
      ]),
    );
    expect(calls.find((c) => c.method === "POST")?.csrf).not.toBeNull();
  });

  it("navbatda turganda holat yangilanadi: o'qituvchi ko'rganini talaba ko'radi", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    let state: object = WAITING;
    mockApi({ [`GET ${URL}`]: () => ({ status: 200, body: state }) });
    render(<HelpButton code="M01" />);
    expect(
      await screen.findByRole("button", { name: messages["lab.help.cancel"] }),
    ).toBeInTheDocument();
    state = { requested_at: null, seen_at: "2026-12-01T05:07:00Z" };
    await act(async () => {
      await vi.advanceTimersByTimeAsync(HEARTBEAT_MS);
    });
    expect(
      await screen.findByText(messages["lab.help.seen"]),
    ).toBeInTheDocument();
  });

  it("laboratoriya yopiq yoki server xatosi — tushunarli xabar", async () => {
    let code = "lab_closed";
    mockApi({
      [`GET ${URL}`]: () => ({ status: 200, body: NONE }),
      [`POST ${URL}`]: () => ({
        status: code ? 403 : 500,
        body: code ? { code } : {},
      }),
    });
    render(<HelpButton code="M01" />);
    const user = userEvent.setup();
    const ask = await screen.findByRole("button", {
      name: messages["lab.help.ask"],
    });
    await vi.waitFor(() => expect(ask).toBeEnabled());
    await user.click(ask);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      messages["lab.closed.now"],
    );
    code = "";
    await user.click(ask);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      messages["lab.help.failed"],
    );
  });
});

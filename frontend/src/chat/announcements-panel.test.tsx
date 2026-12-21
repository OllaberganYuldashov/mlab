import { act, cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";
import AnnouncementsPanel from "./AnnouncementsPanel";
import type { Announcement } from "./chat";

function ann(id: number, text: string, edited = false): Announcement {
  return {
    id,
    text,
    author: "Ustoz",
    created_at: "2026-12-01T05:00:00Z",
    updated_at: edited ? "2026-12-01T06:00:00Z" : "2026-12-01T05:00:00Z",
  };
}

function at<T>(list: readonly T[], i: number): T {
  const item = list[i];
  if (item === undefined) throw new Error(`element ${i} yo'q`);
  return item;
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

describe("COM-03: e'lonlar", () => {
  it("talaba: bo'sh bo'lsa ko'rinmaydi, WebSocket signalida qayta oladi, HTML matn", async () => {
    let list: Announcement[] = [];
    const calls = mockApi({
      "GET /api/me/announcements": () => ({
        status: 200,
        body: { announcements: list },
      }),
    });
    const ws = fakeSocket();
    const { unmount } = render(
      <AnnouncementsPanel
        url="/api/me/announcements"
        socketPath="/ws/student"
        socket={() => ws}
      />,
    );
    await act(async () => {});
    expect(
      screen.queryByRole("region", { name: messages["announcements.title"] }),
    ).toBeNull();

    list = [ann(2, "<b>Test</b> payshanba", true)];
    await act(async () => {
      ws.onmessage?.({ data: "buzuq" });
      ws.onmessage?.({ data: JSON.stringify({ type: "chat.message" }) });
      ws.onmessage?.({
        data: JSON.stringify({ type: "announcements.changed" }),
      });
    });
    const region = await screen.findByRole("region", {
      name: messages["announcements.title"],
    });
    expect(region).toHaveTextContent("<b>Test</b> payshanba");
    expect(region).toHaveTextContent(messages["announcements.edited"]);
    expect(region.querySelector("b")).toBeNull();
    expect(within(region).queryByRole("button")).toBeNull();
    expect(calls.filter((c) => c.method === "GET")).toHaveLength(2);
    unmount();
    expect(ws.close).toHaveBeenCalled();
  });

  it("ulanish bo'lmasa davriy so'rov", async () => {
    vi.useFakeTimers();
    const calls = mockApi({
      "GET /api/me/announcements": () => ({
        status: 200,
        body: { announcements: [ann(1, "a")] },
      }),
    });
    render(
      <AnnouncementsPanel
        url="/api/me/announcements"
        socketPath="/ws/student"
        socket={() => null}
      />,
    );
    await act(async () => {
      await vi.advanceTimersByTimeAsync(30_000);
    });
    expect(calls.length).toBeGreaterThanOrEqual(2);
  });

  it("o'qituvchi: e'lon beradi, tahrirlaydi, o'chiradi; xato ko'rsatiladi", async () => {
    let list = [ann(1, "Eski e'lon")];
    let fail = false;
    const url = "/api/sections/5/announcements";
    const calls = mockApi({
      [`GET ${url}`]: () => ({ status: 200, body: { announcements: list } }),
      [`POST ${url}`]: (c) => {
        if (fail) return { status: 400, body: {} };
        list = [ann(2, (c.body as { text: string }).text), ...list];
        return { status: 201, body: list[0] };
      },
      [`PATCH ${url}/1`]: (c) => {
        list = list.map((a) =>
          a.id === 1 ? ann(1, (c.body as { text: string }).text, true) : a,
        );
        return { status: 200, body: list[1] };
      },
      [`DELETE ${url}/2`]: () => {
        list = list.filter((a) => a.id !== 2);
        return { status: 204 };
      },
    });
    const user = userEvent.setup();
    render(
      <AnnouncementsPanel
        url={url}
        socketPath="/ws/sections/5/chat"
        staff
        socket={() => null}
      />,
    );
    const region = await screen.findByRole("region", {
      name: messages["announcements.title"],
    });
    await within(region).findByText("Eski e'lon");

    await user.type(
      within(region).getByRole("textbox", {
        name: messages["announcements.label"],
      }),
      "Ertaga test",
    );
    await user.click(
      within(region).getByRole("button", {
        name: messages["announcements.publish"],
      }),
    );
    expect(await within(region).findByText("Ertaga test")).toBeInTheDocument();
    expect(calls.find((c) => c.method === "POST")?.body).toEqual({
      text: "Ertaga test",
    });

    const items = within(region).getAllByRole("listitem");
    await user.click(
      within(at(items, 1)).getByRole("button", {
        name: messages["announcements.edit"],
      }),
    );
    const editBox = within(at(items, 1)).getByRole("textbox");
    expect(editBox).toHaveValue("Eski e'lon");
    await user.clear(editBox);
    await user.type(editBox, "Yangi matn");
    await user.click(
      within(at(items, 1)).getByRole("button", {
        name: messages["announcements.save"],
      }),
    );
    expect(await within(region).findByText("Yangi matn")).toBeInTheDocument();

    await user.click(
      within(at(within(region).getAllByRole("listitem"), 1)).getByRole(
        "button",
        {
          name: messages["announcements.edit"],
        },
      ),
    );
    await user.click(
      within(region).getByRole("button", {
        name: messages["announcements.cancel"],
      }),
    );

    await user.click(
      within(at(within(region).getAllByRole("listitem"), 0)).getByRole(
        "button",
        {
          name: messages["announcements.delete"],
        },
      ),
    );
    await user.click(
      within(await screen.findByRole("dialog")).getByRole("button", {
        name: messages["announcements.deleteConfirmOk"],
      }),
    );
    await vi.waitFor(() =>
      expect(within(region).queryByText("Ertaga test")).toBeNull(),
    );

    fail = true;
    await user.type(at(within(region).getAllByRole("textbox"), 0), "x");
    await user.click(
      within(region).getByRole("button", {
        name: messages["announcements.publish"],
      }),
    );
    expect(await within(region).findByRole("alert")).toHaveTextContent(
      messages["announcements.failed"],
    );
  });

  it("o'qituvchi: bo'sh ro'yxat matni", async () => {
    mockApi({
      "GET /api/sections/5/announcements": () => ({
        status: 200,
        body: { announcements: [] },
      }),
    });
    render(
      <AnnouncementsPanel
        url="/api/sections/5/announcements"
        socketPath="/ws/sections/5/chat"
        staff
        socket={() => null}
      />,
    );
    expect(
      await screen.findByText(messages["announcements.empty"]),
    ).toBeInTheDocument();
  });
});

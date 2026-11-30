import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import messages from "../i18n/uz.json";
import type { MonitorTile } from "../monitor/live";
import { mockApi } from "../test-utils";

const TEACHER = { hemis_id: "100000000001", full_name: "Ustoz", role: "instructor", direction: null, must_change_password: false };
const SECTION = { id: 5, name: "ML-21", direction: 1, capacity: 30, join_enabled: true, approved_count: 2, has_join_token: false };
const WINDOWS = [
  { topic: { code: "M01", title: "Kirish", order: 1 }, mode: "closed", proctored: false, state: { status: "closed", opens_at: null, closes_at: null } },
  { topic: { code: "M07", title: "Logistik regressiya", order: 7 }, mode: "open_now", proctored: false, state: { status: "open", opens_at: null, closes_at: null } },
];

function tile(id: number, name: string, patch: Partial<MonitorTile> = {}): MonitorTile {
  return {
    student: { id, full_name: name },
    color: "blue",
    step: "train",
    step_since: "2026-12-01T05:00:00Z",
    errors_on_step: 0,
    last_error: "",
    ai_requests: 1,
    last_seen: "2026-12-01T05:01:00Z",
    help_requested_at: null,
    level: "B",
    variant: 3,
    attempts: 2,
    submitted: false,
    ...patch,
  };
}

function api(tiles: () => MonitorTile[]) {
  return mockApi({
    "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
    "GET /api/sections/5": () => ({ status: 200, body: SECTION }),
    "GET /api/sections/5/windows": () => ({ status: 200, body: { server_time: "2026-12-01T05:10:00Z", windows: WINDOWS } }),
    "GET /api/sections/5/monitoring?topic=M07": () => ({
      status: 200,
      body: { topic: "M07", server_time: "2026-12-01T05:10:00Z", tiles: tiles() },
    }),
  });
}

beforeEach(() => {
  vi.stubGlobal("WebSocket", undefined);
  window.history.replaceState(null, "", "/sections/5/monitor");
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("jonli monitoring paneli (MON-01, MON-02)", () => {
  it("mavzu tanlanganda plitkalar: FIO, rang + matnli holat, variant, qadam, xato, urinish, AI", async () => {
    api(() => [
      tile(1, "Aliyev Vali", { color: "red", help_requested_at: "2026-12-01T05:05:00Z" }),
      tile(2, "Karimova Oygul", { color: "yellow", errors_on_step: 3, last_error: "NameError: name 'x' is not defined" }),
      tile(3, "Toshev Bek", { color: "green", submitted: true }),
      tile(4, "Ergashev Sardor", { color: "gray", step: "", variant: null, level: null, attempts: 0, ai_requests: 0 }),
    ]);
    render(<App />);
    const user = userEvent.setup();
    expect(await screen.findByRole("heading", { name: /ML-21/ })).toBeInTheDocument();
    const select = (await screen.findByRole("combobox", { name: messages["monitor.topic"] })) as HTMLSelectElement;
    await waitFor(() => expect(select.querySelector('option[value="M07"]')).not.toBeNull());
    await user.selectOptions(select, "M07");

    const list = await screen.findByRole("list", { name: messages["monitor.tiles"] });
    const items = within(list).getAllByRole("listitem");
    expect(items).toHaveLength(4);
    const vali = items[0] as HTMLElement;
    expect(vali).toHaveClass("tile-red");
    expect(vali).toHaveTextContent("Aliyev Vali");
    expect(vali).toHaveTextContent(messages["monitor.help"]);
    expect(vali).toHaveTextContent("3 · B");
    expect(vali).toHaveTextContent("train");
    const oygul = items[1] as HTMLElement;
    expect(oygul).toHaveTextContent(messages["monitor.color.yellow"]);
    expect(oygul).toHaveTextContent("NameError");
    expect(items[2]).toHaveTextContent(messages["monitor.color.green"]);
    expect(items[3]).toHaveTextContent(messages["monitor.color.gray"]);
    expect(screen.getByText(messages["monitor.polling"])).toBeInTheDocument();
    // Legenda: 5 rang ham matn bilan.
    const legend = screen.getByRole("list", { name: messages["monitor.legend"] });
    expect(within(legend).getAllByRole("listitem")).toHaveLength(5);
  });

  it("bo'sh guruh va server xatosi tushunarli", async () => {
    let fail = false;
    const calls = mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections/5": () => ({ status: 200, body: SECTION }),
      "GET /api/sections/5/windows": () => ({ status: 200, body: { server_time: "2026-12-01T05:10:00Z", windows: WINDOWS } }),
      "GET /api/sections/5/monitoring?topic=M07": () =>
        fail ? { status: 500 } : { status: 200, body: { topic: "M07", server_time: "x", tiles: [] } },
    });
    render(<App />);
    const user = userEvent.setup();
    const select = (await screen.findByRole("combobox", { name: messages["monitor.topic"] })) as HTMLSelectElement;
    await waitFor(() => expect(select.querySelector('option[value="M07"]')).not.toBeNull());
    await user.selectOptions(select, "M07");
    expect(await screen.findByText(messages["monitor.empty"])).toBeInTheDocument();
    fail = true;
    await user.selectOptions(select, "");
    await user.selectOptions(select, "M07");
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["monitor.loadFailed"]);
    expect(calls.filter((c) => c.path.includes("/monitoring")).length).toBeGreaterThanOrEqual(2);
  });

  it("begona yoki yo'q guruh — topilmadi (server 404)", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections/9": () => ({ status: 404, body: { detail: "Topilmadi." } }),
    });
    window.history.replaceState(null, "", "/sections/9/monitor");
    render(<App />);
    expect(await screen.findByRole("heading", { name: messages["section.notFound"] })).toBeInTheDocument();
  });
});

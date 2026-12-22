import {
  cleanup,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import messages from "../i18n/uz.json";
import type { MonitorTile } from "../monitor/live";
import { mockApi } from "../test-utils";

vi.mock("../lab/CodeEditor", () => ({
  default: ({
    value,
    label,
    readOnly,
  }: {
    value: string;
    label: string;
    readOnly?: boolean;
  }) => (
    <pre aria-label={label} data-readonly={String(readOnly)}>
      {value}
    </pre>
  ),
}));
const STEPS = [
  { key: "load", title: "Yuklash" },
  { key: "train", title: "O'qitish" },
];

const TEACHER = {
  hemis_id: "100000000001",
  full_name: "Ustoz",
  role: "instructor",
  direction: null,
  must_change_password: false,
};
const SECTION = {
  id: 5,
  name: "ML-21",
  direction: 1,
  capacity: 30,
  join_enabled: true,
  approved_count: 2,
  has_join_token: false,
};
const WINDOWS = [
  {
    topic: { code: "M01", title: "Kirish", order: 1 },
    mode: "closed",
    proctored: false,
    state: { status: "closed", opens_at: null, closes_at: null },
  },
  {
    topic: { code: "M07", title: "Logistik regressiya", order: 7 },
    mode: "open_now",
    proctored: false,
    state: { status: "open", opens_at: null, closes_at: null },
  },
];

function tile(
  id: number,
  name: string,
  patch: Partial<MonitorTile> = {},
): MonitorTile {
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

function api(
  tiles: () => MonitorTile[],
  extra: Parameters<typeof mockApi>[0] = {},
) {
  return mockApi({
    ...extra,
    "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
    "GET /api/sections/5": () => ({ status: 200, body: SECTION }),
    "GET /api/sections/5/windows": () => ({
      status: 200,
      body: { server_time: "2026-12-01T05:10:00Z", windows: WINDOWS },
    }),
    "GET /api/sections/5/monitoring?topic=M07": () => ({
      status: 200,
      body: {
        topic: "M07",
        server_time: "2026-12-01T05:10:00Z",
        steps: STEPS,
        tiles: tiles(),
      },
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
      tile(1, "Aliyev Vali", {
        color: "red",
        help_requested_at: "2026-12-01T05:05:00Z",
      }),
      tile(2, "Karimova Oygul", {
        color: "yellow",
        errors_on_step: 3,
        last_error: "NameError: name 'x' is not defined",
      }),
      tile(3, "Toshev Bek", { color: "green", submitted: true }),
      tile(4, "Ergashev Sardor", {
        color: "gray",
        step: "",
        variant: null,
        level: null,
        attempts: 0,
        ai_requests: 0,
      }),
    ]);
    render(<App />);
    const user = userEvent.setup();
    expect(
      await screen.findByRole("heading", { name: /ML-21/ }),
    ).toBeInTheDocument();
    const select = (await screen.findByRole("combobox", {
      name: messages["monitor.topic"],
    })) as HTMLSelectElement;
    await waitFor(() =>
      expect(select.querySelector('option[value="M07"]')).not.toBeNull(),
    );
    await user.selectOptions(select, "M07");

    const list = await screen.findByRole("list", {
      name: messages["monitor.tiles"],
    });
    const items = within(list).getAllByRole("listitem");
    expect(items).toHaveLength(4);
    const vali = items[0] as HTMLElement;
    expect(vali).toHaveClass("tile-red");
    expect(vali).toHaveTextContent("Aliyev Vali");
    expect(
      within(vali).getByRole("button", { name: "Aliyev Vali" }),
    ).toHaveAttribute("title", "Aliyev Vali");
    expect(vali).toHaveTextContent(messages["monitor.help"]);
    expect(vali).toHaveTextContent("3 · B");
    expect(within(vali).getByText("train")).toHaveAttribute("title", "train");
    const oygul = items[1] as HTMLElement;
    expect(oygul).toHaveTextContent(messages["monitor.color.yellow"]);
    expect(oygul).toHaveTextContent("NameError");
    expect(items[2]).toHaveTextContent(messages["monitor.color.green"]);
    expect(items[3]).toHaveTextContent(messages["monitor.color.gray"]);
    expect(screen.getByText(messages["monitor.polling"])).toBeInTheDocument();
    // Legenda: 5 rang ham matn bilan.
    const legend = screen.getByRole("list", {
      name: messages["monitor.legend"],
    });
    expect(within(legend).getAllByRole("listitem")).toHaveLength(5);
  });

  it("bo'sh guruh va server xatosi tushunarli", async () => {
    let fail = false;
    const calls = mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections/5": () => ({ status: 200, body: SECTION }),
      "GET /api/sections/5/windows": () => ({
        status: 200,
        body: { server_time: "2026-12-01T05:10:00Z", windows: WINDOWS },
      }),
      "GET /api/sections/5/monitoring?topic=M07": () =>
        fail
          ? { status: 500 }
          : {
              status: 200,
              body: { topic: "M07", server_time: "x", steps: [], tiles: [] },
            },
    });
    render(<App />);
    const user = userEvent.setup();
    const select = (await screen.findByRole("combobox", {
      name: messages["monitor.topic"],
    })) as HTMLSelectElement;
    await waitFor(() =>
      expect(select.querySelector('option[value="M07"]')).not.toBeNull(),
    );
    await user.selectOptions(select, "M07");
    expect(
      await screen.findByText(messages["monitor.empty"]),
    ).toBeInTheDocument();
    fail = true;
    await user.selectOptions(select, "");
    await user.selectOptions(select, "M07");
    expect(await screen.findByRole("alert")).toHaveTextContent(
      messages["monitor.loadFailed"],
    );
    expect(
      calls.filter((c) => c.path.includes("/monitoring")).length,
    ).toBeGreaterThanOrEqual(2);
  });

  it("begona yoki yo'q guruh — topilmadi (server 404)", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections/9": () => ({
        status: 404,
        body: { detail: "Topilmadi." },
      }),
    });
    window.history.replaceState(null, "", "/sections/9/monitor");
    render(<App />);
    expect(
      await screen.findByRole("heading", {
        name: messages["section.notFound"],
      }),
    ).toBeInTheDocument();
  });

  it("MON-07: qadamlar bo'yicha taqsimot — jadval (accessibility) snapshot'dan", async () => {
    const calls = api(() => [
      tile(1, "A", { step: "", color: "gray" }),
      tile(2, "B", { step: "train" }),
      tile(3, "C", { step: "train" }),
      tile(4, "D", { color: "green", submitted: true }),
    ]);
    render(<App />);
    const user = userEvent.setup();
    const select = (await screen.findByRole("combobox", {
      name: messages["monitor.topic"],
    })) as HTMLSelectElement;
    await waitFor(() =>
      expect(select.querySelector('option[value="M07"]')).not.toBeNull(),
    );
    await user.selectOptions(select, "M07");
    const table = await screen.findByRole("table", {
      name: messages["monitor.chart"],
    });
    const rows = within(table)
      .getAllByRole("row")
      .slice(1)
      .map((r) => [
        within(r).getByRole("rowheader").textContent,
        within(r).getAllByRole("cell")[0]?.textContent,
      ]);
    expect(rows).toEqual([
      [messages["monitor.notStarted"], "1"],
      ["Yuklash", "0"],
      ["O'qitish", "2"],
      [messages["monitor.color.green"], "1"],
    ]);
    expect(calls.filter((c) => c.path.includes("/monitoring"))).toHaveLength(1);
  });

  it("MON-03: plitka bosilganda talaba kodi faqat o'qish rejimida; 404 — hali ish yo'q", async () => {
    const notebook = {
      format: 1,
      cells: [
        { id: "a", type: "code", source: "import pandas as pd" },
        { id: "b", type: "markdown", source: "# Izoh" },
      ],
    };
    const calls = api(
      () => [tile(42, "Aliyev Vali"), tile(43, "Bo'sh Talaba")],
      {
        "GET /api/sections/5/labs/M07/works/42": () => ({
          status: 200,
          body: {
            version: 3,
            notebook,
            saved_at: "2026-12-01T05:09:00Z",
            policy: "on_time",
            paste_limit: 200,
            proctored: false,
          },
        }),
        "GET /api/sections/5/labs/M07/works/43": () => ({
          status: 404,
          body: { detail: "Topilmadi." },
        }),
      },
    );
    render(<App />);
    const user = userEvent.setup();
    const select = (await screen.findByRole("combobox", {
      name: messages["monitor.topic"],
    })) as HTMLSelectElement;
    await waitFor(() =>
      expect(select.querySelector('option[value="M07"]')).not.toBeNull(),
    );
    await user.selectOptions(select, "M07");
    await user.click(
      await screen.findByRole("button", { name: "Aliyev Vali" }),
    );
    const panel = await screen.findByRole("region", {
      name: messages["monitor.code.title"].replace("{name}", "Aliyev Vali"),
    });
    const code = await within(panel).findByLabelText(
      messages["monitor.code.cell"].replace("{n}", "1"),
    );
    expect(code).toHaveTextContent("import pandas as pd");
    expect(code).toHaveAttribute("data-readonly", "true");
    expect(
      within(panel).getByLabelText(
        messages["monitor.code.cell"].replace("{n}", "2"),
      ),
    ).toHaveTextContent("# Izoh");
    expect(
      within(panel).getByText(messages["monitor.code.readOnly"]),
    ).toBeInTheDocument();
    // RPT-06 (#600): koddan talaba kartasiga o'tish.
    expect(
      within(panel).getByRole("link", {
        name: messages["studentCard.openFor"].replace("{name}", "Aliyev Vali"),
      }),
    ).toHaveAttribute(
      "href",
      expect.stringMatching(/^\/sections\/5\/students\/\d+$/),
    );
    expect(
      calls.some((c) => c.path === "/api/sections/5/labs/M07/works/42"),
    ).toBe(true);

    await user.click(screen.getByRole("button", { name: "Bo'sh Talaba" }));
    expect(
      await screen.findByText(messages["monitor.code.none"]),
    ).toBeInTheDocument();
    await user.click(
      screen.getByRole("button", { name: messages["monitor.code.close"] }),
    );
    expect(screen.queryByText(messages["monitor.code.none"])).toBeNull();
  });

  it("NFR-12 (#596): hali boshlamagan talaba plitkasi /works so'rovini yubormaydi (404 shovqini yo'q)", async () => {
    const calls = api(
      () => [
        tile(50, "Boshlamagan Talaba", {
          color: "gray",
          step: "",
          step_since: null,
          last_seen: null,
          variant: null,
          level: null,
          attempts: 0,
          ai_requests: 0,
          submitted: false,
        }),
      ],
      {
        "GET /api/sections/5/labs/M07/works/50": () => ({
          status: 404,
          body: { detail: "Topilmadi." },
        }),
      },
    );
    render(<App />);
    const user = userEvent.setup();
    const select = (await screen.findByRole("combobox", {
      name: messages["monitor.topic"],
    })) as HTMLSelectElement;
    await waitFor(() =>
      expect(select.querySelector('option[value="M07"]')).not.toBeNull(),
    );
    await user.selectOptions(select, "M07");
    await user.click(
      await screen.findByRole("button", { name: "Boshlamagan Talaba" }),
    );
    expect(
      await screen.findByText(messages["monitor.code.none"]),
    ).toBeInTheDocument();
    expect(
      calls.some((c) => c.path === "/api/sections/5/labs/M07/works/50"),
    ).toBe(false);
  });

  it("NFR-12 (#596): faol plitka 404 qaytarsa qayta-qayta polling yubormaydi", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const calls = api(() => [tile(51, "Yangi Boshlagan")], {
      "GET /api/sections/5/labs/M07/works/51": () => ({
        status: 404,
        body: { detail: "Topilmadi." },
      }),
    });
    render(<App />);
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    const select = (await screen.findByRole("combobox", {
      name: messages["monitor.topic"],
    })) as HTMLSelectElement;
    await waitFor(() =>
      expect(select.querySelector('option[value="M07"]')).not.toBeNull(),
    );
    await user.selectOptions(select, "M07");
    await user.click(
      await screen.findByRole("button", { name: "Yangi Boshlagan" }),
    );
    expect(
      await screen.findByText(messages["monitor.code.none"]),
    ).toBeInTheDocument();
    expect(
      calls.filter((c) => c.path === "/api/sections/5/labs/M07/works/51"),
    ).toHaveLength(1);
    await vi.advanceTimersByTimeAsync(15_000);
    expect(
      calls.filter((c) => c.path === "/api/sections/5/labs/M07/works/51"),
    ).toHaveLength(1);
    vi.useRealTimers();
  });
});

import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import messages from "../i18n/uz.json";
import RatingPage from "../pages/RatingPage";
import { mockApi } from "../test-utils";
import LeaderboardPrivacy from "./LeaderboardPrivacy";
import { MyRankLoader } from "./MyRankCard";
import { type Leaderboard, leaderboardUrl, medal, windowLabel } from "./leaderboard";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

function row(rank: number, name: string, xp: number, is_me = false) {
  return { rank, name, xp, is_me };
}

function board(patch: Partial<Leaderboard> = {}): Leaderboard {
  const rows = [
    row(1, "Aliyev Vali", 120),
    row(2, "Bobur Karimov", 90),
    row(2, "Dilnoza Saidova", 90),
    row(4, "Aziza Karimova", 60, true),
    row(5, "Eshmat Toshev", 30),
  ];
  return {
    period: "week",
    starts_on: "2026-12-21",
    ends_on: "2026-12-27",
    count: rows.length,
    top: rows.slice(0, 3),
    rows,
    me: { rank: 4, xp: 60, gap_to_next: 30, hidden: false, next_lab: { code: "M03", title: "Chiziqli regressiya" } },
    ...patch,
  };
}

const membership = (status = "approved") => ({
  status: 200,
  body: {
    membership: {
      id: 1,
      status,
      section: "ML-21",
      section_id: 5,
      instructor: "Ustoz",
      requested_at: "2026-12-01T00:00:00Z",
      decided_at: null,
    },
  },
});

describe("GAM-04 (#609): yordamchilar", () => {
  it("medal va URL", () => {
    expect(medal(1)).toBe("🥇");
    expect(medal(2)).toBe("🥈");
    expect(medal(3)).toBe("🥉");
    expect(medal(4)).toBeNull();
    expect(leaderboardUrl(5, "month", false)).toBe("/api/sections/5/leaderboard?period=month");
    expect(leaderboardUrl(5, "week", true)).toBe("/api/sections/5/leaderboard?period=week&around=me");
    expect(windowLabel("2026-12-21", "2026-12-27")).toBe("21.12.2026 – 27.12.2026");
  });
});

describe("GAM-04 (#609): \"Sizning o'rningiz\" kartochkasi", () => {
  it("o'rin, XP, keyingi o'ringacha farq va keyingi laboratoriya", async () => {
    const calls = mockApi({
      "GET /api/sections/5/leaderboard?period=week&around=me": () => ({ status: 200, body: board() }),
    });
    render(<MyRankLoader sectionId={5} />);
    const card = await screen.findByRole("region", { name: messages["rating.myTitle"] });
    expect(within(card).getByText("4")).toBeInTheDocument();
    expect(card).toHaveTextContent("60 XP");
    expect(card).toHaveTextContent(messages["rating.gap"].replace("{xp}", "30"));
    const next = within(card).getByRole("link", { name: /Chiziqli regressiya/ });
    expect(next).toHaveAttribute("href", "/labs/M03");
    expect(within(card).getByRole("link", { name: messages["rating.open"] })).toHaveAttribute("href", "/rating");
    expect(calls).toHaveLength(1);
  });

  it("birinchi o'rin, XP yo'q va yashiringan holatlar", async () => {
    let body = board({ me: { rank: 1, xp: 200, gap_to_next: null, hidden: true, next_lab: null } });
    mockApi({ "GET /api/sections/5/leaderboard?period=week&around=me": () => ({ status: 200, body }) });
    const { unmount } = render(<MyRankLoader sectionId={5} />);
    expect(await screen.findByText(messages["rating.first"])).toBeInTheDocument();
    expect(screen.getByText(messages["rating.hiddenNote"])).toBeInTheDocument();
    unmount();
    body = board({ me: { rank: null, xp: 0, gap_to_next: null, hidden: false, next_lab: null } });
    render(<MyRankLoader sectionId={5} />);
    expect(await screen.findByText(messages["rating.noXp"])).toBeInTheDocument();
  });

  it("server xatosi — kartochka ko'rsatilmaydi", async () => {
    mockApi({ "GET /api/sections/5/leaderboard?period=week&around=me": () => ({ status: 500, body: {} }) });
    const { container } = render(<MyRankLoader sectionId={5} />);
    await waitFor(() => expect(container).toBeEmptyDOMElement());
  });
});

describe("GAM-04..06 (#609): reyting sahifasi", () => {
  it("talaba: top-3 medallar, men belgilangan, davr va ±5 filtrlari", async () => {
    const calls = mockApi({
      "GET /api/me/membership": () => membership(),
      "GET /api/sections/5/leaderboard?period=week": () => ({ status: 200, body: board() }),
      "GET /api/sections/5/leaderboard?period=month": () => ({
        status: 200,
        body: board({ period: "month", rows: [row(1, "Aliyev Vali", 400)], top: [row(1, "Aliyev Vali", 400)], count: 1 }),
      }),
      "GET /api/sections/5/leaderboard?period=month&around=me": () => ({
        status: 200,
        body: board({ period: "month", rows: [row(4, "Aziza Karimova", 60, true)] }),
      }),
    });
    const user = userEvent.setup();
    render(<RatingPage staff={false} />);
    expect(screen.getByRole("heading", { level: 1, name: messages["rating.title"] })).toBeInTheDocument();
    const podium = await screen.findByRole("list", { name: messages["rating.top"] });
    expect(within(podium).getAllByRole("listitem")).toHaveLength(3);
    expect(podium).toHaveTextContent("🥇");
    expect(podium).toHaveTextContent("Aliyev Vali");
    const table = screen.getByRole("table", { name: messages["rating.tableCaption"] });
    const meRow = within(table).getByText(/Aziza Karimova/).closest("tr") as HTMLElement;
    expect(meRow).toHaveClass("rating-me");
    expect(meRow).toHaveTextContent(messages["rating.you"]);
    // teng XP — bir xil o'rin
    expect(within(table).getAllByText("🥈 2")).toHaveLength(2);
    expect(screen.getByRole("region", { name: messages["rating.myTitle"] })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: messages["rating.period.month"] }));
    expect(screen.getByRole("button", { name: messages["rating.period.month"] })).toHaveAttribute("aria-pressed", "true");
    await waitFor(() => expect(within(screen.getByRole("table")).queryByText(/Bobur/)).not.toBeInTheDocument());

    await user.click(screen.getByRole("checkbox", { name: messages["rating.around"] }));
    await waitFor(() =>
      expect(calls.some((c) => c.path === "/api/sections/5/leaderboard?period=month&around=me")).toBe(true),
    );
    // ±5 rejimida top-3 alohida ko'rsatiladi, jadvalda — faqat atrofdagilar
    await waitFor(() => expect(within(screen.getByRole("table")).queryByText(/Aliyev/)).not.toBeInTheDocument());
  });

  it("bo'sh davr va a'zo bo'lmagan talaba", async () => {
    mockApi({
      "GET /api/me/membership": () => membership("pending"),
    });
    const { unmount } = render(<RatingPage staff={false} />);
    expect(await screen.findByText(messages["rating.noSection"])).toBeInTheDocument();
    unmount();
    mockApi({
      "GET /api/me/membership": () => membership(),
      "GET /api/sections/5/leaderboard?period=week": () => ({
        status: 200,
        body: board({ rows: [], top: [], count: 0, me: { rank: null, xp: 0, gap_to_next: null, hidden: false, next_lab: null } }),
      }),
    });
    render(<RatingPage staff={false} />);
    expect(await screen.findByText(messages["rating.empty"])).toBeInTheDocument();
  });

  it("o'qituvchi: guruh filtri, \"Sizning o'rningiz\" va ±5 yo'q; xato xabari", async () => {
    const calls = mockApi({
      "GET /api/sections": () => ({
        status: 200,
        body: { results: [{ id: 5, name: "ML-21" }, { id: 7, name: "ML-22" }], next: null, previous: null },
      }),
      "GET /api/sections/5/leaderboard?period=week": () => ({ status: 200, body: board({ me: null, rows: board().rows.map((r) => ({ ...r, is_me: false })) }) }),
      "GET /api/sections/7/leaderboard?period=week": () => ({ status: 500, body: {} }),
    });
    render(<RatingPage staff />);
    const select = await screen.findByRole("combobox", { name: messages["rating.section"] });
    expect(await screen.findByRole("table")).toBeInTheDocument();
    expect(screen.queryByRole("region", { name: messages["rating.myTitle"] })).not.toBeInTheDocument();
    expect(screen.queryByRole("checkbox", { name: messages["rating.around"] })).not.toBeInTheDocument();
    fireEvent.change(select, { target: { value: "7" } });
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["rating.failed"]);
    expect(calls.some((c) => c.path === "/api/sections/7/leaderboard?period=week")).toBe(true);
  });

  it("o'qituvchida guruh yo'q", async () => {
    mockApi({ "GET /api/sections": () => ({ status: 200, body: { results: [], next: null, previous: null } }) });
    render(<RatingPage staff />);
    expect(await screen.findByText(messages["rating.noSections"])).toBeInTheDocument();
  });
});

describe("GAM-07 (#609): reytingdan yashirinish", () => {
  it("switch holatni o'qiydi va PATCH yuboradi; xato bo'lsa qaytaradi", async () => {
    let fail = false;
    const calls = mockApi({
      "GET /api/me/gamification": () => ({ status: 200, body: { hide_from_leaderboard: false } }),
      "PATCH /api/me/gamification": (call) =>
        fail ? { status: 500, body: {} } : { status: 200, body: call.body },
    });
    const user = userEvent.setup();
    render(<LeaderboardPrivacy />);
    const sw = await screen.findByRole("switch", { name: messages["rating.hideLabel"] });
    await waitFor(() => expect(sw).not.toBeDisabled());
    expect(sw).not.toBeChecked();
    await user.click(sw);
    await waitFor(() => expect(sw).toBeChecked());
    expect(calls).toContainEqual(
      expect.objectContaining({ method: "PATCH", path: "/api/me/gamification", body: { hide_from_leaderboard: true } }),
    );
    expect(screen.getByRole("status")).toHaveTextContent(messages["rating.hideOn"]);
    fail = true;
    await user.click(sw);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["rating.hideFailed"]);
    expect(sw).toBeChecked();
  });
});

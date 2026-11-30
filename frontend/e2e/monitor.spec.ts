import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/**
 * MON-01, MON-02, MON-06 (I4-04): o'qituvchi guruh sahifasidan jonli panelni ochadi; 30 plitka bir ekranga
 * sig'adi (1366×768 va 1920×1080); WebSocket xabari plitkani darhol yangilaydi.
 */
const COLORS = ["gray", "blue", "yellow", "red", "green"] as const;

function tile(id: number, color: (typeof COLORS)[number]) {
  return {
    student: { id, full_name: `Talabayev Talaba ${id}` },
    color,
    step: "train",
    step_since: null,
    errors_on_step: 0,
    last_error: color === "yellow" ? "ValueError: shapes (3,) and (4,) not aligned" : "",
    ai_requests: 1,
    last_seen: null,
    help_requested_at: null,
    level: "B",
    variant: id,
    attempts: 1,
    submitted: color === "green",
  };
}

const TILES = Array.from({ length: 30 }, (_, i) => tile(i + 1, COLORS[i % 5] ?? "blue"));

test.beforeEach(async ({ page }) => {
  const values = { ai_enabled: true, ai_max_mode: "explain", practice_after_close: false, late_hours: 0, chat_enabled: true };
  const windows = [
    { topic: { code: "M07", title: "Logistik regressiya", order: 7 }, mode: "open_now", proctored: false, state: { status: "open", opens_at: null, closes_at: null } },
  ];
  await page.context().addCookies([{ name: "csrftoken", value: "e2e", url: "http://localhost:4173" }]);
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    const key = `${req.method()} ${url.pathname}`;
    if (key === "GET /api/auth/me") return json(200, { hemis_id: "1", full_name: "Ustoz", role: "instructor", direction: null, must_change_password: false });
    if (key === "GET /api/sections") return json(200, { results: [] });
    if (key === "GET /api/sections/5") return json(200, { id: 5, name: "ML-21", direction: 1, capacity: 30, join_enabled: true, approved_count: 30, has_join_token: false });
    if (key === "GET /api/sections/5/members") return json(200, { results: [] });
    if (key === "GET /api/sections/5/settings") return json(200, { course_defaults: values, overrides: {}, effective: values });
    if (key === "GET /api/sections/5/deadlines") return json(200, { deadlines: [] });
    if (key === "GET /api/sections/5/windows") return json(200, { server_time: new Date().toISOString(), windows });
    if (key === "GET /api/sections/5/monitoring" && url.searchParams.get("topic") === "M07")
      return json(200, { topic: "M07", server_time: new Date().toISOString(), steps: [{ key: "train", title: "O'qitish" }], tiles: TILES });
    if (key === "GET /api/sections/5/labs/M07/works/1")
      return json(200, {
        version: 2,
        notebook: { format: 1, cells: [{ id: "a", type: "code", source: "model.fit(X, y)" }] },
        saved_at: new Date().toISOString(),
        policy: "on_time",
        paste_limit: 200,
        proctored: false,
      });
    return json(404, {});
  });
});

for (const viewport of [
  { width: 1366, height: 768 },
  { width: 1920, height: 1080 },
]) {
  test(`MON-01: 30 plitka ${viewport.width}×${viewport.height} ga sig'adi, holat matn bilan`, async ({ page }) => {
    await page.setViewportSize(viewport);
    await page.goto("/sections/5");
    await page.getByRole("link", { name: messages["monitor.open"] }).click();
    await expect(page).toHaveURL(/\/sections\/5\/monitor$/);
    await page.getByRole("combobox", { name: messages["monitor.topic"] }).selectOption("M07");
    const tiles = page.getByRole("list", { name: messages["monitor.tiles"] }).getByRole("listitem");
    await expect(tiles).toHaveCount(30);
    await expect(tiles.nth(3)).toContainText(messages["monitor.color.red"]);
    const last = await tiles.nth(29).boundingBox();
    expect(last).not.toBeNull();
    expect((last?.y ?? 0) + (last?.height ?? 0)).toBeLessThanOrEqual(viewport.height);
    expect(await page.evaluate("document.documentElement.scrollWidth")).toBeLessThanOrEqual(viewport.width);
  });
}

test("MON-06: WebSocket xabari plitkani darhol yangilaydi", async ({ page }) => {
  const sockets: { send: (data: string) => void }[] = [];
  await page.routeWebSocket(/\/ws\/sections\/5\/monitoring$/, (ws) => {
    sockets.push(ws);
  });
  await page.goto("/sections/5/monitor");
  await page.getByRole("combobox", { name: messages["monitor.topic"] }).selectOption("M07");
  await expect(page.getByText(messages["monitor.live"])).toBeVisible();
  const first = page.getByRole("list", { name: messages["monitor.tiles"] }).getByRole("listitem").first();
  await expect(first).toContainText(messages["monitor.color.gray"]);
  await expect.poll(() => sockets.length).toBeGreaterThan(0);
  sockets[0]?.send(JSON.stringify({ type: "monitor.tile", topic: "M07", tile: { ...tile(1, "red"), help_requested_at: new Date().toISOString() } }));
  await expect(first).toContainText(messages["monitor.help"]);
});

test("MON-03, MON-07: talaba kodi faqat o'qish rejimida va qadamlar taqsimoti", async ({ page }) => {
  await page.goto("/sections/5/monitor");
  await page.getByRole("combobox", { name: messages["monitor.topic"] }).selectOption("M07");
  const chart = page.getByRole("table", { name: messages["monitor.chart"] });
  await expect(chart.getByRole("row", { name: /O'qitish/ })).toContainText("24");
  await expect(chart.getByRole("row", { name: new RegExp(messages["monitor.color.green"]) })).toContainText("6");

  await page.getByRole("button", { name: "Talabayev Talaba 1", exact: true }).click();
  const panel = page.getByRole("region", { name: messages["monitor.code.title"].replace("{name}", "Talabayev Talaba 1") });
  const editor = panel.getByLabel(messages["monitor.code.cell"].replace("{n}", "1"));
  await expect(editor).toContainText("model.fit(X, y)");
  await expect(editor).toHaveAttribute("contenteditable", "false");
  await panel.getByRole("button", { name: messages["monitor.code.close"] }).click();
  await expect(panel).toHaveCount(0);
});

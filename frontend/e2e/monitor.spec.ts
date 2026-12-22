import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/**
 * MON-01..07, MON-09 (#581, Variant B): o'qituvchi guruh sahifasidan jonli panelni ochadi;
 * ochiq oynali mavzu avtomatik tanlanadi; 30 talaba 3 ustuvor guruhda (Diqqat talab -> Faol -> Qolganlar),
 * filtr chiplari, "Faqat onlayn", WebSocket jonli yangilanish (`monitor.tile` va `presence.changed`)
 * hamda ro'yxatni siljitmaydigan doimiy o'ng kod drawer'i (master-detail).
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
    hints_used: 0,
    last_seen: null,
    help_requested_at: null,
    level: "B",
    variant: id,
    attempts: 1,
    submitted: color === "green",
  };
}

const TILES = Array.from({ length: 30 }, (_, i) => tile(i + 1, COLORS[i % 5] ?? "blue"));

const PRESENCE = TILES.map((t, i) => ({
  student: { id: t.student.id, hemis_id: `3000000000${String(t.student.id).padStart(2, "0")}`, full_name: t.student.full_name },
  online: i % 2 === 0,
  last_seen: i % 2 === 0 ? new Date().toISOString() : null,
  activity: i % 2 === 0 ? { kind: "lab", topic: "M07", step: "2", path: "/labs/M07" } : null,
}));

test.beforeEach(async ({ page }) => {
  const values = { ai_enabled: true, ai_max_mode: "explain", practice_after_close: false, late_hours: 0, chat_enabled: true };
  const windows = [
    { topic: { code: "M01", title: "Kirish", order: 1 }, mode: "closed", proctored: false, state: { status: "closed", opens_at: null, closes_at: null } },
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
    if (key === "GET /api/sections/5/presence") return json(200, { online_window_seconds: 60, students: PRESENCE });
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
  test(`MON-01, MON-09: 30 talaba ${viewport.width}×${viewport.height} da 3 guruhda, ustuvor tartibda va gorizontal scrollsiz`, async ({ page }) => {
    await page.setViewportSize(viewport);
    await page.goto("/sections/5");
    await page.getByRole("link", { name: messages["monitor.open"] }).click();
    await expect(page).toHaveURL(/\/sections\/5\/monitor$/);
    // Ochiq oyna (M07) avtomatik tanlanadi.
    await expect(page.getByRole("combobox", { name: messages["monitor.topic"] })).toHaveValue("M07");

    const tiles = page.getByRole("list", { name: messages["monitor.tiles"] }).getByRole("listitem");
    await expect(tiles).toHaveCount(30);
    // Ustuvorlik: dastlabki plitkalar qizil (yordam kerak), oxirgilari yashil (topshirdi).
    await expect(tiles.first()).toContainText(messages["monitor.color.red"]);
    await expect(tiles.last()).toContainText(messages["monitor.color.green"]);

    await expect(page.getByRole("heading", { name: messages["monitor.group.attention"] })).toBeVisible();
    await expect(page.getByRole("heading", { name: messages["monitor.group.active"] })).toBeVisible();
    await expect(page.getByRole("heading", { name: messages["monitor.group.rest"] })).toBeVisible();
    expect(await page.evaluate("document.documentElement.scrollWidth")).toBeLessThanOrEqual(viewport.width);
  });
}

test("MON-06, MON-09: WebSocket monitor.tile va presence.changed darhol yangilaydi", async ({ page }) => {
  const sockets: { send: (data: string) => void }[] = [];
  await page.routeWebSocket(/\/ws\/sections\/5\/monitoring$/, (ws) => {
    sockets.push(ws);
  });
  await page.goto("/sections/5/monitor");
  await expect(page.getByText(messages["monitor.live"])).toBeVisible();
  const list = page.getByRole("list", { name: messages["monitor.tiles"] });
  await expect.poll(() => sockets.length).toBeGreaterThan(0);

  // Talaba 1 yordam so'raganda eng yuqoriga (Diqqat talab) ko'tariladi.
  sockets[0]?.send(
    JSON.stringify({
      type: "monitor.tile",
      topic: "M07",
      tile: { ...tile(1, "red"), help_requested_at: new Date().toISOString() },
    }),
  );
  const first = list.getByRole("listitem").first();
  await expect(first).toContainText("Talabayev Talaba 1");
  await expect(first).toContainText(messages["monitor.help"]);

  // presence.changed faoliyat matnini jonli yangilaydi.
  sockets[0]?.send(
    JSON.stringify({
      type: "presence.changed",
      presence: {
        student: { id: 1, hemis_id: "300000000001", full_name: "Talabayev Talaba 1" },
        online: true,
        last_seen: new Date().toISOString(),
        activity: { kind: "lecture", topic: "M07", step: "3", path: "/topics/M07" },
      },
    }),
  );
  await expect(first).toContainText("Ma'ruza M07 · 3-qadam");
});

test("MON-03, MON-07, MON-09: filtr chiplari, Faqat onlayn, doimiy drawer siljimaydi va qadamlar taqsimoti", async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 768 });
  await page.goto("/sections/5/monitor");
  const list = page.getByRole("list", { name: messages["monitor.tiles"] });
  const tiles = list.getByRole("listitem");
  await expect(tiles).toHaveCount(30);

  // Qadamlar taqsimoti jadvali.
  const chart = page.getByRole("table", { name: messages["monitor.chart"] });
  await expect(chart.getByRole("row", { name: /O'qitish/ })).toContainText("24");
  await expect(chart.getByRole("row", { name: new RegExp(messages["monitor.color.green"]) })).toContainText("6");

  // Legend chip filtri va "Faqat onlayn" toggle.
  await page.getByRole("button", { name: new RegExp(messages["monitor.color.yellow"]) }).click();
  await expect(tiles).toHaveCount(6);
  await page.getByRole("button", { name: new RegExp(messages["monitor.filter.onlineOnly"]) }).click();
  await expect(tiles).toHaveCount(3);
  await page.getByRole("button", { name: new RegExp(messages["monitor.filter.all"]) }).click();
  await page.getByRole("button", { name: new RegExp(messages["monitor.filter.onlineOnly"]) }).click();
  await expect(tiles).toHaveCount(30);

  // Doimiy o'ng drawer: talabani ochish ro'yxat kengligi va joyini o'zgartirmaydi (master-detail).
  const listBefore = await list.boundingBox();
  await page.getByRole("button", { name: "Talabayev Talaba 1", exact: true }).click();
  const panel = page.getByRole("region", { name: messages["monitor.code.title"].replace("{name}", "Talabayev Talaba 1") });
  const editor = panel.getByLabel(messages["monitor.code.cell"].replace("{n}", "1"));
  await expect(editor).toContainText("model.fit(X, y)");
  await expect(editor).toHaveAttribute("contenteditable", "false");
  const listAfter = await list.boundingBox();
  expect(listBefore && listAfter).toBeTruthy();
  expect(Math.abs((listAfter?.x ?? 0) - (listBefore?.x ?? 0))).toBeLessThanOrEqual(1);
  expect(Math.abs((listAfter?.width ?? 0) - (listBefore?.width ?? 0))).toBeLessThanOrEqual(1);

  await panel.getByRole("button", { name: messages["monitor.code.close"] }).click();
  await expect(panel).toHaveCount(0);
  await expect(page.getByText(messages["monitor.drawer.emptyBody"])).toBeVisible();
});

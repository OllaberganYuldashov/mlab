import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** GAM-04..07 (#609): bosh sahifadagi "Sizning o'rningiz" va reyting sahifasi (top-3, davr, ±5). */
const rows = [
  { rank: 1, name: "Aliyev Vali", xp: 120, is_me: false },
  { rank: 2, name: "Bobur Karimov", xp: 90, is_me: false },
  { rank: 3, name: "Dilnoza Saidova", xp: 80, is_me: false },
  { rank: 4, name: "Aziza Karimova", xp: 60, is_me: true },
  { rank: 5, name: "Eshmat Toshev", xp: 30, is_me: false },
];

test("GAM-04 (#609): talaba o'rnini ko'radi, reyting sahifasida davr va ±5 filtrini almashtiradi", async ({
  page,
  context,
}) => {
  await context.addCookies([
    { name: "csrftoken", value: "e2e", url: "http://localhost:4173" },
  ]);
  await page.routeWebSocket("**/ws/**", (ws) => ws.close());
  const asked: string[] = [];

  await page.route("**/api/**", async (route) => {
    const url = new URL(route.request().url());
    const path = url.pathname;
    const json = (status: number, body: unknown) =>
      route.fulfill({
        status,
        contentType: "application/json",
        body: JSON.stringify(body),
      });
    if (path === "/api/auth/csrf") return route.fulfill({ status: 204 });
    if (path === "/api/me/activity") return route.fulfill({ status: 204 });
    if (path === "/api/auth/me")
      return json(200, {
        hemis_id: "900000000011",
        full_name: "Aziza Karimova",
        role: "student",
        direction: 1,
        must_change_password: false,
        photo_url: null,
      });
    if (path === "/api/me/membership")
      return json(200, {
        membership: {
          id: 1,
          status: "approved",
          section: "ML-21",
          section_id: 5,
          instructor: "Ustoz Demo",
          requested_at: "2026-12-01T00:00:00Z",
          decided_at: null,
        },
      });
    if (path === "/api/me/next-window")
      return json(200, {
        server_time: new Date().toISOString(),
        open: [],
        next: null,
      });
    if (path === "/api/me/announcements")
      return json(200, { announcements: [] });
    if (path === "/api/me/chat")
      return json(200, { messages: [], next_before: null, chat_enabled: true });
    if (path === "/api/sections/5/leaderboard") {
      asked.push(url.search);
      const period = url.searchParams.get("period") ?? "week";
      const around = url.searchParams.get("around") === "me";
      const shown = around
        ? rows.slice(1)
        : period === "month"
          ? rows.slice(0, 4)
          : rows;
      return json(200, {
        period,
        starts_on: "2026-12-21",
        ends_on: "2026-12-27",
        count: period === "month" ? 4 : 5,
        top: rows.slice(0, 3),
        rows: shown,
        me: {
          rank: 4,
          xp: 60,
          gap_to_next: 20,
          hidden: false,
          next_lab: { code: "M03", title: "Chiziqli regressiya" },
        },
      });
    }
    return json(404, {});
  });

  await page.goto("/");
  const card = page.getByRole("region", { name: messages["rating.myTitle"] });
  await expect(card).toContainText("60 XP");
  await expect(card).toContainText(
    messages["rating.gap"].replace("{xp}", "20"),
  );
  await expect(
    card.getByRole("link", { name: /Chiziqli regressiya/ }),
  ).toHaveAttribute("href", "/labs/M03");
  await card.getByRole("link", { name: messages["rating.open"] }).click();

  await expect(page).toHaveURL(/\/rating$/);
  await expect(
    page.getByRole("heading", { level: 1, name: messages["rating.title"] }),
  ).toBeVisible();
  const podium = page.getByRole("list", { name: messages["rating.top"] });
  await expect(podium.getByRole("listitem")).toHaveCount(3);
  await expect(podium).toContainText("🥇");
  const table = page.getByRole("table", {
    name: messages["rating.tableCaption"],
  });
  await expect(table.locator("tr.rating-me")).toContainText("Aziza Karimova");

  await page
    .getByRole("button", { name: messages["rating.period.month"], exact: true })
    .click();
  await expect(
    page.getByRole("button", {
      name: messages["rating.period.month"],
      exact: true,
    }),
  ).toHaveAttribute("aria-pressed", "true");
  await expect(table.getByText("Eshmat Toshev")).toHaveCount(0);

  await page.getByRole("checkbox", { name: messages["rating.around"] }).check();
  await expect(table.getByText("Aliyev Vali")).toHaveCount(0);
  expect(asked).toContain("?period=month&around=me");
});

/** UI-12 (#356; MON-01, SEC, NFR-12): o'qituvchi bosh sahifasi — guruhlar xulosasi (yorug' va qorong'i rejim). */
import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

test("UI-12 (#356): o'qituvchi bosh sahifasida guruh xulosasi va jonli panel (yorug' va qorong'i)", async ({
  page,
}) => {
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    const key = `${req.method()} ${url.pathname}`;
    if (key === "GET /api/auth/me")
      return json(200, {
        hemis_id: "100000000001",
        full_name: "Ustoz Karimov",
        role: "instructor",
        direction: null,
        must_change_password: false,
      });
    if (key === "GET /api/sections")
      return json(200, {
        results: [
          {
            id: 5,
            name: "ML-21",
            direction: 1,
            capacity: 30,
            join_enabled: true,
            approved_count: 20,
            pending_count: 4,
            open_windows_count: 2,
            help_queue_count: 1,
            has_join_token: true,
          },
        ],
      });
    if (key === "GET /api/sections/5")
      return json(200, {
        id: 5,
        name: "ML-21",
        direction: 1,
        capacity: 30,
        join_enabled: true,
        approved_count: 20,
        has_join_token: true,
      });
    if (key === "GET /api/sections/5/windows")
      return json(200, { server_time: "2026-12-01T05:00:00Z", windows: [] });
    return json(404, {});
  });

  await page.goto("/");
  const section = page.getByRole("region", { name: messages["teacherHome.title"] });
  await expect(section.getByRole("heading", { name: "ML-21" })).toBeVisible();
  await expect(section).toContainText("20 / 30 talaba");
  await expect(section).toContainText(messages["teacherHome.pending"]);
  await expect(section).toContainText(messages["teacherHome.openWindows"]);
  await expect(section).toContainText(messages["teacherHome.helpQueue"]);

  // Qorong'i rejimda gorizontal siljish yo'q.
  await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(1);

  // "Jonli panel" tugmasi monitor sahifasiga olib o'tadi.
  await section.getByRole("link", { name: messages["monitor.open"] }).click();
  await expect(page).toHaveURL(/\/sections\/5\/monitor$/);
});

test("NFR-12 (#420): admin bosh sahifadan guruhlar, guruh ichki sahifasi va jonli panelga 404 siz o'tadi", async ({
  page,
}) => {
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    const key = `${req.method()} ${url.pathname}`;
    if (key === "GET /api/auth/me")
      return json(200, {
        hemis_id: "200000000001",
        full_name: "Admin Alimova",
        role: "admin",
        direction: null,
        must_change_password: false,
      });
    const section = {
      id: 5,
      name: "ML-21",
      direction: 1,
      capacity: 30,
      join_enabled: true,
      approved_count: 20,
      pending_count: 1,
      open_windows_count: 1,
      help_queue_count: 0,
      has_join_token: true,
    };
    if (key === "GET /api/sections") return json(200, { results: [section] });
    if (key === "GET /api/sections/5") return json(200, section);
    if (key === "GET /api/sections/5/members") return json(200, { results: [] });
    if (key === "GET /api/sections/5/windows")
      return json(200, { server_time: "2026-12-01T05:00:00Z", windows: [] });
    return json(404, {});
  });

  await page.goto("/");
  const panel = page.getByRole("region", { name: messages["teacherHome.title"] });
  await panel.getByRole("link", { name: messages["teacherHome.manageAll"] }).click();
  await expect(page).toHaveURL(/\/sections$/);
  await expect(page.getByRole("heading", { name: messages["sections.title"] })).toBeVisible();
  await expect(page.getByRole("heading", { name: messages["sections.create.title"] })).toBeHidden();

  await page.getByRole("link", { name: messages["sections.open"] }).click();
  await expect(page).toHaveURL(/\/sections\/5$/);
  await expect(page.getByRole("heading", { name: "ML-21" })).toBeVisible();

  await page.getByRole("link", { name: messages["monitor.open"] }).click();
  await expect(page).toHaveURL(/\/sections\/5\/monitor$/);
  await expect(page.getByRole("heading", { name: messages["notFound.title"] })).toBeHidden();
});

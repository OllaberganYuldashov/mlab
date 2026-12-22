import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/**
 * SEC-01, SEC-02, SEC-04: o'qituvchi guruh yaratadi → havola va QR → so'rovni tasdiqlaydi.
 * Holatli soxta API (frontend CI job'ida backend yo'q); backend oqimi `backend/tests/sections` da.
 */
test("SEC-01/02/04: guruh yaratish, havola va QR, so'rovni tasdiqlash", async ({ page }) => {
  const sections: Record<string, unknown>[] = [];
  let pending = [
    { id: 11, status: "pending", student: { id: 1, hemis_id: "111111111111", full_name: "Ali Valiyev" } },
  ];
  let approved: typeof pending = [];

  await page.context().addCookies([{ name: "csrftoken", value: "e2e", url: "http://localhost:4173" }]);
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    const key = `${req.method()} ${url.pathname}`;
    if (key === "GET /api/auth/me")
      return json(200, { hemis_id: "100000000001", full_name: "Ustoz", role: "instructor", direction: null, must_change_password: false });
    if (key === "GET /api/directions") return json(200, [{ id: 1, name: "Dasturiy injiniring" }]);
    if (key === "GET /api/sections") return json(200, { results: sections });
    if (key === "POST /api/sections") {
      const body = req.postDataJSON();
      const created = { id: 5, name: body.name, direction: body.direction, capacity: body.capacity, join_enabled: true, approved_count: 0, has_join_token: false };
      sections.unshift(created);
      return json(201, created);
    }
    if (key === "GET /api/sections/5") return json(200, { ...sections[0], approved_count: approved.length });
    if (key === "POST /api/sections/5/join-token") {
      sections[0] = { ...sections[0], has_join_token: true };
      return json(201, { token: "t", join_path: "/join/e2eTokenAbc1234567890" });
    }
    if (key === "GET /api/sections/5/members")
      return json(200, { results: url.searchParams.get("status") === "approved" ? approved : pending });
    if (key === "POST /api/sections/5/members/decide") {
      const ids: number[] = req.postDataJSON().ids;
      approved = pending.filter((m) => ids.includes(m.id)).map((m) => ({ ...m, status: "approved" }));
      pending = pending.filter((m) => !ids.includes(m.id));
      return json(200, { approved: ids, rejected: [], skipped: [] });
    }
    return json(404, {});
  });

  await page.goto("/sections");
  await expect(page.getByText(messages["sections.empty"])).toBeVisible();
  await page.getByLabel(messages["sections.field.name"]).fill("ML-21");
  await page.getByLabel(messages["field.direction"]).selectOption({ label: "Dasturiy injiniring" });
  await page.getByRole("button", { name: messages["sections.create.submit"] }).click();
  await page.getByRole("link", { name: messages["sections.open"] }).click();
  await expect(page).toHaveURL(/\/sections\/5$/);

  await page.getByRole("button", { name: messages["section.link.rotate"] }).click();
  await expect(page.getByTestId("join-url")).toHaveText("http://localhost:4173/join/e2eTokenAbc1234567890");
  await expect(page.getByRole("img", { name: messages["section.link.qrAlt"] })).toBeVisible();

  await page.getByRole("checkbox", { name: "Ali Valiyev" }).check();
  await page.getByRole("button", { name: messages["section.requests.approve"] }).click();
  await expect(page.getByText("Tasdiqlandi: 1, rad etildi: 0.")).toBeVisible();
  await expect(page.getByText(messages["section.requests.empty"])).toBeVisible();
  await expect(page.getByRole("cell", { name: "Ali Valiyev" })).toBeVisible();
});

test("UI-11 (#355): guruh tablari URL/ortga, o'zbekcha sana/vaqt, chiqarish tasdig'i (yorug' va qorong'i)", async ({ page }) => {
  const section = { id: 5, name: "ML-21", direction: 1, capacity: 30, join_enabled: true, approved_count: 1, has_join_token: false };
  let approved = [
    { id: 13, status: "approved", student: { id: 3, hemis_id: "333333333333", full_name: "Hasan Husanov" } },
  ];
  const values = { ai_enabled: true, ai_max_mode: "explain", practice_after_close: false, late_hours: 0, chat_enabled: true };
  const windows = [
    { topic: { code: "M01", title: "Kirish", order: 1 }, mode: "closed", proctored: false, state: { status: "closed", opens_at: null, closes_at: null } },
  ];
  let scheduledBody: Record<string, unknown> | null = null;

  await page.context().addCookies([{ name: "csrftoken", value: "e2e", url: "http://localhost:4173" }]);
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    const key = `${req.method()} ${url.pathname}`;
    if (key === "GET /api/auth/me")
      return json(200, { hemis_id: "100000000001", full_name: "Ustoz", role: "instructor", direction: null, must_change_password: false });
    if (key === "GET /api/sections") return json(200, { results: [section] });
    if (key === "GET /api/sections/5") return json(200, { ...section, approved_count: approved.length });
    if (key === "GET /api/sections/5/members")
      return json(200, { results: url.searchParams.get("status") === "approved" ? approved : [] });
    if (key === "POST /api/sections/5/members/13/remove") {
      approved = [];
      return route.fulfill({ status: 204, body: "" });
    }
    if (key === "GET /api/sections/5/settings")
      return json(200, { course_defaults: values, overrides: {}, effective: values });
    if (key === "GET /api/sections/5/windows")
      return json(200, { server_time: "2026-12-01T05:00:00Z", windows });
    if (key === "PUT /api/sections/5/windows/M01") {
      scheduledBody = req.postDataJSON();
      return json(200, windows[0]);
    }
    if (key === "GET /api/sections/5/deadlines") return json(200, { deadlines: [] });
    return json(404, {});
  });

  await page.goto("/sections/5");
  await expect(page.getByRole("tab", { name: messages["section.tab.members"] })).toHaveAttribute("aria-selected", "true");

  // Chiqarish — tasdiqlash oynasi: avval bekor qilish, keyin tasdiqlash.
  await page.getByRole("button", { name: messages["section.members.remove"] }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toContainText("Hasan Husanov");
  await dialog.getByRole("button", { name: messages["announcements.cancel"] }).click();
  await expect(dialog).toHaveCount(0);
  await expect(page.getByRole("cell", { name: "Hasan Husanov" })).toBeVisible();

  await page.getByRole("button", { name: messages["section.members.remove"] }).click();
  await page.getByRole("button", { name: messages["section.members.removeConfirmOk"] }).click();
  await expect(page.getByText(messages["section.members.empty"])).toBeVisible();

  // Tablar URL ni yangilaydi va brauzer ortga tugmasi ishlaydi.
  await page.getByRole("tab", { name: messages["section.tab.settings"] }).click();
  await expect(page).toHaveURL(/\/sections\/5\/settings$/);
  await expect(page.getByRole("heading", { name: messages["section.settings"] })).toBeVisible();

  await page.getByRole("tab", { name: messages["section.tab.windows"] }).click();
  await expect(page).toHaveURL(/\/sections\/5\/windows$/);

  // Sozlash dialogi orqali Asia/Tashkent vaqtida jadvalga qo'yish (datetime-local -> ISO UTC).
  await page.getByRole("row", { name: /M01 Kirish/ }).getByRole("button", { name: messages["windows.configure"] }).click();
  const winDialog = page.getByRole("dialog");
  await winDialog.getByRole("radio", { name: messages["windows.schedule"] }).check();
  await winDialog.getByLabel(messages["windows.dialog.opensAtLabel"]).fill("2026-12-25T14:30");
  await winDialog.getByLabel(messages["windows.dialog.closesAtLabel"]).fill("2026-12-25T16:00");
  await winDialog.getByRole("button", { name: messages["windows.dialog.save"] }).click();
  await expect.poll(() => scheduledBody).toMatchObject({
    mode: "scheduled",
    opens_at: "2026-12-25T09:30:00.000Z",
    closes_at: "2026-12-25T11:00:00.000Z",
    proctored: false,
  });

  await page.goBack();
  await expect(page).toHaveURL(/\/sections\/5\/settings$/);
  await expect(page.getByRole("heading", { name: messages["section.settings"] })).toBeVisible();

  // Qorong'i rejimda tablar va sahifa to'g'ri ko'rinadi (gorizontal siljish yo'q).
  await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(1);
});

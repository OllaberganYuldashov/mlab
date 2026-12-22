import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** ACC-03/04/09 (#605): haftalik jadval, Sozlash dialogi bilan nazorat rejimida hozir ochish va jadvalga qo'yish. */
test("ACC-04: haftalik jadval va Sozlash dialogi (hozir ochish + nazorat + jadval)", async ({ page }) => {
  const rows = [1, 2].map((n) => ({
    topic: { code: `M0${n}`, title: `Mavzu ${n}`, order: n },
    mode: "closed",
    proctored: false,
    state: { status: "closed", opens_at: null as string | null, closes_at: null as string | null },
  }));
  let openNowBody: Record<string, unknown> | null = null;
  let scheduledBody: Record<string, unknown> | null = null;
  const values = { ai_enabled: true, ai_max_mode: "explain", practice_after_close: false, late_hours: 0, chat_enabled: true };
  await page.context().addCookies([{ name: "csrftoken", value: "e2e", url: "http://localhost:4173" }]);
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    const key = `${req.method()} ${url.pathname}`;
    if (key === "GET /api/auth/me") return json(200, { hemis_id: "1", full_name: "Ustoz", role: "instructor", direction: null, must_change_password: false });
    if (key === "GET /api/sections") return json(200, { results: [] });
    if (key === "GET /api/sections/5") return json(200, { id: 5, name: "ML-21", direction: 1, capacity: 30, join_enabled: true, approved_count: 0, has_join_token: false });
    if (key === "GET /api/sections/5/members") return json(200, { results: [] });
    if (key === "GET /api/sections/5/settings") return json(200, { course_defaults: values, overrides: {}, effective: values });
    if (key === "GET /api/sections/5/deadlines") return json(200, { deadlines: [] });
    if (key === "GET /api/sections/5/windows") return json(200, { server_time: new Date().toISOString(), windows: rows });
    if (key === "POST /api/sections/5/windows/plan") {
      const body = req.postDataJSON();
      const plan = rows.map((r, i) => ({ topic: r.topic.code, opens_at: `2026-12-${String(1 + 7 * i).padStart(2, "0")}T05:00:00Z`, closes_at: `2026-12-${String(1 + 7 * i).padStart(2, "0")}T06:20:00Z` }));
      if (!body.preview) plan.forEach((p, i) => Object.assign(rows[i] ?? {}, { mode: "scheduled", state: { status: "upcoming", opens_at: p.opens_at, closes_at: p.closes_at } }));
      return json(200, { plan, saved: !body.preview });
    }
    if (key === "POST /api/sections/5/windows/M01/open-now") {
      openNowBody = req.postDataJSON();
      Object.assign(rows[0] ?? {}, {
        mode: "open_now",
        proctored: Boolean(openNowBody?.proctored),
        state: { status: "open", opens_at: new Date().toISOString(), closes_at: null },
      });
      return json(200, rows[0]);
    }
    if (key === "PUT /api/sections/5/windows/M02") {
      scheduledBody = req.postDataJSON();
      Object.assign(rows[1] ?? {}, {
        mode: "scheduled",
        proctored: Boolean(scheduledBody?.proctored),
        state: {
          status: "upcoming",
          opens_at: scheduledBody?.opens_at ?? null,
          closes_at: scheduledBody?.closes_at ?? null,
        },
      });
      return json(200, rows[1]);
    }
    return json(404, {});
  });

  await page.goto("/sections/5/windows");
  await page.getByLabel(messages["plan.start"]).fill("01.12.2026");
  await page.getByRole("button", { name: messages["plan.preview"] }).click();
  await expect(page.getByText(/M02: /)).toBeVisible();
  await page.getByRole("button", { name: messages["plan.apply"] }).click();
  await expect(page.getByText(messages["plan.saved"])).toBeVisible();
  await expect(page.getByRole("row", { name: /M02 Mavzu 2/ })).toContainText("Ochiladi:");

  // M01: Sozlash dialogi orqali nazorat rejimida hozir ochish
  const m01Row = page.getByRole("row", { name: /M01 Mavzu 1/ });
  await m01Row.getByRole("button", { name: messages["windows.configure"] }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("radio", { name: messages["windows.openNow"] }).check();
  await expect(dialog.getByLabel(messages["windows.dialog.minutesLabel"])).toHaveValue("90");
  await dialog.getByLabel(messages["windows.proctored"]).check();
  await dialog.getByRole("button", { name: messages["windows.dialog.save"] }).click();
  await expect(dialog).toHaveCount(0);
  expect(openNowBody).toEqual({ minutes: 90, proctored: true });
  await expect(m01Row).toContainText(messages["windows.open"]);
  await expect(m01Row).toContainText(messages["windows.proctoredBadge"]);

  // M02: Sozlash dialogi orqali Asia/Tashkent vaqtida jadvalga qo'yish
  const m02Row = page.getByRole("row", { name: /M02 Mavzu 2/ });
  await m02Row.getByRole("button", { name: messages["windows.configure"] }).click();
  const schedDialog = page.getByRole("dialog");
  await schedDialog.getByRole("radio", { name: messages["windows.schedule"] }).check();
  await schedDialog.getByLabel(messages["windows.dialog.opensAtLabel"]).fill("2026-12-25T14:30");
  await schedDialog.getByLabel(messages["windows.dialog.closesAtLabel"]).fill("2026-12-25T16:00");
  await schedDialog.getByLabel(messages["windows.proctored"]).check();
  await schedDialog.getByRole("button", { name: messages["windows.dialog.save"] }).click();
  await expect(schedDialog).toHaveCount(0);
  expect(scheduledBody).toEqual({
    mode: "scheduled",
    opens_at: "2026-12-25T09:30:00.000Z",
    closes_at: "2026-12-25T11:00:00.000Z",
    proctored: true,
  });
  await expect(m02Row).toContainText(messages["windows.scheduled"]);
  await expect(m02Row).toContainText(messages["windows.proctoredBadge"]);
});

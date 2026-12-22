import { expect, test, type WebSocketRoute } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** #594 (ACC-06, LAB-05): oyna yopilib qayta ochilsa — sahifani yangilamasdan avtosaqlash davom etadi. */
test("ACC-06: yopish → yozish → ochish → 10 s ichida PUT 200", async ({ page, context }) => {
  test.setTimeout(180_000);
  let server = { version: 0, notebook: null as unknown };
  let closed = false;
  const saved: number[] = [];
  const sockets: WebSocketRoute[] = [];
  await context.addCookies([{ name: "csrftoken", value: "e2e", url: "http://localhost:4173" }]);
  await page.routeWebSocket("**/ws/**", (route) => route.close());
  // Keyin qo'shilgan marshrut ustun: /ws/student — soxta server (hodisani test yuboradi).
  await page.routeWebSocket("**/ws/student", (route) => {
    sockets.push(route);
  });
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const key = `${req.method()} ${new URL(req.url()).pathname}`;
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    const policy = closed ? "closed" : "on_time";
    if (key === "GET /api/auth/me")
      return json(200, { hemis_id: "123456789012", full_name: "Sinov Talaba", role: "student", direction: 1, must_change_password: false });
    if (key === "GET /api/course/topics")
      return json(200, { course: { slug: "ml", title: "ML" }, topics: [{ code: "M01", title: "ML", order: 1, steps: 1, questions: 0, lab: { status: "open", opens_at: null, closes_at: null } }] });
    if (key === "GET /api/labs/M01/work")
      return json(200, { ...server, saved_at: null, policy, paste_limit: 0, proctored: false });
    if (key === "PUT /api/labs/M01/work") {
      if (closed) return json(403, { code: "lab_closed", detail: "Laboratoriya yopiq — saqlab bo'lmaydi." });
      const body = req.postDataJSON();
      server = { version: server.version + 1, notebook: body.notebook };
      saved.push(Date.now());
      return json(200, { version: server.version, saved_at: new Date().toISOString() });
    }
    return json(404, {});
  });

  await page.goto("/labs/M01");
  const cell = page.getByRole("textbox", { name: "Kod katagi 1" });
  await cell.locator(".cm-line").last().click();
  await page.keyboard.type("x = 1");
  await page.keyboard.press("Shift+Enter");
  await expect(page.getByText(/Saqlandi:/)).toBeVisible();

  closed = true;
  await cell.locator(".cm-line").last().click();
  await page.keyboard.press("End");
  await page.keyboard.type("  # yopiq paytda");
  await page.keyboard.press("Shift+Enter");
  await expect(page.getByText(messages["save.closed"])).toBeVisible();
  expect(JSON.stringify(server.notebook)).not.toContain("yopiq paytda");

  closed = false;
  const reopened = Date.now();
  await expect.poll(() => sockets.length).toBeGreaterThan(0);
  sockets[0].send(JSON.stringify({ type: "window.changed", topic: "M01", mode: "open" }));
  await expect.poll(() => JSON.stringify(server.notebook), { timeout: 10_000 }).toContain("yopiq paytda");
  expect((saved.at(-1) ?? Infinity) - reopened).toBeLessThan(10_000);
  await expect(page.getByText(/Saqlandi:/)).toBeVisible();
});

import { expect, test } from "@playwright/test";

/**
 * MON-02, MON-06 (I4-02): laboratoriya ochilganda heartbeat va joriy qadam serverga ketadi; katak xatosi —
 * faqat traceback'ning oxirgi qatori (kod yuborilmaydi — AGR-03).
 */
test("MON-06: faollik — heartbeat, qadam va xato matni", async ({ page }) => {
  test.setTimeout(180_000);
  const activity: Record<string, unknown>[] = [];
  await page
    .context()
    .addCookies([
      { name: "csrftoken", value: "e2e", url: "http://localhost:4173" },
    ]);
  await page.route("**/ws/**", (route) => route.abort());
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const key = `${req.method()} ${new URL(req.url()).pathname}`;
    const json = (status: number, body: unknown) =>
      route.fulfill({
        status,
        contentType: "application/json",
        body: JSON.stringify(body),
      });
    if (key === "GET /api/auth/me")
      return json(200, {
        hemis_id: "123456789012",
        full_name: "Sinov Talaba",
        role: "student",
        direction: 1,
        must_change_password: false,
      });
    if (key === "GET /api/course/topics")
      return json(200, {
        course: { slug: "ml", title: "ML" },
        topics: [
          {
            code: "M01",
            title: "ML",
            order: 1,
            steps: 1,
            questions: 0,
            lab: { status: "open", opens_at: null, closes_at: null },
          },
        ],
      });
    if (key === "GET /api/labs/M01/work")
      return json(200, {
        version: 0,
        notebook: null,
        saved_at: null,
        policy: "on_time",
        paste_limit: 200,
        proctored: false,
      });
    if (key === "PUT /api/labs/M01/work")
      return json(200, {
        version: 1,
        saved_at: new Date().toISOString(),
        policy: "on_time",
      });
    if (key === "GET /api/labs/M01/assignment")
      return json(200, {
        code: "A01",
        title: "Bo'lish",
        level: "basic",
        statement: "Sonni bo'ling.",
        params: {},
        steps: [
          { key: "load", title: "Yuklash", points: 50, visible_test: null },
          { key: "fit", title: "O'qitish", points: 50, visible_test: null },
        ],
      });
    if (key === "POST /api/labs/M01/activity") {
      activity.push(req.postDataJSON() as Record<string, unknown>);
      return route.fulfill({ status: 204 });
    }
    return json(404, {});
  });
  await page.goto("/labs/M01");
  await expect(
    page.getByRole("heading", { name: "A01. Bo'lish" }),
  ).toBeVisible();
  await expect.poll(() => activity).toEqual([{}, { step: "load" }]);

  await page
    .getByRole("textbox", { name: "Kod katagi 1" })
    .locator(".cm-line")
    .last()
    .click();
  await page.keyboard.type("secret_value = 42\n1 / 0");
  await page.keyboard.press("Shift+Enter");
  await expect
    .poll(() => activity.slice(2), { timeout: 120_000 })
    .toEqual([{ error: "ZeroDivisionError: division by zero" }]);
  expect(JSON.stringify(activity)).not.toContain("secret_value");
});

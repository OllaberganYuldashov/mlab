import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** LAB-03 / LAB-05 (#417): bir laboratoriyadan ikkinchisiga o'tganda kod aralashmaydi; logout'da mlab:* qoralamalar tozalanadi. */

const STUDENT = {
  hemis_id: "123456789012",
  full_name: "Abdullayev Sardorbek",
  role: "student",
  direction: 1,
  must_change_password: false,
};

test("LAB-03 (#417): M01 dan M02 ga o'tishda M01 kodi M02 ustiga yozilmaydi va logout localStorage ni tozalaydi", async ({
  page,
}) => {
  await page.context().addCookies([
    { name: "csrftoken", value: "e2e", url: "http://localhost:4173" },
  ]);

  const m02Puts: unknown[] = [];
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    const key = `${req.method()} ${url.pathname}`;
    if (key === "GET /api/auth/me") return json(200, STUDENT);
    if (key === "POST /api/auth/logout") return json(204, {});
    if (key === "GET /api/course/topics")
      return json(200, {
        course: { slug: "ml", title: "ML" },
        topics: [
          { code: "M01", title: "Birinchi", order: 1, steps: 1, questions: 0, lab: { status: "open", opens_at: null, closes_at: null } },
          { code: "M02", title: "Ikkinchi", order: 2, steps: 1, questions: 0, lab: { status: "open", opens_at: null, closes_at: null } },
        ],
      });
    if (key === "GET /api/labs/M01/work")
      return json(200, {
        version: 1,
        notebook: { format: 1, cells: [{ id: "c1", type: "code", source: "# M01_ORIGINAL" }] },
        saved_at: "2026-12-05T05:00:00Z",
        policy: "on_time",
        paste_limit: 200,
        proctored: false,
      });
    if (key === "GET /api/labs/M02/work")
      return json(200, {
        version: 2,
        notebook: { format: 1, cells: [{ id: "c2", type: "code", source: "# M02_ORIGINAL" }] },
        saved_at: "2026-12-05T05:00:00Z",
        policy: "on_time",
        paste_limit: 200,
        proctored: false,
      });
    if (key === "PUT /api/labs/M01/work")
      return json(200, { version: 2, saved_at: "2026-12-05T06:00:00Z", policy: "on_time" });
    if (key === "PUT /api/labs/M02/work") {
      m02Puts.push(req.postDataJSON());
      return json(200, { version: 3, saved_at: "2026-12-05T06:00:00Z", policy: "on_time" });
    }
    if (key.startsWith("GET /api/labs/") && key.endsWith("/help"))
      return json(200, { requested_at: null, seen_at: null });
    if (key.startsWith("GET /api/labs/") && key.endsWith("/messages"))
      return json(200, { messages: [] });
    if (key.startsWith("GET /api/labs/") && key.endsWith("/tutor/status"))
      return json(200, { mode: "guide", remaining: 10, limit: 30, reason: null });
    if (key === "GET /api/me/announcements") return json(200, { announcements: [] });
    if (key === "GET /api/me/labs/progress")
      return json(200, { total: 0, completed: 0, submitted: 0, percent: 0, items: [] });
    if (key.startsWith("POST /api/labs/") && key.endsWith("/activity")) return json(204, {});
    return json(404, {});
  });

  await page.addInitScript(() => {
    window.localStorage.setItem(
      "mlab:lab:M01",
      JSON.stringify({
        base: 1,
        notebook: { format: 1, cells: [{ id: "c1", type: "code", source: "# M01_LOCAL_DRAFT" }] },
      }),
    );
    window.localStorage.setItem("mlab:quiz:queue:99", '{"1":0}');
    window.localStorage.setItem("mlab:announcements:seen", "7");
  });

  await page.goto("/labs/M01");
  await expect(page.getByRole("heading", { name: /M01\. Birinchi/ })).toBeVisible();
  await expect(page.locator(".cm-content")).toContainText("# M01_LOCAL_DRAFT");

  // Ma'ruzalar sahifasi orqali M02 laboratoriyasiga o'tish (SPA navigatsiya)
  await page.getByRole("navigation", { name: messages["nav.breadcrumbs"] }).getByRole("link", { name: messages["nav.topics"] }).click();
  await expect(page).toHaveURL(/\/topics$/);
  await page.locator('a[href="/labs/M02"]').first().click();
  await expect(page).toHaveURL(/\/labs\/M02$/);
  await expect(page.getByRole("heading", { name: /M02\. Ikkinchi/ })).toBeVisible();
  await expect(page.locator(".cm-content")).toContainText("# M02_ORIGINAL");

  expect(m02Puts).toEqual([]);
  const m02Draft = await page.evaluate(() => window.localStorage.getItem("mlab:lab:M02"));
  expect(m02Draft).toBeNull();

  // Logout barcha mlab:* qoralama/holat kalitlarini tozalaydi
  await page.getByRole("button", { name: messages["header.userMenu"] }).click();
  await page.getByRole("menuitem", { name: messages["nav.logout"] }).click();
  await expect(page).toHaveURL(/\/login$/);
  const leftover = await page.evaluate(() =>
    Object.keys(window.localStorage).filter((k) => k.startsWith("mlab:")),
  );
  expect(leftover).toEqual([]);
});

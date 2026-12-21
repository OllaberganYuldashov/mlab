import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** UI-07 (#347; NFR-12): barcha ichki sahifalarda breadcrumbs, ma'ruza yakuni va 404 dan 1 bosishda qaytish. */

const STUDENT = {
  hemis_id: "123456789012",
  full_name: "Abdullayev Sardorbek",
  role: "student",
  direction: 1,
  must_change_password: false,
};

const TEACHER = {
  hemis_id: "100000000001",
  full_name: "Ustoz Karimov",
  role: "instructor",
  direction: null,
  must_change_password: false,
};

const ADMIN = {
  hemis_id: "100000000000",
  full_name: "Super Admin",
  role: "super_admin",
  direction: null,
  must_change_password: false,
};

async function mockAll(page: import("@playwright/test").Page, me: typeof STUDENT | typeof TEACHER | typeof ADMIN) {
  await page.context().addCookies([
    { name: "csrftoken", value: "e2e", url: "http://localhost:4173" },
  ]);
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    const key = `${req.method()} ${url.pathname}`;
    if (key === "GET /api/auth/me") return json(200, me);
    if (key === "GET /api/me/membership") return json(200, { membership: null });
    if (key === "GET /api/me/next-window") return json(200, { server_time: "2026-12-05T06:00:00Z", open: [], next: null });
    if (key === "GET /api/me/announcements") return json(200, { announcements: [] });
    if (key === "GET /api/me/labs/progress") return json(200, { total: 0, completed: 0, submitted: 0, percent: 0, items: [] });
    if (key === "GET /api/course/topics")
      return json(200, {
        course: { slug: "ml", title: "Machine Learning" },
        topics: [
          {
            code: "M04",
            title: "Regressiya",
            order: 4,
            steps: 2,
            questions: 3,
            lab: { status: "open", opens_at: null, closes_at: null },
          },
        ],
      });
    if (key === "GET /api/course/topics/M04/lecture")
      return json(200, {
        topic: { code: "M04", title: "Regressiya" },
        title: "Regressiya",
        prev: "M03",
        next: "M05",
        steps: [
          { order: 1, title: "1-qadam", body: "Kirish.", question: null },
          { order: 2, title: "2-qadam", body: "Xulosa.", question: null },
        ],
      });
    if (key === "GET /api/course/topics/M04/quiz")
      return json(200, {
        settings: { questions: 3, minutes: 10, attempts: 2 },
        available_questions: 3,
        used_attempts: 0,
        active_attempt: null,
        attempts: [],
      });
    if (key === "GET /api/labs/M04/work")
      return json(200, {
        version: 1,
        notebook: { format: 1, cells: [{ id: "c1", type: "code", source: "x = 1" }] },
        saved_at: "2026-12-05T06:00:00Z",
        policy: "on_time",
        paste_limit: 200,
        proctored: false,
      });
    if (key === "GET /api/labs/M04/assignment") return json(404, {});
    if (key === "GET /api/labs/M04/help") return json(200, { requested_at: null, seen_at: null });
    if (key === "GET /api/labs/M04/messages") return json(200, { messages: [] });
    if (key === "POST /api/labs/M04/activity") return json(204, {});
    if (key === "GET /api/datasets") return json(200, []);
    if (key === "GET /api/sections")
      return json(200, {
        results: [
          {
            id: 5,
            name: "ML-21",
            direction: 1,
            capacity: 30,
            join_enabled: true,
            approved_count: 5,
            has_join_token: false,
          },
        ],
      });
    if (key === "GET /api/directions") return json(200, [{ id: 1, name: "AI" }]);
    if (key === "GET /api/sections/5")
      return json(200, {
        id: 5,
        name: "ML-21",
        direction: 1,
        capacity: 30,
        join_enabled: true,
        approved_count: 5,
        has_join_token: false,
      });
    if (key === "GET /api/sections/5/members") return json(200, { results: [] });
    if (key === "GET /api/sections/5/requests") return json(200, { results: [] });
    if (key === "GET /api/sections/5/windows") return json(200, { server_time: "2026-12-05T06:00:00Z", windows: [] });
    if (key === "GET /api/admin/system-status")
      return json(200, {
        checked_at: "2026-12-05T06:00:00Z",
        services: { db: "ok", redis: "ok" },
        queue: { status: "ok", queued: 0, running: 0, oldest_queued_seconds: null },
        sandbox: { status: "ok", backend: "fake" },
        ai: { status: "ok", provider: "fake", used_today: 0, limit_today: 1000, student_limit: 30, students_at_limit: 0 },
        disk: { status: "ok", total_bytes: 100e9, free_bytes: 50e9, free_percent: 50 },
      });
    return json(200, {});
  });
}

for (const theme of ["light", "dark"] as const) {
  test(`UI-07 (${theme}): har asosiy sahifadan bosh sahifaga 1-2 bosishda qaytish`, async ({ page }) => {
    await page.addInitScript((mode) => {
      window.localStorage.setItem("mlab-theme", mode);
    }, theme);

    await mockAll(page, STUDENT);

    // 1. Ma'ruza -> oxirgi qadam -> Laboratoriya / Mavzu testi -> Bosh sahifa
    await page.goto("/topics/M04");
    const crumbs = page.getByRole("navigation", { name: messages["nav.breadcrumbs"] });
    await expect(crumbs).toBeVisible();
    await page.getByRole("button", { name: messages["lecture.next"] }).click();
    await expect(page.getByRole("link", { name: messages["lecture.goLab"] })).toBeVisible();
    await expect(page.getByRole("link", { name: messages["topics.quiz"] })).toBeVisible();
    await page.getByRole("link", { name: messages["lecture.goLab"] }).click();

    // 2. Laboratoriya: Bosh sahifa > Ma'ruzalar > M04 > Laboratoriya -> 1 bosishda Bosh sahifa
    await expect(page).toHaveURL(/\/labs\/M04$/);
    await expect(crumbs).toContainText(messages["nav.lab"]);
    await crumbs.getByRole("link", { name: messages["nav.home"] }).click();
    await expect(page).toHaveURL(/\/$/);

    // 3. Mavzu testi va Datasetlar -> 1 bosishda Bosh sahifa
    for (const path of ["/topics/M04/quiz", "/datasets", "/topics"]) {
      await page.goto(path);
      await expect(crumbs).toBeVisible();
      await crumbs.getByRole("link", { name: messages["nav.home"] }).click();
      await expect(page).toHaveURL(/\/$/);
    }

    // 4. 404 sahifasi -> 1 bosishda Ma'ruzalar (#588)
    await page.goto("/yoq-sahifa");
    await expect(page.getByRole("heading", { name: messages["notFound.title"] })).toBeVisible();
    await page.getByRole("link", { name: messages["notFound.backToTopics"] }).click();
    await expect(page).toHaveURL(/\/topics$/);

    // 5. O'qituvchi sahifalari (/sections, /sections/5, /sections/5/monitor)
    await page.unroute("**/api/**");
    await mockAll(page, TEACHER);
    for (const path of ["/sections", "/sections/5", "/sections/5/monitor"]) {
      await page.goto(path);
      await expect(crumbs).toBeVisible();
      await crumbs.getByRole("link", { name: messages["nav.home"] }).click();
      await expect(page).toHaveURL(/\/$/);
    }

    // 6. Super admin (/system-status)
    await page.unroute("**/api/**");
    await mockAll(page, ADMIN);
    await page.goto("/system-status");
    await expect(crumbs).toBeVisible();
    await crumbs.getByRole("link", { name: messages["nav.home"] }).click();
    await expect(page).toHaveURL(/\/$/);
  });
}

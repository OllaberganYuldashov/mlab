import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** RPT-06 (#600): o'qituvchi guruh a'zolaridan talaba kartasiga o'tadi va lentani davom ettiradi. */
test("RPT-06: a'zolar → talaba kartasi → 'Ko'proq yuklash'", async ({ page }) => {
  const section = { id: 5, name: "ML-1", course: "ml", course_title: "ML", instructor: null, join_token: "t", approved_count: 1 };
  const feedItem = (id: number, label: string) => ({
    at: "2026-12-01T05:00:00Z",
    source: "page",
    id,
    kind: "lecture",
    label,
    topic: "M01",
    detail: {},
  });
  await page.context().addCookies([{ name: "csrftoken", value: "e2e", url: "http://localhost:4173" }]);
  await page.route("**/ws/**", (route) => route.abort());
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    const key = `${req.method()} ${url.pathname}`;
    if (key === "GET /api/auth/me")
      return json(200, { hemis_id: "100000000001", full_name: "Ustoz", role: "instructor", direction: null, must_change_password: false });
    if (key === "GET /api/sections") return json(200, { results: [section] });
    if (key === "GET /api/sections/5") return json(200, section);
    if (key === "GET /api/sections/5/members")
      return json(200, {
        results:
          url.searchParams.get("status") === "approved"
            ? [{ id: 13, status: "approved", student: { id: 42, hemis_id: "300000000042", full_name: "Test Talaba" } }]
            : [],
      });
    if (key === "GET /api/sections/5/students/42/card")
      return json(200, {
        student: {
          id: 42,
          full_name: "Test Talaba",
          hemis_id: "300000000042",
          direction: null,
          photo_url: null,
          email: "",
          phone: "",
          date_joined: "2026-09-01T04:00:00Z",
          last_login: null,
        },
        memberships: [{ section: "ML-1", status: "approved", requested_at: "2026-09-01T04:00:00Z", decided_at: null }],
        score: {
          total: "10.00",
          recommended: "10.00",
          max: 100,
          components: [{ key: "practical", weight: 45, percent: "22.22", points: "10.00", available: true }],
          confirmed: null,
        },
        xp: { total: 0, today: 0, daily_cap: 100, remaining_today: 100, level: 1, title: "Intern", level_xp: 0, next_level_xp: 100, badges: [] },
        topics: [],
        submissions: { total: 0, items: [] },
        quizzes: { total: 0, items: [] },
        sessions: { total: 0, items: [] },
        tutor: { total: 0, items: [] },
      });
    if (key === "GET /api/sections/5/students/42/feed")
      return url.searchParams.get("cursor") === "c2"
        ? json(200, { next: null, results: [feedItem(2, "Topshirish A01 (M01)")] })
        : json(200, {
            next: `${url.origin}/api/sections/5/students/42/feed?cursor=c2&limit=50`,
            results: [feedItem(1, "Ma'ruza M01, 3-qadam")],
          });
    return json(404, {});
  });

  await page.goto("/sections/5/members");
  await page.getByRole("link", { name: "Test Talaba" }).click();
  await expect(page).toHaveURL(/\/sections\/5\/students\/42$/);
  await expect(page.getByRole("heading", { level: 1, name: "Test Talaba" })).toBeVisible();
  await expect(page.getByText("300000000042")).toBeVisible();
  const feed = page.getByRole("region", { name: messages["studentCard.feed"] });
  await expect(feed.getByText("Ma'ruza M01, 3-qadam")).toBeVisible();
  await feed.getByRole("button", { name: messages["studentCard.more"] }).click();
  await expect(feed.getByText("Topshirish A01 (M01)")).toBeVisible();
  await expect(feed.getByRole("button", { name: messages["studentCard.more"] })).toHaveCount(0);
});

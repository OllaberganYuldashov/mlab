/** #582 (MON-10): o'qituvchi "Jonli (N)" chipi va ro'yxati; talaba lab sahifasida ulanish indikatori va presence. */
import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

test("MON-10: Jonli (N) chipi — klaviatura bilan ro'yxat", async ({ page }) => {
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
        hemis_id: "100000000001",
        full_name: "Ustoz Karimov",
        role: "instructor",
        direction: null,
        must_change_password: false,
      });
    if (key === "GET /api/me/live-count")
      return json(200, {
        count: 1,
        students: [
          {
            student: {
              id: 1,
              hemis_id: "100000000002",
              full_name: "Sinov Talaba",
            },
            online: true,
            last_seen: new Date().toISOString(),
            activity: {
              kind: "lab",
              topic: "M01",
              step: "",
              path: "/labs/M01",
            },
            section: { id: 5, name: "ML-21" },
          },
        ],
      });
    if (key === "GET /api/sections") return json(200, { results: [] });
    return json(404, {});
  });
  await page.goto("/");
  const chip = page.getByRole("button", {
    name: messages["live.chip"].replace("{n}", "1"),
  });
  await chip.focus();
  await page.keyboard.press("Enter");
  const list = page.getByRole("region", { name: messages["live.title"] });
  await expect(list.getByText("Sinov Talaba")).toBeVisible();
  await expect(list).toContainText("ML-21");
  await page.keyboard.press("Escape");
  await expect(list).toBeHidden();
  await expect(chip).toBeFocused();
});

test("MON-10: talaba lab sahifasi — indikator va presence konteksti", async ({
  page,
  context,
}) => {
  const presence: unknown[] = [];
  await context.addCookies([
    { name: "csrftoken", value: "e2e", url: "http://localhost:4173" },
  ]);
  await page.routeWebSocket("**/ws/**", (ws) => ws.close());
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
        paste_limit: 0,
        proctored: false,
      });
    if (key === "POST /api/me/presence") {
      presence.push(req.postDataJSON());
      return route.fulfill({ status: 204 });
    }
    return json(404, {});
  });
  await page.goto("/labs/M01");
  await expect(
    page.getByRole("status").filter({ hasText: messages["conn.reconnecting"] }),
  ).toBeVisible();
  await expect
    .poll(() => presence)
    .toContainEqual({ kind: "lab", topic: "M01" });
});

import { expect, test, type Page } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/**
 * #595 (AUTH-02, #540 F3): mehmon chuqur havolasi va sessiya tugashi — login'ga `?next=` bilan.
 * Holatli soxta API (frontend CI job'ida backend yo'q; backend AUTH-10 `code` — `backend/tests`).
 */
const ME = {
  hemis_id: "123456789012",
  full_name: "Sinov Talaba",
  role: "student",
  direction: 1,
  must_change_password: false,
  photo_url: null,
};
const NOT_AUTH = { detail: "Kirish talab qilinadi.", code: "not_authenticated" };

async function fakeBackend(page: Page, state: { session: boolean }) {
  await page.context().addCookies([{ name: "csrftoken", value: "e2e", url: "http://localhost:4173" }]);
  await page.routeWebSocket("**/ws/**", (ws) => ws.close());
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const key = `${req.method()} ${new URL(req.url()).pathname}`;
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    if (key === "POST /api/auth/login") {
      state.session = true;
      return json(200, ME);
    }
    if (!state.session) return json(403, NOT_AUTH);
    if (key === "GET /api/auth/me") return json(200, ME);
    if (key === "GET /api/course/topics")
      return json(200, {
        course: { slug: "ml", title: "ML" },
        topics: [{ code: "M01", title: "ML", order: 1, steps: 1, questions: 0, lab: { status: "open", opens_at: null, closes_at: null } }],
      });
    if (key === "GET /api/labs/M01/work") return json(200, { version: 0, notebook: null, saved_at: null, policy: "on_time" });
    if (key === "PUT /api/labs/M01/work")
      return json(200, { version: 1, saved_at: new Date().toISOString(), policy: "on_time" });
    return json(404, {});
  });
}

async function login(page: Page) {
  await page.getByLabel(messages["field.hemisId"]).fill(ME.hemis_id);
  await page.getByLabel(messages["field.password"]).fill("Yaxshi-Parol-2026");
  await page.getByRole("button", { name: messages["login.submit"] }).click();
}

test("AUTH-02 (#595): mehmon chuqur havolasi → login → o'sha sahifa", async ({ page }) => {
  await fakeBackend(page, { session: false });
  await page.goto("/labs/M01");
  await expect(page).toHaveURL(/\/login\?next=\/labs\/M01$/);
  await expect(page.getByText(messages["notFound.title"])).toHaveCount(0);
  await login(page);
  await expect(page).toHaveURL(/\/labs\/M01$/);
  await expect(page.getByRole("textbox", { name: "Kod katagi 1" })).toBeVisible();
});

test("AUTH-02 (#595): lab'da sessiya tugadi → xabar, login, qoralama joyida", async ({ page }) => {
  test.setTimeout(60_000);
  const state = { session: true };
  await fakeBackend(page, state);
  await page.goto("/labs/M01");
  const cell = page.getByRole("textbox", { name: "Kod katagi 1" });
  await cell.locator(".cm-line").last().click();
  state.session = false; // cookie o'chdi / sessiya muddati tugadi
  await page.keyboard.type("x = 42  # qoralama");
  // Avtosaqlash (10 s) PUT yuboradi → 403 not_authenticated.
  await expect(page).toHaveURL(/\/login\?next=\/labs\/M01$/, { timeout: 20_000 });
  await expect(page.getByRole("alert")).toHaveText(messages["auth.sessionExpired"]);
  await login(page);
  await expect(page).toHaveURL(/\/labs\/M01$/);
  await expect(page.getByRole("textbox", { name: "Kod katagi 1" })).toContainText("x = 42  # qoralama");
});

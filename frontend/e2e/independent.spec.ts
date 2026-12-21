import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/**
 * ACC-10, AGR-07 (#593): talaba lab sahifasidan mustaqil topshiriqqa o'tadi, kod yozadi va topshiradi
 * (soxta backend va soxta sandbox). WebSocket yopiq — holat zaxira so'rov bilan yangilanadi.
 */
test("ACC-10: mustaqil topshiriq — shart, muddat, topshirish va natija", async ({ page }) => {
  test.setTimeout(60_000);
  await page
    .context()
    .addCookies([{ name: "csrftoken", value: "e2e", url: "http://localhost:4173" }]);
  await page.route("**/ws/**", (route) => route.abort());
  let submitted: unknown = null;
  const done = {
    id: 7,
    kind: "independent",
    status: "done",
    position: 0,
    policy: "on_time",
    score: 100,
    final_score: "100.00",
    created_at: new Date().toISOString(),
    finished_at: new Date().toISOString(),
    understanding: "none",
    result: {
      code_error: null,
      steps: [
        {
          key: "fit",
          title: "O'qitish",
          points: 100,
          score: 100,
          passed: 2,
          total: 2,
          tests: [
            { name: "test_fit", visible: true, passed: true, message: "" },
            { name: "yashirin test 1", visible: false, passed: true, message: "" },
          ],
        },
      ],
    },
  };
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const key = `${req.method()} ${new URL(req.url()).pathname}`;
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    switch (key) {
      case "GET /api/auth/me":
        return json(200, {
          hemis_id: "123456789012",
          full_name: "Sinov Talaba",
          role: "student",
          direction: 1,
          must_change_password: false,
        });
      case "GET /api/course/topics":
        return json(200, {
          course: { slug: "ml", title: "ML" },
          topics: [
            {
              code: "M01",
              title: "ML asoslari",
              order: 1,
              steps: 1,
              questions: 0,
              lab: { status: "open", opens_at: null, closes_at: null },
            },
          ],
        });
      case "GET /api/labs/M01/work":
        return json(200, {
          version: 0,
          notebook: null,
          saved_at: null,
          policy: "closed",
          paste_limit: 200,
          proctored: false,
        });
      case "GET /api/labs/M01/independent":
        return json(200, {
          code: "A01",
          title: "Regressiya",
          statement: "Chiziqli regressiya modelini **o'qiting**.",
          due_at: "2026-12-31T13:00:00Z",
          policy: "on_time",
          late_penalty_percent: 20,
          steps: [{ key: "fit", title: "O'qitish", points: 100, visible_test: "assert model" }],
        });
      case "GET /api/labs/M01/independent/submissions":
        return json(200, {
          best_final_score: submitted ? "100.00" : null,
          submissions: submitted ? [done] : [],
        });
      case "POST /api/labs/M01/independent/submissions":
        submitted = req.postDataJSON();
        return json(202, { ...done, status: "queued", position: 1, score: null, final_score: null, result: undefined });
      case "GET /api/submissions/7":
        return json(200, done);
    }
    return json(404, {});
  });

  // Lab oynasi yopiq bo'lsa ham mustaqil topshiriq ochiq (ACC-01).
  await page.goto("/labs/M01");
  await page.getByRole("link", { name: messages["independent.link"] }).click();
  await expect(page).toHaveURL(/\/labs\/M01\/independent$/);
  await expect(
    page.getByRole("heading", { name: "Mustaqil topshiriq: A01. Regressiya" }),
  ).toBeVisible();
  await expect(page.getByText("Muddat: 31.12.2026 18:00")).toBeVisible();
  await page.getByText(messages["independent.visibleTest"]).click();
  await expect(page.getByText("assert model")).toBeVisible();

  await page.getByRole("textbox", { name: messages["independent.code"] }).click();
  await page.keyboard.type("model = 1");
  await page.getByRole("button", { name: messages["lab.submit.button"] }).click();
  expect(submitted).toEqual({ code: "model = 1" });
  await expect(page.getByText("Ball: 100.00 / 100")).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText("yashirin test 1")).toBeVisible();
  await expect(page.getByText("Eng yuqori rasmiy ball: 100.00")).toBeVisible();
});

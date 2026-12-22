import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** LAB-01: haqiqiy CodeMirror va Pyodide — yozish, Shift+Enter, o'zgaruvchi kataklar orasida, grafik, matn katagi. */
test("LAB-01: notebook", async ({ page }) => {
  test.setTimeout(180_000);
  await page.route("**/ws/**", (route) => route.abort());
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    if (path === "/api/auth/me")
      return json(200, { hemis_id: "123456789012", full_name: "Sinov Talaba", role: "student", direction: 1, must_change_password: false });
    if (path === "/api/labs/M01/work") return json(200, { version: 0, notebook: null, saved_at: null, policy: "on_time" });
    if (path === "/api/course/topics")
      return json(200, { course: { slug: "ml", title: "ML" }, topics: [{ code: "M01", title: "ML asoslari", order: 1, steps: 1, questions: 0, lab: { status: "open", opens_at: null, closes_at: null } }] });
    return json(404, {});
  });
  await page.setViewportSize({ width: 1366, height: 768 }); // monoblok (NFR-02 profili)
  await page.goto("/labs/M01");
  await expect(page.getByRole("heading", { name: "M01. ML asoslari — laboratoriya" })).toBeVisible();
  // LAB-07: uch ustun — topshiriq chapda, AI tutor o'ngda, notebook o'rtada.
  const task = await page.getByRole("region", { name: messages["lab.task.title"], exact: true }).boundingBox();
  const tutor = await page.getByRole("region", { name: messages["lab.tutor.title"] }).boundingBox();
  const main = await page.getByRole("region", { name: messages["lab.notebook"] }).boundingBox();
  expect(task && main && tutor && task.x < main.x && main.x < tutor.x).toBe(true);
  const first = page.getByRole("textbox", { name: "Kod katagi 1" });
  await expect(first).toContainText("import mlab");
  await first.locator(".cm-line").last().click();
  await page.keyboard.type("a = 21\nprint(a * 2)");
  await page.keyboard.press("Shift+Enter");
  await expect(page.getByTestId("cell-output").first()).toContainText("42", { timeout: 90_000 });
  await expect(page.getByText("[1]")).toBeVisible();

  await page.getByRole("button", { name: messages["lab.cell.addCode"] }).first().click();
  await page.getByRole("textbox", { name: "Kod katagi 2" }).click();
  await page.keyboard.type("import matplotlib.pyplot as plt\nplt.bar(['a', 'b'], [a, 1])");
  await page.getByRole("button", { name: "2-katakni ishga tushirish" }).click();
  await expect(page.getByRole("img", { name: "Grafik 1" })).toBeVisible({ timeout: 90_000 });

  await page.getByRole("button", { name: messages["lab.cell.addMarkdown"] }).nth(1).click();
  await page.getByRole("textbox", { name: "Matn katagi 3" }).click();
  await page.keyboard.type("**Xulosa:** ishladi");
  await page.keyboard.press("Shift+Enter");
  await expect(page.getByRole("region", { name: "Matn katagi 3" }).locator("strong")).toHaveText("Xulosa:");

  // UI-09 (#350): Markdown katak ikki marta bosilganda tahrirga o'tadi; qorong'i rejim va yuqori panel ishlaydi
  await page.getByRole("region", { name: "Matn katagi 3" }).locator("strong").dblclick();
  await expect(page.getByRole("textbox", { name: "Matn katagi 3" })).toBeVisible();
  await expect(page.getByRole("button", { name: messages["lab.runAll"] })).toBeVisible();
  await expect(page.getByRole("button", { name: messages["lab.restart"] })).toBeVisible();
  await page.getByRole("button", { name: messages["theme.label"] }).click();
  await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
});

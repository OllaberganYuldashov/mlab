import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** LAB-04 (#354): datasetdan erkin laboratoriyaga o'tish, boshlang'ich kod, saqlash va tema. */
test("LAB-04 (#354): dataset erkin laboratoriyasi yorug' va qorong'i rejimda", async ({
  page,
  context,
}) => {
  const consoleErrors: string[] = [];
  const pageErrors: string[] = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("pageerror", (err) => pageErrors.push(err.message));

  await context.addCookies([
    { name: "csrftoken", value: "e2e", url: "http://localhost:4173" },
  ]);
  await page.routeWebSocket("**/ws/**", (ws) => ws.close());

  let savedNotebook: unknown = null;
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const path = new URL(req.url()).pathname;
    const json = (status: number, body: unknown) =>
      route.fulfill({
        status,
        contentType: "application/json",
        body: JSON.stringify(body),
      });
    if (path === "/api/auth/me")
      return json(200, {
        hemis_id: "123456789012",
        full_name: "Sinov Talaba",
        role: "student",
        direction: 1,
        must_change_password: false,
      });
    if (path === "/api/datasets")
      return json(200, [
        {
          name: "iris",
          title: "Iris gullari",
          description: "3 tur zambaq gulining 150 ta o'lchovi.",
          source_url: "https://archive.ics.uci.edu/dataset/53/iris",
          license: "CC-BY-4.0",
          license_url: "https://creativecommons.org/licenses/by/4.0/",
          rows: 150,
          columns: [
            "sepal_length",
            "sepal_width",
            "petal_length",
            "petal_width",
            "species",
          ],
          size: 3858,
        },
      ]);
    if (path === "/api/me/membership")
      return json(200, { membership: null });
    if (path === "/api/me/announcements")
      return json(200, { announcements: [] });
    if (path === "/api/me/xp") return json(200, { total: 0, today: 0, daily_cap: 200, remaining_today: 200, level: 1, title: "Data Intern", level_xp: 0, next_level_xp: 100, badges: [] }); // GAM-02 (#608): yuqori panel chipi
    if (path === "/api/me/activity")
      return route.fulfill({ status: 204 });
    if (path === "/api/auth/csrf")
      return json(200, { csrfToken: "e2e" });
    if (path === "/api/datasets/iris/file")
      return route.fulfill({
        status: 200,
        contentType: "text/csv",
        body: "sepal_length,sepal_width,petal_length,petal_width,species\n5.1,3.5,1.4,0.2,setosa\n",
      });
    if (path === "/api/datasets/iris/work" && req.method() === "GET")
      return json(200, {
        dataset: {
          name: "iris",
          title: "Iris gullari",
          description: "3 tur zambaq gulining 150 ta o'lchovi.",
          rows: 150,
          columns: [
            "sepal_length",
            "sepal_width",
            "petal_length",
            "petal_width",
            "species",
          ],
        },
        version: 0,
        notebook: null,
        saved_at: null,
      });
    if (path === "/api/datasets/iris/work" && req.method() === "PUT") {
      savedNotebook = req.postDataJSON();
      return json(200, { version: 1, saved_at: "2026-12-06T12:00:00Z" });
    }
    return json(404, {});
  });

  await page.goto("/datasets");
  const openBtn = page.getByRole("link", {
    name: messages["datasets.openInLab"],
  });
  await expect(openBtn).toBeVisible();
  await openBtn.click();

  await expect(page).toHaveURL(/\/datasets\/iris\/lab$/);
  await expect(
    page.getByRole("heading", { name: /Iris gullari/ }),
  ).toBeVisible();
  await expect(page.getByText(messages["datasetLab.ungraded"])).toBeVisible();
  await expect(page.getByText("import mlab")).toBeVisible();
  await expect(page.getByText('df = mlab.load("iris")')).toBeVisible();
  await expect(page.getByText("df.head()")).toBeVisible();

  // Tahrirlash va Shift+Enter bilan saqlashni ishga tushirish
  const editor = page.getByRole("textbox", { name: "Kod katagi 1" });
  await editor.locator(".cm-line").last().click();
  await page.keyboard.press("End");
  await page.keyboard.type("\ndf.shape");
  await page.keyboard.press("Shift+Enter");
  await expect.poll(() => savedNotebook).not.toBeNull();
  await expect(page.getByText(/Saqlandi:/)).toBeVisible();

  // Qorong'i rejim tekshiruvi
  await page.getByRole("button", { name: messages["theme.label"] }).click();
  await page
    .getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) })
    .click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(page.getByText(messages["datasetLab.ungraded"])).toBeVisible();

  expect(consoleErrors).toEqual([]);
  expect(pageErrors).toEqual([]);
});

import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/**
 * LAB-08 (ADR-0008): A15 — `# app.py` katagi brauzerdagi Streamlit'da (stlite) prod CSP bilan ishga tushadi.
 * Hamma fayl o'z serverdan (tashqi domenga so'rov yo'q), `mlab.load` ilovada ham ishlaydi, "To'xtatish" ilovani o'chiradi.
 */
test("LAB-08: stlite veb ilova", async ({ page }) => {
  test.setTimeout(240_000);
  const external: string[] = [];
  page.on("request", (request) => {
    const url = new URL(request.url());
    if (
      !["localhost", "127.0.0.1"].includes(url.hostname) &&
      !["data:", "blob:"].includes(url.protocol)
    )
      external.push(request.url());
  });
  await page.route("**/ws/**", (route) => route.abort());
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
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
    if (path === "/api/labs/M22/work")
      return json(200, {
        version: 0,
        notebook: null,
        saved_at: null,
        policy: "practice",
      });
    if (path === "/api/course/topics")
      return json(200, {
        course: { slug: "ml", title: "ML" },
        topics: [
          {
            code: "M22",
            title: "MLOps asoslari",
            order: 22,
            steps: 1,
            questions: 0,
            lab: { status: "open", opens_at: null, closes_at: null },
          },
        ],
      });
    if (path === "/api/datasets/iris/file")
      return route.fulfill({
        status: 200,
        contentType: "text/csv",
        body: "sepal_length,species\n5.1,setosa\n7.0,versicolor\n",
      });
    return json(404, {});
  });
  await page.goto("/labs/M22");
  const run = page.getByRole("button", { name: messages["lab.app.run"] });
  await expect(run).toBeVisible();

  const cell = page.getByRole("textbox", { name: "Kod katagi 1" });
  await cell.click();
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.type(
    "# app.py\nimport streamlit as st\nimport mlab\ndf = mlab.load('iris')\nst.title('Iris bashorat')\nx = st.number_input('Uzunlik', value=3)\nst.metric('Natija', x * 2)\nst.write(f'Qatorlar: {len(df)}')\n",
  );
  await run.click();
  const app = page.getByTestId("stlite-app");
  await expect(app.getByRole("heading", { name: "Iris bashorat" })).toBeVisible(
    { timeout: 180_000 },
  );
  await expect(app.getByText("Qatorlar: 2")).toBeVisible();
  await expect(app.getByTestId("stMetricValue")).toHaveText("6");

  // Vidjet o'zgarsa skript qayta bajariladi (Streamlit modeli).
  const input = app.getByRole("spinbutton", { name: "Uzunlik" });
  await input.fill("5");
  await input.press("Enter");
  await expect(app.getByTestId("stMetricValue")).toHaveText("10", {
    timeout: 30_000,
  });

  // Streamlit maydoni (stMain) ramkadan chiqmasligi kerak — CI'da u "To'xtatish" tugmasini yopib, bosilmay qolgan edi.
  const frame = await app.boundingBox();
  const main = await app.getByTestId("stMain").boundingBox();
  expect(frame && main).toBeTruthy();
  // Pastki qismi ramkaning `overflow` i bilan kesiladi; tepasi ramka ichida boshlanishi kerak.
  if (frame && main) expect(main.y).toBeGreaterThanOrEqual(frame.y - 1);
  const stop = page.getByRole("button", { name: messages["lab.app.stop"] });
  await stop.click({ trial: true, timeout: 10_000 });
  await stop.click();
  await expect(app).toBeEmpty();
  await expect(run).toBeVisible();
  expect(external).toEqual([]);
});

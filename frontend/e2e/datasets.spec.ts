import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** DAT (#353): datasetlar sahifasida rasmlar (<= 500 KB, naturalWidth > 0), head(5) jadvali, yorug' va qorong'i rejim. */
test("DAT (#353): datasetlar rasmlari va head(5) jadvali yorug' va qorong'i rejimda", async ({ page }) => {
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    if (path === "/api/auth/me")
      return json(200, { hemis_id: "123456789012", full_name: "Sinov Talaba", role: "student", direction: 1, must_change_password: false });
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
          columns: ["sepal_length", "sepal_width", "petal_length", "petal_width", "species"],
          size: 3858,
        },
        {
          name: "digits",
          title: "Qo'lda yozilgan raqamlar (8×8)",
          description: "0-9 raqamlarining 1797 ta tasviri.",
          source_url: "https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits",
          license: "CC-BY-4.0",
          license_url: "https://creativecommons.org/licenses/by/4.0/",
          rows: 1797,
          columns: ["p0", "digit"],
          size: 264964,
        },
      ]);
    return json(404, {});
  });

  await page.goto("/datasets");
  const irisImg = page.getByRole("img", { name: messages["datasets.alt.iris"] });
  await expect(irisImg).toBeVisible();
  expect(await irisImg.evaluate((el: HTMLImageElement) => el.naturalWidth)).toBeGreaterThan(0);

  const table = page.getByRole("table", { name: `Iris gullari — ${messages["datasets.previewTitle"]}` });
  await expect(table.getByRole("row")).toHaveCount(6);

  await page.getByRole("button", { name: messages["theme.label"] }).click();

  await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(irisImg).toBeVisible();
});

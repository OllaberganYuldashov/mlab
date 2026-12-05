/** CNT-03 (#359): k-means, PCA, daraxt chuqurligi va neyron vidjetlari (yorug' va qorong'i rejim). */
import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

test("CNT-03 (#359): yangi vizual vidjetlar (2) ma'ruzada ishlaydi (yorug' va qorong'i)", async ({
  page,
}) => {
  await page.route("**/api/**", async (route) => {
    const url = new URL(route.request().url());
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    if (url.pathname === "/api/auth/me")
      return json(200, {
        hemis_id: "123456789012",
        full_name: "Talaba Ali",
        role: "student",
        direction: 1,
        must_change_password: false,
      });
    if (url.pathname === "/api/course/topics/M12/lecture")
      return json(200, {
        topic: { code: "M12", title: "Klasterlash" },
        title: "Klasterlash",
        prev: null,
        next: null,
        steps: [
          {
            order: 1,
            title: "Vizual vidjetlar 2",
            body: [
              '```visual\n{"widget":"kmeans-steps","title":"k-means qadamlari","seed":5,"k_max":5}\n```',
              '```visual\n{"widget":"pca-project","title":"PCA proyeksiyasi","seed":11}\n```',
              '```visual\n{"widget":"tree-depth","title":"Daraxt chuqurligi","seed":42,"max_depth":5}\n```',
              '```visual\n{"widget":"neuron","title":"Neyron modeli"}\n```',
            ].join("\n\n"),
            question: null,
          },
        ],
      });
    return json(404, {});
  });

  await page.goto("/topics/M12");
  await expect(page.getByText("k-means qadamlari", { exact: true })).toBeVisible();
  await expect(page.getByText("PCA proyeksiyasi", { exact: true })).toBeVisible();
  await expect(page.getByText("Daraxt chuqurligi", { exact: true })).toBeVisible();
  await expect(page.getByText("Neyron modeli", { exact: true })).toBeVisible();

  await page.getByRole("button", { name: messages["visual.kmeans.next"] }).click();
  await expect(page.getByTestId("kmeans-status")).toContainText("Qadam: 1");

  await page.getByRole("button", { name: messages["visual.pca.best"] }).click();
  await expect(page.getByTestId("pca-variance")).toContainText(/%/);

  await page.getByRole("slider", { name: /Maksimal chuqurlik/ }).fill("4");
  await expect(page.getByTestId("tree-accuracy")).toContainText(/%/);

  await page.getByLabel(messages["visual.neuron.activation"]).selectOption("relu");
  await expect(page.getByTestId("neuron-output")).toContainText("y = 1.000");

  await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(overflow).toBeLessThanOrEqual(1);
});

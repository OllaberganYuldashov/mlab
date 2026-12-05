/** CNT-03 (#358): gradient tushish, polinom darajasi va qaror chegarasi vidjetlari (yorug' va qorong'i rejim). */
import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

test("CNT-03 (#358): yangi vizual vidjetlar (1) ma'ruzada ishlaydi (yorug' va qorong'i)", async ({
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
    if (url.pathname === "/api/course/topics/M04/lecture")
      return json(200, {
        topic: { code: "M04", title: "Regressiya" },
        title: "Regressiya",
        prev: null,
        next: null,
        steps: [
          {
            order: 1,
            title: "Vizual vidjetlar",
            body: [
              '```visual\n{"widget":"gradient-descent","title":"Gradient tushish","start_x":-3,"lr":0.25,"steps":6}\n```',
              '```visual\n{"widget":"poly-fit","title":"Polinom darajasi","seed":7,"max_degree":9}\n```',
              '```visual\n{"widget":"decision-boundary","title":"Qaror chegarasi","seed":42}\n```',
            ].join("\n\n"),
            question: null,
          },
        ],
      });
    return json(404, {});
  });

  await page.goto("/topics/M04");
  await expect(page.getByText("Gradient tushish", { exact: true })).toBeVisible();
  await expect(page.getByText("Polinom darajasi", { exact: true })).toBeVisible();
  await expect(page.getByText("Qaror chegarasi", { exact: true })).toBeVisible();

  await page.getByRole("slider", { name: /O'rganish tezligi/ }).fill("1.15");
  await expect(page.getByTestId("gd-status")).toContainText(messages["visual.gd.diverged"]);

  await page.getByRole("slider", { name: /Polinom darajasi/ }).fill("3");
  await expect(page.getByTestId("poly-metrics")).toContainText(messages["visual.poly.balanced"]);

  await page.getByRole("slider", { name: /Chegara/ }).fill("0.7");
  await expect(page.getByTestId("boundary-metrics")).toContainText(/Aniqlik: \d+%/);

  // Qorong'i rejimda ko'rinish va gorizontal siljish yo'qligi.
  await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(overflow).toBeLessThanOrEqual(1);
});

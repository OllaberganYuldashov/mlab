import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

const STUDENT = {
  hemis_id: "300000000001",
  full_name: "Aliyev Vali",
  role: "student",
  direction: 1,
  must_change_password: false,
};

/** GRD-01, GRD-03 (I5-18, #317): talaba /my-scores sahifasida 4 komponent va tavsiya/tasdiqlangan belgilarni yorug' va qorong'i rejimda ko'radi. */
test("GRD-01/GRD-03: talaba Mening ballarim sahifasida komponentlar va tasdiqlangan/tavsiya holatini ko'radi", async ({
  page,
}) => {
  let confirmed = false;

  await page.route("**/api/auth/me", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(STUDENT),
    }),
  );
  await page.route("**/api/me/announcements", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ announcements: [] }),
    }),
  );
  await page.route("**/api/me/score", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(
        confirmed
          ? {
              total: "91.50",
              recommended: "88.00",
              max: 100,
              components: [
                { key: "practical", weight: 45, percent: "90.00", points: "40.50", available: true },
                { key: "independent", weight: 25, percent: "80.00", points: "20.00", available: true },
                { key: "knowledge", weight: 20, percent: "95.00", points: "19.00", available: true },
                { key: "activity", weight: 10, percent: "85.00", points: "8.50", available: true },
              ],
              confirmed: {
                score: "91.50",
                recommended: "88.00",
                overridden: true,
                reason: "Faol loyiha taqdimoti uchun qo'shimcha ball.",
                confirmed_by: "Karimova Dilnoza",
                confirmed_at: "2026-12-06T10:15:00Z",
              },
            }
          : {
              total: "56.00",
              recommended: "56.00",
              max: 100,
              components: [
                { key: "practical", weight: 45, percent: "80.00", points: "36.00", available: true },
                { key: "independent", weight: 25, percent: "0.00", points: "0.00", available: false },
                { key: "knowledge", weight: 20, percent: "60.00", points: "12.00", available: true },
                { key: "activity", weight: 10, percent: "80.00", points: "8.00", available: true },
              ],
              confirmed: null,
            },
      ),
    }),
  );

  // 1. Tavsiya ball holati (yorug' rejim)
  await page.goto("/my-scores");
  await expect(page.getByRole("heading", { level: 1, name: messages["score.title"] })).toBeVisible();

  const recSummary = page.getByRole("region", { name: messages["score.total"] });
  await expect(recSummary).toHaveAttribute("data-confirmed", "false");
  await expect(recSummary).toContainText("56.00 / 100");
  await expect(recSummary).toContainText("Tavsiya");

  const practical = page.getByRole("article", { name: messages["score.component.practical"] });
  const independent = page.getByRole("article", { name: messages["score.component.independent"] });
  const knowledge = page.getByRole("article", { name: messages["score.component.knowledge"] });
  const activity = page.getByRole("article", { name: messages["score.component.activity"] });

  await expect(practical).toHaveAttribute("data-available", "true");
  await expect(practical).toContainText("36.00 / 45");
  await expect(independent).toHaveAttribute("data-available", "false");
  await expect(independent).toContainText(messages["score.notAvailable"]);
  await expect(knowledge).toHaveAttribute("data-available", "true");
  await expect(activity).toHaveAttribute("data-available", "true");

  // 2. Qorong'i rejimda ham to'g'ri ko'rinadi
  await page.getByRole("button", { name: messages["theme.label"] }).click();
  await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(practical).toBeVisible();

  // 3. Tasdiqlangan va o'zgartirilgan ball holati
  confirmed = true;
  await page.reload();
  const confirmedSummary = page.getByRole("region", { name: "Yakuniy ball" });
  await expect(confirmedSummary).toHaveAttribute("data-confirmed", "true");
  await expect(confirmedSummary).toContainText("91.50 / 100");
  await expect(confirmedSummary).toContainText("Tasdiqlangan");
  await expect(confirmedSummary).toContainText("88.00 / 100");
  await expect(confirmedSummary).toContainText("Karimova Dilnoza");
  await expect(confirmedSummary).toContainText("Faol loyiha taqdimoti uchun qo'shimcha ball.");
});

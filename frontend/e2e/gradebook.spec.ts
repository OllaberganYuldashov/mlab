import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** GRD-04, GRD-03 (I5-06, #305): o'qituvchi baholash jurnalini filtr bilan ko'radi, ballni tasdiqlaydi va Excel yuklab oladi.
 * GRD-07 (#560): faol sertifikati bor, bahosi 90 dan past talaba qatorida ogohlantirish belgisi (yorug' va qorong'i). */
test("GRD-04/03: baholash jurnali, filtrlar, ballni sabab bilan o'zgartirish va Excel eksport", async ({ page }) => {
  let confirmed = false;
  let totalScore = "84.80";
  let lastReason = "";
  let exportUrl = "";

  await page.route("**/api/auth/csrf", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ csrfToken: "test-csrf" }) }),
  );
  await page.route("**/api/auth/me", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        hemis_id: "900000000002",
        full_name: "Ustoz Demo",
        role: "instructor",
        direction: null,
        must_change_password: false,
      }),
    }),
  );
  await page.route("**/api/sections", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        results: [
          {
            id: 5,
            name: "ML-21",
            direction: 1,
            capacity: 30,
            join_enabled: true,
            approved_count: 2,
            has_join_token: false,
          },
        ],
      }),
    }),
  );
  await page.route("**/api/sections/5", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: 5,
        name: "ML-21",
        direction: 1,
        capacity: 30,
        join_enabled: true,
        approved_count: 2,
        has_join_token: false,
      }),
    }),
  );
  await page.route("**/api/sections/5/windows", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        windows: [{ topic: { code: "M02", title: "Ma'lumotlarga ishlov", order: 2 } }],
      }),
    }),
  );
  await page.route("**/api/sections/5/gradebook*", (route) => {
    const url = new URL(route.request().url());
    const statusFilter = url.searchParams.get("status");
    const rows = [
      {
        student: { id: 11, full_name: "Aziza Karimova", hemis_id: "900000000011" },
        cells: {
          A01: { score: "92.00", status: "graded", late: false },
          "A01:independent": { score: "80.00", status: "graded", late: true },
        },
        components: { practical: "36.80", independent: "20.00", knowledge: "18.00", activity: "10.00" },
        recommended: "84.80",
        total: totalScore,
        confirmed,
        certificate_warning: null,
      },
      {
        student: { id: 12, full_name: "Bobur Alimov", hemis_id: "900000000012" },
        cells: {
          A01: { score: null, status: "missing", late: false },
          "A01:independent": { score: null, status: "pending", late: false },
        },
        components: { practical: "0.00", independent: "0.00", knowledge: "10.00", activity: "5.00" },
        recommended: "15.00",
        total: "15.00",
        confirmed: false,
        certificate_warning: "below_threshold",
      },
    ].filter((r) => (statusFilter === "confirmed" ? r.confirmed : true));

    return route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        columns: [
          { key: "A01", assignment: "A01", kind: "lab", topic: "M02", title: "Pandas va NumPy" },
          { key: "A01:independent", assignment: "A01", kind: "independent", topic: "M02", title: "Pandas va NumPy" },
        ],
        count: rows.length,
        page: 1,
        num_pages: 1,
        results: rows,
      }),
    });
  });
  await page.route("**/api/sections/5/gradebook.xlsx*", (route) => {
    exportUrl = route.request().url();
    return route.fulfill({
      status: 200,
      contentType: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      body: "PK\x03\x04fake-xlsx",
    });
  });
  await page.route("**/api/sections/5/students/11/score", async (route) => {
    if (route.request().method() === "PUT") {
      const payload = route.request().postDataJSON() as { score: string; reason: string };
      confirmed = true;
      totalScore = payload.score;
      lastReason = payload.reason;
    }
    return route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        total: totalScore,
        recommended: "84.80",
        max: 100,
        components: [
          { key: "practical", weight: 40, percent: "92.00", points: "36.80", available: true },
          { key: "independent", weight: 25, percent: "80.00", points: "20.00", available: true },
          { key: "knowledge", weight: 25, percent: "72.00", points: "18.00", available: true },
          { key: "activity", weight: 10, percent: "100.00", points: "10.00", available: true },
        ],
        confirmed: confirmed
          ? {
              score: totalScore,
              recommended: "84.80",
              overridden: totalScore !== "84.80",
              reason: lastReason,
              confirmed_by: "Ustoz Demo",
              confirmed_at: "2026-12-08T10:00:00Z",
            }
          : null,
      }),
    });
  });

  await page.goto("/sections/5/gradebook");
  const certBadge = page
    .locator("tr", { hasText: "Bobur Alimov" })
    .getByText(messages["gradebook.badge.certificateBelow"]);
  await expect(certBadge).toBeVisible();
  await expect(certBadge).toHaveAttribute("title", messages["gradebook.badge.certificateBelowTitle"]);
  await expect(page.getByRole("heading", { name: messages["gradebook.title"] })).toBeVisible();
  await expect(page.getByText("Aziza Karimova")).toBeVisible();
  await expect(page.getByText("Bobur Alimov")).toBeVisible();

  // Ballni o'zgartirish: sababsiz saqlanmaydi, sabab bilan tasdiqlanadi
  const azizaRow = page.locator("tr", { hasText: "Aziza Karimova" });
  await azizaRow.getByRole("button", { name: messages["gradebook.action.confirm"] }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toBeVisible();
  await dialog.getByLabel(messages["gradebook.modal.scoreLabel"]).fill("91");
  await dialog.getByRole("button", { name: messages["gradebook.modal.save"] }).click();
  await expect(dialog.getByRole("alert")).toContainText(messages["gradebook.modal.reasonRequiredError"]);

  await dialog.getByLabel(/Sabab/).fill("Qo'shimcha himoya a'lo");
  await dialog.getByRole("button", { name: messages["gradebook.modal.save"] }).click();
  await expect(dialog).toBeHidden();
  await expect(azizaRow).toContainText("91.00");
  await expect(azizaRow).toContainText(messages["gradebook.badge.confirmed"]);

  // Filtr + Excel eksport
  await page.getByLabel(messages["gradebook.filter.status"]).selectOption("confirmed");
  await expect(page.getByText("Aziza Karimova", { exact: true })).toBeVisible();
  await expect(page.getByText("Bobur Alimov", { exact: true })).toBeHidden();

  await page.getByRole("button", { name: messages["gradebook.export"] }).click();
  await expect.poll(() => exportUrl).toContain("/api/sections/5/gradebook.xlsx?status=confirmed");

  // Qorong'i rejim tekshiruvi
  await page.getByRole("button", { name: messages["theme.label"] }).click();
  await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(page.getByText("Aziza Karimova", { exact: true })).toBeVisible();
  await page.getByLabel(messages["gradebook.filter.status"]).selectOption("");
  await expect(certBadge).toBeVisible();
});

import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** RPT-01, RPT-02 (I5-12, #311): o'qituvchi hisobotlar sahifasidan guruh va talaba Excel/PDF yuklab oladi. */
test("RPT-01/02: o'qituvchi hisobotlar sahifasida guruh/talaba Excel va PDF yuklaydi (yorug' va qorong'i rejim)", async ({
  page,
}) => {
  const downloadedUrls: string[] = [];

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
        photo_url: null,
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
            course: 1,
            instructor: { id: 1, full_name: "Ustoz Demo" },
            capacity: 30,
            join_enabled: true,
            approved_count: 2,
            pending_count: 0,
            has_join_token: false,
          },
          {
            id: 6,
            name: "ML-22",
            direction: 1,
            course: 1,
            instructor: { id: 1, full_name: "Ustoz Demo" },
            capacity: 25,
            join_enabled: true,
            approved_count: 1,
            pending_count: 0,
            has_join_token: false,
          },
        ],
      }),
    }),
  );

  await page.route("**/api/sections/5/members*", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        results: [
          {
            id: 101,
            status: "approved",
            requested_at: "2026-12-01T08:00:00Z",
            student: { id: 11, hemis_id: "900000000011", full_name: "Aziza Karimova" },
          },
          {
            id: 102,
            status: "approved",
            requested_at: "2026-12-01T09:00:00Z",
            student: { id: 12, hemis_id: "900000000012", full_name: "Bobur Alimov" },
          },
        ],
      }),
    }),
  );

  await page.route("**/api/sections/6/members*", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        results: [
          {
            id: 201,
            status: "approved",
            requested_at: "2026-12-02T08:00:00Z",
            student: { id: 22, hemis_id: "900000000022", full_name: "Dilshod Rustamov" },
          },
        ],
      }),
    }),
  );

  await page.route("**/api/sections/*/reports/group.*", (route) => {
    downloadedUrls.push(new URL(route.request().url()).pathname);
    return route.fulfill({
      status: 200,
      contentType: "application/octet-stream",
      body: "report-bytes",
    });
  });

  await page.route("**/api/sections/*/students/*/report.*", (route) => {
    downloadedUrls.push(new URL(route.request().url()).pathname);
    return route.fulfill({
      status: 200,
      contentType: "application/octet-stream",
      body: "student-report-bytes",
    });
  });

  await page.goto("/reports");
  await expect(page.getByRole("heading", { name: messages["reports.title"], level: 1 })).toBeVisible();
  await expect(page.getByRole("navigation", { name: messages["nav.breadcrumbs"] })).toBeVisible();

  const groupCard = page.getByRole("region", { name: messages["reports.group.title"] });
  const studentCard = page.getByRole("region", { name: messages["reports.student.title"] });

  await expect(groupCard).toBeVisible();
  await expect(studentCard).toBeVisible();

  // Guruh Excel va PDF
  await groupCard.getByRole("button", { name: messages["reports.downloadExcel"] }).click();
  await expect.poll(() => downloadedUrls).toContain("/api/sections/5/reports/group.xlsx");

  await groupCard.getByRole("button", { name: messages["reports.downloadPdf"] }).click();
  await expect.poll(() => downloadedUrls).toContain("/api/sections/5/reports/group.pdf");

  // Ikkinchi talabani tanlash va Excel/PDF yuklab olish
  await studentCard.getByLabel(messages["reports.student.selectLabel"]).selectOption("12");
  await studentCard.getByRole("button", { name: messages["reports.downloadExcel"] }).click();
  await expect.poll(() => downloadedUrls).toContain("/api/sections/5/students/12/report.xlsx");

  await studentCard.getByRole("button", { name: messages["reports.downloadPdf"] }).click();
  await expect.poll(() => downloadedUrls).toContain("/api/sections/5/students/12/report.pdf");

  // Boshqa guruhga o'tish
  await page.getByLabel(messages["reports.sectionLabel"]).selectOption("6");
  await expect(studentCard.getByLabel(messages["reports.student.selectLabel"])).toContainText(
    "Dilshod Rustamov",
  );

  // Qorong'i rejimda ko'rinish tekshiruvi
  await page.getByRole("button", { name: messages["theme.label"] }).click();
  await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(groupCard).toBeVisible();
  await expect(studentCard).toBeVisible();
});

import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** ADM-03 (I5-17, #316): super admin tizim holati kartochkalari (yorug' va qorong'i rejim) va yangilash. */
test("ADM-03: super admin tizim holati kartochkalarini ko'radi va yangilaydi", async ({ page }) => {
  let count = 0;
  await page.route("**/api/auth/me", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        hemis_id: "000000000001",
        full_name: "Super Admin",
        role: "super_admin",
        direction: null,
        must_change_password: false,
      }),
    }),
  );
  await page.route("**/api/admin/system-status", (route) => {
    count += 1;
    return route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        checked_at: "2026-12-05T04:30:00Z",
        services: { db: "ok", redis: count === 1 ? "ok" : "fail" },
        queue: { status: "warn", queued: 21, running: 2, oldest_queued_seconds: 130 },
        sandbox: { status: "ok", backend: "launcher" },
        ai: {
          status: "fail",
          provider: "gemini",
          used_today: 1000,
          limit_today: 1000,
          student_limit: 30,
          students_at_limit: 3,
        },
        disk: {
          status: "ok",
          total_bytes: 100 * 1024 ** 3,
          free_bytes: 60 * 1024 ** 3,
          free_percent: 60,
        },
      }),
    });
  });

  await page.goto("/system-status");
  await expect(page.getByRole("heading", { name: messages["system.title"] })).toBeVisible();

  const services = page.getByRole("region", { name: messages["system.services"] });
  const queue = page.getByRole("region", { name: messages["system.queue"] });
  const ai = page.getByRole("region", { name: messages["system.ai"] });
  await expect(services).toHaveAttribute("data-status", "ok");
  await expect(queue).toHaveAttribute("data-status", "warn");
  await expect(ai).toHaveAttribute("data-status", "fail");
  // #575 (ADM-05): mock'dagi `checked_at` eski — brauzer soati bilan farq katta, NTP maslahati chiqadi.
  const clock = page.getByRole("region", { name: messages["system.clock"] });
  await expect(clock).toHaveAttribute("data-status", "warn");
  await expect(clock).toContainText("w32tm /resync");

  // Qorong'i rejimda ham ko'rinadi
  await page.getByRole("button", { name: messages["theme.label"] }).click();
  await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(ai).toBeVisible();

  // Yangilash tugmasi
  await page.getByRole("button", { name: messages["system.refresh"] }).click();
  await expect(services).toHaveAttribute("data-status", "fail");
});

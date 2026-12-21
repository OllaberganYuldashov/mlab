import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** GAM-02, GAM-03 (#608): yuqori panelda daraja va XP chipi → profilda nishonlar. */
test("GAM-02: talaba XP chipini bosadi va profilda nishonlarini ko'radi", async ({ page }) => {
  await page.context().addCookies([{ name: "csrftoken", value: "e2e", url: "http://localhost:4173" }]);
  await page.routeWebSocket("**/ws/**", (ws) => ws.close());
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const key = `${req.method()} ${new URL(req.url()).pathname}`;
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    if (key === "GET /api/auth/me")
      return json(200, { hemis_id: "300000000001", full_name: "Aliyev Vali", role: "student", direction: null, must_change_password: false, photo_url: null });
    if (key === "GET /api/me/profile") return json(200, { bio: "", email: "", phone: "", photo_url: null });
    if (key === "GET /api/me/membership") return json(200, { membership: null });
    if (key === "GET /api/me/xp")
      return json(200, {
        total: 340, today: 20, daily_cap: 200, remaining_today: 180, level: 3, title: "Junior ML Engineer",
        level_xp: 300, next_level_xp: 500,
        badges: [
          { code: "first_lab", name: "Birinchi laboratoriya", condition: "Birinchi laboratoriyani topshiring", awarded_at: "2026-12-10T10:00:00+05:00" },
          { code: "streak_3_weeks", name: "Uch hafta ketma-ket", condition: "Uch hafta har hafta faol bo'ling", awarded_at: null },
        ],
      });
    return json(404, {});
  });

  await page.goto("/");
  const chip = page.getByRole("link", { name: /Daraja 3, 340 XP/ });
  await expect(chip).toBeVisible();
  await expect(chip).toHaveAttribute("title", "Junior ML Engineer — keyingi darajagacha 160 XP");
  await chip.click();
  await expect(page).toHaveURL(/\/profile$/);
  const badges = page.getByRole("region", { name: messages["xp.badgesTitle"] });
  await expect(badges.getByRole("listitem")).toHaveCount(2);
  await expect(badges.getByRole("listitem").first()).toContainText(messages["xp.badgeEarned"]);
  await expect(badges.getByRole("listitem").last()).toContainText(messages["xp.badgeLocked"]);
});

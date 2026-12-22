import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** UI-06 (#346; NFR-12, NFR-13, COM-03): yuqori panel — navigatsiya, e'lonlar, mavzu, avatar menyusi (Esc/Tab). */
test("UI-06: yuqori panel (navigatsiya, e'lonlar, mavzu, avatar menyusi) yorug' va qorong'i rejimda", async ({
  page,
}) => {
  await page.route("**/api/auth/me", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        hemis_id: "300000000001",
        full_name: "Aliyev Vali",
        role: "student",
        direction: 1,
        must_change_password: false,
      }),
    }),
  );
  await page.routeWebSocket("**/ws/**", (ws) => ws.close());
  await page.route("**/api/me/membership", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        membership: { status: "approved", section: "ML-21", instructor: "Ustoz" },
      }),
    }),
  );
  await page.route("**/api/me/next-window", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ server_time: "2026-12-05T04:00:00Z", open: [], next: null }),
    }),
  );
  await page.route("**/api/me/labs/progress", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ total: 0, completed: 0, submitted: 0, percent: 0, items: [] }),
    }),
  );
  await page.route("**/api/me/chat", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ messages: [], next_before: null, chat_enabled: true }),
    }),
  );
  await page.route("**/api/me/chat/recipients", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ recipients: [] }),
    }),
  );
  await page.route("**/api/me/announcements", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        announcements: [
          {
            id: 5,
            author: "Ustoz",
            text: "Bugun soat 14:00 da laboratoriya.",
            created_at: "2026-12-05T04:00:00Z",
            updated_at: "2026-12-05T04:00:00Z",
          },
        ],
      }),
    }),
  );

  await page.goto("/");
  await expect(page.getByRole("navigation", { name: messages["nav.main"] })).toBeVisible();
  await expect(page.getByTestId("unread-count")).toHaveText("1");

  // E'lonlar ro'yxatini ochish va Esc bilan yopish
  await page.getByRole("button", { name: new RegExp(messages["header.announcements"]) }).click();
  await expect(page.getByText("Bugun soat 14:00 da laboratoriya.")).toBeVisible();
  await expect(page.getByTestId("unread-count")).toHaveCount(0);
  await page.keyboard.press("Escape");
  await expect(page.getByText("Bugun soat 14:00 da laboratoriya.")).toHaveCount(0);

  // Qorong'i rejimga o'tish va avatar menyusini tekshirish
  await page.getByRole("button", { name: messages["theme.label"] }).click();
  await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");

  await page.getByRole("button", { name: messages["header.userMenu"] }).click();
  const menu = page.getByRole("menu", { name: messages["header.userMenu"] });
  await expect(menu.getByText("Aliyev Vali")).toBeVisible();
  await expect(menu.getByRole("menuitem", { name: messages["password.title"] })).toBeVisible();
  await expect(menu.getByRole("menuitem", { name: messages["nav.logout"] })).toBeVisible();
});

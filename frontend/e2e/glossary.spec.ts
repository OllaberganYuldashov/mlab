/** CNT-02 (#357): ma'ruzada atama popoveri, Esc, mobil va Glossariy sahifasi (yorug' va qorong'i rejim). */
import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

const GLOSSARY = [
  {
    slug: "overfitting",
    term: "Overfitting (qayta o'qitish)",
    definition: "Model o'qitish to'plamidagi shovqinni yodlab olib, testda yomon ishlashi.",
    example: "Train 99%, test 60%.",
    topics: ["M05", "M06"],
  },
  {
    slug: "accuracy",
    term: "Accuracy (aniqlik)",
    definition: "To'g'ri bashoratlar ulushi.",
    example: "",
    topics: ["M11"],
  },
];

async function mockGlossaryApi(page: import("@playwright/test").Page) {
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    if (path === "/api/auth/me")
      return json(200, { hemis_id: "123456789012", full_name: "Sinov Talaba", role: "student", direction: 1, must_change_password: false });
    if (path === "/api/me/membership") return json(200, { membership: null });
    if (path === "/api/me/announcements") return json(200, { announcements: [] });
    if (path === "/api/me/xp") return json(200, { total: 0, today: 0, daily_cap: 200, remaining_today: 200, level: 1, title: "Data Intern", level_xp: 0, next_level_xp: 100, badges: [] }); // GAM-02 (#608): yuqori panel chipi
    if (path === "/api/me/presence") return route.fulfill({ status: 204 }); // MON-10 (#582): faoliyat konteksti
    if (path === "/api/me/activity") return route.fulfill({ status: 204 });
    if (path === "/api/auth/csrf") return json(200, { csrfToken: "e2e" });
    if (path === "/api/course/glossary") return json(200, { terms: GLOSSARY });
    if (path === "/api/course/topics/M01/lecture/progress") return json(200, { step: 1, completed: true });
    if (path === "/api/course/topics/M01/lecture")
      return json(200, {
        topic: { code: "M01", title: "ML asoslari" },
        title: "ML asoslari",
        prev: null,
        next: "M02",
        steps: [
          {
            order: 1,
            title: "Asosiy tushunchalar",
            body: "Bu darsda [[overfitting]] va [[aniqlik|accuracy]] haqida o'rganamiz.",
            question: null,
          },
        ],
      });
    return json(404, {});
  });
}

test("CNT-02 (#357): ma'ruzada atama popoveri, Esc, mobil va Glossariy sahifasi (yorug' va qorong'i)", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (err) => errors.push(err.message));
  page.on("console", (msg) => {
    if (msg.type() === "error") errors.push(msg.text());
  });
  await mockGlossaryApi(page);

  await page.goto("/topics/M01");
  const trigger = page.getByRole("button", { name: "overfitting" });
  await expect(trigger).toBeVisible();

  const beforeScrollY = await page.evaluate(() => window.scrollY);
  await trigger.click();
  const dialog = page.getByRole("dialog", { name: "Overfitting (qayta o'qitish)" });
  await expect(dialog).toBeVisible();
  expect(await page.evaluate(() => window.scrollY)).toBe(beforeScrollY);

  // Esc bilan yopiladi va fokus triggerda qoladi
  await page.keyboard.press("Escape");
  await expect(dialog).toHaveCount(0);
  await expect(trigger).toBeFocused();

  // Mobil o'lchamda ham popover ekrandan chiqmaydi va gorizontal scroll yo'q
  await page.setViewportSize({ width: 375, height: 667 });
  await page.getByRole("button", { name: "aniqlik" }).click();
  const mobileDialog = page.getByRole("dialog", { name: "Accuracy (aniqlik)" });
  await expect(mobileDialog).toBeVisible();
  const box = await mobileDialog.boundingBox();
  expect(box).not.toBeNull();
  if (!box) throw new Error("boundingBox null");
  expect(box.x).toBeGreaterThanOrEqual(0);
  expect(box.x + box.width).toBeLessThanOrEqual(375);
  const noOverflow = await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth);
  expect(noOverflow).toBe(true);

  // Qorong'i rejim va alohida Glossariy sahifasi
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.getByRole("link", { name: messages["glossary.openFull"] }).click();
  await expect(page).toHaveURL(/\/glossary$/);
  await expect(page.getByRole("heading", { name: messages["glossary.title"] })).toBeVisible();

  await page.getByRole("button", { name: messages["theme.label"] }).click();
  await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");

  await page.getByRole("searchbox", { name: messages["glossary.searchLabel"] }).fill("shovqin");
  await expect(page.getByText("Overfitting (qayta o'qitish)")).toBeVisible();
  await expect(page.getByText("Accuracy (aniqlik)")).toHaveCount(0);

  expect(errors).toEqual([]);
});

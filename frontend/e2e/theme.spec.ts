import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** NFR-13, NFR-15 (#262, #346): dark rejim (C palitrasi) almashtirgich menyusi ishlaydi va qayta yuklashda saqlanadi. */
test("UI-02b / UI-06: mavzu menyusi (Tizim / Yorug' / Qorong'i) saqlanadi va C palitrasi qo'llanadi", async ({
  page,
}) => {
  await page.route("**/api/auth/me", (route) =>
    route.fulfill({ status: 403, contentType: "application/json", body: JSON.stringify({ detail: "x" }) }),
  );
  await page.goto("/login");

  const themeBtn = page.getByRole("button", { name: messages["theme.label"] });

  await themeBtn.click();
  await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(page.locator("body")).toHaveCSS("background-color", "rgb(15, 23, 42)");

  // Qayta yuklashda tanlov saqlanadi (theme-init.js — miltillashsiz)
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await themeBtn.click();
  await expect(
    page.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }),
  ).toHaveAttribute("aria-checked", "true");

  await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.light"]) }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await expect(page.locator("body")).toHaveCSS("background-color", "rgb(247, 245, 240)");

  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");

  await themeBtn.click();
  await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.system"]) }).click();
  await expect(page.locator("html")).not.toHaveAttribute("data-theme");
});

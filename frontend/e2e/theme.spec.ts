import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** NFR-13, NFR-15 (#262): dark rejim (C palitrasi) almashtirgichi ishlaydi va qayta yuklashda saqlanadi. */
test("UI-02b: mavzu almashtirgich (Tizim / Yorug' / Qorong'i) saqlanadi va C palitrasi qo'llanadi", async ({
  page,
}) => {
  await page.route("**/api/auth/me", (route) =>
    route.fulfill({ status: 403, contentType: "application/json", body: JSON.stringify({ detail: "x" }) }),
  );
  await page.goto("/login");

  const darkBtn = page.getByRole("button", { name: messages["theme.dark"] });
  const lightBtn = page.getByRole("button", { name: messages["theme.light"] });
  const sysBtn = page.getByRole("button", { name: messages["theme.system"] });

  await darkBtn.click();
  await expect(darkBtn).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(page.locator("body")).toHaveCSS("background-color", "rgb(15, 23, 42)");

  // Qayta yuklashda tanlov saqlanadi (theme-init.js — miltillashsiz)
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(page.getByRole("button", { name: messages["theme.dark"] })).toHaveAttribute("aria-pressed", "true");

  await lightBtn.click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await expect(page.locator("body")).toHaveCSS("background-color", "rgb(247, 245, 240)");

  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");

  await sysBtn.click();
  await expect(page.locator("html")).not.toHaveAttribute("data-theme");
});

import { expect, test, type Route } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** AUTH-09 (#366): profil sahifasi — ma'lumot tahrirlash, rasm yuklash, yuqori panelda avatar (yorug'/qorong'i). */

const ONE_PIXEL_PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==",
  "base64",
);

test("AUTH-09: foydalanuvchi profilni ochadi, bio/email/telefonni saqlaydi va rasm yuklaydi (yorug' va qorong'i rejim)", async ({
  page,
}) => {
  let profile = {
    bio: "Boshlang'ich bio",
    email: "",
    phone: "",
    photo_url: null as string | null,
  };
  const uploadedPhotoUrl = "/api/profile-photos/e2etoken1234567890123456789012345678";

  await page
    .context()
    .addCookies([{ name: "csrftoken", value: "e2e-profile", url: "http://localhost:4173" }]);

  await page.route("**/ws/**", (route) => route.abort());
  await page.route("**/api/**", async (route: Route) => {
    const req = route.request();
    const url = new URL(req.url());
    const key = `${req.method()} ${url.pathname}`;
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });

    if (key === "GET /api/auth/me") {
      return json(200, {
        hemis_id: "300000000001",
        full_name: "Aliyev Vali",
        role: "student",
        direction: 1,
        must_change_password: false,
        photo_url: profile.photo_url,
      });
    }
    if (key === "GET /api/directions") {
      return json(200, [{ id: 1, name: "Sun'iy intellekt" }]);
    }
    if (key === "GET /api/me/membership") {
      return json(200, { membership: null });
    }
    if (key === "GET /api/me/announcements") {
      return json(200, { announcements: [] });
    }
    if (key === "GET /api/me/profile") {
      return json(200, profile);
    }
    if (key === "PATCH /api/me/profile") {
      const patch = req.postDataJSON() as Partial<typeof profile>;
      profile = {
        ...profile,
        bio: patch.bio ?? profile.bio,
        email: patch.email ?? profile.email,
        phone: (patch.phone ?? profile.phone).replace(/[ -()]/g, ""),
      };
      return json(200, profile);
    }
    if (key === "PUT /api/me/profile/photo") {
      profile = { ...profile, photo_url: uploadedPhotoUrl };
      return json(200, profile);
    }
    if (key === "DELETE /api/me/profile/photo") {
      profile = { ...profile, photo_url: null };
      return route.fulfill({ status: 204 });
    }
    if (key === `GET ${uploadedPhotoUrl}`) {
      return route.fulfill({ status: 200, contentType: "image/png", body: ONE_PIXEL_PNG });
    }
    return json(404, {});
  });

  await page.goto("/");

  // Avatar menyusidan Profil sahifasiga o'tish (yorug' rejim)
  await page.getByRole("button", { name: messages["header.userMenu"] }).click();
  await page.getByRole("menuitem", { name: messages["header.profile"] }).click();
  await expect(page).toHaveURL(/\/profile$/);
  await expect(page.getByRole("heading", { level: 1, name: messages["profile.title"] })).toBeVisible();
  await expect(page.getByText("Sun'iy intellekt")).toBeVisible();

  // Bio, email, telefonni tahrirlash va saqlash
  const detailsRegion = page.getByRole("region", { name: messages["profile.detailsTitle"] });
  await detailsRegion.getByLabel(messages["profile.bio"]).fill("Machine Learning ishqibozi");
  await detailsRegion.getByLabel(messages["profile.email"]).fill("vali@example.com");
  await detailsRegion.getByLabel(messages["profile.phone"]).fill("+998 90 123 45 67");
  await detailsRegion.getByRole("button", { name: messages["profile.save"] }).click();
  await expect(detailsRegion.getByRole("status")).toContainText(messages["profile.saved"]);
  await expect(detailsRegion.getByLabel(messages["profile.phone"])).toHaveValue("+998901234567");

  // Rasm tanlash -> oldindan ko'rish -> yuklash -> yuqori panelda avatar ko'rinishi
  const photoRegion = page.getByRole("region", { name: messages["profile.photoTitle"] });
  await photoRegion.getByLabel(messages["profile.photoLabel"]).setInputFiles({
    name: "avatar.png",
    mimeType: "image/png",
    buffer: ONE_PIXEL_PNG,
  });
  await expect(photoRegion.getByText(messages["profile.photoPreview"])).toBeVisible();
  await photoRegion.getByRole("button", { name: messages["profile.photoUpload"] }).click();
  await expect(photoRegion.getByRole("status")).toContainText(messages["profile.photoSaved"]);

  const headerImg = page.locator(".header-avatar-btn img");
  await expect(headerImg).toBeVisible();
  await expect(headerImg).toHaveAttribute("src", uploadedPhotoUrl);

  // Qorong'i rejimda ham sahifa va avatar to'g'ri ko'rinadi
  await page.getByRole("button", { name: messages["theme.label"] }).click();
  await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(headerImg).toBeVisible();
  await expect(page.getByRole("heading", { level: 1, name: messages["profile.title"] })).toBeVisible();
});

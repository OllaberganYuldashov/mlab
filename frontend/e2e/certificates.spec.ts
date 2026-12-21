import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

const TOKEN = "AbCdEfGhIjKlMnOpQrStUvWxYz012345";

const STUDENT = {
  hemis_id: "300000000001",
  full_name: "Aliyev Vali",
  role: "student",
  direction: 1,
  must_change_password: false,
};

const json = (body: unknown, status = 200) => ({
  status,
  contentType: "application/json",
  body: JSON.stringify(body),
});

/** GRD-06 (#308): mehmon QR havolasi orqali haqiqiy va bekor qilingan sertifikatni yorug' va qorong'i rejimda tekshiradi. */
for (const scheme of ["light", "dark"] as const) {
  test(`GRD-06 (${scheme}): mehmon /verify sahifasida sertifikat holatini ko'radi`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: scheme });
    let revoked = false;
    await page.route("**/api/**", (route) => {
      const path = new URL(route.request().url()).pathname;
      if (path === "/api/auth/me") return route.fulfill(json({ detail: "x" }, 401));
      if (path === `/api/certificates/verify/${TOKEN}`)
        return route.fulfill(
          json({
            status: revoked ? "revoked" : "valid",
            number: "MLAB-2026-0001",
            full_name: "Aliyev Vali",
            course: "Machine Learning",
            instructor: "Karimova Dilnoza",
            issued_at: "2026-12-08T05:00:00Z",
            revoked_at: revoked ? "2026-12-09T07:30:00Z" : null,
          }),
        );
      return route.fulfill(json({}, 404));
    });

    await page.goto(`/verify/${TOKEN}`);
    await expect(page.getByRole("heading", { name: messages["cert.verify.title"] })).toBeVisible();
    await expect(page.getByText(messages["cert.verify.valid"])).toBeVisible();
    await expect(page.getByText("Karimova Dilnoza")).toBeVisible();

    revoked = true;
    await page.reload();
    await expect(
      page.getByText(messages["cert.verify.revoked"].replace("{time}", "09.12.2026 12:30")),
    ).toBeVisible();

    await page.goto("/verify/notatoken");
    await expect(page.getByRole("alert")).toContainText(messages["cert.verify.notFound"]);
  });
}

/** GRD-05 (#308): talaba "Mening ballarim" sahifasida sertifikatini ko'radi va PDF havolasini oladi. */
test("GRD-05: talaba sertifikat PDF va tekshirish havolasini ko'radi", async ({ page }) => {
  await page.route("**/api/**", (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === "/api/auth/me") return route.fulfill(json(STUDENT));
    if (path === "/api/me/announcements") return route.fulfill(json({ announcements: [] }));
    if (path === "/api/me/activity") return route.fulfill({ status: 204 });
    if (path === "/api/auth/csrf") return route.fulfill(json({ csrfToken: "e2e" }));
    if (path === "/api/me/score") return route.fulfill(json({}, 404));
    if (path === "/api/me/certificates")
      return route.fulfill(
        json([
          {
            number: "MLAB-2026-0001",
            course: "Machine Learning",
            score: "92.00",
            issued_at: "2026-12-08T05:00:00Z",
            revoked: false,
            pdf_url: "/api/me/certificates/MLAB-2026-0001.pdf",
            verify_url: `http://localhost:4173/verify/${TOKEN}`,
          },
        ]),
      );
    return route.fulfill(json({}, 404));
  });

  await page.goto("/my-scores");
  const section = page.getByRole("region", { name: messages["cert.mine.title"] });
  await expect(section).toBeVisible();
  await expect(section.getByRole("link", { name: messages["cert.mine.download"] })).toHaveAttribute(
    "href",
    "/api/me/certificates/MLAB-2026-0001.pdf",
  );
  await expect(section.getByRole("link", { name: messages["cert.mine.verify"] })).toHaveAttribute(
    "href",
    `/verify/${TOKEN}`,
  );
});

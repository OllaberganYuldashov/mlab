/// <reference lib="dom" />
import { expect, test, type Page } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/**
 * NFR-15 (#591, D-17, #540 F7): 375 px mobil ekran kengligida `/datasets`, `/profile`, `/glossary`
 * sahifalarida gorizontal toshish yo'qligi (scrollWidth <= innerWidth) va ixcham header menyusi.
 */

const STUDENT = {
  hemis_id: "300000000001",
  full_name: "Abdurahmonov Muhammadali",
  role: "student",
  direction: 1,
  must_change_password: false,
  photo_url: null,
};

const DATASETS = [
  {
    name: "iris",
    title: "Iris gullari",
    description: "Klassifikatsiya uchun 150 ta o'lchovli klassik to'plam.",
    source_url: "https://archive.ics.uci.edu/dataset/53/iris",
    license: "CC-BY-4.0",
    license_url: "https://creativecommons.org/licenses/by/4.0/",
    rows: 150,
    columns: ["sepal_length", "sepal_width", "petal_length", "petal_width", "species"],
    size: 3858,
  },
  {
    name: "wine",
    title: "Vino kimyoviy tarkibi",
    description: "178 ta namuna va 13 kimyoviy belgi.",
    source_url: "https://archive.ics.uci.edu/dataset/109/wine",
    license: "CC-BY-4.0",
    license_url: "https://creativecommons.org/licenses/by/4.0/",
    rows: 178,
    columns: ["alcohol", "malic_acid", "magnesium", "flavanoids", "proline", "cultivar"],
    size: 10900,
  },
  {
    name: "breast_cancer",
    title: "Wisconsin ko'krak saratoni diagnostikasi",
    description: "569 ta namuna va 30 ta hujayra yadrosi belgisi.",
    source_url: "https://archive.ics.uci.edu/dataset/17/breast+cancer+wisconsin+diagnostic",
    license: "CC-BY-4.0",
    license_url: "https://creativecommons.org/licenses/by/4.0/",
    rows: 569,
    columns: ["mean_radius", "mean_texture", "mean_perimeter", "mean_area", "worst_radius", "diagnosis"],
    size: 125000,
  },
  {
    name: "digits",
    title: "Qo'lda yozilgan raqamlar (8×8)",
    description: "1797 ta 8×8 kulrang tasvir.",
    source_url: "https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits",
    license: "CC-BY-4.0",
    license_url: "https://creativecommons.org/licenses/by/4.0/",
    rows: 1797,
    columns: ["p0", "p2", "p3", "p4", "p5", "p60", "p61", "digit"],
    size: 264964,
  },
];

const GLOSSARY = [
  {
    slug: "random-forest",
    term: "Random Forest (tasodifiy o'rmon)",
    definition: "Ko'plab qarorlar daraxtini birlashtiruvchi ansambl modeli.",
    example: "RandomForestClassifier(n_estimators=100) bilan klassifikatsiya qilish.",
    topics: ["M08", "M09"],
  },
  {
    slug: "mlp",
    term: "Ko'p qatlamli perseptron (MLP)",
    definition: "To'liq bog'langan yashirin qatlamli neyron tarmoq.",
    example: "MLPClassifier(hidden_layer_sizes=(64,)) — bitta 64 neyronli yashirin qatlam.",
    topics: ["M13"],
  },
  {
    slug: "pipeline",
    term: "Pipeline (konveyer)",
    definition: "Oldindan ishlov berish va modelni bitta obyektda birlashtirish.",
    example: "make_pipeline(StandardScaler(), LogisticRegression())",
    topics: ["M06", "M07"],
  },
];

const XP = {
  total: 145,
  today: 35,
  daily_cap: 200,
  remaining_today: 165,
  level: 2,
  title: "Data Explorer",
  level_xp: 100,
  next_level_xp: 250,
  badges: [
    {
      code: "first_lab",
      name: "Birinchi laboratoriya",
      condition: "Birinchi amaliy topshiriqni muvaffaqiyatli topshiring",
      awarded_at: "2026-12-05T10:00:00Z",
    },
    {
      code: "streak_3_weeks",
      name: "Barqaror o'sish",
      condition: "Ketma-ket 3 hafta davomida faol ishlang",
      awarded_at: null,
    },
  ],
};

async function installMocks(page: Page) {
  await page
    .context()
    .addCookies([{ name: "csrftoken", value: "e2e-mobile-375", url: "http://localhost:4173" }]);
  await page.routeWebSocket("**/ws/**", (ws) => ws.close());
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const path = new URL(req.url()).pathname;
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });

    if (path === "/api/auth/me") return json(200, STUDENT);
    if (path === "/api/auth/csrf") return json(200, { csrfToken: "e2e-mobile-375" });
    if (path === "/api/directions") return json(200, [{ id: 1, name: "Sun'iy intellekt va ma'lumotlar ilmi" }]);
    if (path === "/api/me/announcements") return json(200, { announcements: [] });
    if (path === "/api/me/xp") return json(200, XP);
    if (path === "/api/me/gamification") return json(200, { hide_from_leaderboard: false });
    if (path === "/api/me/profile") {
      return json(200, {
        bio: "Machine Learning, scikit-learn va ma'lumotlarni tahlil qilish bilan shug'ullanaman.",
        email: "abdurahmonov.muhammadali.student@university.example.uz",
        phone: "+998901234567",
        photo_url: null,
      });
    }
    if (path === "/api/me/presence" || path === "/api/me/activity") {
      return route.fulfill({ status: 204 });
    }
    if (path === "/api/me/live-count") return json(200, { count: 0, students: [] });
    if (path === "/api/datasets") return json(200, DATASETS);
    if (path === "/api/course/glossary") return json(200, { terms: GLOSSARY });
    return json(404, {});
  });
}

async function expectNoHorizontalOverflow(page: Page, label: string) {
  const metrics = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
  }));
  expect(
    metrics.scrollWidth,
    `${label}: gorizontal toshish (scrollWidth=${metrics.scrollWidth} > innerWidth=${metrics.innerWidth})`,
  ).toBeLessThanOrEqual(metrics.innerWidth);
}

test("NFR-15 (#591): 375 px da /datasets, /profile, /glossary toshmaydi va header menyusi klaviaturada ishlaydi", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (err) => errors.push(err.message));

  await installMocks(page);
  await page.setViewportSize({ width: 375, height: 812 });

  // 1. /datasets: barcha 4 ta dataset, keng jadval scroll-x ichida, uzun URL o'raladi
  await page.goto("/datasets");
  await expect(page.getByRole("heading", { level: 1, name: messages["datasets.title"] })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Qo'lda yozilgan raqamlar (8×8)" })).toBeVisible();
  await expectNoHorizontalOverflow(page, "/datasets");

  // Ixcham mobil header menyusi: yopiq holatda nav ko'rinmaydi, klaviatura (Enter) bilan ochiladi, Escape bilan yopiladi
  const nav = page.locator("#site-main-nav");
  const menuBtn = page.locator("button[aria-controls='site-main-nav']");
  await expect(menuBtn).toBeVisible();
  await expect(menuBtn).toHaveAttribute("aria-label", messages["header.menuOpen"]);
  await expect(menuBtn).toHaveAttribute("aria-expanded", "false");
  await expect(nav).toBeHidden();

  await menuBtn.focus();
  await page.keyboard.press("Enter");
  await expect(menuBtn).toHaveAttribute("aria-expanded", "true");
  await expect(menuBtn).toHaveAttribute("aria-label", messages["header.menuClose"]);
  await expect(nav).toBeVisible();
  await expect(nav.getByRole("link", { name: messages["nav.glossary"] })).toBeVisible();
  await expectNoHorizontalOverflow(page, "/datasets (menu open)");

  await page.keyboard.press("Escape");
  await expect(nav).toBeHidden();
  await expect(menuBtn).toHaveAttribute("aria-expanded", "false");
  await expect(menuBtn).toBeFocused();

  // Menyu orqali /glossary sahifasiga o'tish va menyu avtomatik yopilishi
  await menuBtn.click();
  await expect(nav).toBeVisible();
  await nav.getByRole("link", { name: messages["nav.glossary"] }).click();
  await expect(page).toHaveURL(/\/glossary$/);
  await expect(page.getByRole("heading", { level: 1, name: messages["glossary.title"] })).toBeVisible();
  await expect(page.getByText("Random Forest (tasodifiy o'rmon)")).toBeVisible();
  await expect(nav).toBeHidden();
  await expectNoHorizontalOverflow(page, "/glossary");

  // 3. /profile: profil, nishonlar, maxfiylik, fayl tanlagich va forma
  await page.goto("/profile");
  await expect(page.getByRole("heading", { level: 1, name: messages["profile.title"] })).toBeVisible();
  await expect(page.getByText("Birinchi laboratoriya")).toBeVisible();
  await expectNoHorizontalOverflow(page, "/profile");

  // Desktop (1280 px): menyu tugmasi yashirin, navigatsiya ochiq ko'rinadi
  await page.setViewportSize({ width: 1280, height: 768 });
  await expect(menuBtn).toBeHidden();
  await expect(nav).toBeVisible();

  expect(errors).toEqual([]);
});

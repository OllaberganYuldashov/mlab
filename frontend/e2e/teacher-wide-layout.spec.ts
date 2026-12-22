import { expect, test, type Page } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/**
 * NFR-15, GRD-04, ACC-02 (#583, D-02):
 * O'qituvchi sahifalarida 1920×1080 da keng konteyner (90rem), ichki aylantirishsiz 22 mavzu jadvali,
 * sticky sarlavha/birinchi ustun, ixcham guruh sarlavhasi va jurnalda barcha A01..A15 ustunlari.
 */
test.use({ viewport: { width: 1920, height: 1080 } });

const TOPICS_22 = Array.from({ length: 22 }, (_, i) => {
  const n = i + 1;
  const code = `M${String(n).padStart(2, "0")}`;
  return {
    topic: { code, title: `Mavzu ${n} — Mashinali o'qitish`, order: n },
    mode: n <= 2 ? "open_now" : "closed",
    proctored: false,
    state:
      n <= 2
        ? { status: "open", opens_at: "2026-12-01T05:00:00Z", closes_at: null }
        : { status: "closed", opens_at: null, closes_at: null },
  };
});

const A_COLUMNS = Array.from({ length: 15 }, (_, i) => {
  const code = `A${String(i + 1).padStart(2, "0")}`;
  const topic = `M${String(i + 2).padStart(2, "0")}`;
  return {
    key: code,
    assignment: code,
    kind: "lab",
    topic,
    title: `Amaliy ish ${code}`,
  };
});

const GRADEBOOK_ROWS = Array.from({ length: 12 }, (_, i) => {
  const id = 100 + i;
  const cells: Record<string, { score: string; status: string; late: boolean }> = {};
  for (const col of A_COLUMNS) {
    cells[col.key] = { score: String(80 + ((i + Number(col.assignment.slice(1))) % 20)) + ".00", status: "graded", late: false };
  }
  return {
    student: {
      id,
      full_name: `Talaba ${i + 1} Namuna`,
      hemis_id: `90000000${String(id).padStart(4, "0")}`,
    },
    cells,
    components: { practical: "36.00", independent: "22.00", knowledge: "20.00", activity: "9.00" },
    recommended: "87.00",
    total: "87.00",
    confirmed: i % 2 === 0,
    certificate_warning: null,
  };
});

async function mockTeacherApi(page: Page) {
  await page.context().addCookies([
    { name: "csrftoken", value: "e2e", url: "http://localhost:4173" },
  ]);
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    const key = `${req.method()} ${url.pathname}`;

    if (key === "GET /api/auth/csrf") return json(200, { csrfToken: "e2e" });
    if (key === "GET /api/auth/me") {
      return json(200, {
        hemis_id: "900000000002",
        full_name: "Ustoz Demo",
        role: "instructor",
        direction: null,
        must_change_password: false,
        photo_url: null,
      });
    }
    if (key === "GET /api/me/live-count") return json(200, { count: 0, students: [] });
    if (key === "GET /api/me/xp") return json(200, { xp: 0, level: 1, next_level_xp: 100 });
    if (url.pathname.startsWith("/api/activity/")) return json(204, {});

    const section = {
      id: 5,
      name: "ML-21 (Kunduzgi)",
      direction: 1,
      capacity: 40,
      join_enabled: true,
      approved_count: 26,
      has_join_token: false,
    };
    if (key === "GET /api/sections") return json(200, { results: [section] });
    if (key === "GET /api/sections/5") return json(200, section);
    if (key === "GET /api/sections/5/windows") {
      return json(200, { server_time: "2026-12-10T09:00:00Z", windows: TOPICS_22 });
    }
    if (key === "GET /api/sections/5/deadlines") return json(200, { deadlines: [] });
    if (key === "GET /api/sections/5/members") {
      return json(200, {
        results: GRADEBOOK_ROWS.slice(0, 3).map((r, idx) => ({
          id: idx + 1,
          status: "approved",
          student: r.student,
        })),
      });
    }
    if (key === "GET /api/sections/5/gradebook") {
      return json(200, {
        columns: A_COLUMNS,
        count: GRADEBOOK_ROWS.length,
        page: 1,
        num_pages: 1,
        results: GRADEBOOK_ROWS,
      });
    }
    return json(200, {});
  });
}

test("NFR-15, ACC-02: /sections/5/windows 1920×1080 keng layout va 22 mavzu ichki scrollsiz", async ({
  page,
}) => {
  await mockTeacherApi(page);
  await page.goto("/sections/5/windows");

  const main = page.locator("main.app.app-wide");
  await expect(main).toBeVisible();
  const mainBox = await main.boundingBox();
  expect(mainBox).not.toBeNull();
  if (!mainBox) throw new Error("mainBox missing");
  expect(mainBox.width).toBeGreaterThan(1200);

  // Ixcham sarlavha: nom, talaba soni va Jonli panel bitta qatorda, tablar ostida
  const header = page.locator("header.card.section-header.section-header-compact");
  await expect(header).toBeVisible();
  const h1Box = await header.getByRole("heading", { name: "ML-21 (Kunduzgi)" }).boundingBox();
  const countBox = await header.locator(".section-header-count").boundingBox();
  const monitorBox = await header.getByRole("link", { name: messages["monitor.open"] }).boundingBox();
  const rowBox = await header.locator(".section-header-row").boundingBox();
  const tabsBox = await header.getByRole("tablist").boundingBox();

  expect(h1Box).not.toBeNull();
  expect(countBox).not.toBeNull();
  expect(monitorBox).not.toBeNull();
  expect(rowBox).not.toBeNull();
  expect(tabsBox).not.toBeNull();
  if (!h1Box || !countBox || !monitorBox || !rowBox || !tabsBox) {
    throw new Error("section header bounding boxes missing");
  }
  expect(Math.abs(h1Box.y - monitorBox.y)).toBeLessThan(24);
  expect(Math.abs(h1Box.y - countBox.y)).toBeLessThan(24);
  expect(tabsBox.y).toBeGreaterThanOrEqual(rowBox.y + rowBox.height - 2);

  // 22 mavzu hammasi jadvalda, ichki vertikal aylantirish yo'q va har qatorda bitta Sozlash tugmasi
  const wrap = page.locator(".compact-table-wrap").first();
  await expect(wrap.locator("tbody tr")).toHaveCount(22);
  await expect(wrap.getByRole("button", { name: messages["windows.configure"] })).toHaveCount(22);
  await expect(wrap.getByText("M01 Mavzu 1 — Mashinali o'qitish")).toBeVisible();
  await expect(wrap.getByText("M22 Mavzu 22 — Mashinali o'qitish")).toBeVisible();

  const metrics = await wrap.evaluate((el) => {
    const cs = getComputedStyle(el);
    const theadTh = el.querySelector("thead th");
    const firstCol = el.querySelector("tbody th:first-child");
    const headStyle = theadTh ? getComputedStyle(theadTh) : null;
    const colStyle = firstCol ? getComputedStyle(firstCol) : null;
    return {
      maxHeight: cs.maxHeight,
      scrollHeight: el.scrollHeight,
      clientHeight: el.clientHeight,
      headPosition: headStyle?.position,
      headTop: headStyle?.top,
      colPosition: colStyle?.position,
      colLeft: colStyle?.left,
      colBg: colStyle?.backgroundColor,
    };
  });

  expect(metrics.maxHeight).toBe("none");
  expect(metrics.scrollHeight).toBeLessThanOrEqual(metrics.clientHeight);
  expect(metrics.headPosition).toBe("sticky");
  expect(metrics.headTop).toBe("0px");
  expect(metrics.colPosition).toBe("sticky");
  expect(metrics.colLeft).toBe("0px");
  expect(metrics.colBg).not.toBe("rgba(0, 0, 0, 0)");
});

test("NFR-15, GRD-04: /sections/5/gradebook 1920×1080 keng layout, barcha A01..A15 ustunlari va qorong'i rejim", async ({
  page,
}) => {
  await mockTeacherApi(page);
  await page.goto("/sections/5/gradebook");

  const main = page.locator("main.app.app-wide");
  await expect(main).toBeVisible();
  const mainBox = await main.boundingBox();
  expect(mainBox).not.toBeNull();
  if (!mainBox) throw new Error("mainBox missing");
  expect(mainBox.width).toBeGreaterThan(1200);

  const wrap = page.locator(".compact-table-wrap").first();
  await expect(wrap.locator("tbody tr")).toHaveCount(12);

  // Barcha A01..A15 ustun sarlavhalari ko'rinadi
  for (const col of A_COLUMNS) {
    await expect(wrap.locator("thead th", { hasText: new RegExp(`^${col.assignment}$`) })).toBeVisible();
  }

  const lightCheck = await wrap.evaluate((el) => {
    const firstCell = el.querySelector("tbody th:first-child");
    const cs = firstCell ? getComputedStyle(firstCell) : null;
    return {
      maxHeight: getComputedStyle(el).maxHeight,
      scrollHeight: el.scrollHeight,
      clientHeight: el.clientHeight,
      position: cs?.position,
      left: cs?.left,
      bg: cs?.backgroundColor,
    };
  });

  expect(lightCheck.maxHeight).toBe("none");
  expect(lightCheck.scrollHeight).toBeLessThanOrEqual(lightCheck.clientHeight);
  expect(lightCheck.position).toBe("sticky");
  expect(lightCheck.left).toBe("0px");
  expect(lightCheck.bg).not.toBe("rgba(0, 0, 0, 0)");

  // Qorong'i rejimda ham sticky birinchi ustun foni shaffof emas
  await page.getByRole("button", { name: messages["theme.label"] }).click();
  await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");

  const darkBg = await wrap
    .locator("tbody th:first-child")
    .first()
    .evaluate((el) => getComputedStyle(el).backgroundColor);
  expect(darkBg).not.toBe("rgba(0, 0, 0, 0)");
  expect(darkBg).not.toBe(lightCheck.bg);
});

test("NFR-15: /reports sahifasi keng konteyner ishlatadi", async ({ page }) => {
  await mockTeacherApi(page);
  await page.goto("/reports");

  const main = page.locator("main.app.app-wide");
  await expect(main).toBeVisible();
  const box = await main.boundingBox();
  expect(box).not.toBeNull();
  if (!box) throw new Error("box missing");
  expect(box.width).toBeGreaterThan(1200);
});

import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** UI-03 (#246; LAB-07, MON-01, MON-02, NFR-12, NFR-13): laboratoriya va jonli panel maketi (1280 va 1920 px). */

const VIEWPORTS = [
  { width: 1280, height: 768 },
  { width: 1920, height: 1080 },
] as const;

const STUDENT = {
  hemis_id: "123456789012",
  full_name: "Abdullayev Sardorbek",
  role: "student",
  direction: 1,
  must_change_password: false,
};

const TEACHER = {
  hemis_id: "100000000001",
  full_name: "Ustoz Karimov",
  role: "instructor",
  direction: null,
  must_change_password: false,
};

const ASSIGNMENT = {
  code: "A01",
  title: "Pandas bilan ma'lumotlarni tozalash",
  level: "basic",
  statement: "`iris` jadvalidagi bo'sh qiymatlarni to'ldiring.\n```python\ndf = mlab.load('iris')\nprint(df.head())\n```",
  params: { dataset: "iris", column: "sepal_length" },
  steps: [
    {
      key: "load",
      title: "Yuklash",
      points: 40,
      visible_test: "def test_loaded(ns, params): assert True",
    },
    {
      key: "clean",
      title: "Tozalash",
      points: 60,
      visible_test: null,
    },
  ],
  has_challenge: false,
  challenge: null,
};

for (const viewport of VIEWPORTS) {
  test(`UI-03 laboratoriya ${viewport.width}×${viewport.height}: uch ustun, aniq tugmalar, scroll yo'q`, async ({
    page,
  }) => {
    await page.setViewportSize(viewport);
    await page.context().addCookies([
      { name: "csrftoken", value: "e2e", url: "http://localhost:4173" },
    ]);
    await page.route("**/api/**", async (route) => {
      const req = route.request();
      const url = new URL(req.url());
      const json = (status: number, body: unknown) =>
        route.fulfill({
          status,
          contentType: "application/json",
          body: JSON.stringify(body),
        });
      const key = `${req.method()} ${url.pathname}`;
      if (key === "GET /api/auth/me") return json(200, STUDENT);
      if (key === "GET /api/labs/M01/work")
        return json(200, {
          version: 1,
          notebook: {
            format: 1,
            cells: [
              { id: "c1", type: "code", source: "import pandas as pd\nprint('ok')" },
            ],
          },
          saved_at: "2026-12-03T06:00:00Z",
          policy: "on_time",
          paste_limit: 200,
          proctored: false,
        });
      if (key === "GET /api/course/topics")
        return json(200, {
          course: { slug: "ml", title: "ML" },
          topics: [
            {
              code: "M01",
              title: "ML asoslari",
              order: 1,
              steps: 1,
              questions: 0,
              lab: { status: "open", opens_at: null, closes_at: null },
            },
          ],
        });
      if (key === "GET /api/labs/M01/assignment") return json(200, ASSIGNMENT);
      if (key === "GET /api/labs/M01/submissions")
        return json(200, { best_final_score: "85.00", submissions: [] });
      if (key === "GET /api/labs/M01/help")
        return json(200, { requested_at: null, seen_at: null });
      if (key === "GET /api/labs/M01/messages")
        return json(200, { messages: [] });
      if (key === "GET /api/me/announcements")
        return json(200, { announcements: [] });
      if (key === "POST /api/labs/M01/activity") return json(200, { ok: true });
      return json(200, {});
    });

    await page.goto("/labs/M01");

    const task = page.getByRole("region", {
      name: messages["lab.task.title"],
      exact: true,
    });
    const main = page.getByRole("region", { name: messages["lab.notebook"] });
    const tutor = page.getByRole("region", {
      name: messages["lab.tutor.title"],
    });
    await expect(task).toBeVisible();
    await expect(main).toBeVisible();
    await expect(tutor).toBeVisible();

    // Uch ustun yonma-yon (chap -> o'rta -> o'ng).
    const taskBox = await task.boundingBox();
    const mainBox = await main.boundingBox();
    const tutorBox = await tutor.boundingBox();
    expect(taskBox && mainBox && tutorBox).toBeTruthy();
    expect((taskBox?.x ?? 0) + (taskBox?.width ?? 0)).toBeLessThanOrEqual(
      (mainBox?.x ?? 0) + 1,
    );
    expect((mainBox?.x ?? 0) + (mainBox?.width ?? 0)).toBeLessThanOrEqual(
      (tutorBox?.x ?? 0) + 1,
    );

    // Uch asosiy amal sticky panelda alohida uslublarda ajralgan va birinchi ekranda ko'rinadi (D-01, D-19, #580).
    const toolbar = page.getByRole("toolbar", {
      name: messages["lab.actions.toolbar"],
    });
    await expect(toolbar).toBeVisible();
    await expect(toolbar).toBeInViewport();
    await expect(page.getByTestId("kernel-status")).toBeVisible();

    const checkBtn = page.getByRole("button", { name: messages["lab.check.button"] });
    const submitBtn = page.getByRole("button", { name: messages["lab.submit.button"] });
    const helpBtn = page.getByRole("button", { name: messages["lab.help.ask"] });
    await expect(checkBtn).toHaveClass(/btn-secondary/);
    await expect(submitBtn).toHaveClass(/btn-primary/);
    await expect(helpBtn).toHaveClass(/btn-help/);
    await expect(checkBtn).toBeInViewport();
    await expect(submitBtn).toBeInViewport();

    // Variant B (#580): chap panel tablari (Topshiriq / Izohlar / Urinishlar)
    await page.getByRole("tab", { name: new RegExp(messages["lab.tabs.attempts"]) }).click();
    await expect(page.getByText("Eng yuqori rasmiy ball: 85.00")).toBeVisible();
    await page.getByRole("tab", { name: new RegExp(messages["lab.tabs.task"]) }).click();
    await expect(page.getByRole("heading", { name: "A01. Pandas bilan ma'lumotlarni tozalash" })).toBeVisible();

    // UI-10 (#351): kodni katakka qo'yish, kenglik o'zgartirgich va qorong'i rejim
    await page.getByRole("button", { name: messages["lab.task.insertCode"] }).click();
    await expect(page.getByRole("region", { name: "Kod katagi 2" })).toBeVisible();
    const resizer = page.getByRole("separator", { name: messages["lab.task.resize"] });
    await expect(resizer).toBeVisible();
    await resizer.focus();
    await page.keyboard.press("ArrowRight");
    await expect(resizer).toHaveAttribute("aria-valuenow", "314");

    // Chap va o'ng panellarni yig'ish kod yozish maydonini kengaytiradi.
    const widthOpen = (await main.boundingBox())?.width ?? 0;
    await page.getByRole("button", { name: `« ${messages["lab.panel.collapseTask"]}` }).click();
    await expect(task).toHaveCount(0);
    const widthNoTask = (await main.boundingBox())?.width ?? 0;
    expect(widthNoTask).toBeGreaterThan(widthOpen + 200);

    await page.getByRole("button", { name: `${messages["lab.panel.collapseTutor"]} »` }).click();
    await expect(tutor).toHaveCount(0);
    const widthFull = (await main.boundingBox())?.width ?? 0;
    expect(widthFull).toBeGreaterThan(widthNoTask + 150);

    await page.getByRole("button", { name: `» ${messages["lab.panel.expandTask"]}` }).click();
    await page.getByRole("button", { name: `« ${messages["lab.panel.expandTutor"]}` }).click();
    await expect(task).toBeVisible();
    await expect(tutor).toBeVisible();

    await page.getByRole("button", { name: messages["theme.label"] }).click();
    await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }).click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");

    // Gorizontal scroll yo'q.
    expect(
      await page.evaluate("document.documentElement.scrollWidth"),
    ).toBeLessThanOrEqual(viewport.width);
  });

  test(`UI-03 jonli panel ${viewport.width}×${viewport.height}: plitkalar, faol yordam navbati, grafik`, async ({
    page,
  }) => {
    await page.setViewportSize(viewport);
    await page.context().addCookies([
      { name: "csrftoken", value: "e2e", url: "http://localhost:4173" },
    ]);
    await page.route("**/api/**", async (route) => {
      const req = route.request();
      const url = new URL(req.url());
      const json = (status: number, body: unknown) =>
        route.fulfill({
          status,
          contentType: "application/json",
          body: JSON.stringify(body),
        });
      const key = `${req.method()} ${url.pathname}`;
      if (key === "GET /api/auth/me") return json(200, TEACHER);
      if (key === "GET /api/sections/5")
        return json(200, {
          id: 5,
          name: "ML-21",
          direction: 1,
          capacity: 30,
          join_enabled: true,
          approved_count: 3,
          has_join_token: false,
        });
      if (key === "GET /api/sections/5/windows")
        return json(200, {
          server_time: "2026-12-03T06:00:00Z",
          windows: [
            {
              topic: { code: "M07", title: "Logistik regressiya", order: 7 },
              mode: "open_now",
              proctored: false,
              state: { status: "open", opens_at: null, closes_at: null },
            },
          ],
        });
      if (key === "GET /api/sections/5/monitoring")
        return json(200, {
          topic: "M07",
          server_time: "2026-12-03T06:00:00Z",
          steps: [
            { key: "load", title: "Yuklash" },
            { key: "train", title: "Modelni o'qitish" },
          ],
          tiles: [
            {
              student: { id: 1, full_name: "Abdurahmonov Muhammadali" },
              color: "red",
              step: "train",
              step_since: "2026-12-03T05:50:00Z",
              errors_on_step: 4,
              last_error: "ValueError: Input contains NaN",
              ai_requests: 2,
              hints_used: 0,
              last_seen: "2026-12-03T05:59:00Z",
              help_requested_at: "2026-12-03T05:58:00Z",
              level: "A",
              variant: 1,
              attempts: 1,
              submitted: false,
            },
            {
              student: { id: 2, full_name: "Karimova Dilnoza" },
              color: "green",
              step: "train",
              step_since: "2026-12-03T05:40:00Z",
              errors_on_step: 0,
              last_error: "",
              ai_requests: 0,
              hints_used: 0,
              last_seen: "2026-12-03T05:59:00Z",
              help_requested_at: null,
              level: "B",
              variant: 2,
              attempts: 2,
              submitted: true,
            },
          ],
        });
      return json(404, {});
    });

    await page.goto("/sections/5/monitor");
    await page
      .getByRole("combobox", { name: messages["monitor.topic"] })
      .selectOption("M07");

    // Faol yordam navbati ko'zga tashlanadigan uslubda.
    const queue = page.getByRole("region", { name: /\(1\)/ });
    await expect(queue).toBeVisible();
    await expect(queue).toHaveClass(/help-queue-active/);

    // Plitkada to'liq ism title bilan va rangdan mustaqil matn.
    const studentBtn = page.getByRole("button", {
      name: "Abdurahmonov Muhammadali",
      exact: true,
    });
    await expect(studentBtn).toHaveAttribute(
      "title",
      "Abdurahmonov Muhammadali",
    );
    const tiles = page
      .getByRole("list", { name: messages["monitor.tiles"] })
      .getByRole("listitem");
    await expect(tiles.first()).toContainText(messages["monitor.help"]);
    await expect(tiles.nth(1)).toContainText(messages["monitor.color.green"]);

    // Qadamlar grafigi ko'rinadi va gorizontal scroll yo'q.
    await expect(
      page.getByRole("table", { name: messages["monitor.chart"] }),
    ).toBeVisible();
    expect(
      await page.evaluate("document.documentElement.scrollWidth"),
    ).toBeLessThanOrEqual(viewport.width);
  });
}

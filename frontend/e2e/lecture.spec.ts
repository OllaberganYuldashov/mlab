import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** CNT-02: talaba mavzular ro'yxatidan ma'ruzani ochadi, klaviatura bilan qadamlarni o'tadi va tezkor savolga javob beradi. */
test("CNT-02: ma'ruza qadamlari va tezkor savol", async ({ page }) => {
  await page.route("**/ws/**", (route) => route.abort());
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    if (path === "/api/auth/me")
      return json(200, { hemis_id: "123456789012", full_name: "Sinov Talaba", role: "student", direction: 1, must_change_password: false });
    if (path === "/api/me/membership") return json(200, { membership: null });
    if (path === "/api/course/topics")
      return json(200, {
        course: { slug: "ml", title: "Machine Learning" },
        topics: [{ code: "M01", title: "ML asoslari", order: 1, steps: 2, questions: 0, lab: null }],
      });
    if (path === "/api/course/topics/M01/lecture")
      return json(200, {
        topic: { code: "M01", title: "ML asoslari" },
        title: "ML asoslari",
        prev: null,
        next: null,
        steps: [
          { order: 1, title: "Kirish", body: "Mashinali o'qitish — **ma'lumotdan** o'rganish.", question: null },
          { order: 2, title: "Savol", body: "", question: { question: "2 + 2?", options: ["3", "4"], answer: 1, explain: "" } },
        ],
      });
    return json(404, {});
  });

  await page.goto("/");
  await page.getByRole("main").getByRole("link", { name: messages["nav.topics"] }).click();
  await page.getByRole("link", { name: "M01. ML asoslari" }).click();
  await expect(page.getByRole("heading", { name: "Kirish" })).toBeVisible();
  await page.getByRole("button", { name: messages["lecture.next"] }).focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: "Savol" })).toBeFocused();
  await page.getByRole("radio", { name: "B) 4" }).check();
  await page.getByRole("button", { name: messages["lecture.check"] }).click();
  await expect(page.getByRole("status")).toHaveText(messages["lecture.correct"]);
  await expect(page.getByText(messages["lecture.end"])).toBeVisible();
});

/** CNT-03: vizual qadam — slayder klaviatura bilan boshqariladi, MSE yangilanadi. */
test("CNT-03: interaktiv vizual qadam", async ({ page }) => {
  await page.route("**/ws/**", (route) => route.abort());
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    if (path === "/api/auth/me")
      return json(200, { hemis_id: "123456789012", full_name: "Sinov Talaba", role: "student", direction: 1, must_change_password: false });
    if (path === "/api/course/topics/M01/lecture")
      return json(200, {
        topic: { code: "M01", title: "ML" },
        title: "ML",
        prev: null,
        next: null,
        steps: [{ order: 1, title: "Vizual", body: '```visual\n{"widget": "line-fit", "points": [[0, 1], [1, 3], [2, 5]]}\n```', question: null }],
      });
    return json(404, {});
  });
  await page.goto("/topics/M01");
  const mse = page.getByTestId("mse");
  const before = await mse.textContent();
  await page.getByRole("slider", { name: /Qiyalik/ }).focus();
  await page.keyboard.press("ArrowRight");
  await expect(page.getByRole("slider", { name: "Qiyalik (w): 0.6" })).toBeVisible();
  await expect(mse).not.toHaveText(before ?? "");
  await page.getByRole("button", { name: messages["visual.lineFit.best"] }).click();
  await expect(mse).toHaveText("O'rtacha kvadrat xato (MSE): 0.00");
});

/** UI-08 (#348; CNT-02, LAB-01): "O'zing sinab ko'r" natijasi keyingi qadamga o'tib ketmaydi. */
test("UI-08 (#348): O'zing sinab ko'r natijasi faqat o'z qadamida ko'rinadi", async ({ page }) => {
  await page.route("**/ws/**", (route) => route.abort());
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    if (path === "/api/auth/me")
      return json(200, { hemis_id: "123456789012", full_name: "Sinov Talaba", role: "student", direction: 1, must_change_password: false });
    if (path === "/api/course/topics/M01/lecture")
      return json(200, {
        topic: { code: "M01", title: "ML" },
        title: "ML",
        prev: null,
        next: null,
        steps: [
          { order: 1, title: "1-qadam", body: "```python try\nprint('qadam-1-natija')\n```", question: null },
          { order: 2, title: "2-qadam", body: "```python try\nprint('qadam-2-natija')\n```", question: null },
        ],
      });
    return json(404, {});
  });

  await page.goto("/topics/M01");
  await page.getByRole("button", { name: messages["lab.run"] }).click();
  await expect(page.getByTestId("run-output")).toContainText("qadam-1-natija", { timeout: 30_000 });

  // Qorong'i rejimga o'tib keyingi qadamga o'tamiz — eski natija ko'rinmasligi shart
  await page.getByRole("button", { name: messages["theme.label"] }).click();
  await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }).click();
  await page.getByRole("button", { name: messages["lecture.next"] }).click();
  await expect(page.getByRole("heading", { name: "2-qadam" })).toBeVisible();
  await expect(page.getByTestId("run-output")).toHaveCount(0);
});

/** LAB-05 (#352): Ma'ruzalar ro'yxati va Bosh sahifada laboratoriyalar progressi (yorug' va qorong'i rejim). */
test("LAB-05 (#352): laboratoriyalar progressi va holat belgilari", async ({ page }) => {
  await page.route("**/ws/**", (route) => route.abort());
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    if (path === "/api/auth/me")
      return json(200, { hemis_id: "123456789012", full_name: "Sinov Talaba", role: "student", direction: 1, must_change_password: false });
    if (path === "/api/me/membership")
      return json(200, { membership: { status: "approved", section: "ML-21", instructor: "Ustoz" } });
    if (path === "/api/me/next-window")
      return json(200, { server_time: new Date().toISOString(), open: [], next: null });
    if (path === "/api/me/announcements") return json(200, { announcements: [] });
    if (path === "/api/me/chat") return json(200, { messages: [], chat_enabled: true });
    if (path === "/api/me/labs/progress")
      return json(200, {
        total: 15,
        completed: 3,
        submitted: 4,
        percent: 20,
        items: [
          { topic_code: "M01", assignment_code: "A01", title: "ML asoslari", status: "completed", best_score: "100.00" },
        ],
      });
    if (path === "/api/course/topics")
      return json(200, {
        course: { slug: "ml", title: "Machine Learning" },
        topics: [{ code: "M01", title: "ML asoslari", order: 1, steps: 2, questions: 0, lab: { status: "open", opens_at: null, closes_at: null } }],
      });
    return json(404, {});
  });
  await page.goto("/topics");
  await expect(page.getByText("3 / 15 bajarildi (20%)")).toBeVisible();
  await expect(page.getByText(messages["progress.status.completed"])).toBeVisible();
  await page.getByRole("button", { name: messages["theme.label"] }).click();
  await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }).click();
  await page.goto("/");
  await expect(page.getByText("3 / 15 bajarildi (20%)")).toBeVisible();
});

/** CNT-02 / NFR-13 (#586): ma'ruza qadami ?step=N da saqlanadi — F5 (reload) va brauzer Orqaga tugmasi tiklaydi. */
test("CNT-02 (#586): ma'ruza qadami ?step=N reload va goBack da tiklanadi", async ({ page }) => {
  await page.route("**/ws/**", (route) => route.abort());
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    if (path === "/api/auth/me")
      return json(200, { hemis_id: "123456789012", full_name: "Sinov Talaba", role: "student", direction: 1, must_change_password: false });
    if (path === "/api/course/topics/M01/lecture")
      return json(200, {
        topic: { code: "M01", title: "ML asoslari" },
        title: "ML asoslari",
        prev: null,
        next: null,
        steps: [
          { order: 1, title: "Birinchi qadam", body: "Kirish matni.", question: null },
          { order: 2, title: "Ikkinchi qadam", body: "Asosiy tushuncha.", question: null },
          { order: 3, title: "Uchinchi qadam", body: "Xulosa.", question: null },
        ],
      });
    return json(404, {});
  });

  await page.goto("/topics/M01");
  await expect(page.getByRole("heading", { name: "Birinchi qadam" })).toBeVisible();

  await page.getByRole("button", { name: messages["lecture.next"] }).click();
  await expect(page).toHaveURL(/\/topics\/M01\?step=2$/);
  await expect(page.getByRole("heading", { name: "Ikkinchi qadam" })).toBeVisible();

  await page.getByRole("button", { name: messages["lecture.next"] }).click();
  await expect(page).toHaveURL(/\/topics\/M01\?step=3$/);
  await expect(page.getByRole("heading", { name: "Uchinchi qadam" })).toBeVisible();

  // Brauzer Orqaga tugmasi 2-qadamga qaytaradi (popstate)
  await page.goBack();
  await expect(page).toHaveURL(/\/topics\/M01\?step=2$/);
  await expect(page.getByRole("heading", { name: "Ikkinchi qadam" })).toBeVisible();

  // F5 (reload) 2-qadamni saqlab qoladi
  await page.reload();
  await expect(page).toHaveURL(/\/topics\/M01\?step=2$/);
  await expect(page.getByRole("heading", { name: "Ikkinchi qadam" })).toBeVisible();

  // Yana Orqaga — 1-qadamga qaytadi
  await page.goBack();
  await expect(page.getByRole("heading", { name: "Birinchi qadam" })).toBeVisible();
});

import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/**
 * CNT-12, LAB-12, ACC-05, NFR-12 (#602, D-03, D-09):
 * 1. Talaba bosh sahifasida "Davom ettirish" kartasi to'g'ri ma'ruza qadami / laboratoriyaga olib boradi.
 * 2. Yuqori paneldagi "Laboratoriyalar" havolasi /labs sahifasini ochadi — holat, ball, muddat va "Ochish".
 */

const STUDENT = {
  hemis_id: "123456789012",
  full_name: "Abdullayev Sardorbek",
  role: "student",
  direction: 1,
  must_change_password: false,
};

test("CNT-12 (#602): Davom ettirish to'g'ri ma'ruza qadamiga olib boradi va Laboratoriyalar (/labs) ishlaydi", async ({
  page,
}) => {
  await page.context().addCookies([
    { name: "csrftoken", value: "e2e", url: "http://localhost:4173" },
  ]);
  await page.routeWebSocket("**/ws/**", (ws) => ws.close());
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const key = `${req.method()} ${url.pathname}`;
    const json = (status: number, body: unknown) =>
      route.fulfill({
        status,
        contentType: "application/json",
        body: JSON.stringify(body),
      });

    if (key === "GET /api/auth/me") return json(200, STUDENT);
    if (key === "GET /api/me/membership") {
      return json(200, {
        membership: {
          id: 1,
          status: "approved",
          section: "ML-21",
          section_id: 5,
          instructor: "Ustoz Karimov",
        },
      });
    }
    if (key === "GET /api/me/next-window") {
      return json(200, {
        server_time: "2026-12-22T08:00:00Z",
        open: [],
        next: {
          topic: { code: "M03", title: "Klassifikatsiya" },
          mode: "scheduled",
          proctored: false,
          state: {
            status: "upcoming",
            opens_at: "2026-12-22T12:00:00Z",
            closes_at: null,
          },
        },
      });
    }
    if (key === "GET /api/me/progress") {
      return json(200, {
        topics: [
          {
            code: "M01",
            title: "ML asoslari",
            order: 1,
            lecture: { step: 3, total: 3, completed: true },
            quiz: { attempted: true, best: 100 },
            lab: { status: "submitted", score: "95.00" },
            independent: null,
            locked: false,
            lock_reason: null,
            locks: { topic: null, lab: null, quiz: null },
          },
          {
            code: "M02",
            title: "Chiziqli regressiya",
            order: 2,
            lecture: { step: 2, total: 4, completed: false },
            quiz: { attempted: false, best: null },
            lab: { status: "in_progress", score: null },
            independent: null,
            locked: false,
            lock_reason: null,
            locks: { topic: null, lab: null, quiz: null },
          },
          {
            code: "M03",
            title: "Klassifikatsiya",
            order: 3,
            lecture: { step: 0, total: 3, completed: false },
            quiz: { attempted: false, best: null },
            lab: { status: "not_started", score: null },
            independent: null,
            locked: false,
            lock_reason: null,
            locks: { topic: null, lab: null, quiz: null },
          },
        ],
      });
    }
    if (key === "GET /api/me/labs/progress") {
      return json(200, {
        total: 3,
        completed: 0,
        submitted: 1,
        percent: 33,
        items: [
          {
            topic_code: "M01",
            assignment_code: "A01",
            title: "ML asoslari",
            status: "submitted",
            best_score: "95.00",
          },
          {
            topic_code: "M02",
            assignment_code: "A02",
            title: "Chiziqli regressiya",
            status: "in_progress",
            best_score: null,
          },
          {
            topic_code: "M03",
            assignment_code: "A03",
            title: "Klassifikatsiya",
            status: "not_started",
            best_score: null,
          },
        ],
      });
    }
    if (key === "GET /api/course/topics") {
      return json(200, {
        course: { slug: "ml", title: "Machine Learning" },
        topics: [
          {
            code: "M01",
            title: "ML asoslari",
            order: 1,
            steps: 3,
            questions: 5,
            lab: { status: "closed", opens_at: null, closes_at: null },
          },
          {
            code: "M02",
            title: "Chiziqli regressiya",
            order: 2,
            steps: 4,
            questions: 5,
            lab: {
              status: "open",
              opens_at: "2026-12-22T07:00:00Z",
              closes_at: "2026-12-22T14:00:00Z",
            },
          },
          {
            code: "M03",
            title: "Klassifikatsiya",
            order: 3,
            steps: 3,
            questions: 5,
            lab: {
              status: "upcoming",
              opens_at: "2026-12-23T09:00:00Z",
              closes_at: null,
            },
          },
        ],
      });
    }
    if (key === "GET /api/course/topics/M02/lecture") {
      return json(200, {
        topic: { code: "M02", title: "Chiziqli regressiya" },
        title: "Chiziqli regressiya",
        prev: "M01",
        next: "M03",
        steps: [
          { order: 1, title: "Kirish", body: "1-qadam.", question: null },
          { order: 2, title: "Gradient tushish", body: "2-qadam.", question: null },
          { order: 3, title: "Baholash", body: "3-qadam.", question: null },
          { order: 4, title: "Xulosa", body: "4-qadam.", question: null },
        ],
      });
    }
    if (key === "GET /api/labs/M02/work") {
      return json(200, {
        version: 1,
        notebook: { format: 1, cells: [{ id: "c1", type: "code", source: "x = 1" }] },
        saved_at: "2026-12-22T07:50:00Z",
        policy: "on_time",
        paste_limit: 200,
        proctored: false,
      });
    }
    if (key === "GET /api/labs/M02/assignment") return json(404, {});
    if (key === "GET /api/labs/M02/help") return json(200, { requested_at: null, seen_at: null });
    if (key === "GET /api/labs/M02/messages") return json(200, { messages: [] });
    if (key === "POST /api/labs/M02/activity") return json(204, {});
    if (key === "GET /api/me/announcements") return json(200, { announcements: [] });
    if (key === "GET /api/me/chat") return json(200, { messages: [], next_before: null, chat_enabled: true });
    return json(404, {});
  });

  // 1. Bosh sahifada "Davom ettirish" kartasi oxirgi ma'ruza qadamiga olib boradi
  await page.goto("/");
  const continueRegion = page.getByRole("region", {
    name: messages["studentHome.continue.title"],
  });
  await expect(continueRegion).toBeVisible();
  await expect(continueRegion).toContainText("M02. Chiziqli regressiya");
  await continueRegion
    .getByRole("link", { name: messages["studentHome.continue.cta"] })
    .click();
  await expect(page).toHaveURL(/\/topics\/M02\?step=2$/);
  await expect(page.getByRole("heading", { name: "Gradient tushish" })).toBeVisible();

  // 2. Yuqori paneldagi "Laboratoriyalar" havolasi /labs sahifasini ochadi
  const mainNav = page.getByRole("navigation", { name: messages["nav.main"] });
  await mainNav.getByRole("link", { name: messages["nav.labs"] }).click();
  await expect(page).toHaveURL(/\/labs$/);
  await expect(
    page.getByRole("heading", { level: 1, name: messages["labs.title"] }),
  ).toBeVisible();

  // Holat, ball, muddat va "Ochish" tugmasi ko'rinadi
  const openSection = page.getByRole("region", { name: messages["labs.openSection"] });
  await expect(openSection).toContainText("M02");
  await expect(openSection).toContainText(messages["labs.status.in_progress"]);
  await expect(openSection).toContainText("Muddat:");

  const otherSection = page.getByRole("region", { name: messages["labs.otherSection"] });
  await expect(otherSection).toContainText("M01");
  await expect(otherSection).toContainText(messages["labs.status.submitted"]);
  await expect(otherSection).toContainText("95 / 100");
  await expect(otherSection).toContainText(messages["labs.status.not_started"]);
  await expect(otherSection).toContainText("Ochiladi:");

  // "Ochish" bosilganda /labs/M02 ochiladi
  await openSection.getByRole("link", { name: messages["labs.open"] }).click();
  await expect(page).toHaveURL(/\/labs\/M02$/);
});

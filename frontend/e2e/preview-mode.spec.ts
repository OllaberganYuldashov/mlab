import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/**
 * AGR-10 (#604): O'qituvchi ko'rib chiqish rejimi (lab va test).
 * - Yopiq oynali labni sinab ko'rish, doimiy banner, sandbox topshirish va baholash jurnali o'zgarmasligi.
 * - Mavzular ro'yxatidan testni ko'rib chiqish, javob belgilash va topshirish.
 */
const TEACHER = {
  hemis_id: "100000000001",
  full_name: "Ustoz Karimov",
  role: "instructor",
  direction: null,
  must_change_password: false,
  photo_url: null,
};

const SECTION = {
  id: 5,
  name: "ML-21",
  direction: 1,
  capacity: 30,
  join_enabled: true,
  approved_count: 1,
  has_join_token: false,
};

const TOPICS = {
  course: { slug: "ml", title: "Machine Learning" },
  topics: [
    {
      code: "M01",
      title: "ML asoslari",
      order: 1,
      steps: 2,
      questions: 2,
      lab: null,
    },
  ],
};

const GRADEBOOK = {
  columns: [
    {
      key: "lab:A01",
      kind: "lab",
      topic: "M01",
      assignment: "A01",
      title: "Yig'indi",
    },
  ],
  count: 1,
  page: 1,
  num_pages: 1,
  results: [
    {
      student: { id: 101, hemis_id: "300000000001", full_name: "Ali Valiyev" },
      cells: {
        "lab:A01": { status: "missing", score: null, late: false },
      },
      components: {
        practical: "0.00",
        independent: "0.00",
        knowledge: "0.00",
        activity: "0.00",
      },
      recommended: "0.00",
      total: "0.00",
      confirmed: false,
      certificate_warning: null,
    },
  ],
};

test("AGR-10: o'qituvchi yopiq labni sinab ko'radi, topshiradi va jurnal o'zgarmaydi", async ({
  page,
}) => {
  test.setTimeout(60_000);
  await page
    .context()
    .addCookies([
      { name: "csrftoken", value: "e2e", url: "http://localhost:4173" },
    ]);
  await page.route("**/ws/**", (route) => route.abort());

  let submitted: unknown = null;
  let polls = 0;
  const studentCalls: string[] = [];

  const done = {
    id: 42,
    kind: "lab",
    status: "done",
    position: 0,
    policy: "practice",
    score: 100,
    final_score: "100.00",
    created_at: new Date().toISOString(),
    finished_at: new Date().toISOString(),
    understanding: "none",
    result: {
      code_error: null,
      steps: [
        {
          key: "sum",
          title: "Yig'indi",
          points: 100,
          score: 100,
          passed: 2,
          total: 2,
          tests: [
            { name: "test_sum", visible: true, passed: true, message: "" },
            {
              name: "yashirin test 1",
              visible: false,
              passed: true,
              message: "",
            },
          ],
        },
      ],
    },
  };

  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const pathname = new URL(req.url()).pathname;
    const key = `${req.method()} ${pathname}`;
    const json = (status: number, body: unknown) =>
      route.fulfill({
        status,
        contentType: "application/json",
        body: JSON.stringify(body),
      });

    if (
      pathname.startsWith("/api/labs/") ||
      pathname === "/api/me/presence" ||
      pathname === "/api/me/announcements"
    ) {
      studentCalls.push(key);
    }

    switch (key) {
      case "GET /api/auth/me":
        return json(200, TEACHER);
      case "GET /api/me/live-count":
        return json(200, { count: 0, students: [] });
      case "GET /api/sections":
        return json(200, { results: [SECTION] });
      case "GET /api/sections/5":
        return json(200, SECTION);
      case "GET /api/sections/5/windows":
        return json(200, {
          server_time: new Date().toISOString(),
          windows: [
            {
              topic: { code: "M01", title: "ML asoslari", order: 1 },
              mode: "closed",
              proctored: false,
              state: { status: "closed", opens_at: null, closes_at: null },
            },
          ],
        });
      case "GET /api/sections/5/deadlines":
        return json(200, { deadlines: [] });
      case "GET /api/sections/5/gradebook":
        return json(200, GRADEBOOK);
      case "GET /api/course/topics":
        return json(200, TOPICS);
      case "GET /api/sections/5/preview/labs/M01/assignment":
        return json(200, {
          code: "A01",
          title: "Yig'indi",
          level: "basic",
          statement: "`x` ga **3** ni yozing.",
          params: { n: 3 },
          steps: [
            { key: "sum", title: "Yig'indi", points: 100, visible_test: null },
          ],
          has_challenge: false,
          challenge: null,
        });
      case "GET /api/sections/5/preview/labs/M01/submissions":
        return json(200, {
          best_final_score: submitted ? "100.00" : null,
          submissions: submitted ? [done] : [],
        });
      case "POST /api/sections/5/preview/labs/M01/submissions":
        submitted = req.postDataJSON();
        return json(202, {
          ...done,
          status: "queued",
          position: 1,
          score: null,
          final_score: null,
          finished_at: null,
          result: undefined,
        });
      case "GET /api/sections/5/preview/labs/M01/submissions/42":
        polls += 1;
        return json(200, done);
    }
    return json(404, {});
  });

  // 1. O'qituvchi guruh oynalari sahifasidan yopiq mavzuning labini sinab ko'radi
  await page.goto("/sections/5/windows");
  await expect(page.getByText("M01 ML asoslari")).toBeVisible();
  await page.getByRole("link", { name: /Labni sinab ko'rish/ }).click();

  // 2. Doimiy preview banner ko'rinadi
  await expect(page).toHaveURL(/\/sections\/5\/preview\/labs\/M01$/);
  const banner = page.getByTestId("preview-banner");
  await expect(banner).toBeVisible();
  await expect(banner).toContainText(messages["preview.banner"]);

  // 3. Topshiriq sharti ochiladi va o'qituvchi kod topshiradi
  await expect(
    page.getByRole("heading", { name: "A01. Yig'indi" }),
  ).toBeVisible();
  await page
    .getByRole("textbox", { name: "Kod katagi 1" })
    .locator(".cm-line")
    .last()
    .click();
  await page.keyboard.type("x = 3");
  await page
    .getByRole("button", { name: messages["lab.submit.button"] })
    .click();

  await expect(
    page.getByText("Navbatda: 1-o'rin", { exact: false }),
  ).toBeVisible();
  expect(submitted).toEqual({ code: "import mlab\nx = 3" });
  await expect(page.getByText(/Ball: 100\.00 \/ 100/)).toBeVisible({
    timeout: 15_000,
  });
  await expect(page.getByText("yashirin test 1")).toBeVisible();
  await expect(banner).toBeVisible();
  expect(polls).toBeGreaterThanOrEqual(1);
  expect(studentCalls).toEqual([]);

  // 4. Baholash jurnalida o'zgarish yo'q (o'qituvchi jurnalga tushmaydi, talaba holati o'zgarmagan)
  await page.goto("/sections/5/gradebook");
  await expect(page.getByText("Ali Valiyev")).toBeVisible();
  await expect(page.getByText("Ustoz Karimov")).not.toBeVisible();
  const row = page.locator("tbody tr", { hasText: "Ali Valiyev" });
  await expect(row).toContainText("0.00");
});

test("AGR-10: o'qituvchi /topics sahifasidan mavzu testini sinab ko'radi", async ({
  page,
}) => {
  await page
    .context()
    .addCookies([
      { name: "csrftoken", value: "e2e", url: "http://localhost:4173" },
    ]);
  await page.route("**/ws/**", (route) => route.abort());

  let started = false;
  let submitted = false;
  const saved: Record<number, number> = {};
  const question = { position: 1, text: "2 + 2?", options: ["3", "4"] };

  const attempt = () => ({
    id: 77,
    number: 1,
    deadline: new Date(Date.now() + 600_000).toISOString(),
    server_time: new Date().toISOString(),
    submitted_at: submitted ? new Date().toISOString() : null,
    score: submitted ? 1 : null,
    max_score: 1,
    questions: [
      submitted
        ? { ...question, chosen: saved[1] ?? 1, answer: 1, correct: true }
        : { ...question, chosen: saved[1] ?? null },
    ],
  });

  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const key = `${req.method()} ${new URL(req.url()).pathname}`;
    const json = (status: number, body: unknown) =>
      route.fulfill({
        status,
        contentType: "application/json",
        body: JSON.stringify(body),
      });

    switch (key) {
      case "GET /api/auth/me":
        return json(200, TEACHER);
      case "GET /api/me/live-count":
        return json(200, { count: 0, students: [] });
      case "GET /api/course/topics":
        return json(200, TOPICS);
      case "GET /api/sections":
        return json(200, { results: [SECTION] });
      case "GET /api/sections/5/preview/topics/M01/quiz":
        return json(200, {
          settings: { questions: 10, minutes: 10, attempts: 1 },
          available_questions: 1,
          used_attempts: started ? 1 : 0,
          active_attempt: started && !submitted ? 77 : null,
          attempts: submitted
            ? [
                {
                  id: 77,
                  number: 1,
                  score: 1,
                  max_score: 1,
                  submitted_at: new Date().toISOString(),
                },
              ]
            : [],
        });
      case "POST /api/sections/5/preview/topics/M01/quiz/attempts":
        started = true;
        return json(201, attempt());
      case "GET /api/sections/5/preview/quiz/attempts/77":
        return json(200, attempt());
      case "PATCH /api/sections/5/preview/quiz/attempts/77/answers":
        Object.assign(
          saved,
          (req.postDataJSON() as { answers: Record<number, number> }).answers,
        );
        return json(200, { saved: 1, server_time: new Date().toISOString() });
      case "POST /api/sections/5/preview/quiz/attempts/77/submit":
        expect(req.postDataJSON()).toEqual({ answers: { "1": 1 } });
        submitted = true;
        return json(200, attempt());
    }
    return json(404, {});
  });

  await page.goto("/topics");
  await expect(
    page.getByRole("link", { name: messages["preview.tryLab"] }),
  ).toBeVisible();
  await page.getByRole("link", { name: messages["preview.tryQuiz"] }).click();

  await expect(page).toHaveURL(/\/sections\/5\/preview\/topics\/M01\/quiz$/);
  const banner = page.getByTestId("preview-banner");
  await expect(banner).toBeVisible();
  await expect(banner).toContainText(messages["preview.banner"]);

  await page.getByRole("button", { name: messages["quiz.start"] }).click();
  await expect(page.getByText(/Qolgan vaqt:/)).toBeVisible();
  await expect(banner).toBeVisible();

  await page.getByRole("radio", { name: "B) 4" }).check();
  await expect(page.getByText(messages["quiz.saved"])).toBeVisible();

  await page.getByRole("button", { name: messages["quiz.submit"] }).click();
  await expect(page.getByText("Natija: 1 / 1")).toBeVisible();
  await expect(banner).toBeVisible();
});

import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/**
 * ACC-13 (#603): o'qituvchi guruhda "Qat'iy ketma-ketlik"ni yoqadi;
 * talaba /topics da qulf belgisi va sababni ko'radi, /labs/M02 ni to'g'ridan-to'g'ri ochganda
 * 403 sequence_locked qulf ekrani chiqadi.
 */
test("ACC-13 (#603): qat'iy ketma-ketlik switch, qulf belgisi va 403 sequence_locked ekrani", async ({
  page,
}) => {
  let role: "instructor" | "student" = "instructor";
  let strictSequence = false;
  const patches: Record<string, unknown>[] = [];

  const section = {
    id: 5,
    name: "ML-21",
    direction: 1,
    capacity: 30,
    join_enabled: true,
    approved_count: 1,
    has_join_token: false,
  };
  const defaults = {
    ai_enabled: true,
    ai_max_mode: "explain",
    practice_after_close: false,
    late_hours: 0,
    chat_enabled: true,
    late_penalty_percent: 0,
  };
  const overrides = {
    ai_enabled: null,
    ai_max_mode: null,
    practice_after_close: null,
    late_hours: null,
    chat_enabled: null,
  };

  await page.context().addCookies([{ name: "csrftoken", value: "e2e", url: "http://localhost:4173" }]);
  await page.route("**/ws/**", (route) => route.abort());
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    const key = `${req.method()} ${url.pathname}`;

    if (key === "GET /api/auth/me") {
      return json(
        200,
        role === "instructor"
          ? {
              hemis_id: "100000000001",
              full_name: "Ustoz Karimov",
              role: "instructor",
              direction: null,
              must_change_password: false,
            }
          : {
              hemis_id: "123456789012",
              full_name: "Sinov Talaba",
              role: "student",
              direction: 1,
              must_change_password: false,
            },
      );
    }
    if (key === "GET /api/sections/5") return json(200, section);
    if (key === "GET /api/sections/5/settings") {
      return json(200, {
        course_defaults: defaults,
        overrides,
        effective: { ...defaults, strict_sequence: strictSequence },
      });
    }
    if (key === "PATCH /api/sections/5/settings") {
      const body = req.postDataJSON() as Record<string, unknown>;
      patches.push(body);
      if (typeof body.strict_sequence === "boolean") strictSequence = body.strict_sequence;
      return json(200, {
        course_defaults: defaults,
        overrides,
        effective: { ...defaults, strict_sequence: strictSequence },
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
            lab: { status: "open", opens_at: null, closes_at: null },
          },
          {
            code: "M02",
            title: "Chiziqli regressiya",
            order: 2,
            steps: 4,
            questions: 5,
            lab: { status: "open", opens_at: null, closes_at: null },
          },
        ],
      });
    }
    if (key === "GET /api/me/labs/progress") {
      return json(200, { total: 2, completed: 0, submitted: 0, percent: 0, items: [] });
    }
    if (key === "GET /api/me/progress") {
      return json(200, {
        topics: [
          {
            code: "M01",
            title: "ML asoslari",
            order: 1,
            lecture: { max_step: 1, total_steps: 3, done: false },
            quiz: { attempted: false, best: null },
            lab: { status: "not_started", score: null },
            independent: null,
            locked: false,
            lock_reason: null,
            locks: strictSequence
              ? {
                  topic: null,
                  lab: {
                    reason: "lecture",
                    topic: null,
                    detail: "Avval shu mavzu ma'ruzasini oxirigacha ko'ring.",
                  },
                  quiz: {
                    reason: "lecture",
                    topic: null,
                    detail: "Avval shu mavzu ma'ruzasini oxirigacha ko'ring.",
                  },
                }
              : { topic: null, lab: null, quiz: null },
          },
          {
            code: "M02",
            title: "Chiziqli regressiya",
            order: 2,
            lecture: { max_step: 0, total_steps: 4, done: false },
            quiz: { attempted: false, best: null },
            lab: { status: "not_started", score: null },
            independent: null,
            locked: strictSequence,
            lock_reason: strictSequence
              ? "Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test."
              : null,
            locks: strictSequence
              ? {
                  topic: {
                    reason: "previous_topic",
                    topic: "M01",
                    detail: "Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.",
                  },
                  lab: {
                    reason: "previous_topic",
                    topic: "M01",
                    detail: "Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.",
                  },
                  quiz: {
                    reason: "previous_topic",
                    topic: "M01",
                    detail: "Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.",
                  },
                }
              : { topic: null, lab: null, quiz: null },
          },
        ],
      });
    }
    if (key === "GET /api/labs/M02/work" && strictSequence) {
      return json(403, {
        code: "sequence_locked",
        reason: "previous_topic",
        topic: "M01",
        detail: "Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.",
      });
    }
    return json(404, {});
  });

  // 1. O'qituvchi guruh sozlamalarida "Qat'iy ketma-ketlik"ni yoqadi
  await page.goto("/sections/5/settings");
  const sw = page.getByRole("switch", { name: messages["settings.strict_sequence"] });
  await expect(sw).toHaveAttribute("aria-checked", "false");
  await expect(page.getByText(messages["settings.strict_sequence.help"])).toBeVisible();
  await sw.click();
  await expect(sw).toHaveAttribute("aria-checked", "true");
  expect(patches).toEqual([{ strict_sequence: true }]);

  // 2. Talaba /topics sahifasida qulf belgisi va sababni ko'radi
  role = "student";
  await page.goto("/topics");
  const m02Item = page.locator("li.topic-item[data-locked='true']");
  await expect(m02Item).toBeVisible();
  await expect(m02Item.locator("[data-lock-icon]").first()).toBeVisible();
  await expect(m02Item).toContainText(messages["sequence.locked"]);
  await expect(m02Item).toContainText(
    "Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.",
  );
  await expect(
    page.getByText("Avval shu mavzu ma'ruzasini oxirigacha ko'ring."),
  ).toBeVisible();

  // 3. Talaba /labs/M02 ni to'g'ridan-to'g'ri ochganda 403 sequence_locked ekrani chiqadi
  await page.goto("/labs/M02");
  const alert = page.locator('[role="alert"][data-sequence-locked="true"]');
  await expect(alert).toBeVisible();
  await expect(alert.locator("[data-lock-icon]")).toBeVisible();
  await expect(alert).toContainText(messages["sequence.lockedTitle"]);
  await expect(alert).toContainText(
    "Avval «ML asoslari» mavzusini yakunlang: ma'ruza, laboratoriya va test.",
  );
  await expect(alert.getByRole("link", { name: "M01 mavzusiga o'tish" })).toHaveAttribute(
    "href",
    "/topics/M01",
  );

  // Qorong'i rejimda ham gorizontal siljish yo'q
  await page.evaluate(() => document.documentElement.setAttribute("data-theme", "dark"));
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(overflow).toBeLessThanOrEqual(1);
});

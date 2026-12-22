import { expect, test, type Page, type Route } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/**
 * SRS 10 (#320): R1 (MVP) qabul oqimi bitta brauzer hikoyasida — ro'yxatdan o'tish → guruh → oyna → topshirish → ball →
 * sertifikat → QR. Talaba, o'qituvchi va mehmon uch alohida kontekstda bitta holatli soxta backend'ni bo'lishadi
 * (frontend CI job'ida backend yo'q); shu oqim haqiqiy API bilan — `backend/tests/test_mvp_320_acceptance_flow.py`.
 */
const HEMIS = "123456789012";
const NAME = "Sinov Talaba";
const PW = `pw-${crypto.randomUUID()}`;
const TOKEN = "AbCdEfGhIjKlMnOpQrStUvWxYz012345";
const JOIN = "e2eMvpToken1234567890";
const NOW = "2026-12-22T08:00:00Z";
const topic = { code: "M01", title: "ML asoslari", order: 1 };
const section = {
  id: 5, name: "ML-21", direction: 1, capacity: 30, join_enabled: true, approved_count: 0, has_join_token: true,
};
const settings = { ai_enabled: false, ai_max_mode: "explain", practice_after_close: false, late_hours: 0, chat_enabled: false };

type Who = "student" | "instructor" | "guest";

test("SRS 10: ro'yxatdan o'tish → guruh → oyna → topshirish → ball → sertifikat → QR", async ({ browser }) => {
  test.setTimeout(120_000);
  const db = {
    registered: false,
    loggedIn: false,
    membership: null as null | "pending" | "approved",
    open: false,
    code: null as string | null,
    confirmed: null as null | { score: string; reason: string },
  };

  const windowRow = () => ({
    topic,
    mode: db.open ? "open_now" : "closed",
    proctored: false,
    state: { status: db.open ? "open" : "closed", opens_at: db.open ? NOW : null, closes_at: null },
  });
  const submission = () => ({
    id: 9, status: "done", position: 0, policy: "on_time", score: 100, final_score: "100.00", created_at: NOW, finished_at: NOW,
    result: {
      code_error: null,
      steps: [{
        key: "sum", title: "Yig'indi", points: 100, score: 100, passed: 1, total: 1,
        tests: [{ name: "test_sum", visible: true, passed: true, message: "" }],
      }],
    },
  });
  const score = () => ({
    total: db.confirmed?.score ?? "91.00",
    recommended: "91.00",
    max: 100,
    components: ["practical", "independent", "knowledge", "activity"].map((key, i) => ({
      key, weight: [45, 25, 20, 10][i], percent: "91.00", points: ["40.95", "22.75", "18.20", "9.10"][i], available: true,
    })),
    confirmed: db.confirmed && {
      ...db.confirmed, recommended: "91.00", overridden: true, confirmed_by: "Ustoz Sinov", confirmed_at: NOW,
    },
  });

  const backend = (who: Who) => async (route: Route) => {
    const req = route.request();
    const url = new URL(req.url());
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    const key = `${req.method()} ${url.pathname}`;

    if (key === "GET /api/auth/csrf") return json(200, { csrfToken: "e2e" });
    if (key === "GET /api/directions") return json(200, [{ id: 1, name: "Dasturiy injiniring" }]);
    if (key === "GET /api/policy") return json(200, { version: "2026-11-22" });
    // Sertifikat faqat ball 90+ tasdiqlangandan keyin mavjud.
    const certified = Number(db.confirmed?.score ?? 0) >= 90;
    if (key === `GET /api/certificates/verify/${TOKEN}`)
      return certified
        ? json(200, {
            status: "valid", number: "MLAB-2026-7K3M9QXA", full_name: NAME, course: "Machine Learning",
            instructor: "Ustoz Sinov", issued_at: NOW, revoked_at: null,
          })
        : json(404, {});

    if (who === "instructor") {
      const student = { id: 7, hemis_id: HEMIS, full_name: NAME };
      switch (key) {
        case "GET /api/auth/me":
          return json(200, { hemis_id: "100000000001", full_name: "Ustoz Sinov", role: "instructor", direction: null, must_change_password: false });
        case "GET /api/sections":
          return json(200, { results: [section] });
        case "GET /api/sections/5":
          return json(200, section);
        case "GET /api/sections/5/members":
          return json(200, {
            results: db.membership === url.searchParams.get("status") ? [{ id: 11, status: db.membership, student }] : [],
          });
        case "POST /api/sections/5/members/decide":
          expect(req.postDataJSON()).toMatchObject({ ids: [11], decision: "approve" });
          db.membership = "approved";
          return json(200, { approved: [11], rejected: [], skipped: [] });
        case "GET /api/sections/5/settings":
          return json(200, { course_defaults: settings, overrides: {}, effective: settings });
        case "GET /api/sections/5/deadlines":
          return json(200, { deadlines: [] });
        case "GET /api/sections/5/windows":
          return json(200, { server_time: NOW, windows: [windowRow()] });
        case "POST /api/sections/5/windows/M01/open-now":
          db.open = true;
          return json(200, windowRow());
        case "GET /api/sections/5/gradebook":
          return json(200, {
            columns: [{ key: "A01", assignment: "A01", kind: "lab", topic: "M01", title: "Yig'indi" }],
            count: 1, page: 1, num_pages: 1,
            results: [{
              student,
              cells: { A01: { score: db.code ? "100.00" : null, status: db.code ? "graded" : "missing", late: false } },
              components: { practical: "40.95", independent: "22.75", knowledge: "18.20", activity: "9.10" },
              recommended: "91.00", total: score().total, confirmed: db.confirmed !== null, certificate_warning: null,
            }],
          });
        case "GET /api/sections/5/students/7/score":
          return json(200, score());
        case "PUT /api/sections/5/students/7/score":
          db.confirmed = req.postDataJSON() as { score: string; reason: string };
          return json(200, score());
      }
      return json(404, {});
    }

    if (who === "guest") return json(key === "GET /api/auth/me" ? 403 : 404, {});

    const me = { hemis_id: HEMIS, full_name: NAME, role: "student", direction: 1, must_change_password: false };
    const inSection = db.membership === "approved";
    switch (key) {
      case "GET /api/auth/me":
        return db.loggedIn ? json(200, me) : json(403, {});
      case "POST /api/auth/register":
        expect(req.postDataJSON()).toMatchObject({ hemis_id: HEMIS, consent: true, policy_version: "2026-11-22" });
        db.registered = true;
        return json(201, {});
      case "POST /api/auth/login":
        db.loggedIn = db.registered && req.postDataJSON().password === PW;
        return db.loggedIn ? json(200, me) : json(400, {});
      case `GET /api/join/${JOIN}`:
        return json(200, { section: "ML-21", instructor: "Ustoz Sinov", join_enabled: true, is_full: false });
      case `POST /api/join/${JOIN}`:
        db.membership = "pending";
        return json(201, { status: "pending" });
      case "GET /api/me/membership":
        return json(200, {
          membership: db.membership && { status: db.membership, section: "ML-21", section_id: 5, instructor: "Ustoz Sinov" },
        });
      case "GET /api/me/next-window":
        return json(200, { server_time: NOW, open: inSection && db.open ? [windowRow()] : [], next: null });
      case "GET /api/me/announcements":
        return json(200, { announcements: [] });
      case "GET /api/course/topics":
        return json(200, {
          course: { slug: "ml", title: "Machine Learning" },
          topics: [{ ...topic, steps: 1, questions: 0, lab: windowRow().state }],
        });
      case "GET /api/me/certificates":
        return json(200, certified
          ? [{
              number: "MLAB-2026-7K3M9QXA", course: "Machine Learning", score: db.confirmed?.score, issued_at: NOW, revoked: false,
              pdf_url: "/api/me/certificates/MLAB-2026-7K3M9QXA.pdf", verify_url: `http://localhost:4173/verify/${TOKEN}`,
            }]
          : []);
      case "GET /api/me/score":
        return json(200, score());
    }
    // Laboratoriya faqat a'zoga va oyna ochiq paytda (ACC-02, ACC-07).
    if (!inSection || !db.open) return json(url.pathname.startsWith("/api/labs/") ? 403 : 404, { code: "window_closed" });
    switch (key) {
      case "GET /api/labs/M01/work":
        return json(200, { version: 0, notebook: null, saved_at: null, policy: "on_time", paste_limit: 200, proctored: false });
      case "PUT /api/labs/M01/work":
        return json(200, { version: 1, saved_at: NOW, policy: "on_time" });
      case "GET /api/labs/M01/assignment":
        return json(200, {
          code: "A01", title: "Yig'indi", level: "basic", statement: "`x` ga 3 ni yozing.", params: { n: 3 },
          steps: [{ key: "sum", title: "Yig'indi", points: 100, visible_test: null }],
        });
      case "GET /api/labs/M01/submissions":
        return json(200, { best_final_score: db.code ? "100.00" : null, submissions: db.code ? [submission()] : [] });
      case "POST /api/labs/M01/submissions":
        db.code = req.postDataJSON().code;
        return json(202, { ...submission(), status: "queued", position: 1, score: null, final_score: null, result: undefined });
      case "GET /api/submissions/9":
        return json(200, submission());
    }
    return json(404, {});
  };

  async function openAs(who: Who): Promise<Page> {
    const context = await browser.newContext();
    if (who !== "guest") await context.addCookies([{ name: "csrftoken", value: "e2e", url: "http://localhost:4173" }]);
    const page = await context.newPage();
    await page.routeWebSocket("**/ws/**", (ws) => ws.close());
    await page.route("**/api/**", backend(who));
    return page;
  }
  const student = await openAs("student");
  const teacher = await openAs("instructor");
  const guest = await openAs("guest");

  // 1. Ro'yxatdan o'tish (rozilik bilan) va kirish.
  await student.goto("/register");
  await student.getByLabel(messages["field.hemisId"]).fill(HEMIS);
  await student.getByLabel(messages["field.fullName"]).fill(NAME);
  await student.getByLabel(messages["field.direction"]).selectOption({ label: "Dasturiy injiniring" });
  await student.getByLabel(messages["field.password"]).fill(PW);
  await student.getByLabel(messages["register.consentCheckbox"]).check();
  await student.getByRole("button", { name: messages["register.submit"] }).click();
  await expect(student.getByText(messages["register.success"])).toBeVisible();
  await student.getByLabel(messages["field.hemisId"]).fill(HEMIS);
  await student.getByLabel(messages["field.password"]).fill(PW);
  await student.keyboard.press("Enter");
  await expect(student.getByText(`Salom, ${NAME}!`)).toBeVisible();

  // 2. Guruhga so'rov → o'qituvchi tasdiqlaydi.
  await student.goto(`/join/${JOIN}`);
  await student.getByRole("button", { name: messages["join.submit"] }).click();
  await expect(student.getByText(messages["join.sent"])).toBeVisible();
  await teacher.goto("/sections/5");
  await teacher.getByRole("checkbox", { name: NAME }).check();
  await teacher.getByRole("button", { name: messages["section.requests.approve"] }).click();
  await expect(teacher.getByText("Tasdiqlandi: 1, rad etildi: 0.")).toBeVisible();

  // 3. O'qituvchi oynani ochadi.
  await teacher.getByRole("tab", { name: messages["section.tab.windows"] }).click();
  const row = teacher.getByRole("row", { name: /M01 ML asoslari/ });
  await row.getByRole("button", { name: messages["windows.configure"] }).click();
  const dialog = teacher.getByRole("dialog");
  await dialog.getByRole("radio", { name: messages["windows.openNow"] }).check();
  await dialog.getByRole("button", { name: messages["windows.dialog.save"] }).click();
  await expect(row).toContainText(messages["windows.open"]);

  // 4. Talaba bosh sahifadan laboratoriyaga kiradi, kod yozadi va topshiradi.
  await student.goto("/");
  await student.getByRole("link", { name: "M01 ML asoslari" }).click();
  await expect(student.getByRole("heading", { name: "A01. Yig'indi" })).toBeVisible();
  const cell = student.getByRole("textbox", { name: "Kod katagi 1" });
  await expect(cell).toContainText("import mlab");
  await cell.locator(".cm-line").last().click();
  await student.keyboard.type("x = 3");
  await student.getByRole("button", { name: messages["lab.submit.button"] }).click();
  await expect(student.getByText("Ball: 100.00 / 100")).toBeVisible({ timeout: 15_000 });
  expect(db.code).toBe("import mlab\nx = 3");

  // 5. Tasdiqlanmaguncha sertifikat yo'q; o'qituvchi jurnalda ballni sabab bilan tasdiqlaydi.
  await student.goto("/my-scores");
  await expect(student.getByRole("region", { name: messages["score.total"] })).toHaveAttribute("data-confirmed", "false");
  await expect(student.getByRole("link", { name: messages["cert.mine.download"] })).toHaveCount(0);
  await teacher.goto("/sections/5/gradebook");
  await teacher.locator("tr", { hasText: NAME }).getByRole("button", { name: messages["gradebook.action.confirm"] }).click();
  await teacher.getByRole("dialog").getByLabel(messages["gradebook.modal.scoreLabel"]).fill("95");
  await teacher.getByRole("dialog").getByLabel(/Sabab/).fill("Yakuniy suhbat");
  await teacher.getByRole("dialog").getByRole("button", { name: messages["gradebook.modal.save"] }).click();
  await expect(teacher.getByRole("dialog")).toBeHidden();
  expect(db.confirmed?.reason).toBe("Yakuniy suhbat");

  // 6. Sertifikat paydo bo'ladi; QR havolasini mehmon ochadi.
  await student.reload();
  await expect(student.getByRole("region", { name: "Yakuniy ball" })).toHaveAttribute("data-confirmed", "true");
  const verify = student.getByRole("link", { name: messages["cert.mine.verify"] });
  await expect(student.getByRole("link", { name: messages["cert.mine.download"] })).toBeVisible();
  const href = await verify.getAttribute("href");
  expect(href).toBe(`/verify/${TOKEN}`);
  await guest.goto(href ?? "");
  await expect(guest.getByText(messages["cert.verify.valid"])).toBeVisible();
  await expect(guest.getByText(NAME)).toBeVisible();
  await expect(guest.getByText(HEMIS)).toHaveCount(0);
});

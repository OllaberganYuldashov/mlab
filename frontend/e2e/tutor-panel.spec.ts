import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** AI-01, AI-03, LAB-07 (#231): laboratoriyadagi AI paneli — rejim, limit, paste/copy cheklovi (yorug'/qorong'i). */

const STUDENT = {
  hemis_id: "123456789012",
  full_name: "Abdullayev Sardorbek",
  role: "student",
  direction: 1,
  must_change_password: false,
};

for (const theme of ["light", "dark"] as const) {
  test(`AI-03 laboratoriyadagi AI paneli (${theme}): rejim, limit, paste va copy o'chirilgan`, async ({
    page,
  }) => {
    await page.addInitScript((mode) => {
      window.localStorage.setItem("mlab-theme", mode);
    }, theme);
    await page.setViewportSize({ width: 1280, height: 800 });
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
            cells: [{ id: "c1", type: "code", source: "x = [1, 2, 3]\nprint(sum(x))" }],
          },
          saved_at: "2026-12-05T06:00:00Z",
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
      if (key === "GET /api/labs/M01/tutor/status")
        return json(200, { mode: "guide", remaining: 12, limit: 30, reason: null });
      if (key === "POST /api/labs/M01/tutor")
        return json(200, {
          answer: "Avval ro'yxat uzunligini tekshiring: <b>HTML emas</b>.",
          remaining: 11,
        });
      if (key === "GET /api/labs/M01/assignment") return json(404, {});
      if (key === "GET /api/labs/M01/help") return json(200, { waiting: false, requested_at: null });
      if (key === "GET /api/labs/M01/messages") return json(200, { messages: [] });
      if (key === "GET /api/me/announcements") return json(200, { announcements: [] });
      if (key === "POST /api/labs/M01/activity") return json(204, {});
      return json(404, {});
    });

    await page.goto("/labs/M01");

    const tutorAside = page.getByRole("complementary", { name: messages["lab.tutor.title"] });
    await expect(tutorAside).toBeVisible();
    await expect(tutorAside.getByText(messages["ai.guide"])).toBeVisible();
    await expect(tutorAside.getByText(/12 \/ 30/)).toBeVisible();

    // AI-03: savol maydoniga paste o'chirilgan
    const input = tutorAside.getByLabel(messages["lab.tutor.questionLabel"]);
    const pastePrevented = await input.evaluate((el) => {
      const ev = new Event("paste", { bubbles: true, cancelable: true });
      el.dispatchEvent(ev);
      return ev.defaultPrevented;
    });
    expect(pastePrevented).toBe(true);
    await expect(tutorAside.getByText(messages["lab.tutor.noPaste"])).toBeVisible();

    // Savol yuborish va javobni tekshirish
    await input.fill("O'rtacha qiymatni qanday topaman?");
    await tutorAside.getByRole("button", { name: messages["lab.tutor.send"] }).click();

    const answer = tutorAside.locator(".tutor-answer-text");
    await expect(answer).toContainText("Avval ro'yxat uzunligini tekshiring: <b>HTML emas</b>.");
    await expect(tutorAside.locator("b")).toHaveCount(0);
    await expect(tutorAside.getByText(/11 \/ 30/)).toBeVisible();

    // AI-03: javobdan nusxa olish o'chirilgan (CSS user-select: none + copy event prevented)
    const userSelect = await answer.evaluate((el) => getComputedStyle(el).userSelect);
    expect(userSelect).toBe("none");
    const copyPrevented = await answer.evaluate((el) => {
      const ev = new Event("copy", { bubbles: true, cancelable: true });
      el.dispatchEvent(ev);
      return ev.defaultPrevented;
    });
    expect(copyPrevented).toBe(true);
    await expect(tutorAside.getByText(messages["lab.tutor.noCopy"])).toBeVisible();
  });
}

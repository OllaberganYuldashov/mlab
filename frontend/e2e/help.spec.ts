import { expect, test, type Page, type Route } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/**
 * MON-04 (I4-06): talaba laboratoriyada "✋ Yordam so'rash" ni bosadi → o'qituvchi panelida plitka qizil va
 * navbatda; o'qituvchi "Ko'rildi" → navbat bo'shaydi, talaba "ko'rdi" xabarini ko'radi.
 * MON-05: o'qituvchi talaba kodi panelidan shaxsiy xabar yuboradi → talaba laboratoriyada ko'radi.
 * Backend soxta, lekin ikki sahifa bitta holatni bo'lishadi (talaba va o'qituvchi alohida kontekstda).
 */
interface Help {
  requested_at: string | null;
  seen_at: string | null;
}
const help: Help = { requested_at: null, seen_at: null };
const inbox: {
  id: number;
  text: string;
  sender: string;
  created_at: string;
}[] = [];

function tile() {
  return {
    student: { id: 1, full_name: "Sinov Talaba" },
    color: help.requested_at ? "red" : "blue",
    step: "load",
    step_since: null,
    errors_on_step: 0,
    last_error: "",
    ai_requests: 0,
    hints_used: 0,
    last_seen: new Date().toISOString(),
    help_requested_at: help.requested_at,
    level: "B",
    variant: 1,
    attempts: 0,
    submitted: false,
  };
}

async function mock(page: Page, role: "student" | "instructor") {
  await page
    .context()
    .addCookies([
      { name: "csrftoken", value: "e2e", url: "http://localhost:4173" },
    ]);
  await page.route("**/ws/**", (route) => route.abort());
  await page.route("**/api/**", async (route: Route) => {
    const req = route.request();
    const url = new URL(req.url());
    const key = `${req.method()} ${url.pathname}`;
    const json = (status: number, body: unknown) =>
      route.fulfill({
        status,
        contentType: "application/json",
        body: JSON.stringify(body),
      });
    if (key === "GET /api/auth/me")
      return json(200, {
        hemis_id: "123456789012",
        full_name: role === "student" ? "Sinov Talaba" : "Ustoz",
        role,
        direction: role === "student" ? 1 : null,
        must_change_password: false,
      });
    // Talaba
    if (key === "GET /api/course/topics")
      return json(200, {
        course: { slug: "ml", title: "ML" },
        topics: [
          {
            code: "M01",
            title: "ML",
            order: 1,
            steps: 1,
            questions: 0,
            lab: { status: "open", opens_at: null, closes_at: null },
          },
        ],
      });
    if (key === "GET /api/labs/M01/work")
      return json(200, {
        version: 0,
        notebook: null,
        saved_at: null,
        policy: "on_time",
        paste_limit: 200,
        proctored: false,
      });
    if (key === "GET /api/labs/M01/assignment")
      return json(200, {
        code: "A01",
        title: "Bo'lish",
        level: "basic",
        statement: "Sonni bo'ling.",
        params: {},
        steps: [
          { key: "load", title: "Yuklash", points: 100, visible_test: null },
        ],
      });
    if (key === "POST /api/labs/M01/activity")
      return route.fulfill({ status: 204 });
    if (key === "GET /api/labs/M01/help") return json(200, help);
    if (key === "GET /api/labs/M01/messages")
      return json(200, { messages: inbox });
    if (key === "POST /api/sections/5/monitoring/messages") {
      const body = req.postDataJSON() as { text: string };
      const message = {
        id: inbox.length + 1,
        text: body.text,
        sender: "Ustoz",
        created_at: new Date().toISOString(),
      };
      inbox.unshift(message);
      return json(201, message);
    }
    if (key === "GET /api/sections/5/labs/M01/works/1")
      return json(200, {
        version: 1,
        notebook: {
          format: 1,
          cells: [{ id: "a", type: "code", source: "x = 1" }],
        },
        saved_at: new Date().toISOString(),
        policy: "on_time",
        paste_limit: 200,
        proctored: false,
      });
    if (key === "POST /api/labs/M01/help") {
      if (!help.requested_at)
        Object.assign(help, {
          requested_at: new Date().toISOString(),
          seen_at: null,
        });
      return json(200, help);
    }
    if (key === "DELETE /api/labs/M01/help") {
      help.requested_at = null;
      return json(200, help);
    }
    // O'qituvchi
    if (key === "GET /api/sections/5")
      return json(200, {
        id: 5,
        name: "ML-21",
        direction: 1,
        capacity: 30,
        join_enabled: true,
        approved_count: 1,
        has_join_token: false,
      });
    if (key === "GET /api/sections/5/windows")
      return json(200, {
        server_time: new Date().toISOString(),
        windows: [
          {
            topic: { code: "M01", title: "ML", order: 1 },
            mode: "open_now",
            proctored: false,
            state: { status: "open", opens_at: null, closes_at: null },
          },
        ],
      });
    if (key === "GET /api/sections/5/monitoring")
      return json(200, {
        topic: "M01",
        server_time: new Date().toISOString(),
        steps: [{ key: "load", title: "Yuklash" }],
        tiles: [tile()],
      });
    if (key === "POST /api/sections/5/monitoring/help/1/seen") {
      if (help.requested_at)
        Object.assign(help, {
          requested_at: null,
          seen_at: new Date().toISOString(),
        });
      return json(200, tile());
    }
    return json(404, {});
  });
}

test("MON-04: talaba yordam so'raydi, o'qituvchi navbatdan 'Ko'rildi' qiladi", async ({
  browser,
}) => {
  test.setTimeout(60_000);
  const student = await (await browser.newContext()).newPage();
  const teacher = await (await browser.newContext()).newPage();
  await mock(student, "student");
  await mock(teacher, "instructor");

  await student.goto("/labs/M01");
  await student.getByRole("button", { name: messages["lab.help.ask"] }).click();
  await expect(
    student.getByRole("button", { name: messages["lab.help.cancel"] }),
  ).toBeVisible();
  await expect(student.getByText(/Navbatdasiz/)).toBeVisible();

  await teacher.goto("/sections/5/monitor");
  await teacher
    .getByRole("combobox", { name: messages["monitor.topic"] })
    .selectOption("M01");
  const queue = teacher.getByRole("region", { name: /Yordam navbati \(1\)/ });
  await expect(queue).toContainText("Sinov Talaba");
  const tiles = teacher.getByRole("list", { name: messages["monitor.tiles"] });
  await expect(tiles.getByRole("listitem").first()).toContainText(
    messages["monitor.help"],
  );

  await queue.getByRole("button", { name: "Sinov Talaba: ko'rildi" }).click();
  await expect(
    teacher.getByText(messages["monitor.queue.empty"]),
  ).toBeVisible();
  await expect(tiles.getByRole("listitem").first()).not.toContainText(
    messages["monitor.help"],
  );

  // Talaba sahifasi navbat holatini davriy tekshiradi (15 s).
  await expect(student.getByText(messages["lab.help.seen"])).toBeVisible({
    timeout: 25_000,
  });
  await expect(
    student.getByRole("button", { name: messages["lab.help.ask"] }),
  ).toBeVisible();
});

test("MON-05: o'qituvchi shaxsiy xabar yuboradi, talaba laboratoriyada ko'radi", async ({
  browser,
}) => {
  test.setTimeout(60_000);
  const student = await (await browser.newContext()).newPage();
  const teacher = await (await browser.newContext()).newPage();
  await mock(student, "student");
  await mock(teacher, "instructor");
  await student.goto("/labs/M01");
  await expect(
    student.getByRole("button", { name: messages["lab.help.ask"] }),
  ).toBeVisible();

  await teacher.goto("/sections/5/monitor");
  await teacher
    .getByRole("combobox", { name: messages["monitor.topic"] })
    .selectOption("M01");
  await teacher
    .getByRole("button", { name: "Sinov Talaba", exact: true })
    .click();
  await teacher
    .getByRole("textbox", { name: /Sinov Talaba/ })
    .fill("<b>2-qadam</b>: X ni normallashtiring");
  await teacher
    .getByRole("button", { name: messages["monitor.message.send"] })
    .click();
  await expect(
    teacher.getByText(messages["monitor.message.sent"]),
  ).toBeVisible();

  const box = student.getByRole("region", {
    name: messages["lab.messages.title"],
  });
  await expect(box).toContainText("<b>2-qadam</b>: X ni normallashtiring", {
    timeout: 25_000,
  });
});

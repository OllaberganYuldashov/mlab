import { expect, test, type Page, type Route } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/**
 * COM-01, SET-05 (I4-09): talaba bosh sahifasidagi va o'qituvchi guruh sahifasidagi chat bitta tarixni
 * ko'radi; xabar HTML sifatida talqin qilinmaydi; chat yopilganda talaba yoza olmaydi.
 * Backend soxta (ikki kontekst bitta xotirani bo'lishadi); WebSocket yo'q — panel polling bilan yangilanadi.
 */
interface Msg {
  id: number;
  text: string;
  author: { id: number; full_name: string; role: string };
  created_at: string;
  deleted: boolean;
}
const db = { messages: [] as Msg[], enabled: true };

async function mock(page: Page, role: "student" | "instructor") {
  const me =
    role === "student"
      ? { id: 1, full_name: "Sinov Talaba", role }
      : { id: 9, full_name: "Ustoz", role };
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
        full_name: me.full_name,
        role,
        direction: role === "student" ? 1 : null,
        must_change_password: false,
      });
    if (key === "GET /api/me/membership")
      return json(200, {
        membership: {
          status: "approved",
          section: "ML-21",
          instructor: "Ustoz",
        },
      });
    if (key === "GET /api/me/next-window")
      return json(200, {
        server_time: new Date().toISOString(),
        open: [],
        next: null,
      });
    if (key === "GET /api/sections") return json(200, { results: [] });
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
    if (key === "GET /api/sections/5/members")
      return json(200, { results: [] });
    if (key === "GET /api/sections/5/deadlines")
      return json(200, { deadlines: [] });
    if (key === "GET /api/sections/5/windows")
      return json(200, { server_time: new Date().toISOString(), windows: [] });
    const chat = role === "student" ? "/api/me/chat" : "/api/sections/5/chat";
    if (key === `GET ${chat}`)
      return json(200, {
        messages: [...db.messages].reverse(),
        next_before: null,
        chat_enabled: db.enabled,
      });
    if (key === `POST ${chat}`) {
      if (role === "student" && !db.enabled)
        return json(403, { code: "chat_disabled" });
      const { text } = req.postDataJSON() as { text: string };
      const message = {
        id: db.messages.length + 1,
        text,
        author: me,
        created_at: new Date().toISOString(),
        deleted: false,
      };
      db.messages.push(message);
      return json(201, message);
    }
    return json(404, {});
  });
}

test("COM-01: talaba va o'qituvchi guruh chatida yozishadi; SET-05: yopiq chat", async ({
  browser,
}) => {
  test.setTimeout(60_000);
  const student = await (await browser.newContext()).newPage();
  const teacher = await (await browser.newContext()).newPage();
  await mock(student, "student");
  await mock(teacher, "instructor");

  await student.goto("/");
  const studentChat = student.getByRole("region", {
    name: messages["chat.title"],
  });
  await studentChat
    .getByRole("textbox", { name: messages["chat.label"] })
    .fill("<b>Savol</b>: 2-qadam?");
  await studentChat
    .getByRole("button", { name: messages["chat.send"] })
    .click();
  await expect(
    studentChat.getByRole("list", { name: messages["chat.log"] }),
  ).toContainText("<b>Savol</b>: 2-qadam?");

  await teacher.goto("/sections/5");
  const teacherChat = teacher.getByRole("region", {
    name: messages["chat.title"],
  });
  await expect(teacherChat).toContainText("<b>Savol</b>: 2-qadam?");
  await teacherChat
    .getByRole("textbox", { name: messages["chat.label"] })
    .fill("Normallashtiring");
  await teacherChat
    .getByRole("button", { name: messages["chat.send"] })
    .click();

  await expect(studentChat).toContainText("Normallashtiring", {
    timeout: 15_000,
  });
  await expect(studentChat).toContainText(messages["chat.instructor"]);

  db.enabled = false;
  await student.reload();
  await expect(studentChat.getByText(messages["chat.disabled"])).toBeVisible();
  await expect(studentChat.getByRole("textbox")).toHaveCount(0);
});

import { expect, test, type Page, type Route } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/**
 * COM-01, SET-05 (I4-09): talaba bosh sahifasidagi va o'qituvchi guruh sahifasidagi chat bitta tarixni
 * ko'radi; xabar HTML sifatida talqin qilinmaydi; chat yopilganda talaba yoza olmaydi.
 * COM-02, COM-03 (I4-10/11): o'qituvchi xabarni o'chiradi, chatni yopadi; e'lon beradi va tahrirlaydi.
 * Backend soxta (ikki kontekst bitta xotirani bo'lishadi); WebSocket yo'q — panel polling bilan yangilanadi.
 */
interface Msg {
  id: number;
  text: string;
  author: { id: number; full_name: string; role: string };
  created_at: string;
  deleted: boolean;
}
interface Ann {
  id: number;
  text: string;
  author: string;
  created_at: string;
  updated_at: string;
}
const db = { messages: [] as Msg[], enabled: true, announcements: [] as Ann[] };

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
    const deleteMatch = /^DELETE \/api\/sections\/5\/chat\/(\d+)$/.exec(key);
    if (deleteMatch) {
      const m = db.messages.find((x) => x.id === Number(deleteMatch[1]));
      if (m) Object.assign(m, { deleted: true, text: "" });
      return route.fulfill({ status: 204 });
    }
    if (key === "PATCH /api/sections/5/settings") {
      db.enabled = (
        req.postDataJSON() as { chat_enabled: boolean }
      ).chat_enabled;
      return json(200, { effective: { chat_enabled: db.enabled } });
    }
    const annUrl =
      role === "student"
        ? "/api/me/announcements"
        : "/api/sections/5/announcements";
    if (key === `GET ${annUrl}`)
      return json(200, { announcements: [...db.announcements].reverse() });
    if (key === "POST /api/sections/5/announcements") {
      const now = new Date().toISOString();
      const { text } = req.postDataJSON() as { text: string };
      const item = {
        id: db.announcements.length + 1,
        text,
        author: me.full_name,
        created_at: now,
        updated_at: now,
      };
      db.announcements.push(item);
      return json(201, item);
    }
    const patchMatch = /^PATCH \/api\/sections\/5\/announcements\/(\d+)$/.exec(
      key,
    );
    if (patchMatch) {
      const item = db.announcements.find((a) => a.id === Number(patchMatch[1]));
      if (!item) return json(404, {});
      item.text = (req.postDataJSON() as { text: string }).text;
      item.updated_at = new Date(Date.now() + 1000).toISOString();
      return json(200, item);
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

  await teacher.goto("/sections/5/chat");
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

test("COM-02, COM-03: o'qituvchi xabarni o'chiradi, chatni yopadi va e'lon beradi", async ({
  browser,
}) => {
  test.setTimeout(60_000);
  db.messages = [
    {
      id: 1,
      text: "Nojo'ya xabar",
      author: { id: 1, full_name: "Sinov Talaba", role: "student" },
      created_at: new Date().toISOString(),
      deleted: false,
    },
  ];
  db.enabled = true;
  db.announcements = [];
  const student = await (await browser.newContext()).newPage();
  const teacher = await (await browser.newContext()).newPage();
  await mock(student, "student");
  await mock(teacher, "instructor");

  await teacher.goto("/sections/5/chat");
  const teacherChat = teacher.getByRole("region", {
    name: messages["chat.title"],
  });
  await expect(teacherChat).toContainText("Nojo'ya xabar");
  await teacherChat
    .getByRole("button", {
      name: messages["chat.delete"].replace("{name}", "Sinov Talaba"),
    })
    .click();
  await teacher
    .getByRole("dialog")
    .getByRole("button", { name: messages["chat.deleteConfirmOk"] })
    .click();
  await expect(teacherChat).toContainText(messages["chat.deleted"]);
  await teacherChat
    .getByRole("button", { name: messages["chat.close"] })
    .click();
  await expect(teacherChat).toContainText(messages["chat.disabledStaff"]);

  const teacherAnn = teacher.getByRole("region", {
    name: messages["announcements.title"],
  });
  await teacherAnn
    .getByRole("textbox", { name: messages["announcements.label"] })
    .fill("Payshanba kuni test");
  await teacherAnn
    .getByRole("button", { name: messages["announcements.publish"] })
    .click();
  await expect(teacherAnn).toContainText("Payshanba kuni test");
  await teacherAnn
    .getByRole("button", { name: messages["announcements.edit"] })
    .click();
  await teacherAnn
    .getByRole("textbox")
    .first()
    .fill("Test juma kuniga ko'chdi");
  await teacherAnn
    .getByRole("button", { name: messages["announcements.save"] })
    .click();
  await expect(teacherAnn).toContainText("Test juma kuniga ko'chdi");

  await student.goto("/");
  const studentAnn = student.getByRole("region", {
    name: messages["announcements.title"],
  });
  await expect(studentAnn).toContainText("Test juma kuniga ko'chdi");
  await expect(studentAnn).toContainText(messages["announcements.edited"]);
  await expect(studentAnn.getByRole("button")).toHaveCount(0);
  const studentChat = student.getByRole("region", {
    name: messages["chat.title"],
  });
  await expect(studentChat).toContainText(messages["chat.deleted"]);
  await expect(studentChat).not.toContainText("Nojo'ya xabar");
  await expect(studentChat.getByText(messages["chat.disabled"])).toBeVisible();
  await expect(studentChat.getByRole("textbox")).toHaveCount(0);
});

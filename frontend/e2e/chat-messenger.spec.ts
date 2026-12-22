import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** COM-04 (#368): messenjer chat (suhbatlar, shaxsiy xabar, rasm/lightbox) va laboratoriya izohlari (yorug' va qorong'i). */
const ONE_PX_PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=",
  "base64",
);

test("COM-04 (#368): suhbatlar ro'yxati, shaxsiy xabar, rasm ko'rish oynasi va laboratoriya izohlari", async ({
  page,
  context,
}) => {
  await context.addCookies([
    { name: "csrftoken", value: "e2e", url: "http://localhost:4173" },
  ]);
  await page.routeWebSocket("**/ws/**", (ws) => ws.close());

  const chatMessages: Array<{
    id: number;
    text: string;
    author: { id: number; full_name: string; role: string; photo_url: null };
    created_at: string;
    deleted: boolean;
    scope: "section" | "direct";
    topic: null;
    recipient_ids: number[];
    image_url: string | null;
  }> = [
    {
      id: 1,
      text: "Guruhga xush kelibsiz",
      author: { id: 9, full_name: "Ustoz Demo", role: "instructor", photo_url: null },
      created_at: "2026-12-08T08:00:00Z",
      deleted: false,
      scope: "section",
      topic: null,
      recipient_ids: [],
      image_url: "/api/chat/images/1",
    },
    {
      id: 2,
      text: "Savolingiz bormi?",
      author: { id: 9, full_name: "Ustoz Demo", role: "instructor", photo_url: null },
      created_at: "2026-12-08T08:05:00Z",
      deleted: false,
      scope: "direct",
      topic: null,
      recipient_ids: [11],
      image_url: null,
    },
  ];

  const labComments: Array<{
    id: number;
    text: string;
    author: { id: number; full_name: string; role: string; photo_url: null };
    created_at: string;
    deleted: boolean;
    scope: "lab";
    topic: string;
    recipient_ids: number[];
    image_url: null;
  }> = [
    {
      id: 50,
      text: "1-qadam bo'yicha savol",
      author: { id: 12, full_name: "Bobur Alimov", role: "student", photo_url: null },
      created_at: "2026-12-08T09:00:00Z",
      deleted: false,
      scope: "lab",
      topic: "M01",
      recipient_ids: [],
      image_url: null,
    },
  ];

  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const path = new URL(req.url()).pathname;
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });

    if (path === "/api/auth/csrf") return route.fulfill({ status: 204 });
    if (path === "/api/me/activity") return route.fulfill({ status: 204 });
    if (path === "/api/auth/me")
      return json(200, {
        hemis_id: "900000000011",
        full_name: "Aziza Karimova",
        role: "student",
        direction: 1,
        must_change_password: false,
        photo_url: null,
      });
    if (path === "/api/me/membership")
      return json(200, {
        membership: { status: "approved", section: "ML-21", instructor: "Ustoz Demo" },
      });
    if (path === "/api/me/next-window")
      return json(200, { server_time: new Date().toISOString(), open: [], next: null });
    if (path === "/api/me/announcements") return json(200, { announcements: [] });
    if (path === "/api/me/chat/recipients")
      return json(200, {
        recipients: [
          { id: 9, full_name: "Ustoz Demo", role: "instructor", photo_url: null },
          { id: 12, full_name: "Bobur Alimov", role: "student", photo_url: null },
        ],
      });
    if (path === "/api/chat/images/1")
      return route.fulfill({ status: 200, contentType: "image/png", body: ONE_PX_PNG });
    if (path === "/api/me/chat" && req.method() === "GET")
      return json(200, {
        messages: [...chatMessages].reverse(),
        next_before: null,
        chat_enabled: true,
      });
    if (path === "/api/me/chat" && req.method() === "POST") {
      const data = req.postDataJSON() as { text: string; recipient_ids?: number[] };
      const next = {
        id: chatMessages.length + 1,
        text: data.text,
        author: { id: 11, full_name: "Aziza Karimova", role: "student", photo_url: null },
        created_at: new Date().toISOString(),
        deleted: false,
        scope: data.recipient_ids?.length ? ("direct" as const) : ("section" as const),
        topic: null,
        recipient_ids: data.recipient_ids ?? [],
        image_url: null,
      };
      chatMessages.push(next);
      return json(201, next);
    }
    if (path === "/api/course/topics")
      return json(200, {
        topics: [{ code: "M01", title: "ML asoslari", order: 1, steps: 1, quiz: false, lab: null }],
      });
    if (path === "/api/labs/M01/work")
      return json(200, {
        policy: "on_time",
        proctored: false,
        paste_limit: 200,
        version: 0,
        notebook: null,
        saved_at: null,
      });
    if (path === "/api/labs/M01/assignment") return json(404, {});
    if (path === "/api/labs/M01/messages") return json(200, { messages: [] });
    if (path === "/api/labs/M01/activity") return route.fulfill({ status: 204 });
    if (path === "/api/labs/M01/tutor/history")
      return json(200, { enabled: false, mode: "hint", remaining: 0, limit: 30, messages: [] });
    if (path === "/api/labs/M01/comments" && req.method() === "GET")
      return json(200, {
        messages: [...labComments].reverse(),
        next_before: null,
        is_open: true,
      });
    if (path === "/api/labs/M01/comments" && req.method() === "POST") {
      const { text } = req.postDataJSON() as { text: string };
      const next = {
        id: 51,
        text,
        author: { id: 11, full_name: "Aziza Karimova", role: "student", photo_url: null },
        created_at: new Date().toISOString(),
        deleted: false,
        scope: "lab" as const,
        topic: "M01",
        recipient_ids: [],
        image_url: null,
      };
      labComments.push(next);
      return json(201, next);
    }
    return json(404, {});
  });

  // 1. Bosh sahifa: Guruh suhbati + rasm ko'rish oynasi (lightbox)
  await page.goto("/");
  await expect(page.getByText("Guruhga xush kelibsiz")).toBeVisible();
  await page.getByRole("button", { name: messages["chat.imageOpen"] }).click();
  const lightbox = page.getByRole("dialog", { name: messages["chat.lightboxTitle"] });
  await expect(lightbox).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(lightbox).toBeHidden();

  // 1b. #550 (CSP img-src blob:): tanlangan rasmning oldindan ko'rinishi prod CSP'da yuklanadi
  await page
    .locator('input[type="file"]')
    .first()
    .setInputFiles({ name: "rasm.png", mimeType: "image/png", buffer: ONE_PX_PNG });
  const preview = page.getByRole("img", { name: messages["chat.imagePreviewAlt"] });
  await expect(preview).toBeVisible();
  await expect(preview).toHaveAttribute("src", /^blob:/);
  // CSP bloklasa rasm yuklanmaydi (naturalWidth = 0).
  await expect
    .poll(() => preview.evaluate((img: HTMLImageElement) => img.complete && img.naturalWidth))
    .toBe(1);
  await page.getByRole("button", { name: messages["chat.removeImage"] }).first().click();
  await expect(preview).toBeHidden();

  // 2. O'qituvchi shaxsiy suhbatiga o'tish va javob yozish
  const teacherThread = page.getByRole("button", { name: /Ustoz Demo/ });
  await expect(teacherThread).toContainText("1");
  await teacherThread.click();
  await expect(page.getByText("Savolingiz bormi?")).toBeVisible();
  await page.getByRole("textbox", { name: messages["chat.label"] }).fill("Ha, rahmat!");
  await page.getByRole("button", { name: messages["chat.send"] }).click();
  await expect(page.getByText("Ha, rahmat!")).toBeVisible();

  // 3. Qorong'i rejimda messenjer tekshiruvi
  await page.getByRole("button", { name: messages["theme.label"] }).click();
  await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(page.getByText("Ha, rahmat!")).toBeVisible();

  // 4. Laboratoriya sahifasida "Izohlar" tabi (Variant B, #580)
  await page.goto("/labs/M01");
  await page.getByRole("tab", { name: messages["labComments.title"] }).click();
  await expect(page.getByRole("heading", { name: messages["labComments.title"] })).toBeVisible();
  await expect(page.getByText("1-qadam bo'yicha savol")).toBeVisible();
  await page.getByRole("textbox", { name: messages["labComments.label"] }).fill("Menda ham shu savol");
  await page.getByRole("button", { name: messages["chat.send"] }).click();
  await expect(page.getByText("Menda ham shu savol")).toBeVisible();
});

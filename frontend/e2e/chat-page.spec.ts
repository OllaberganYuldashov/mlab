import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** COM-07, COM-08 (#606): /chat sahifasi — suhbat tanlash, o'qildi, pin va Enter bilan xabar yuborish. */
type Msg = {
  id: number;
  text: string;
  author: { id: number; full_name: string; role: string; photo_url: null };
  created_at: string;
  deleted: boolean;
  scope: "section" | "direct";
  topic: null;
  recipient_ids: number[];
  image_url: null;
};

const TEACHER = { id: 9, full_name: "Ustoz Demo", role: "instructor", photo_url: null };
const ME = { id: 11, full_name: "Aziza Karimova", role: "student", photo_url: null };

test("COM-07 (#606): chat sahifasi — suhbatlar ro'yxati, o'qilmaganlar, pin va Enter bilan yuborish", async ({
  page,
  context,
}) => {
  await context.addCookies([{ name: "csrftoken", value: "e2e", url: "http://localhost:4173" }]);
  await page.routeWebSocket("**/ws/**", (ws) => ws.close());

  const chat: Msg[] = [
    {
      id: 1,
      text: "Guruhga xush kelibsiz",
      author: TEACHER,
      created_at: "2026-12-08T08:00:00Z",
      deleted: false,
      scope: "section",
      topic: null,
      recipient_ids: [],
      image_url: null,
    },
    {
      id: 2,
      text: "Savolingiz bormi?",
      author: TEACHER,
      created_at: "2026-12-08T08:05:00Z",
      deleted: false,
      scope: "direct",
      topic: null,
      recipient_ids: [11],
      image_url: null,
    },
  ];
  const states: Record<string, { last_read_id: number; muted: boolean; pinned: boolean }> = {
    section: { last_read_id: 1, muted: false, pinned: false },
    "direct:9": { last_read_id: 0, muted: false, pinned: false },
  };
  const puts: Array<{ key: string; body: unknown }> = [];
  const stateOf = (key: string) => states[key] ?? { last_read_id: 0, muted: false, pinned: false };
  const out = (key: string) => ({
    key,
    kind: key.split(":")[0],
    peer_ids: key.startsWith("direct:") ? [9] : [],
    topic: null,
    unread: key === "direct:9" && stateOf(key).last_read_id < 2 ? 1 : 0,
    ...stateOf(key),
  });
  const box = async (loc: import("@playwright/test").Locator) => {
    const b = await loc.boundingBox();
    if (!b) throw new Error("element ko'rinmaydi");
    return b;
  };

  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const path = decodeURIComponent(new URL(req.url()).pathname);
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });

    if (path === "/api/auth/csrf") return route.fulfill({ status: 204 });
    if (path === "/api/me/activity") return route.fulfill({ status: 204 });
    if (path === "/api/auth/me")
      return json(200, {
        hemis_id: "900000000011",
        full_name: ME.full_name,
        role: "student",
        direction: 1,
        must_change_password: false,
        photo_url: null,
      });
    if (path === "/api/me/chat/recipients")
      return json(200, { recipients: [TEACHER] });
    if (path === "/api/me/chat/threads")
      return json(200, { threads: Object.keys(states).map((k) => ({ ...out(k), last_message: null })) });
    if (path.startsWith("/api/me/chat/threads/") && req.method() === "PUT") {
      const key = path.slice("/api/me/chat/threads/".length);
      const body = req.postDataJSON() as Record<string, unknown>;
      puts.push({ key, body });
      states[key] = { ...stateOf(key), ...(body as object) };
      return json(200, out(key));
    }
    if (path === "/api/me/chat" && req.method() === "GET")
      return json(200, { messages: [...chat].reverse(), next_before: null, chat_enabled: true });
    if (path === "/api/me/chat" && req.method() === "POST") {
      const data = req.postDataJSON() as { text: string; recipient_ids?: number[] };
      const next: Msg = {
        id: chat.length + 1,
        text: data.text,
        author: ME,
        created_at: new Date().toISOString(),
        deleted: false,
        scope: data.recipient_ids?.length ? "direct" : "section",
        topic: null,
        recipient_ids: data.recipient_ids ?? [],
        image_url: null,
      };
      chat.push(next);
      return json(201, next);
    }
    return json(404, {});
  });

  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/chat");
  await expect(page.getByRole("heading", { level: 1, name: messages["chat.pageTitle"] })).toBeVisible();
  const nav = page.getByRole("navigation", { name: messages["nav.main"] });
  await expect(nav.getByRole("link", { name: messages["nav.chat"] })).toHaveAttribute("aria-current", "page");

  // Keng ekranda ikki ustun: suhbatlar ro'yxati yozishmaning chap tomonida
  const list = page.getByRole("complementary", { name: messages["chat.threads"] });
  const log = page.getByRole("list", { name: messages["chat.log"] });
  await expect(log.getByText("Guruhga xush kelibsiz")).toBeVisible();
  const listBox = await box(list);
  const logBox = await box(log);
  expect(listBox.x + listBox.width).toBeLessThanOrEqual(logBox.x);

  // O'qituvchi suhbatida 1 ta o'qilmagan; tanlansa — o'qildi so'rovi
  const teacher = list.getByRole("button", { name: /^Ustoz Demo/ });
  await expect(teacher).toContainText("1");
  await teacher.click();
  await expect(log.getByText("Savolingiz bormi?")).toBeVisible();
  await expect.poll(() => puts.some((p) => p.key === "direct:9" && JSON.stringify(p.body) === '{"last_read_id":2}')).toBe(true);
  await expect(teacher).not.toContainText("1");

  // Enter bilan yuborish (Shift+Enter — yangi qator)
  const input = page.getByRole("textbox", { name: messages["chat.label"] });
  await input.fill("Ha, bor");
  await input.press("Shift+Enter");
  await input.pressSequentially("2-savol");
  await input.press("Enter");
  await expect(log.getByText(/Ha, bor\s+2-savol/)).toBeVisible();
  await expect(input).toHaveValue("");

  // Suhbatni tepaga qadash
  await list.getByRole("button", { name: messages["chat.threadMenu"].replace("{name}", "Ustoz Demo") }).click();
  await page.getByRole("menuitem", { name: messages["chat.pin"] }).click();
  await expect(list.getByRole("img", { name: messages["chat.pinnedIcon"] })).toBeVisible();
  const first = list.locator(".chat-thread-btn").first();
  await expect(first).toContainText("Ustoz Demo");

  // Tor ekranda bitta ustun
  await page.setViewportSize({ width: 390, height: 800 });
  const narrowList = await box(list);
  const narrowLog = await box(log);
  expect(narrowList.y + narrowList.height).toBeLessThanOrEqual(narrowLog.y);
});

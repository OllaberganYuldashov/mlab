/// <reference lib="dom" />
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import { expect, test, type Page } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/**
 * UI-05 (#248; NFR-12, NFR-13, NFR-15): asosiy sahifalarda yorug' va qorong'i rejimda
 * WCAG 2.1 AA qulaylik tekshiruvi, 1280/1920 px sig'imi va brauzer matritsasi.
 */

type Role = "guest" | "student" | "instructor";
type Theme = "light" | "dark";

interface AuditPage {
  id: string;
  path: string;
  role: Role;
  readyText: string;
  afterLoad?: (page: Page) => Promise<void>;
  screenshot?: boolean;
}

const STUDENT = {
  hemis_id: "123456789012",
  full_name: "Abdullayev Sardorbek",
  role: "student",
  direction: 1,
  must_change_password: false,
};

const TEACHER = {
  hemis_id: "100000000001",
  full_name: "Ustoz Karimov",
  role: "instructor",
  direction: null,
  must_change_password: false,
};

const SECTION = {
  id: 5,
  name: "ML-21",
  direction: 1,
  capacity: 30,
  join_enabled: true,
  approved_count: 2,
  has_join_token: true,
};

const AUDIT_PAGES: readonly AuditPage[] = [
  { id: "login", path: "/login", role: "guest", readyText: messages["login.title"], screenshot: true },
  { id: "register", path: "/register", role: "guest", readyText: messages["register.title"] },
  { id: "policy", path: "/policy", role: "guest", readyText: messages["policy.title"] },
  { id: "student-home", path: "/", role: "student", readyText: "M01 ML asoslari", screenshot: true },
  { id: "topics", path: "/topics", role: "student", readyText: "M01. ML asoslari", screenshot: true },
  { id: "lecture", path: "/topics/M01", role: "student", readyText: "Kirish" },
  { id: "quiz", path: "/topics/M01/quiz", role: "student", readyText: messages["quiz.info"] },
  { id: "datasets", path: "/datasets", role: "student", readyText: "Iris" },
  { id: "lab", path: "/labs/M01", role: "student", readyText: "Pandas bilan ma'lumotlarni tozalash", screenshot: true },
  { id: "sections", path: "/sections", role: "instructor", readyText: "ML-21", screenshot: true },
  { id: "section-detail", path: "/sections/5", role: "instructor", readyText: messages["section.link.title"] },
  { id: "section-chat", path: "/sections/5/chat", role: "instructor", readyText: messages["chat.title"] },
  {
    id: "monitor",
    path: "/sections/5/monitor",
    role: "instructor",
    readyText: messages["monitor.title"].replace("{name}", "ML-21"),
    afterLoad: async (page) => {
      await page.getByRole("combobox", { name: messages["monitor.topic"] }).selectOption("M07");
      await expect(page.getByRole("button", { name: "Abdurahmonov Muhammadali", exact: true })).toBeVisible();
    },
    screenshot: true,
  },
];

async function installMocks(page: Page, role: Role) {
  await page.context().addCookies([{ name: "csrftoken", value: "e2e", url: "http://localhost:4173" }]);
  await page.routeWebSocket("**/ws/**", (ws) => ws.close());
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const json = (status: number, body: unknown) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    const key = `${req.method()} ${url.pathname}`;

    if (key === "GET /api/auth/me") {
      if (role === "student") return json(200, STUDENT);
      if (role === "instructor") return json(200, TEACHER);
      return json(403, { detail: "auth required" });
    }
    if (key === "GET /api/directions") return json(200, [{ id: 1, name: "Dasturiy injiniring" }]);
    if (key === "GET /api/policy") return json(200, { version: "2026-11-22" });
    if (key === "GET /api/me/membership") {
      return json(200, {
        membership: { status: "approved", section: "ML-21", instructor: "Ustoz Karimov" },
      });
    }
    if (key === "GET /api/me/next-window") {
      return json(200, {
        server_time: "2026-12-04T08:00:00Z",
        open: [
          {
            topic: { code: "M01", title: "ML asoslari" },
            state: { opens_at: "2026-12-04T07:00:00Z", closes_at: "2026-12-04T11:00:00Z" },
          },
        ],
        next: null,
      });
    }
    if (key === "GET /api/me/announcements") {
      return json(200, {
        announcements: [
          {
            id: 1,
            author: "Ustoz Karimov",
            text: "Bugungi laboratoriya 14:00 gacha ochiq.",
            created_at: "2026-12-04T07:30:00Z",
            updated_at: "2026-12-04T07:30:00Z",
          },
        ],
      });
    }
    if (key === "GET /api/me/chat") {
      return json(200, {
        messages: [
          {
            id: 1,
            author: { id: 1, full_name: "Ustoz Karimov", role: "instructor" },
            text: "Savollaringizni shu yerda yozing.",
            created_at: "2026-12-04T07:35:00Z",
            deleted: false,
          },
        ],
        next_before: null,
        chat_enabled: true,
      });
    }
    if (key === "GET /api/me/progress") {
      return json(200, {
        topics: [
          {
            code: "M01",
            title: "ML asoslari",
            order: 1,
            lecture: { step: 2, total: 2, completed: true },
            quiz: { attempted: true, best: 85 },
            lab: { status: "submitted", score: "90.00" },
            independent: null,
            locked: false,
            lock_reason: null,
            locks: { topic: null, lab: null, quiz: null },
          },
          {
            code: "M02",
            title: "Chiziqli regressiya",
            order: 2,
            lecture: { step: 1, total: 3, completed: false },
            quiz: { attempted: false, best: null },
            lab: { status: "in_progress", score: null },
            independent: null,
            locked: false,
            lock_reason: null,
            locks: { topic: null, lab: null, quiz: null },
          },
        ],
      });
    }
    if (key === "POST /api/course/topics/M01/lecture/progress") {
      return json(200, { step: 1, total: 2, completed: false });
    }
    if (key === "GET /api/course/topics") {
      return json(200, {
        course: { slug: "ml", title: "Machine Learning" },
        topics: [
          {
            code: "M01",
            title: "ML asoslari",
            order: 1,
            steps: 2,
            questions: 5,
            lab: { status: "open", opens_at: null, closes_at: null },
          },
          {
            code: "M02",
            title: "Chiziqli regressiya",
            order: 2,
            steps: 3,
            questions: 5,
            lab: { status: "closed", opens_at: null, closes_at: null },
          },
        ],
      });
    }
    if (key === "GET /api/course/topics/M01/lecture") {
      return json(200, {
        topic: { code: "M01", title: "ML asoslari" },
        title: "ML asoslari",
        prev: null,
        next: "M02",
        steps: [
          { order: 1, title: "Kirish", body: "Mashinali o'qitish — **ma'lumotdan** o'rganish.", question: null },
          { order: 2, title: "Savol", body: "Qisqa tekshiruv.", question: null },
        ],
      });
    }
    if (key === "GET /api/course/topics/M01/quiz") {
      return json(200, {
        settings: { questions: 5, minutes: 10, attempts: 2 },
        available_questions: 5,
        used_attempts: 0,
        active_attempt: null,
        attempts: [],
      });
    }
    if (key === "GET /api/datasets") {
      return json(200, [
        {
          name: "iris",
          title: "Iris",
          description: "Klassifikatsiya uchun klassik to'plam.",
          source_url: "https://example.org/iris",
          license: "CC0",
          license_url: "https://example.org/cc0",
          rows: 150,
          columns: ["sepal_length", "species"],
          size: 4096,
        },
      ]);
    }
    if (key === "GET /api/labs/M01/work") {
      return json(200, {
        version: 1,
        notebook: { format: 1, cells: [{ id: "c1", type: "code", source: "x = 42\nprint(x)" }] },
        saved_at: "2026-12-04T07:55:00Z",
        policy: "on_time",
        paste_limit: 200,
        proctored: false,
      });
    }
    if (key === "GET /api/labs/M01/assignment") {
      return json(200, {
        code: "A01",
        title: "Pandas bilan ma'lumotlarni tozalash",
        level: "basic",
        statement: "`iris` jadvalidagi bo'sh qiymatlarni to'ldiring.",
        params: { dataset: "iris" },
        steps: [
          { key: "load", title: "Yuklash", points: 40, visible_test: "def test_ok(ns, params): assert True" },
          { key: "clean", title: "Tozalash", points: 60, visible_test: null },
        ],
        has_challenge: false,
        challenge: null,
      });
    }
    if (key === "GET /api/labs/M01/submissions") return json(200, { best_final_score: "85.00", submissions: [] });
    if (key === "GET /api/labs/M01/help") return json(200, { requested_at: null, seen_at: null });
    if (key === "GET /api/labs/M01/messages") return json(200, { messages: [] });
    if (key === "POST /api/labs/M01/activity") return json(200, { ok: true });
    if (key === "GET /api/sections") return json(200, { results: [SECTION] });
    if (key === "GET /api/sections/5") return json(200, SECTION);
    if (key === "GET /api/sections/5/members") {
      const status = url.searchParams.get("status");
      if (status === "approved") {
        return json(200, {
          results: [{ id: 1, status: "approved", student: { id: 10, hemis_id: "123456789012", full_name: "Abdullayev Sardorbek" } }],
        });
      }
      return json(200, {
        results: [{ id: 2, status: "pending", student: { id: 11, hemis_id: "123456789013", full_name: "Karimova Dilnoza" } }],
      });
    }
    if (key === "GET /api/sections/5/schedule") return json(200, { results: [] });
    if (key === "GET /api/sections/5/deadlines") return json(200, { deadlines: [] });
    if (key === "GET /api/sections/5/settings") {
      const defaults = {
        ai_enabled: true,
        ai_max_mode: "explain",
        practice_after_close: false,
        late_hours: 0,
        chat_enabled: true,
      };
      return json(200, {
        course_defaults: defaults,
        overrides: {
          ai_enabled: null,
          ai_max_mode: null,
          practice_after_close: null,
          late_hours: null,
          chat_enabled: null,
        },
        effective: defaults,
      });
    }
    if (key === "GET /api/sections/5/windows") {
      return json(200, {
        server_time: "2026-12-04T08:00:00Z",
        windows: [
          {
            topic: { code: "M07", title: "Logistik regressiya", order: 7 },
            mode: "open_now",
            proctored: false,
            state: { status: "open", opens_at: null, closes_at: null },
          },
        ],
      });
    }
    if (key === "GET /api/sections/5/integrity") {
      return json(200, { paste_limit: 200, summary: [], events: [] });
    }
    if (key === "GET /api/sections/5/chat") {
      return json(200, { messages: [], next_before: null, chat_enabled: true });
    }
    if (key === "GET /api/sections/5/announcements") {
      return json(200, { announcements: [] });
    }
    if (key === "GET /api/sections/5/monitoring") {
      return json(200, {
        topic: "M07",
        server_time: "2026-12-04T08:00:00Z",
        steps: [
          { key: "load", title: "Yuklash" },
          { key: "train", title: "Modelni o'qitish" },
        ],
        tiles: [
          {
            student: { id: 1, full_name: "Abdurahmonov Muhammadali" },
            color: "red",
            step: "train",
            step_since: "2026-12-04T07:50:00Z",
            errors_on_step: 4,
            last_error: "ValueError: Input contains NaN",
            ai_requests: 2,
            hints_used: 0,
            last_seen: "2026-12-04T07:59:00Z",
            help_requested_at: "2026-12-04T07:58:00Z",
            level: "A",
            variant: 1,
            attempts: 1,
            submitted: false,
          },
          {
            student: { id: 2, full_name: "Karimova Dilnoza" },
            color: "green",
            step: "train",
            step_since: "2026-12-04T07:40:00Z",
            errors_on_step: 0,
            last_error: "",
            ai_requests: 0,
            hints_used: 0,
            last_seen: "2026-12-04T07:59:00Z",
            help_requested_at: null,
            level: "B",
            variant: 2,
            attempts: 2,
            submitted: true,
          },
        ],
      });
    }
    return json(404, {});
  });
}

async function runWcagAudit(page: Page, viewportWidth: number): Promise<string[]> {
  return page.evaluate((maxWidth) => {
    const violations: string[] = [];

    const isVisible = (el: Element): boolean => {
      const style = getComputedStyle(el);
      if (style.display === "none" || style.visibility === "hidden" || Number.parseFloat(style.opacity) === 0) {
        return false;
      }
      const rect = el.getBoundingClientRect();
      return rect.width > 0 && rect.height > 0;
    };

    const parseRgba = (raw: string): [number, number, number, number] | null => {
      const m = /^rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[\s,/]+([\d.]+))?\s*\)$/i.exec(raw.trim());
      if (!m) return null;
      return [
        Number.parseFloat(m[1] ?? "0"),
        Number.parseFloat(m[2] ?? "0"),
        Number.parseFloat(m[3] ?? "0"),
        m[4] === undefined ? 1 : Number.parseFloat(m[4]),
      ];
    };

    const blend = (
      fg: [number, number, number, number],
      bg: [number, number, number],
    ): [number, number, number] => {
      const a = fg[3];
      return [
        fg[0] * a + bg[0] * (1 - a),
        fg[1] * a + bg[1] * (1 - a),
        fg[2] * a + bg[2] * (1 - a),
      ];
    };

    const effectiveBg = (el: Element): [number, number, number] => {
      const chain: [number, number, number, number][] = [];
      let cur: Element | null = el;
      while (cur) {
        const parsed = parseRgba(getComputedStyle(cur).backgroundColor);
        if (parsed && parsed[3] > 0) {
          chain.unshift(parsed);
          if (parsed[3] >= 0.999) break;
        }
        cur = cur.parentElement;
      }
      let rgb: [number, number, number] = [255, 255, 255];
      for (const layer of chain) rgb = blend(layer, rgb);
      return rgb;
    };

    const lum = (rgb: [number, number, number]): number => {
      const ch = (v: number) => {
        const s = v / 255;
        return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
      };
      return 0.2126 * ch(rgb[0]) + 0.7152 * ch(rgb[1]) + 0.0722 * ch(rgb[2]);
    };

    const contrast = (a: [number, number, number], b: [number, number, number]): number => {
      const la = lum(a);
      const lb = lum(b);
      return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
    };

    const describe = (el: Element): string => {
      const tag = el.tagName.toLowerCase();
      const cls = typeof el.className === "string" && el.className.trim() ? `.${el.className.trim().split(/\s+/).slice(0, 2).join(".")}` : "";
      const txt = (el.textContent ?? "").trim().replace(/\s+/g, " ").slice(0, 32);
      return `${tag}${cls}${txt ? `("${txt}")` : ""}`;
    };

    // 1. Hujjat va landmark'lar (WCAG 3.1.1, 2.4.1, 2.4.2, 1.3.1; #584)
    if (document.documentElement.lang !== "uz") {
      violations.push(`html[lang] must be "uz", got "${document.documentElement.lang}"`);
    }
    if (!document.title.trim()) {
      violations.push("document.title is empty");
    } else if (!document.title.endsWith(" — MLab")) {
      violations.push(`document.title must be route-specific ("{page} — MLab"), got "${document.title}"`);
    }
    const mains = document.querySelectorAll("main");
    if (mains.length !== 1) violations.push(`expected 1 <main>, found ${mains.length}`);
    const mainTarget = document.getElementById("main");
    if (!mainTarget || mainTarget.tagName !== "MAIN") {
      violations.push('missing <main id="main"> target for skip-link');
    }
    if (document.querySelectorAll("header").length < 1) violations.push("missing <header> landmark");
    const skipLink = document.querySelector<HTMLAnchorElement>('header a.skip-link[href="#main"]');
    if (!skipLink || !(skipLink.textContent ?? "").trim()) {
      violations.push('missing skip-link <a class="skip-link" href="#main"> in header');
    }

    // 1b. Ichma-ich aside landmark yo'qligi (axe: landmark-complementary-is-top-level)
    for (const aside of document.querySelectorAll("aside, [role='complementary']")) {
      if (!isVisible(aside)) continue;
      const parentLandmark = aside.parentElement?.closest(
        'main, aside, header, footer, nav, section[aria-label], section[aria-labelledby], [role="main"], [role="complementary"], [role="region"]',
      );
      if (parentLandmark) {
        violations.push(`nested complementary landmark inside ${describe(parentLandmark)}: ${describe(aside)}`);
      }
    }

    // 1c. Bo'sh <th> yo'qligi (axe: empty-table-header)
    for (const th of document.querySelectorAll("th")) {
      if (!isVisible(th)) continue;
      if (th.getAttribute("aria-hidden") === "true") continue;
      if (!(th.textContent ?? "").trim()) {
        violations.push(`empty <th> without accessible text: ${describe(th)}`);
      }
    }

    // 2. Sarlavha iyerarxiyasi (WCAG 1.3.1)
    const headings = Array.from(document.querySelectorAll("h1,h2,h3,h4,h5,h6")).filter(isVisible);
    if (!headings.some((h) => h.tagName === "H1")) violations.push("missing visible <h1>");
    let prevLevel = 0;
    for (const h of headings) {
      const level = Number(h.tagName.slice(1));
      if (prevLevel > 0 && level > prevLevel + 1) {
        violations.push(`skipped heading level: h${prevLevel} -> ${describe(h)}`);
      }
      prevLevel = level;
    }

    // 3. Takroriy id yo'qligi (WCAG 4.1.1)
    const seenIds = new Set<string>();
    for (const el of document.querySelectorAll("[id]")) {
      const id = el.id;
      if (!id) continue;
      if (seenIds.has(id)) violations.push(`duplicate id="${id}"`);
      seenIds.add(id);
    }

    // 4. Rasmlar, tugmalar, havolalar va forma maydonlari (WCAG 1.1.1, 1.3.1, 4.1.2)
    for (const img of document.querySelectorAll("img")) {
      if (!isVisible(img)) continue;
      if (img.getAttribute("aria-hidden") === "true" || img.getAttribute("role") === "presentation") continue;
      if (!img.getAttribute("alt")?.trim()) violations.push(`img missing alt: ${describe(img)}`);
    }

    const hasName = (el: Element): boolean => {
      if (el.getAttribute("aria-label")?.trim()) return true;
      const labelledBy = el.getAttribute("aria-labelledby")?.trim();
      if (labelledBy && labelledBy.split(/\s+/).some((id) => document.getElementById(id)?.textContent?.trim())) {
        return true;
      }
      if (el.getAttribute("title")?.trim()) return true;
      if ((el.textContent ?? "").trim().length > 0) return true;
      return Array.from(el.querySelectorAll("img[alt]")).some((i) => !!i.getAttribute("alt")?.trim());
    };

    for (const btn of document.querySelectorAll("button, a[href]")) {
      if (!isVisible(btn)) continue;
      if (btn.getAttribute("aria-hidden") === "true") continue;
      if (!hasName(btn)) violations.push(`interactive control missing accessible name: ${describe(btn)}`);
    }

    for (const field of document.querySelectorAll("input, select, textarea")) {
      if (!isVisible(field)) continue;
      if (field instanceof HTMLInputElement && field.type === "hidden") continue;
      if (field.closest(".cm-editor")) continue;
      const labels = (field as HTMLInputElement).labels;
      const labelled =
        (labels && labels.length > 0) ||
        !!field.getAttribute("aria-label")?.trim() ||
        !!field.getAttribute("aria-labelledby")?.trim() ||
        !!field.getAttribute("title")?.trim();
      if (!labelled) violations.push(`form field missing label: ${describe(field)}`);
    }

    // 5. Jonli WCAG 2.1 AA kontrast tekshiruvi (WCAG 1.4.3)
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const checked = new Set<Element>();
    let node: Node | null;
    while ((node = walker.nextNode())) {
      if (!node.textContent?.trim()) continue;
      const el = node.parentElement;
      if (!el || checked.has(el) || !isVisible(el)) continue;
      checked.add(el);
      if (el.matches(":disabled") || el.closest(":disabled")) continue;
      const style = getComputedStyle(el);
      const fgRgba = parseRgba(style.color);
      if (!fgRgba) continue;
      const bgRgb = effectiveBg(el);
      const fgRgb = blend(fgRgba, bgRgb);
      const ratio = contrast(fgRgb, bgRgb);
      const fontSize = Number.parseFloat(style.fontSize);
      const weight = Number.parseInt(style.fontWeight, 10) || 400;
      const isLarge = fontSize >= 24 || (fontSize >= 18.66 && weight >= 700);
      const minRatio = isLarge ? 3.0 : 4.5;
      if (ratio < minRatio - 0.05) {
        violations.push(
          `contrast ${ratio.toFixed(2)}:1 (< ${minRatio}:1) on ${describe(el)} fg=${style.color} bg=rgb(${bgRgb.map(Math.round).join(",")})`,
        );
      }
    }

    // 6. Gorizontal scroll yo'qligi (WCAG 1.4.10)
    if (document.documentElement.scrollWidth > maxWidth) {
      violations.push(`horizontal overflow: scrollWidth=${document.documentElement.scrollWidth} > ${maxWidth}`);
    }

    return violations;
  }, viewportWidth);
}

for (const theme of ["light", "dark"] as const satisfies readonly Theme[]) {
  test(`UI-05 WCAG 2.1 AA (${theme}): asosiy sahifalarda jiddiy qulaylik va kontrast xatosi yo'q`, async ({
    page,
  }, testInfo) => {
    const screenshotDir = process.env.PW_SCREENSHOT_DIR;
    if (screenshotDir) mkdirSync(screenshotDir, { recursive: true });

    await page.addInitScript((mode) => {
      window.localStorage.setItem("mlab-theme", mode);
    }, theme);

    const pageErrors: string[] = [];
    page.on("pageerror", (err) => pageErrors.push(err.message));

    for (const item of AUDIT_PAGES) {
      pageErrors.length = 0;
      await page.unrouteAll({ behavior: "ignoreErrors" });
      await installMocks(page, item.role);
      await page.setViewportSize({ width: 1280, height: 768 });
      await page.goto(item.path);
      await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
      await expect(page.getByText(item.readyText).first()).toBeVisible();
      if (item.afterLoad) await item.afterLoad(page);
      expect(pageErrors, `[${theme}][${item.id}] pageerror`).toEqual([]);

      const violations1280 = await runWcagAudit(page, 1280);
      expect(violations1280, `[${theme}][${item.id}][1280] WCAG violations`).toEqual([]);

      if (screenshotDir && item.screenshot) {
        await page.screenshot({
          path: join(screenshotDir, `${testInfo.project.name}-${item.id}-${theme}-1280.png`),
          fullPage: true,
        });
      }

      // Klaviatura fokusi ishlaydi (WCAG 2.1.1)
      await page.locator("header a").first().focus();
      await page.keyboard.press("Tab");
      const activeTag = await page.evaluate(() => document.activeElement?.tagName ?? "");
      expect(["A", "BUTTON", "INPUT", "SELECT", "TEXTAREA"], `[${theme}][${item.id}] Tab focus`).toContain(activeTag);

      // 1920x1080 da gorizontal scroll va maket sinovi
      if (item.screenshot) {
        await page.evaluate(() => {
          if (document.activeElement instanceof HTMLElement) document.activeElement.blur();
        });
        await page.setViewportSize({ width: 1920, height: 1080 });
        const overflow1920 = await page.evaluate(() => document.documentElement.scrollWidth);
        expect(overflow1920, `[${theme}][${item.id}][1920] overflow`).toBeLessThanOrEqual(1920);
        if (screenshotDir) {
          await page.screenshot({
            path: join(screenshotDir, `${testInfo.project.name}-${item.id}-${theme}-1920.png`),
            fullPage: true,
          });
        }
      }
    }

    // #584: pending talaba /topics/M01 sahifasida h1, skip-link va route-specific title bor
    await page.unrouteAll({ behavior: "ignoreErrors" });
    await installMocks(page, "student");
    await page.route("**/api/course/topics/M01/lecture", (route) =>
      route.fulfill({ status: 403, contentType: "application/json", body: JSON.stringify({ detail: "pending" }) }),
    );
    await page.setViewportSize({ width: 1280, height: 768 });
    await page.goto("/topics/M01");
    await expect(page.getByRole("alert")).toContainText(messages["topics.noAccess"]);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    const pendingViolations = await runWcagAudit(page, 1280);
    expect(pendingViolations, `[${theme}][pending-lecture] WCAG violations`).toEqual([]);
  });
}

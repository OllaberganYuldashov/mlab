import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/**
 * NFR-12, COM-02, COM-03, ACC-03, SEC-02 (#585):
 * - "E'lon berish" tugmasini ikki marta tez bosish (dblclick) faqat bitta e'lon yaratadi;
 * - Xavfli amallar (oynani yopish, e'lon/chat xabarini o'chirish, havolani o'chirish) tasdiq dialogini talab qiladi;
 * - Qatordagi xavfli tugmalar konturli (btn-danger-outline), to'liq qizil (btn-danger) faqat tasdiq dialogida;
 * - AI tutor boshqaruvi role="switch" bilan ishlaydi.
 */
test("NFR-12 (#585): e'lon dblclick bitta e'lon yaratadi, xavfli amallar tasdiq dialogi va AI switch", async ({
  page,
}) => {
  let hasJoinToken = true;
  let aiEnabled = true;
  let announcementPosts = 0;
  let announcements: Array<{
    id: number;
    text: string;
    author: string;
    created_at: string;
    updated_at: string;
  }> = [];
  const chatMessages = [
    {
      id: 1,
      text: "Moderatsiya xabari",
      author: { id: 1, full_name: "Ali Valiyev", role: "student", photo_url: null },
      created_at: "2026-12-10T05:00:00Z",
      deleted: false,
      scope: "section",
      topic: null,
      recipient_ids: [],
      image_url: null,
    },
  ];
  const windows = [
    {
      topic: { code: "M01", title: "Kirish", order: 1 },
      mode: "open_now",
      proctored: false,
      state: { status: "open", opens_at: "2026-12-10T05:00:00Z", closes_at: null },
    },
  ];
  const baseValues = {
    ai_enabled: true,
    ai_max_mode: "explain",
    practice_after_close: false,
    late_hours: 0,
    chat_enabled: true,
    late_penalty_percent: 0,
  };

  await page.context().addCookies([
    { name: "csrftoken", value: "e2e", url: "http://localhost:4173" },
  ]);
  await page.route("**/ws/**", (route) => route.abort());
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const key = `${req.method()} ${url.pathname}`;
    const json = (status: number, body: unknown) =>
      route.fulfill({
        status,
        contentType: "application/json",
        body: JSON.stringify(body),
      });

    if (key === "GET /api/auth/me") {
      return json(200, {
        hemis_id: "100000000001",
        full_name: "Ustoz",
        role: "instructor",
        direction: null,
        must_change_password: false,
      });
    }
    if (key === "GET /api/sections") {
      return json(200, {
        results: [
          {
            id: 5,
            name: "ML-21",
            direction: 1,
            capacity: 30,
            join_enabled: true,
            approved_count: 1,
            has_join_token: hasJoinToken,
          },
        ],
      });
    }
    if (key === "GET /api/sections/5") {
      return json(200, {
        id: 5,
        name: "ML-21",
        direction: 1,
        capacity: 30,
        join_enabled: true,
        approved_count: 1,
        has_join_token: hasJoinToken,
      });
    }
    if (key === "DELETE /api/sections/5/join-token") {
      hasJoinToken = false;
      return route.fulfill({ status: 204, body: "" });
    }
    if (key === "GET /api/sections/5/members") {
      return json(200, { results: [] });
    }
    if (key === "GET /api/sections/5/settings") {
      return json(200, {
        course_defaults: baseValues,
        overrides: {
          ai_enabled: aiEnabled,
          ai_max_mode: null,
          practice_after_close: null,
          late_hours: null,
          chat_enabled: null,
        },
        effective: { ...baseValues, ai_enabled: aiEnabled },
      });
    }
    if (key === "POST /api/sections/5/ai/disable") {
      aiEnabled = false;
      return json(200, {
        course_defaults: baseValues,
        overrides: {
          ai_enabled: false,
          ai_max_mode: null,
          practice_after_close: null,
          late_hours: null,
          chat_enabled: null,
        },
        effective: { ...baseValues, ai_enabled: false },
      });
    }
    if (key === "GET /api/sections/5/windows") {
      return json(200, { server_time: "2026-12-10T05:10:00Z", windows });
    }
    if (key === "POST /api/sections/5/windows/M01/close") {
      Object.assign(windows[0] ?? {}, {
        mode: "closed",
        state: { status: "closed", opens_at: null, closes_at: null },
      });
      return json(200, windows[0]);
    }
    if (key === "GET /api/sections/5/deadlines") {
      return json(200, { deadlines: [] });
    }
    if (key === "GET /api/sections/5/announcements") {
      return json(200, { announcements: [...announcements].reverse() });
    }
    if (key === "POST /api/sections/5/announcements") {
      announcementPosts += 1;
      await new Promise((resolve) => setTimeout(resolve, 120));
      const { text } = req.postDataJSON() as { text: string };
      const now = new Date().toISOString();
      const item = {
        id: announcements.length + 1,
        text,
        author: "Ustoz",
        created_at: now,
        updated_at: now,
      };
      announcements.push(item);
      return json(201, item);
    }
    const delAnn = /^DELETE \/api\/sections\/5\/announcements\/(\d+)$/.exec(key);
    if (delAnn) {
      announcements = announcements.filter((a) => a.id !== Number(delAnn[1]));
      return route.fulfill({ status: 204, body: "" });
    }
    if (key === "GET /api/sections/5/chat") {
      return json(200, {
        messages: [...chatMessages],
        next_before: null,
        chat_enabled: true,
      });
    }
    if (key === "DELETE /api/sections/5/chat/1") {
      Object.assign(chatMessages[0] ?? {}, { deleted: true, text: "" });
      return route.fulfill({ status: 204, body: "" });
    }
    return json(404, {});
  });

  // 1. E'lonlar: dblclick -> faqat 1 e'lon; o'chirish -> tasdiq dialogi
  await page.goto("/sections/5/chat");
  const annRegion = page.getByRole("region", {
    name: messages["announcements.title"],
  });
  await annRegion
    .getByRole("textbox", { name: messages["announcements.label"] })
    .fill("Ikki marta bosilmasin");
  await annRegion
    .getByRole("button", { name: messages["announcements.publish"] })
    .dblclick();

  await expect(annRegion.getByText("Ikki marta bosilmasin")).toHaveCount(1);
  expect(announcementPosts).toBe(1);

  const annDelBtn = annRegion.getByRole("button", {
    name: messages["announcements.delete"],
  });
  await expect(annDelBtn).toHaveClass(/btn-danger-outline/);
  await annDelBtn.click();
  const annDialog = page.getByRole("dialog");
  await expect(annDialog).toBeVisible();
  await annDialog
    .getByRole("button", { name: messages["announcements.cancel"] })
    .click();
  await expect(annDialog).toHaveCount(0);
  await expect(annRegion.getByText("Ikki marta bosilmasin")).toBeVisible();

  await annDelBtn.click();
  const annConfirm = page
    .getByRole("dialog")
    .getByRole("button", { name: messages["announcements.deleteConfirmOk"] });
  await expect(annConfirm).toHaveClass(/\bbtn-danger\b/);
  await annConfirm.click();
  await expect(annRegion.getByText(messages["announcements.empty"])).toBeVisible();

  // 2. Chat xabarini o'chirish -> tasdiq dialogi
  const chatRegion = page.getByRole("region", { name: messages["chat.title"] });
  await chatRegion
    .getByRole("button", {
      name: messages["chat.delete"].replace("{name}", "Ali Valiyev"),
    })
    .click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: messages["announcements.cancel"] })
    .click();
  await expect(chatRegion).toContainText("Moderatsiya xabari");

  await chatRegion
    .getByRole("button", {
      name: messages["chat.delete"].replace("{name}", "Ali Valiyev"),
    })
    .click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: messages["chat.deleteConfirmOk"] })
    .click();
  await expect(chatRegion).toContainText(messages["chat.deleted"]);

  // 3. Oynani yopish (Sozlash dialogi -> Yopiq -> Saqlash) -> tasdiq dialogi
  await page
    .getByRole("tab", { name: messages["section.tab.windows"] })
    .click();
  const row = page.getByRole("row", { name: /M01 Kirish/ });
  const configureBtn = row.getByRole("button", {
    name: messages["windows.configure"],
  });
  await configureBtn.click();
  const cfgDialog = page.getByRole("dialog");
  await cfgDialog.getByRole("radio", { name: messages["windows.closed"] }).check();
  await cfgDialog
    .getByRole("button", { name: messages["windows.dialog.save"] })
    .click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: messages["announcements.cancel"] })
    .click();
  await expect(row).toContainText(messages["windows.open"]);

  await configureBtn.click();
  const cfgDialog2 = page.getByRole("dialog");
  await cfgDialog2.getByRole("radio", { name: messages["windows.closed"] }).check();
  await cfgDialog2
    .getByRole("button", { name: messages["windows.dialog.save"] })
    .click();
  const closeConfirmBtn = page
    .getByRole("dialog")
    .getByRole("button", { name: messages["windows.closeConfirmOk"] });
  await expect(closeConfirmBtn).toHaveClass(/\bbtn-danger\b/);
  await closeConfirmBtn.click();
  await expect(row).toContainText(messages["windows.closed"]);

  // 4. AI tutor -> role="switch"
  await page
    .getByRole("tab", { name: messages["section.tab.settings"] })
    .click();
  const aiSwitch = page.getByRole("switch", {
    name: messages["settings.ai_enabled"],
  });
  await expect(aiSwitch).toHaveAttribute("aria-checked", "true");
  await aiSwitch.click();
  await expect(aiSwitch).toHaveAttribute("aria-checked", "false");

  // 5. Havolani o'chirish -> tasdiq dialogi
  await page
    .getByRole("tab", { name: messages["section.tab.members"] })
    .click();
  const disableBtn = page.getByRole("button", {
    name: messages["section.link.disable"],
  });
  await expect(disableBtn).toHaveClass(/btn-danger-outline/);
  await disableBtn.click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: messages["announcements.cancel"] })
    .click();
  await expect(disableBtn).toBeVisible();

  await disableBtn.click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: messages["section.link.disableConfirmOk"] })
    .click();
  await expect(page.getByText(messages["section.link.none"])).toBeVisible();
});

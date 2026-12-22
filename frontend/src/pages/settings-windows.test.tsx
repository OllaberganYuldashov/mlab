import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { localToIso, showTime, uzDateToIso } from "../datetime";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";

const TEACHER = { hemis_id: "100000000001", full_name: "Ustoz", role: "instructor", direction: null, must_change_password: false };
const SECTION = { id: 5, name: "ML-21", direction: 1, capacity: 30, join_enabled: true, approved_count: 0, has_join_token: false };
const VALUES = { ai_enabled: true, ai_max_mode: "explain", practice_after_close: false, late_hours: 0, chat_enabled: true };
type Overrides = Record<keyof typeof VALUES, boolean | string | number | null>;
const NULLS: Overrides = { ai_enabled: null, ai_max_mode: null, practice_after_close: null, late_hours: null, chat_enabled: null };
const settings = (overrides: Overrides = NULLS, effective: Record<string, unknown> = VALUES) => ({
  course_defaults: { ...VALUES, late_penalty_percent: 0 },
  overrides,
  effective: { ...effective, late_penalty_percent: 0 },
});
const ROWS = [
  { topic: { code: "M01", title: "Kirish", order: 1 }, mode: "closed", proctored: false, state: { status: "closed", opens_at: null, closes_at: null } },
  { topic: { code: "M02", title: "Regressiya", order: 2 }, mode: "open_now", proctored: false, state: { status: "open", opens_at: "2026-12-01T05:00:00Z", closes_at: "2026-12-01T06:20:00Z" } },
  { topic: { code: "M03", title: "Tasniflash", order: 3 }, mode: "scheduled", proctored: true, state: { status: "upcoming", opens_at: "2026-12-08T05:00:00Z", closes_at: "2026-12-08T06:20:00Z" } },
];

type Handlers = Parameters<typeof mockApi>[0];

function api(extra: Handlers = {}) {
  return mockApi({
    "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
    "GET /api/sections": () => ({ status: 200, body: { results: [SECTION] } }),
    "GET /api/sections/5": () => ({ status: 200, body: SECTION }),
    "GET /api/sections/5/members?status=pending": () => ({ status: 200, body: { results: [] } }),
    "GET /api/sections/5/members?status=approved": () => ({ status: 200, body: { results: [] } }),
    "GET /api/sections/5/settings": () => ({ status: 200, body: settings() }),
    "GET /api/sections/5/windows": () => ({ status: 200, body: { server_time: "2026-12-01T05:10:00Z", windows: ROWS } }),
    "GET /api/sections/5/deadlines": () => ({ status: 200, body: { deadlines: [] } }),
    ...extra,
  });
}

beforeEach(() => {
  document.cookie = "csrftoken=tok";
  window.history.replaceState(null, "", "/sections/5");
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("datetime yordamchilari", () => {
  it("Asia/Tashkent'da kk.oo.yyyy SS:DD formatida ko'rsatadi va o'zbekcha kiritishni o'qiydi", () => {
    expect(showTime("2026-12-01T05:00:00Z")).toBe("01.12.2026 10:00");
    expect(showTime("2026-12-01T19:05:00Z")).toBe("02.12.2026 00:05");
    expect(showTime(null)).toBe("—");
    expect(showTime("not-a-date")).toBe("—");
    expect(localToIso("")).toBeNull();
    expect(localToIso("emas")).toBeNull();
    expect(localToIso("31.02.2026 10:00")).toBeNull();
    expect(localToIso("25.12.2026 14:30")).toBe("2026-12-25T09:30:00.000Z");
    expect(localToIso("2026-12-01T10:00")).toMatch(/^2026-12-01T/);
    expect(uzDateToIso("01.12.2026")).toBe("2026-12-01");
    expect(uzDateToIso("2026-12-01")).toBe("2026-12-01");
  });
});

describe("guruh sozlamalari (SET-01..05)", () => {
  beforeEach(() => {
    window.history.replaceState(null, "", "/sections/5/settings");
  });

  it("AI tutorni bir tugmada o'chiradi (SET-02)", async () => {
    const calls = api({
      "POST /api/sections/5/ai/disable": () => ({ status: 200, body: settings({ ...NULLS, ai_enabled: false }, { ...VALUES, ai_enabled: false }) }),
    });
    render(<App />);
    const user = userEvent.setup();
    const sw = await screen.findByRole("switch", { name: messages["settings.ai_enabled"] });
    expect(sw).toHaveAttribute("aria-checked", "true");
    await user.click(sw);
    expect(await screen.findByText("AI tutor hozir: O'chirilgan")).toBeInTheDocument();
    expect(sw).toHaveAttribute("aria-checked", "false");
    expect(calls.find((c) => c.path.endsWith("/ai/disable"))?.csrf).toBe("tok");
  });

  it("override saqlanadi; kurs qiymatiga qaytarish null yuboradi", async () => {
    const calls = api({
      "PATCH /api/sections/5/settings": (c) => ({ status: 200, body: settings(c.body as typeof NULLS) }),
    });
    render(<App />);
    const user = userEvent.setup();
    await user.selectOptions(await screen.findByLabelText(messages["settings.ai_max_mode"]), "guide");
    await user.selectOptions(screen.getByLabelText(messages["settings.chat_enabled"]), "false");
    await user.type(screen.getByLabelText(messages["settings.late_hours"]), "24");
    await user.click(screen.getByRole("button", { name: messages["settings.save"] }));
    expect(await screen.findByText(messages["settings.saved"])).toBeInTheDocument();
    expect(calls.find((c) => c.method === "PATCH")?.body).toEqual({
      ai_enabled: null,
      ai_max_mode: "guide",
      practice_after_close: null,
      late_hours: 24,
      chat_enabled: false,
    });
    await user.selectOptions(screen.getByLabelText(messages["settings.ai_max_mode"]), "");
    await user.clear(screen.getByLabelText(messages["settings.late_hours"]));
    await user.click(screen.getByRole("button", { name: messages["settings.save"] }));
    await waitFor(() =>
      expect(calls.filter((c) => c.method === "PATCH").at(-1)?.body).toMatchObject({ ai_max_mode: null, late_hours: null }),
    );
  });

  it("saqlash xatosi va yuklash xatosi", async () => {
    api({ "PATCH /api/sections/5/settings": () => ({ status: 400, body: { late_hours: ["Juda katta."] } }) });
    render(<App />);
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: messages["settings.save"] }));
    expect(await screen.findByText("Juda katta.")).toBeInTheDocument();
    cleanup();
    api({ "GET /api/sections/5/settings": () => ({ status: 500 }) });
    render(<App />);
    await waitFor(() => expect(screen.getAllByRole("alert").length).toBeGreaterThan(0));
  });
});

describe("kirish oynalari (ACC-03, ACC-04, ACC-09)", () => {
  beforeEach(() => {
    window.history.replaceState(null, "", "/sections/5/windows");
  });

  it("har mavzu holati, Nazorat nishoni va bitta Sozlash tugmasi ko'rinadi (qatorda input yo'q)", async () => {
    api();
    render(<App />);
    const table = await screen.findByRole("table");
    const m01Row = within(table).getByText("M01 Kirish").closest("tr") as HTMLElement;
    const m02Row = within(table).getByText("M02 Regressiya").closest("tr") as HTMLElement;
    const m03Row = within(table).getByText("M03 Tasniflash").closest("tr") as HTMLElement;

    expect(m01Row).toHaveTextContent(messages["windows.closed"]);
    expect(m01Row).not.toHaveTextContent(messages["windows.proctoredBadge"]);
    expect(m02Row).toHaveTextContent(/Ochiq · .*11:20 gacha/);
    expect(m02Row).not.toHaveTextContent(messages["windows.proctoredBadge"]);
    expect(m03Row).toHaveTextContent(/Rejalashtirilgan · Ochiladi: .*10:00/);
    expect(m03Row).toHaveTextContent(messages["windows.proctoredBadge"]);

    for (const row of [m01Row, m02Row, m03Row]) {
      expect(within(row).getAllByRole("button")).toHaveLength(1);
      expect(within(row).getByRole("button", { name: messages["windows.configure"] })).toBeInTheDocument();
      expect(row.querySelectorAll("input")).toHaveLength(0);
    }
  });

  it("Sozlash dialogi: hozir ochish (proctored true/false, daqiqa), yopish tasdig'i va jadvalga qo'yish", async () => {
    const calls = api({
      "POST /api/sections/5/windows/M01/open-now": () => ({ status: 200, body: ROWS[1] }),
      "POST /api/sections/5/windows/M02/close": () => ({ status: 200, body: ROWS[0] }),
      "PUT /api/sections/5/windows/M01": () => ({ status: 200, body: ROWS[2] }),
    });
    render(<App />);
    const user = userEvent.setup();

    // 1. M01: Hozir ochish (80 daqiqa, proctored: true)
    const m01 = (await screen.findByText("M01 Kirish")).closest("tr") as HTMLElement;
    await user.click(within(m01).getByRole("button", { name: messages["windows.configure"] }));
    let dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByRole("radio", { name: messages["windows.closed"] })).toBeChecked();

    await user.click(within(dialog).getByRole("radio", { name: messages["windows.openNow"] }));
    const minutesInput = within(dialog).getByLabelText(messages["windows.dialog.minutesLabel"]);
    expect(minutesInput).toHaveValue(90);
    await user.clear(minutesInput);
    await user.type(minutesInput, "80");
    await user.click(within(dialog).getByLabelText(messages["windows.proctored"]));
    await user.click(within(dialog).getByRole("button", { name: messages["windows.dialog.save"] }));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());

    // 2. M01: Hozir ochish (bo'sh daqiqa = muddatsiz, proctored: false)
    await user.click(within(m01).getByRole("button", { name: messages["windows.configure"] }));
    dialog = await screen.findByRole("dialog");
    await user.click(within(dialog).getByRole("radio", { name: messages["windows.openNow"] }));
    await user.clear(within(dialog).getByLabelText(messages["windows.dialog.minutesLabel"]));
    await user.click(within(dialog).getByRole("button", { name: messages["windows.dialog.save"] }));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());

    // 3. M02 (ochiq): Yopiq tanlab saqlash -> ConfirmDialog -> tasdiqlash -> POST /close
    const m02 = screen.getByText("M02 Regressiya").closest("tr") as HTMLElement;
    await user.click(within(m02).getByRole("button", { name: messages["windows.configure"] }));
    dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByRole("radio", { name: messages["windows.openNow"] })).toBeChecked();
    await user.click(within(dialog).getByRole("radio", { name: messages["windows.closed"] }));
    await user.click(within(dialog).getByRole("button", { name: messages["windows.dialog.save"] }));
    const confirmDialog = await screen.findByRole("dialog");
    await user.click(within(confirmDialog).getByRole("button", { name: messages["windows.closeConfirmOk"] }));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());

    // 4. M01: Jadvalga qo'yish (Toshkent vaqti + proctored: true)
    await user.click(within(m01).getByRole("button", { name: messages["windows.configure"] }));
    dialog = await screen.findByRole("dialog");
    await user.click(within(dialog).getByRole("radio", { name: messages["windows.schedule"] }));
    const opensInput = within(dialog).getByLabelText(messages["windows.dialog.opensAtLabel"]);
    const closesInput = within(dialog).getByLabelText(messages["windows.dialog.closesAtLabel"]);
    expect(opensInput).toHaveAttribute("type", "datetime-local");
    expect(closesInput).toHaveAttribute("type", "datetime-local");
    await user.type(opensInput, "2026-12-01T10:00");
    await user.type(closesInput, "2026-12-01T11:20");
    await user.click(within(dialog).getByLabelText(messages["windows.proctored"]));
    await user.click(within(dialog).getByRole("button", { name: messages["windows.dialog.save"] }));
    await waitFor(() => expect(calls.some((c) => c.method === "PUT")).toBe(true));

    const openNowCalls = calls.filter((c) => c.path.endsWith("/M01/open-now"));
    expect(openNowCalls[0]?.body).toEqual({ minutes: 80, proctored: true });
    expect(openNowCalls[1]?.body).toEqual({ proctored: false });
    expect(calls.some((c) => c.path.endsWith("/M02/close"))).toBe(true);
    expect(calls.find((c) => c.method === "PUT")?.body).toEqual({
      mode: "scheduled",
      opens_at: "2026-12-01T05:00:00.000Z",
      closes_at: "2026-12-01T06:20:00.000Z",
      proctored: true,
    });
  });

  it("mavjud rejalashtirilgan oyna Sozlash dialogida Toshkent vaqti va nazorat holati bilan ochiladi", async () => {
    api();
    render(<App />);
    const user = userEvent.setup();
    const m03 = (await screen.findByText("M03 Tasniflash")).closest("tr") as HTMLElement;
    await user.click(within(m03).getByRole("button", { name: messages["windows.configure"] }));
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByRole("radio", { name: messages["windows.schedule"] })).toBeChecked();
    expect(within(dialog).getByLabelText(messages["windows.dialog.opensAtLabel"])).toHaveValue("2026-12-08T10:00");
    expect(within(dialog).getByLabelText(messages["windows.dialog.closesAtLabel"])).toHaveValue("2026-12-08T11:20");
    expect(within(dialog).getByLabelText(messages["windows.proctored"])).toBeChecked();
  });

  it("dialog fokus tuzog'i (useDialogFocus): Tab aylanadi, Escape yopadi va fokus Sozlash tugmasiga qaytadi", async () => {
    api();
    render(<App />);
    const user = userEvent.setup();
    const m01 = (await screen.findByText("M01 Kirish")).closest("tr") as HTMLElement;
    const triggerBtn = within(m01).getByRole("button", { name: messages["windows.configure"] });
    await user.click(triggerBtn);

    const dialog = await screen.findByRole("dialog");
    expect(dialog.contains(document.activeElement)).toBe(true);

    // Shift+Tab birinchi elementdan oxirgisiga aylanadi
    await user.keyboard("{Shift>}{Tab}{/Shift}");
    expect(document.activeElement).toBe(
      within(dialog).getByRole("button", { name: messages["windows.dialog.cancel"] }),
    );
    // Tab oxirgi elementdan birinchisiga qaytadi
    await user.keyboard("{Tab}");
    expect(dialog.contains(document.activeElement)).toBe(true);

    // Escape yopadi va fokusni trigger tugmaga qaytaradi
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(document.activeElement).toBe(triggerBtn);
  });

  it("server va forma xatolari dialogda ko'rsatiladi", async () => {
    api({
      "PUT /api/sections/5/windows/M01": () => ({ status: 400, body: { non_field_errors: ["Yopilish vaqti ochilishdan keyin bo'lishi kerak."] } }),
      "POST /api/sections/5/windows/M01/open-now": () => ({ status: 500 }),
    });
    render(<App />);
    const user = userEvent.setup();
    const m01 = (await screen.findByText("M01 Kirish")).closest("tr") as HTMLElement;
    await user.click(within(m01).getByRole("button", { name: messages["windows.configure"] }));
    const dialog = await screen.findByRole("dialog");

    // Bo'sh jadval vaqtlari -> mijoz xatosi
    await user.click(within(dialog).getByRole("radio", { name: messages["windows.schedule"] }));
    await user.click(within(dialog).getByRole("button", { name: messages["windows.dialog.save"] }));
    expect(await within(dialog).findByRole("alert")).toHaveTextContent(messages["windows.dialog.scheduleRequiredError"]);

    // Yopilish vaqti ochilishdan oldin -> mijoz xatosi
    await user.type(within(dialog).getByLabelText(messages["windows.dialog.opensAtLabel"]), "2026-12-01T12:00");
    await user.type(within(dialog).getByLabelText(messages["windows.dialog.closesAtLabel"]), "2026-12-01T11:00");
    await user.click(within(dialog).getByRole("button", { name: messages["windows.dialog.save"] }));
    expect(await within(dialog).findByRole("alert")).toHaveTextContent(messages["windows.dialog.scheduleOrderError"]);

    // To'g'ri vaqt bilan yuborilganda server 400 xatosi
    await user.clear(within(dialog).getByLabelText(messages["windows.dialog.opensAtLabel"]));
    await user.clear(within(dialog).getByLabelText(messages["windows.dialog.closesAtLabel"]));
    await user.type(within(dialog).getByLabelText(messages["windows.dialog.opensAtLabel"]), "2026-12-01T10:00");
    await user.type(within(dialog).getByLabelText(messages["windows.dialog.closesAtLabel"]), "2026-12-01T11:20");
    await user.click(within(dialog).getByRole("button", { name: messages["windows.dialog.save"] }));
    expect(await within(dialog).findByRole("alert")).toHaveTextContent("Yopilish vaqti ochilishdan keyin bo'lishi kerak.");

    // Noto'g'ri daqiqa (0) -> mijoz xatosi
    await user.click(within(dialog).getByRole("radio", { name: messages["windows.openNow"] }));
    const minInput = within(dialog).getByLabelText(messages["windows.dialog.minutesLabel"]);
    await user.clear(minInput);
    await user.type(minInput, "0");
    await user.click(within(dialog).getByRole("button", { name: messages["windows.dialog.save"] }));
    expect(await within(dialog).findByRole("alert")).toHaveTextContent(messages["windows.dialog.minutesError"]);

    // Hozir ochishda server 500 xatosi
    await user.clear(minInput);
    await user.type(minInput, "90");
    await user.click(within(dialog).getByRole("button", { name: messages["windows.dialog.save"] }));
    expect(await within(dialog).findByRole("alert")).toHaveTextContent(messages["common.unexpectedError"]);

    // Allaqachon yopiq oynani Yopiq holatda saqlash tasdiq dialogini ochmasdan yopadi
    await user.click(within(dialog).getByRole("radio", { name: messages["windows.closed"] }));
    await user.click(within(dialog).getByRole("button", { name: messages["windows.dialog.save"] }));
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("mavzu yo'q va yuklash xatosi", async () => {
    api({ "GET /api/sections/5/windows": () => ({ status: 200, body: { server_time: "x", windows: [] } }) });
    render(<App />);
    expect(await screen.findByText(messages["windows.empty"])).toBeInTheDocument();
  });

  it("haftalik jadval: oldindan ko'rish, keyin saqlash; mavjud oynalar xatosi", async () => {
    let attempt = 0;
    const calls = api({
      "POST /api/sections/5/windows/plan": (c) => {
        const body = c.body as { preview: boolean; overwrite: boolean };
        if (!body.preview && !body.overwrite && attempt++ === 0)
          return { status: 409, body: { code: "windows_exist", detail: "Bu mavzularda oyna bor.", topics: ["M02"] } };
        return { status: 200, body: { plan: [{ topic: "M01", opens_at: "2026-12-01T05:00:00Z", closes_at: "2026-12-01T06:20:00Z" }], saved: !body.preview } };
      },
    });
    render(<App />);
    const user = userEvent.setup();
    await user.type(await screen.findByLabelText(messages["plan.start"]), "01.12.2026");
    expect(screen.getByRole("button", { name: messages["plan.apply"] })).toBeDisabled();
    await user.click(screen.getByRole("button", { name: messages["plan.preview"] }));
    expect(await screen.findByText(/M01: .*10:00/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: messages["plan.apply"] }));
    expect(await screen.findByText("Bu mavzularda oyna bor.")).toBeInTheDocument();
    await user.click(screen.getByLabelText(messages["plan.overwrite"]));
    await user.click(screen.getByRole("button", { name: messages["plan.apply"] }));
    expect(await screen.findByText(messages["plan.saved"])).toBeInTheDocument();
    const posts = calls.filter((c) => c.path.endsWith("/windows/plan"));
    expect(posts[0]?.body).toEqual({
      slots: [{ weekday: 1, time: "10:00", minutes: 80 }],
      start_date: "2026-12-01",
      preview: true,
      overwrite: false,
    });
    expect(posts.at(-1)?.body).toMatchObject({ preview: false, overwrite: true });
  });
});

describe("mustaqil topshiriq muddatlari (ACC-10)", () => {
  beforeEach(() => {
    window.history.replaceState(null, "", "/sections/5/windows");
  });

  it("muddat qo'yish va olib tashlash; xato", async () => {
    let list: { assignment: string; due_at: string }[] = [];
    const calls = api({
      "GET /api/sections/5/deadlines": () => ({ status: 200, body: { deadlines: list } }),
      "PUT /api/sections/5/deadlines/A01": (c) => {
        list = [{ assignment: "A01", due_at: (c.body as { due_at: string }).due_at }];
        return { status: 200, body: list[0] };
      },
      "DELETE /api/sections/5/deadlines/A01": () => {
        list = [];
        return { status: 204 };
      },
      "PUT /api/sections/5/deadlines/X1": () => ({ status: 404, body: {} }),
    });
    render(<App />);
    const user = userEvent.setup();
    expect(await screen.findByText(messages["deadlines.empty"])).toBeInTheDocument();
    await user.type(screen.getByLabelText(messages["deadlines.code"]), "a01");
    await user.type(screen.getByLabelText(messages["deadlines.due"]), "10.12.2026 23:59");
    await user.click(screen.getByRole("button", { name: messages["deadlines.save"] }));
    expect(await screen.findByText(/A01: /)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: messages["deadlines.remove"] }));
    expect(await screen.findByText(messages["deadlines.empty"])).toBeInTheDocument();
    await user.clear(screen.getByLabelText(messages["deadlines.code"]));
    await user.type(screen.getByLabelText(messages["deadlines.code"]), "x1");
    await user.click(screen.getByRole("button", { name: messages["deadlines.save"] }));
    expect(await screen.findByText(messages["common.unexpectedError"])).toBeInTheDocument();
    expect(calls.find((c) => c.path.endsWith("/A01") && c.method === "PUT")?.csrf).toBe("tok");
  });
});

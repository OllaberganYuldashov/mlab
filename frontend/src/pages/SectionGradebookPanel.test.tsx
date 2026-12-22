import {
  cleanup,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";
import SectionGradebookPanel from "./SectionGradebookPanel";

const TEACHER = {
  hemis_id: "100000000001",
  full_name: "Ustoz Sinov",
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
  has_join_token: false,
};

const WINDOWS = {
  windows: [
    { topic: { code: "M01", title: "ML asoslari", order: 1 } },
    { topic: { code: "M02", title: "Ma'lumotlarni tozalash", order: 2 } },
  ],
};

const GRADEBOOK = {
  columns: [
    {
      key: "A01",
      assignment: "A01",
      kind: "lab",
      topic: "M02",
      title: "Pandas va NumPy",
    },
    {
      key: "A01:independent",
      assignment: "A01",
      kind: "independent",
      topic: "M02",
      title: "Pandas va NumPy",
    },
  ],
  count: 2,
  page: 1,
  num_pages: 1,
  results: [
    {
      student: {
        id: 11,
        full_name: "Aziza Karimova",
        hemis_id: "900000000011",
      },
      cells: {
        A01: { score: "92.00", status: "graded", late: false },
        "A01:independent": { score: "80.00", status: "graded", late: true },
      },
      components: {
        practical: "36.80",
        independent: "20.00",
        knowledge: "18.00",
        activity: "10.00",
      },
      recommended: "84.80",
      total: "84.80",
      confirmed: false,
      certificate_warning: null,
    },
    {
      student: { id: 12, full_name: "Bobur Alimov", hemis_id: "900000000012" },
      cells: {
        A01: { score: null, status: "pending", late: false },
        "A01:independent": { score: null, status: "missing", late: false },
      },
      components: {
        practical: "0.00",
        independent: "0.00",
        knowledge: "15.00",
        activity: "8.00",
      },
      recommended: "23.00",
      total: "91.00",
      confirmed: true,
      certificate_warning: null,
    },
  ],
};

const SCORE_DETAIL = {
  total: "84.80",
  recommended: "84.80",
  max: 100,
  components: [
    {
      key: "practical",
      weight: 40,
      percent: "92.00",
      points: "36.80",
      available: true,
    },
    {
      key: "independent",
      weight: 25,
      percent: "80.00",
      points: "20.00",
      available: true,
    },
    {
      key: "knowledge",
      weight: 25,
      percent: "72.00",
      points: "18.00",
      available: true,
    },
    {
      key: "activity",
      weight: 10,
      percent: "100.00",
      points: "10.00",
      available: true,
    },
  ],
  confirmed: null,
  certificate_warning: null,
};

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

beforeEach(() => {
  window.history.replaceState(null, "", "/");
});

describe("SectionGradebookPanel (GRD-04, GRD-03)", () => {
  it("jurnal jadvali, katak holatlari va SectionPage gradebook tabini ko'rsatadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections": () => ({
        status: 200,
        body: { results: [SECTION] },
      }),
      "GET /api/sections/5": () => ({ status: 200, body: SECTION }),
      "GET /api/sections/5/windows": () => ({ status: 200, body: WINDOWS }),
      "GET /api/sections/5/gradebook?page=1": () => ({
        status: 200,
        body: GRADEBOOK,
      }),
    });
    window.history.replaceState(null, "", "/sections/5/gradebook");
    render(<App />);

    expect(await screen.findByText("Aziza Karimova")).toBeInTheDocument();
    expect(screen.getByText("Bobur Alimov")).toBeInTheDocument();
    // RPT-06 (#600): ism — talaba kartasiga havola.
    expect(screen.getByRole("link", { name: "Bobur Alimov" })).toHaveAttribute(
      "href",
      "/sections/5/students/12",
    );
    expect(screen.getByText("92.00")).toBeInTheDocument();
    expect(screen.getByText("80.00")).toBeInTheDocument();
    expect(screen.getByText("91.00")).toBeInTheDocument();
    const tab = screen.getByRole("tab", { name: "Baholash jurnali" });
    expect(tab).toHaveAttribute("aria-selected", "true");
  });

  it("mavzu, holat filtrlari va sahifalash bilan API ga so'rov yuboradi", async () => {
    const calls: string[] = [];
    mockApi({
      "GET /api/sections/5/windows": () => ({ status: 200, body: WINDOWS }),
      "GET /api/sections/5/gradebook?page=1": () => {
        calls.push("init");
        return { status: 200, body: { ...GRADEBOOK, num_pages: 2 } };
      },
      "GET /api/sections/5/gradebook?page=2": () => {
        calls.push("page2");
        return { status: 200, body: { ...GRADEBOOK, page: 2, num_pages: 2 } };
      },
      "GET /api/sections/5/gradebook?topic=M02&page=1": () => {
        calls.push("topic");
        return { status: 200, body: GRADEBOOK };
      },
      "GET /api/sections/5/gradebook?topic=M02&status=unconfirmed&page=1":
        () => {
          calls.push("both");
          return {
            status: 200,
            body: { ...GRADEBOOK, results: [GRADEBOOK.results[0]] },
          };
        },
    });

    const user = userEvent.setup();
    render(<SectionGradebookPanel sectionId={5} />);
    await screen.findByText("Aziza Karimova");

    await user.click(screen.getByRole("button", { name: /Keyingi/i }));
    await waitFor(() => expect(calls).toContain("page2"));

    await user.selectOptions(screen.getByLabelText(/Mavzu/i), "M02");
    await waitFor(() => expect(calls).toContain("topic"));

    await user.selectOptions(screen.getByLabelText(/Holat/i), "unconfirmed");
    await waitFor(() => expect(calls).toContain("both"));
    expect(screen.queryByText("Bobur Alimov")).not.toBeInTheDocument();
  });

  it("tavsiya ballni tasdiqlaydi va o'zgartirishda sababni majburiy tekshiradi", async () => {
    let putBody: unknown = null;
    let confirmedNow = false;
    mockApi({
      "GET /api/sections/5/windows": () => ({ status: 200, body: WINDOWS }),
      "GET /api/sections/5/gradebook?page=1": () => ({
        status: 200,
        body: confirmedNow
          ? {
              ...GRADEBOOK,
              results: [
                { ...GRADEBOOK.results[0], total: "90.00", confirmed: true },
                GRADEBOOK.results[1],
              ],
            }
          : GRADEBOOK,
      }),
      "GET /api/sections/5/students/11/score": () => ({
        status: 200,
        body: SCORE_DETAIL,
      }),
      "PUT /api/sections/5/students/11/score": (call) => {
        putBody = call.body;
        confirmedNow = true;
        return {
          status: 200,
          body: {
            ...SCORE_DETAIL,
            total: "90.00",
            confirmed: {
              score: "90.00",
              recommended: "84.80",
              overridden: true,
              reason: "Og'zaki himoya a'lo",
              confirmed_by: "Ustoz Sinov",
              confirmed_at: "2026-12-08T10:00:00Z",
            },
          },
        };
      },
    });

    const user = userEvent.setup();
    render(<SectionGradebookPanel sectionId={5} />);
    await screen.findByText("Aziza Karimova");

    const row = screen.getByText("Aziza Karimova").closest("tr");
    if (!row) throw new Error("row topilmadi");
    await user.click(within(row).getByRole("button", { name: /Tasdiqlash/i }));

    const dialog = await screen.findByRole("dialog");
    const scoreInput = within(dialog).getByLabelText(/Yakuniy ball/i);
    await user.clear(scoreInput);
    await user.type(scoreInput, "90");

    // Sababsiz saqlash bloklanishi kerak
    await user.click(within(dialog).getByRole("button", { name: /Saqlash/i }));
    expect(within(dialog).getByRole("alert")).toHaveTextContent(/sabab/i);
    expect(putBody).toBeNull();

    // Sabab kiritib saqlash
    await user.type(
      within(dialog).getByLabelText(/Sabab/i),
      "Og'zaki himoya a'lo",
    );
    await user.click(within(dialog).getByRole("button", { name: /Saqlash/i }));

    await waitFor(() =>
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument(),
    );
    expect(putBody).toEqual({ score: "90.00", reason: "Og'zaki himoya a'lo" });
    expect(await screen.findByText("90.00")).toBeInTheDocument();
  });

  it("tavsiya ball o'zgarmasa sababsiz tasdiqlaydi va Escape bilan yopiladi", async () => {
    let putBody: unknown = null;
    mockApi({
      "GET /api/sections/5/windows": () => ({ status: 200, body: WINDOWS }),
      "GET /api/sections/5/gradebook?page=1": () => ({
        status: 200,
        body: GRADEBOOK,
      }),
      "GET /api/sections/5/students/11/score": () => ({
        status: 200,
        body: SCORE_DETAIL,
      }),
      "PUT /api/sections/5/students/11/score": (call) => {
        putBody = call.body;
        return { status: 200, body: SCORE_DETAIL };
      },
    });

    const user = userEvent.setup();
    render(<SectionGradebookPanel sectionId={5} />);
    await screen.findByText("Aziza Karimova");

    const row = screen.getByText("Aziza Karimova").closest("tr");
    if (!row) throw new Error("row topilmadi");
    await user.click(within(row).getByRole("button", { name: /Tasdiqlash/i }));
    await screen.findByRole("dialog");
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

    await user.click(within(row).getByRole("button", { name: /Tasdiqlash/i }));
    const dialog = await screen.findByRole("dialog");
    await user.click(within(dialog).getByRole("button", { name: /Saqlash/i }));
    await waitFor(() =>
      expect(putBody).toEqual({ score: "84.80", reason: "" }),
    );
  });

  it("#702: ball ma'lumoti yuklanguncha maydonlar yopiq — kech javob kiritilgan ballni o'chirmaydi", async () => {
    let putBody: unknown = null;
    mockApi({
      "GET /api/sections/5/windows": () => ({ status: 200, body: WINDOWS }),
      "GET /api/sections/5/gradebook?page=1": () => ({ status: 200, body: GRADEBOOK }),
      "GET /api/sections/5/students/11/score": () => ({ status: 200, body: SCORE_DETAIL }),
      "PUT /api/sections/5/students/11/score": (call) => {
        putBody = call.body;
        return { status: 200, body: SCORE_DETAIL };
      },
    });
    // Ball tafsiloti kech keladi: test o'zi `release()` ni chaqirguncha javob kutadi.
    const fastFetch = globalThis.fetch;
    let release: () => void = () => undefined;
    const gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    vi.stubGlobal("fetch", async (input: string, init: RequestInit = {}) => {
      if ((init.method ?? "GET") === "GET" && input.endsWith("/students/11/score")) await gate;
      return fastFetch(input, init);
    });

    const user = userEvent.setup();
    render(<SectionGradebookPanel sectionId={5} />);
    const row = (await screen.findByText("Aziza Karimova")).closest("tr");
    if (!row) throw new Error("row topilmadi");
    await user.click(within(row).getByRole("button", { name: /Tasdiqlash/i }));
    const dialog = await screen.findByRole("dialog");
    const score = within(dialog).getByLabelText(messages["gradebook.modal.scoreLabel"]);
    expect(score).toHaveAttribute("readonly");
    expect(within(dialog).getByLabelText(/Sabab/)).toHaveAttribute("readonly");
    await user.click(within(dialog).getByRole("button", { name: /Saqlash/i }));
    expect(putBody).toBeNull(); // yuklanish paytida saqlanmaydi

    release();
    await waitFor(() => expect(score).not.toHaveAttribute("readonly"));
    await user.clear(score);
    await user.type(score, "91");
    await user.type(within(dialog).getByLabelText(/Sabab/), "Himoya");
    await user.click(within(dialog).getByRole("button", { name: /Saqlash/i }));
    await waitFor(() => expect(putBody).toEqual({ score: "91.00", reason: "Himoya" }));
  });

  it("Excel eksportni joriy filtrlar bilan yuklaydi va 429 xatosini ko'rsatadi", async () => {
    let exportStatus = 200;
    const exportUrls: string[] = [];
    const createObjectURL = vi.fn(() => "blob:fake-xlsx");
    const revokeObjectURL = vi.fn();
    Object.defineProperty(URL, "createObjectURL", {
      value: createObjectURL,
      configurable: true,
    });
    Object.defineProperty(URL, "revokeObjectURL", {
      value: revokeObjectURL,
      configurable: true,
    });

    const origFetch = vi.fn(async (input: RequestInfo | URL) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("gradebook.xlsx")) {
        exportUrls.push(url);
        return new Response(
          exportStatus === 200
            ? "xlsx-bytes"
            : JSON.stringify({ detail: "limit" }),
          {
            status: exportStatus,
            headers: {
              "Content-Type":
                exportStatus === 200
                  ? "application/octet-stream"
                  : "application/json",
            },
          },
        );
      }
      if (url.includes("/windows"))
        return new Response(JSON.stringify(WINDOWS), { status: 200 });
      return new Response(JSON.stringify(GRADEBOOK), { status: 200 });
    });
    vi.stubGlobal("fetch", origFetch);

    const user = userEvent.setup();
    render(<SectionGradebookPanel sectionId={5} />);
    await screen.findByText("Aziza Karimova");

    await user.selectOptions(screen.getByLabelText(/Mavzu/i), "M02");
    await user.click(screen.getByRole("button", { name: /Excel/i }));
    await waitFor(() =>
      expect(exportUrls).toContain("/api/sections/5/gradebook.xlsx?topic=M02"),
    );
    expect(createObjectURL).toHaveBeenCalled();

    exportStatus = 429;
    await user.click(screen.getByRole("button", { name: /Excel/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/ko'p/i);
  });

  it("bo'sh jurnal va tarmoq xatosidan qayta urinishni ko'rsatadi", async () => {
    let fail = true;
    mockApi({
      "GET /api/sections/5/windows": () => ({ status: 200, body: WINDOWS }),
      "GET /api/sections/5/gradebook?page=1": () =>
        fail
          ? { status: 500, body: { detail: "err" } }
          : { status: 200, body: { ...GRADEBOOK, count: 0, results: [] } },
    });

    const user = userEvent.setup();
    render(<SectionGradebookPanel sectionId={5} />);
    expect(await screen.findByRole("alert")).toBeInTheDocument();

    fail = false;
    await user.click(screen.getByRole("button", { name: /Qayta/i }));
    expect(
      await screen.findByText(/topilmadi|talaba yo'q/i),
    ).toBeInTheDocument();
  });

  it("avval tasdiqlangan ballni tahrirlashda chegara va 429 xatosini ko'rsatadi", async () => {
    mockApi({
      "GET /api/sections/5/windows": () => ({ status: 200, body: WINDOWS }),
      "GET /api/sections/5/gradebook?page=1": () => ({
        status: 200,
        body: GRADEBOOK,
      }),
      "GET /api/sections/5/students/12/score": () => ({
        status: 200,
        body: {
          ...SCORE_DETAIL,
          total: "91.00",
          recommended: "23.00",
          components: [
            ...SCORE_DETAIL.components.slice(0, 3),
            {
              key: "activity",
              weight: 10,
              percent: "0.00",
              points: "0.00",
              available: false,
            },
          ],
          confirmed: {
            score: "91.00",
            recommended: "23.00",
            overridden: true,
            reason: "Avvalgi sabab",
            confirmed_by: "Ustoz Sinov",
            confirmed_at: "2026-12-08T08:00:00Z",
          },
        },
      }),
      "PUT /api/sections/5/students/12/score": () => ({
        status: 429,
        body: { detail: "limit" },
      }),
    });

    const user = userEvent.setup();
    render(<SectionGradebookPanel sectionId={5} />);
    await screen.findByText("Bobur Alimov");

    const row = screen.getByText("Bobur Alimov").closest("tr");
    if (!row) throw new Error("row topilmadi");
    await user.click(within(row).getByRole("button", { name: /Tahrirlash/i }));

    const dialog = await screen.findByRole("dialog");
    expect(
      await within(dialog).findByText("Avvalgi sabab: Avvalgi sabab"),
    ).toBeInTheDocument();
    expect(within(dialog).getByText(/Hali hisoblanmagan/)).toBeInTheDocument();

    const scoreInput = within(dialog).getByLabelText(/Yakuniy ball/i);
    await user.clear(scoreInput);
    await user.type(scoreInput, "150");
    await user.click(within(dialog).getByRole("button", { name: /Saqlash/i }));
    expect(within(dialog).getByRole("alert")).toHaveTextContent(/0 dan 100/);

    await user.clear(scoreInput);
    await user.type(scoreInput, "88");
    await user.click(within(dialog).getByRole("button", { name: /Saqlash/i }));
    expect(await within(dialog).findByRole("alert")).toHaveTextContent(/ko'p/i);
  });

  it("GRD-07 (#560): baho 90 dan pastga tushsa — qatorda belgi va saqlashdan keyin ogohlantirish", async () => {
    let lowered = false;
    const warnedRow = {
      ...GRADEBOOK.results[1],
      total: "70.00",
      certificate_warning: "below_threshold",
    };
    mockApi({
      "GET /api/sections/5/windows": () => ({ status: 200, body: WINDOWS }),
      "GET /api/sections/5/gradebook?page=1": () => ({
        status: 200,
        body: lowered
          ? { ...GRADEBOOK, results: [GRADEBOOK.results[0], warnedRow] }
          : GRADEBOOK,
      }),
      "GET /api/sections/5/students/12/score": () => ({
        status: 200,
        body: { ...SCORE_DETAIL, total: "91.00" },
      }),
      "PUT /api/sections/5/students/12/score": () => {
        lowered = true;
        return {
          status: 200,
          body: {
            ...SCORE_DETAIL,
            total: "70.00",
            certificate_warning: "below_threshold",
          },
        };
      },
    });
    const user = userEvent.setup();
    render(<SectionGradebookPanel sectionId={5} />);
    await screen.findByText("Bobur Alimov");
    expect(
      screen.queryByText(messages["gradebook.badge.certificateBelow"]),
    ).toBeNull();

    const row = screen.getByText("Bobur Alimov").closest("tr");
    if (!row) throw new Error("row topilmadi");
    await user.click(within(row).getByRole("button"));
    const dialog = await screen.findByRole("dialog");
    const scoreInput = within(dialog).getByLabelText(/Yakuniy ball/i);
    await user.clear(scoreInput);
    await user.type(scoreInput, "70");
    await user.type(
      within(dialog).getByLabelText(/Sabab/i),
      "Qayta ko'rib chiqildi",
    );
    await user.click(within(dialog).getByRole("button", { name: /Saqlash/i }));

    await waitFor(() =>
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument(),
    );
    const status = await screen.findByRole("status");
    expect(status).toHaveClass("alert-warn");
    expect(status).toHaveTextContent(messages["gradebook.modal.certificateBelow"]);
    expect(status).toHaveTextContent(messages["gradebook.certificateWarning"]);
    const updated = (await screen.findByText("70.00")).closest("tr");
    if (!updated) throw new Error("row topilmadi");
    expect(
      within(updated).getByText(messages["gradebook.badge.certificateBelow"]),
    ).toHaveAttribute(
      "title",
      messages["gradebook.badge.certificateBelowTitle"],
    );
    expect(
      within(updated).getByText(messages["gradebook.certificateWarning"]),
    ).toBeInTheDocument();
  });

  it("GRD-07 (#598): jurnal ro'yxatida va tasdiqlash modalida certificate_warning ko'rinadi", async () => {
    const warnedRow = {
      ...GRADEBOOK.results[1],
      total: "78.00",
      certificate_warning: "below_threshold",
    };
    mockApi({
      "GET /api/sections/5/windows": () => ({ status: 200, body: WINDOWS }),
      "GET /api/sections/5/gradebook?page=1": () => ({
        status: 200,
        body: { ...GRADEBOOK, results: [GRADEBOOK.results[0], warnedRow] },
      }),
      "GET /api/sections/5/students/12/score": () => ({
        status: 200,
        body: {
          ...SCORE_DETAIL,
          total: "78.00",
          certificate_warning: "below_threshold",
        },
      }),
    });

    const user = userEvent.setup();
    render(<SectionGradebookPanel sectionId={5} />);
    await screen.findByText("Bobur Alimov");

    // Ogohlantirishli qatorda badge va ogohlantirish matni ko'rinadi
    const boburRow = screen.getByText("Bobur Alimov").closest("tr");
    if (!boburRow) throw new Error("row topilmadi");
    expect(
      within(boburRow).getByText(messages["gradebook.badge.certificateBelow"]),
    ).toHaveClass("badge-warn");
    expect(
      within(boburRow).getByText(messages["gradebook.certificateWarning"]),
    ).toBeInTheDocument();

    // Ogohlantirishsiz qatorda ko'rinmaydi
    const azizaRow = screen.getByText("Aziza Karimova").closest("tr");
    if (!azizaRow) throw new Error("row topilmadi");
    expect(
      within(azizaRow).queryByText(messages["gradebook.badge.certificateBelow"]),
    ).toBeNull();
    expect(
      within(azizaRow).queryByText(messages["gradebook.certificateWarning"]),
    ).toBeNull();

    // Tasdiqlash modalida ham ogohlantirish banneri ko'rinadi
    await user.click(within(boburRow).getByRole("button", { name: /Tahrirlash/i }));
    const dialog = await screen.findByRole("dialog");
    const modalWarn = await within(dialog).findByRole("status");
    expect(modalWarn).toHaveClass("alert-warn");
    expect(modalWarn).toHaveTextContent(
      messages["gradebook.modal.certificateBelow"],
    );
  });

  it("GRD-07 (#598): certificate_warning null yoki yo'q bo'lsa ogohlantirish ko'rinmaydi", async () => {
    const [firstRow, secondRow] = GRADEBOOK.results;
    if (!firstRow || !secondRow) throw new Error("test rows topilmadi");
    const rowWithoutField = {
      student: firstRow.student,
      cells: firstRow.cells,
      components: firstRow.components,
      recommended: firstRow.recommended,
      total: firstRow.total,
      confirmed: false,
    };
    const detailWithoutField = {
      total: SCORE_DETAIL.total,
      recommended: SCORE_DETAIL.recommended,
      max: SCORE_DETAIL.max,
      components: SCORE_DETAIL.components,
      confirmed: null,
    };
    mockApi({
      "GET /api/sections/5/windows": () => ({ status: 200, body: WINDOWS }),
      "GET /api/sections/5/gradebook?page=1": () => ({
        status: 200,
        body: { ...GRADEBOOK, results: [rowWithoutField, secondRow] },
      }),
      "GET /api/sections/5/students/11/score": () => ({
        status: 200,
        body: detailWithoutField,
      }),
      "PUT /api/sections/5/students/11/score": () => ({
        status: 200,
        body: { ...detailWithoutField, total: "84.80" },
      }),
    });

    const user = userEvent.setup();
    render(<SectionGradebookPanel sectionId={5} />);
    await screen.findByText("Aziza Karimova");

    expect(
      screen.queryByText(messages["gradebook.badge.certificateBelow"]),
    ).toBeNull();
    expect(
      screen.queryByText(messages["gradebook.certificateWarning"]),
    ).toBeNull();

    const row = screen.getByText("Aziza Karimova").closest("tr");
    if (!row) throw new Error("row topilmadi");
    await user.click(within(row).getByRole("button", { name: /Tasdiqlash/i }));
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).queryByRole("status")).toBeNull();

    await user.click(within(dialog).getByRole("button", { name: /Saqlash/i }));
    await waitFor(() =>
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument(),
    );

    const status = await screen.findByRole("status");
    expect(status).toHaveClass("alert-success");
    expect(status).not.toHaveClass("alert-warn");
    expect(status).not.toHaveTextContent(
      messages["gradebook.certificateWarning"],
    );
    expect(
      screen.queryByText(messages["gradebook.certificateWarning"]),
    ).toBeNull();
  });

  it("NFR-13 (#586): ball tasdiqlash modali fokusni ichkariga oladi, Tab ni ushlaydi va yopilganda tugmaga qaytaradi", async () => {
    mockApi({
      "GET /api/sections/5/windows": () => ({ status: 200, body: WINDOWS }),
      "GET /api/sections/5/gradebook?page=1": () => ({
        status: 200,
        body: GRADEBOOK,
      }),
      "GET /api/sections/5/students/11/score": () => ({
        status: 200,
        body: SCORE_DETAIL,
      }),
    });

    const user = userEvent.setup();
    render(<SectionGradebookPanel sectionId={5} />);
    await screen.findByText("Aziza Karimova");

    const row = screen.getByText("Aziza Karimova").closest("tr");
    if (!row) throw new Error("row topilmadi");
    const triggerBtn = within(row).getByRole("button", { name: /Tasdiqlash/i });
    await user.click(triggerBtn);

    const dialog = await screen.findByRole("dialog");
    const scoreInput = within(dialog).getByLabelText(/Yakuniy ball/i);
    const reasonInput = within(dialog).getByLabelText(/Sabab/i);
    const saveBtn = within(dialog).getByRole("button", { name: /Saqlash/i });
    const cancelBtn = within(dialog).getByRole("button", { name: /Bekor qilish/i });

    // Ochilganda fokus modal ichidagi birinchi maydonga o'tadi
    expect(dialog.contains(document.activeElement)).toBe(true);
    expect(document.activeElement).toBe(scoreInput);

    // Tab va Shift+Tab modal ichida sikl bilan aylanadi
    await user.tab();
    expect(document.activeElement).toBe(reasonInput);
    await user.tab();
    expect(document.activeElement).toBe(saveBtn);
    await user.tab();
    expect(document.activeElement).toBe(cancelBtn);
    await user.tab();
    expect(document.activeElement).toBe(scoreInput);
    await user.tab({ shift: true });
    expect(document.activeElement).toBe(cancelBtn);

    // Escape bilan yopilganda fokus ochgan tugmaga qaytadi
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(document.activeElement).toBe(triggerBtn);

    // Bekor qilish tugmasi bilan yopilganda ham fokus ochgan tugmaga qaytadi
    await user.click(triggerBtn);
    const reopened = await screen.findByRole("dialog");
    await user.click(within(reopened).getByRole("button", { name: /Bekor qilish/i }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(document.activeElement).toBe(triggerBtn);
  });
});

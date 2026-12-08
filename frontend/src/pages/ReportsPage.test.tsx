import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import type { Me } from "../api";
import { mockApi } from "../test-utils";
import ReportsPage from "./ReportsPage";

const TEACHER: Me = {
  hemis_id: "100000000001",
  full_name: "Ustoz Karimov",
  role: "instructor",
  direction: null,
  must_change_password: false,
  photo_url: null,
};

const STUDENT: Me = {
  hemis_id: "300000000001",
  full_name: "Aliyev Vali",
  role: "student",
  direction: 1,
  must_change_password: false,
  photo_url: null,
};

const SECTIONS = [
  {
    id: 5,
    name: "ML-21",
    direction: 1,
    course: 1,
    instructor: { id: 1, full_name: "Ustoz Karimov" },
    capacity: 30,
    join_enabled: true,
    approved_count: 2,
    pending_count: 0,
    has_join_token: false,
  },
  {
    id: 6,
    name: "ML-22",
    direction: 1,
    course: 1,
    instructor: { id: 1, full_name: "Ustoz Karimov" },
    capacity: 25,
    join_enabled: true,
    approved_count: 1,
    pending_count: 0,
    has_join_token: false,
  },
];

const MEMBERS_5 = [
  {
    id: 101,
    status: "approved",
    requested_at: "2026-12-01T08:00:00Z",
    student: { id: 11, hemis_id: "900000000011", full_name: "Aziza Karimova" },
  },
  {
    id: 102,
    status: "approved",
    requested_at: "2026-12-01T09:00:00Z",
    student: { id: 12, hemis_id: "900000000012", full_name: "Bobur Alimov" },
  },
];

const MEMBERS_6 = [
  {
    id: 201,
    status: "approved",
    requested_at: "2026-12-02T08:00:00Z",
    student: { id: 22, hemis_id: "900000000022", full_name: "Dilshod Rustamov" },
  },
];

function stubBlobUrls() {
  const createObjectURL = vi.fn(() => "blob:fake-report");
  const revokeObjectURL = vi.fn();
  Object.defineProperty(URL, "createObjectURL", { value: createObjectURL, configurable: true });
  Object.defineProperty(URL, "revokeObjectURL", { value: revokeObjectURL, configurable: true });
  return { createObjectURL, revokeObjectURL };
}

beforeEach(() => {
  window.history.replaceState(null, "", "/reports");
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("ReportsPage (RPT-01, RPT-02)", () => {
  it("guruhlar va talabalarni yuklaydi, guruh va talaba Excel/PDF hisobotlarini yuklab oladi", async () => {
    const { createObjectURL, revokeObjectURL } = stubBlobUrls();
    const downloads: { url: string; downloadName: string }[] = [];
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (this: HTMLAnchorElement) {
      downloads.push({ url: this.href, downloadName: this.download });
    });

    const requestedUrls: string[] = [];
    const gate = { release: () => {} };
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = typeof input === "string" ? input : input.toString();
        requestedUrls.push(url);
        if (url === "/api/sections") {
          return new Response(JSON.stringify({ results: SECTIONS }), { status: 200 });
        }
        if (url === "/api/sections/5/members?status=approved") {
          return new Response(JSON.stringify({ results: MEMBERS_5 }), { status: 200 });
        }
        if (url === "/api/sections/6/members?status=approved") {
          return new Response(JSON.stringify({ results: MEMBERS_6 }), { status: 200 });
        }
        if (url === "/api/sections/5/reports/group.xlsx") {
          await new Promise<void>((resolve) => {
            gate.release = resolve;
          });
          return new Response("xlsx-bytes", { status: 200 });
        }
        if (url.endsWith(".xlsx") || url.endsWith(".pdf")) {
          return new Response("binary-report", { status: 200 });
        }
        return new Response(null, { status: 404 });
      }),
    );

    const user = userEvent.setup();
    render(<ReportsPage />);

    const sectionSelect = await screen.findByLabelText(/Guruhni tanlang/i);
    expect(sectionSelect).toHaveValue("5");

    const studentSelect = await screen.findByLabelText(/Talabani tanlang/i);
    expect(studentSelect).toHaveValue("11");
    expect(screen.getByRole("option", { name: /Aziza Karimova.*900000000011/ })).toBeInTheDocument();
    expect(screen.getByRole("option", { name: /Bobur Alimov.*900000000012/ })).toBeInTheDocument();

    const groupCard = screen.getByRole("region", { name: /Guruh hisoboti/i });
    const studentCard = screen.getByRole("region", { name: /Talaba hisoboti/i });

    // Guruh Excel: yuklanayotganda tugma disabled bo'ladi
    const groupExcelBtn = within(groupCard).getByRole("button", { name: /Excel/i });
    const clickPromise = user.click(groupExcelBtn);
    await waitFor(() => expect(groupExcelBtn).toBeDisabled());
    gate.release();
    await clickPromise;

    await waitFor(() => expect(groupExcelBtn).not.toBeDisabled());
    expect(requestedUrls).toContain("/api/sections/5/reports/group.xlsx");
    expect(downloads.at(-1)?.downloadName).toBe("guruh-5.xlsx");
    expect(createObjectURL).toHaveBeenCalled();
    expect(revokeObjectURL).toHaveBeenCalled();

    // Guruh PDF
    await user.click(within(groupCard).getByRole("button", { name: /PDF/i }));
    await waitFor(() => expect(requestedUrls).toContain("/api/sections/5/reports/group.pdf"));
    expect(downloads.at(-1)?.downloadName).toBe("guruh-5.pdf");

    // Ikkinchi talabani tanlab Excel va PDF yuklash
    await user.selectOptions(studentSelect, "12");
    await user.click(within(studentCard).getByRole("button", { name: /Excel/i }));
    await waitFor(() => expect(requestedUrls).toContain("/api/sections/5/students/12/report.xlsx"));
    expect(downloads.at(-1)?.downloadName).toBe("talaba-5-12.xlsx");

    await user.click(within(studentCard).getByRole("button", { name: /PDF/i }));
    await waitFor(() => expect(requestedUrls).toContain("/api/sections/5/students/12/report.pdf"));
    expect(downloads.at(-1)?.downloadName).toBe("talaba-5-12.pdf");

    // Guruhni almashtirish yangi talabalarni yuklaydi
    await user.selectOptions(sectionSelect, "6");
    expect(await screen.findByRole("option", { name: /Dilshod Rustamov.*900000000022/ })).toBeInTheDocument();
  });

  it("?section= URL parametri bo'lsa o'sha guruhni oldindan tanlaydi", async () => {
    window.history.replaceState(null, "", "/reports?section=6");
    mockApi({
      "GET /api/sections": () => ({ status: 200, body: { results: SECTIONS } }),
      "GET /api/sections/6/members?status=approved": () => ({ status: 200, body: { results: MEMBERS_6 } }),
    });

    render(<ReportsPage />);
    const sectionSelect = await screen.findByLabelText(/Guruhni tanlang/i);
    expect(sectionSelect).toHaveValue("6");
    expect(await screen.findByRole("option", { name: /Dilshod Rustamov/ })).toBeInTheDocument();
  });

  it("429 rate-limit, server xatosi va tarmoq xatosini ko'rsatadi", async () => {
    let groupPdfStatus = 429;
    let studentExcelThrows = false;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = typeof input === "string" ? input : input.toString();
        if (url === "/api/sections") {
          return new Response(JSON.stringify({ results: SECTIONS }), { status: 200 });
        }
        if (url === "/api/sections/5/members?status=approved") {
          return new Response(JSON.stringify({ results: MEMBERS_5 }), { status: 200 });
        }
        if (url.endsWith("/group.pdf")) {
          return new Response(JSON.stringify({ detail: "rate limit" }), { status: groupPdfStatus });
        }
        if (url.endsWith("/report.xlsx")) {
          if (studentExcelThrows) throw new TypeError("Failed to fetch");
          return new Response(JSON.stringify({ detail: "err" }), { status: 500 });
        }
        return new Response(null, { status: 404 });
      }),
    );

    const user = userEvent.setup();
    render(<ReportsPage />);
    await screen.findByLabelText(/Talabani tanlang/i);

    const groupCard = screen.getByRole("region", { name: /Guruh hisoboti/i });
    const studentCard = screen.getByRole("region", { name: /Talaba hisoboti/i });

    // 429 xatosi
    await user.click(within(groupCard).getByRole("button", { name: /PDF/i }));
    expect(await within(groupCard).findByRole("alert")).toHaveTextContent(/ko'p/i);

    // 500 xatosi (guruh kartochkasida ham tekshiramiz)
    groupPdfStatus = 500;
    await user.click(within(groupCard).getByRole("button", { name: /PDF/i }));
    expect(await within(groupCard).findByRole("alert")).toHaveTextContent(/yuklab bo'lmadi/i);

    // Talaba kartochkasida 500 va tarmoq xatosi
    await user.click(within(studentCard).getByRole("button", { name: /Excel/i }));
    expect(await within(studentCard).findByRole("alert")).toHaveTextContent(/yuklab bo'lmadi/i);

    studentExcelThrows = true;
    await user.click(within(studentCard).getByRole("button", { name: /Excel/i }));
    expect(await within(studentCard).findByRole("alert")).toHaveTextContent(/aloqa yo'q/i);
  });

  it("bo'sh guruhlar, bo'sh talabalar va yuklash xatosidan qayta urinishni boshqaradi", async () => {
    let sectionsFail = true;
    let sectionsEmpty = true;
    let membersFail = true;

    mockApi({
      "GET /api/sections": () => {
        if (sectionsFail) return { status: 500, body: { detail: "err" } };
        return { status: 200, body: { results: sectionsEmpty ? [] : [SECTIONS[0]] } };
      },
      "GET /api/sections/5/members?status=approved": () => {
        if (membersFail) return { status: 500, body: { detail: "err" } };
        return { status: 200, body: { results: [] } };
      },
    });

    const user = userEvent.setup();
    render(<ReportsPage />);

    // Guruhlar yuklash xatosi + qayta urinish -> bo'sh holat
    expect(await screen.findByRole("alert")).toBeInTheDocument();
    sectionsFail = false;
    await user.click(screen.getByRole("button", { name: /Qayta urinish/i }));
    expect(await screen.findByText(/guruhlar hali yo'q/i)).toBeInTheDocument();

    // Endi bitta guruh bor, lekin talabalarni yuklash avval xato, keyin bo'sh
    cleanup();
    sectionsEmpty = false;
    render(<ReportsPage />);
    const studentCard = await screen.findByRole("region", { name: /Talaba hisoboti/i });
    expect(await within(studentCard).findByRole("alert")).toBeInTheDocument();

    membersFail = false;
    await user.click(within(studentCard).getByRole("button", { name: /Qayta urinish/i }));
    expect(await within(studentCard).findByText(/tasdiqlangan talabalar hali yo'q/i)).toBeInTheDocument();
    expect(within(studentCard).getByRole("button", { name: /Excel/i })).toBeDisabled();
    expect(within(studentCard).getByRole("button", { name: /PDF/i })).toBeDisabled();
  });

  it("talaba roli /reports sahifasiga kira olmaydi (NotFound), o'qituvchi kira oladi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
    });
    window.history.replaceState(null, "", "/reports");
    render(<App />);
    expect(await screen.findByRole("heading", { name: /Sahifa topilmadi/i })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /^Hisobotlar$/ })).toBeNull();

    cleanup();
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections": () => ({ status: 200, body: { results: SECTIONS } }),
      "GET /api/sections/5/members?status=approved": () => ({ status: 200, body: { results: MEMBERS_5 } }),
    });
    window.history.replaceState(null, "", "/reports");
    render(<App />);
    expect(await screen.findByRole("heading", { name: /^Hisobotlar$/ })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^Hisobotlar$/ })).toHaveAttribute("aria-current", "page");
  });
});

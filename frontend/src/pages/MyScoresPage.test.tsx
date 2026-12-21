import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import type { ApiSchema } from "../api";
import messages from "../i18n/uz.json";
import { safeNext } from "../nav";
import { mockApi } from "../test-utils";
import { resetStudentSocket } from "../ws/studentSocket";

type FinalScore = ApiSchema<"FinalScore">;

const STUDENT = {
  hemis_id: "300000000001",
  full_name: "Aliyev Vali",
  role: "student",
  direction: 1,
  must_change_password: false,
};

const INSTRUCTOR = {
  hemis_id: "100000000001",
  full_name: "Karimova Dilnoza",
  role: "instructor",
  direction: null,
  must_change_password: false,
};

const RECOMMENDED_SCORE: FinalScore = {
  total: "68.50",
  recommended: "68.50",
  max: 100,
  components: [
    { key: "practical", weight: 45, percent: "80.00", points: "36.00", available: true },
    { key: "independent", weight: 25, percent: "60.00", points: "15.00", available: true },
    { key: "knowledge", weight: 20, percent: "50.00", points: "10.00", available: true },
    { key: "activity", weight: 10, percent: "75.00", points: "7.50", available: true },
  ],
  confirmed: null,
};

const OVERRIDDEN_SCORE: FinalScore = {
  total: "92.00",
  recommended: "86.50",
  max: 100,
  components: [
    { key: "practical", weight: 45, percent: "90.00", points: "40.50", available: true },
    { key: "independent", weight: 25, percent: "80.00", points: "20.00", available: true },
    { key: "knowledge", weight: 20, percent: "90.00", points: "18.00", available: true },
    { key: "activity", weight: 10, percent: "80.00", points: "8.00", available: true },
  ],
  confirmed: {
    score: "92.00",
    recommended: "86.50",
    overridden: true,
    reason: "Loyiha himoyasidagi qo'shimcha yutuqlar uchun.",
    confirmed_by: "Karimova Dilnoza",
    confirmed_at: "2026-12-06T10:15:00Z",
  },
};

const PARTIAL_AVAILABLE_SCORE: FinalScore = {
  total: "48.00",
  recommended: "48.00",
  max: 100,
  components: [
    { key: "practical", weight: 45, percent: "80.00", points: "36.00", available: true },
    { key: "independent", weight: 25, percent: "0.00", points: "0.00", available: false },
    { key: "knowledge", weight: 20, percent: "60.00", points: "12.00", available: true },
    { key: "activity", weight: 10, percent: "0.00", points: "0.00", available: false },
  ],
  confirmed: null,
};

beforeEach(() => {
  window.history.replaceState(null, "", "/my-scores");
  resetStudentSocket();
});

afterEach(() => {
  cleanup();
  resetStudentSocket();
  vi.unstubAllGlobals();
});

describe("GRD-01, GRD-03: Mening ballarim sahifasi (#317)", () => {
  it("tavsiya ball holati: 4 komponent, vaznlar, progress bar va sertifikat chegarasi ko'rinadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/me/score": () => ({ status: 200, body: RECOMMENDED_SCORE }),
    });

    render(<App />);
    expect(await screen.findByRole("heading", { level: 1, name: messages["score.title"] })).toBeInTheDocument();

    const breadcrumbs = screen.getByRole("navigation", { name: messages["nav.breadcrumbs"] });
    expect(within(breadcrumbs).getByRole("link", { name: messages["nav.home"] })).toHaveAttribute("href", "/");
    expect(within(breadcrumbs).getByText(messages["score.title"])).toHaveAttribute("aria-current", "page");

    const summary = await screen.findByRole("region", { name: messages["score.total"] });
    expect(summary).toHaveAttribute("data-confirmed", "false");
    expect(within(summary).getByText("68.50 / 100")).toBeInTheDocument();
    expect(within(summary).getByText("Tavsiya")).toBeInTheDocument();
    expect(within(summary).getByText(messages["score.provisional"])).toBeInTheDocument();

    const totalBar = within(summary).getByRole("progressbar", { name: messages["score.total"] });
    expect(totalBar).toHaveAttribute("aria-valuemin", "0");
    expect(totalBar).toHaveAttribute("aria-valuemax", "100");
    expect(totalBar).toHaveAttribute("aria-valuenow", "68.5");

    const practical = screen.getByRole("article", { name: messages["score.component.practical"] });
    expect(practical).toHaveAttribute("data-available", "true");
    expect(within(practical).getByText("Vazn: 45%")).toBeInTheDocument();
    expect(within(practical).getByText("36.00 / 45")).toBeInTheDocument();
    expect(within(practical).getByText("80.00%")).toBeInTheDocument();
    const practicalBar = within(practical).getByRole("progressbar", {
      name: messages["score.component.practical"],
    });
    expect(practicalBar).toHaveAttribute("aria-valuenow", "80");
    expect(practicalBar).toHaveAttribute("aria-valuemin", "0");
    expect(practicalBar).toHaveAttribute("aria-valuemax", "100");

    expect(screen.getByRole("article", { name: messages["score.component.independent"] })).toBeInTheDocument();
    expect(screen.getByRole("article", { name: messages["score.component.knowledge"] })).toBeInTheDocument();
    expect(screen.getByRole("article", { name: messages["score.component.activity"] })).toBeInTheDocument();

    // Header navigatsiyasida joriy sahifa belgisi
    const nav = screen.getByRole("navigation", { name: messages["nav.main"] });
    expect(within(nav).getByRole("link", { name: messages["score.title"] })).toHaveAttribute(
      "aria-current",
      "page",
    );
  });

  it("#593: Mustaqil kartasida mavzularning mustaqil topshiriq sahifasiga havolalar", async () => {
    const topic = (code: string, independent: { status: "not_started" | "submitted" } | null, locked = false) => ({
      code,
      title: `Mavzu ${code}`,
      order: 1,
      lecture: { status: "done" },
      quiz: { status: "not_started" },
      lab: null,
      independent,
      locked,
      lock_reason: null,
      locks: {},
    });
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/me/score": () => ({ status: 200, body: RECOMMENDED_SCORE }),
      "GET /api/me/progress": () => ({
        status: 200,
        body: {
          topics: [
            topic("M01", { status: "submitted" }),
            topic("M02", { status: "not_started" }),
            topic("M03", null),
            topic("M04", { status: "not_started" }, true),
          ],
        },
      }),
    });
    render(<App />);
    const card = await screen.findByRole("article", { name: messages["score.component.independent"] });
    const links = await within(card).findByRole("navigation", { name: messages["independent.listTitle"] });
    expect(within(links).getByRole("link", { name: "M01. Mavzu M01" })).toHaveAttribute(
      "href",
      "/labs/M01/independent",
    );
    expect(within(links).getByText(messages["independent.status.submitted"])).toBeInTheDocument();
    expect(within(links).getByRole("link", { name: "M02. Mavzu M02" })).toBeInTheDocument();
    expect(within(links).queryByText(/M03/)).toBeNull();
    expect(within(links).queryByText(/M04/)).toBeNull();
  });

  it("tasdiqlangan va o'zgartirilgan ball: tasdiqlash ma'lumoti, tavsiya ball va sabab ko'rinadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/me/score": () => ({ status: 200, body: OVERRIDDEN_SCORE }),
    });

    render(<App />);
    const summary = await screen.findByRole("region", { name: "Yakuniy ball" });
    expect(summary).toHaveAttribute("data-confirmed", "true");
    expect(within(summary).getByText("92.00 / 100")).toBeInTheDocument();
    expect(within(summary).getByText("Tasdiqlangan")).toBeInTheDocument();
    expect(within(summary).getByText(/Karimova Dilnoza/)).toBeInTheDocument();
    expect(within(summary).getByText(/06\.12\.2026 15:15/)).toBeInTheDocument();
    expect(within(summary).getByText(/86\.50 \/ 100/)).toBeInTheDocument();
    expect(
      within(summary).getByText(/Loyiha himoyasidagi qo'shimcha yutuqlar uchun\./),
    ).toBeInTheDocument();
    expect(within(summary).getByText(/90\+/)).toBeInTheDocument();
  });

  it("tasdiqlangan va o'zgartirilmagan ballda tavsiya farqi va bo'sh izoh chiqmaydi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/me/score": () => ({
        status: 200,
        body: {
          ...RECOMMENDED_SCORE,
          confirmed: {
            score: "68.50",
            recommended: "68.50",
            overridden: false,
            reason: "",
            confirmed_by: "Karimova Dilnoza",
            confirmed_at: "2026-12-06T10:15:00Z",
          },
        },
      }),
    });

    render(<App />);
    const summary = await screen.findByRole("region", { name: "Yakuniy ball" });
    expect(within(summary).getByText("Tasdiqlangan")).toBeInTheDocument();
    expect(within(summary).queryByText(/Tavsiya ball:/)).toBeNull();
    expect(within(summary).queryByText(/O'qituvchi izohi:/)).toBeNull();
  });

  it("90+ tavsiya ball (hali tasdiqlanmagan) holatida tasdiqlash kutilayotgani ko'rinadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/me/score": () => ({
        status: 200,
        body: { ...RECOMMENDED_SCORE, total: "91.00", recommended: "91.00", confirmed: null },
      }),
    });

    render(<App />);
    const summary = await screen.findByRole("region", { name: messages["score.total"] });
    expect(within(summary).getByText(/o'qituvchi tasdiqlagach sertifikat beriladi/i)).toBeInTheDocument();
  });

  it("available: false komponentda hali hisoblanmaydi holati va 0 progress bar ko'rinadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/me/score": () => ({ status: 200, body: PARTIAL_AVAILABLE_SCORE }),
    });

    render(<App />);
    const independent = await screen.findByRole("article", {
      name: messages["score.component.independent"],
    });
    expect(independent).toHaveAttribute("data-available", "false");
    expect(within(independent).getByText(messages["score.notAvailable"])).toBeInTheDocument();
    expect(
      within(independent).getByRole("progressbar", { name: messages["score.component.independent"] }),
    ).toHaveAttribute("aria-valuenow", "0");

    const activity = screen.getByRole("article", { name: messages["score.component.activity"] });
    expect(activity).toHaveAttribute("data-available", "false");
    expect(within(activity).getByText(messages["score.notAvailable"])).toBeInTheDocument();
  });

  it("403 (guruhga tasdiqlanmagan) va 404 holatida tushunarli xabar va bosh sahifa havolasi chiqadi", async () => {
    for (const status of [403, 404]) {
      mockApi({
        "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
        "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
        "GET /api/me/score": () => ({
          status,
          body: { detail: "Siz hali tasdiqlangan guruh a'zosi emassiz." },
        }),
      });

      render(<App />);
      expect(await screen.findByRole("alert")).toHaveTextContent(
        /guruhga tasdiqlangan a'zo bo'lishingiz kerak/i,
      );
      expect(screen.getByRole("link", { name: "Bosh sahifaga qaytish" })).toHaveAttribute("href", "/");
      cleanup();
    }
  });

  it("server xatosida (500) xabar chiqadi va qayta urinish tugmasi ma'lumotni yuklaydi", async () => {
    let fail = true;
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/me/score": () =>
        fail ? { status: 500, body: { detail: "server error" } } : { status: 200, body: RECOMMENDED_SCORE },
    });

    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent(/Ballar yuklanmadi/i);

    fail = false;
    await userEvent.setup().click(screen.getByRole("button", { name: messages["common.retry"] }));
    expect(await screen.findByText("68.50 / 100")).toBeInTheDocument();
  });

  it("tarmoq xatosida networkError xabari va qayta urinish chiqadi", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: string) => {
        if (input === "/api/auth/me") {
          return new Response(JSON.stringify(STUDENT), { status: 200 });
        }
        if (input === "/api/me/announcements") {
          return new Response(JSON.stringify({ announcements: [] }), { status: 200 });
        }
        throw new TypeError("network");
      }),
    );

    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["common.networkError"]);
    expect(screen.getByRole("button", { name: messages["common.retry"] })).toBeInTheDocument();
  });

  it("login qilmagan foydalanuvchi /login?next=/my-scores ga yo'naltiriladi va safeNext ruxsat beradi", async () => {
    expect(safeNext("/my-scores")).toBe("/my-scores");
    mockApi({
      "GET /api/auth/me": () => ({ status: 403, body: {} }),
    });

    render(<App />);
    await waitFor(() => {
      expect(window.location.pathname).toBe("/login");
      expect(window.location.search).toBe("?next=/my-scores");
    });
  });

  it("o'qituvchi /my-scores ga kira olmaydi (404 sahifasi)", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: INSTRUCTOR }),
    });

    render(<App />);
    expect(await screen.findByRole("heading", { name: messages["notFound.title"] })).toBeInTheDocument();
  });

  it("tasdiqlangan talaba bosh sahifada Mening ballarim havolasini ko'radi", async () => {
    window.history.replaceState(null, "", "/");
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/me/membership": () => ({
        status: 200,
        body: { membership: { status: "approved", section: "ML-21", instructor: "Ustoz" } },
      }),
      "GET /api/me/next-window": () => ({
        status: 200,
        body: { server_time: new Date().toISOString(), open: [], next: null },
      }),
      "GET /api/me/labs/progress": () => ({
        status: 200,
        body: { completed: 0, total: 0, percent: 0, items: [] },
      }),
      "GET /api/me/chat": () => ({ status: 200, body: { messages: [], has_more: false, chat_enabled: true } }),
    });

    render(<App />);
    await screen.findByText(/a'zosisiz/);
    const main = screen.getByRole("main");
    const link = within(main).getByRole("link", { name: messages["score.title"] });
    expect(link).toHaveAttribute("href", "/my-scores");
  });
});

import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";
import { CLOCK_SKEW_WARN_SECONDS, clockSkewSeconds } from "./clockSkew";
import type { SystemStatusData } from "./SystemStatusPage";

const SUPER_ADMIN = {
  hemis_id: "000000000001",
  full_name: "Super Admin",
  role: "super_admin",
  direction: null,
  must_change_password: false,
};

const STUDENT = {
  hemis_id: "300000000001",
  full_name: "Talaba",
  role: "student",
  direction: 1,
  must_change_password: false,
};

const SAMPLE: SystemStatusData = {
  checked_at: "2026-12-05T04:30:00Z",
  services: { db: "ok", redis: "ok" },
  queue: { status: "warn", queued: 22, running: 2, oldest_queued_seconds: 145 },
  sandbox: { status: "ok", backend: "launcher" },
  ai: {
    status: "fail",
    provider: "gemini",
    used_today: 1000,
    limit_today: 1000,
    student_limit: 30,
    students_at_limit: 4,
  },
  disk: {
    status: "ok",
    total_bytes: 100 * 1024 ** 3,
    free_bytes: 42 * 1024 ** 3,
    free_percent: 42,
  },
};

beforeEach(() => {
  window.history.replaceState(null, "", "/system-status");
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("ADM-03: tizim holati sahifasi (#316)", () => {
  it("super admin 5 ta holat kartochkasini (yashil/sariq/qizil) ko'radi va yangilay oladi", async () => {
    let calls = 0;
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: SUPER_ADMIN }),
      "GET /api/admin/system-status": () => {
        calls += 1;
        return {
          status: 200,
          body:
            calls === 1
              ? SAMPLE
              : {
                  ...SAMPLE,
                  checked_at: "2026-12-05T04:35:00Z",
                  services: { db: "ok", redis: "fail" },
                  queue: { status: "ok", queued: 0, running: 0, oldest_queued_seconds: null },
                },
        };
      },
    });

    render(<App />);
    expect(await screen.findByRole("heading", { name: messages["system.title"] })).toBeInTheDocument();

    const servicesCard = await screen.findByRole("region", { name: messages["system.services"] });
    expect(servicesCard).toHaveAttribute("data-status", "ok");
    expect(within(servicesCard).getAllByText(messages["system.status.ok"]).length).toBeGreaterThanOrEqual(1);

    const queueCard = screen.getByRole("region", { name: messages["system.queue"] });
    expect(queueCard).toHaveAttribute("data-status", "warn");
    expect(within(queueCard).getByText(messages["system.status.warn"])).toBeInTheDocument();
    expect(within(queueCard).getByText(/22/)).toBeInTheDocument();

    const sandboxCard = screen.getByRole("region", { name: messages["system.sandbox"] });
    expect(sandboxCard).toHaveAttribute("data-status", "ok");
    expect(within(sandboxCard).getByText(/launcher/)).toBeInTheDocument();

    const aiCard = screen.getByRole("region", { name: messages["system.ai"] });
    expect(aiCard).toHaveAttribute("data-status", "fail");
    expect(within(aiCard).getByText(messages["system.status.fail"])).toBeInTheDocument();
    expect(within(aiCard).getByText(/1000 \/ 1000/)).toBeInTheDocument();

    const diskCard = screen.getByRole("region", { name: messages["system.disk"] });
    expect(diskCard).toHaveAttribute("data-status", "ok");
    expect(within(diskCard).getByText(/42%/)).toBeInTheDocument();

    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: messages["system.refresh"] }));

    expect((await within(servicesCard).findAllByText(messages["system.status.fail"])).length).toBeGreaterThanOrEqual(1);
    expect(servicesCard).toHaveAttribute("data-status", "fail");
    expect(queueCard).toHaveAttribute("data-status", "ok");
    expect(calls).toBe(2);
  });

  it("API xatosida aniq ogohlantirish chiqadi va qayta urinish ishlaydi", async () => {
    let fail = true;
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: SUPER_ADMIN }),
      "GET /api/admin/system-status": () =>
        fail ? { status: 500, body: { detail: "err" } } : { status: 200, body: SAMPLE },
    });

    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["system.loadFailed"]);

    fail = false;
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: messages["system.refresh"] }));
    expect(await screen.findByRole("region", { name: messages["system.disk"] })).toBeInTheDocument();
  });

  it("oddiy talaba /admin/system-status ga kira olmaydi (404 sahifasi)", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
    });

    render(<App />);
    expect(await screen.findByRole("heading", { name: messages["notFound.title"] })).toBeInTheDocument();
  });

  it("bosh sahifada super admin uchun tizim holati havolasi bor", async () => {
    window.history.replaceState(null, "", "/");
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: SUPER_ADMIN }),
      "GET /api/admin/system-status": () => ({ status: 200, body: SAMPLE }),
    });

    render(<App />);
    const link = await screen.findByRole("link", { name: messages["system.title"] });
    expect(link).toHaveAttribute("href", "/system-status");
  });
});

describe("ADM-05: server soati kartochkasi (#575, LAN pilot)", () => {
  it("farqni soniyada hisoblaydi (server oldinda — musbat)", () => {
    const server = Date.parse("2026-12-05T04:30:00Z");
    expect(clockSkewSeconds("2026-12-05T04:30:00Z", server)).toBe(0);
    expect(clockSkewSeconds("2026-12-05T04:32:00Z", server)).toBe(120);
    expect(clockSkewSeconds("2026-12-05T04:29:30Z", server)).toBe(-30);
    expect(CLOCK_SKEW_WARN_SECONDS).toBe(60);
  });

  async function renderWithBrowserClock(browserIso: string) {
    vi.spyOn(Date, "now").mockReturnValue(Date.parse(browserIso));
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: SUPER_ADMIN }),
      "GET /api/admin/system-status": () => ({ status: 200, body: SAMPLE }),
    });
    render(<App />);
    return screen.findByRole("region", { name: messages["system.clock"] });
  }

  it("soatlar mos bo'lsa — yashil, farq ko'rsatiladi", async () => {
    const card = await renderWithBrowserClock("2026-12-05T04:30:20Z");
    expect(card).toHaveAttribute("data-status", "ok");
    expect(within(card).getByText(/20 soniya/)).toBeInTheDocument();
  });

  it("1 daqiqadan ko'p farqda — sariq va NTP yo'riqnomasi", async () => {
    const card = await renderWithBrowserClock("2026-12-05T04:25:00Z");
    expect(card).toHaveAttribute("data-status", "warn");
    expect(within(card).getByText(/300 soniya/)).toBeInTheDocument();
    expect(within(card).getByText(/w32tm \/resync/)).toBeInTheDocument();
  });
});

import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import type { Me } from "../api";
import messages from "../i18n/uz.json";
import { safeNext } from "../nav";
import { mockApi } from "../test-utils";
import type { MyData } from "./MyDataPage";

const STUDENT: Me = {
  hemis_id: "300000000001",
  full_name: "Karimov Jasur",
  role: "student",
  direction: 1,
  must_change_password: false,
  photo_url: null,
};

const FULL_DATA: MyData = {
  profile: {
    account: {
      hemis_id: "300000000001",
      full_name: "Karimov Jasur",
      role: "student",
      direction: "Sun'iy intellekt",
      date_joined: "2026-09-01T05:00:00Z",
      last_login: "2026-12-08T07:30:00Z",
    },
    contacts: {
      bio: "ML o'rganuvchi <script>alert(1)</script>",
      email: "jasur@example.uz",
      phone: "+998901234567",
      photo_url: null,
    },
    consents: {
      total: 1,
      items: [{ policy_version: "2026-09-01", accepted_at: "2026-09-01T05:01:00Z" }],
    },
  },
  membership: {
    total: 1,
    items: [
      {
        section: "AI-21",
        course: "Machine Learning",
        status: "approved",
        requested_at: "2026-09-02T06:00:00Z",
        decided_at: "2026-09-02T07:00:00Z",
      },
    ],
  },
  scores: {
    score: {
      total: "84.50",
      recommended: "84.50",
      max: 100,
      components: [
        { key: "practical", weight: 40, percent: "90.00", points: "36.00", available: true },
        { key: "independent", weight: 30, percent: "80.00", points: "24.00", available: true },
        { key: "knowledge", weight: 20, percent: "85.00", points: "17.00", available: true },
        { key: "activity", weight: 10, percent: "75.00", points: "7.50", available: false },
      ],
      confirmed: {
        score: "85.00",
        recommended: "84.50",
        overridden: true,
        reason: "Faol ishtirok",
        confirmed_by: "Ustoz Karimova",
        confirmed_at: "2026-12-07T10:00:00Z",
      },
    },
    final_grades: {
      total: 1,
      items: [
        {
          course: "Machine Learning",
          section: "AI-21",
          recommended_score: "84.50",
          confirmed_score: "85.00",
          reason: "Faol ishtirok",
          confirmed_at: "2026-12-07T10:00:00Z",
        },
      ],
    },
    quizzes: {
      total: 1,
      items: [
        {
          topic: "M01",
          number: 1,
          started_at: "2026-10-01T09:00:00Z",
          submitted_at: "2026-10-01T09:12:00Z",
          score: 9,
          max_score: 10,
        },
      ],
    },
    submissions: {
      total: 2,
      items: [
        {
          assignment: "M02",
          title: "Chiziqli regressiya",
          kind: "lab",
          status: "done",
          score: 95,
          final_score: "95.00",
          penalty_percent: 0,
          policy: "on_time",
          understanding: "passed",
          created_at: "2026-10-10T10:00:00Z",
          finished_at: "2026-10-10T10:01:00Z",
        },
        {
          assignment: "A01",
          title: "Mustaqil ish 1",
          kind: "independent",
          status: "done",
          score: 80,
          final_score: "72.00",
          penalty_percent: 10,
          policy: "late",
          understanding: "none",
          created_at: "2026-10-15T11:00:00Z",
          finished_at: "2026-10-15T11:02:00Z",
        },
      ],
    },
  },
  activity: {
    sessions: {
      total: 2,
      items: [
        {
          id: 1,
          started_at: "2026-12-08T06:00:00Z",
          last_seen_at: "2026-12-08T07:15:00Z",
          ended_at: null,
          online_seconds: 4500,
          ip: "198.51.100.10",
          device: "Desktop",
          browser: "Chrome",
          os: "Linux",
        },
        {
          id: 2,
          started_at: "2026-12-07T06:00:00Z",
          last_seen_at: "2026-12-07T06:00:40Z",
          ended_at: "2026-12-07T06:00:40Z",
          online_seconds: 40,
          ip: null,
          device: "",
          browser: "",
          os: "",
        },
      ],
    },
    events: {
      total: 14,
      items: [
        { kind: "login", path: "/login", session_id: 1, at: "2026-12-08T06:00:00Z" },
      ],
    },
    active_time: {
      total: 2,
      items: [
        { day: "2026-12-08", topic: "M02", kind: "lab", seconds: 5400 },
        { day: "2026-12-08", topic: null, kind: "other", seconds: 45 },
      ],
    },
    lab_events: {
      total: 3,
      items: [
        { topic: "M02", kind: "paste", size: 42, cell: "c1", at: "2026-10-10T09:55:00Z" },
      ],
    },
  },
  certificates: {
    total: 2,
    items: [
      {
        number: "MLAB-2026-ABCD1234",
        course: "Machine Learning",
        score: "95.00",
        issued_at: "2026-12-07T10:05:00Z",
        revoked_at: null,
      },
      {
        number: "MLAB-2026-OLD00001",
        course: "Machine Learning",
        score: "91.00",
        issued_at: "2026-12-01T10:05:00Z",
        revoked_at: "2026-12-05T08:00:00Z",
      },
    ],
  },
};

const EMPTY_DATA: MyData = {
  profile: {
    account: {
      hemis_id: "300000000001",
      full_name: "Karimov Jasur",
      role: "student",
      direction: null,
      date_joined: "2026-09-01T05:00:00Z",
      last_login: null,
    },
    contacts: {
      bio: "",
      email: "",
      phone: "",
      photo_url: null,
    },
    consents: { total: 0, items: [] },
  },
  membership: { total: 0, items: [] },
  scores: {
    score: null,
    final_grades: { total: 0, items: [] },
    quizzes: { total: 0, items: [] },
    submissions: { total: 0, items: [] },
  },
  activity: {
    sessions: { total: 0, items: [] },
    events: { total: 0, items: [] },
    lab_events: { total: 0, items: [] },
    active_time: { total: 0, items: [] },
  },
  certificates: { total: 0, items: [] },
};

beforeEach(() => {
  window.history.replaceState(null, "", "/my-data");
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

const SECTION_TITLES = [
  messages["myData.section.account"],
  messages["myData.section.memberships"],
  messages["myData.section.scores"],
  messages["myData.section.sessions"],
  messages["myData.section.certificates"],
];

describe("RPT-05: Mening ma'lumotlarim sahifasi (#314, #599)", () => {
  it("aynan 5 bo'limni, jami sonlarni va XSS xavfsiz matnni ko'rsatadi; eksport tugmasi yo'q", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/me/data": () => ({ status: 200, body: FULL_DATA }),
    });

    render(<App />);
    expect(await screen.findByRole("heading", { name: messages["myData.title"] })).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: messages["nav.breadcrumbs"] })).toBeInTheDocument();

    const account = await screen.findByRole("region", { name: messages["myData.section.account"] });
    const main = screen.getByRole("main");
    const regions = within(main).getAllByRole("region");
    expect(regions.map((r) => within(r).getByRole("heading", { level: 2 }).textContent)).toEqual(SECTION_TITLES);
    expect(screen.queryByRole("button", { name: /JSON/ })).toBeNull();

    expect(within(account).getByText("300000000001")).toBeInTheDocument();
    expect(within(account).getByText("Sun'iy intellekt")).toBeInTheDocument();
    expect(within(account).getByText("jasur@example.uz")).toBeInTheDocument();
    expect(within(account).getByText("2026-09-01")).toBeInTheDocument(); // rozilik versiyasi
    // XSS: script tegi matn sifatida chiqadi, DOM da <script> yaratilmaydi
    expect(within(account).getByText(/<script>alert\(1\)<\/script>/)).toBeInTheDocument();
    expect(document.querySelector("main script")).toBeNull();

    const memberships = screen.getByRole("region", { name: messages["myData.section.memberships"] });
    expect(within(memberships).getByText("AI-21")).toBeInTheDocument();
    expect(within(memberships).getByText(messages["myData.membership.approved"])).toBeInTheDocument();

    const scores = screen.getByRole("region", { name: messages["myData.section.scores"] });
    expect(within(scores).getByText(/84\.50 \/ 100/)).toBeInTheDocument();
    expect(within(scores).getByText(/Tasdiqlangan ball: 85\.00/)).toBeInTheDocument();
    expect(within(scores).getByText("Faol ishtirok")).toBeInTheDocument();
    expect(within(scores).getByText(messages["score.notAvailable"])).toBeInTheDocument();
    expect(within(scores).getByText("9 / 10")).toBeInTheDocument();
    expect(within(scores).getByText(/Chiziqli regressiya/)).toBeInTheDocument();
    expect(within(scores).getByText(/Mustaqil ish 1/)).toBeInTheDocument();

    const sessions = screen.getByRole("region", { name: messages["myData.section.sessions"] });
    expect(within(sessions).getByText("198.51.100.10")).toBeInTheDocument();
    expect(within(sessions).getByText(/Desktop · Chrome · Linux/)).toBeInTheDocument();
    // MON-11: faol vaqt — kun, mavzu, tur, davomiyligi
    const labRow = within(sessions).getByText(messages["myData.active.lab"]).closest("tr");
    expect(labRow).toHaveTextContent("2026-12-08M02");
    expect(labRow).toHaveTextContent(messages["myData.duration.hm"].replace("{h}", "1").replace("{m}", "30"));
    expect(within(sessions).getByText(messages["myData.active.other"]).closest("tr")).toHaveTextContent("—");

    const certs = screen.getByRole("region", { name: messages["myData.section.certificates"] });
    expect(within(certs).getByText("MLAB-2026-ABCD1234")).toBeInTheDocument();
    expect(within(certs).getByText(messages["cert.status.valid"])).toBeInTheDocument();
    expect(within(certs).getByText(messages["cert.status.revoked"])).toBeInTheDocument();
    expect(within(certs).getByRole("link", { name: messages["myData.certificates.downloadHint"] })).toHaveAttribute(
      "href",
      "/my-scores",
    );
  });

  it("bo'sh ro'yxatlar, ball va sertifikat yo'q holatini chiroyli ko'rsatadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/me/data": () => ({ status: 200, body: EMPTY_DATA }),
    });

    render(<App />);
    expect(await screen.findByRole("heading", { name: messages["myData.title"] })).toBeInTheDocument();

    const scores = await screen.findByRole("region", { name: messages["myData.section.scores"] });
    expect(within(scores).getByText(messages["myData.scores.empty"])).toBeInTheDocument();

    const memberships = screen.getByRole("region", { name: messages["myData.section.memberships"] });
    expect(within(memberships).getByText(messages["myData.empty"])).toBeInTheDocument();

    const certs = screen.getByRole("region", { name: messages["myData.section.certificates"] });
    expect(within(certs).getByText(messages["myData.certificates.empty"])).toBeInTheDocument();
  });

  it("yuklash xatosida ogohlantirish va Qayta urinish tugmasi ishlaydi", async () => {
    let fail = true;
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/me/data": () =>
        fail ? { status: 500, body: { detail: "err" } } : { status: 200, body: EMPTY_DATA },
    });

    render(<App />);
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(messages["myData.loadFailed"]);

    fail = false;
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: messages["common.retry"] }));
    expect(await screen.findByRole("region", { name: messages["myData.section.account"] })).toBeInTheDocument();
  });

  it("kirmagan foydalanuvchi /my-data dan /login?next=/my-data ga yo'naltiriladi va safeNext ruxsat beradi", async () => {
    expect(safeNext("/my-data")).toBe("/my-data");
    mockApi({
      "GET /api/auth/me": () => ({ status: 403, body: {} }),
    });

    render(<App />);
    await waitFor(() => {
      expect(window.location.pathname).toBe("/login");
      expect(window.location.search).toBe("?next=/my-data");
    });
  });

  it("avatar menyusida Mening ma'lumotlarim havolasi mavjud", async () => {
    window.history.replaceState(null, "", "/");
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/me/membership": () => ({ status: 200, body: { membership: null } }),
    });

    render(<App />);
    const avatarBtn = await screen.findByRole("button", { name: messages["header.userMenu"] });
    const user = userEvent.setup();
    await user.click(avatarBtn);
    const menu = screen.getByRole("menu", { name: messages["header.userMenu"] });
    expect(within(menu).getByRole("menuitem", { name: messages["myData.title"] })).toHaveAttribute(
      "href",
      "/my-data",
    );
  });
});

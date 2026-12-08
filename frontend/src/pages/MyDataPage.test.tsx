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
  export: {
    format_version: 1,
    generated_at: "2026-12-08T08:00:00Z",
    complete: false,
    view_limit: 100,
  },
  account: {
    hemis_id: "300000000001",
    full_name: "Karimov Jasur",
    role: "student",
    direction: "Sun'iy intellekt",
    date_joined: "2026-09-01T05:00:00Z",
    last_login: "2026-12-08T07:30:00Z",
  },
  profile: {
    bio: "ML o'rganuvchi <script>alert(1)</script>",
    email: "jasur@example.uz",
    phone: "+998901234567",
    photo_url: null,
  },
  consents: {
    total: 1,
    items: [{ policy_version: "2026-09-01", accepted_at: "2026-09-01T05:01:00Z" }],
  },
  memberships: {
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
  results: {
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
    lab_events: {
      total: 3,
      items: [
        { topic: "M02", kind: "paste", size: 42, cell: "c1", at: "2026-10-10T09:55:00Z" },
      ],
    },
  },
  lab_works: {
    total: 1,
    items: [{ section: "AI-21", topic: "M02", version: 5, saved_at: "2026-10-10T09:59:00Z" }],
  },
  dataset_works: {
    total: 1,
    items: [{ dataset: "iris", version: 2, saved_at: "2026-10-12T12:00:00Z" }],
  },
  chat_messages: {
    total: 2,
    items: [
      {
        section: "AI-21",
        scope: "section",
        topic: null,
        text: "Salom hammaga!",
        has_image: true,
        created_at: "2026-11-01T08:00:00Z",
        deleted_at: null,
      },
      {
        section: "AI-21",
        scope: "lab",
        topic: "M02",
        text: "",
        has_image: false,
        created_at: "2026-11-02T08:00:00Z",
        deleted_at: "2026-11-02T08:05:00Z",
      },
    ],
  },
  instructor_messages: {
    total: 1,
    items: [
      {
        section: "AI-21",
        topic: "M02",
        text: "Yaxshi natija, davom eting.",
        created_at: "2026-10-11T09:00:00Z",
      },
    ],
  },
  tutor_requests: {
    total: 1,
    items: [
      {
        topic: "M02",
        mode: "guide",
        question: "MSE nimani o'lchaydi?",
        answer: "O'rtacha kvadrat xatoni o'lchaydi.",
        outcome: "ok",
        created_at: "2026-10-09T14:00:00Z",
      },
    ],
  },
};

const EMPTY_DATA: MyData = {
  export: {
    format_version: 1,
    generated_at: "2026-12-08T08:00:00Z",
    complete: false,
    view_limit: null,
  },
  account: {
    hemis_id: "300000000001",
    full_name: "Karimov Jasur",
    role: "student",
    direction: null,
    date_joined: "2026-09-01T05:00:00Z",
    last_login: null,
  },
  profile: {
    bio: "",
    email: "",
    phone: "",
    photo_url: null,
  },
  consents: { total: 0, items: [] },
  memberships: { total: 0, items: [] },
  results: {
    score: null,
    final_grades: { total: 0, items: [] },
    quizzes: { total: 0, items: [] },
    submissions: { total: 0, items: [] },
  },
  activity: {
    sessions: { total: 0, items: [] },
    events: { total: 0, items: [] },
    lab_events: { total: 0, items: [] },
  },
  lab_works: { total: 0, items: [] },
  dataset_works: { total: 0, items: [] },
  chat_messages: { total: 0, items: [] },
  instructor_messages: { total: 0, items: [] },
  tutor_requests: { total: 0, items: [] },
};

beforeEach(() => {
  window.history.replaceState(null, "", "/my-data");
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("RPT-05: Mening ma'lumotlarim sahifasi (#314)", () => {
  it("barcha bo'limlarni, jami sonlarni va XSS xavfsiz matnni ko'rsatadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/me/data": () => ({ status: 200, body: FULL_DATA }),
    });

    render(<App />);
    expect(await screen.findByRole("heading", { name: messages["myData.title"] })).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: messages["nav.breadcrumbs"] })).toBeInTheDocument();

    const account = await screen.findByRole("region", { name: messages["myData.section.account"] });
    expect(within(account).getByText("300000000001")).toBeInTheDocument();
    expect(within(account).getByText("Sun'iy intellekt")).toBeInTheDocument();
    expect(within(account).getByText("jasur@example.uz")).toBeInTheDocument();
    // XSS: script tegi matn sifatida chiqadi, DOM da <script> yaratilmaydi
    expect(within(account).getByText(/<script>alert\(1\)<\/script>/)).toBeInTheDocument();
    expect(document.querySelector("main script")).toBeNull();

    const consents = screen.getByRole("region", { name: messages["myData.section.consents"] });
    expect(within(consents).getByText("2026-09-01")).toBeInTheDocument();

    const memberships = screen.getByRole("region", { name: messages["myData.section.memberships"] });
    expect(within(memberships).getByText("AI-21")).toBeInTheDocument();
    expect(within(memberships).getByText(messages["myData.membership.approved"])).toBeInTheDocument();

    const scores = screen.getByRole("region", { name: messages["myData.section.scores"] });
    expect(within(scores).getByText(/84\.50 \/ 100/)).toBeInTheDocument();
    expect(within(scores).getByText(/Tasdiqlangan ball: 85\.00/)).toBeInTheDocument();
    expect(within(scores).getByText("Faol ishtirok")).toBeInTheDocument();
    expect(within(scores).getByText(messages["score.notAvailable"])).toBeInTheDocument();

    const quizzes = screen.getByRole("region", { name: messages["myData.section.quizzes"] });
    expect(within(quizzes).getByText("M01")).toBeInTheDocument();
    expect(within(quizzes).getByText("9 / 10")).toBeInTheDocument();

    const submissions = screen.getByRole("region", { name: messages["myData.section.submissions"] });
    expect(within(submissions).getByText(/Chiziqli regressiya/)).toBeInTheDocument();
    expect(within(submissions).getByText(/Mustaqil ish 1/)).toBeInTheDocument();

    const works = screen.getByRole("region", { name: messages["myData.section.works"] });
    expect(within(works).getByText("iris")).toBeInTheDocument();

    const sessions = screen.getByRole("region", { name: messages["myData.section.sessions"] });
    expect(within(sessions).getByText("198.51.100.10")).toBeInTheDocument();
    expect(within(sessions).getByText(/Desktop · Chrome · Linux/)).toBeInTheDocument();

    const chat = screen.getByRole("region", { name: messages["myData.section.chat"] });
    expect(within(chat).getByText(/Salom hammaga!/)).toBeInTheDocument();
    expect(within(chat).getByText("Yaxshi natija, davom eting.")).toBeInTheDocument();

    const tutor = screen.getByRole("region", { name: messages["myData.section.tutor"] });
    expect(within(tutor).getByText("MSE nimani o'lchaydi?")).toBeInTheDocument();
    expect(within(tutor).getByText("O'rtacha kvadrat xatoni o'lchaydi.")).toBeInTheDocument();
  });

  it("bo'sh ro'yxatlar va ball yo'q holatini chiroyli ko'rsatadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "GET /api/me/data": () => ({ status: 200, body: EMPTY_DATA }),
    });

    render(<App />);
    expect(await screen.findByRole("heading", { name: messages["myData.title"] })).toBeInTheDocument();

    const scores = await screen.findByRole("region", { name: messages["myData.section.scores"] });
    expect(within(scores).getByText(messages["myData.scores.empty"])).toBeInTheDocument();

    const quizzes = screen.getByRole("region", { name: messages["myData.section.quizzes"] });
    expect(within(quizzes).getByText(messages["myData.empty"])).toBeInTheDocument();

    const tutor = screen.getByRole("region", { name: messages["myData.section.tutor"] });
    expect(within(tutor).getByText(messages["myData.empty"])).toBeInTheDocument();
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

  it("JSON eksport muvaffaqiyatli yuklab oladi, 429 va tarmoq xatosini ko'rsatadi", async () => {
    let exportMode: "ok" | "429" | "500" | "network" = "ok";
    const createObjectURL = vi.fn(() => "blob:mock-export");
    const revokeObjectURL = vi.fn();
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL, revokeObjectURL }));

    const clickSpy = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});

    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: string) => {
        if (input === "/api/auth/me") return new Response(JSON.stringify(STUDENT), { status: 200 });
        if (input === "/api/me/announcements") {
          return new Response(JSON.stringify({ announcements: [] }), { status: 200 });
        }
        if (input === "/api/me/data") {
          return new Response(JSON.stringify(FULL_DATA), { status: 200 });
        }
        if (input === "/api/me/data/export") {
          if (exportMode === "network") throw new TypeError("offline");
          if (exportMode === "429") return new Response(JSON.stringify({ detail: "throttled" }), { status: 429 });
          if (exportMode === "500") return new Response(null, { status: 500 });
          return new Response(JSON.stringify({ ...FULL_DATA, export: { ...FULL_DATA.export, complete: true } }), {
            status: 200,
            headers: { "Content-Disposition": 'attachment; filename="mlab-malumotlarim-2026-12-08.json"' },
          });
        }
        return new Response(null, { status: 404 });
      }),
    );

    render(<App />);
    const downloadBtn = await screen.findByRole("button", { name: messages["myData.download"] });
    const user = userEvent.setup();

    await user.click(downloadBtn);
    await waitFor(() => expect(clickSpy).toHaveBeenCalledTimes(1));
    expect(createObjectURL).toHaveBeenCalledTimes(1);
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:mock-export");

    exportMode = "429";
    await user.click(downloadBtn);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["myData.exportRateLimited"]);

    exportMode = "500";
    await user.click(downloadBtn);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["myData.exportFailed"]);

    exportMode = "network";
    await user.click(downloadBtn);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["common.networkError"]);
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

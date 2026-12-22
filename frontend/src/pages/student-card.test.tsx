import {
  cleanup,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";
import App from "../App";
import StudentCardPage, { type StudentCard } from "./StudentCardPage";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const CARD = "/api/sections/3/students/42/card";
const FEED = "/api/sections/3/students/42/feed?limit=50";

const empty = { total: 0, items: [] };

const card = (over: Partial<StudentCard> = {}): StudentCard => ({
  student: {
    id: 42,
    full_name: "Test Talaba",
    hemis_id: "300000000042",
    direction: "Dasturiy injiniring",
    photo_url: null,
    email: "",
    phone: "+998900000000",
    date_joined: "2026-09-01T04:00:00Z",
    last_login: null,
  },
  memberships: [
    {
      section: "ML-1",
      status: "approved",
      requested_at: "2026-09-01T04:00:00Z",
      decided_at: "2026-09-02T04:00:00Z",
    },
  ],
  score: {
    total: "40.00",
    recommended: "40.00",
    max: 100,
    components: [
      {
        key: "practical",
        weight: 45,
        percent: "80.00",
        points: "36.00",
        available: true,
      },
      {
        key: "independent",
        weight: 25,
        percent: "0.00",
        points: "0.00",
        available: false,
      },
      {
        key: "knowledge",
        weight: 20,
        percent: "20.00",
        points: "4.00",
        available: true,
      },
      {
        key: "activity",
        weight: 10,
        percent: "0.00",
        points: "0.00",
        available: false,
      },
    ],
    confirmed: null,
  },
  xp: {
    total: 120,
    today: 10,
    daily_cap: 100,
    remaining_today: 90,
    level: 2,
    title: "Junior ML Engineer",
    level_xp: 100,
    next_level_xp: 300,
    badges: [
      {
        code: "first_lab",
        name: "Birinchi lab",
        condition: "Birinchi laboratoriya",
        awarded_at: "2026-12-01T05:00:00Z",
      },
    ],
  },
  topics: [
    {
      code: "M01",
      title: "Kirish",
      order: 1,
      lecture: { step: 3, total: 3, completed: true },
      quiz: { attempted: true, best: 90 },
      lab: { status: "submitted", score: "85.00" },
      independent: { status: "submitted" },
      locked: false,
      lock_reason: null,
      locks: {} as StudentCard["topics"][number]["locks"],
    },
    {
      code: "M02",
      title: "Regressiya",
      order: 2,
      lecture: { step: 1, total: 4, completed: false },
      quiz: { attempted: false, best: null },
      lab: null,
      independent: null,
      locked: true,
      lock_reason: "sequence",
      locks: {} as StudentCard["topics"][number]["locks"],
    },
  ],
  submissions: {
    total: 1,
    items: [
      {
        id: 7,
        assignment: "A01",
        topic: "M01",
        title: "Yig'indi",
        kind: "lab",
        status: "done",
        score: 90,
        final_score: "85.00",
        penalty_percent: 5,
        policy: "late",
        created_at: "2026-12-01T05:00:00Z",
        finished_at: "2026-12-01T05:01:00Z",
      },
    ],
  },
  quizzes: {
    total: 2,
    items: [
      {
        topic: "M01",
        number: 1,
        started_at: "2026-12-01T06:00:00Z",
        submitted_at: "2026-12-01T06:10:00Z",
        score: 9,
        max_score: 10,
      },
      {
        topic: "M01",
        number: 2,
        started_at: "2026-12-02T06:00:00Z",
        submitted_at: null,
        score: null,
        max_score: 10,
      },
    ],
  },
  sessions: {
    total: 1,
    items: [
      {
        id: 1,
        started_at: "2026-12-01T04:00:00Z",
        last_seen_at: "2026-12-01T05:00:00Z",
        ended_at: null,
        online_seconds: 1800,
        ip: null,
        device: "",
        browser: "Chrome",
        os: "Linux",
      },
    ],
  },
  tutor: {
    total: 2,
    items: [
      {
        id: 6,
        topic: "M01",
        mode: "explain",
        outcome: "ok",
        question: "kodni yozib ber",
        leak_blocked: true,
        created_at: "2026-12-01T05:40:00Z",
      },
      {
        id: 5,
        topic: "M01",
        mode: "guide",
        outcome: "unavailable",
        question: "fit nima qiladi?",
        leak_blocked: false,
        created_at: "2026-12-01T05:30:00Z",
      },
    ],
  },
  ...over,
});

const item = (id: number, label: string) => ({
  at: "2026-12-01T05:00:00Z",
  source: "page" as const,
  id,
  kind: "lecture",
  label,
  topic: "M01",
  detail: {},
});

describe("StudentCardPage (RPT-06, #600)", () => {
  it("barcha bo'limlar: profil, a'zolik, ballar, mavzular, topshirishlar, testlar, sessiyalar, AI", async () => {
    mockApi({
      [`GET ${CARD}`]: () => ({ status: 200, body: card() }),
      [`GET ${FEED}`]: () => ({
        status: 200,
        body: { next: null, results: [] },
      }),
    });
    render(<StudentCardPage sectionId={3} studentId={42} />);
    expect(
      await screen.findByRole("heading", { level: 1, name: "Test Talaba" }),
    ).toBeInTheDocument();
    const profile = screen.getByRole("region", {
      name: messages["studentCard.profile"],
    });
    expect(within(profile).getByText("300000000042")).toBeInTheDocument();
    expect(
      within(profile).getByText("Dasturiy injiniring"),
    ).toBeInTheDocument();
    expect(
      within(profile).getByText("2-daraja (Junior ML Engineer), 120 XP"),
    ).toBeInTheDocument();
    expect(within(profile).getByText("Birinchi lab")).toBeInTheDocument();
    expect(within(profile).getByText("01.09.2026 09:00")).toBeInTheDocument();

    const membership = screen.getByRole("region", {
      name: messages["studentCard.memberships"],
    });
    expect(
      within(membership).getByText(/ML-1 · Tasdiqlangan/),
    ).toBeInTheDocument();

    const score = screen.getByRole("region", {
      name: messages["studentCard.score"],
    });
    expect(within(score).getByText(/40\.00 \/ 100/)).toBeInTheDocument();
    expect(within(score).getByText(/Mustaqil: /)).toHaveTextContent(
      messages["score.notAvailable"],
    );

    const topics = screen.getByRole("region", {
      name: messages["studentCard.topics"],
    });
    const rows = within(topics).getAllByRole("row");
    expect(rows[1]).toHaveTextContent("M01. Kirish");
    expect(rows[1]).toHaveTextContent(messages["studentCard.done"]);
    expect(rows[1]).toHaveTextContent("90%");
    expect(rows[1]).toHaveTextContent("85.00");
    expect(rows[2]).toHaveTextContent("1 / 4");
    expect(rows[2]).toHaveTextContent(messages["studentCard.locked"]);

    const subs = screen.getByRole("region", { name: /Topshirishlar/ });
    expect(
      within(subs).getByText(/A01 \(M01\) Yig'indi · Amaliy/),
    ).toHaveTextContent("jarima 5%");

    const quizzes = screen.getByRole("region", { name: /Testlar/ });
    expect(within(quizzes).getByText(/1-urinish/)).toHaveTextContent("9 / 10");
    expect(within(quizzes).getByText(/2-urinish/)).toHaveTextContent(
      messages["studentCard.notSubmitted"],
    );

    const sessions = screen.getByRole("region", { name: /Sessiyalar/ });
    expect(
      within(sessions).getByText(/faol 30 daqiqa · Chrome, Linux/),
    ).toBeInTheDocument();

    const tutor = screen.getByRole("region", { name: /AI tutor savollari/ });
    expect(within(tutor).getByText("fit nima qiladi?")).toBeInTheDocument();
    expect(
      within(tutor).getByText(/Yo'naltiruvchi · AI javob bermadi/),
    ).toBeInTheDocument();
    // AI-11 (#724): faqat to'silgan javob belgilanadi.
    expect(
      within(tutor).getAllByText(/yechimga juda o'xshagani uchun almashtirildi/),
    ).toHaveLength(1);
  });

  it("bo'sh holatlar va noma'lum qiymatlar xom ko'rsatiladi", async () => {
    mockApi({
      [`GET ${CARD}`]: () => ({
        status: 200,
        body: card({
          memberships: [],
          topics: [],
          submissions: {
            total: 1,
            items: [
              {
                ...(card().submissions
                  .items[0] as StudentCard["submissions"]["items"][number]),
                status: "weird",
                kind: "new_kind",
                penalty_percent: 0,
              },
            ],
          },
          quizzes: empty,
          sessions: empty,
          tutor: empty,
          student: {
            ...card().student,
            photo_url: "/media/p.jpg",
            direction: null,
            email: "a@b.uz",
          },
        }),
      }),
      [`GET ${FEED}`]: () => ({
        status: 200,
        body: { next: null, results: [] },
      }),
    });
    const { container } = render(
      <StudentCardPage sectionId={3} studentId={42} />,
    );
    await screen.findByRole("heading", { level: 1, name: "Test Talaba" });
    // 5 ta blok + faollik lentasi (alohida so'rov).
    await waitFor(() =>
      expect(screen.getAllByText(messages["studentCard.empty"])).toHaveLength(
        6,
      ),
    );
    expect(screen.getByText(/new_kind · weird/)).toBeInTheDocument();
    expect(screen.getByText("a@b.uz")).toBeInTheDocument();
    expect(container.querySelector("img")).toHaveAttribute(
      "src",
      "/media/p.jpg",
    );
  });

  it("faollik lentasi: 'Ko'proq yuklash' keyset next bilan davom etadi va oxirida yo'qoladi", async () => {
    const calls = mockApi({
      [`GET ${CARD}`]: () => ({ status: 200, body: card() }),
      [`GET ${FEED}`]: () => ({
        status: 200,
        body: {
          next: "http://testserver/api/sections/3/students/42/feed?cursor=abc&limit=50",
          results: [item(1, "Ma'ruza M01, 3-qadam")],
        },
      }),
      "GET /api/sections/3/students/42/feed?cursor=abc&limit=50": () => ({
        status: 200,
        body: { next: null, results: [item(2, "Topshirish A01 (M01)")] },
      }),
    });
    const user = userEvent.setup();
    render(<StudentCardPage sectionId={3} studentId={42} />);
    const feed = await screen.findByRole("region", {
      name: messages["studentCard.feed"],
    });
    expect(
      await within(feed).findByText("Ma'ruza M01, 3-qadam"),
    ).toBeInTheDocument();
    await user.click(
      within(feed).getByRole("button", { name: messages["studentCard.more"] }),
    );
    expect(
      await within(feed).findByText("Topshirish A01 (M01)"),
    ).toBeInTheDocument();
    expect(within(feed).getByText("Ma'ruza M01, 3-qadam")).toBeInTheDocument();
    expect(
      within(feed).queryByRole("button", {
        name: messages["studentCard.more"],
      }),
    ).toBeNull();
    expect(calls.map((c) => c.path)).toContain(
      "/api/sections/3/students/42/feed?cursor=abc&limit=50",
    );
  });

  it("lenta xatosi va bo'sh lenta", async () => {
    mockApi({
      [`GET ${CARD}`]: () => ({ status: 200, body: card() }),
      [`GET ${FEED}`]: () => ({
        status: 200,
        body: {
          next: "/api/sections/3/students/42/feed?cursor=x&limit=50",
          results: [item(1, "Birinchi")],
        },
      }),
    });
    const user = userEvent.setup();
    render(<StudentCardPage sectionId={3} studentId={42} />);
    const feed = await screen.findByRole("region", {
      name: messages["studentCard.feed"],
    });
    await user.click(
      await within(feed).findByRole("button", {
        name: messages["studentCard.more"],
      }),
    );
    expect(
      await within(feed).findByText(messages["studentCard.feedFailed"]),
    ).toBeInTheDocument();
    expect(within(feed).getByText("Birinchi")).toBeInTheDocument();
  });

  it("lenta birinchi so'rovda xato", async () => {
    mockApi({
      [`GET ${CARD}`]: () => ({ status: 200, body: card() }),
      [`GET ${FEED}`]: () => ({ status: 500, body: {} }),
    });
    render(<StudentCardPage sectionId={3} studentId={42} />);
    const feed = await screen.findByRole("region", {
      name: messages["studentCard.feed"],
    });
    expect(
      await within(feed).findByText(messages["studentCard.feedFailed"]),
    ).toBeInTheDocument();
  });

  it("begona guruh (404) — 'Topilmadi' va a'zolarga havola", async () => {
    mockApi({
      [`GET ${CARD}`]: () => ({ status: 404, body: { detail: "Topilmadi." } }),
    });
    render(<StudentCardPage sectionId={3} studentId={42} />);
    expect(
      await screen.findByText(messages["studentCard.notFound"]),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: messages["studentCard.back"] }),
    ).toHaveAttribute("href", "/sections/3/members");
  });

  it("403 va server xatosi — qayta urinish", async () => {
    let n = 0;
    mockApi({
      [`GET ${CARD}`]: () => {
        n += 1;
        return n === 1
          ? { status: 403, body: {} }
          : { status: 200, body: card() };
      },
      [`GET ${FEED}`]: () => ({
        status: 200,
        body: { next: null, results: [] },
      }),
    });
    const user = userEvent.setup();
    render(<StudentCardPage sectionId={3} studentId={42} />);
    expect(
      await screen.findByText(messages["topics.noAccess"]),
    ).toBeInTheDocument();
    await user.click(
      screen.getByRole("button", { name: messages["common.retry"] }),
    );
    expect(
      await screen.findByRole("heading", { level: 1, name: "Test Talaba" }),
    ).toBeInTheDocument();
  });

  it("tarmoq va 500 xatolari", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => Promise.reject(new TypeError("offline"))),
    );
    render(<StudentCardPage sectionId={3} studentId={42} />);
    expect(
      await screen.findByText(messages["common.networkError"]),
    ).toBeInTheDocument();
    cleanup();
    vi.unstubAllGlobals();
    mockApi({ [`GET ${CARD}`]: () => ({ status: 500, body: {} }) });
    render(<StudentCardPage sectionId={3} studentId={42} />);
    expect(
      await screen.findByText(messages["common.unexpectedError"]),
    ).toBeInTheDocument();
  });
});

describe("RPT-06 (#600): guruh a'zolaridan kartaga o'tish (App)", () => {
  it("o'qituvchi a'zolar ro'yxatidagi ismni bosadi va kartani ko'radi; talaba uchun yo'l yo'q", async () => {
    const TEACHER = {
      hemis_id: "100000000001",
      full_name: "Ustoz Sinov",
      role: "instructor",
      direction: null,
      must_change_password: false,
    };
    const SECTION = {
      id: 3,
      name: "ML-1",
      course: "ml",
      course_title: "ML",
      instructor: null,
      join_token: "t",
    };
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: TEACHER }),
      "GET /api/sections": () => ({
        status: 200,
        body: { results: [SECTION] },
      }),
      "GET /api/sections/3": () => ({ status: 200, body: SECTION }),
      "GET /api/sections/3/members?status=pending": () => ({
        status: 200,
        body: { results: [] },
      }),
      "GET /api/sections/3/members?status=approved": () => ({
        status: 200,
        body: {
          results: [
            {
              id: 1,
              status: "approved",
              student: {
                id: 42,
                hemis_id: "300000000042",
                full_name: "Test Talaba",
              },
            },
          ],
        },
      }),
      [`GET ${CARD}`]: () => ({ status: 200, body: card() }),
      [`GET ${FEED}`]: () => ({
        status: 200,
        body: { next: null, results: [] },
      }),
    });
    window.history.replaceState(null, "", "/sections/3/members");
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole("link", { name: "Test Talaba" }));
    expect(window.location.pathname).toBe("/sections/3/students/42");
    expect(
      await screen.findByRole("heading", { level: 1, name: "Test Talaba" }),
    ).toBeInTheDocument();
    window.history.replaceState(null, "", "/");
  });
});

import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";

const STUDENT = { hemis_id: "123456789012", full_name: "Test Talaba", role: "student", direction: 1, must_change_password: false };

const TOPICS = {
  course: { slug: "machine-learning", title: "Machine Learning" },
  topics: [
    { code: "M01", title: "ML asoslari", order: 1, steps: 3, questions: 4, lab: { status: "open", opens_at: null, closes_at: null } },
    { code: "M02", title: "Ma'lumotlar", order: 2, steps: 5, questions: 0, lab: { status: "closed", opens_at: null, closes_at: null } },
  ],
};

const LECTURE = {
  topic: { code: "M01", title: "ML asoslari" },
  title: "ML asoslari",
  prev: null,
  next: "M02",
  steps: [
    { order: 1, title: "Kirish", body: "**ML** — ma'lumotdan o'rganish.\n\n![Chiziq](/api/course/images/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa)", question: null },
    { order: 2, title: "Sinab ko'r", body: "```python try\nprint(2 + 2)\n```", question: null },
    {
      order: 3,
      title: "Savol",
      body: "",
      question: { question: "Spam filtri qaysi tur?", options: ["Nazoratli", "Nazoratsiz"], answer: 0, explain: "Belgilar bor." },
    },
  ],
};

function visit(path: string) {
  window.history.replaceState(null, "", path);
}

beforeEach(() => {
  vi.stubGlobal("WebSocket", undefined);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("ma'ruzalar (CNT-02)", () => {
  it("mavzular ro'yxati: qadamlar soni va laboratoriya holati", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics": () => ({ status: 200, body: TOPICS }),
    });
    visit("/topics");
    render(<App />);
    expect(await screen.findByRole("heading", { name: "Machine Learning" })).toBeInTheDocument();
    const items = screen.getAllByRole("listitem");
    expect(within(items[0] as HTMLElement).getByRole("link", { name: "M01. ML asoslari" })).toHaveAttribute("href", "/topics/M01");
    expect(items[0]).toHaveTextContent("3 qadam");
    expect(within(items[0] as HTMLElement).getByRole("link", { name: messages["topics.lab.open"] })).toHaveAttribute(
      "href",
      "/labs/M01",
    );
    expect(items[1]).toHaveTextContent(messages["topics.lab.closed"]);
    expect(within(items[1] as HTMLElement).queryByRole("link", { name: messages["topics.lab.closed"] })).toBeNull();
  });

  it("a'zo bo'lmagan — tushunarli xabar", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics": () => ({ status: 403, body: { detail: "x" } }),
    });
    visit("/topics");
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["topics.noAccess"]);
  });

  it("qadamlar bo'yicha yurish, sinab ko'r bloki va tezkor savol", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics/M01/lecture": () => ({ status: 200, body: LECTURE }),
    });
    const user = userEvent.setup();
    visit("/topics/M01");
    const { container } = render(<App />);
    expect(await screen.findByRole("heading", { name: "Kirish" })).toBeInTheDocument();
    const lectureBody = container.querySelector(".card.lecture-step .lecture-body");
    expect(lectureBody).not.toBeNull();
    expect(lectureBody).toHaveTextContent("ML — ma'lumotdan o'rganish.");
    expect(screen.getByText("Qadam 1 / 3")).toBeInTheDocument();
    expect(screen.getByText("ML").tagName).toBe("STRONG");
    expect(screen.getByRole("img", { name: "Chiziq" })).toHaveAttribute("src", "/api/course/images/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa");
    expect(screen.getByRole("button", { name: messages["lecture.prev"] })).toBeDisabled();

    await user.click(screen.getByRole("button", { name: messages["lecture.next"] }));
    expect(screen.getByRole("heading", { name: "Sinab ko'r" })).toHaveFocus();
    expect(screen.getByText(messages["lecture.try"])).toBeInTheDocument();
    expect(screen.getByText("print(2 + 2)")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: messages["lecture.next"] }));
    const check = screen.getByRole("button", { name: messages["lecture.check"] });
    expect(check).toBeDisabled();
    await user.click(screen.getByRole("radio", { name: "B) Nazoratsiz" }));
    await user.click(check);
    expect(screen.getByRole("status")).toHaveTextContent("Noto'g'ri. To'g'ri javob: A) Nazoratli. Belgilar bor.");
    await user.click(screen.getByRole("radio", { name: "A) Nazoratli" }));
    expect(screen.queryByRole("status")).toBeNull();
    await user.click(check);
    expect(screen.getByRole("status")).toHaveTextContent(messages["lecture.correct"]);

    expect(screen.getByRole("link", { name: "Keyingi mavzu: M02 →" })).toHaveAttribute("href", "/topics/M02");
    await user.click(screen.getByRole("button", { name: messages["lecture.prev"] }));
    expect(screen.getByRole("heading", { name: "Sinab ko'r" })).toBeInTheDocument();
  });

  it("noma'lum mavzu — 404 xabari", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics/M09/lecture": () => ({ status: 404, body: {} }),
    });
    visit("/topics/M09");
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["lecture.notFound"]);
  });

  it("kirmagan foydalanuvchi mavzular sahifasidan login'ga ?next= bilan (#595)", async () => {
    mockApi({ "GET /api/auth/me": () => ({ status: 403, body: {} }) });
    visit("/topics");
    render(<App />);
    await waitFor(() => expect(window.location.pathname).toBe("/login"));
    expect(window.location.search).toBe("?next=/topics");
    expect(screen.queryByRole("heading", { name: messages["notFound.title"] })).not.toBeInTheDocument();
  });

  it("bosh sahifada ma'ruzalar havolasi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/membership": () => ({ status: 200, body: { membership: null } }),
    });
    visit("/");
    render(<App />);
    const links = await screen.findAllByRole("link", { name: messages["nav.topics"] });
    expect(links.some((link) => link.getAttribute("href") === "/topics")).toBe(true);
  });

  it("LAB-05 (#352): Ma'ruzalar ro'yxati va Bosh sahifada laboratoriyalar progressi ko'rinadi", async () => {
    const progress = {
      total: 15,
      completed: 3,
      submitted: 5,
      percent: 20,
      items: [
        { topic_code: "M01", assignment_code: "A01", title: "ML asoslari", status: "completed", best_score: "100.00" },
        { topic_code: "M02", assignment_code: "A02", title: "Tozalash", status: "in_progress", best_score: null },
      ],
    };
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/membership": () => ({
        status: 200,
        body: { membership: { status: "approved", section: "ML-21", instructor: "Ustoz" } },
      }),
      "GET /api/me/next-window": () => ({
        status: 200,
        body: { server_time: new Date().toISOString(), open: [], next: null },
      }),
      "GET /api/me/labs/progress": () => ({ status: 200, body: progress }),
      "GET /api/course/topics": () => ({
        status: 200,
        body: {
          course: { slug: "ml", title: "ML" },
          topics: [
            { code: "M01", title: "ML asoslari", order: 1, steps: 2, questions: 0, lab: { status: "open", opens_at: null, closes_at: null } },
            { code: "M02", title: "Tozalash", order: 2, steps: 2, questions: 0, lab: { status: "closed", opens_at: null, closes_at: null } },
          ],
        },
      }),
    });
    visit("/topics");
    render(<App />);
    expect(await screen.findByText("3 / 15 bajarildi (20%)")).toBeInTheDocument();
    expect(screen.getByText(messages["progress.status.completed"])).toBeInTheDocument();
    expect(screen.getByText(messages["progress.status.in_progress"])).toBeInTheDocument();

    cleanup();
    visit("/");
    render(<App />);
    expect(await screen.findByText("3 / 15 bajarildi (20%)")).toBeInTheDocument();
  });

  it("CNT-02 / NFR-13 (#586): ?step=N URL bilan sinxronlanadi, pushState va popstate qadamni tiklaydi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics/M01/lecture": () => ({ status: 200, body: LECTURE }),
    });
    const user = userEvent.setup();

    // 1. To'g'ridan-to'g'ri ?step=2 bilan ochish (F5 holati)
    visit("/topics/M01?step=2");
    render(<App />);
    expect(await screen.findByRole("heading", { name: "Sinab ko'r" })).toBeInTheDocument();
    expect(screen.getByText("Qadam 2 / 3")).toBeInTheDocument();

    // 2. Keyingi qadam URL ni ?step=3 ga pushState qiladi
    const pushSpy = vi.spyOn(window.history, "pushState");
    await user.click(screen.getByRole("button", { name: messages["lecture.next"] }));
    expect(screen.getByRole("heading", { name: "Savol" })).toHaveFocus();
    expect(window.location.search).toBe("?step=3");
    expect(pushSpy).toHaveBeenCalledWith(null, "", "/topics/M01?step=3");

    // 3. Oldingi qadam URL ni ?step=2 ga yangilaydi
    await user.click(screen.getByRole("button", { name: messages["lecture.prev"] }));
    expect(screen.getByRole("heading", { name: "Sinab ko'r" })).toHaveFocus();
    expect(window.location.search).toBe("?step=2");

    // 4. Brauzer Orqaga (popstate) — ?step=1 / parametrsiz holatga qaytadi va sarlavhaga fokus beradi
    window.history.replaceState(null, "", "/topics/M01");
    window.dispatchEvent(new PopStateEvent("popstate"));
    expect(await screen.findByRole("heading", { name: "Kirish" })).toHaveFocus();
    expect(screen.getByText("Qadam 1 / 3")).toBeInTheDocument();

    // 5. Brauzer Oldinga (popstate) — ?step=3 ni tiklaydi
    window.history.replaceState(null, "", "/topics/M01?step=3");
    window.dispatchEvent(new PopStateEvent("popstate"));
    expect(await screen.findByRole("heading", { name: "Savol" })).toHaveFocus();
    expect(screen.getByText("Qadam 3 / 3")).toBeInTheDocument();
    pushSpy.mockRestore();
  });

  it("CNT-02 (#586): noto'g'ri yoki chegaradan tashqari ?step= xavfsiz qayta ishlanadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics/M01/lecture": () => ({ status: 200, body: LECTURE }),
    });

    // Chegaradan katta (?step=99) -> oxirgi qadam (3)
    visit("/topics/M01?step=99");
    render(<App />);
    expect(await screen.findByRole("heading", { name: "Savol" })).toBeInTheDocument();
    expect(screen.getByText("Qadam 3 / 3")).toBeInTheDocument();

    // Noto'g'ri (?step=abc) -> 1-qadam
    cleanup();
    visit("/topics/M01?step=abc");
    render(<App />);
    expect(await screen.findByRole("heading", { name: "Kirish" })).toBeInTheDocument();
    expect(screen.getByText("Qadam 1 / 3")).toBeInTheDocument();

    // Nol (?step=0) -> 1-qadam
    cleanup();
    visit("/topics/M01?step=0");
    render(<App />);
    expect(await screen.findByRole("heading", { name: "Kirish" })).toBeInTheDocument();
    expect(screen.getByText("Qadam 1 / 3")).toBeInTheDocument();
  });

  it("NFR-12 (#596): o'qituvchi va admin /topics da /api/me/labs/progress chaqirmaydi", async () => {
    for (const role of ["instructor", "admin", "super_admin"] as const) {
      const calls = mockApi({
        "GET /api/auth/me": () => ({ status: 200, body: { ...STUDENT, role } }),
        "GET /api/course/topics": () => ({ status: 200, body: TOPICS }),
        "GET /api/me/labs/progress": () => ({ status: 403, body: {} }),
      });
      visit("/topics");
      render(<App />);
      expect(await screen.findByRole("heading", { name: "Machine Learning" })).toBeInTheDocument();
      expect(calls.some((c) => c.path === "/api/me/labs/progress")).toBe(false);
      cleanup();
    }
  });

  it("NFR-12 (#596): a'zo bo'lmagan talaba /topics da /api/me/labs/progress chaqirmaydi", async () => {
    const calls = mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/membership": () => ({ status: 200, body: { membership: null } }),
      "GET /api/course/topics": () => ({ status: 403, body: { detail: "x" } }),
      "GET /api/me/labs/progress": () => ({ status: 403, body: {} }),
    });
    visit("/topics");
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["topics.noAccess"]);
    expect(calls.some((c) => c.path === "/api/me/labs/progress")).toBe(false);
  });
});

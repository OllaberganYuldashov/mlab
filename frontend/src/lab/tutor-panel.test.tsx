import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";
import TutorPanel from "./TutorPanel";

afterEach(cleanup);

describe("TutorPanel (AI-01, AI-03, #231)", () => {
  it("rejim va qolgan limitni ko'rsatadi, savol yuboradi va javobni xavfsiz oddiy matnda chiqaradi", async () => {
    const calls = mockApi({
      "GET /api/labs/M01/tutor/status": () => ({
        status: 200,
        body: { mode: "guide", remaining: 10, limit: 30, reason: null },
      }),
      "POST /api/labs/M01/tutor": () => ({
        status: 200,
        body: {
          answer:
            "Avval <script>alert(1)</script> va [havola](https://evil.example) emas, o'zgaruvchini tekshiring.",
          remaining: 9,
        },
      }),
    });

    const user = userEvent.setup();
    const { container } = render(
      <TutorPanel code="M01" getCode={() => "x = 1\nprint(x)"} />,
    );

    expect(await screen.findByText(messages["ai.guide"])).toBeInTheDocument();
    expect(screen.getByText(/10 \/ 30/)).toBeInTheDocument();

    const input = screen.getByLabelText(messages["lab.tutor.questionLabel"]);
    // AI-04 (#495): shaxsiy ma'lumot yozmaslik eslatmasi savol maydoniga bog'langan
    expect(input).toHaveAccessibleDescription(messages["lab.tutor.privacy"]);
    await user.type(input, "Nega xato chiqyapti?");
    await user.click(screen.getByRole("button", { name: messages["lab.tutor.send"] }));

    const answer = await screen.findByText(/Avval <script>alert\(1\)<\/script>/);
    expect(answer).toBeInTheDocument();
    // Xavfsizlik (security-reviewer): HTML teg, script yoki havola yaratilmaydi — faqat oddiy matn
    expect(container.querySelector("script")).toBeNull();
    expect(container.querySelector("a")).toBeNull();
    expect(container.querySelector("img")).toBeNull();

    expect(screen.getByText(/9 \/ 30/)).toBeInTheDocument();
    const post = calls.find((c) => c.method === "POST" && c.path === "/api/labs/M01/tutor");
    expect(post?.body).toEqual({
      question: "Nega xato chiqyapti?",
      code: "x = 1\nprint(x)",
    });
  });

  it("AI-03: savol maydoniga paste/drop o'chirilgan va AI javobidan copy/cut/contextmenu o'chirilgan", async () => {
    mockApi({
      "GET /api/labs/M01/tutor/status": () => ({
        status: 200,
        body: { mode: "explain", remaining: 5, limit: 30, reason: null },
      }),
      "POST /api/labs/M01/tutor": () => ({
        status: 200,
        body: { answer: "Kodingizdagi sikl chegarasiga e'tibor bering.", remaining: 4 },
      }),
    });

    const user = userEvent.setup();
    render(<TutorPanel code="M01" getCode={() => ""} />);
    await screen.findByText(messages["ai.explain"]);

    const input = screen.getByLabelText(messages["lab.tutor.questionLabel"]);
    const pasteEvent = new Event("paste", { bubbles: true, cancelable: true });
    fireEvent(input, pasteEvent);
    expect(pasteEvent.defaultPrevented).toBe(true);
    expect(screen.getByText(messages["lab.tutor.noPaste"])).toBeInTheDocument();

    const dropEvent = new Event("drop", { bubbles: true, cancelable: true });
    fireEvent(input, dropEvent);
    expect(dropEvent.defaultPrevented).toBe(true);

    await user.type(input, "Sikl nega to'xtamayapti?");
    await user.click(screen.getByRole("button", { name: messages["lab.tutor.send"] }));

    const answerEl = await screen.findByText("Kodingizdagi sikl chegarasiga e'tibor bering.");
    const copyEvent = new Event("copy", { bubbles: true, cancelable: true });
    fireEvent(answerEl, copyEvent);
    expect(copyEvent.defaultPrevented).toBe(true);
    expect(screen.getByText(messages["lab.tutor.noCopy"])).toBeInTheDocument();

    const cutEvent = new Event("cut", { bubbles: true, cancelable: true });
    fireEvent(answerEl, cutEvent);
    expect(cutEvent.defaultPrevented).toBe(true);

    const ctxEvent = new MouseEvent("contextmenu", { bubbles: true, cancelable: true });
    fireEvent(answerEl, ctxEvent);
    expect(ctxEvent.defaultPrevented).toBe(true);
  });

  it("nazorat yoki o'chiq rejimda forma bloklanadi", async () => {
    mockApi({
      "GET /api/labs/M01/tutor/status": () => ({
        status: 200,
        body: { mode: "off", remaining: 30, limit: 30, reason: "ai_proctored" },
      }),
    });

    render(<TutorPanel code="M01" getCode={() => ""} />);
    expect(await screen.findByText(messages["ai.off"])).toBeInTheDocument();
    expect(screen.getByText(messages["lab.tutor.proctored"])).toBeInTheDocument();
    expect(screen.getByLabelText(messages["lab.tutor.questionLabel"])).toBeDisabled();
    expect(screen.getByRole("button", { name: messages["lab.tutor.send"] })).toBeDisabled();
  });

  it("xatoda (503 / 429) qayta urinmaydi va server xabarini ko'rsatadi", async () => {
    const calls = mockApi({
      "GET /api/labs/M01/tutor/status": () => ({
        status: 200,
        body: { mode: "full", remaining: 1, limit: 30, reason: null },
      }),
      "POST /api/labs/M01/tutor": () => ({
        status: 503,
        body: { code: "ai_unavailable", detail: "AI yordamchi hozir javob bera olmadi." },
      }),
    });

    const user = userEvent.setup();
    render(<TutorPanel code="M01" getCode={() => ""} />);
    await screen.findByText(messages["ai.full"]);

    // Kod yuborish belgisini o'chirish ham ishlaydi
    const includeCode = screen.getByLabelText(messages["lab.tutor.includeCode"]);
    await user.click(includeCode);

    const input = screen.getByLabelText(messages["lab.tutor.questionLabel"]);
    fireEvent.change(input, { target: { value: "Salom" } });
    await user.click(screen.getByRole("button", { name: messages["lab.tutor.send"] }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "AI yordamchi hozir javob bera olmadi.",
    );
    const posts = calls.filter((c) => c.method === "POST");
    expect(posts).toHaveLength(1);
    expect(posts[0]?.body).toEqual({ question: "Salom" });
  });
});

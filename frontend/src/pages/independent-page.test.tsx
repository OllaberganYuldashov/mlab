import { act, cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import messages from "../i18n/uz.json";
import type { Submission } from "../lab/submissions";
import { mockApi } from "../test-utils";
import IndependentPage, { type Independent } from "./IndependentPage";

const draftKey = (code: string) => `mlab:lab:independent:${code}`;

const watcher = vi.hoisted(() => ({
  update: null as null | ((s: Submission) => void),
}));

vi.mock("../lab/submissions", async (orig) => ({
  ...(await orig<typeof import("../lab/submissions")>()),
  watchSubmission: (_id: number, onUpdate: (s: Submission) => void) => {
    watcher.update = onUpdate;
    return () => undefined;
  },
}));

// CodeMirror o'rniga oddiy textarea (muharrirning o'zi `codemirror.test.tsx` da).
vi.mock("../lab/CodeEditor", () => ({
  default: (props: {
    value: string;
    label: string;
    readOnly?: boolean;
    onChange: (v: string) => void;
  }) => (
    <textarea
      aria-label={props.label}
      defaultValue={props.value}
      readOnly={props.readOnly}
      onChange={(e) => props.onChange(e.target.value)}
    />
  ),
}));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.localStorage.clear();
  watcher.update = null;
});

const TASK = "/api/labs/M01/independent";
const SUBS = "/api/labs/M01/independent/submissions";

const task = (over: Partial<Independent> = {}): Independent => ({
  code: "A01",
  title: "Regressiya",
  statement: "Modelni **o'qiting**.",
  due_at: "2026-12-25T13:00:00Z",
  policy: "on_time",
  late_penalty_percent: 20,
  steps: [
    { key: "fit", title: "O'qitish", points: 60, visible_test: "assert model" },
    { key: "score", title: "Baholash", points: 40, visible_test: null },
  ],
  ...over,
});

const sub = (over: Partial<Submission>): Submission => ({
  id: 9,
  kind: "independent",
  status: "queued",
  position: 1,
  policy: "on_time",
  score: null,
  final_score: null,
  created_at: "2026-12-21T05:00:00Z",
  finished_at: null,
  understanding: "none",
  ...over,
});

describe("IndependentPage (ACC-10, AGR-07, #593)", () => {
  it("shart, muddat (Toshkent vaqti), qadamlar va ko'rinadigan test ko'rsatiladi", async () => {
    mockApi({
      [`GET ${TASK}`]: () => ({ status: 200, body: task() }),
      [`GET ${SUBS}`]: () => ({ status: 200, body: { best_final_score: null, submissions: [] } }),
    });
    render(<IndependentPage code="M01" />);
    expect(
      await screen.findByRole("heading", { name: "Mustaqil topshiriq: A01. Regressiya" }),
    ).toBeInTheDocument();
    expect(screen.getByText("o'qiting")).toBeInTheDocument();
    expect(screen.getByText("Muddat: 25.12.2026 18:00")).toBeInTheDocument();
    expect(screen.getByText("O'qitish — 60 ball")).toBeInTheDocument();
    expect(screen.getByText("assert model")).toBeInTheDocument();
    expect(screen.getAllByText(messages["independent.visibleTest"])).toHaveLength(1);
    expect(screen.getByRole("button", { name: messages["lab.submit.button"] })).toBeEnabled();
  });

  it("topshirish: kod mustaqil endpoint'ga (202 → navbat → natija), qoralama saqlanadi", async () => {
    let listed: Submission[] = [];
    const calls = mockApi({
      [`GET ${TASK}`]: () => ({ status: 200, body: task() }),
      [`GET ${SUBS}`]: () => ({
        status: 200,
        body: { best_final_score: listed.length ? "80.00" : null, submissions: listed },
      }),
      [`POST ${SUBS}`]: () => ({ status: 202, body: sub({ position: 2 }) }),
    });
    const user = userEvent.setup();
    render(<IndependentPage code="M01" />);
    const editor = await screen.findByRole("textbox", { name: messages["independent.code"] });
    await user.type(editor, "x = 1");
    expect(window.localStorage.getItem(draftKey("M01"))).toBe("x = 1");
    await user.click(screen.getByRole("button", { name: messages["lab.submit.button"] }));
    expect(calls.find((c) => c.method === "POST")).toMatchObject({
      path: SUBS,
      body: { code: "x = 1" },
    });
    expect(await screen.findByText(/Navbatda: 2-o'rin/)).toBeInTheDocument();
    const done = sub({ status: "done", position: 0, score: 80, final_score: "80.00" });
    listed = [done];
    await act(async () => watcher.update?.(done));
    expect(await screen.findByText("Ball: 80.00 / 100")).toBeInTheDocument();
    expect(await screen.findByText("Eng yuqori rasmiy ball: 80.00")).toBeInTheDocument();
  });

  it("qoralama qayta ochilganda tiklanadi", async () => {
    window.localStorage.setItem(draftKey("M01"), "y = 2");
    mockApi({
      [`GET ${TASK}`]: () => ({ status: 200, body: task() }),
      [`GET ${SUBS}`]: () => ({ status: 200, body: { best_final_score: null, submissions: [] } }),
    });
    render(<IndependentPage code="M01" />);
    expect(
      await screen.findByRole("textbox", { name: messages["independent.code"] }),
    ).toHaveValue("y = 2");
  });

  it("muddat o'tgan: xabar, topshirish o'chiq, tarix ko'rinadi", async () => {
    mockApi({
      [`GET ${TASK}`]: () => ({ status: 200, body: task({ policy: "closed" }) }),
      [`GET ${SUBS}`]: () => ({
        status: 200,
        body: {
          best_final_score: "50.00",
          submissions: [sub({ status: "done", final_score: "50.00", score: 50 })],
        },
      }),
    });
    render(<IndependentPage code="M01" />);
    expect(await screen.findByText(messages["independent.closed"], { exact: false })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: messages["lab.submit.button"] })).toBeDisabled();
    expect(await screen.findByText("Eng yuqori rasmiy ball: 50.00")).toBeInTheDocument();
  });

  it("server topshirishda independent_closed qaytarsa — sahifa yopiq holatga o'tadi", async () => {
    mockApi({
      [`GET ${TASK}`]: () => ({ status: 200, body: task({ due_at: null }) }),
      [`GET ${SUBS}`]: () => ({ status: 200, body: { best_final_score: null, submissions: [] } }),
      [`POST ${SUBS}`]: () => ({
        status: 403,
        body: { code: "independent_closed", detail: "Mustaqil topshiriq muddati tugagan." },
      }),
    });
    const user = userEvent.setup();
    render(<IndependentPage code="M01" />);
    expect(await screen.findByText(messages["independent.noDue"])).toBeInTheDocument();
    await user.type(screen.getByRole("textbox", { name: messages["independent.code"] }), "z");
    await user.click(screen.getByRole("button", { name: messages["lab.submit.button"] }));
    expect(await screen.findAllByText(messages["independent.closed"], { exact: false })).toHaveLength(2);
    expect(screen.getByRole("button", { name: messages["lab.submit.button"] })).toBeDisabled();
  });

  it("kechikkan va mashq rejimlari belgisi", async () => {
    mockApi({
      [`GET ${TASK}`]: () => ({ status: 200, body: task({ policy: "late" }) }),
      [`GET ${SUBS}`]: () => ({ status: 200, body: { best_final_score: null, submissions: [] } }),
    });
    render(<IndependentPage code="M01" />);
    expect(await screen.findByText("Kechikish: ball 20% ga kamayadi")).toBeInTheDocument();
    cleanup();
    vi.unstubAllGlobals();
    mockApi({
      [`GET ${TASK}`]: () => ({ status: 200, body: task({ policy: "practice" }) }),
      [`GET ${SUBS}`]: () => ({ status: 200, body: { best_final_score: null, submissions: [] } }),
    });
    render(<IndependentPage code="M01" />);
    expect(await screen.findByText(messages["independent.practice"])).toBeInTheDocument();
  });

  it("mavzuda mustaqil topshiriq yo'q (404)", async () => {
    mockApi({
      [`GET ${TASK}`]: () => ({ status: 404, body: { code: "no_independent_task" } }),
    });
    render(<IndependentPage code="M01" />);
    expect(await screen.findByText(messages["independent.none"])).toBeInTheDocument();
    expect(screen.getByRole("link", { name: messages["independent.backTopic"] })).toHaveAttribute(
      "href",
      "/topics/M01",
    );
  });

  it("403 (mavzu yopiq) — server xabari va qayta urinish", async () => {
    let calls = 0;
    mockApi({
      [`GET ${TASK}`]: () => {
        calls += 1;
        return calls === 1
          ? { status: 403, body: { detail: "Oldingi mavzuni yakunlang." } }
          : { status: 200, body: task() };
      },
      [`GET ${SUBS}`]: () => ({ status: 200, body: { best_final_score: null, submissions: [] } }),
    });
    const user = userEvent.setup();
    render(<IndependentPage code="M01" />);
    expect(await screen.findByText("Oldingi mavzuni yakunlang.")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: messages["common.retry"] }));
    expect(
      await screen.findByRole("heading", { name: "Mustaqil topshiriq: A01. Regressiya" }),
    ).toBeInTheDocument();
  });

  it("tarmoq xatosi", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => Promise.reject(new TypeError("offline"))));
    render(<IndependentPage code="M01" />);
    expect(await screen.findByText(messages["common.networkError"])).toBeInTheDocument();
  });
});

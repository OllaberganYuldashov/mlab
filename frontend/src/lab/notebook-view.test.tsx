import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import messages from "../i18n/uz.json";
import NotebookView from "./NotebookView";
import type { Notebook as NotebookState } from "./notebook";
import type { RunEvent, RunResult } from "./runtime";

const fake = vi.hoisted(() => ({
  run: null as
    | null
    | ((code: string, emit: (e: RunEvent) => void) => Promise<RunResult>),
  restarted: 0,
}));

vi.mock("./runtime", () => ({
  getRuntime: () => ({
    status: "ready",
    onStatus: () => () => undefined,
    run: (code: string, emit: (e: RunEvent) => void) => fake.run?.(code, emit),
    restart: () => {
      fake.restarted += 1;
    },
  }),
}));

// CodeMirror o'rniga textarea (haqiqiy muharrir — Playwright'da).
vi.mock("./CodeEditor", () => ({
  default: ({
    value,
    label,
    onChange,
    onRun,
  }: {
    value: string;
    label: string;
    onChange: (v: string) => void;
    onRun: (action?: "stay" | "next" | "insert") => void;
  }) => (
    <textarea
      aria-label={label}
      defaultValue={value}
      onChange={(e) => onChange(e.target.value)}
      onKeyDown={(e) => {
        if (e.key === "Enter" && e.shiftKey) {
          e.preventDefault();
          onRun("next");
        } else if (e.key === "Enter" && e.altKey) {
          e.preventDefault();
          onRun("insert");
        } else if (e.key === "Enter" && e.ctrlKey) {
          e.preventDefault();
          onRun("stay");
        }
      }}
    />
  ),
}));

afterEach(cleanup);

const INITIAL: NotebookState = {
  format: 1,
  cells: [{ id: "c1", type: "code", source: "print(1)" }],
};

describe("Notebook (LAB-01)", () => {
  it("▶ va Shift+Enter: chiqish, grafik, natija, tartib raqami", async () => {
    fake.run = async (code, emit) => {
      emit({ kind: "stdout", text: `ishladi: ${code}` });
      emit({ kind: "figure", png: "AAA" });
      return { ok: true, result: "7", error: null };
    };
    const runs: NotebookState[] = [];
    const user = userEvent.setup();
    render(<NotebookView initial={INITIAL} onRun={(nb) => runs.push(nb)} />);
    await user.click(
      screen.getByRole("button", { name: "1-katakni ishga tushirish" }),
    );
    expect(await screen.findByText("ishladi: print(1)")).toBeInTheDocument();
    expect(screen.getByRole("img", { name: "Grafik 1" })).toBeInTheDocument();
    expect(screen.getByText("[1]")).toBeInTheDocument();
    expect(runs).toHaveLength(1);

    const editor = screen.getByRole("textbox", { name: "Kod katagi 1" });
    fireEvent.change(editor, { target: { value: "2 + 2" } });
    fireEvent.keyDown(editor, { key: "Enter", shiftKey: true });
    expect(await screen.findByText("ishladi: 2 + 2")).toBeInTheDocument();
    expect(screen.getByText("[2]")).toBeInTheDocument();
  });

  it("katak qo'shish, ko'chirish, o'chirish va onChange", async () => {
    const changes: NotebookState[] = [];
    const user = userEvent.setup();
    render(<NotebookView initial={INITIAL} onChange={(nb) => changes.push(nb)} />);
    await user.click(
      screen.getByRole("button", { name: messages["lab.cell.addCode"] }),
    );
    expect(screen.getAllByRole("region")).toHaveLength(2);
    await user.click(
      screen.getByRole("button", { name: "2-katakni yuqoriga" }),
    );
    expect(changes.at(-1)?.cells[1]?.id).toBe("c1");
    await user.click(
      screen.getByRole("button", { name: "1-katakni o'chirish" }),
    );
    expect(changes.at(-1)?.cells.map((c) => c.id)).toEqual(["c1"]);
    expect(
      screen.getByRole("button", { name: "1-katakni o'chirish" }),
    ).toBeDisabled();
  });

  it("matn katagi: yozish → Shift+Enter → ko'rinish → tahrirlash", async () => {
    const user = userEvent.setup();
    render(<NotebookView initial={INITIAL} />);
    await user.click(
      screen.getByRole("button", { name: messages["lab.cell.addMarkdown"] }),
    );
    const md = screen.getByRole("textbox", { name: "Matn katagi 2" });
    fireEvent.change(md, { target: { value: "**Xulosa**" } });
    fireEvent.keyDown(md, { key: "Enter", shiftKey: true });
    const region = screen.getByRole("region", { name: "Matn katagi 2" });
    expect(within(region).getByText("Xulosa").tagName).toBe("STRONG");
    await user.click(
      within(region).getByRole("button", { name: messages["lab.cell.edit"] }),
    );
    expect(within(region).getByRole("textbox")).toBeInTheDocument();
  });

  it("#565: xatosiz katak onOk, xato onError, to'xtatish hech birini chaqirmaydi", async () => {
    const calls: string[] = [];
    const user = userEvent.setup();
    render(
      <NotebookView
        initial={INITIAL}
        onOk={() => calls.push("ok")}
        onError={(e) => calls.push(`error:${e}`)}
      />,
    );
    const run = () => user.click(screen.getByRole("button", { name: "1-katakni ishga tushirish" }));
    fake.run = async () => ({ ok: true, result: null, error: null });
    await run();
    await waitFor(() => expect(calls).toEqual(["ok"]));
    fake.run = async () => ({ ok: false, result: null, error: "NameError: x" });
    await run();
    await waitFor(() => expect(calls).toEqual(["ok", "error:NameError: x"]));
    fake.run = async () => ({ ok: false, result: null, error: null, interrupted: true });
    await run();
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["lab.interrupted"]);
    expect(calls).toHaveLength(2);
  });

  it("xato va to'xtatish", async () => {
    let finish: (r: RunResult) => void = () => undefined;
    fake.run = () => new Promise((resolve) => (finish = resolve));
    const user = userEvent.setup();
    render(<NotebookView initial={INITIAL} />);
    await user.click(
      screen.getByRole("button", { name: "1-katakni ishga tushirish" }),
    );
    expect(screen.getByText("[*]")).toBeInTheDocument();
    await user.click(
      screen.getByRole("button", { name: messages["lab.stop"] }),
    );
    expect(fake.restarted).toBe(1);
    finish({ ok: false, result: null, error: null, interrupted: true });
    expect(await screen.findByRole("alert")).toHaveTextContent(
      messages["lab.interrupted"],
    );
    fake.run = async () => ({ ok: false, result: null, error: "NameError: x" });
    await user.click(
      screen.getByRole("button", { name: "1-katakni ishga tushirish" }),
    );
    expect(await screen.findByText("NameError: x")).toBeInTheDocument();
  });

  it("UI-09 (#350): nusxa olish, Markdown double-click, Hammasini ishga tushirish, qayta ishga tushirish, uzun chiqish yig'iladi", async () => {
    fake.restarted = 0;
    const executed: string[] = [];
    const manyLines = Array.from({ length: 20 }, (_, i) => `qator-${i + 1}`).join("\n");
    fake.run = async (code, emit) => {
      executed.push(code);
      emit({ kind: "stdout", text: manyLines });
      return { ok: true, result: null, error: null };
    };
    const user = userEvent.setup();
    render(
      <NotebookView
        initial={{
          format: 1,
          cells: [
            { id: "c1", type: "code", source: "x = 1" },
            { id: "m1", type: "markdown", source: "**Eslatma**" },
          ],
        }}
        saveIndicator={<span>Saqlandi</span>}
      />,
    );

    // Yuqori panelda saqlanish holati ko'rinadi
    expect(screen.getByText("Saqlandi")).toBeInTheDocument();

    // Markdown katak ikki marta bosilganda tahrirga o'tadi
    fireEvent.doubleClick(screen.getByText("Eslatma"));
    expect(screen.getByRole("textbox", { name: "Matn katagi 2" })).toBeInTheDocument();

    // Katakdan nusxa olish
    await user.click(screen.getByRole("button", { name: "1-katakdan nusxa olish" }));
    expect(screen.getAllByRole("region")).toHaveLength(3);

    // Hammasini ishga tushirish: ikkala kod katagini bajaradi, uzun chiqish yig'iladi
    await user.click(screen.getByRole("button", { name: messages["lab.runAll"] }));
    expect(await screen.findAllByTestId("cell-duration")).toHaveLength(2);
    expect(executed).toEqual(["x = 1", "x = 1"]);
    const expandBtn = screen.getAllByRole("button", { name: "To'liq ko'rish (20 qator)" })[0];
    expect(expandBtn).toBeDefined();
    if (expandBtn) await user.click(expandBtn);
    expect(screen.getByText(/qator-20/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: messages["lab.output.collapse"] }));

    // Alt+Enter yangi katak qo'shadi
    const editor = screen.getByRole("textbox", { name: "Kod katagi 1" });
    fireEvent.keyDown(editor, { key: "Enter", altKey: true });
    await waitFor(() => expect(screen.getAllByRole("region")).toHaveLength(4));

    // Muhitni qayta ishga tushirish chiqishlarni tozalaydi
    await user.click(screen.getByRole("button", { name: messages["lab.restart"] }));
    expect(fake.restarted).toBe(1);
    expect(screen.queryByTestId("cell-output")).toBeNull();
  });

  it("#419: Hammasini ishga tushirish Stop bosilganda to'xtaydi, Shift+Enter fokusni keyingi katakka o'tkazadi", async () => {
    fake.restarted = 0;
    const executed: string[] = [];
    let releaseFirst: (r: RunResult) => void = () => undefined;
    fake.run = (code) => {
      executed.push(code);
      if (code === "cell_1") {
        return new Promise<RunResult>((resolve) => {
          releaseFirst = resolve;
        });
      }
      return Promise.resolve({ ok: true, result: code, error: null });
    };
    const user = userEvent.setup();
    render(
      <NotebookView
        initial={{
          format: 1,
          cells: [
            { id: "c1", type: "code", source: "cell_1" },
            { id: "c2", type: "code", source: "cell_2" },
          ],
        }}
      />,
    );

    // 1. Hammasini ishga tushirish -> Stop -> 2-katak bajarilmaydi!
    await user.click(screen.getByRole("button", { name: messages["lab.runAll"] }));
    expect(executed).toEqual(["cell_1"]);
    await user.click(screen.getByRole("button", { name: messages["lab.stop"] }));
    releaseFirst({ ok: false, result: null, error: null, interrupted: true });
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["lab.interrupted"]);
    expect(executed).toEqual(["cell_1"]);

    // 2. Shift+Enter 1-katakni ishga tushirib, fokusni 2-katakka o'tkazadi
    fake.run = async (code) => ({ ok: true, result: code, error: null });
    const firstEditor = screen.getByRole("textbox", { name: "Kod katagi 1" });
    const secondEditor = screen.getByRole("textbox", { name: "Kod katagi 2" });
    firstEditor.focus();
    fireEvent.keyDown(firstEditor, { key: "Enter", shiftKey: true });
    await waitFor(() => expect(secondEditor).toHaveFocus());

    // 3. Worker xatosi foydalanuvchiga ko'rinadi va Muhitni qayta ishga tushirish tiklaydi
    fake.run = async () => ({
      ok: false,
      result: null,
      error: "Python muhiti to'xtadi. Muhitni qayta ishga tushiring.",
    });
    await user.click(screen.getByRole("button", { name: "1-katakni ishga tushirish" }));
    expect(
      await screen.findByText("Python muhiti to'xtadi. Muhitni qayta ishga tushiring."),
    ).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: messages["lab.restart"] }));
    expect(screen.queryByTestId("cell-output")).toBeNull();
  });

  it("NFR-13 / LAB-01 (#586): Alt+Enter va oxirgi katakda Shift+Enter yangi katak qo'shib fokusni unga o'tkazadi", async () => {
    fake.run = async (code) => ({ ok: true, result: code, error: null });
    render(
      <NotebookView
        initial={{
          format: 1,
          cells: [
            { id: "c1", type: "code", source: "a = 1" },
            { id: "c2", type: "code", source: "b = 2" },
          ],
        }}
      />,
    );

    // 1. Alt+Enter 1-katakdan keyin yangi katak (2-o'ringa) qo'shadi va fokusni unga o'tkazadi
    const first = screen.getByRole("textbox", { name: "Kod katagi 1" });
    first.focus();
    fireEvent.keyDown(first, { key: "Enter", altKey: true });
    await waitFor(() => {
      const inserted = screen.getByRole("textbox", { name: "Kod katagi 2" });
      expect(inserted).toHaveValue("");
      expect(inserted).toHaveFocus();
    });
    expect(screen.getAllByRole("region")).toHaveLength(3);

    // 2. Oxirgi katakda (3-katak) Shift+Enter yangi 4-katak qo'shadi va fokusni unga o'tkazadi
    const last = screen.getByRole("textbox", { name: "Kod katagi 3" });
    last.focus();
    fireEvent.keyDown(last, { key: "Enter", shiftKey: true });
    await waitFor(() => {
      const appended = screen.getByRole("textbox", { name: "Kod katagi 4" });
      expect(appended).toHaveValue("");
      expect(appended).toHaveFocus();
    });
    expect(screen.getAllByRole("region")).toHaveLength(4);
  });

  it("NFR-13 / LAB-01 (#586): oxirgi matn katagida Alt+Enter va Shift+Enter yangi kod katagiga fokus beradi", async () => {
    const user = userEvent.setup();
    render(<NotebookView initial={INITIAL} />);
    await user.click(
      screen.getByRole("button", { name: messages["lab.cell.addMarkdown"] }),
    );

    const md = screen.getByRole("textbox", { name: "Matn katagi 2" });
    fireEvent.change(md, { target: { value: "# Sarlavha" } });
    fireEvent.keyDown(md, { key: "Enter", shiftKey: true });
    await waitFor(() => {
      expect(screen.getByRole("textbox", { name: "Kod katagi 3" })).toHaveFocus();
    });

    // Matn katagini qayta tahrirga ochib Alt+Enter — darhol keyingi yangi katakka fokus o'tadi
    const mdRegion = screen.getByRole("region", { name: "Matn katagi 2" });
    await user.click(
      within(mdRegion).getByRole("button", { name: messages["lab.cell.edit"] }),
    );
    const mdAgain = within(mdRegion).getByRole("textbox");
    fireEvent.keyDown(mdAgain, { key: "Enter", altKey: true });
    await waitFor(() => {
      expect(screen.getByRole("textbox", { name: "Kod katagi 3" })).toHaveFocus();
    });
    expect(screen.getAllByRole("region")).toHaveLength(4);
  });

  it("D-10 & D-19 (#580): tozalangan Pyodide traceback + To'liq tafsilot va kernel holati", async () => {
    let finish: (r: RunResult) => void = () => undefined;
    fake.run = () => new Promise((resolve) => (finish = resolve));
    const user = userEvent.setup();
    render(<NotebookView initial={INITIAL} />);

    // Boshlang'ich holat: Python tayyor
    const kernel = screen.getByTestId("kernel-status");
    expect(kernel).toHaveAttribute("data-kernel-state", "ready");
    expect(kernel).toHaveTextContent(messages["lab.kernel.ready"]);

    await user.click(screen.getByRole("button", { name: "1-katakni ishga tushirish" }));
    expect(kernel).toHaveAttribute("data-kernel-state", "busy");
    expect(kernel).toHaveTextContent(messages["lab.kernel.busy"]);

    const pyodideError = [
      "Traceback (most recent call last):",
      '  File "/lib/python312.zip/_pyodide/_base.py", line 574, in eval_code_async',
      "    await CodeRunner(",
      '  File "<exec>", line 2, in <module>',
      "    print(nomalum)",
      "NameError: name 'nomalum' is not defined",
    ].join("\n");

    finish({ ok: false, result: null, error: pyodideError });

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("NameError: name 'nomalum' is not defined");
    expect(alert).toHaveTextContent('File "<exec>", line 2, in <module>');
    expect(kernel).toHaveAttribute("data-kernel-state", "ready");

    // Ichki Pyodide qatorlari To'liq tafsilot ichida yashirilgan
    const details = alert.querySelector("details");
    expect(details).not.toBeNull();
    expect(details).not.toHaveAttribute("open");
    const summary = within(alert).getByText(messages["lab.traceback.details"]);
    await user.click(summary);
    expect(details).toHaveAttribute("open");
    expect(details).toHaveTextContent("_pyodide/_base.py");
  });
});

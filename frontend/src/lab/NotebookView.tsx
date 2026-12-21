import { type ReactNode, useCallback, useEffect, useRef, useState } from "react";
import { t } from "../i18n";
import { Markdown } from "../Markdown.view";
import CodeEditor, { type RunAction } from "./CodeEditor";
import {
  type Cell,
  type CellType,
  MAX_CELLS,
  type Notebook as NotebookState,
  addCell,
  duplicateCell,
  moveCell,
  removeCell,
  setSource,
} from "./notebook";
import { type RunEvent, getRuntime } from "./runtime";

interface CellOutput {
  count: number | null; // bajarilish tartibi; null — navbatda/bajarilmoqda
  durationMs: number | null;
  events: RunEvent[];
  result: string | null;
  error: string | null;
}

/** Chiqish 1 MB dan oshsa qisqartiriladi (ADR-0006: xotira byudjeti). */
const MAX_OUTPUT_CHARS = 1_000_000;
const COLLAPSE_LINES = 12;

function nowMs(): number {
  return performance.now();
}

function formatDuration(ms: number): string {
  if (ms < 1000) return `${Math.max(1, Math.round(ms))}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}

function OutputView({ output }: { output: CellOutput }) {
  const [expanded, setExpanded] = useState(false);

  let stdout = output.events
    .filter((e): e is { kind: "stdout"; text: string } => e.kind === "stdout")
    .map((e) => e.text)
    .join("\n");
  let stderr = output.events
    .filter((e): e is { kind: "stderr"; text: string } => e.kind === "stderr")
    .map((e) => e.text)
    .join("\n");
  if (stdout.length > MAX_OUTPUT_CHARS)
    stdout = `${stdout.slice(0, MAX_OUTPUT_CHARS)}\n${t("lab.truncated")}`;
  if (stderr.length > MAX_OUTPUT_CHARS)
    stderr = `${stderr.slice(0, MAX_OUTPUT_CHARS)}\n${t("lab.truncated")}`;

  const lines = stdout ? stdout.split("\n") : [];
  const collapsible = lines.length > COLLAPSE_LINES;
  const shownStdout =
    collapsible && !expanded ? `${lines.slice(0, COLLAPSE_LINES).join("\n")}\n…` : stdout;

  const hasError = Boolean(output.error || stderr);
  return (
    <div
      className={`output${hasError ? " output-has-error" : ""}`}
      aria-live="polite"
      data-testid="cell-output"
    >
      {shownStdout && <pre className="output-stdout">{shownStdout}</pre>}
      {collapsible && (
        <button
          type="button"
          className="btn-secondary btn-sm output-toggle"
          onClick={() => setExpanded((v) => !v)}
        >
          {expanded
            ? t("lab.output.collapse")
            : t("lab.output.expand", { lines: lines.length })}
        </button>
      )}
      {stderr && <pre className="output-stderr">{stderr}</pre>}
      {output.events
        .filter((e): e is { kind: "figure"; png: string } => e.kind === "figure")
        .map((e, i) => (
          <img
            key={i}
            src={`data:image/png;base64,${e.png}`}
            alt={t("lab.figure", { n: i + 1 })}
          />
        ))}
      {output.result !== null && <pre className="result">{output.result}</pre>}
      {output.error && (
        <pre role="alert" className="error output-traceback">
          {output.error}
        </pre>
      )}
    </div>
  );
}

/** Bajarilish tartib raqami (Jupyter/Colab'dagi [n]). */
function nextCount(ref: { current: number }): number {
  ref.current += 1;
  return ref.current;
}

interface Props {
  initial: NotebookState;
  onChange?: (notebook: NotebookState) => void;
  /** Katak ishga tushirilganda (LAB-05: har ishga tushirishda saqlash). */
  onRun?: (notebook: NotebookState) => void;
  /** INT-01: katakka paste — `false` bo'lsa rad etiladi. */
  onPaste?: (cellId: string, size: number) => boolean;
  /** MON-02: ishga tushirish xatosi (matn) — o'qituvchi plitkasi uchun. */
  onError?: (error: string) => void;
  /** MON-02 (#565): katak xatosiz tugadi — plitkadagi eski xato tozalanadi. */
  onOk?: () => void;
  /** UI-09 (#350): yuqori panelda ko'rsatiladigan saqlanish holati. */
  saveIndicator?: ReactNode;
}

/** LAB-01 / UI-09 (#350): Colab uslubidagi notebook — chap ▶/[n]/vaqt, hover panel, Ctrl/Shift/Alt+Enter. */
export default function NotebookView({
  initial,
  onChange,
  onRun,
  onPaste,
  onError,
  onOk,
  saveIndicator,
}: Props) {
  const runtime = getRuntime();
  const [notebook, setNotebook] = useState(initial);
  const [outputs, setOutputs] = useState<Record<string, CellOutput>>({});
  const [editing, setEditing] = useState<Record<string, boolean>>({});
  const [running, setRunning] = useState(0);
  const counter = useRef(0);
  const current = useRef(notebook);
  const cellNodes = useRef(new Map<string, HTMLElement>());
  const pendingFocus = useRef<string | null>(null);

  function focusCell(cellId: string): boolean {
    const host = cellNodes.current.get(cellId);
    if (!host) return false;
    const target = host.querySelector<HTMLElement>(".cm-content, textarea");
    if (!target) return false;
    target.focus();
    return true;
  }

  const update = useCallback(
    (next: NotebookState) => {
      current.current = next;
      setNotebook(next);
      onChange?.(next);
    },
    [onChange],
  );

  useEffect(() => {
    current.current = notebook;
    const targetId = pendingFocus.current;
    if (!targetId) return;
    if (!notebook.cells.some((c) => c.id === targetId)) {
      pendingFocus.current = null;
      return;
    }
    if (focusCell(targetId)) {
      pendingFocus.current = null;
    }
  }, [notebook]);

  function add(index: number, type: CellType, focus = false) {
    const prev = current.current;
    const next = addCell(prev, index, type);
    if (next === prev) return;
    const added = next.cells[index + 1];
    if (added && type === "markdown") setEditing((e) => ({ ...e, [added.id]: true }));
    if (focus && added) pendingFocus.current = added.id;
    update(next);
  }

  async function runCell(id: string, action: RunAction = "stay") {
    const startIdx = current.current.cells.findIndex((c) => c.id === id);
    const cell = current.current.cells[startIdx];
    if (!cell) return null;
    if (cell.type === "markdown") {
      setEditing((e) => ({ ...e, [id]: false }));
      if (action === "insert") add(startIdx, "code", true);
      else if (action === "next") {
        const nextCell = current.current.cells[startIdx + 1];
        if (nextCell) focusCell(nextCell.id);
        else add(startIdx, "code", true);
      }
      return null;
    }
    onRun?.(current.current);
    setRunning((n) => n + 1);
    const startedAt = nowMs();
    const events: RunEvent[] = [];
    setOutputs((o) => ({
      ...o,
      [id]: { count: null, durationMs: null, events: [], result: null, error: null },
    }));
    const result = await runtime.run(cell.source, (event) => {
      events.push(event);
      setOutputs((o) => ({
        ...o,
        [id]: { count: null, durationMs: null, events: [...events], result: null, error: null },
      }));
    });
    const count = nextCount(counter);
    const durationMs = nowMs() - startedAt;
    setOutputs((o) => ({
      ...o,
      [id]: {
        count,
        durationMs,
        events: [...events],
        result: result.result,
        error: result.interrupted ? t("lab.interrupted") : result.error,
      },
    }));
    setRunning((n) => n - 1);
    if (result.error && !result.interrupted) onError?.(result.error);
    else if (!result.error && !result.interrupted) onOk?.();
    const nowIdx = current.current.cells.findIndex((c) => c.id === id);
    if (nowIdx !== -1) {
      if (action === "insert") {
        add(nowIdx, "code", true);
      } else if (action === "next") {
        const nextCell = current.current.cells[nowIdx + 1];
        if (nextCell) focusCell(nextCell.id);
        else add(nowIdx, "code", true);
      }
    }
    return result;
  }

  async function runAll() {
    const ids = current.current.cells.filter((c) => c.type === "code").map((c) => c.id);
    for (const id of ids) {
      const result = await runCell(id, "stay");
      if (result?.interrupted) break;
    }
  }

  function restartKernel() {
    runtime.restart();
    counter.current = 0;
    setOutputs({});
  }

  const renderCell = (cell: Cell, index: number) => {
    const output = outputs[cell.id];
    const isRunningCell = output !== undefined && output.count === null;
    const isMarkdownView =
      cell.type === "markdown" && !editing[cell.id] && cell.source.trim() !== "";
    const label = t(cell.type === "code" ? "lab.cell.code" : "lab.cell.markdown", {
      n: index + 1,
    });
    return (
      <section
        key={cell.id}
        ref={(el) => {
          if (el) cellNodes.current.set(cell.id, el);
          else cellNodes.current.delete(cell.id);
        }}
        className={`cell cell-${cell.type}`}
        aria-label={label}
      >
        <div className="cell-actions">
          {isMarkdownView && (
            <button
              type="button"
              className="btn-secondary btn-sm"
              onClick={() => setEditing((e) => ({ ...e, [cell.id]: true }))}
            >
              {t("lab.cell.edit")}
            </button>
          )}
          <button
            type="button"
            className="btn-secondary btn-sm"
            onClick={() => update(moveCell(current.current, index, -1))}
            disabled={index === 0}
            aria-label={t("lab.cell.up", { n: index + 1 })}
          >
            ↑
          </button>
          <button
            type="button"
            className="btn-secondary btn-sm"
            onClick={() => update(moveCell(current.current, index, 1))}
            disabled={index === notebook.cells.length - 1}
            aria-label={t("lab.cell.down", { n: index + 1 })}
          >
            ↓
          </button>
          <button
            type="button"
            className="btn-secondary btn-sm"
            onClick={() => update(duplicateCell(current.current, index))}
            disabled={notebook.cells.length >= MAX_CELLS}
            aria-label={t("lab.cell.duplicate", { n: index + 1 })}
          >
            ⧉
          </button>
          <button
            type="button"
            className="btn-secondary btn-sm"
            onClick={() => update(removeCell(current.current, index))}
            disabled={notebook.cells.length <= 1}
            aria-label={t("lab.cell.delete", { n: index + 1 })}
          >
            ✕
          </button>
        </div>

        <div className="cell-row">
          <div className="cell-gutter">
            {cell.type === "code" ? (
              <button
                type="button"
                className={`cell-run-btn${isRunningCell ? " is-running" : ""}`}
                onClick={() => void runCell(cell.id)}
                aria-label={t("lab.cell.run", { n: index + 1 })}
              >
                {isRunningCell ? <span className="cell-spinner" aria-hidden="true" /> : "▶"}
              </button>
            ) : (
              <span className="cell-md-mark" aria-hidden="true">
                ¶
              </span>
            )}
            {cell.type === "code" && (
              <span className="cell-count" aria-hidden="true">
                {`[${output ? (output.count ?? "*") : " "}]`}
              </span>
            )}
            {output?.durationMs !== undefined && output.durationMs !== null && (
              <span className="cell-duration" data-testid="cell-duration">
                {formatDuration(output.durationMs)}
              </span>
            )}
          </div>

          <div className="cell-body">
            {isMarkdownView ? (
              <div
                className="markdown-view"
                onDoubleClick={() => setEditing((e) => ({ ...e, [cell.id]: true }))}
              >
                <Markdown text={cell.source} />
              </div>
            ) : (
              <CodeEditor
                value={cell.source}
                language={cell.type === "code" ? "python" : "markdown"}
                label={label}
                onChange={(source) => update(setSource(current.current, cell.id, source))}
                onRun={(action) => void runCell(cell.id, action)}
                onReady={() => {
                  if (pendingFocus.current === cell.id && focusCell(cell.id)) {
                    pendingFocus.current = null;
                  }
                }}
                {...(onPaste ? { onPaste: (size: number) => onPaste(cell.id, size) } : {})}
              />
            )}
            {output && <OutputView output={output} />}
          </div>
        </div>

        <div className="cell-add">
          <button
            type="button"
            className="btn-secondary btn-sm"
            onClick={() => add(index, "code")}
            disabled={notebook.cells.length >= MAX_CELLS}
          >
            {t("lab.cell.addCode")}
          </button>
          <button
            type="button"
            className="btn-secondary btn-sm"
            onClick={() => add(index, "markdown")}
            disabled={notebook.cells.length >= MAX_CELLS}
          >
            {t("lab.cell.addMarkdown")}
          </button>
        </div>
      </section>
    );
  };

  return (
    <div className="notebook">
      <div className="notebook-bar">
        <button
          type="button"
          className="btn-primary btn-sm"
          disabled={running > 0}
          onClick={() => void runAll()}
        >
          {t("lab.runAll")}
        </button>
        <button
          type="button"
          className="btn-secondary btn-sm"
          onClick={restartKernel}
        >
          {t("lab.restart")}
        </button>
        {running > 0 && (
          <button
            type="button"
            className="btn-danger btn-sm"
            onClick={() => runtime.restart()}
          >
            {t("lab.stop")}
          </button>
        )}
        <span className="muted notebook-hint">{t("lab.hint")}</span>
        {saveIndicator && (
          <span className="save-status-inline" aria-live="polite">
            {saveIndicator}
          </span>
        )}
      </div>
      {notebook.cells.map(renderCell)}
    </div>
  );
}

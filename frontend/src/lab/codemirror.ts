/** CodeMirror 6 sozlamasi (ADR-0006, UI-02b #262, UI-05 #248). Faqat laboratoriya sahifasida dinamik `import()` bilan yuklanadi. */
import { HighlightStyle, syntaxHighlighting } from "@codemirror/language";
import { markdown } from "@codemirror/lang-markdown";
import { python } from "@codemirror/lang-python";
import { Compartment, EditorState, Prec } from "@codemirror/state";
import { EditorView, keymap } from "@codemirror/view";
import { tags } from "@lezer/highlight";
import { basicSetup } from "codemirror";
import { isDarkActive, subscribeTheme } from "../theme";
import { pasteSize } from "./paste";

/** Yorug' va qorong'i rejimlarda WCAG 2.1 AA kontrastli sintaksis ranglari (tokens.css orqali). */
const codeHighlight = HighlightStyle.define([
  { tag: [tags.keyword, tags.definitionKeyword, tags.controlKeyword, tags.operatorKeyword], color: "var(--primary)", fontWeight: "600" },
  { tag: [tags.string, tags.special(tags.string)], color: "var(--accent)" },
  { tag: [tags.number, tags.bool, tags.null, tags.atom], color: "var(--ok)" },
  { tag: [tags.comment, tags.meta], color: "var(--muted)", fontStyle: "italic" },
  { tag: [tags.function(tags.variableName), tags.className, tags.typeName], color: "var(--primary)" },
  { tag: [tags.invalid], color: "var(--bad)", textDecoration: "underline" },
  { tag: [tags.heading], color: "var(--primary)", fontWeight: "700" },
  { tag: [tags.strong], fontWeight: "700" },
  { tag: [tags.emphasis], fontStyle: "italic" },
  { tag: [tags.link, tags.url], color: "var(--primary)", textDecoration: "underline" },
]);

export type RunAction = "stay" | "next" | "insert";

export interface EditorOptions {
  parent: HTMLElement;
  value: string;
  language: "python" | "markdown";
  label: string;
  onChange: (value: string) => void;
  onRun: (action?: RunAction) => void;
  /** INT-01: joylashtirilayotgan matn hajmi; `false` — rad etiladi. Berilmasa cheklov yo'q (ma'ruza). */
  onPaste?: (size: number) => boolean;
  /** MON-03: o'qituvchi talaba kodini ko'radi — tahrirlab bo'lmaydi. */
  readOnly?: boolean;
}

function editorTheme(dark: boolean) {
  return EditorView.theme(
    {
      "&": {
        backgroundColor: "var(--code-bg)",
        color: "var(--code-text)",
        fontFamily: "var(--font-mono)",
      },
      ".cm-content": {
        caretColor: "var(--primary)",
      },
      ".cm-gutters": {
        backgroundColor: "var(--surface-subtle)",
        color: "var(--muted)",
        borderRight: "1px solid var(--line)",
      },
      ".cm-activeLine, .cm-activeLineGutter": {
        backgroundColor: "var(--info-bg)",
      },
      "&.cm-focused .cm-cursor": {
        borderLeftColor: "var(--primary)",
      },
      "&.cm-focused .cm-selectionBackground, ::selection": {
        backgroundColor: "var(--info-bg)",
      },
    },
    { dark },
  );
}

/** Paste va sudrab tashlash (drop) bir xil tekshiriladi — ikkalasi ham tashqi matn. */
function guard(
  onPaste: (size: number) => boolean,
  event: ClipboardEvent | DragEvent,
): boolean {
  const data =
    "clipboardData" in event ? event.clipboardData : event.dataTransfer;
  const text = data?.getData("text/plain") ?? "";
  if (onPaste(pasteSize(text))) return false; // CodeMirror o'zi joylashtiradi
  event.preventDefault();
  return true;
}

function pasteGuard(onPaste: ((size: number) => boolean) | undefined) {
  if (!onPaste) return [];
  return [
    EditorView.domEventHandlers({
      paste: (event) => guard(onPaste, event),
      drop: (event) => guard(onPaste, event),
    }),
  ];
}

export interface EditorHandle {
  setLabel(label: string): void;
  destroy(): void;
}

export function createEditor(options: EditorOptions): EditorHandle {
  const themeCompartment = new Compartment();
  const labelCompartment = new Compartment();
  const view = new EditorView({
    parent: options.parent,
    state: EditorState.create({
      doc: options.value,
      extensions: [
        // Ctrl+Enter / Shift+Enter / Alt+Enter — Colab/Jupyter qisqa tugmalari (UI-09).
        Prec.highest(
          keymap.of([
            {
              key: "Mod-Enter",
              run: () => {
                options.onRun("stay");
                return true;
              },
            },
            {
              key: "Ctrl-Enter",
              run: () => {
                options.onRun("stay");
                return true;
              },
            },
            {
              key: "Shift-Enter",
              run: () => {
                options.onRun("next");
                return true;
              },
            },
            {
              key: "Alt-Enter",
              run: () => {
                options.onRun("insert");
                return true;
              },
            },
          ]),
        ),
        basicSetup,
        syntaxHighlighting(codeHighlight),
        themeCompartment.of(editorTheme(isDarkActive())),
        options.language === "python" ? python() : markdown(),
        labelCompartment.of(
          EditorView.contentAttributes.of({ "aria-label": options.label }),
        ),
        ...pasteGuard(options.onPaste),
        ...(options.readOnly
          ? [EditorState.readOnly.of(true), EditorView.editable.of(false)]
          : []),
        EditorView.updateListener.of((update) => {
          if (update.docChanged) options.onChange(update.state.doc.toString());
        }),
      ],
    }),
  });
  const unsubscribe = subscribeTheme((dark) => {
    view.dispatch({ effects: themeCompartment.reconfigure(editorTheme(dark)) });
  });
  return {
    setLabel(nextLabel: string) {
      view.dispatch({
        effects: labelCompartment.reconfigure(
          EditorView.contentAttributes.of({ "aria-label": nextLabel }),
        ),
      });
    },
    destroy() {
      unsubscribe();
      view.destroy();
    },
  };
}

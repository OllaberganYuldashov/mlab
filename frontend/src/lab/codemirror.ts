/** CodeMirror 6 sozlamasi (ADR-0006, UI-02b #262). Faqat laboratoriya sahifasida dinamik `import()` bilan yuklanadi. */
import { markdown } from "@codemirror/lang-markdown";
import { python } from "@codemirror/lang-python";
import { Compartment, EditorState, Prec } from "@codemirror/state";
import { EditorView, keymap } from "@codemirror/view";
import { basicSetup } from "codemirror";
import { isDarkActive, subscribeTheme } from "../theme";
import { pasteSize } from "./paste";

export interface EditorOptions {
  parent: HTMLElement;
  value: string;
  language: "python" | "markdown";
  label: string;
  onChange: (value: string) => void;
  onRun: () => void;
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

export function createEditor(options: EditorOptions): { destroy(): void } {
  const themeCompartment = new Compartment();
  const view = new EditorView({
    parent: options.parent,
    state: EditorState.create({
      doc: options.value,
      extensions: [
        // Shift+Enter — katakni ishga tushirish (Jupyter odati), boshqa tugmalardan oldin.
        Prec.highest(
          keymap.of([
            {
              key: "Shift-Enter",
              run: () => {
                options.onRun();
                return true;
              },
            },
          ]),
        ),
        basicSetup,
        themeCompartment.of(editorTheme(isDarkActive())),
        options.language === "python" ? python() : markdown(),
        EditorView.contentAttributes.of({ "aria-label": options.label }),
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
    destroy() {
      unsubscribe();
      view.destroy();
    },
  };
}

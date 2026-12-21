import { cleanup, fireEvent, render, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { applyTheme } from "../theme";
import CodeEditor from "./CodeEditor";
import { createEditor } from "./codemirror";

beforeEach(() => {
  if (!Range.prototype.getClientRects) {
    Range.prototype.getClientRects = () => ({ length: 0, item: () => null, [Symbol.iterator]: function* () {} }) as unknown as DOMRectList;
  }
  if (!Range.prototype.getBoundingClientRect) {
    Range.prototype.getBoundingClientRect = () => new DOMRect();
  }
});

afterEach(() => {
  cleanup();
  document.documentElement.removeAttribute("data-theme");
});

describe("NFR-14: codemirror.ts va CodeEditor (#446)", () => {
  it("createEditor: python/markdown, onChange, Shift+Enter / Ctrl+Enter / Alt+Enter, tema va destroy", () => {
    const parent = document.createElement("div");
    document.body.append(parent);
    const onChange = vi.fn();
    const onRun = vi.fn();

    const editor = createEditor({
      parent,
      value: "x = 1",
      language: "python",
      label: "Kod katagi 1",
      onChange,
      onRun,
    });

    const content = parent.querySelector<HTMLElement>(".cm-content");
    expect(content).not.toBeNull();
    expect(content?.getAttribute("aria-label")).toBe("Kod katagi 1");
    expect(content?.textContent).toContain("x = 1");

    // Klaviatura qisqa tugmalari: Ctrl+Enter, Shift+Enter, Alt+Enter
    if (content) {
      fireEvent.keyDown(content, { key: "Enter", ctrlKey: true });
      fireEvent.keyDown(content, { key: "Enter", shiftKey: true });
      fireEvent.keyDown(content, { key: "Enter", altKey: true });
    }
    expect(onRun).toHaveBeenNthCalledWith(1, "stay");
    expect(onRun).toHaveBeenNthCalledWith(2, "next");
    expect(onRun).toHaveBeenNthCalledWith(3, "insert");

    // Tema va aria-label dinamik yangilanadi (#586)
    editor.setLabel("Kod katagi 3");
    expect(content?.getAttribute("aria-label")).toBe("Kod katagi 3");
    applyTheme("dark");
    expect(parent.querySelector(".cm-editor")).not.toBeNull();
    applyTheme("light");

    editor.destroy();
    expect(parent.querySelector(".cm-editor")).toBeNull();
    parent.remove();
  });

  it("createEditor: readOnly va paste/drop himoyasi (INT-01)", () => {
    const parent = document.createElement("div");
    document.body.append(parent);
    const onPaste = vi.fn((size: number) => size <= 4);

    const editor = createEditor({
      parent,
      value: "# Sarlavha",
      language: "markdown",
      label: "Matn katagi 1",
      onChange: vi.fn(),
      onRun: vi.fn(),
      onPaste,
      readOnly: true,
    });

    const content = parent.querySelector<HTMLElement>(".cm-content");
    expect(content?.getAttribute("contenteditable")).toBe("false");

    // Ruxsat etilgan paste (<= 4 belgi) — readOnly bo'lmagan muharrirda
    const writableParent = document.createElement("div");
    document.body.append(writableParent);
    const writableOnChange = vi.fn();
    const writableEditor = createEditor({
      parent: writableParent,
      value: "a = 1",
      language: "python",
      label: "Kod katagi 2",
      onChange: writableOnChange,
      onRun: vi.fn(),
      onPaste,
    });
    const writableContent = writableParent.querySelector<HTMLElement>(".cm-content");
    const okPaste = new Event("paste", { bubbles: true, cancelable: true });
    Object.defineProperty(okPaste, "clipboardData", {
      value: { getData: () => "abcd" },
    });
    writableContent?.dispatchEvent(okPaste);
    expect(onPaste).toHaveBeenCalledWith(4);
    expect(writableOnChange).toHaveBeenCalledWith(expect.stringContaining("abcd"));

    // Rad etilgan paste (> 4 belgi)
    const bigPaste = new Event("paste", { bubbles: true, cancelable: true });
    Object.defineProperty(bigPaste, "clipboardData", {
      value: { getData: () => "abcdefgh" },
    });
    writableContent?.dispatchEvent(bigPaste);
    expect(onPaste).toHaveBeenCalledWith(8);
    expect(bigPaste.defaultPrevented).toBe(true);

    // Rad etilgan drop
    const bigDrop = new Event("drop", { bubbles: true, cancelable: true });
    Object.defineProperty(bigDrop, "dataTransfer", {
      value: { getData: () => "123456" },
    });
    writableContent?.dispatchEvent(bigDrop);
    expect(onPaste).toHaveBeenCalledWith(6);
    expect(bigDrop.defaultPrevented).toBe(true);

    writableEditor.destroy();
    writableParent.remove();
    editor.destroy();
    parent.remove();
  });

  it("CodeEditor komponenti dinamik yuklanadi, keymap, onPaste va unmount ni boshqaradi", async () => {
    const onChange = vi.fn();
    const onRun = vi.fn();
    const onPaste = vi.fn(() => false);
    const onReady = vi.fn();

    const { container, rerender, unmount } = render(
      <CodeEditor
        value="print(1)"
        language="python"
        label="Muharrir 1"
        onChange={onChange}
        onRun={onRun}
        onPaste={onPaste}
        onReady={onReady}
      />,
    );

    const content = await waitFor(() => {
      const el = container.querySelector<HTMLElement>(".cm-content");
      expect(el).not.toBeNull();
      return el as HTMLElement;
    });
    expect(onReady).toHaveBeenCalledTimes(1);

    expect(content.getAttribute("aria-label")).toBe("Muharrir 1");
    rerender(
      <CodeEditor
        value="print(1)"
        language="python"
        label="Muharrir 2"
        onChange={onChange}
        onRun={onRun}
        onPaste={onPaste}
        onReady={onReady}
      />,
    );
    expect(content.getAttribute("aria-label")).toBe("Muharrir 2");
    fireEvent.keyDown(content, { key: "Enter", shiftKey: true });
    expect(onRun).toHaveBeenCalledWith("next");

    const pasteEvt = new Event("paste", { bubbles: true, cancelable: true });
    Object.defineProperty(pasteEvt, "clipboardData", {
      value: { getData: () => "hello" },
    });
    content.dispatchEvent(pasteEvt);
    expect(onPaste).toHaveBeenCalledWith(5);
    expect(pasteEvt.defaultPrevented).toBe(true);

    unmount();
    expect(container.querySelector(".cm-editor")).toBeNull();
  });

  it("CodeEditor readOnly va darhol unmount holatida xatosiz ishlaydi", () => {
    const { unmount } = render(
      <CodeEditor
        value="a = 2"
        language="python"
        label="Faqat o'qish"
        onChange={vi.fn()}
        onRun={vi.fn()}
        readOnly
      />,
    );
    unmount();
  });
});

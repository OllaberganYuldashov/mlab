import { describe, expect, it } from "vitest";
import { formatTraceback } from "./traceback";

describe("formatTraceback (D-10, #580)", () => {
  it("bo'sh matn uchun bo'sh natija qaytaradi", () => {
    expect(formatTraceback("")).toEqual({
      summary: "",
      frames: "",
      raw: "",
      cleaned: false,
    });
    expect(formatTraceback("   \n  ")).toEqual({
      summary: "",
      frames: "",
      raw: "   \n  ",
      cleaned: false,
    });
  });

  it("Pyodide ichki qatorlarini <exec> dan oldin olib tashlaydi va talaba qatorini saqlaydi", () => {
    const raw = [
      "Traceback (most recent call last):",
      '  File "/lib/python312.zip/_pyodide/_base.py", line 574, in eval_code_async',
      "    await CodeRunner(",
      '  File "/lib/python312.zip/_pyodide/_base.py", line 394, in run_async',
      "    coroutine = eval(self.code, globals, locals)",
      '  File "<exec>", line 2, in <module>',
      "    model = LinearRegression().fit(X_train, y_train)",
      "                                   ^^^^^^^",
      "NameError: name 'X_train' is not defined",
    ].join("\n");

    const res = formatTraceback(raw);
    expect(res.cleaned).toBe(true);
    expect(res.summary).toBe("NameError: name 'X_train' is not defined");
    expect(res.frames).toContain('File "<exec>", line 2, in <module>');
    expect(res.frames).toContain("LinearRegression().fit(X_train, y_train)");
    expect(res.frames).not.toContain("_pyodide/_base.py");
    expect(res.frames).not.toContain("eval_code_async");
    expect(res.raw).toBe(raw);
  });

  it("PythonError: prefiksli Pyodide xatosini ham tozalaydi", () => {
    const raw = [
      "PythonError: Traceback (most recent call last):",
      '  File "/lib/python312.zip/_pyodide/_base.py", line 500, in eval_code',
      "    CodeRunner(source)",
      '  File "<exec>", line 4, in <module>',
      "    1 / 0",
      "ZeroDivisionError: division by zero",
    ].join("\n");

    const res = formatTraceback(raw);
    expect(res.cleaned).toBe(true);
    expect(res.summary).toBe("ZeroDivisionError: division by zero");
    expect(res.frames).toContain('File "<exec>", line 4, in <module>');
    expect(res.frames).toContain("1 / 0");
    expect(res.frames).not.toContain("_pyodide");
    expect(res.raw).toBe(raw);
  });

  it("<exec> dan keyingi kutubxona qatorlari va ko'p qatorli xabarlarni saqlaydi", () => {
    const raw = [
      "Traceback (most recent call last):",
      '  File "/lib/python312.zip/_pyodide/_base.py", line 574, in eval_code_async',
      "    await CodeRunner(",
      '  File "<exec>", line 3, in <module>',
      "    df = pd.read_csv('yoq.csv')",
      '  File "/lib/python3.12/site-packages/pandas/io/parsers/readers.py", line 1026, in read_csv',
      "    return _read(filepath_or_buffer, kwds)",
      "FileNotFoundError: [Errno 44] No such file or directory: 'yoq.csv'",
    ].join("\n");

    const res = formatTraceback(raw);
    expect(res.cleaned).toBe(true);
    expect(res.summary).toBe(
      "FileNotFoundError: [Errno 44] No such file or directory: 'yoq.csv'",
    );
    expect(res.frames).toContain('File "<exec>", line 3, in <module>');
    expect(res.frames).toContain("pandas/io/parsers/readers.py");
    expect(res.frames).not.toContain("_pyodide/_base.py");
  });

  it("ichki qatorsiz oddiy Python traceback'da cleaned=false, summary va frames ajratiladi", () => {
    const raw = [
      "Traceback (most recent call last):",
      '  File "<exec>", line 1, in <module>',
      "    x = [1, 2][5]",
      "IndexError: list index out of range",
    ].join("\n");

    const res = formatTraceback(raw);
    expect(res.cleaned).toBe(false);
    expect(res.summary).toBe("IndexError: list index out of range");
    expect(res.frames).toContain('File "<exec>", line 1, in <module>');
    expect(res.frames).toContain("x = [1, 2][5]");
  });

  it("SyntaxError (File \"<exec>\" bilan, Traceback sarlavhasisiz ham) to'g'ri ajratiladi", () => {
    const raw = [
      '  File "<exec>", line 1',
      "    def f(:",
      "          ^",
      "SyntaxError: invalid syntax",
    ].join("\n");

    const res = formatTraceback(raw);
    expect(res.cleaned).toBe(false);
    expect(res.summary).toBe("SyntaxError: invalid syntax");
    expect(res.frames).toContain('File "<exec>", line 1');
    expect(res.frames).toContain("def f(:");
  });

  it("traceback bo'lmagan oddiy stderr yoki xato satrini o'zgartirmasdan qaytaradi", () => {
    const plain = "DeprecationWarning: eski funksiya\nKeyingi qator";
    expect(formatTraceback(plain)).toEqual({
      summary: plain,
      frames: "",
      raw: plain,
      cleaned: false,
    });

    const single = "NameError: name 'x' is not defined";
    expect(formatTraceback(single)).toEqual({
      summary: single,
      frames: "",
      raw: single,
      cleaned: false,
    });
  });

  it("faqat ichki qatorlardan iborat traceback'da hamma qatorni saqlaydi", () => {
    const raw = [
      "Traceback (most recent call last):",
      '  File "/lib/python312.zip/_pyodide/_base.py", line 100, in boot',
      "    init()",
      "RuntimeError: failed to init",
    ].join("\n");

    const res = formatTraceback(raw);
    expect(res.cleaned).toBe(false);
    expect(res.summary).toBe("RuntimeError: failed to init");
    expect(res.frames).toContain("_pyodide/_base.py");
  });
});

/**
 * D-10 (#580; LAB-01): Pyodide Python traceback'ini talaba uchun tushunarli ko'rinishga keltirish.
 * `<exec>` (yoki `<console>`/`<string>`) dan oldingi Pyodide ichki bootstrap qatorlarini olib tashlaydi,
 * aniq xato xulosasi + talaba kodi qatorlarini ajratib beradi va asl matnni `raw` da saqlaydi.
 */

export interface FormattedTraceback {
  /** Qisqa aniq xato sarlavhasi (masalan, `NameError: name 'X_train' is not defined`). */
  summary: string;
  /** Talaba kodi (`<exec>`) dan boshlanadigan traceback qatorlari; oddiy matnda — bo'sh satr. */
  frames: string;
  /** Asl o'zgartirilmagan xato/stderr matni. */
  raw: string;
  /** Pyodide ichki qatorlari yoki `PythonError:` prefiksi olib tashlangan bo'lsa `true`. */
  cleaned: boolean;
}

const FRAME_RE = /^\s*File "([^"]+)"/;
const HEADER_RE = /^(?:PythonError:\s*)?Traceback \(most recent call last\):\s*$/;
const EXCEPTION_RE =
  /^[A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception|Warning|Interrupt|Exit|Iteration)(?::.*)?$/;

function isUserFrame(filename: string): boolean {
  return (
    filename === "<exec>" ||
    filename === "<console>" ||
    filename === "<string>" ||
    filename === "<unknown>" ||
    filename === "<talaba>" ||
    /^<(?:cell|katak)/i.test(filename)
  );
}

/**
 * Python xato/stderr matnini tahlil qiladi:
 * - Pyodide ichki qatorlari (`_pyodide/_base.py` va h.k.) `<exec>` dan oldin bo'lsa olib tashlaydi (`cleaned: true`).
 * - Xato xulosasi (`summary`) va qatorlarni (`frames`) ajratadi.
 * - Oddiy traceback'siz stderr'ni o'zgartirmasdan qaytaradi (`cleaned: false`, `frames: ""`).
 */
export function formatTraceback(raw: string): FormattedTraceback {
  if (!raw || !raw.trim()) {
    return { summary: "", frames: "", raw, cleaned: false };
  }

  const normalized = raw.replace(/\r\n/g, "\n");
  const lines = normalized.split("\n");

  const frameIndices: { index: number; file: string }[] = [];
  for (let i = 0; i < lines.length; i++) {
    const match = FRAME_RE.exec(lines[i] ?? "");
    if (match && match[1] !== undefined) {
      frameIndices.push({ index: i, file: match[1] });
    }
  }

  const hasTracebackHeader = lines.some((l) => HEADER_RE.test(l.trim()));
  if (frameIndices.length === 0 && !hasTracebackHeader) {
    return {
      summary: normalized.trim(),
      frames: "",
      raw,
      cleaned: false,
    };
  }

  // Oxirgi istisno (exception) qatorini topish
  let summaryStart = -1;
  const lastFrameIdx = frameIndices.at(-1)?.index ?? -1;
  for (let i = lines.length - 1; i > lastFrameIdx; i--) {
    const trimmed = (lines[i] ?? "").trim();
    if (!trimmed) continue;
    if (EXCEPTION_RE.test(trimmed)) {
      summaryStart = i;
      break;
    }
  }

  if (summaryStart === -1) {
    for (let i = lines.length - 1; i > lastFrameIdx; i--) {
      if ((lines[i] ?? "").trim()) {
        summaryStart = i;
        break;
      }
    }
  }

  const summary =
    summaryStart >= 0
      ? lines.slice(summaryStart).join("\n").trim()
      : normalized.trim();

  const bodyEnd = summaryStart >= 0 ? summaryStart : lines.length;

  // Birinchi talaba kodi frame'ini (`<exec>` va h.k.) topish
  const firstUser = frameIndices.find((f) => isUserFrame(f.file));
  const firstFrame = frameIndices[0];

  if (firstUser) {
    const hadInternalBefore =
      firstFrame !== undefined && firstFrame.index < firstUser.index;
    const hadPythonErrorPrefix = /^PythonError:\s*/.test(lines[0] ?? "");
    const frames = lines.slice(firstUser.index, bodyEnd).join("\n").trimEnd();
    return {
      summary,
      frames,
      raw,
      cleaned: hadInternalBefore || hadPythonErrorPrefix,
    };
  }

  // Talaba frame'i topilmadi — mavjud frame'larni o'zgarishsiz qoldiramiz
  const framesStart = firstFrame ? firstFrame.index : 0;
  const frames = lines.slice(framesStart, bodyEnd).join("\n").trimEnd();
  return {
    summary,
    frames,
    raw,
    cleaned: false,
  };
}

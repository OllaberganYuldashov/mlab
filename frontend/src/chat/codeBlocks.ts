/**
 * COM-09 (#607): chat xabarlaridagi ```python / ```py kod bloklarini ajratish va
 * mavjud CodeMirror/Lezer paketlari (@lezer/python + @lezer/highlight) bilan
 * statik sintaksis ranglash (hech qanday HTML inyeksiyasisiz, faqat React span'lar).
 */
import { highlightTree, tagHighlighter, tags } from "@lezer/highlight";
import { parser as pythonParser } from "@lezer/python";

export type MessageSegment =
  | { kind: "text"; text: string }
  | { kind: "python"; code: string };

export interface HighlightSpan {
  text: string;
  className: string | null;
}

const PYTHON_FENCE_RE =
  /(?:^|\r?\n)[ \t]*```(?:python|py)[ \t]*\r?\n([\s\S]*?)(?:\r?\n)?[ \t]*```[ \t]*(?=\r?\n|$)/gi;

const PYTHON_HIGHLIGHTER = tagHighlighter([
  {
    tag: [
      tags.keyword,
      tags.definitionKeyword,
      tags.controlKeyword,
      tags.operatorKeyword,
      tags.moduleKeyword,
    ],
    class: "py-kw",
  },
  { tag: [tags.string, tags.special(tags.string)], class: "py-str" },
  { tag: [tags.number, tags.bool, tags.null, tags.atom], class: "py-num" },
  { tag: [tags.comment, tags.meta], class: "py-cmt" },
  {
    tag: [
      tags.function(tags.variableName),
      tags.function(tags.definition(tags.variableName)),
      tags.className,
      tags.definition(tags.className),
      tags.typeName,
    ],
    class: "py-fn",
  },
  { tag: [tags.invalid], class: "py-bad" },
]);

function trimBoundaryNewlines(value: string): string {
  return value.replace(/^(?:\r?\n)+|(?:\r?\n)+$/g, "");
}

/** Xabar matnini oddiy matn va ```python / ```py kod bloklariga ajratadi. */
export function parseMessageSegments(text: string): MessageSegment[] {
  if (!text) return [];
  PYTHON_FENCE_RE.lastIndex = 0;
  const segments: MessageSegment[] = [];
  let cursor = 0;
  let match: RegExpExecArray | null;

  while ((match = PYTHON_FENCE_RE.exec(text)) !== null) {
    const before = trimBoundaryNewlines(text.slice(cursor, match.index));
    if (before.trim().length > 0) {
      segments.push({ kind: "text", text: before });
    }
    segments.push({ kind: "python", code: match[1] ?? "" });
    cursor = match.index + match[0].length;
  }

  if (segments.length === 0) {
    return [{ kind: "text", text }];
  }

  const after = trimBoundaryNewlines(text.slice(cursor));
  if (after.trim().length > 0) {
    segments.push({ kind: "text", text: after });
  }
  return segments;
}

/** Python kodini Lezer daraxti bo'yicha yo'qotishsiz rangli bo'laklarga bo'ladi. */
export function highlightPython(code: string): HighlightSpan[] {
  if (!code) return [];
  const tree = pythonParser.parse(code);
  const spans: HighlightSpan[] = [];
  let pos = 0;

  highlightTree(tree, PYTHON_HIGHLIGHTER, (from, to, classes) => {
    if (from > pos) {
      spans.push({ text: code.slice(pos, from), className: null });
    }
    if (to > from) {
      spans.push({ text: code.slice(from, to), className: classes || null });
    }
    if (to > pos) pos = to;
  });

  if (pos < code.length) {
    spans.push({ text: code.slice(pos), className: null });
  }
  return spans;
}

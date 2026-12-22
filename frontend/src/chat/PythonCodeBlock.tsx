/**
 * COM-09 (#607): chat xabaridagi Python kod bloki — statik sintaksis ranglash va
 * talabalar uchun "Laboratoriyaga nusxalash" tugmasi (nazorat rejimida va staff'da yashirin).
 */
import { useMemo, useState } from "react";
import { t } from "../i18n";
import { sendCodeToLab } from "./chatToLab";
import { highlightPython, parseMessageSegments } from "./codeBlocks";

export function PythonCodeBlock({
  code,
  authorRole,
  messageId,
  canCopyToLab,
  onCopyToLab,
}: {
  code: string;
  authorRole: string;
  messageId?: number;
  canCopyToLab: boolean;
  onCopyToLab?: (code: string, authorRole: string, messageId?: number) => void;
}) {
  const [sent, setSent] = useState(false);
  const spans = useMemo(() => highlightPython(code), [code]);
  const showCopy = canCopyToLab && code.trim().length > 0;

  function handleCopy() {
    if (onCopyToLab) {
      onCopyToLab(code, authorRole, messageId);
    } else {
      sendCodeToLab({ code, authorRole, messageId });
    }
    setSent(true);
  }

  return (
    <div className="chat-code-block" aria-label={t("chat.code.label")}>
      <div className="chat-code-head">
        <span className="chat-code-lang">Python</span>
        {showCopy && (
          <div className="chat-code-actions">
            {sent && (
              <span role="status" className="chat-code-status">
                {t("chat.code.sentToLab")}
              </span>
            )}
            <button
              type="button"
              className="btn-secondary btn-sm chat-code-copy-btn"
              onClick={handleCopy}
            >
              {t("chat.code.copyToLab")}
            </button>
          </div>
        )}
      </div>
      <pre className="chat-code-pre">
        <code className="chat-code-source">
          {spans.map((span, idx) =>
            span.className ? (
              <span key={idx} className={span.className}>
                {span.text}
              </span>
            ) : (
              span.text
            ),
          )}
        </code>
      </pre>
    </div>
  );
}

/** Oddiy matnni `<p>` da, Python blokli xabarni esa matn + rangli kod bloklari bilan ko'rsatadi. */
export function ChatMessageBody({
  text,
  authorRole,
  messageId,
  canCopyToLab,
  onCopyToLab,
}: {
  text: string;
  authorRole: string;
  messageId?: number;
  canCopyToLab: boolean;
  onCopyToLab?: (code: string, authorRole: string, messageId?: number) => void;
}) {
  const segments = useMemo(() => parseMessageSegments(text), [text]);
  if (segments.length === 1 && segments[0]?.kind === "text") {
    return <p>{segments[0].text}</p>;
  }
  return (
    <div className="chat-message-body">
      {segments.map((seg, idx) =>
        seg.kind === "text" ? (
          <p key={idx} className="chat-text">
            {seg.text}
          </p>
        ) : (
          <PythonCodeBlock
            key={idx}
            code={seg.code}
            authorRole={authorRole}
            messageId={messageId}
            canCopyToLab={canCopyToLab}
            onCopyToLab={onCopyToLab}
          />
        ),
      )}
    </div>
  );
}

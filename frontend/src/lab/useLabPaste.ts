/** INT-01, ACC-09, COM-09 (#767): paste qoidasi va chatdan "Laboratoriyaga nusxalash" orqali kelgan kod. */
import { useCallback, useEffect, useRef, useState } from "react";
import type { ApiSchema } from "../api";
import {
  type ChatToLabPayload,
  consumePendingChatCode,
  evaluateChatCopy,
  nextChatTransferId,
  subscribeChatToLab,
} from "../chat/chatToLab";
import { t } from "../i18n";
import { newCellId } from "./notebook";
import { pasteAllowed, reportPaste } from "./paste";

type PasteWork = Pick<ApiSchema<"LabWorkOut">, "paste_limit" | "proctored">;

export function useLabPaste({
  code,
  work,
  canSave,
  appendCode,
}: {
  code: string;
  work: PasteWork | null;
  canSave: boolean;
  appendCode: (source: string, id?: string) => void;
}) {
  // INT-01, ACC-09: har paste qayd qilinadi; chegaradan katta yoki nazorat rejimida — rad.
  const [pasteBlocked, setPasteBlocked] = useState<string | null>(null);
  const [chatCopyNotice, setChatCopyNotice] = useState<string | null>(null);
  const handledTransfers = useRef(new Set<string>());
  const onPaste = useCallback(
    (cell: string, size: number) => {
      if (!work) return true;
      reportPaste(code, cell, size);
      const rules = {
        limit: work.paste_limit,
        proctored: work.proctored,
      };
      const allowed = pasteAllowed(size, rules);
      if (!allowed) setChatCopyNotice(null);
      setPasteBlocked(
        allowed
          ? null
          : rules.proctored
            ? t("lab.paste.proctored")
            : t("lab.paste.tooLarge", { limit: rules.limit, size }),
      );
      return allowed;
    },
    [code, work],
  );

  // COM-09, INT-01, ACC-09 (#607): chatdan "Laboratoriyaga nusxalash" orqali kelgan kod.
  const applyChatTransfer = useCallback(
    (payload: ChatToLabPayload) => {
      if (!work || !canSave) return;
      if (handledTransfers.current.has(payload.id)) return;
      handledTransfers.current.add(payload.id);
      const rules = {
        limit: work.paste_limit ?? 200,
        proctored: Boolean(work.proctored),
      };
      const decision = evaluateChatCopy(payload.code, payload.authorRole, rules);
      if (!decision.allowed) {
        reportPaste(code, "chat", decision.size, payload.messageId);
        setChatCopyNotice(null);
        setPasteBlocked(
          decision.reason === "proctored"
            ? t("lab.paste.proctored")
            : t("lab.paste.tooLarge", {
                limit: rules.limit,
                size: decision.size,
              }),
        );
        return;
      }
      const cellId = newCellId();
      reportPaste(code, cellId, decision.size, payload.messageId);
      appendCode(payload.code, cellId);
      setPasteBlocked(null);
      setChatCopyNotice(t("lab.chatCopy.added"));
    },
    [code, work, canSave, appendCode],
  );

  useEffect(() => {
    if (!work || !canSave) return;
    let active = true;
    queueMicrotask(() => {
      if (!active) return;
      const pending = consumePendingChatCode();
      if (pending) applyChatTransfer(pending);
    });
    const unsubscribe = subscribeChatToLab(applyChatTransfer);
    return () => {
      active = false;
      unsubscribe();
    };
  }, [work, canSave, applyChatTransfer]);

  /** Shu sahifadagi izohdan nusxalash (kanal va `sessionStorage` siz). */
  const copyFromComment = useCallback(
    (snippet: string, authorRole: string, messageId?: number) =>
      applyChatTransfer({
        id: nextChatTransferId(),
        code: snippet,
        authorRole,
        ...(messageId !== undefined ? { messageId } : {}),
        createdAt: Date.now(),
      }),
    [applyChatTransfer],
  );

  return { pasteBlocked, chatCopyNotice, onPaste, copyFromComment };
}

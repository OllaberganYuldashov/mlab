/**
 * COM-09, INT-01, ACC-09 (#607): chatdagi Python kod blokini faol laboratoriyaga o'tkazish.
 * - Real vaqtda ochiq laboratoriya tab'iga `BroadcastChannel` orqali yuboradi;
 * - Xuddi shu tab'da keyinroq lab ochilsa `sessionStorage` dagi kutilayotgan kod iste'mol qilinadi;
 * - Qabul qiluvchi lab INT-01 paste qoidasini tekshiradi (o'qituvchi/staff yozgan xabar uzunlik
 *   cheklovidan istisno — rol backend javobidan olinadi; nazorat rejimida barcha nusxalash rad etiladi).
 */
import { type PasteRules, pasteAllowed, pasteSize } from "../lab/paste";
import { CHAT_TO_LAB_STORAGE_KEY } from "../storageKeys";

export { CHAT_TO_LAB_STORAGE_KEY };

export const CHAT_TO_LAB_CHANNEL = "mlab-chat-to-lab";
const PENDING_TTL_MS = 10 * 60 * 1000;
/** Ochiq lab shu vaqt ichida tasdiqlasa, kutilayotgan nusxa o'chiriladi (keyin ikkinchi marta qo'shilmaydi). */
const ACK_WAIT_MS = 2000;

const STAFF_AUTHOR_ROLES = new Set(["instructor", "admin", "super_admin"]);

export function isStaffAuthorRole(role: string | null | undefined): boolean {
  return typeof role === "string" && STAFF_AUTHOR_ROLES.has(role);
}

export interface ChatToLabPayload {
  id: string;
  code: string;
  authorRole: string;
  messageId?: number;
  createdAt: number;
}

export type ChatCopyDecision =
  | { allowed: true; size: number; exempt: boolean }
  | { allowed: false; size: number; reason: "proctored" | "too_large" };

let transferSeq = 0;

export function nextChatTransferId(): string {
  transferSeq += 1;
  return `ct-${Date.now().toString(36)}-${transferSeq.toString(36)}`;
}

/** COM-09, INT-01, ACC-09: nusxalash ruxsatini baholaydi. */
export function evaluateChatCopy(
  code: string,
  authorRole: string,
  rules: PasteRules,
): ChatCopyDecision {
  const size = pasteSize(code);
  if (rules.proctored) {
    return { allowed: false, size, reason: "proctored" };
  }
  const exempt = isStaffAuthorRole(authorRole);
  if (exempt || pasteAllowed(size, rules)) {
    return { allowed: true, size, exempt };
  }
  return { allowed: false, size, reason: "too_large" };
}

function isValidPayload(value: unknown): value is ChatToLabPayload {
  if (!value || typeof value !== "object") return false;
  const obj = value as Record<string, unknown>;
  return (
    typeof obj.id === "string" &&
    obj.id.length > 0 &&
    typeof obj.code === "string" &&
    typeof obj.authorRole === "string" &&
    typeof obj.createdAt === "number" &&
    Number.isFinite(obj.createdAt)
  );
}

export function clearPendingChatCode(id?: string): void {
  try {
    if (!id) {
      window.sessionStorage.removeItem(CHAT_TO_LAB_STORAGE_KEY);
      return;
    }
    const raw = window.sessionStorage.getItem(CHAT_TO_LAB_STORAGE_KEY);
    if (!raw) return;
    const parsed: unknown = JSON.parse(raw);
    if (isValidPayload(parsed) && parsed.id === id) {
      window.sessionStorage.removeItem(CHAT_TO_LAB_STORAGE_KEY);
    }
  } catch {
    // sessionStorage cheklangan muhitda jim o'tamiz.
  }
}

/** Chatdagi kodni laboratoriyaga yuboradi (`sessionStorage` + `BroadcastChannel`). */
export function sendCodeToLab(input: {
  code: string;
  authorRole: string;
  messageId?: number;
}): ChatToLabPayload {
  const payload: ChatToLabPayload = {
    id: nextChatTransferId(),
    code: input.code,
    authorRole: input.authorRole,
    ...(input.messageId !== undefined ? { messageId: input.messageId } : {}),
    createdAt: Date.now(),
  };
  try {
    window.sessionStorage.setItem(
      CHAT_TO_LAB_STORAGE_KEY,
      JSON.stringify(payload),
    );
  } catch {
    // sessionStorage cheklangan muhitda jim o'tamiz.
  }
  if (typeof BroadcastChannel !== "undefined") {
    try {
      const channel = new BroadcastChannel(CHAT_TO_LAB_CHANNEL);
      // `sessionStorage` har tab'da alohida: boshqa tab'dagi lab kodni olgan bo'lsa, shu tab'dagi nusxa o'chadi.
      const timer = setTimeout(() => channel.close(), ACK_WAIT_MS);
      channel.onmessage = (event: MessageEvent<unknown>) => {
        if ((event.data as { ack?: unknown } | null)?.ack !== payload.id) return;
        clearPendingChatCode(payload.id);
        clearTimeout(timer);
        channel.close();
      };
      channel.postMessage(payload);
    } catch {
      // BroadcastChannel mavjud bo'lmasa sessionStorage orqali o'tadi.
    }
  }
  return payload;
}

/** `sessionStorage` da kutilayotgan kodni bir marta o'qib tozalaydi (eskirgani tashlanadi). */
export function consumePendingChatCode(now = Date.now()): ChatToLabPayload | null {
  try {
    const raw = window.sessionStorage.getItem(CHAT_TO_LAB_STORAGE_KEY);
    if (!raw) return null;
    window.sessionStorage.removeItem(CHAT_TO_LAB_STORAGE_KEY);
    const parsed: unknown = JSON.parse(raw);
    if (!isValidPayload(parsed)) return null;
    if (now - parsed.createdAt > PENDING_TTL_MS) return null;
    return parsed;
  } catch {
    return null;
  }
}

/** Ochiq laboratoriya sahifasida `BroadcastChannel` orqali kelgan kodlarni tinglaydi. */
export function subscribeChatToLab(
  onPayload: (payload: ChatToLabPayload) => void,
): () => void {
  if (typeof BroadcastChannel === "undefined") return () => undefined;
  let channel: BroadcastChannel;
  try {
    channel = new BroadcastChannel(CHAT_TO_LAB_CHANNEL);
  } catch {
    return () => undefined;
  }
  channel.onmessage = (event: MessageEvent<unknown>) => {
    if (!isValidPayload(event.data)) return;
    clearPendingChatCode(event.data.id);
    onPayload(event.data);
    channel.postMessage({ ack: event.data.id });
  };
  return () => {
    channel.onmessage = null;
    channel.close();
  };
}

/**
 * Guruh chati (COM-01): xabar turlari va ro'yxatni birlashtirish. Server tarixi eng yangisidan
 * (keyset `?before=`), ekranda esa eskisidan yangisiga — ID bo'yicha tartib, takrorsiz.
 */
export interface ChatMessage {
  id: number;
  text: string;
  author: { id: number; full_name: string; role: string };
  created_at: string;
  deleted: boolean;
}

export interface ChatHistory {
  messages: ChatMessage[];
  next_before: number | null;
  chat_enabled: boolean;
}

export const TEXT_MAX = 1000;
/** WebSocket bo'lmasa (Redis, proksi) — shu oraliqda oxirgi sahifa qayta olinadi. */
export const POLL_MS = 5000;

/** Yangi kelganlar eski ro'yxat bilan birlashadi: bir xil ID — yangisi (masalan, o'chirilgan) ustun. */
export function mergeMessages(
  current: readonly ChatMessage[],
  incoming: readonly ChatMessage[],
): ChatMessage[] {
  const byId = new Map<number, ChatMessage>();
  for (const m of current) byId.set(m.id, m);
  for (const m of incoming) byId.set(m.id, m);
  return [...byId.values()].sort((a, b) => a.id - b.id);
}

/** COM-03: guruh e'loni (server `announcement_out`). */
export interface Announcement {
  id: number;
  text: string;
  author: string;
  created_at: string;
  updated_at: string;
}

export const ANNOUNCEMENT_MAX = 2000;
/** E'lonlar kam o'zgaradi — WebSocket bo'lmasa siyrakroq so'raladi. */
export const ANNOUNCEMENT_POLL_MS = 30000;

/**
 * Guruh chati (COM-01, COM-04): xabar turlari, suhbatlar ro'yxati, o'qilmaganlar soni, rasm tekshiruvi.
 * Server tarixi eng yangisidan (keyset `?before=`), ekranda esa eskisidan yangisiga — ID bo'yicha tartib.
 */
import type { ApiSchema } from "../api";

export type ChatAuthor = ApiSchema<"ChatAuthor">;
export type ChatMessage = ApiSchema<"ChatMessage">;
export type ChatRecipient = Pick<ChatAuthor, "id" | "full_name" | "role"> & {
  photo_url?: string | null;
};

/** OpenAPI `ChatHistory` da `messages` maydoni yo'q — shu yerda kengaytiriladi. */
export type ChatHistory = ApiSchema<"ChatHistory"> & {
  messages: ChatMessage[];
};

/** OpenAPI `LabCommentsOut` da `messages` maydoni yo'q — shu yerda kengaytiriladi. */
export type LabCommentsHistory = ApiSchema<"LabCommentsOut"> & {
  messages: ChatMessage[];
};

export type LabCommentsState = ApiSchema<"LabCommentsStateOut">;

export interface ChatThread {
  id: string;
  kind: "section" | "direct";
  title: string;
  subtitle?: string;
  recipientIds: number[];
  isInstructor?: boolean;
  lastId: number;
  unread: number;
  /** COM-08 (#606): server holati (`threadState` yoqilganda). */
  pinned?: boolean;
  muted?: boolean;
}

/** COM-08 (#573, #606): suhbatning shaxsiy holati (`GET /api/me/chat/threads`). */
export type ChatThreadState = ApiSchema<"ChatThreadState">;

export const TEXT_MAX = 1000;
/** WebSocket bo'lmasa (Redis, proksi) — shu oraliqda oxirgi sahifa qayta olinadi. */
export const POLL_MS = 5000;
/** Backend `MAX_CHAT_IMAGE_BYTES` (apps/chat/models.py) bilan bir xil. */
export const MAX_IMAGE_BYTES = 2 * 1024 * 1024;
export const ALLOWED_IMAGE_TYPES = new Set(["image/png", "image/jpeg", "image/webp"]);

const SAFE_CHAT_IMAGE = /^\/api\/chat\/images\/\d+$/;

export function isSafeChatImageUrl(url: string | null | undefined): url is string {
  return typeof url === "string" && SAFE_CHAT_IMAGE.test(url);
}

/** `Ctrl+V` orqali clipboard'dan rasm faylini oladi. */
export function extractPastedImage(data: DataTransfer | null): File | null {
  if (!data) return null;
  if (data.items) {
    for (const item of Array.from(data.items)) {
      if (item.type.startsWith("image/")) {
        const file = item.getAsFile();
        if (file) return file;
      }
    }
  }
  if (data.files) {
    for (const file of Array.from(data.files)) {
      if (file.type.startsWith("image/")) return file;
    }
  }
  return null;
}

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

export function directThreadId(recipientIds: readonly number[]): string {
  const sorted = [...new Set(recipientIds)].sort((a, b) => a - b);
  return `direct:${sorted.join(",")}`;
}

/** Shaxsiy xabarning qaysi suhbatga tegishliligini aniqlaydi (o'zidan boshqa ishtirokchilar ID'lari). */
export function messageThreadId(
  m: ChatMessage,
  recipientIdsSet: ReadonlySet<number>,
): string {
  const scope = m.scope ?? "section";
  if (scope !== "direct") return "section";
  const recs = m.recipient_ids ?? [];
  const participants = [...new Set([m.author.id, ...recs])];
  if (recipientIdsSet.size > 0) {
    const peers = participants.filter((id) => recipientIdsSet.has(id));
    if (peers.length > 0) return directThreadId(peers);
  }
  if (recs.length > 0) return directThreadId(recs);
  return directThreadId([m.author.id]);
}

export function readSeenMap(storageKey: string): Record<string, number> {
  try {
    const raw = window.localStorage.getItem(storageKey);
    if (!raw) return {};
    const parsed = JSON.parse(raw) as unknown;
    if (!parsed || typeof parsed !== "object") return {};
    const out: Record<string, number> = {};
    for (const [k, v] of Object.entries(parsed as Record<string, unknown>)) {
      if (typeof v === "number" && Number.isFinite(v)) out[k] = v;
    }
    return out;
  } catch {
    return {};
  }
}

export function writeSeenMap(storageKey: string, map: Record<string, number>): void {
  try {
    window.localStorage.setItem(storageKey, JSON.stringify(map));
  } catch {
    // localStorage cheklangan muhitda jim o'tamiz.
  }
}

export function buildThreads(options: {
  messages: readonly ChatMessage[];
  recipients: readonly ChatRecipient[];
  extraDirectThreads: readonly (readonly number[])[];
  activeThreadId: string;
  seenMap: Readonly<Record<string, number>>;
  groupTitle: string;
  instructorLabel: string;
  directLabel: string;
  staff: boolean;
}): ChatThread[] {
  const {
    messages,
    recipients,
    extraDirectThreads,
    activeThreadId,
    seenMap,
    groupTitle,
    instructorLabel,
    directLabel,
    staff,
  } = options;
  const byId = new Map<number, ChatRecipient>();
  for (const r of recipients) byId.set(r.id, r);
  const recipientIdsSet = new Set(byId.keys());

  const byThread = new Map<string, ChatMessage[]>();
  const ensure = (id: string) => {
    const list = byThread.get(id);
    if (list) return list;
    const next: ChatMessage[] = [];
    byThread.set(id, next);
    return next;
  };
  ensure("section");

  const instructor = !staff ? recipients.find((r) => r.role !== "student") : undefined;
  const instructorThreadId = instructor ? directThreadId([instructor.id]) : null;
  if (instructorThreadId) ensure(instructorThreadId);

  for (const ids of extraDirectThreads) {
    if (ids.length > 0) ensure(directThreadId(ids));
  }

  const authorNames = new Map<number, string>();
  for (const m of messages) {
    authorNames.set(m.author.id, m.author.full_name);
    if ((m.scope ?? "section") === "lab") continue;
    const tid = messageThreadId(m, recipientIdsSet);
    ensure(tid).push(m);
  }

  const makeUnread = (tid: string, list: readonly ChatMessage[]) => {
    if (tid === activeThreadId) return 0;
    const seen = seenMap[tid] ?? 0;
    return list.filter((m) => m.id > seen && !m.deleted).length;
  };

  const sectionList = byThread.get("section") ?? [];
  const threads: ChatThread[] = [
    {
      id: "section",
      kind: "section",
      title: groupTitle,
      recipientIds: [],
      lastId: sectionList[sectionList.length - 1]?.id ?? 0,
      unread: makeUnread("section", sectionList),
    },
  ];

  const directThreads: ChatThread[] = [];
  for (const [tid, list] of byThread.entries()) {
    if (tid === "section") continue;
    const ids = tid
      .slice("direct:".length)
      .split(",")
      .map(Number)
      .filter((n) => Number.isFinite(n) && n > 0);
    const isInst = tid === instructorThreadId;
    const names = ids.map((id) => byId.get(id)?.full_name ?? authorNames.get(id) ?? `#${id}`);
    directThreads.push({
      id: tid,
      kind: "direct",
      title: names.join(", "),
      subtitle: isInst ? instructorLabel : directLabel,
      recipientIds: ids,
      isInstructor: isInst,
      lastId: list[list.length - 1]?.id ?? 0,
      unread: makeUnread(tid, list),
    });
  }

  directThreads.sort((a, b) => {
    if (a.isInstructor !== b.isInstructor) return a.isInstructor ? -1 : 1;
    if (b.lastId !== a.lastId) return b.lastId - a.lastId;
    return a.title.localeCompare(b.title);
  });

  return [...threads, ...directThreads];
}

/**
 * COM-07, COM-08 (#606): mahalliy suhbatlar ro'yxatiga server holatini qo'shadi.
 * O'qilmaganlar — server soni va yuklangan xabarlardan hisoblangani orasidagi kattasi (WebSocket'dan
 * kelgan yangi xabar server ro'yxati yangilanguncha ham ko'rinadi); faol suhbatda — 0.
 * Qadalganlar (pin) tepada, qolgan tartib o'zgarmaydi.
 */
export function applyThreadState(
  threads: readonly ChatThread[],
  states: Readonly<Record<string, ChatThreadState>>,
  activeThreadId: string,
): ChatThread[] {
  const out = threads.map((th) => {
    const st = states[th.id];
    if (!st) return th;
    return {
      ...th,
      pinned: st.pinned,
      muted: st.muted,
      unread: th.id === activeThreadId ? 0 : Math.max(th.unread, st.unread),
    };
  });
  return [...out.filter((th) => th.pinned), ...out.filter((th) => !th.pinned)];
}

/** COM-03: guruh e'loni (server `announcement_out`). */
export type Announcement = ApiSchema<"Announcement">;

export const ANNOUNCEMENT_MAX = 2000;
/** E'lonlar kam o'zgaradi — WebSocket bo'lmasa siyrakroq so'raladi. */
export const ANNOUNCEMENT_POLL_MS = 30000;

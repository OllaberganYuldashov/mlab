/**
 * COM-01, COM-02, COM-04, SET-05 (#368): messenjer uslubidagi chat — chapda suhbatlar (Guruh,
 * O'qituvchi, shaxsiy, o'qilmaganlar soni, qabul qiluvchilarni tanlash), o'ngda xabarlar, rasm
 * yuborish (Ctrl+V ham) va ko'rish oynasi (lightbox). Real vaqt — WebSocket (`chat.message`,
 * `chat.state`), zaxira — polling (`POLL_MS`).
 * COM-07, COM-08 (#606): `threadState` — server holati (o'qilmaganlar, mute, pin, o'qildi, "faqat menda
 * o'chirish"; `chat.read`/`chat.hidden` hodisalari), `page` — `/chat` sahifasining keng maketi.
 */
import { useEffect, useMemo, useRef, useState } from "react";
import { api } from "../api";
import Avatar from "../Avatar";
import ConfirmDialog from "../ConfirmDialog";
import { showTime } from "../datetime";
import { t } from "../i18n";
import { Link } from "../Link";
import { CHAT_SEEN_PREFIX } from "../storageKeys";
import { subscribeStudentSocket } from "../ws/studentSocket";
import ChatComposer from "./ChatComposer";
import ImageLightbox from "./ImageLightbox";
import { ChatMessageBody } from "./PythonCodeBlock";
import {
  type ChatHistory,
  type ChatMessage,
  type ChatRecipient,
  type ChatThreadState,
  POLL_MS,
  applyThreadState,
  buildThreads,
  directThreadId,
  isSafeChatImageUrl,
  mergeMessages,
  messageThreadId,
  readSeenMap,
  writeSeenMap,
} from "./chat";

interface SocketLike {
  onmessage: ((event: { data: string }) => void) | null;
  onclose: (() => void) | null;
  close(): void;
}

function openSocket(path: string): SocketLike | null {
  if (typeof WebSocket === "undefined") return null;
  const scheme = window.location.protocol === "https:" ? "wss" : "ws";
  return new WebSocket(
    `${scheme}://${window.location.host}${path}`,
  ) as unknown as SocketLike;
}

function parseRecipients(data: unknown): ChatRecipient[] {
  if (!data || typeof data !== "object") return [];
  const obj = data as {
    recipients?: ChatRecipient[];
    results?: { student?: { id: number; full_name: string } }[];
  };
  if (Array.isArray(obj.recipients)) return obj.recipients;
  if (Array.isArray(obj.results)) {
    return obj.results
      .map((item) => item.student)
      .filter((s): s is { id: number; full_name: string } => Boolean(s))
      .map((s) => ({
        id: s.id,
        full_name: s.full_name,
        role: "student",
        photo_url: null,
      }));
  }
  return [];
}

export default function ChatPanel({
  url,
  socketPath,
  staff = false,
  proctored = false,
  settingsUrl,
  recipientsUrl,
  socket = openSocket,
  threadState = false,
  page = false,
  fullChatLink,
}: {
  url: string;
  socketPath: string;
  staff?: boolean;
  /** COM-09, ACC-09 (#607): faol nazorat oynasi — "Laboratoriyaga nusxalash" tugmasi yashiriladi. */
  proctored?: boolean;
  settingsUrl?: string;
  recipientsUrl?: string;
  socket?: (path: string) => SocketLike | null;
  /** COM-08: suhbat holati serverda (`{url}/threads`, `{url}/messages/{id}/hide`). */
  threadState?: boolean;
  /** COM-07: `/chat` sahifasi — keng ikki ustunli maket. */
  page?: boolean;
  /** Bosh sahifadagi panel — to'liq chat sahifasiga havola. */
  fullChatLink?: string;
}) {
  const storageKey = `${CHAT_SEEN_PREFIX}${url}`;
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [before, setBefore] = useState<number | null>(null);
  const [enabled, setEnabled] = useState(true);
  const [recipients, setRecipients] = useState<ChatRecipient[]>([]);
  const [activeThreadId, setActiveThreadId] = useState("section");
  const [extraDirect, setExtraDirect] = useState<number[][]>([]);
  const [pickerOpen, setPickerOpen] = useState(false);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [seenMap, setSeenMap] = useState<Record<string, number>>(() =>
    readSeenMap(storageKey),
  );
  const [busy, setBusy] = useState(false);
  const [moderating, setModerating] = useState(false);
  const moderatingRef = useRef(false);
  const [pendingDelete, setPendingDelete] = useState<ChatMessage | null>(null);
  const deleteTriggerRef = useRef<HTMLElement | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [lightbox, setLightbox] = useState<{ src: string; alt: string } | null>(
    null,
  );
  const [states, setStates] = useState<Record<string, ChatThreadState>>({});
  const [menu, setMenu] = useState<string | null>(null);
  const [unavailable, setUnavailable] = useState(false);
  const readSent = useRef(new Map<string, number>());

  useEffect(() => {
    if (!menu) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setMenu(null);
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [menu]);

  useEffect(() => {
    if (!recipientsUrl) return;
    let active = true;
    void (async () => {
      const res = await api<unknown>(recipientsUrl);
      if (active && res.ok) setRecipients(parseRecipients(res.data));
    })();
    return () => {
      active = false;
    };
  }, [recipientsUrl]);

  useEffect(() => {
    let active = true;
    let first = true;
    const loadStates = async () => {
      if (!threadState) return;
      const res = await api<{ threads: ChatThreadState[] }>(`${url}/threads`);
      if (!active || !res.ok) return;
      const next: Record<string, ChatThreadState> = {};
      const direct: number[][] = [];
      for (const st of res.data.threads) {
        if (st.kind === "lab") continue;
        next[st.key] = st;
        if (st.kind === "direct" && st.peer_ids.length > 0) direct.push(st.peer_ids);
      }
      setStates(next);
      setExtraDirect((prev) => {
        const known = new Set(prev.map((ids) => directThreadId(ids)));
        const added = direct.filter((ids) => !known.has(directThreadId(ids)));
        return added.length > 0 ? [...prev, ...added] : prev;
      });
    };
    const refresh = async () => {
      const res = await api<ChatHistory>(url);
      if (!active) return;
      if (!res.ok) {
        if (first && (res.status === 403 || res.status === 404)) setUnavailable(true);
        return;
      }
      setUnavailable(false);
      void loadStates();
      setMessages((prev) =>
        mergeMessages(first ? [] : prev, res.data.messages),
      );
      setEnabled(res.data.chat_enabled);
      if (first) setBefore(res.data.next_before);
      first = false;
    };
    const handle = (data: {
      type?: string;
      message?: ChatMessage;
      chat_enabled?: boolean;
      message_id?: number;
      thread?: string;
      last_read_id?: number;
    }) => {
      if (data.type === "chat.hidden" && typeof data.message_id === "number") {
        const hiddenId = data.message_id;
        setMessages((prev) => prev.filter((m) => m.id !== hiddenId));
        return;
      }
      if (
        data.type === "chat.read" &&
        typeof data.thread === "string" &&
        typeof data.last_read_id === "number"
      ) {
        const { thread, last_read_id: readId } = data;
        setStates((prev) => {
          const st = prev[thread];
          if (!st || st.last_read_id >= readId) return prev;
          return { ...prev, [thread]: { ...st, last_read_id: readId, unread: 0 } };
        });
        return;
      }
      if (
        data.type === "chat.state" &&
        typeof data.chat_enabled === "boolean"
      ) {
        setEnabled(data.chat_enabled);
        return;
      }
      const message = data.message;
      if (data.type !== "chat.message" || !message) return;
      if ((message.scope ?? "section") === "lab") return;
      setMessages((prev) => mergeMessages(prev, [message]));
    };
    if (socket === openSocket && socketPath === "/ws/student") {
      let live = false;
      const unsubscribe = subscribeStudentSocket(
        (data) =>
          handle(
            data as {
              type?: string;
              message?: ChatMessage;
              chat_enabled?: boolean;
            },
          ),
        (state) => {
          live = state;
        },
      );
      void refresh();
      const timer = setInterval(() => {
        if (!live) void refresh();
      }, POLL_MS);
      return () => {
        active = false;
        clearInterval(timer);
        unsubscribe();
      };
    }
    let ws: SocketLike | null = null;
    const connect = () => {
      ws = socket(socketPath);
      if (!ws) return;
      ws.onmessage = (event) => {
        let data: {
          type?: string;
          message?: ChatMessage;
          chat_enabled?: boolean;
        };
        try {
          data = JSON.parse(event.data) as typeof data;
        } catch {
          return;
        }
        handle(data);
      };
      ws.onclose = () => {
        ws = null;
      };
    };
    connect();
    void refresh();
    const timer = setInterval(() => {
      if (ws) return;
      connect();
      void refresh();
    }, POLL_MS);
    return () => {
      active = false;
      clearInterval(timer);
      if (ws) {
        ws.onclose = null;
        ws.close();
      }
    };
  }, [url, socketPath, socket, threadState]);

  const recipientIdsSet = useMemo(
    () => new Set(recipients.map((r) => r.id)),
    [recipients],
  );

  const effectiveSeen = useMemo(() => {
    if (!threadState) return seenMap;
    const out = { ...seenMap };
    for (const st of Object.values(states)) {
      out[st.key] = Math.max(out[st.key] ?? 0, st.last_read_id);
    }
    return out;
  }, [threadState, seenMap, states]);

  const baseThreads = useMemo(
    () =>
      buildThreads({
        messages,
        recipients,
        extraDirectThreads: extraDirect,
        activeThreadId,
        seenMap: effectiveSeen,
        groupTitle: t("chat.thread.group"),
        instructorLabel: t("chat.thread.instructor"),
        directLabel: t("chat.thread.direct"),
        staff,
      }),
    [messages, recipients, extraDirect, activeThreadId, effectiveSeen, staff],
  );

  const threads = useMemo(
    () =>
      threadState
        ? applyThreadState(baseThreads, states, activeThreadId)
        : baseThreads,
    [threadState, baseThreads, states, activeThreadId],
  );

  const activeThread = useMemo(
    () => threads.find((th) => th.id === activeThreadId) ?? threads[0],
    [threads, activeThreadId],
  );

  const activeId = activeThread?.id;
  const activeLastId = activeThread?.lastId ?? 0;
  useEffect(() => {
    if (!threadState || !activeId || activeLastId <= 0) return;
    const serverRead = states[activeId]?.last_read_id ?? 0;
    if (activeLastId <= serverRead || activeLastId <= (readSent.current.get(activeId) ?? 0)) return;
    readSent.current.set(activeId, activeLastId);
    void (async () => {
      const res = await api<ChatThreadState>(
        `${url}/threads/${encodeURIComponent(activeId)}`,
        { method: "PUT", body: { last_read_id: activeLastId } },
      );
      if (res.ok) {
        const st = res.data;
        setStates((prev) => ({ ...prev, [st.key]: { ...st, unread: 0 } }));
      } else {
        readSent.current.delete(activeId);
      }
    })();
  }, [threadState, activeId, activeLastId, states, url]);

  async function updateThread(key: string, body: { muted?: boolean; pinned?: boolean }) {
    setMenu(null);
    setError(null);
    const res = await api<ChatThreadState>(
      `${url}/threads/${encodeURIComponent(key)}`,
      { method: "PUT", body },
    );
    if (!res.ok) {
      setError(t("chat.moderationFailed"));
      return;
    }
    const st = res.data;
    setStates((prev) => ({ ...prev, [st.key]: st }));
  }

  async function hideForMe(id: number) {
    setMenu(null);
    setError(null);
    const res = await api(`${url}/messages/${id}/hide`, { method: "POST" });
    if (!res.ok) {
      setError(t("chat.moderationFailed"));
      return;
    }
    setMessages((prev) => prev.filter((m) => m.id !== id));
  }

  const visibleMessages = useMemo(
    () =>
      messages.filter(
        (m) =>
          (m.scope ?? "section") !== "lab" &&
          messageThreadId(m, recipientIdsSet) ===
            (activeThread?.id ?? "section"),
      ),
    [messages, recipientIdsSet, activeThread],
  );

  function markSeen(tid: string, maxId: number) {
    if (maxId <= (seenMap[tid] ?? 0)) return;
    const next = { ...seenMap, [tid]: maxId };
    setSeenMap(next);
    writeSeenMap(storageKey, next);
  }

  function selectThread(tid: string) {
    setActiveThreadId(tid);
    setPickerOpen(false);
    const th = threads.find((x) => x.id === tid);
    if (th && th.lastId > 0) markSeen(tid, th.lastId);
  }

  function toggleRecipient(id: number) {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id],
    );
  }

  function openPickedThread() {
    if (selectedIds.length === 0) return;
    const sorted = [...selectedIds].sort((a, b) => a - b);
    const tid = directThreadId(sorted);
    setExtraDirect((prev) =>
      prev.some((arr) => directThreadId(arr) === tid)
        ? prev
        : [...prev, sorted],
    );
    setActiveThreadId(tid);
    setSelectedIds([]);
    setPickerOpen(false);
  }

  async function older() {
    if (before === null) return;
    const res = await api<ChatHistory>(`${url}?before=${before}`);
    if (!res.ok) return;
    setMessages((prev) => mergeMessages(prev, res.data.messages));
    setBefore(res.data.next_before);
  }

  async function send({
    text,
    image,
  }: {
    text: string;
    image: File | null;
  }): Promise<boolean> {
    setBusy(true);
    setError(null);
    const targetIds =
      activeThread?.kind === "direct" ? activeThread.recipientIds : [];
    try {
      let body: FormData | { text: string; recipient_ids?: number[] };
      if (image) {
        const fd = new FormData();
        if (text.trim()) fd.append("text", text);
        fd.append("image", image);
        if (targetIds.length > 0)
          fd.append("recipient_ids", JSON.stringify(targetIds));
        body = fd;
      } else {
        body =
          targetIds.length > 0 ? { text, recipient_ids: targetIds } : { text };
      }
      const res = await api<ChatMessage>(url, { method: "POST", body });
      if (res.ok) {
        const sent = res.data;
        setMessages((prev) => mergeMessages(prev, [sent]));
        const tid = activeThread?.id ?? "section";
        markSeen(tid, sent.id);
        return true;
      }
      const code = (res.data as { code?: string } | null)?.code;
      if (code === "chat_disabled") setEnabled(false);
      setError(
        res.networkError
          ? t("common.networkError")
          : res.status === 429
            ? t("chat.tooFast")
            : code === "chat_disabled"
              ? t("chat.disabled")
              : code === "invalid_text"
                ? t("chat.invalidText")
                : t("chat.failed"),
      );
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function confirmRemove() {
    if (!pendingDelete || moderatingRef.current) return;
    moderatingRef.current = true;
    setModerating(true);
    setError(null);
    const id = pendingDelete.id;
    try {
      const res = await api(`${url}/${id}`, { method: "DELETE" });
      if (!res.ok) {
        setError(t("chat.moderationFailed"));
        return;
      }
      setMessages((prev) =>
        prev.map((m) =>
          m.id === id ? { ...m, deleted: true, text: "", image_url: null } : m,
        ),
      );
    } finally {
      moderatingRef.current = false;
      setModerating(false);
      setPendingDelete(null);
    }
  }

  async function toggle() {
    if (!settingsUrl || moderatingRef.current) return;
    moderatingRef.current = true;
    setModerating(true);
    setError(null);
    try {
      const res = await api<{ effective: { chat_enabled: boolean } }>(
        settingsUrl,
        { method: "PATCH", body: { chat_enabled: !enabled } },
      );
      if (!res.ok) {
        setError(t("chat.moderationFailed"));
        return;
      }
      setEnabled(res.data.effective.chat_enabled);
    } finally {
      moderatingRef.current = false;
      setModerating(false);
    }
  }

  const showSidebar = Boolean(recipientsUrl) || threads.length > 1;

  if (unavailable) {
    return (
      <section className="chat card section-panel" aria-labelledby="chat-title">
        <h2 id="chat-title">{t("chat.title")}</h2>
        <p className="muted">{t("chat.unavailable")}</p>
      </section>
    );
  }

  const canWrite = staff || enabled;

  return (
    <section
      className={`chat card section-panel${page ? " chat-page" : ""}`}
      aria-labelledby="chat-title"
    >
      <div className="chat-header-row">
        <h2 id="chat-title">{t("chat.title")}</h2>
        {fullChatLink && (
          <Link to={fullChatLink} className="btn-secondary btn-sm">
            {t("chat.openPage")}
          </Link>
        )}
        {staff && settingsUrl && (
          <button
            type="button"
            className="btn-secondary btn-sm"
            disabled={moderating}
            onClick={() => void toggle()}
          >
            {enabled ? t("chat.close") : t("chat.open")}
          </button>
        )}
      </div>

      <div className={showSidebar ? "chat-messenger" : "chat-single"}>
        {showSidebar && (
          <nav className="chat-sidebar" aria-label={t("chat.threads")}>
            <div className="chat-thread-list">
              {threads.map((th) => {
                const isActive = th.id === activeThread?.id;
                const menuId = `thread:${th.id}`;
                return (
                  <div key={th.id} className="chat-thread-row">
                    <button
                      type="button"
                      aria-current={isActive ? "true" : undefined}
                      className={`chat-thread-btn${isActive ? " chat-thread-active" : ""}`}
                      onClick={() => selectThread(th.id)}
                    >
                      <span className="chat-thread-meta">
                        <span className="chat-thread-title">{th.title}</span>
                        {th.subtitle && (
                          <span className="muted chat-thread-sub">
                            {th.subtitle}
                          </span>
                        )}
                      </span>
                      <span className="chat-thread-icons">
                        {th.pinned && (
                          <span role="img" aria-label={t("chat.pinnedIcon")}>
                            📌
                          </span>
                        )}
                        {th.muted && (
                          <span role="img" aria-label={t("chat.mutedIcon")}>
                            🔕
                          </span>
                        )}
                        {th.unread > 0 && (
                          <span
                            className={`badge ${th.muted ? "badge-idle" : "badge-info"}`}
                            aria-label={t("chat.unread", { count: th.unread })}
                          >
                            {th.unread}
                          </span>
                        )}
                      </span>
                    </button>
                    {threadState && (
                      <div className="chat-menu-wrap">
                        <button
                          type="button"
                          className="chat-menu-btn"
                          aria-haspopup="menu"
                          aria-expanded={menu === menuId}
                          aria-label={t("chat.threadMenu", { name: th.title })}
                          onClick={() =>
                            setMenu((cur) => (cur === menuId ? null : menuId))
                          }
                        >
                          <span aria-hidden="true">⋯</span>
                        </button>
                        {menu === menuId && (
                          <div role="menu" className="chat-menu">
                            <button
                              type="button"
                              role="menuitem"
                              onClick={() =>
                                void updateThread(th.id, { pinned: !th.pinned })
                              }
                            >
                              {th.pinned ? t("chat.unpin") : t("chat.pin")}
                            </button>
                            <button
                              type="button"
                              role="menuitem"
                              onClick={() =>
                                void updateThread(th.id, { muted: !th.muted })
                              }
                            >
                              {th.muted ? t("chat.unmute") : t("chat.mute")}
                            </button>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            {recipients.length > 0 && (
              <div className="chat-new-direct">
                <button
                  type="button"
                  className="btn-secondary btn-sm"
                  aria-expanded={pickerOpen}
                  onClick={() => setPickerOpen((v) => !v)}
                >
                  {t("chat.newDirect")}
                </button>
                {pickerOpen && (
                  <div className="chat-recipient-picker">
                    <p className="muted">{t("chat.pickRecipients")}</p>
                    <ul className="chat-recipient-list">
                      {recipients.map((r) => (
                        <li key={r.id}>
                          <label className="checkbox-row">
                            <input
                              type="checkbox"
                              checked={selectedIds.includes(r.id)}
                              onChange={() => toggleRecipient(r.id)}
                            />{" "}
                            <span>
                              {r.full_name}
                              {r.role !== "student"
                                ? ` (${t("chat.instructor")})`
                                : ""}
                            </span>
                          </label>
                        </li>
                      ))}
                    </ul>
                    <div className="links">
                      <button
                        type="button"
                        className="btn-primary btn-sm"
                        disabled={selectedIds.length === 0}
                        onClick={openPickedThread}
                      >
                        {t("chat.startThread")}
                      </button>
                      <button
                        type="button"
                        className="btn-secondary btn-sm"
                        onClick={() => {
                          setPickerOpen(false);
                          setSelectedIds([]);
                        }}
                      >
                        {t("chat.cancelDirect")}
                      </button>
                    </div>
                  </div>
                )}
              </div>
            )}
          </nav>
        )}

        <div className="chat-main">
          {showSidebar && activeThread && (
            <div className="chat-active-head">
              <strong>{activeThread.title}</strong>
              {activeThread.kind === "direct" && (
                <span className="badge badge-idle">
                  {t("chat.thread.direct")}
                </span>
              )}
            </div>
          )}

          {before !== null && (
            <button
              type="button"
              className="btn-secondary btn-sm"
              onClick={() => void older()}
            >
              {t("chat.older")}
            </button>
          )}

          {visibleMessages.length === 0 ? (
            <p className="muted">{t("chat.empty")}</p>
          ) : (
            <ol className="chat-log" aria-label={t("chat.log")}>
              {visibleMessages.map((m) => (
                <li key={m.id}>
                  <p className="muted chat-meta">
                    <Avatar
                      fullName={m.author.full_name}
                      photoUrl={m.author.photo_url}
                      size="sm"
                      decorative
                    />
                    <span>
                      <strong>{m.author.full_name}</strong>
                      {m.author.role !== "student" &&
                        ` (${t("chat.instructor")})`}
                      {", "}
                      {showTime(m.created_at)}
                    </span>
                  </p>
                  {m.deleted ? (
                    <p className="muted">{t("chat.deleted")}</p>
                  ) : (
                    <>
                      {m.text && (
                        <ChatMessageBody
                          text={m.text}
                          authorRole={m.author.role}
                          messageId={m.id}
                          canCopyToLab={!staff && !proctored}
                        />
                      )}
                      {isSafeChatImageUrl(m.image_url) && (
                        <button
                          type="button"
                          className="chat-image-btn"
                          aria-label={t("chat.imageOpen")}
                          onClick={() =>
                            setLightbox({
                              src: m.image_url as string,
                              alt: t("chat.imageAlt", {
                                name: m.author.full_name,
                              }),
                            })
                          }
                        >
                          <img
                            src={m.image_url}
                            alt={t("chat.imageAlt", {
                              name: m.author.full_name,
                            })}
                            className="chat-image-thumb"
                          />
                        </button>
                      )}
                    </>
                  )}
                  {threadState && !m.deleted && (
                    <div className="chat-menu-wrap chat-message-menu">
                      <button
                        type="button"
                        className="chat-menu-btn"
                        aria-haspopup="menu"
                        aria-expanded={menu === `msg:${m.id}`}
                        aria-label={t("chat.messageMenu", {
                          name: m.author.full_name,
                        })}
                        onClick={() =>
                          setMenu((cur) =>
                            cur === `msg:${m.id}` ? null : `msg:${m.id}`,
                          )
                        }
                      >
                        <span aria-hidden="true">⋯</span>
                      </button>
                      {menu === `msg:${m.id}` && (
                        <div role="menu" className="chat-menu">
                          <button
                            type="button"
                            role="menuitem"
                            onClick={() => void hideForMe(m.id)}
                          >
                            {t("chat.hideForMe")}
                          </button>
                        </div>
                      )}
                    </div>
                  )}
                  {staff && !m.deleted && (
                    <button
                      type="button"
                      className="btn-danger-outline btn-sm"
                      disabled={moderating}
                      aria-label={t("chat.delete", {
                        name: m.author.full_name,
                      })}
                      onClick={(e) => {
                        deleteTriggerRef.current = e.currentTarget;
                        setPendingDelete(m);
                      }}
                    >
                      {t("chat.deleteShort")}
                    </button>
                  )}
                </li>
              ))}
            </ol>
          )}

          {!enabled && (
            <p role="status" className="alert alert-warn">
              {staff ? t("chat.disabledStaff") : t("chat.disabled")}
            </p>
          )}

          {canWrite && (
            <ChatComposer label={t("chat.label")} busy={busy} onSend={send} />
          )}

          {error && (
            <p role="alert" className="alert alert-error">
              {error}
            </p>
          )}
        </div>
      </div>

      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title={t("chat.deleteConfirmTitle")}
        body={t("chat.deleteConfirmBody", {
          name: pendingDelete?.author.full_name ?? "",
        })}
        confirmLabel={t("chat.deleteConfirmOk")}
        busy={moderating}
        triggerRef={deleteTriggerRef}
        onConfirm={confirmRemove}
        onCancel={() => setPendingDelete(null)}
      />

      {lightbox && (
        <ImageLightbox
          src={lightbox.src}
          alt={lightbox.alt}
          onClose={() => setLightbox(null)}
        />
      )}
    </section>
  );
}

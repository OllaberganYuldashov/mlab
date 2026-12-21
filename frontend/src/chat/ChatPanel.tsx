/**
 * COM-01, COM-02, COM-04, SET-05 (#368): messenjer uslubidagi chat — chapda suhbatlar (Guruh,
 * O'qituvchi, shaxsiy, o'qilmaganlar soni, qabul qiluvchilarni tanlash), o'ngda xabarlar, rasm
 * yuborish (Ctrl+V ham) va ko'rish oynasi (lightbox). Real vaqt — WebSocket (`chat.message`,
 * `chat.state`), zaxira — polling (`POLL_MS`).
 */
import { useEffect, useMemo, useRef, useState } from "react";
import { api } from "../api";
import Avatar from "../Avatar";
import ConfirmDialog from "../ConfirmDialog";
import { showTime } from "../datetime";
import { t } from "../i18n";
import { subscribeStudentSocket } from "../ws/studentSocket";
import ChatComposer from "./ChatComposer";
import ImageLightbox from "./ImageLightbox";
import {
  type ChatHistory,
  type ChatMessage,
  type ChatRecipient,
  POLL_MS,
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
  settingsUrl,
  recipientsUrl,
  socket = openSocket,
}: {
  url: string;
  socketPath: string;
  staff?: boolean;
  settingsUrl?: string;
  recipientsUrl?: string;
  socket?: (path: string) => SocketLike | null;
}) {
  const storageKey = `mlab.chat.seen.${url}`;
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
    const refresh = async () => {
      const res = await api<ChatHistory>(url);
      if (!active || !res.ok) return;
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
    }) => {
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
  }, [url, socketPath, socket]);

  const recipientIdsSet = useMemo(
    () => new Set(recipients.map((r) => r.id)),
    [recipients],
  );

  const threads = useMemo(
    () =>
      buildThreads({
        messages,
        recipients,
        extraDirectThreads: extraDirect,
        activeThreadId,
        seenMap,
        groupTitle: t("chat.thread.group"),
        instructorLabel: t("chat.thread.instructor"),
        directLabel: t("chat.thread.direct"),
        staff,
      }),
    [messages, recipients, extraDirect, activeThreadId, seenMap, staff],
  );

  const activeThread = useMemo(
    () => threads.find((th) => th.id === activeThreadId) ?? threads[0],
    [threads, activeThreadId],
  );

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
  const canWrite = staff || enabled;

  return (
    <section className="chat card section-panel" aria-labelledby="chat-title">
      <div className="chat-header-row">
        <h2 id="chat-title">{t("chat.title")}</h2>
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
          <aside className="chat-sidebar" aria-label={t("chat.threads")}>
            <div className="chat-thread-list">
              {threads.map((th) => {
                const isActive = th.id === activeThread?.id;
                return (
                  <button
                    key={th.id}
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
                    {th.unread > 0 && (
                      <span
                        className="badge badge-info"
                        aria-label={t("chat.unread", { count: th.unread })}
                      >
                        {th.unread}
                      </span>
                    )}
                  </button>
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
          </aside>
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
                      {m.text && <p>{m.text}</p>}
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

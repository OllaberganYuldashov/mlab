/**
 * COM-01, SET-05: guruh chati paneli. Talaba — `/api/me/chat` va `ws/student`; o'qituvchi —
 * `/api/sections/{id}/chat` va `ws/sections/{id}/chat`. Xabar REST bilan yuboriladi, yangi xabarlar
 * WebSocket'dan (`chat.message`); ulanish bo'lmasa har POLL_MS da oxirgi sahifa. Matn React matni —
 * HTML talqin qilinmaydi. Chat yopiq bo'lsa talaba yoza olmaydi (server ham 403 qaytaradi).
 * COM-02: o'qituvchi xabarni o'chiradi (`DELETE {url}/{id}`) va chatni yopadi/ochadi (guruh sozlamasi
 * `chat_enabled`, `settingsUrl`); holat hammaga `chat.state` bilan darhol yetadi.
 */
import { type FormEvent, useEffect, useState } from "react";
import { api } from "../api";
import Avatar from "../Avatar";
import { showTime } from "../datetime";
import { t } from "../i18n";
import {
  type ChatHistory,
  type ChatMessage,
  POLL_MS,
  TEXT_MAX,
  mergeMessages,
} from "./chat";
import { subscribeStudentSocket } from "../ws/studentSocket";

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

export default function ChatPanel({
  url,
  socketPath,
  staff = false,
  settingsUrl,
  socket = openSocket,
}: {
  url: string;
  socketPath: string;
  staff?: boolean;
  settingsUrl?: string;
  socket?: (path: string) => SocketLike | null;
}) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [before, setBefore] = useState<number | null>(null);
  const [enabled, setEnabled] = useState(true);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    let first = true;
    const refresh = async () => {
      const res = await api<ChatHistory>(url);
      if (!active || !res.ok) return;
      setMessages((prev) => mergeMessages(first ? [] : prev, res.data.messages));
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

  async function older() {
    if (before === null) return;
    const res = await api<ChatHistory>(`${url}?before=${before}`);
    if (!res.ok) return;
    setMessages((prev) => mergeMessages(prev, res.data.messages));
    setBefore(res.data.next_before);
  }

  async function send(event: FormEvent) {
    event.preventDefault();
    if (!text.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const res = await api<ChatMessage>(url, {
        method: "POST",
        body: { text },
      });
      if (res.ok) {
        const sent = res.data;
        setMessages((prev) => mergeMessages(prev, [sent]));
        setText("");
        return;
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
              : t("chat.failed"),
      );
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: number) {
    setError(null);
    const res = await api(`${url}/${id}`, { method: "DELETE" });
    if (!res.ok) {
      setError(t("chat.moderationFailed"));
      return;
    }
    setMessages((prev) =>
      prev.map((m) => (m.id === id ? { ...m, deleted: true, text: "" } : m)),
    );
  }

  async function toggle() {
    if (!settingsUrl) return;
    setError(null);
    const res = await api<{ effective: { chat_enabled: boolean } }>(
      settingsUrl,
      { method: "PATCH", body: { chat_enabled: !enabled } },
    );
    if (!res.ok) {
      setError(t("chat.moderationFailed"));
      return;
    }
    setEnabled(res.data.effective.chat_enabled);
  }

  const canWrite = staff || enabled;
  return (
    <section
      className="chat card section-panel"
      aria-labelledby="chat-title"
    >
      <h2 id="chat-title">{t("chat.title")}</h2>
      {before !== null && (
        <button
          type="button"
          className="btn-secondary btn-sm"
          onClick={() => void older()}
        >
          {t("chat.older")}
        </button>
      )}
      {messages.length === 0 ? (
        <p className="muted">{t("chat.empty")}</p>
      ) : (
        <ol className="chat-log" aria-label={t("chat.log")}>
          {messages.map((m) => (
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
                  {m.author.role !== "student" && ` (${t("chat.instructor")})`}
                  {", "}
                  {showTime(m.created_at)}
                </span>
              </p>
              <p className={m.deleted ? "muted" : undefined}>
                {m.deleted ? t("chat.deleted") : m.text}
              </p>
              {staff && !m.deleted && (
                <button
                  type="button"
                  className="btn-danger btn-sm"
                  aria-label={t("chat.delete", { name: m.author.full_name })}
                  onClick={() => void remove(m.id)}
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
      {staff && settingsUrl && (
        <p>
          <button
            type="button"
            className="btn-secondary btn-sm"
            onClick={() => void toggle()}
          >
            {enabled ? t("chat.close") : t("chat.open")}
          </button>
        </p>
      )}
      {canWrite && (
        <form className="chat-form" onSubmit={(e) => void send(e)}>
          <label>
            {t("chat.label")}
            <textarea
              value={text}
              maxLength={TEXT_MAX}
              rows={2}
              onChange={(e) => setText(e.target.value)}
            />
          </label>
          <button
            type="submit"
            className="btn-primary"
            disabled={busy || !text.trim()}
          >
            {t("chat.send")}
          </button>
        </form>
      )}
      {error && (
        <p role="alert" className="alert alert-error">
          {error}
        </p>
      )}
    </section>
  );
}

/**
 * COM-01, SET-05: guruh chati paneli. Talaba — `/api/me/chat` va `ws/student`; o'qituvchi —
 * `/api/sections/{id}/chat` va `ws/sections/{id}/chat`. Xabar REST bilan yuboriladi, yangi xabarlar
 * WebSocket'dan (`chat.message`); ulanish bo'lmasa har POLL_MS da oxirgi sahifa. Matn React matni —
 * HTML talqin qilinmaydi. Chat yopiq bo'lsa talaba yoza olmaydi (server ham 403 qaytaradi).
 */
import { type FormEvent, useEffect, useState } from "react";
import { api } from "../api";
import { showTime } from "../datetime";
import { t } from "../i18n";
import {
  type ChatHistory,
  type ChatMessage,
  POLL_MS,
  TEXT_MAX,
  mergeMessages,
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

export default function ChatPanel({
  url,
  socketPath,
  staff = false,
  socket = openSocket,
}: {
  url: string;
  socketPath: string;
  staff?: boolean;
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
    let ws: SocketLike | null = null;
    let first = true;
    const refresh = async () => {
      const res = await api<ChatHistory>(url);
      if (!active || !res.ok) return;
      setMessages((prev) => mergeMessages(prev, res.data.messages));
      setEnabled(res.data.chat_enabled);
      if (first) setBefore(res.data.next_before);
      first = false;
    };
    const connect = () => {
      ws = socket(socketPath);
      if (!ws) return;
      ws.onmessage = (event) => {
        let data: { type?: string; message?: ChatMessage };
        try {
          data = JSON.parse(event.data) as typeof data;
        } catch {
          return;
        }
        const message = data.message;
        if (data.type !== "chat.message" || !message) return;
        setMessages((prev) => mergeMessages(prev, [message]));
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
    const res = await api<ChatMessage>(url, {
      method: "POST",
      body: { text },
    });
    setBusy(false);
    if (res.ok) {
      const sent = res.data;
      setMessages((prev) => mergeMessages(prev, [sent]));
      setText("");
      return;
    }
    const code = (res.data as { code?: string } | null)?.code;
    if (code === "chat_disabled") setEnabled(false);
    setError(
      res.status === 429
        ? t("chat.tooFast")
        : code === "chat_disabled"
          ? t("chat.disabled")
          : t("chat.failed"),
    );
  }

  const canWrite = staff || enabled;
  return (
    <section className="chat" aria-labelledby="chat-title">
      <h2 id="chat-title">{t("chat.title")}</h2>
      {before !== null && (
        <button type="button" onClick={() => void older()}>
          {t("chat.older")}
        </button>
      )}
      {messages.length === 0 ? (
        <p className="muted">{t("chat.empty")}</p>
      ) : (
        <ol className="chat-log" aria-label={t("chat.log")}>
          {messages.map((m) => (
            <li key={m.id}>
              <p className="muted">
                <strong>{m.author.full_name}</strong>
                {m.author.role !== "student" && ` (${t("chat.instructor")})`}
                {", "}
                {showTime(m.created_at)}
              </p>
              <p className={m.deleted ? "muted" : undefined}>
                {m.deleted ? t("chat.deleted") : m.text}
              </p>
            </li>
          ))}
        </ol>
      )}
      {!enabled && (
        <p role="status" className="muted">
          {staff ? t("chat.disabledStaff") : t("chat.disabled")}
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
          <button type="submit" disabled={busy || !text.trim()}>
            {t("chat.send")}
          </button>
        </form>
      )}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
    </section>
  );
}

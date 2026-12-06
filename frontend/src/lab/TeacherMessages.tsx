/**
 * MON-05: o'qituvchidan kelgan shaxsiy xabarlar (laboratoriya sahifasida). Manba — `GET /api/labs/{code}/messages`
 * (sahifa ochilganda va har HEARTBEAT_MS da), real vaqtda — `ws/student` dagi `monitor.message`.
 * Matn React matni sifatida ko'rsatiladi: HTML talqin qilinmaydi (XSS yo'q).
 */
import { useEffect, useState } from "react";
import { api } from "../api";
import { showTime } from "../datetime";
import { t } from "../i18n";
import { HEARTBEAT_MS } from "./activity";

export interface TeacherMessage {
  id: number;
  text: string;
  sender: string;
  created_at: string;
}

interface SocketLike {
  onopen?: (() => void) | null;
  onmessage: ((event: { data: string }) => void) | null;
  onclose?: (() => void) | null;
  close(): void;
}

function defaultSocket(): SocketLike | null {
  if (typeof WebSocket === "undefined") return null;
  const scheme = window.location.protocol === "https:" ? "wss" : "ws";
  return new WebSocket(
    `${scheme}://${window.location.host}/ws/student`,
  ) as unknown as SocketLike;
}

export default function TeacherMessages({
  code,
  socket = defaultSocket,
}: {
  code: string;
  socket?: () => SocketLike | null;
}) {
  const [messages, setMessages] = useState<TeacherMessage[]>([]);

  useEffect(() => {
    let active = true;
    const load = async () => {
      const res = await api<{ messages: TeacherMessage[] }>(
        `/api/labs/${encodeURIComponent(code)}/messages`,
      );
      if (active && res.ok) setMessages(res.data.messages);
    };
    void load();
    const timer = setInterval(() => void load(), HEARTBEAT_MS);
    let ws: SocketLike | null = null;
    let retry = 1000;
    let reconnectTimer: ReturnType<typeof setTimeout> | undefined;
    const connect = () => {
      if (!active) return;
      ws = socket();
      if (!ws) return;
      ws.onopen = () => {
        retry = 1000;
      };
      ws.onmessage = (event) => {
        let data: { type?: string; topic?: string; message?: TeacherMessage };
        try {
          data = JSON.parse(event.data) as typeof data;
        } catch {
          return;
        }
        const message = data.message;
        if (data.type !== "monitor.message" || data.topic !== code || !message)
          return;
        setMessages((prev) =>
          prev.some((m) => m.id === message.id) ? prev : [message, ...prev],
        );
      };
      ws.onclose = () => {
        ws = null;
        if (!active) return;
        reconnectTimer = setTimeout(connect, retry);
        retry = Math.min(retry * 2, 30_000);
      };
    };
    connect();
    return () => {
      active = false;
      clearInterval(timer);
      if (reconnectTimer !== undefined) clearTimeout(reconnectTimer);
      if (ws) {
        ws.onopen = null;
        ws.onmessage = null;
        ws.onclose = null;
        ws.close();
      }
    };
  }, [code, socket]);

  if (messages.length === 0) return null;
  return (
    <section
      className="teacher-messages"
      aria-labelledby="teacher-messages-title"
    >
      <h3 id="teacher-messages-title">{t("lab.messages.title")}</h3>
      <ul>
        {messages.map((m) => (
          <li key={m.id}>
            <p className="muted">
              {m.sender}, {showTime(m.created_at)}
            </p>
            <p>{m.text}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}

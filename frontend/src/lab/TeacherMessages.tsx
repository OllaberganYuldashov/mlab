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
import { subscribeStudentSocket } from "../ws/studentSocket";

export interface TeacherMessage {
  id: number;
  text: string;
  sender: string;
  created_at: string;
}

interface SocketLike {
  onmessage: ((event: { data: string }) => void) | null;
  close(): void;
}

export default function TeacherMessages({
  code,
  socket,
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
    const handle = (data: { type?: string; topic?: string; message?: TeacherMessage }) => {
      const message = data.message;
      if (data.type !== "monitor.message" || data.topic !== code || !message)
        return;
      setMessages((prev) =>
        prev.some((m) => m.id === message.id) ? prev : [message, ...prev],
      );
    };
    if (!socket) {
      const unsubscribe = subscribeStudentSocket((data) =>
        handle(data as { type?: string; topic?: string; message?: TeacherMessage }),
      );
      return () => {
        active = false;
        clearInterval(timer);
        unsubscribe();
      };
    }
    const ws = socket();
    if (ws)
      ws.onmessage = (event) => {
        let data: { type?: string; topic?: string; message?: TeacherMessage };
        try {
          data = JSON.parse(event.data) as typeof data;
        } catch {
          return;
        }
        handle(data);
      };
    return () => {
      active = false;
      clearInterval(timer);
      if (ws) {
        ws.onmessage = null;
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

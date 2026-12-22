/**
 * COM-07, COM-08, COM-09 (#606, #607): talabaning alohida "Chat" sahifasi — Telegram uslubi: chapda suhbatlar
 * (o'qilmaganlar, pin tepada, mute), o'ngda yozishma; keng ekranda ikki ustun, torida bitta.
 * Nazorat rejimidagi ochiq oyna bo'lsa `/api/me/next-window` orqali aniqlanib kod nusxalash yashiriladi.
 */
import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import ChatPanel from "../chat/ChatPanel";
import { t } from "../i18n";
import type { NextWindowData } from "../studentContinue";
import { subscribeStudentSocket } from "../ws/studentSocket";

export default function ChatPage() {
  const [proctored, setProctored] = useState(false);

  const loadWindows = useCallback(async () => {
    const res = await api<NextWindowData>("/api/me/next-window");
    if (res.ok && Array.isArray(res.data?.open)) {
      setProctored(res.data.open.some((w) => w.proctored));
    }
  }, []);

  useEffect(() => {
    let active = true;
    void (async () => {
      const res = await api<NextWindowData>("/api/me/next-window");
      if (active && res.ok && Array.isArray(res.data?.open)) {
        setProctored(res.data.open.some((w) => w.proctored));
      }
    })();
    const unsubscribe = subscribeStudentSocket((data) => {
      if (data.type === "window.changed") void loadWindows();
    });
    return () => {
      active = false;
      unsubscribe();
    };
  }, [loadWindows]);

  return (
    <main className="app chat-app">
      <Breadcrumbs
        items={[{ label: t("nav.home"), to: "/" }, { label: t("chat.pageTitle") }]}
      />
      <div className="section-header">
        <h1>{t("chat.pageTitle")}</h1>
      </div>
      <ChatPanel
        url="/api/me/chat"
        socketPath="/ws/student"
        recipientsUrl="/api/me/chat/recipients"
        proctored={proctored}
        threadState
        page
      />
    </main>
  );
}

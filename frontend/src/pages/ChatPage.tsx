/**
 * COM-07, COM-08 (#606): talabaning alohida "Chat" sahifasi — Telegram uslubi: chapda suhbatlar
 * (o'qilmaganlar, pin tepada, mute), o'ngda yozishma; keng ekranda ikki ustun, torida bitta.
 */
import Breadcrumbs from "../Breadcrumbs";
import ChatPanel from "../chat/ChatPanel";
import { t } from "../i18n";

export default function ChatPage() {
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
        threadState
        page
      />
    </main>
  );
}

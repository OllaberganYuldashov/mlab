/**
 * #582 (MON-10, J1): ulanish indikatori — yashil (jonli), sariq (qayta ulanmoqda / polling), qizil (uzilgan).
 * Holat matn va belgi bilan ham beriladi (faqat rang emas, NFR-13).
 */
import { useEffect, useState } from "react";
import { t } from "../i18n";
import { subscribeStudentSocket } from "../ws/studentSocket";
import {
  type ConnectionState,
  connectionState,
  useBrowserOnline,
} from "./connection";

const ICON: Record<ConnectionState, string> = {
  live: "●",
  reconnecting: "◐",
  offline: "○",
};

export default function ConnectionIndicator({
  state,
  detail,
}: {
  state: ConnectionState;
  detail?: string;
}) {
  return (
    <p role="status" className={`conn-indicator conn-${state}`}>
      <span aria-hidden="true" className="conn-icon">
        {ICON[state]}
      </span>{" "}
      {t(`conn.${state}`)}
      {detail && (
        <>
          <span aria-hidden="true"> — </span>
          <span className="conn-detail">{detail}</span>
        </>
      )}
    </p>
  );
}

/** Talaba sahifalari: umumiy `/ws/student` ulanishi holati. */
export function StudentConnection() {
  const [open, setOpen] = useState(false);
  const online = useBrowserOnline();
  useEffect(() => subscribeStudentSocket(() => undefined, setOpen), []);
  return <ConnectionIndicator state={connectionState(open, online)} />;
}

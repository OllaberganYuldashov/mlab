/** #582 (MON-10, J1): ulanish holati — WS ochiqmi va brauzer tarmoqdami. */
import { useEffect, useState } from "react";

export type ConnectionState = "live" | "reconnecting" | "offline";

/** Brauzer tarmog'i holati (`online`/`offline` hodisalari). */
export function useBrowserOnline(): boolean {
  const [online, setOnline] = useState(() => navigator.onLine !== false);
  useEffect(() => {
    const update = () => setOnline(navigator.onLine !== false);
    window.addEventListener("online", update);
    window.addEventListener("offline", update);
    return () => {
      window.removeEventListener("online", update);
      window.removeEventListener("offline", update);
    };
  }, []);
  return online;
}

export function connectionState(
  socketOpen: boolean,
  online: boolean,
): ConnectionState {
  if (!online) return "offline";
  return socketOpen ? "live" : "reconnecting";
}

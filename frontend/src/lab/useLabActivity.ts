/** MON-06, INT-05 (#767): laboratoriyadagi faollik — heartbeat, qadam, xato va nazoratda tab almashtirish. */
import { useCallback, useEffect, useRef } from "react";
import { Activity, HEARTBEAT_MS } from "./activity";
import { reportTabHidden } from "./paste";

export function useLabActivity(code: string, enabled: boolean, proctored: boolean) {
  // MON-06: o'qituvchi paneli uchun faollik — heartbeat, qadam, xato (xatosi laboratoriyani buzmaydi).
  const activity = useRef<Activity | null>(null);
  useEffect(() => {
    if (!enabled) return;
    const tracker = new Activity(code);
    activity.current = tracker;
    tracker.start();
    const timer = setInterval(() => tracker.tick(), HEARTBEAT_MS);
    return () => {
      clearInterval(timer);
      tracker.stop();
      activity.current = null;
    };
  }, [code, enabled]);
  const onStep = useCallback((key: string) => activity.current?.step(key), []);
  const onRunError = useCallback(
    (error: string) => activity.current?.error(error),
    [],
  );
  const onRunOk = useCallback(() => activity.current?.ok(), []);

  // INT-05, ACC-09: nazorat rejimida boshqa tab yoki oynaga o'tish qayd qilinadi (server ham tekshiradi).
  useEffect(() => {
    if (!enabled || !proctored) return;
    const onVisibility = () => {
      if (document.visibilityState === "hidden") reportTabHidden(code);
    };
    document.addEventListener("visibilitychange", onVisibility);
    return () => document.removeEventListener("visibilitychange", onVisibility);
  }, [code, enabled, proctored]);

  return { onStep, onRunError, onRunOk };
}

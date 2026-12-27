/** UI-10 (#767): laboratoriya panellari — topshiriq paneli kengligi, ikkala panelni yig'ish holati. */
import { type PointerEvent as ReactPointerEvent, useCallback, useEffect, useRef, useState } from "react";
import { TASK_COLLAPSED_KEY, TUTOR_COLLAPSED_KEY } from "../storageKeys";

export const TASK_MIN_WIDTH = 220;
export const TASK_MAX_WIDTH = 520;

const clampWidth = (width: number) =>
  Math.max(TASK_MIN_WIDTH, Math.min(TASK_MAX_WIDTH, width));

function readFlag(key: string): boolean {
  try {
    return window.localStorage.getItem(key) === "1";
  } catch {
    return false;
  }
}

function writeFlag(key: string, value: boolean): void {
  try {
    window.localStorage.setItem(key, value ? "1" : "0");
  } catch {
    // localStorage cheklangan muhitda jim o'tamiz.
  }
}

function useCollapsed(key: string) {
  const [collapsed, setCollapsed] = useState(() => readFlag(key));
  const update = useCallback(
    (next: boolean) => {
      setCollapsed(next);
      writeFlag(key, next);
    },
    [key],
  );
  return [collapsed, update] as const;
}

export function useLabPanels() {
  const [taskWidth, setTaskWidth] = useState(290);
  const [taskCollapsed, setTaskCollapsed] = useCollapsed(TASK_COLLAPSED_KEY);
  const [tutorCollapsed, setTutorCollapsed] = useCollapsed(TUTOR_COLLAPSED_KEY);

  const resizeCleanupRef = useRef<(() => void) | null>(null);
  useEffect(() => () => resizeCleanupRef.current?.(), []);

  function startResize(event: ReactPointerEvent<HTMLDivElement>) {
    resizeCleanupRef.current?.();
    const startX = event.clientX;
    const startW = taskWidth;
    const onMove = (e: PointerEvent) => {
      setTaskWidth(clampWidth(startW + (e.clientX - startX)));
    };
    const cleanup = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", cleanup);
      if (resizeCleanupRef.current === cleanup) {
        resizeCleanupRef.current = null;
      }
    };
    resizeCleanupRef.current = cleanup;
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", cleanup);
  }

  return {
    taskWidth,
    growTask: (delta: number) => setTaskWidth((w) => clampWidth(w + delta)),
    startResize,
    taskCollapsed,
    toggleTask: () => setTaskCollapsed(!taskCollapsed),
    /** "Tekshirish" va "Topshirish" natijasi chap panelda — yig'ilgan bo'lsa ochiladi. */
    openTask: () => {
      if (taskCollapsed) setTaskCollapsed(false);
    },
    tutorCollapsed,
    toggleTutor: () => setTutorCollapsed(!tutorCollapsed),
  };
}

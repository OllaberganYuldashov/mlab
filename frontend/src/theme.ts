/** Mavzu boshqaruvi (UI-02b, #262; NFR-13, NFR-15): Tizim / Yorug' (A) / Qorong'i (C) rejimi. */

import { THEME_STORAGE_KEY } from "./storageKeys";

export { THEME_STORAGE_KEY };

export type ThemeMode = "system" | "light" | "dark";

type Listener = (dark: boolean) => void;
const listeners = new Set<Listener>();

function prefersDark(): boolean {
  return (
    typeof window !== "undefined" &&
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-color-scheme: dark)").matches
  );
}

export function isDarkActive(mode?: ThemeMode): boolean {
  const effective = mode ?? currentThemeFromDom();
  if (effective === "dark") return true;
  if (effective === "light") return false;
  return prefersDark();
}

function currentThemeFromDom(): ThemeMode {
  if (typeof document === "undefined") return "system";
  const value = document.documentElement.dataset.theme;
  if (value === "dark" || value === "light") return value;
  return "system";
}

function notify(): void {
  const dark = isDarkActive();
  for (const fn of listeners) fn(dark);
}

export function readTheme(): ThemeMode {
  try {
    const saved = window.localStorage.getItem(THEME_STORAGE_KEY);
    if (saved === "dark" || saved === "light" || saved === "system") return saved;
  } catch {
    // Yopiq rejimda localStorage bloklangan bo'lsa default: tizim.
  }
  return "system";
}

export function applyTheme(mode: ThemeMode): void {
  if (typeof document !== "undefined") {
    if (mode === "system") delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = mode;
  }
  notify();
}

export function saveTheme(mode: ThemeMode): void {
  try {
    window.localStorage.setItem(THEME_STORAGE_KEY, mode);
  } catch {
    // Saqlash bloklangan bo'lsa ham joriy sessiyada mavzu ishlaydi.
  }
  applyTheme(mode);
}

export function subscribeTheme(listener: Listener): () => void {
  listeners.add(listener);
  let mq: MediaQueryList | null = null;
  const onMedia = () => listener(isDarkActive());
  if (typeof window !== "undefined" && typeof window.matchMedia === "function") {
    mq = window.matchMedia("(prefers-color-scheme: dark)");
    mq.addEventListener?.("change", onMedia);
  }
  return () => {
    listeners.delete(listener);
    mq?.removeEventListener?.("change", onMedia);
  };
}

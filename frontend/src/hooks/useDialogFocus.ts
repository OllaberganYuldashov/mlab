/** NFR-13 (#586): modal dialog uchun umumiy focus trap va yopilganda fokusni qaytarish hook'i. */
import { type RefObject, useEffect, useRef } from "react";

const FOCUSABLE_SELECTOR = [
  "a[href]",
  "area[href]",
  "button:not([disabled])",
  'input:not([disabled]):not([type="hidden"])',
  "select:not([disabled])",
  "textarea:not([disabled])",
  "iframe",
  '[contenteditable]:not([contenteditable="false"])',
  '[tabindex]:not([tabindex="-1"])',
].join(", ");

function getFocusable(container: HTMLElement | null): HTMLElement[] {
  if (!container) return [];
  return Array.from(container.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)).filter(
    (el) => !el.closest("[hidden]") && !el.closest('[aria-hidden="true"]'),
  );
}

export interface UseDialogFocusOptions {
  /** Dialog ochiq yoki yo'qligi. Standart: `true`. */
  open?: boolean;
  /** `Escape` bosilganda chaqiriladi; `undefined` bo'lsa `Escape` yopmaydi (masalan, saqlash jarayonida). */
  onClose?: (() => void) | undefined;
  /** Yopilganda fokus qaytadigan element (berilmasa ochilish paytidagi `document.activeElement`). */
  returnFocusTo?: RefObject<HTMLElement | null>;
}

/**
 * Modal dialog fokusini boshqaradi:
 * 1. Ochilganda fokusni dialog ichidagi birinchi fokuslanuvchi elementga (yoki dialogning o'ziga) ko'chiradi.
 * 2. `Tab` va `Shift+Tab` ni dialog ichida sikl bilan ushlab turadi.
 * 3. `Escape` bosilganda `onClose` ni chaqiradi.
 * 4. Yopilganda (yoki unmount bo'lganda) fokusni ochgan elementga qaytaradi.
 */
export function useDialogFocus(
  dialogRef: RefObject<HTMLElement | null>,
  { open = true, onClose, returnFocusTo }: UseDialogFocusOptions = {},
): void {
  const onCloseRef = useRef(onClose);
  useEffect(() => {
    onCloseRef.current = onClose;
  }, [onClose]);

  useEffect(() => {
    if (!open) return;
    const opener =
      returnFocusTo?.current ??
      (document.activeElement instanceof HTMLElement ? document.activeElement : null);
    const dialog = dialogRef.current;

    const initialItems = getFocusable(dialog);
    if (initialItems.length > 0) {
      initialItems[0]?.focus();
    } else if (dialog && dialog.tabIndex >= -1) {
      dialog.focus();
    }

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        if (onCloseRef.current) {
          event.preventDefault();
          onCloseRef.current();
        }
        return;
      }
      if (event.key !== "Tab") return;

      const currentDialog = dialogRef.current;
      const items = getFocusable(currentDialog);
      if (items.length === 0) {
        event.preventDefault();
        return;
      }
      const first = items[0];
      const last = items[items.length - 1];
      const active = document.activeElement;
      const inside = currentDialog?.contains(active) ?? false;

      if (event.shiftKey) {
        if (active === first || !inside) {
          event.preventDefault();
          last?.focus();
        }
      } else if (active === last || !inside) {
        event.preventDefault();
        first?.focus();
      }
    };

    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      if (opener && opener.isConnected) {
        opener.focus();
      }
    };
  }, [open, dialogRef, returnFocusTo]);
}

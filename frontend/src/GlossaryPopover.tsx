/** CNT-02 (#357): ma'ruza ichidagi glossariy atamasi va qalqib chiquvchi ta'rif oynasi (popover). */
import { useCallback, useEffect, useId, useLayoutEffect, useRef, useState } from "react";
import type { GlossaryTerm } from "./glossary";
import { t } from "./i18n";
import { Link } from "./Link";

interface Coords {
  top: number;
  left: number;
}

const VIEWPORT_MARGIN = 12;
const TRIGGER_GAP = 6;

export function GlossaryPopover({
  label,
  entry,
}: {
  label: string;
  entry: GlossaryTerm;
}) {
  const [open, setOpen] = useState(false);
  const [coords, setCoords] = useState<Coords | null>(null);
  const wrapRef = useRef<HTMLSpanElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const popoverRef = useRef<HTMLSpanElement>(null);
  const dialogId = useId();

  const updatePosition = useCallback(() => {
    const trigger = triggerRef.current;
    const popover = popoverRef.current;
    if (!trigger || !popover) return;
    const tRect = trigger.getBoundingClientRect();
    const pRect = popover.getBoundingClientRect();
    const vw = window.innerWidth || document.documentElement.clientWidth || 375;
    const vh = window.innerHeight || document.documentElement.clientHeight || 667;
    const width = pRect.width || Math.min(352, vw - VIEWPORT_MARGIN * 2);
    const height = pRect.height || 160;

    const maxLeft = Math.max(VIEWPORT_MARGIN, vw - VIEWPORT_MARGIN - width);
    const left = Math.min(Math.max(VIEWPORT_MARGIN, tRect.left), maxLeft);

    const below = tRect.bottom + TRIGGER_GAP;
    const above = tRect.top - TRIGGER_GAP - height;
    const rawTop = below + height <= vh - VIEWPORT_MARGIN || above < VIEWPORT_MARGIN ? below : above;
    const maxTop = Math.max(VIEWPORT_MARGIN, vh - VIEWPORT_MARGIN - height);
    const top = Math.min(Math.max(VIEWPORT_MARGIN, rawTop), maxTop);
    setCoords({ top: Math.round(top), left: Math.round(left) });
  }, []);

  const closePopover = useCallback((restoreFocus: boolean) => {
    setOpen(false);
    setCoords(null);
    if (restoreFocus) triggerRef.current?.focus();
  }, []);

  useLayoutEffect(() => {
    if (open) updatePosition();
  }, [open, updatePosition]);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.stopPropagation();
        closePopover(true);
      }
    };
    const onPointerDown = (event: MouseEvent) => {
      if (wrapRef.current && !wrapRef.current.contains(event.target as Node)) {
        closePopover(false);
      }
    };
    window.addEventListener("resize", updatePosition);
    window.addEventListener("scroll", updatePosition, true);
    document.addEventListener("keydown", onKeyDown);
    document.addEventListener("mousedown", onPointerDown);
    return () => {
      window.removeEventListener("resize", updatePosition);
      window.removeEventListener("scroll", updatePosition, true);
      document.removeEventListener("keydown", onKeyDown);
      document.removeEventListener("mousedown", onPointerDown);
    };
  }, [open, updatePosition, closePopover]);

  return (
    <span className="glossary-wrap" ref={wrapRef}>
      <button
        ref={triggerRef}
        type="button"
        className="glossary-link"
        aria-expanded={open}
        aria-haspopup="dialog"
        aria-controls={open ? dialogId : undefined}
        onClick={() => (open ? closePopover(false) : setOpen(true))}
      >
        {label}
      </button>
      {open && (
        <span
          ref={popoverRef}
          id={dialogId}
          role="dialog"
          aria-label={entry.term}
          className="glossary-popover"
          style={
            coords
              ? { top: `${coords.top}px`, left: `${coords.left}px` }
              : { top: "0px", left: "0px", visibility: "hidden" }
          }
        >
          <span className="glossary-popover-head">
            <strong className="glossary-popover-title">{entry.term}</strong>
            <button
              type="button"
              className="glossary-popover-close"
              aria-label={t("glossary.close")}
              onClick={() => closePopover(true)}
            >
              ×
            </button>
          </span>
          <span className="glossary-popover-def">{entry.definition}</span>
          {entry.example && (
            <span className="glossary-popover-example">
              <strong>{t("glossary.example")}:</strong> {entry.example}
            </span>
          )}
          {entry.topics.length > 0 && (
            <span className="glossary-popover-topics">
              {entry.topics.map((code) => (
                <Link
                  key={code}
                  to={`/topics/${code}`}
                  className="glossary-topic-chip"
                  onClick={() => closePopover(false)}
                >
                  {code}
                </Link>
              ))}
            </span>
          )}
          <span className="glossary-popover-foot">
            <Link to="/glossary" onClick={() => closePopover(false)}>
              {t("glossary.openFull")}
            </Link>
          </span>
        </span>
      )}
    </span>
  );
}

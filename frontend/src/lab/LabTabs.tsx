/** UI-10 (#767): chap paneldagi tab'lar qatori — topshiriq, izohlar, urinishlar (klaviatura bilan ham). */
import type { KeyboardEvent } from "react";
import { t } from "../i18n";

export type LeftTab = "task" | "comments" | "attempts";
const LEFT_TABS: readonly LeftTab[] = ["task", "comments", "attempts"];
const PREVIEW_TABS: readonly LeftTab[] = ["task", "attempts"];

export default function LabTabs({
  active,
  onSelect,
  attempts,
  preview = false,
}: {
  active: LeftTab;
  onSelect: (tab: LeftTab) => void;
  attempts: number;
  preview?: boolean;
}) {
  const visibleTabs = preview ? PREVIEW_TABS : LEFT_TABS;

  function onTabKeyDown(event: KeyboardEvent<HTMLButtonElement>, current: LeftTab) {
    const idx = visibleTabs.indexOf(current);
    let nextIdx = -1;
    if (event.key === "ArrowRight") nextIdx = (idx + 1) % visibleTabs.length;
    else if (event.key === "ArrowLeft")
      nextIdx = (idx - 1 + visibleTabs.length) % visibleTabs.length;
    else if (event.key === "Home") nextIdx = 0;
    else if (event.key === "End") nextIdx = visibleTabs.length - 1;
    if (nextIdx === -1) return;
    event.preventDefault();
    const nextTab = visibleTabs[nextIdx];
    if (!nextTab) return;
    onSelect(nextTab);
    document.getElementById(`lab-tab-${nextTab}`)?.focus();
  }

  return (
    <div className="lab-pane-tabs" role="tablist" aria-label={t("lab.tabs.label")}>
      {visibleTabs.map((tab) => (
        <button
          key={tab}
          type="button"
          role="tab"
          id={`lab-tab-${tab}`}
          aria-controls={`lab-tabpanel-${tab}`}
          aria-selected={active === tab}
          tabIndex={active === tab ? 0 : -1}
          className="lab-pane-tab"
          onClick={() => onSelect(tab)}
          onKeyDown={(e) => onTabKeyDown(e, tab)}
        >
          {tab === "attempts" ? (
            <>
              <span>{t("lab.tabs.attempts")}</span>
              {attempts > 0 && <span className="tab-count">{attempts}</span>}
            </>
          ) : (
            t(`lab.tabs.${tab}`)
          )}
        </button>
      ))}
    </div>
  );
}

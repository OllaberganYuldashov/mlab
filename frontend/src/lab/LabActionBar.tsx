/**
 * D-01, D-19 (#580; LAB-01, LAB-05, LAB-07, NFR-12):
 * Notebook tepasidagi sticky amallar paneli — 4 ta asosiy amal
 * (Hammasini ishga tushirish, Tekshirish, Topshirish, Yordam), avtosaqlash vaqti
 * hamda Python muhiti holati indikatori (`loading` / `ready` / `busy`).
 */
import type { ReactNode } from "react";
import { t } from "../i18n";
import type { KernelStatus } from "./useKernelStatus";

export interface LabActionBarProps {
  /** ▶ Hammasini ishga tushirish */
  onRunAll: () => void;
  running: boolean;
  /** ■ To'xtatish (katak bajarilayotganda) */
  onStop: () => void;
  /** ↻ Muhitni qayta ishga tushirish */
  onRestart: () => void;
  /** ✓ Tekshirish (topshiriqda ko'rinadigan testlar bo'lsa) */
  onCheck?: () => void;
  checking?: boolean;
  /** 📤 Topshirish (topshiriq mavjud bo'lsa) */
  onSubmit?: () => void;
  submitting?: boolean;
  /** ✋ Yordam so'rash tugmasi (inline) */
  helpSlot?: ReactNode;
  /** Avtosaqlash indikatori (`SaveIndicator`) */
  saveIndicator?: ReactNode;
  /** D-19: Python kernel holati (`loading` / `ready` / `busy`) */
  kernelStatus: KernelStatus;
  /** Panel ostidagi qo'shimcha holat banneri (masalan, yordam navbati) */
  banner?: ReactNode;
}

export default function LabActionBar({
  onRunAll,
  running,
  onStop,
  onRestart,
  onCheck,
  checking = false,
  onSubmit,
  submitting = false,
  helpSlot,
  saveIndicator,
  kernelStatus,
  banner,
}: LabActionBarProps) {
  const hasSubmit = typeof onSubmit === "function";
  return (
    <div className="lab-sticky-wrap">
      <div
        className="lab-sticky-bar"
        role="toolbar"
        aria-label={t("lab.actions.toolbar")}
      >
        <div className="lab-sticky-group">
          <button
            type="button"
            className={`${hasSubmit ? "btn-secondary" : "btn-primary"} btn-sm`}
            disabled={running}
            onClick={onRunAll}
          >
            {t("lab.runAll")}
          </button>
          {onCheck && (
            <button
              type="button"
              className="btn-secondary btn-sm lab-btn-check"
              disabled={checking}
              onClick={onCheck}
            >
              {t("lab.check.button")}
            </button>
          )}
          {onSubmit && (
            <button
              type="button"
              className="btn-primary btn-sm"
              disabled={submitting}
              onClick={onSubmit}
            >
              {t("lab.submit.button")}
            </button>
          )}
          {running && (
            <button
              type="button"
              className="btn-danger btn-sm"
              onClick={onStop}
            >
              {t("lab.stop")}
            </button>
          )}
          <button
            type="button"
            className="btn-secondary btn-sm"
            onClick={onRestart}
          >
            {t("lab.restart")}
          </button>
        </div>
        <div className="lab-sticky-meta">
          {helpSlot}
          {saveIndicator && (
            <span className="save-status-inline" aria-live="polite">
              {saveIndicator}
            </span>
          )}
          <span
            className="kernel-status"
            data-testid="kernel-status"
            data-kernel-state={kernelStatus}
            role="status"
            aria-live="polite"
          >
            <span className="kernel-dot" aria-hidden="true" />
            <span>{t(`lab.kernel.${kernelStatus}`)}</span>
          </span>
        </div>
      </div>
      {banner}
    </div>
  );
}

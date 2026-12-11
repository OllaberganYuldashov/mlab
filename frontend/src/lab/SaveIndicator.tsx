/** Avtosaqlash holati indikatori (LAB-04, LAB-05). */
import { showTime } from "../datetime";
import { t } from "../i18n";
import type { SaveStatus } from "./autosave";

export function SaveIndicator({
  status,
  onResolve,
}: {
  status: SaveStatus;
  onResolve: (keepMine: boolean) => void;
}) {
  switch (status.kind) {
    case "idle":
      return null;
    case "saving":
      return <span className="muted">{t("save.saving")}</span>;
    case "saved":
      return (
        <span className="muted">
          {t("save.saved", { time: showTime(status.at) })}
        </span>
      );
    case "offline":
      return (
        <span role="status" className="error">
          {t("save.offline")}
        </span>
      );
    case "closed":
      return (
        <span role="alert" className="error">
          {t("save.closed")}
        </span>
      );
    case "error":
      return (
        <span role="alert" className="error">
          {t(status.invalidText ? "save.invalidText" : "save.error")}
        </span>
      );
    case "conflict":
      return (
        <span role="alert" className="error">
          {t("save.conflict")}{" "}
          <button type="button" onClick={() => onResolve(true)}>
            {t("save.keepMine")}
          </button>{" "}
          <button type="button" onClick={() => onResolve(false)}>
            {t("save.useServer")}
          </button>
        </span>
      );
  }
}

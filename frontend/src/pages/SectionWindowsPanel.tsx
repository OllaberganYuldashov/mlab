import {
  type FormEvent,
  type RefObject,
  useCallback,
  useEffect,
  useId,
  useRef,
  useState,
} from "react";
import { api, type ApiSchema } from "../api";
import ConfirmDialog from "../ConfirmDialog";
import { showTime } from "../datetime";
import { useDialogFocus } from "../hooks/useDialogFocus";
import { t } from "../i18n";
import { Link } from "../Link";
import { errorText } from "./errorText";
import { Deadlines, WeeklyPlan } from "./SectionSchedule";
import { isoToTashkentLocal, tashkentLocalToIso } from "./tashkentTime";

/** `AccessWindowRow.topic` va `state` OpenAPI'da umumiy `Record<string, unknown>` — shu yerda toraytiriladi. */
type Row = Omit<ApiSchema<"AccessWindowRow">, "topic" | "state"> & {
  topic: Pick<ApiSchema<"TopicBrief">, "code" | "title" | "order">;
  state: ApiSchema<"LabState">;
};

type DialogMode = "closed" | "open_now" | "scheduled";

const DEFAULT_OPEN_MINUTES = "90";
const MAX_OPEN_MINUTES = 7 * 24 * 60;

function initialMode(row: Row): DialogMode {
  if (row.state.status === "open") return "open_now";
  if (row.state.status === "upcoming") return "scheduled";
  return "closed";
}

function stateText(row: Row): string {
  const s = row.state;
  if (s.status === "open")
    return s.closes_at
      ? `${t("windows.open")} · ${t("windows.until", { time: showTime(s.closes_at) })}`
      : t("windows.open");
  if (s.status === "upcoming")
    return `${t("windows.scheduled")} · ${t("windows.upcoming", { time: showTime(s.opens_at) })}`;
  return t("windows.closed");
}

function WindowConfigureDialog({
  sectionId,
  row,
  returnFocusTo,
  onRequestClose,
  onSaved,
  onClose,
}: {
  sectionId: number;
  row: Row;
  returnFocusTo: RefObject<HTMLElement | null>;
  onRequestClose: (row: Row) => void;
  onSaved: () => void;
  onClose: () => void;
}) {
  const [mode, setMode] = useState<DialogMode>(() => initialMode(row));
  const [minutes, setMinutes] = useState(DEFAULT_OPEN_MINUTES);
  const [opensAt, setOpensAt] = useState(() =>
    isoToTashkentLocal(row.state.opens_at),
  );
  const [closesAt, setClosesAt] = useState(() =>
    isoToTashkentLocal(row.state.closes_at),
  );
  const [proctored, setProctored] = useState(row.proctored);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const busyRef = useRef(false);
  const dialogRef = useRef<HTMLDivElement>(null);

  const titleId = useId();
  const minutesId = useId();
  const opensId = useId();
  const closesId = useId();
  const proctoredId = useId();

  useDialogFocus(dialogRef, {
    open: true,
    onClose: busy ? undefined : onClose,
    returnFocusTo,
  });

  async function submitRequest(path: string, method: string, body: unknown) {
    if (busyRef.current) return;
    busyRef.current = true;
    setBusy(true);
    try {
      const result = await api(
        `/api/sections/${sectionId}/windows/${row.topic.code}${path}`,
        { method, body },
      );
      if (result.ok) {
        onSaved();
      } else {
        setFormError(errorText(result.data));
      }
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (busyRef.current) return;
    setFormError(null);

    if (mode === "closed") {
      if (row.state.status === "closed") {
        onClose();
      } else {
        onRequestClose(row);
      }
      return;
    }

    if (mode === "open_now") {
      const trimmed = minutes.trim();
      const body: ApiSchema<"OpenNowRequest"> = { proctored };
      if (trimmed) {
        const parsed = Number(trimmed);
        if (
          !/^\d+$/.test(trimmed) ||
          !Number.isInteger(parsed) ||
          parsed < 1 ||
          parsed > MAX_OPEN_MINUTES
        ) {
          setFormError(t("windows.dialog.minutesError"));
          return;
        }
        body.minutes = parsed;
      }
      void submitRequest("/open-now", "POST", body);
      return;
    }

    const opensIso = tashkentLocalToIso(opensAt);
    const closesIso = tashkentLocalToIso(closesAt);
    if (!opensIso || !closesIso) {
      setFormError(t("windows.dialog.scheduleRequiredError"));
      return;
    }
    if (Date.parse(closesIso) <= Date.parse(opensIso)) {
      setFormError(t("windows.dialog.scheduleOrderError"));
      return;
    }
    const body: ApiSchema<"WindowPutRequest"> = {
      mode: "scheduled",
      opens_at: opensIso,
      closes_at: closesIso,
      proctored,
    };
    void submitRequest("", "PUT", body);
  }

  return (
    <div
      className="confirm-backdrop"
      onClick={(event) => {
        if (event.target === event.currentTarget && !busy) onClose();
      }}
    >
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className="card confirm-dialog window-config-dialog"
      >
        <h3 id={titleId}>
          {t("windows.dialog.title", {
            code: row.topic.code,
            title: row.topic.title,
          })}
        </h3>
        <form onSubmit={handleSubmit} noValidate>
          <fieldset className="window-mode-group" disabled={busy}>
            <legend>{t("windows.dialog.modeLegend")}</legend>
            <label className="window-mode-option">
              <input
                type="radio"
                name="window-mode"
                value="closed"
                checked={mode === "closed"}
                onChange={() => {
                  setMode("closed");
                  setFormError(null);
                }}
              />
              <span>{t("windows.closed")}</span>
            </label>
            <label className="window-mode-option">
              <input
                type="radio"
                name="window-mode"
                value="open_now"
                checked={mode === "open_now"}
                onChange={() => {
                  setMode("open_now");
                  setFormError(null);
                }}
              />
              <span>{t("windows.openNow")}</span>
            </label>
            <label className="window-mode-option">
              <input
                type="radio"
                name="window-mode"
                value="scheduled"
                checked={mode === "scheduled"}
                onChange={() => {
                  setMode("scheduled");
                  setFormError(null);
                }}
              />
              <span>{t("windows.schedule")}</span>
            </label>
          </fieldset>

          {mode === "closed" && row.state.status !== "closed" && (
            <p className="field-hint">{t("windows.dialog.closeHint")}</p>
          )}

          {mode === "open_now" && (
            <div className="field">
              <label htmlFor={minutesId}>
                {t("windows.dialog.minutesLabel")}
              </label>
              <input
                id={minutesId}
                type="number"
                min={1}
                max={MAX_OPEN_MINUTES}
                inputMode="numeric"
                value={minutes}
                disabled={busy}
                onChange={(e) => setMinutes(e.target.value)}
              />
              <span className="field-hint">
                {t("windows.dialog.minutesHint")}
              </span>
            </div>
          )}

          {mode === "scheduled" && (
            <div className="window-schedule-fields">
              <div className="field">
                <label htmlFor={opensId}>
                  {t("windows.dialog.opensAtLabel")}
                </label>
                <input
                  id={opensId}
                  type="datetime-local"
                  value={opensAt}
                  disabled={busy}
                  onChange={(e) => setOpensAt(e.target.value)}
                />
              </div>
              <div className="field">
                <label htmlFor={closesId}>
                  {t("windows.dialog.closesAtLabel")}
                </label>
                <input
                  id={closesId}
                  type="datetime-local"
                  value={closesAt}
                  disabled={busy}
                  onChange={(e) => setClosesAt(e.target.value)}
                />
              </div>
              <p className="field-hint">{t("windows.dialog.timezoneHint")}</p>
            </div>
          )}

          {mode !== "closed" && (
            <div className="window-proctored-box">
              <label className="checkbox-row" htmlFor={proctoredId}>
                <input
                  id={proctoredId}
                  type="checkbox"
                  checked={proctored}
                  disabled={busy}
                  onChange={(e) => setProctored(e.target.checked)}
                />
                <span>{t("windows.proctored")}</span>
              </label>
              <p className="field-hint">{t("windows.dialog.proctoredHint")}</p>
            </div>
          )}

          {formError && (
            <p role="alert" className="alert alert-error">
              {formError}
            </p>
          )}

          <div className="links window-dialog-actions">
            <button type="submit" className="btn-primary" disabled={busy}>
              {busy ? t("windows.dialog.saving") : t("windows.dialog.save")}
            </button>
            <button
              type="button"
              className="btn-secondary"
              disabled={busy}
              onClick={onClose}
            >
              {t("windows.dialog.cancel")}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

function WindowRow({
  sectionId,
  row,
  disabled,
  onConfigure,
}: {
  sectionId: number;
  row: Row;
  disabled: boolean;
  onConfigure: (row: Row, trigger: HTMLElement) => void;
}) {
  const code = row.topic.code;
  const badgeClass =
    row.state.status === "open"
      ? "badge badge-open"
      : row.state.status === "upcoming"
        ? "badge badge-warn"
        : "badge badge-idle";

  return (
    <tr>
      <th scope="row">
        {row.topic.code} {row.topic.title}
      </th>
      <td>
        <span className="window-state-badges">
          <span className={badgeClass}>{stateText(row)}</span>
          {row.proctored && (
            <span className="badge badge-info">
              {t("windows.proctoredBadge")}
            </span>
          )}
        </span>
      </td>
      <td>
        <button
          type="button"
          className="btn-secondary btn-sm"
          disabled={disabled}
          onClick={(e) => onConfigure(row, e.currentTarget)}
        >
          {t("windows.configure")}
        </button>
      </td>
      <td>
        <div className="links window-preview-actions">
          <Link
            className="btn btn-secondary btn-sm"
            to={`/sections/${sectionId}/preview/labs/${code}`}
            aria-label={t("preview.windowLabAria", { code })}
          >
            {t("preview.windowLab")}
          </Link>
          <Link
            className="btn btn-secondary btn-sm"
            to={`/sections/${sectionId}/preview/topics/${code}/quiz`}
            aria-label={t("preview.windowQuizAria", { code })}
          >
            {t("preview.windowQuiz")}
          </Link>
        </div>
      </td>
    </tr>
  );
}

/** ACC-03, ACC-04, ACC-09, ACC-10, NFR-12 (#585, #605): mavzular bo'yicha oynalar, haftalik jadval va mustaqil muddatlar. */
export default function SectionWindowsPanel({
  sectionId,
}: {
  sectionId: number;
}) {
  const [rows, setRows] = useState<Row[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [version, setVersion] = useState(0);
  const [configuring, setConfiguring] = useState<Row | null>(null);
  const [pendingClose, setPendingClose] = useState<Row | null>(null);
  const [closingBusy, setClosingBusy] = useState(false);
  const closingRef = useRef(false);
  const triggerRef = useRef<HTMLElement | null>(null);
  const reload = useCallback(() => setVersion((v) => v + 1), []);

  useEffect(() => {
    let active = true;
    void (async () => {
      const result = await api<
        Omit<ApiSchema<"AccessWindowList">, "windows"> & { windows: Row[] }
      >(`/api/sections/${sectionId}/windows`);
      if (!active) return;
      if (result.ok) setRows(result.data.windows);
      else setError(t("common.unexpectedError"));
    })();
    return () => {
      active = false;
    };
  }, [sectionId, version]);

  async function confirmClose() {
    if (!pendingClose || closingRef.current) return;
    closingRef.current = true;
    setClosingBusy(true);
    const target = pendingClose;
    try {
      const result = await api(
        `/api/sections/${sectionId}/windows/${target.topic.code}/close`,
        { method: "POST" },
      );
      if (result.ok) {
        setError(null);
        reload();
      } else {
        setError(errorText(result.data));
      }
    } finally {
      closingRef.current = false;
      setClosingBusy(false);
      setPendingClose(null);
    }
  }

  return (
    <section className="card section-panel" aria-labelledby="windows-title">
      <h2 id="windows-title">{t("windows.title")}</h2>
      {rows && rows.length === 0 && (
        <p className="status">{t("windows.empty")}</p>
      )}
      {rows && rows.length > 0 && (
        <div className="scroll-x compact-table-wrap">
          <table className="table table-compact">
            <thead>
              <tr>
                <th scope="col">{t("windows.col.topic")}</th>
                <th scope="col">{t("windows.col.state")}</th>
                <th scope="col">{t("windows.col.actions")}</th>
                <th scope="col">{t("preview.cta")}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <WindowRow
                  key={row.topic.code}
                  sectionId={sectionId}
                  row={row}
                  disabled={closingBusy}
                  onConfigure={(target, trigger) => {
                    triggerRef.current = trigger;
                    setError(null);
                    setConfiguring(target);
                  }}
                />
              ))}
            </tbody>
          </table>
        </div>
      )}
      {configuring && (
        <WindowConfigureDialog
          key={configuring.topic.code}
          sectionId={sectionId}
          row={configuring}
          returnFocusTo={triggerRef}
          onRequestClose={(target) => {
            setConfiguring(null);
            setPendingClose(target);
          }}
          onSaved={() => {
            setConfiguring(null);
            setError(null);
            reload();
          }}
          onClose={() => setConfiguring(null)}
        />
      )}
      <ConfirmDialog
        open={Boolean(pendingClose)}
        title={t("windows.closeConfirmTitle")}
        body={t("windows.closeConfirmBody", {
          code: pendingClose?.topic.code ?? "",
          title: pendingClose?.topic.title ?? "",
        })}
        confirmLabel={t("windows.closeConfirmOk")}
        busy={closingBusy}
        triggerRef={triggerRef}
        onConfirm={confirmClose}
        onCancel={() => setPendingClose(null)}
      />
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <WeeklyPlan sectionId={sectionId} onSaved={reload} />
      <Deadlines sectionId={sectionId} />
    </section>
  );
}

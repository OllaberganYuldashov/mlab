import { useCallback, useEffect, useRef, useState } from "react";
import { api, type ApiSchema } from "../api";
import ConfirmDialog from "../ConfirmDialog";
import { localToIso, showTime } from "../datetime";
import { t } from "../i18n";
import { Link } from "../Link";
import { errorText } from "./errorText";
import { Deadlines, WeeklyPlan } from "./SectionSchedule";

/** `AccessWindowRow.topic` va `state` OpenAPI'da umumiy `Record<string, unknown>` — shu yerda toraytiriladi. */
type Row = Omit<ApiSchema<"AccessWindowRow">, "topic" | "state"> & {
  topic: Pick<ApiSchema<"TopicBrief">, "code" | "title" | "order">;
  state: ApiSchema<"LabState">;
};

function stateText(row: Row): string {
  const s = row.state;
  if (s.status === "open")
    return s.closes_at
      ? `${t("windows.open")} · ${t("windows.until", { time: showTime(s.closes_at) })}`
      : t("windows.open");
  if (s.status === "upcoming")
    return t("windows.upcoming", { time: showTime(s.opens_at) });
  return t("windows.closed");
}

function WindowRow({
  sectionId,
  row,
  closingBusy,
  onRequestClose,
  onChanged,
  onError,
}: {
  sectionId: number;
  row: Row;
  closingBusy: boolean;
  onRequestClose: (row: Row, trigger: HTMLElement) => void;
  onChanged: () => void;
  onError: (m: string) => void;
}) {
  const [minutes, setMinutes] = useState("");
  const [opens, setOpens] = useState("");
  const [closes, setCloses] = useState("");
  const [proctored, setProctored] = useState(row.proctored);
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);
  const base = `/api/sections/${sectionId}/windows/${row.topic.code}`;
  const code = row.topic.code;

  async function call(path: string, method: string, body?: unknown) {
    if (busyRef.current) return;
    busyRef.current = true;
    setBusy(true);
    try {
      const result = await api(base + path, { method, body });
      if (result.ok) onChanged();
      else onError(errorText(result.data));
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  }

  const disabled = busy || closingBusy;

  const badgeClass =
    row.state.status === "open"
      ? "badge badge-open"
      : row.state.status === "upcoming"
        ? "badge badge-warn"
        : "badge badge-idle";

  return (
    <tr>
      <th scope="row">
        {code} {row.topic.title}
      </th>
      <td>
        <span className={badgeClass}>{stateText(row)}</span>
      </td>
      <td>
        <div className="links window-actions">
          <input
            aria-label={`${t("windows.minutes")}: ${code}`}
            type="number"
            min={1}
            className="narrow"
            value={minutes}
            onChange={(e) => setMinutes(e.target.value)}
          />
          <button
            type="button"
            className="btn-primary btn-sm"
            disabled={disabled}
            onClick={() =>
              void call(
                "/open-now",
                "POST",
                minutes ? { minutes: Number(minutes) } : {},
              )
            }
          >
            {t("windows.openNow")}
          </button>
          <button
            type="button"
            className="btn-danger-outline btn-sm"
            disabled={disabled}
            onClick={(e) => onRequestClose(row, e.currentTarget)}
          >
            {t("windows.close")}
          </button>
        </div>
        <div className="links window-actions">
          <input
            aria-label={`${t("windows.opensAt")}: ${code}`}
            type="text"
            inputMode="numeric"
            placeholder={t("datetime.placeholder")}
            className="uz-datetime"
            value={opens}
            onChange={(e) => setOpens(e.target.value)}
          />
          <input
            aria-label={`${t("windows.closesAt")}: ${code}`}
            type="text"
            inputMode="numeric"
            placeholder={t("datetime.placeholder")}
            className="uz-datetime"
            value={closes}
            onChange={(e) => setCloses(e.target.value)}
          />
          <label>
            <input
              type="checkbox"
              checked={proctored}
              onChange={(e) => setProctored(e.target.checked)}
            />{" "}
            {t("windows.proctored")}
          </label>
          <button
            type="button"
            className="btn-secondary btn-sm"
            disabled={disabled}
            onClick={() =>
              void call("", "PUT", {
                mode: "scheduled",
                opens_at: localToIso(opens),
                closes_at: localToIso(closes),
                proctored,
              })
            }
          >
            {t("windows.schedule")}
          </button>
        </div>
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

/** ACC-03, ACC-04, ACC-09, ACC-10, NFR-12 (#585): mavzular bo'yicha oynalar, haftalik jadval va mustaqil muddatlar. */
export default function SectionWindowsPanel({
  sectionId,
}: {
  sectionId: number;
}) {
  const [rows, setRows] = useState<Row[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [version, setVersion] = useState(0);
  const [pendingClose, setPendingClose] = useState<Row | null>(null);
  const [closingBusy, setClosingBusy] = useState(false);
  const closingRef = useRef(false);
  const closeTriggerRef = useRef<HTMLElement | null>(null);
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
                  closingBusy={closingBusy}
                  onRequestClose={(target, trigger) => {
                    closeTriggerRef.current = trigger;
                    setPendingClose(target);
                  }}
                  onChanged={() => {
                    setError(null);
                    reload();
                  }}
                  onError={setError}
                />
              ))}
            </tbody>
          </table>
        </div>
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
        triggerRef={closeTriggerRef}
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

import { useCallback, useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";
import { localToIso, showTime } from "../datetime";
import { t } from "../i18n";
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
  onChanged,
  onError,
}: {
  sectionId: number;
  row: Row;
  onChanged: () => void;
  onError: (m: string) => void;
}) {
  const [minutes, setMinutes] = useState("");
  const [opens, setOpens] = useState("");
  const [closes, setCloses] = useState("");
  const [proctored, setProctored] = useState(row.proctored);
  const base = `/api/sections/${sectionId}/windows/${row.topic.code}`;
  const code = row.topic.code;

  async function call(path: string, method: string, body?: unknown) {
    const result = await api(base + path, { method, body });
    if (result.ok) onChanged();
    else onError(errorText(result.data));
  }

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
            className="btn-secondary btn-sm"
            onClick={() => void call("/close", "POST")}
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
    </tr>
  );
}

/** ACC-03, ACC-04, ACC-09, ACC-10: mavzular bo'yicha oynalar, haftalik jadval va mustaqil muddatlar. */
export default function SectionWindowsPanel({
  sectionId,
}: {
  sectionId: number;
}) {
  const [rows, setRows] = useState<Row[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [version, setVersion] = useState(0);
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
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <WindowRow
                  key={row.topic.code}
                  sectionId={sectionId}
                  row={row}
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

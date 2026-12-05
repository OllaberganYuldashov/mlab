/** Haftalik jadval va mustaqil muddatlar (ACC-04, ACC-10) — SectionWindowsPanel qismlari. */
import { type FormEvent, useEffect, useState } from "react";
import { api } from "../api";
import { localToIso, showTime, uzDateToIso } from "../datetime";
import { type MessageKey, t } from "../i18n";
import { errorText } from "./errorText";


interface Deadline {
  assignment: string;
  due_at: string;
}
export function WeeklyPlan({
  sectionId,
  onSaved,
}: {
  sectionId: number;
  onSaved: () => void;
}) {
  const [weekday, setWeekday] = useState("1");
  const [time, setTime] = useState("10:00");
  const [minutes, setMinutes] = useState("80");
  const [start, setStart] = useState("");
  const [overwrite, setOverwrite] = useState(false);
  const [plan, setPlan] = useState<
    { topic: string; opens_at: string; closes_at: string }[] | null
  >(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function submit(preview: boolean) {
    setMessage(null);
    setError(null);
    const result = await api<{
      plan: { topic: string; opens_at: string; closes_at: string }[];
    }>(`/api/sections/${sectionId}/windows/plan`, {
      method: "POST",
      body: {
        slots: [{ weekday: Number(weekday), time, minutes: Number(minutes) }],
        start_date: uzDateToIso(start),
        preview,
        overwrite,
      },
    });
    if (result.ok) {
      setPlan(result.data.plan);
      if (!preview) {
        setMessage(t("plan.saved"));
        onSaved();
      }
    } else setError(errorText(result.data));
  }

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    void submit(true);
  };

  return (
    <form
      className="subsection"
      onSubmit={onSubmit}
      aria-labelledby="plan-title"
      noValidate
    >
      <h3 id="plan-title">{t("plan.title")}</h3>
      <div className="links">
        <label>
          {t("plan.weekday")}{" "}
          <select value={weekday} onChange={(e) => setWeekday(e.target.value)}>
            {[0, 1, 2, 3, 4, 5, 6].map((d) => (
              <option key={d} value={d}>
                {t(`day.${d}` as MessageKey)}
              </option>
            ))}
          </select>
        </label>
        <label>
          {t("plan.time")}{" "}
          <input
            type="text"
            inputMode="numeric"
            placeholder={t("time.placeholder")}
            className="uz-time"
            value={time}
            onChange={(e) => setTime(e.target.value)}
          />
        </label>
        <label>
          {t("plan.minutes")}{" "}
          <input
            type="number"
            className="narrow"
            min={1}
            max={600}
            value={minutes}
            onChange={(e) => setMinutes(e.target.value)}
          />
        </label>
        <label>
          {t("plan.start")}{" "}
          <input
            type="text"
            inputMode="numeric"
            placeholder={t("date.placeholder")}
            className="uz-date"
            value={start}
            onChange={(e) => setStart(e.target.value)}
          />
        </label>
      </div>
      <label>
        <input
          type="checkbox"
          checked={overwrite}
          onChange={(e) => setOverwrite(e.target.checked)}
        />{" "}
        {t("plan.overwrite")}
      </label>
      <p className="links">
        <button type="submit" className="btn-secondary">
          {t("plan.preview")}
        </button>
        <button
          type="button"
          className="btn-primary"
          disabled={!plan}
          onClick={() => void submit(false)}
        >
          {t("plan.apply")}
        </button>
      </p>
      {plan && (
        <ol className="compact-list" aria-label={t("plan.preview")}>
          {plan.map((p) => (
            <li key={p.topic}>
              {p.topic}: {showTime(p.opens_at)} – {showTime(p.closes_at)}
            </li>
          ))}
        </ol>
      )}
      {message && (
        <p role="status" className="alert alert-success">
          {message}
        </p>
      )}
      {error && (
        <p role="alert" className="alert alert-error">
          {error}
        </p>
      )}
    </form>
  );
}

export function Deadlines({ sectionId }: { sectionId: number }) {
  const [rows, setRows] = useState<Deadline[]>([]);
  const [code, setCode] = useState("");
  const [due, setDue] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let active = true;
    void (async () => {
      const result = await api<{ deadlines: Deadline[] }>(
        `/api/sections/${sectionId}/deadlines`,
      );
      if (active && result.ok) setRows(result.data.deadlines);
    })();
    return () => {
      active = false;
    };
  }, [sectionId, version]);

  async function call(target: string, method: string, body?: unknown) {
    setError(null);
    const result = await api(
      `/api/sections/${sectionId}/deadlines/${encodeURIComponent(target)}`,
      { method, body },
    );
    if (result.ok) setVersion((v) => v + 1);
    else
      setError(
        result.status === 404
          ? t("common.unexpectedError")
          : errorText(result.data),
      );
  }

  return (
    <section className="subsection" aria-labelledby="deadlines-title">
      <h3 id="deadlines-title">{t("deadlines.title")}</h3>
      {rows.length === 0 ? (
        <p className="status">{t("deadlines.empty")}</p>
      ) : (
        <ul className="compact-list">
          {rows.map((d) => (
            <li key={d.assignment}>
              {d.assignment}: {showTime(d.due_at)}{" "}
              <button
                type="button"
                className="btn-danger btn-sm"
                onClick={() => void call(d.assignment, "DELETE")}
              >
                {t("deadlines.remove")}
              </button>
            </li>
          ))}
        </ul>
      )}
      <div className="links">
        <label>
          {t("deadlines.code")}{" "}
          <input
            className="narrow"
            value={code}
            onChange={(e) => setCode(e.target.value.toUpperCase())}
          />
        </label>
        <label>
          {t("deadlines.due")}{" "}
          <input
            type="text"
            inputMode="numeric"
            placeholder={t("datetime.placeholder")}
            className="uz-datetime"
            value={due}
            onChange={(e) => setDue(e.target.value)}
          />
        </label>
        <button
          type="button"
          className="btn-primary btn-sm"
          disabled={!code || !due}
          onClick={() => void call(code, "PUT", { due_at: localToIso(due) })}
        >
          {t("deadlines.save")}
        </button>
      </div>
      {error && (
        <p role="alert" className="alert alert-error">
          {error}
        </p>
      )}
    </section>
  );
}

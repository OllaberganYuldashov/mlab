import { type FormEvent, useEffect, useState } from "react";
import { api, type ApiSchema, fieldErrors } from "../api";
import { type MessageKey, t } from "../i18n";

type Key = keyof ApiSchema<"PatchedOverridesRequest">;
type Values = Record<Key, boolean | string | number | null>;

/** OpenAPI `SectionSettings` ichki lug'atlarini `PatchedOverridesRequest` kalitlariga toraytiradi. */
type SettingsPayload = Record<keyof ApiSchema<"SectionSettings">, Values>;

const MODES: readonly ApiSchema<"AiMaxModeEnum">[] = ["off", "guide", "explain", "full"];
const BOOLS: Key[] = ["practice_after_close", "chat_enabled"];

function shown(key: Key, value: Values[Key]): string {
  if (typeof value === "boolean")
    return value ? t("settings.on") : t("settings.off");
  if (key === "ai_max_mode") return t(`ai.${String(value)}` as MessageKey);
  return String(value);
}

/** SET-01..05: kurs qiymati ko'rinadi; "Kurs qiymati" tanlansa override olib tashlanadi (null). */
export default function SectionSettingsPanel({
  sectionId,
}: {
  sectionId: number;
}) {
  const [data, setData] = useState<SettingsPayload | null>(null);
  const [draft, setDraft] = useState<Values | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    void (async () => {
      const result = await api<SettingsPayload>(
        `/api/sections/${sectionId}/settings`,
      );
      if (!active) return;
      if (result.ok) {
        setData(result.data);
        setDraft(result.data.overrides);
      } else setError(t("common.unexpectedError"));
    })();
    return () => {
      active = false;
    };
  }, [sectionId]);

  async function send(path: string, method: string, body?: unknown) {
    setMessage(null);
    setError(null);
    const result = await api<SettingsPayload>(
      `/api/sections/${sectionId}/${path}`,
      { method, body },
    );
    if (result.ok) {
      setData(result.data);
      setDraft(result.data.overrides);
      return true;
    }
    const found = fieldErrors(result.data);
    setError(Object.values(found)[0] ?? t("common.unexpectedError"));
    return false;
  }

  async function save(event: FormEvent) {
    event.preventDefault();
    if (draft && (await send("settings", "PATCH", draft)))
      setMessage(t("settings.saved"));
  }

  if (!data || !draft) {
    return error ? (
      <p role="alert" className="error">
        {error}
      </p>
    ) : null;
  }
  const aiOn = Boolean(data.effective.ai_enabled);
  const set = (key: Key, value: Values[Key]) =>
    setDraft({ ...draft, [key]: value });
  const boolSelect = (key: Key) => (
    <select
      id={`set-${key}`}
      value={draft[key] === null ? "" : String(draft[key])}
      onChange={(e) =>
        set(key, e.target.value === "" ? null : e.target.value === "true")
      }
    >
      <option value="">{t("settings.useCourse")}</option>
      <option value="true">{t("settings.on")}</option>
      <option value="false">{t("settings.off")}</option>
    </select>
  );

  return (
    <section
      className="card section-panel"
      aria-labelledby="settings-panel-title"
    >
      <h2 id="settings-panel-title">{t("settings.title")}</h2>
      <div className="links">
        <p role="status" className={aiOn ? "badge badge-ok" : "badge badge-idle"}>
          {t("settings.aiNow", {
            state: aiOn ? t("settings.on") : t("settings.off"),
          })}
        </p>
        <button
          type="button"
          className={aiOn ? "btn-danger btn-sm" : "btn-primary btn-sm"}
          onClick={() => void send(aiOn ? "ai/disable" : "ai/enable", "POST")}
        >
          {aiOn ? t("settings.aiDisable") : t("settings.aiEnable")}
        </button>
      </div>
      <form onSubmit={save} noValidate>
        <div className="field">
          <label htmlFor="set-ai_max_mode">{t("settings.ai_max_mode")}</label>
          <select
            id="set-ai_max_mode"
            value={draft.ai_max_mode === null ? "" : String(draft.ai_max_mode)}
            onChange={(e) => set("ai_max_mode", e.target.value || null)}
          >
            <option value="">{t("settings.useCourse")}</option>
            {MODES.map((m) => (
              <option key={m} value={m}>
                {t(`ai.${m}`)}
              </option>
            ))}
          </select>
          <small className="field-hint">
            {t("settings.courseValue", {
              value: shown("ai_max_mode", data.course_defaults.ai_max_mode),
            })}
          </small>
        </div>
        {BOOLS.map((key) => (
          <div className="field" key={key}>
            <label htmlFor={`set-${key}`}>
              {t(`settings.${key}` as MessageKey)}
            </label>
            {boolSelect(key)}
            <small className="field-hint">
              {t("settings.courseValue", {
                value: shown(key, data.course_defaults[key]),
              })}
            </small>
          </div>
        ))}
        <div className="field">
          <label htmlFor="set-late_hours">{t("settings.late_hours")}</label>
          <input
            id="set-late_hours"
            type="number"
            min={0}
            max={168}
            placeholder={t("settings.useCourse")}
            value={draft.late_hours === null ? "" : String(draft.late_hours)}
            onChange={(e) =>
              set(
                "late_hours",
                e.target.value === "" ? null : Number(e.target.value),
              )
            }
          />
          <small className="field-hint">
            {t("settings.courseValue", {
              value: shown("late_hours", data.course_defaults.late_hours),
            })}
          </small>
        </div>
        <button type="submit" className="btn-primary">
          {t("settings.save")}
        </button>
      </form>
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
    </section>
  );
}

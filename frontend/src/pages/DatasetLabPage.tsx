/** LAB-04 (#354): dataset bo'yicha erkin laboratoriya — topshiriqsiz, avtosaqlanuvchi notebook. */
import { useEffect, useRef, useState } from "react";
import { api, type ApiSchema } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import { t } from "../i18n";
import { Skeleton } from "../ui";
import {
  Autosave,
  SAVE_INTERVAL_MS,
  type SaveStatus,
  putDatasetWork,
} from "../lab/autosave";
import {
  type Notebook as NotebookState,
  datasetStarterNotebook,
} from "../lab/notebook";
import NotebookView from "../lab/NotebookView";
import { getRuntime } from "../lab/runtime";
import { SaveIndicator } from "../lab/SaveIndicator";
import { findAppSource } from "../lab/stlite";
import StreamlitPanel from "../lab/StreamlitPanel";
import { Link } from "../Link";

/** `DatasetLabWorkOut.notebook` JSONField (`unknown`) — `NotebookState | null` ga toraytiriladi. */
type DatasetWorkOut = Omit<ApiSchema<"DatasetLabWorkOut">, "notebook"> & {
  notebook: NotebookState | null;
};

interface Loaded {
  dataset: DatasetWorkOut["dataset"];
  notebook: NotebookState;
  version: number;
  dirty: boolean;
}

export default function DatasetLabPage({ name }: { name: string }) {
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [reload, setReload] = useState(0);
  const [status, setStatus] = useState<SaveStatus>({ kind: "idle" });
  const [notebookKey, setNotebookKey] = useState(0);
  const [shown, setShown] = useState<NotebookState | null>(null);
  const [hasApp, setHasApp] = useState<boolean | null>(null);
  const saver = useRef<Autosave | null>(null);
  const latest = useRef<NotebookState | null>(null);

  useEffect(() => {
    let active = true;
    void (async () => {
      const result = await api<DatasetWorkOut>(`/api/datasets/${name}/work`);
      if (!active) return;
      if (!result.ok) {
        setError(
          result.networkError
            ? t("common.networkError")
            : result.status === 404
              ? t("datasetLab.notFound")
              : result.status === 403
                ? t("topics.noAccess")
                : t("common.unexpectedError"),
        );
        return;
      }
      setError(null);
      const start = Autosave.initial(
        `dataset:${name}`,
        result.data,
        datasetStarterNotebook(result.data.dataset.name),
      );
      setLoaded({
        dataset: result.data.dataset,
        ...start,
      });
    })();
    return () => {
      active = false;
    };
  }, [name, reload]);

  useEffect(() => {
    if (loaded) getRuntime().warmup();
  }, [loaded]);

  useEffect(() => {
    if (!loaded) return;
    const autosave = new Autosave(`dataset:${name}`, loaded, setStatus, {
      save: (version, notebook) => putDatasetWork(name, version, notebook),
      schedule: (fn, ms) => {
        const id = setTimeout(fn, ms);
        return () => clearTimeout(id);
      },
    });
    saver.current = autosave;
    const flush = () => void autosave.flush();
    const hidden = () => {
      if (document.visibilityState === "hidden") flush();
    };
    const timer = setInterval(() => autosave.tick(), SAVE_INTERVAL_MS);
    window.addEventListener("online", flush);
    document.addEventListener("visibilitychange", hidden);
    if (loaded.dirty) flush();
    return () => {
      clearInterval(timer);
      window.removeEventListener("online", flush);
      document.removeEventListener("visibilitychange", hidden);
      autosave.stop();
      saver.current = null;
    };
  }, [name, loaded]);

  function resolve(keepMine: boolean) {
    if (status.kind !== "conflict" || !saver.current) return;
    const notebook = saver.current.resolve(
      keepMine,
      status.serverVersion,
      status.serverNotebook,
    );
    if (!keepMine) {
      latest.current = notebook;
      setShown(notebook);
      setNotebookKey((k) => k + 1);
    }
  }

  const title = loaded ? loaded.dataset.title : name;
  return (
    <main id="main" tabIndex={-1} className="app lab">
      <div className="lab-header">
        <div className="lab-header-left">
          <Breadcrumbs
            items={[
              { label: t("nav.home"), to: "/" },
              { label: t("datasets.title"), to: "/datasets" },
              { label: title },
            ]}
          />
          <h1>{`${title} — ${t("datasetLab.title")}`}</h1>
        </div>
        {loaded && (
          <div className="lab-header-right">
            <span className="badge badge-info">{t("datasetLab.ungraded")}</span>
            <span className="badge badge-info">
              {t("datasets.shape", {
                rows: loaded.dataset.rows,
                columns: loaded.dataset.columns.length,
              })}
            </span>
            <Link className="btn btn-secondary btn-sm" to="/datasets">
              {t("datasetLab.back")}
            </Link>
          </div>
        )}
      </div>
      {error && (
        <div role="alert" className="alert alert-error error">
          <p>{error}</p>
          <button
            type="button"
            className="btn-secondary btn-sm"
            onClick={() => {
              setError(null);
              setReload((n) => n + 1);
            }}
          >
            {t("common.retry")}
          </button>
        </div>
      )}
      {!loaded && !error && <Skeleton variant="card" lines={5} />}
      {loaded && (
        <section className="lab-main" aria-label={t("lab.notebook")}>
          {loaded.dataset.description && (
            <p className="muted dataset-lab-desc">{loaded.dataset.description}</p>
          )}
          <NotebookView
            key={notebookKey}
            initial={shown ?? loaded.notebook}
            saveIndicator={<SaveIndicator status={status} onResolve={resolve} />}
            onChange={(nb) => {
              latest.current = nb;
              saver.current?.change(nb);
              setHasApp(findAppSource(nb) !== null);
            }}
            onRun={(nb) => {
              latest.current = nb;
              saver.current?.change(nb);
              void saver.current?.flush();
            }}
          />
          {(hasApp ?? findAppSource(shown ?? loaded.notebook) !== null) && (
            <StreamlitPanel
              getNotebook={() => latest.current ?? loaded.notebook}
            />
          )}
        </section>
      )}
    </main>
  );
}

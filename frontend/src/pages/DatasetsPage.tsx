import { useEffect, useState } from "react";
import { api, type DatasetOut } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import { t } from "../i18n";
import { Link } from "../Link";
import { Skeleton } from "../ui";
import { DATASETS_META } from "./datasetsMeta";

/** DAT-02, LAB-04 (#353, #354): datasetlar — vizual sxema, ustun izohlari, head(5) jadvali va erkin laboratoriya. */
export default function DatasetsPage({ isStudent = false }: { isStudent?: boolean }) {
  const [items, setItems] = useState<DatasetOut[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let active = true;
    void (async () => {
      const result = await api<DatasetOut[]>("/api/datasets");
      if (!active) return;
      if (result.ok) {
        setItems(result.data);
        setError(null);
      } else {
        setError(
          result.networkError
            ? t("common.networkError")
            : result.status === 403
              ? t("topics.noAccess")
              : t("common.unexpectedError"),
        );
      }
    })();
    return () => {
      active = false;
    };
  }, [reload]);

  return (
    <main id="main" tabIndex={-1} className="app">
      <Breadcrumbs
        items={[
          { label: t("nav.home"), to: "/" },
          { label: t("datasets.title") },
        ]}
      />
      <p className="links">
        <Link to="/topics">{t("topics.back")}</Link>
      </p>
      <h1>{t("datasets.title")}</h1>
      {error && (
        <div role="alert" className="alert alert-error">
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
      {!items && !error && <Skeleton variant="card" lines={4} />}
      {items?.length === 0 && <p className="status">{t("datasets.empty")}</p>}
      {items && items.length > 0 && (
        <div className="dataset-list">
          {items.map((d) => {
            const meta = DATASETS_META[d.name];
            return (
              <article key={d.name} className="card dataset-card" aria-labelledby={`ds-${d.name}`}>
                <div className="dataset-head">
                  <h2 id={`ds-${d.name}`}>{d.title}</h2>
                  <span className="badge badge-info">
                    {t("datasets.shape", { rows: d.rows, columns: d.columns.length })}
                  </span>
                </div>
                <p>{d.description}</p>
                <pre>
                  <code>{`df = mlab.load("${d.name}")`}</code>
                </pre>

                {meta && (
                  <figure className="dataset-figure">
                    <img
                      src={meta.image}
                      alt={t(meta.altKey)}
                      className="dataset-img"
                      loading="lazy"
                    />
                  </figure>
                )}

                {meta ? (
                  <>
                    <div className="dataset-block">
                      <h3>{t("datasets.columnsTitle")}</h3>
                      <dl className="dataset-columns">
                        {meta.columns.map((col) => (
                          <div key={col.name}>
                            <dt>
                              <code>{col.name}</code>
                            </dt>
                            <dd>{col.desc}</dd>
                          </div>
                        ))}
                      </dl>
                    </div>

                    <div className="dataset-block">
                      <h3>{t("datasets.previewTitle")}</h3>
                      <div className="scroll-x compact-table-wrap" tabIndex={0}>
                        <table className="table table-compact" aria-label={`${d.title} — ${t("datasets.previewTitle")}`}>
                          <thead>
                            <tr>
                              {meta.previewColumns.map((col) => (
                                <th key={col} scope="col">
                                  <code>{col}</code>
                                </th>
                              ))}
                            </tr>
                          </thead>
                          <tbody>
                            {meta.previewRows.map((row, idx) => (
                              <tr key={idx}>
                                {row.map((cell, cIdx) => (
                                  <td key={cIdx}>{cell}</td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  </>
                ) : (
                  <p className="muted">
                    {t("datasets.shape", { rows: d.rows, columns: d.columns.length })}:{" "}
                    {d.columns.join(", ")}
                  </p>
                )}

                <p className="links">
                  {isStudent && (
                    <Link
                      className="btn btn-primary btn-sm"
                      to={`/datasets/${d.name}/lab`}
                    >
                      {t("datasets.openInLab")}
                    </Link>
                  )}
                  <span className="dataset-meta-link">
                    {t("datasets.source")}:{" "}
                    <a href={d.source_url} target="_blank" rel="noopener noreferrer">
                      {d.source_url}
                    </a>
                  </span>
                  <span className="dataset-meta-link">
                    {t("datasets.license")}:{" "}
                    <a href={d.license_url} target="_blank" rel="noopener noreferrer">
                      {d.license}
                    </a>
                  </span>
                </p>
              </article>
            );
          })}
        </div>
      )}
    </main>
  );
}

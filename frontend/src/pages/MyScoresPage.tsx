/** GRD-01, GRD-03 (I5-18, #317): talabaning "Mening ballarim" sahifasi (`GET /api/me/score`). */
import { useCallback, useEffect, useRef, useState } from "react";
import { api, type ApiSchema } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import { showTime } from "../datetime";
import { type MessageKey, t } from "../i18n";
import { Link } from "../Link";
import { Skeleton } from "../ui";
import MyCertificates from "./MyCertificates";

export type FinalScoreData = ApiSchema<"FinalScore">;
export type FinalScoreComponent = ApiSchema<"FinalScoreComponent">;
export type ScoreComponentKey = ApiSchema<"KeyEnum">;

const COMPONENT_LABEL: Record<ScoreComponentKey, MessageKey> = {
  practical: "score.component.practical",
  independent: "score.component.independent",
  knowledge: "score.component.knowledge",
  activity: "score.component.activity",
};

const CERTIFICATE_THRESHOLD = 90;

type TopicProgress = ApiSchema<"TopicProgress">;

/** #593 (ACC-10): "Mustaqil" kartasidan har mavzuning mustaqil topshiriq sahifasiga havola. */
function IndependentLinks() {
  const [topics, setTopics] = useState<TopicProgress[]>([]);
  useEffect(() => {
    let active = true;
    void api<ApiSchema<"MyProgress">>("/api/me/progress").then((res) => {
      if (active && res.ok)
        setTopics(res.data.topics.filter((x) => x.independent !== null && !x.locked));
    });
    return () => {
      active = false;
    };
  }, []);
  if (topics.length === 0) return null;
  return (
    <nav className="score-independent-links" aria-label={t("independent.listTitle")}>
      <ul>
        {topics.map((topic) => (
          <li key={topic.code}>
            <Link to={`/labs/${topic.code}/independent`}>
              {topic.code}. {topic.title}
            </Link>{" "}
            <span className="muted">
              {t(`independent.status.${topic.independent?.status ?? "not_started"}`)}
            </span>
          </li>
        ))}
      </ul>
    </nav>
  );
}

type LoadState =
  | { kind: "loading" }
  | { kind: "ready"; data: FinalScoreData }
  | { kind: "no_membership" }
  | { kind: "error"; network: boolean };

function clampValue(raw: string | number, max: number): number {
  const num = typeof raw === "number" ? raw : Number(raw);
  if (!Number.isFinite(num) || max <= 0) return 0;
  return Math.max(0, Math.min(max, Math.round(num * 100) / 100));
}

function toWidthPercent(value: number, max: number): number {
  if (max <= 0) return 0;
  return Math.max(0, Math.min(100, Math.round((value / max) * 10000) / 100));
}

async function fetchScoreState(): Promise<LoadState> {
  const res = await api<FinalScoreData>("/api/me/score");
  if (res.ok) return { kind: "ready", data: res.data };
  if (res.status === 403 || res.status === 404) return { kind: "no_membership" };
  return { kind: "error", network: Boolean(res.networkError) };
}

export default function MyScoresPage() {
  const [state, setState] = useState<LoadState>({ kind: "loading" });
  const reqIdRef = useRef(0);
  const mountedRef = useRef(true);

  const load = useCallback(async () => {
    const reqId = ++reqIdRef.current;
    setState({ kind: "loading" });
    const next = await fetchScoreState();
    if (!mountedRef.current || reqId !== reqIdRef.current) return;
    setState(next);
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    const reqId = ++reqIdRef.current;
    void (async () => {
      const next = await fetchScoreState();
      if (mountedRef.current && reqId === reqIdRef.current) {
        setState(next);
      }
    })();
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const data = state.kind === "ready" ? state.data : null;
  const confirmed = data?.confirmed ?? null;
  const totalValue = data ? clampValue(data.total, data.max) : 0;
  const totalHeading = confirmed ? t("score.confirmedTotal") : t("score.total");
  const showRecommendedDiff =
    confirmed !== null && (confirmed.overridden || confirmed.score !== data?.recommended);
  const recommendedDisplay = confirmed?.overridden ? confirmed.recommended : (data?.recommended ?? "");

  return (
    <main id="main" tabIndex={-1} className="app">
      <Breadcrumbs
        items={[
          { label: t("nav.home"), to: "/" },
          { label: t("score.title") },
        ]}
      />
      <div className="section-header">
        <h1>{t("score.title")}</h1>
      </div>

      {state.kind === "loading" && <Skeleton variant="card" lines={4} />}

      {state.kind === "no_membership" && (
        <section className="card score-empty" aria-label={t("score.title")}>
          <p role="alert" className="alert alert-warn">
            {t("score.noMembership")}
          </p>
          <p className="links">
            <Link className="btn btn-primary" to="/">
              {t("score.backHome")}
            </Link>
          </p>
        </section>
      )}

      {state.kind === "error" && (
        <div className="score-error">
          <p role="alert" className="alert alert-error">
            {state.network ? t("common.networkError") : t("score.loadFailed")}
          </p>
          <button type="button" className="btn btn-primary" onClick={() => void load()}>
            {t("common.retry")}
          </button>
        </div>
      )}

      {data && (
        <>
          <section
            className="card score-summary"
            aria-labelledby="score-total-heading"
            data-confirmed={confirmed ? "true" : "false"}
          >
            <div className="score-summary-head">
              <h2 id="score-total-heading">{totalHeading}</h2>
              <span className={confirmed ? "badge badge-ok" : "badge badge-info"}>
                {confirmed ? t("score.status.confirmed") : t("score.status.recommended")}
              </span>
            </div>

            <p className="score-total-value">
              {t("score.of", { points: data.total, max: data.max })}
            </p>

            <div
              className="progress-track score-total-track"
              role="progressbar"
              aria-label={totalHeading}
              aria-valuemin={0}
              aria-valuemax={data.max}
              aria-valuenow={totalValue}
            >
              <div
                className={`progress-fill${confirmed ? "" : " score-fill-recommended"}`}
                style={{ width: `${toWidthPercent(totalValue, data.max)}%` }}
              />
            </div>

            {confirmed ? (
              <>
                <p className="muted score-meta">
                  {t("score.confirmedMeta", {
                    by: confirmed.confirmed_by,
                    time: showTime(confirmed.confirmed_at),
                  })}
                </p>
                {showRecommendedDiff && (
                  <p className="score-recommended-note">
                    {t("score.recommendedWas", {
                      points: recommendedDisplay,
                      max: data.max,
                    })}
                  </p>
                )}
                {confirmed.reason && (
                  <p className="alert alert-info score-reason">
                    {t("score.reason", { reason: confirmed.reason })}
                  </p>
                )}
              </>
            ) : (
              <p className="muted score-meta">{t("score.provisional")}</p>
            )}

            {totalValue >= CERTIFICATE_THRESHOLD ? (
              <p
                className={`alert ${confirmed ? "alert-success" : "alert-info"} score-cert-note`}
              >
                {confirmed ? t("score.certificateReached") : t("score.certificatePending")}
              </p>
            ) : (
              <p className="muted score-cert-note">{t("score.certificateHint")}</p>
            )}
          </section>

          <section
            className="score-components-section"
            aria-labelledby="score-components-heading"
          >
            <h2 id="score-components-heading">{t("score.componentsTitle")}</h2>
            <div className="score-grid">
              {data.components.map((comp) => {
                const title = t(COMPONENT_LABEL[comp.key]);
                const percentValue = comp.available ? clampValue(comp.percent, 100) : 0;
                return (
                  <article
                    key={comp.key}
                    className={`card score-component-card${comp.available ? "" : " score-component-unavailable"}`}
                    aria-labelledby={`score-comp-${comp.key}`}
                    data-component={comp.key}
                    data-available={comp.available ? "true" : "false"}
                  >
                    <div className="score-component-head">
                      <h3 id={`score-comp-${comp.key}`}>{title}</h3>
                      <span className="badge badge-info">
                        {t("score.weight", { weight: comp.weight })}
                      </span>
                    </div>

                    {comp.available ? (
                      <dl className="score-component-stats">
                        <div>
                          <dt>{t("score.pointsLabel")}</dt>
                          <dd>{t("score.of", { points: comp.points, max: comp.weight })}</dd>
                        </div>
                        <div>
                          <dt>{t("score.percentLabel")}</dt>
                          <dd>{t("score.percent", { percent: comp.percent })}</dd>
                        </div>
                      </dl>
                    ) : (
                      <p className="score-unavailable-row">
                        <span className="badge badge-idle">{t("score.notAvailable")}</span>
                      </p>
                    )}

                    <div
                      className="progress-track"
                      role="progressbar"
                      aria-label={title}
                      aria-valuemin={0}
                      aria-valuemax={100}
                      aria-valuenow={percentValue}
                    >
                      <div
                        className={`progress-fill${comp.available ? "" : " score-fill-idle"}`}
                        style={{ width: `${toWidthPercent(percentValue, 100)}%` }}
                      />
                    </div>
                    {comp.key === "independent" && <IndependentLinks />}
                  </article>
                );
              })}
            </div>
          </section>
        </>
      )}
      <MyCertificates />
    </main>
  );
}

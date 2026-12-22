/** ADM-03 (I5-17, #316): super admin uchun tizim holati kartochkalari (`GET /api/admin/system-status`). */
import { type ReactNode, useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import { showTime } from "../datetime";
import { type MessageKey, t } from "../i18n";
import { Skeleton } from "../ui";
import { CLOCK_SKEW_WARN_SECONDS, clockSkewSeconds } from "./clockSkew";

export type CardLevel = ApiSchema<"HealthEnum">;
export type SystemStatusData = ApiSchema<"SystemStatus">;

const BADGE_CLASS: Record<CardLevel, string> = {
  ok: "badge badge-ok",
  warn: "badge badge-warn",
  fail: "badge badge-bad",
};

const LEVEL_KEY: Record<CardLevel, MessageKey> = {
  ok: "system.status.ok",
  warn: "system.status.warn",
  fail: "system.status.fail",
};

function formatGiB(bytes: number): string {
  const gib = bytes / 1024 ** 3;
  return `${gib >= 10 ? gib.toFixed(0) : gib.toFixed(1)} GB`;
}

function StatusCard({
  id,
  title,
  level,
  children,
}: {
  id: string;
  title: string;
  level: CardLevel;
  children: ReactNode;
}) {
  return (
    <section
      className={`card status-card status-card-${level}`}
      aria-labelledby={`sys-${id}`}
      data-status={level}
    >
      <div className="status-card-head">
        <h2 id={`sys-${id}`}>{title}</h2>
        <span className={BADGE_CLASS[level]}>{t(LEVEL_KEY[level])}</span>
      </div>
      <div className="status-card-body">{children}</div>
    </section>
  );
}

type LoadedStatus = SystemStatusData & { skew: number };

async function fetchStatus(): Promise<LoadedStatus | null> {
  try {
    const res = await api<SystemStatusData>("/api/admin/system-status");
    return res.ok ? { ...res.data, skew: clockSkewSeconds(res.data.checked_at, Date.now()) } : null;
  } catch {
    return null;
  }
}

export default function SystemStatusPage() {
  const [data, setData] = useState<LoadedStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    let active = true;
    void (async () => {
      const result = await fetchStatus();
      if (!active) return;
      if (result) {
        setData(result);
        setError(false);
      } else {
        setError(true);
      }
      setLoading(false);
    })();
    return () => {
      active = false;
    };
  }, []);

  async function refresh() {
    setLoading(true);
    setError(false);
    const result = await fetchStatus();
    if (result) {
      setData(result);
    } else {
      setError(true);
    }
    setLoading(false);
  }

  const clockLevel: CardLevel =
    data && Math.abs(data.skew) > CLOCK_SKEW_WARN_SECONDS ? "warn" : "ok";

  const servicesLevel: CardLevel =
    data && data.services.db === "ok" && data.services.redis === "ok" ? "ok" : "fail";

  return (
    <main id="main" tabIndex={-1} className="app">
      <Breadcrumbs
        items={[
          { label: t("nav.home"), to: "/" },
          { label: t("system.title") },
        ]}
      />
      <div className="section-header">
        <div className="section-header-row">
          <div>
            <h1>{t("system.title")}</h1>
            {data && (
              <p className="muted">
                {t("system.checkedAt", { time: showTime(data.checked_at) })}
              </p>
            )}
          </div>
          <button
            type="button"
            className="btn-primary"
            onClick={() => void refresh()}
            disabled={loading}
          >
            {loading ? t("system.refreshing") : t("system.refresh")}
          </button>
        </div>
      </div>

      {error && (
        <p role="alert" className="alert alert-error">
          {t("system.loadFailed")}
        </p>
      )}

      {loading && !data && !error && <Skeleton variant="card" lines={4} />}

      {data && (
        <div className="status-grid">
          <StatusCard id="services" title={t("system.services")} level={servicesLevel}>
            <dl className="status-kv">
              <div>
                <dt>{t("system.services.db")}</dt>
                <dd>{t(LEVEL_KEY[data.services.db])}</dd>
              </div>
              <div>
                <dt>{t("system.services.redis")}</dt>
                <dd>{t(LEVEL_KEY[data.services.redis])}</dd>
              </div>
            </dl>
          </StatusCard>

          <StatusCard id="queue" title={t("system.queue")} level={data.queue.status}>
            <p>
              {t("system.queue.detail", {
                queued: data.queue.queued,
                running: data.queue.running,
              })}
            </p>
            {data.queue.oldest_queued_seconds !== null && (
              <p className="muted">
                {t("system.queue.oldest", { seconds: data.queue.oldest_queued_seconds })}
              </p>
            )}
          </StatusCard>

          <StatusCard id="sandbox" title={t("system.sandbox")} level={data.sandbox.status}>
            <p>{t("system.sandbox.backend", { backend: data.sandbox.backend })}</p>
          </StatusCard>

          <StatusCard id="ai" title={t("system.ai")} level={data.ai.status}>
            <p>
              {t("system.ai.detail", {
                used: data.ai.used_today,
                limit: data.ai.limit_today,
                students: data.ai.students_at_limit,
              })}
            </p>
            <p className="muted">
              {t("system.ai.meta", {
                provider: data.ai.provider,
                limit: data.ai.student_limit,
              })}
            </p>
          </StatusCard>

          <StatusCard id="disk" title={t("system.disk")} level={data.disk.status}>
            <p>{t("system.disk.detail", { percent: data.disk.free_percent })}</p>
            <p className="muted">
              {t("system.disk.size", {
                free: formatGiB(data.disk.free_bytes),
                total: formatGiB(data.disk.total_bytes),
              })}
            </p>
          </StatusCard>

          <StatusCard id="clock" title={t("system.clock")} level={clockLevel}>
            <p>{t("system.clock.server", { time: showTime(data.checked_at) })}</p>
            <p className={clockLevel === "ok" ? "muted" : undefined}>
              {t(clockLevel === "ok" ? "system.clock.ok" : "system.clock.skew", {
                seconds: Math.abs(data.skew),
              })}
            </p>
          </StatusCard>
        </div>
      )}
    </main>
  );
}

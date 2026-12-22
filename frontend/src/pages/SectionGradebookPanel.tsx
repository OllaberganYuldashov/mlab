/** Baholash jurnali (GRD-04, GRD-03, GRD-07; #305, #560, #598): guruh x topshiriqlar, filtrlar, Excel va ballni tasdiqlash. */
import { type FormEvent, type RefObject, useEffect, useRef, useState } from "react";
import { api, type ApiSchema, fieldErrors } from "../api";
import { showTime } from "../datetime";
import { useDialogFocus } from "../hooks/useDialogFocus";
import { type MessageKey, t } from "../i18n";
import { Link } from "../Link";
import { Skeleton } from "../ui";

type GradebookOut = ApiSchema<"GradebookOut">;
type GradebookColumn = ApiSchema<"ColumnOut">;
type GradebookRow = ApiSchema<"RowOut">;
type GradebookCell = ApiSchema<"CellOut">;
type FinalScore = ApiSchema<"StaffFinalScore">;
type Topic = ApiSchema<"TopicRef">;
type CertificateWarning = GradebookRow["certificate_warning"];

function hasCertificateWarning(
  warning: CertificateWarning | undefined,
): boolean {
  return Boolean(warning);
}

type StatusFilter = "" | "missing" | "pending" | "confirmed" | "unconfirmed";

const COMPONENT_LABELS: Record<string, MessageKey> = {
  practical: "gradebook.col.practical",
  independent: "gradebook.col.independent",
  knowledge: "gradebook.col.knowledge",
  activity: "gradebook.col.activity",
};

function buildQuery(
  topic: string,
  status: StatusFilter,
  page?: number,
): string {
  const params = new URLSearchParams();
  if (topic) params.set("topic", topic);
  if (status) params.set("status", status);
  if (page !== undefined) params.set("page", String(page));
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

function normalizeScore(raw: string): string | null {
  const trimmed = raw.trim().replace(",", ".");
  if (!trimmed) return null;
  const num = Number(trimmed);
  if (!Number.isFinite(num) || num < 0 || num > 100) return null;
  return num.toFixed(2);
}

function CellView({ cell }: { cell: GradebookCell | undefined }) {
  if (!cell || cell.status === "missing") {
    return (
      <span className="muted" aria-label={t("gradebook.cell.missing")}>
        —
      </span>
    );
  }
  if (cell.status === "pending") {
    return (
      <span className="badge badge-info" title={t("gradebook.cell.pending")}>
        …
      </span>
    );
  }
  return (
    <span className="gradebook-cell-score">
      <span>{cell.score ?? "0.00"}</span>
      {cell.late && (
        <span
          className="badge badge-warn gradebook-late"
          title={t("gradebook.cell.late")}
        >
          !
        </span>
      )}
    </span>
  );
}

function ConfirmScoreModal({
  sectionId,
  row,
  returnFocusTo,
  onClose,
  onSaved,
}: {
  sectionId: number;
  row: GradebookRow;
  returnFocusTo: RefObject<HTMLElement | null>;
  onClose: () => void;
  onSaved: (score: string, certificateWarning: CertificateWarning) => void;
}) {
  const [detail, setDetail] = useState<FinalScore | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [scoreText, setScoreText] = useState(row.total);
  const [reason, setReason] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const dialogRef = useRef<HTMLDivElement>(null);

  useDialogFocus(dialogRef, {
    open: true,
    onClose: busy ? undefined : onClose,
    returnFocusTo,
  });

  useEffect(() => {
    let active = true;
    void (async () => {
      setLoading(true);
      setLoadError(null);
      try {
        const res = await api<FinalScore>(
          `/api/sections/${sectionId}/students/${row.student.id}/score`,
        );
        if (!active) return;
        if (res.ok) {
          setDetail(res.data);
          setScoreText(res.data.confirmed?.score ?? res.data.recommended);
          setReason(res.data.confirmed?.reason ?? "");
        } else {
          setLoadError(t("gradebook.loadError"));
        }
      } catch {
        if (active) setLoadError(t("gradebook.loadError"));
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [sectionId, row.student.id]);

  const recommended = detail?.recommended ?? row.recommended;
  const showCertificateWarning = detail
    ? hasCertificateWarning(detail.certificate_warning)
    : hasCertificateWarning(row.certificate_warning);
  const normalized = normalizeScore(scoreText);
  // #702: tafsilot kelguncha maydonlar faqat o'qish uchun (fokuslanadi, #586) va saqlash e'tiborsiz —
  // aks holda kech javob kiritilgan ballni tavsiya bilan jim almashtiradi.
  const isOverride =
    normalized !== null && normalized !== Number(recommended).toFixed(2);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (loading) return;
    setFormError(null);
    const validScore = normalizeScore(scoreText);
    if (validScore === null) {
      setFormError(t("gradebook.modal.scoreRangeError"));
      return;
    }
    const cleanReason = reason.trim();
    if (validScore !== Number(recommended).toFixed(2) && !cleanReason) {
      setFormError(t("gradebook.modal.reasonRequiredError"));
      return;
    }
    setBusy(true);
    try {
      const res = await api<FinalScore>(
        `/api/sections/${sectionId}/students/${row.student.id}/score`,
        {
          method: "PUT",
          body: { score: validScore, reason: cleanReason },
        },
      );
      if (res.ok) {
        onSaved(res.data.total, res.data.certificate_warning ?? null);
      } else if (res.status === 429) {
        setFormError(t("gradebook.modal.rateLimit"));
      } else {
        const errs = fieldErrors(res.data);
        setFormError(Object.values(errs)[0] ?? t("common.unexpectedError"));
      }
    } catch {
      setFormError(t("common.unexpectedError"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div
      className="confirm-backdrop"
      onClick={(e) => {
        if (e.target === e.currentTarget && !busy) onClose();
      }}
    >
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="gradebook-confirm-title"
        className="card confirm-dialog gradebook-modal"
      >
        <h3 id="gradebook-confirm-title">
          {t("gradebook.modal.title", { name: row.student.full_name })}
        </h3>
        <p className="muted">
          <code>{row.student.hemis_id}</code> ·{" "}
          <strong>
            {t("gradebook.modal.recommended", { score: recommended })}
          </strong>
        </p>

        {showCertificateWarning && (
          <p role="status" className="alert alert-warn">
            {t("gradebook.modal.certificateBelow")}
          </p>
        )}

        {loading && <Skeleton variant="lines" lines={3} />}
        {loadError && (
          <p role="alert" className="alert alert-error">
            {loadError}
          </p>
        )}

        {detail && (
          <>
            {detail.confirmed && (
              <div className="gradebook-prev-box">
                <p>
                  {t("gradebook.modal.prevConfirmed", {
                    score: detail.confirmed.score,
                    by: detail.confirmed.confirmed_by,
                    time: showTime(detail.confirmed.confirmed_at),
                  })}
                </p>
                {detail.confirmed.reason && (
                  <p className="muted">
                    {t("gradebook.modal.prevReason", {
                      reason: detail.confirmed.reason,
                    })}
                  </p>
                )}
              </div>
            )}

            <dl
              className="status-kv gradebook-components"
              aria-label={t("gradebook.modal.components")}
            >
              {detail.components.map((comp) => {
                const labelKey = COMPONENT_LABELS[comp.key];
                return (
                  <div key={comp.key}>
                    <dt>
                      {labelKey ? t(labelKey) : comp.key} ({comp.weight}%)
                    </dt>
                    <dd>
                      {comp.available
                        ? `${comp.points} (${comp.percent}%)`
                        : t("gradebook.modal.notAvailable")}
                    </dd>
                  </div>
                );
              })}
            </dl>
          </>
        )}

        <form onSubmit={(e) => void handleSubmit(e)} noValidate aria-busy={loading}>
          <div className="field">
            <label htmlFor="gb-score">{t("gradebook.modal.scoreLabel")}</label>
            <input
              id="gb-score"
              type="number"
              min={0}
              max={100}
              step="0.01"
              value={scoreText}
              disabled={busy}
              readOnly={loading}
              onChange={(e) => {
                setScoreText(e.target.value);
                setFormError(null);
              }}
            />
          </div>

          <div className="field">
            <label htmlFor="gb-reason">
              {t("gradebook.modal.reasonLabel")}
              {isOverride ? " *" : ""}
            </label>
            <textarea
              id="gb-reason"
              rows={3}
              maxLength={500}
              required={isOverride}
              value={reason}
              disabled={busy}
              readOnly={loading}
              onChange={(e) => {
                setReason(e.target.value);
                setFormError(null);
              }}
            />
            <span className="field-hint">
              {isOverride
                ? t("gradebook.modal.reasonRequiredHint")
                : t("gradebook.modal.reasonOptionalHint")}
            </span>
          </div>

          {formError && (
            <p role="alert" className="alert alert-error">
              {formError}
            </p>
          )}

          <div className="links">
            <button type="submit" className="btn-primary" disabled={busy}>
              {busy ? t("gradebook.modal.saving") : t("gradebook.modal.save")}
            </button>
            <button
              type="button"
              className="btn-secondary"
              disabled={busy}
              onClick={onClose}
            >
              {t("gradebook.modal.cancel")}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

function columnLabel(col: GradebookColumn): string {
  return col.kind === "independent"
    ? `${col.assignment} (${t("gradebook.col.independentShort")})`
    : col.assignment;
}

function columnTitle(col: GradebookColumn): string {
  return col.kind === "independent"
    ? t("gradebook.col.independentTitle", { title: col.title })
    : col.title;
}

export default function SectionGradebookPanel({
  sectionId,
}: {
  sectionId: number;
}) {
  const [topics, setTopics] = useState<Topic[]>([]);
  const [topic, setTopic] = useState("");
  const [status, setStatus] = useState<StatusFilter>("");
  const [page, setPage] = useState(1);
  const [data, setData] = useState<GradebookOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [version, setVersion] = useState(0);
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);
  const [activeRow, setActiveRow] = useState<GradebookRow | null>(null);
  const [notice, setNotice] = useState<{ text: string; warn: boolean } | null>(
    null,
  );
  const triggerRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    let active = true;
    void (async () => {
      try {
        const res = await api<{ windows: { topic: Topic }[] }>(
          `/api/sections/${sectionId}/windows`,
        );
        if (active && res.ok) setTopics(res.data.windows.map((w) => w.topic));
      } catch {
        // Mavzular ro'yxati yuklanmasa ham jurnalning o'zi ishlayveradi.
      }
    })();
    return () => {
      active = false;
    };
  }, [sectionId]);

  useEffect(() => {
    let active = true;
    void (async () => {
      try {
        const res = await api<GradebookOut>(
          `/api/sections/${sectionId}/gradebook${buildQuery(topic, status, page)}`,
        );
        if (!active) return;
        if (res.ok) {
          setData(res.data);
          setError(null);
        } else {
          setError(t("gradebook.loadError"));
        }
      } catch {
        if (active) setError(t("gradebook.loadError"));
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [sectionId, topic, status, page, version]);

  async function exportExcel() {
    setExporting(true);
    setExportError(null);
    try {
      const response = await fetch(
        `/api/sections/${sectionId}/gradebook.xlsx${buildQuery(topic, status)}`,
        { credentials: "same-origin" },
      );
      if (response.status === 429) {
        setExportError(t("gradebook.exportTooMany"));
        return;
      }
      if (!response.ok) {
        setExportError(t("gradebook.exportError"));
        return;
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `jurnal-${sectionId}.xlsx`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch {
      setExportError(t("gradebook.exportError"));
    } finally {
      setExporting(false);
    }
  }

  return (
    <section className="card section-panel" aria-labelledby="gradebook-title">
      <div className="gradebook-header">
        <div>
          <h2 id="gradebook-title">{t("gradebook.title")}</h2>
          <p className="muted">{t("gradebook.hint")}</p>
        </div>
        <button
          type="button"
          className="btn-secondary"
          disabled={exporting}
          onClick={() => void exportExcel()}
        >
          {exporting ? t("gradebook.exporting") : t("gradebook.export")}
        </button>
      </div>

      <div className="gradebook-filters">
        <label className="gradebook-filter-item">
          <span>{t("gradebook.filter.topic")}</span>
          <select
            value={topic}
            onChange={(e) => {
              setTopic(e.target.value);
              setPage(1);
            }}
          >
            <option value="">{t("gradebook.filter.allTopics")}</option>
            {topics.map((item) => (
              <option key={item.code} value={item.code}>
                {item.code}. {item.title}
              </option>
            ))}
          </select>
        </label>

        <label className="gradebook-filter-item">
          <span>{t("gradebook.filter.status")}</span>
          <select
            value={status}
            onChange={(e) => {
              setStatus(e.target.value as StatusFilter);
              setPage(1);
            }}
          >
            <option value="">{t("gradebook.filter.allStatuses")}</option>
            <option value="missing">{t("gradebook.filter.missing")}</option>
            <option value="pending">{t("gradebook.filter.pending")}</option>
            <option value="confirmed">{t("gradebook.filter.confirmed")}</option>
            <option value="unconfirmed">
              {t("gradebook.filter.unconfirmed")}
            </option>
          </select>
        </label>

        {data && (
          <span className="muted">
            {t("gradebook.count", { count: data.count })}
          </span>
        )}
      </div>

      {notice && (
        <p
          role="status"
          className={`alert ${notice.warn ? "alert-warn" : "alert-success"}`}
        >
          {notice.text}
        </p>
      )}
      {exportError && (
        <p role="alert" className="alert alert-error">
          {exportError}
        </p>
      )}
      {error && (
        <div role="alert" className="alert alert-error gradebook-error-row">
          <span>{error}</span>
          <button
            type="button"
            className="btn-secondary btn-sm"
            onClick={() => setVersion((v) => v + 1)}
          >
            {t("gradebook.retry")}
          </button>
        </div>
      )}

      {loading && !data && <Skeleton variant="table" lines={5} />}

      {data && data.results.length === 0 && (
        <p className="status">{t("gradebook.empty")}</p>
      )}

      {data && data.results.length > 0 && (
        <>
          <div className="scroll-x compact-table-wrap">
            <table className="table table-compact gradebook-table">
              <thead>
                <tr>
                  <th scope="col">{t("gradebook.col.student")}</th>
                  {data.columns.map((col) => (
                    <th key={col.key} scope="col" title={columnTitle(col)}>
                      {columnLabel(col)}
                    </th>
                  ))}
                  <th scope="col">{t("gradebook.col.practical")}</th>
                  <th scope="col">{t("gradebook.col.independent")}</th>
                  <th scope="col">{t("gradebook.col.knowledge")}</th>
                  <th scope="col">{t("gradebook.col.activity")}</th>
                  <th scope="col">{t("gradebook.col.recommended")}</th>
                  <th scope="col">{t("gradebook.col.total")}</th>
                  <th scope="col">{t("gradebook.col.action")}</th>
                </tr>
              </thead>
              <tbody>
                {data.results.map((row) => (
                  <tr key={row.student.id}>
                    <th scope="row" className="gradebook-student-cell">
                      <div>
                        <Link
                          to={`/sections/${sectionId}/students/${row.student.id}`}
                        >
                          {row.student.full_name}
                        </Link>
                      </div>
                      <div className="muted gradebook-hemis">
                        {row.student.hemis_id}
                      </div>
                    </th>
                    {data.columns.map((col) => (
                      <td key={col.key}>
                        <CellView cell={row.cells[col.key]} />
                      </td>
                    ))}
                    <td>{row.components.practical ?? "0.00"}</td>
                    <td>{row.components.independent ?? "0.00"}</td>
                    <td>{row.components.knowledge ?? "0.00"}</td>
                    <td>{row.components.activity ?? "0.00"}</td>
                    <td>{row.recommended}</td>
                    <td>
                      <div className="gradebook-total-wrap">
                        <div className="gradebook-total-cell">
                          <strong>{row.total}</strong>
                          <span
                            className={`badge ${row.confirmed ? "badge-ok" : "badge-idle"}`}
                          >
                            {row.confirmed
                              ? t("gradebook.badge.confirmed")
                              : t("gradebook.badge.recommended")}
                          </span>
                          {hasCertificateWarning(row.certificate_warning) && (
                            <span
                              className="badge badge-warn"
                              title={t("gradebook.badge.certificateBelowTitle")}
                            >
                              {t("gradebook.badge.certificateBelow")}
                            </span>
                          )}
                        </div>
                        {hasCertificateWarning(row.certificate_warning) && (
                          <p className="gradebook-cert-warning">
                            {t("gradebook.certificateWarning")}
                          </p>
                        )}
                      </div>
                    </td>
                    <td>
                      <button
                        type="button"
                        className="btn-secondary btn-sm"
                        onClick={(e) => {
                          triggerRef.current = e.currentTarget;
                          setNotice(null);
                          setActiveRow(row);
                        }}
                      >
                        {row.confirmed
                          ? t("gradebook.action.edit")
                          : t("gradebook.action.confirm")}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {data.num_pages > 1 && (
            <nav className="gradebook-pager" aria-label={t("gradebook.title")}>
              <button
                type="button"
                className="btn-secondary btn-sm"
                disabled={page <= 1 || loading}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                {t("gradebook.prev")}
              </button>
              <span className="muted">
                {t("gradebook.page", {
                  page: data.page,
                  total: data.num_pages,
                })}
              </span>
              <button
                type="button"
                className="btn-secondary btn-sm"
                disabled={page >= data.num_pages || loading}
                onClick={() => setPage((p) => Math.min(data.num_pages, p + 1))}
              >
                {t("gradebook.next")}
              </button>
            </nav>
          )}
        </>
      )}

      {activeRow && (
        <ConfirmScoreModal
          sectionId={sectionId}
          row={activeRow}
          returnFocusTo={triggerRef}
          onClose={() => setActiveRow(null)}
          onSaved={(savedScore, certificateWarning) => {
            const studentId = activeRow.student.id;
            const name = activeRow.student.full_name;
            setActiveRow(null);
            const saved = t("gradebook.modal.saved", {
              name,
              score: savedScore,
            });
            const warned = hasCertificateWarning(certificateWarning);
            setNotice({
              text: warned
                ? `${saved} ${t("gradebook.modal.certificateBelow")}`
                : saved,
              warn: warned,
            });
            setData((prev) =>
              prev
                ? {
                    ...prev,
                    results: prev.results.map((r) =>
                      r.student.id === studentId
                        ? {
                            ...r,
                            total: savedScore,
                            confirmed: true,
                            certificate_warning: certificateWarning,
                          }
                        : r,
                    ),
                  }
                : prev,
            );
            setVersion((v) => v + 1);
          }}
        />
      )}
    </section>
  );
}

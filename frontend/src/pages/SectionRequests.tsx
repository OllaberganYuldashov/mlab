/** SectionPage qismi: a'zolik so'rovlarini tasdiqlash yoki rad etish (SEC-04). */
import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import { t } from "../i18n";


interface Member {
  id: number;
  status: string;
  student: { id: number; hemis_id: string; full_name: string };
}
export function Requests({ sectionId, onDecided }: { sectionId: number; onDecided: () => void }) {
  const [rows, setRows] = useState<Member[] | null>(null);
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    const result = await api<{ results: Member[] }>(
      `/api/sections/${sectionId}/members?status=pending`,
    );
    setRows(result.ok ? result.data.results : []);
    setSelected(new Set());
  }, [sectionId]);

  useEffect(() => {
    let active = true;
    void (async () => {
      const result = await api<{ results: Member[] }>(
        `/api/sections/${sectionId}/members?status=pending`,
      );
      if (active) setRows(result.ok ? result.data.results : []);
    })();
    return () => {
      active = false;
    };
  }, [sectionId]);

  async function decide(decision: "approve" | "reject") {
    setMessage(null);
    setError(null);
    const result = await api<{ approved: number[]; rejected: number[]; skipped: number[] }>(
      `/api/sections/${sectionId}/members/decide`,
      { method: "POST", body: { ids: [...selected], decision } },
    );
    if (result.ok) {
      setMessage(
        t("section.requests.done", {
          approved: result.data.approved.length,
          rejected: result.data.rejected.length,
        }),
      );
      await load();
      onDecided();
    } else {
      const detail = (result.data as { detail?: unknown } | null)?.detail;
      setError(typeof detail === "string" ? detail : t("common.unexpectedError"));
    }
  }

  const toggle = (id: number) =>
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  return (
    <section className="card section-panel" aria-labelledby="requests-title">
      <h2 id="requests-title">{t("section.requests.title")}</h2>
      {rows && rows.length === 0 && (
        <p className="status">{t("section.requests.empty")}</p>
      )}
      {rows && rows.length > 0 && (
        <>
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={selected.size === rows.length}
              onChange={(e) => setSelected(e.target.checked ? new Set(rows.map((r) => r.id)) : new Set())}
            />{" "}
            {t("section.requests.selectAll")}
          </label>
          <div className="scroll-x compact-table-wrap">
            <table className="table table-compact">
              <thead>
                <tr>
                  <th scope="col" aria-label={t("section.requests.selectAll")} />
                  <th scope="col">{t("section.col.student")}</th>
                  <th scope="col">{t("section.col.hemis")}</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.id}>
                    <td>
                      <input
                        type="checkbox"
                        aria-label={r.student.full_name}
                        checked={selected.has(r.id)}
                        onChange={() => toggle(r.id)}
                      />
                    </td>
                    <td>{r.student.full_name}</td>
                    <td>{r.student.hemis_id}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="links">
            <button
              type="button"
              className="btn-primary"
              disabled={!selected.size}
              onClick={() => decide("approve")}
            >
              {t("section.requests.approve")}
            </button>
            <button
              type="button"
              className="btn-danger"
              disabled={!selected.size}
              onClick={() => decide("reject")}
            >
              {t("section.requests.reject")}
            </button>
          </p>
        </>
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
    </section>
  );
}

/** SectionPage qismi: guruh a'zolari ro'yxati va ular bilan amallar (SEC-07). */
import { useEffect, useState } from "react";
import { api } from "../api";
import { t } from "../i18n";
import type { Section } from "./SectionsPage";


interface Member {
  id: number;
  status: string;
  student: { id: number; hemis_id: string; full_name: string };
}
export function Members({
  section,
  others,
  version,
  onChanged,
}: {
  section: Section;
  others: Section[];
  version: number;
  onChanged: () => void;
}) {
  const [rows, setRows] = useState<Member[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    void (async () => {
      const result = await api<{ results: Member[] }>(
        `/api/sections/${section.id}/members?status=approved`,
      );
      if (active) setRows(result.ok ? result.data.results : []);
    })();
    return () => {
      active = false;
    };
  }, [section.id, version]);

  async function act(member: Member, path: string, body?: unknown) {
    setError(null);
    const result = await api(`/api/sections/${section.id}/members/${member.id}/${path}`, {
      method: "POST",
      body,
    });
    if (result.ok) onChanged();
    else {
      const detail = (result.data as { detail?: unknown } | null)?.detail;
      setError(typeof detail === "string" ? detail : t("common.unexpectedError"));
    }
  }

  return (
    <section className="card section-panel" aria-labelledby="members-title">
      <h2 id="members-title">{t("section.members.title")}</h2>
      {rows && rows.length === 0 && (
        <p className="status">{t("section.members.empty")}</p>
      )}
      {rows && rows.length > 0 && (
        <div className="scroll-x compact-table-wrap">
          <table className="table table-compact">
            <thead>
              <tr>
                <th scope="col">{t("section.col.student")}</th>
                <th scope="col">{t("section.col.hemis")}</th>
                <th scope="col">{t("section.members.moveTo")}</th>
                <th scope="col">{t("section.members.remove")}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((m) => (
                <tr key={m.id}>
                  <td>{m.student.full_name}</td>
                  <td>{m.student.hemis_id}</td>
                  <td>
                    <select
                      aria-label={`${t("section.members.moveTo")}: ${m.student.full_name}`}
                      value=""
                      onChange={(e) => {
                        if (e.target.value)
                          void act(m, "move", {
                            target_section: Number(e.target.value),
                          });
                      }}
                    >
                      <option value="">{t("section.members.moveChoose")}</option>
                      {others.map((o) => (
                        <option key={o.id} value={o.id}>
                          {o.name}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td>
                    <button
                      type="button"
                      className="btn-danger btn-sm"
                      onClick={() => void act(m, "remove")}
                    >
                      {t("section.members.remove")}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {error && (
        <p role="alert" className="alert alert-error">
          {error}
        </p>
      )}
    </section>
  );
}

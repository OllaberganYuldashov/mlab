/** SectionPage qismi: guruh a'zolari ro'yxati va ular bilan amallar (SEC-07, UI-11 #355). */
import { useEffect, useRef, useState } from "react";
import { api, type ApiSchema } from "../api";
import { t } from "../i18n";
import { Link } from "../Link";
import type { Section } from "./SectionsPage";

type Member = ApiSchema<"Member">;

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
  const [pendingRemove, setPendingRemove] = useState<Member | null>(null);
  const dialogRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    let active = true;
    void (async () => {
      const result = await api<ApiSchema<"PaginatedMemberList">>(
        `/api/sections/${section.id}/members?status=approved`,
      );
      if (active) setRows(result.ok ? result.data.results : []);
    })();
    return () => {
      active = false;
    };
  }, [section.id, version]);

  useEffect(() => {
    if (!pendingRemove) return;
    const dialog = dialogRef.current;
    const getFocusable = () =>
      Array.from(
        dialog?.querySelectorAll<HTMLElement>(
          'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ) ?? [],
      );
    getFocusable()[0]?.focus();

    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setPendingRemove(null);
        return;
      }
      if (event.key !== "Tab") return;
      const items = getFocusable();
      if (items.length === 0) return;
      const first = items[0];
      const last = items[items.length - 1];
      if (event.shiftKey) {
        if (
          document.activeElement === first ||
          !dialog?.contains(document.activeElement)
        ) {
          event.preventDefault();
          last?.focus();
        }
      } else if (
        document.activeElement === last ||
        !dialog?.contains(document.activeElement)
      ) {
        event.preventDefault();
        first?.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      triggerRef.current?.focus();
    };
  }, [pendingRemove]);

  async function act(member: Member, path: string, body?: unknown) {
    setError(null);
    const result = await api(
      `/api/sections/${section.id}/members/${member.id}/${path}`,
      {
        method: "POST",
        body,
      },
    );
    if (result.ok) onChanged();
    else {
      const detail = (result.data as { detail?: unknown } | null)?.detail;
      setError(
        typeof detail === "string" ? detail : t("common.unexpectedError"),
      );
    }
  }

  async function confirmRemove() {
    if (!pendingRemove) return;
    const target = pendingRemove;
    setPendingRemove(null);
    await act(target, "remove");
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
                  <td>
                    <Link
                      to={`/sections/${section.id}/students/${m.student.id}`}
                    >
                      {m.student.full_name}
                    </Link>
                  </td>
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
                      <option value="">
                        {t("section.members.moveChoose")}
                      </option>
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
                      onClick={(e) => {
                        triggerRef.current = e.currentTarget;
                        setPendingRemove(m);
                      }}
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
      {pendingRemove && (
        <div className="confirm-backdrop">
          <div
            ref={dialogRef}
            className="card confirm-dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="confirm-remove-title"
          >
            <h3 id="confirm-remove-title">
              {t("section.members.removeConfirmTitle")}
            </h3>
            <p>
              {t("section.members.removeConfirmBody", {
                name: pendingRemove.student.full_name,
              })}
            </p>
            <div className="links">
              <button
                type="button"
                className="btn-danger"
                onClick={() => void confirmRemove()}
              >
                {t("section.members.removeConfirmOk")}
              </button>
              <button
                type="button"
                className="btn-secondary"
                onClick={() => setPendingRemove(null)}
              >
                {t("announcements.cancel")}
              </button>
            </div>
          </div>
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

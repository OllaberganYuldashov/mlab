/** MON-01, SEC, NFR-12 (UI-12 #356): o'qituvchi bosh sahifasi — guruhlar xulosasi va jonli panelga o'tish. */
import { useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";
import { t } from "../i18n";
import { Link } from "../Link";
import type { Section } from "./SectionsPage";

export default function TeacherHome({ canCreate = true }: { canCreate?: boolean }) {
  const [sections, setSections] = useState<Section[] | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    void (async () => {
      try {
        const res = await api<ApiSchema<"PaginatedSectionList">>("/api/sections");
        if (!active) return;
        if (res.ok) setSections(res.data.results);
        else setFailed(true);
      } catch {
        if (active) setFailed(true);
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  return (
    <section aria-labelledby="teacher-home-title">
      <div className="section-header-row">
        <h2 id="teacher-home-title">{t("teacherHome.title")}</h2>
        <Link className="btn btn-secondary btn-sm" to="/sections">
          {t("teacherHome.manageAll")}
        </Link>
      </div>
      {failed && (
        <p role="alert" className="alert alert-error">
          {t("sections.loadError")}
        </p>
      )}
      {sections === null && !failed && (
        <p role="status" className="status">
          {t("common.loading")}
        </p>
      )}
      {sections && sections.length === 0 && (
        <div className="card">
          <p className="status">{t("teacherHome.empty")}</p>
          {canCreate && (
            <Link className="btn btn-primary btn-sm" to="/sections">
              {t("sections.create.title")}
            </Link>
          )}
        </div>
      )}
      {sections && sections.length > 0 && (
        <ul className="cards">
          {sections.map((s) => {
            const pending = s.pending_count ?? 0;
            const openWindows = s.open_windows_count ?? 0;
            const helpQueue = s.help_queue_count ?? 0;
            return (
              <li key={s.id} className="card teacher-section-card">
                <h3>{s.name}</h3>
                <dl className="teacher-section-stats">
                  <div>
                    <dt>{t("teacherHome.students")}</dt>
                    <dd>
                      {t("sections.members", {
                        approved: s.approved_count,
                        capacity: s.capacity ?? 0,
                      })}
                    </dd>
                  </div>
                  <div>
                    <dt>{t("teacherHome.pending")}</dt>
                    <dd>
                      <span className={`badge ${pending > 0 ? "badge-warn" : "badge-idle"}`}>
                        {pending}
                      </span>
                    </dd>
                  </div>
                  <div>
                    <dt>{t("teacherHome.openWindows")}</dt>
                    <dd>
                      <span className={`badge ${openWindows > 0 ? "badge-open" : "badge-idle"}`}>
                        {openWindows}
                      </span>
                    </dd>
                  </div>
                  <div>
                    <dt>{t("teacherHome.helpQueue")}</dt>
                    <dd>
                      <span className={`badge ${helpQueue > 0 ? "badge-bad" : "badge-idle"}`}>
                        {helpQueue}
                      </span>
                    </dd>
                  </div>
                </dl>
                <div className="links">
                  <Link
                    className="btn btn-primary btn-sm"
                    to={`/sections/${s.id}/monitor`}
                  >
                    {t("monitor.open")}
                  </Link>
                  <Link
                    className="btn btn-secondary btn-sm"
                    to={`/sections/${s.id}`}
                  >
                    {t("sections.open")}
                  </Link>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}

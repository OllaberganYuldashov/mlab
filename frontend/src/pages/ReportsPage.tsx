/** O'qituvchi hisobotlari sahifasi (RPT-01, RPT-02; I5-12, #311): guruh va talaba Excel/PDF eksporti. */
import { useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import { t } from "../i18n";
import { useLocation } from "../router";
import { Skeleton } from "../ui";

type Section = ApiSchema<"Section">;
type Member = ApiSchema<"Member">;
type DownloadKey = "group-xlsx" | "group-pdf" | "student-xlsx" | "student-pdf";

function parseSectionQuery(search: string): number | null {
  const raw = new URLSearchParams(search).get("section");
  if (!raw || !/^\d+$/.test(raw)) return null;
  return Number(raw);
}

export default function ReportsPage() {
  const { search } = useLocation();
  const requestedSectionId = parseSectionQuery(search);

  const [sections, setSections] = useState<Section[] | null>(null);
  const [sectionsLoading, setSectionsLoading] = useState(true);
  const [sectionsError, setSectionsError] = useState(false);
  const [sectionsVersion, setSectionsVersion] = useState(0);
  const [selectedSectionId, setSelectedSectionId] = useState<number | null>(null);

  const [members, setMembers] = useState<Member[] | null>(null);
  const [membersLoading, setMembersLoading] = useState(false);
  const [membersError, setMembersError] = useState(false);
  const [membersVersion, setMembersVersion] = useState(0);
  const [selectedStudentId, setSelectedStudentId] = useState<number | null>(null);

  const [busyKey, setBusyKey] = useState<DownloadKey | null>(null);
  const [groupError, setGroupError] = useState<string | null>(null);
  const [studentError, setStudentError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    void (async () => {
      setSectionsLoading(true);
      setSectionsError(false);
      try {
        const res = await api<ApiSchema<"PaginatedSectionList">>("/api/sections");
        if (!active) return;
        if (res.ok) {
          const list = res.data.results;
          setSections(list);
          setSelectedSectionId((prev) => {
            if (requestedSectionId !== null && list.some((s) => s.id === requestedSectionId)) {
              return requestedSectionId;
            }
            if (prev !== null && list.some((s) => s.id === prev)) {
              return prev;
            }
            return list[0]?.id ?? null;
          });
        } else {
          setSectionsError(true);
        }
      } catch {
        if (active) setSectionsError(true);
      } finally {
        if (active) setSectionsLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [sectionsVersion, requestedSectionId]);

  useEffect(() => {
    if (selectedSectionId === null) return;
    let active = true;
    void (async () => {
      setMembersLoading(true);
      setMembersError(false);
      setMembers(null);
      setSelectedStudentId(null);
      try {
        const res = await api<ApiSchema<"PaginatedMemberList">>(
          `/api/sections/${selectedSectionId}/members?status=approved`,
        );
        if (!active) return;
        if (res.ok) {
          const list = res.data.results;
          setMembers(list);
          setSelectedStudentId(list[0]?.student.id ?? null);
        } else {
          setMembersError(true);
        }
      } catch {
        if (active) setMembersError(true);
      } finally {
        if (active) setMembersLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [selectedSectionId, membersVersion]);

  async function downloadReport(
    key: DownloadKey,
    url: string,
    filename: string,
    target: "group" | "student",
  ) {
    const setErr = target === "group" ? setGroupError : setStudentError;
    setBusyKey(key);
    setErr(null);
    try {
      const response = await fetch(url, { credentials: "same-origin" });
      if (response.status === 429) {
        setErr(t("reports.error.tooMany"));
        return;
      }
      if (!response.ok) {
        setErr(t("reports.error.download"));
        return;
      }
      const blob = await response.blob();
      const objectUrl = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = objectUrl;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(objectUrl);
    } catch {
      setErr(t("common.networkError"));
    } finally {
      setBusyKey(null);
    }
  }

  const canDownloadGroup = selectedSectionId !== null && busyKey === null;
  const canDownloadStudent =
    selectedSectionId !== null &&
    selectedStudentId !== null &&
    !membersLoading &&
    busyKey === null;

  return (
    <main id="main" tabIndex={-1} className="app app-wide">
      <Breadcrumbs
        items={[
          { label: t("nav.home"), to: "/" },
          { label: t("nav.reports") },
        ]}
      />
      <h1>{t("reports.title")}</h1>
      <p className="status">{t("reports.subtitle")}</p>

      {sectionsLoading && !sections && <Skeleton variant="card" lines={3} />}

      {sectionsError && (
        <div role="alert" className="alert alert-error reports-error-row">
          <span>{t("reports.sectionsLoadError")}</span>
          <button
            type="button"
            className="btn-secondary btn-sm"
            onClick={() => setSectionsVersion((v) => v + 1)}
          >
            {t("common.retry")}
          </button>
        </div>
      )}

      {sections && sections.length === 0 && (
        <p className="card status">{t("reports.noSections")}</p>
      )}

      {sections && sections.length > 0 && selectedSectionId !== null && (
        <>
          <div className="card reports-toolbar">
            <div className="field">
              <label htmlFor="reports-section">{t("reports.sectionLabel")}</label>
              <select
                id="reports-section"
                value={String(selectedSectionId)}
                disabled={busyKey !== null}
                onChange={(e) => {
                  setSelectedSectionId(Number(e.target.value));
                  setGroupError(null);
                  setStudentError(null);
                }}
              >
                {sections.map((section) => (
                  <option key={section.id} value={String(section.id)}>
                    {section.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="reports-grid">
            <section className="card reports-card" aria-labelledby="group-report-title">
              <h2 id="group-report-title">{t("reports.group.title")}</h2>
              <p className="status">{t("reports.group.description")}</p>
              {groupError && (
                <p role="alert" className="alert alert-error">
                  {groupError}
                </p>
              )}
              <div className="reports-actions">
                <button
                  type="button"
                  className="btn-primary"
                  disabled={!canDownloadGroup}
                  onClick={() =>
                    void downloadReport(
                      "group-xlsx",
                      `/api/sections/${selectedSectionId}/reports/group.xlsx`,
                      `guruh-${selectedSectionId}.xlsx`,
                      "group",
                    )
                  }
                >
                  {busyKey === "group-xlsx"
                    ? t("reports.downloading")
                    : t("reports.downloadExcel")}
                </button>
                <button
                  type="button"
                  className="btn-secondary"
                  disabled={!canDownloadGroup}
                  onClick={() =>
                    void downloadReport(
                      "group-pdf",
                      `/api/sections/${selectedSectionId}/reports/group.pdf`,
                      `guruh-${selectedSectionId}.pdf`,
                      "group",
                    )
                  }
                >
                  {busyKey === "group-pdf"
                    ? t("reports.downloading")
                    : t("reports.downloadPdf")}
                </button>
              </div>
            </section>

            <section className="card reports-card" aria-labelledby="student-report-title">
              <h2 id="student-report-title">{t("reports.student.title")}</h2>
              <p className="status">{t("reports.student.description")}</p>

              {membersLoading && <Skeleton variant="lines" lines={2} />}

              {membersError && (
                <div role="alert" className="alert alert-error reports-error-row">
                  <span>{t("reports.student.loadError")}</span>
                  <button
                    type="button"
                    className="btn-secondary btn-sm"
                    onClick={() => setMembersVersion((v) => v + 1)}
                  >
                    {t("common.retry")}
                  </button>
                </div>
              )}

              {members && members.length === 0 && (
                <p className="status">{t("reports.student.empty")}</p>
              )}

              {members && members.length > 0 && selectedStudentId !== null && (
                <div className="field">
                  <label htmlFor="reports-student">{t("reports.student.selectLabel")}</label>
                  <select
                    id="reports-student"
                    value={String(selectedStudentId)}
                    disabled={busyKey !== null}
                    onChange={(e) => {
                      setSelectedStudentId(Number(e.target.value));
                      setStudentError(null);
                    }}
                  >
                    {members.map((member) => (
                      <option key={member.student.id} value={String(member.student.id)}>
                        {member.student.full_name} ({member.student.hemis_id})
                      </option>
                    ))}
                  </select>
                </div>
              )}

              {studentError && (
                <p role="alert" className="alert alert-error">
                  {studentError}
                </p>
              )}

              <div className="reports-actions">
                <button
                  type="button"
                  className="btn-primary"
                  disabled={!canDownloadStudent}
                  onClick={() => {
                    if (selectedStudentId === null) return;
                    void downloadReport(
                      "student-xlsx",
                      `/api/sections/${selectedSectionId}/students/${selectedStudentId}/report.xlsx`,
                      `talaba-${selectedSectionId}-${selectedStudentId}.xlsx`,
                      "student",
                    );
                  }}
                >
                  {busyKey === "student-xlsx"
                    ? t("reports.downloading")
                    : t("reports.downloadExcel")}
                </button>
                <button
                  type="button"
                  className="btn-secondary"
                  disabled={!canDownloadStudent}
                  onClick={() => {
                    if (selectedStudentId === null) return;
                    void downloadReport(
                      "student-pdf",
                      `/api/sections/${selectedSectionId}/students/${selectedStudentId}/report.pdf`,
                      `talaba-${selectedSectionId}-${selectedStudentId}.pdf`,
                      "student",
                    );
                  }}
                >
                  {busyKey === "student-pdf"
                    ? t("reports.downloading")
                    : t("reports.downloadPdf")}
                </button>
              </div>
            </section>
          </div>
        </>
      )}
    </main>
  );
}

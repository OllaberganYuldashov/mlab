import { useCallback, useEffect, useRef, useState } from "react";
import Breadcrumbs from "../Breadcrumbs";
import AnnouncementsPanel from "../chat/AnnouncementsPanel";
import LabCommentsPanel from "../chat/LabCommentsPanel";
import { showTime } from "../datetime";
import { t } from "../i18n";
import AssignmentPanel from "../lab/AssignmentPanel";
import { notebookCode } from "../lab/checker";
import LabTabs, { type LeftTab } from "../lab/LabTabs";
import NotebookView from "../lab/NotebookView";
import { SaveIndicator } from "../lab/SaveIndicator";
import StreamlitPanel from "../lab/StreamlitPanel";
import SubmitPanel from "../lab/SubmitPanel";
import TeacherMessages from "../lab/TeacherMessages";
import TutorPanel from "../lab/TutorPanel";
import { useAssignment } from "../lab/useAssignment";
import { useLabActivity } from "../lab/useLabActivity";
import { useLabHelp } from "../lab/useLabHelp";
import { useLabNotebook } from "../lab/useLabNotebook";
import { TASK_MAX_WIDTH, TASK_MIN_WIDTH, useLabPanels } from "../lab/useLabPanels";
import { useLabPaste } from "../lab/useLabPaste";
import { useSubmissions } from "../lab/useSubmissions";
import { Link } from "../Link";
import { StudentConnection } from "../live/ConnectionIndicator";
import { usePresence } from "../live/presence";
import PreviewBanner from "../PreviewBanner";
import { SequenceLockedView } from "../SequenceLockedView";
import { ErrorState, Skeleton } from "../ui";

/** LAB-08: veb ilova paneli doim ko'rinadigan mavzu (A15, M22); boshqalarida — `# app.py` katagi bo'lsa. */
const APP_TOPICS = new Set(["M22"]);

/**
 * LAB-07: laboratoriya sahifasi — chapda topshiriq sharti va qadamlar, o'rtada notebook, o'ngda AI tutor joyi (I4).
 * Oyna yopiq bo'lsa (ACC-02/05) — notebook emas, keyingi ochilish vaqti. Topshiriq formati (assignment.yaml) — I3.
 */
export default function LabPage({
  code,
  previewSectionId,
}: {
  code: string;
  previewSectionId?: number;
}) {
  const isPreview = previewSectionId !== undefined;
  usePresence(isPreview ? null : { kind: "lab", topic: code }); // #582 (MON-10)
  const notebook = useLabNotebook(code, isPreview);
  const { loaded, error, policy, canSave, getNotebook } = notebook;
  const { onStep, onRunError, onRunOk } = useLabActivity(
    code,
    canSave,
    Boolean(loaded?.work.proctored),
  );
  const paste = useLabPaste({
    code,
    work: loaded?.work ?? null,
    canSave,
    appendCode: notebook.appendCode,
  });
  const panels = useLabPanels();
  const { taskCollapsed, tutorCollapsed, toggleTask, toggleTutor, openTask } = panels;

  const [leftTab, setLeftTab] = useState<LeftTab>("task");
  const title = loaded?.topic ? `${code}. ${loaded.topic.title}` : code;
  const lab = loaded?.topic?.lab;
  const isOpenLab = Boolean(loaded && policy && policy !== "closed");

  const getSubmissionCode = useCallback(
    () => notebookCode(getNotebook()),
    [getNotebook],
  );

  const assignmentCtrl = useAssignment({
    code,
    previewSectionId,
    getNotebook,
    onStep: isPreview ? undefined : onStep,
    onError: isPreview ? undefined : onRunError,
    onOk: isPreview ? undefined : onRunOk,
    enabled: isOpenLab,
  });

  const hasAssignment = assignmentCtrl.state.kind === "ready";
  const submissionsCtrl = useSubmissions({
    code,
    previewSectionId,
    getCode: getSubmissionCode,
    onGraded: assignmentCtrl.refresh,
    enabled: isOpenLab && hasAssignment,
  });

  const helpCtrl = useLabHelp(code, !isPreview && isOpenLab);

  // INT-02: javob berilmagan tushunish savoli bor bo'lsa "Urinishlar" tabini ochish
  const pendingUnderstandingId =
    submissionsCtrl.current?.status === "done" &&
    submissionsCtrl.current.understanding === "pending"
      ? submissionsCtrl.current.id
      : null;
  const shownUnderstanding = useRef<number | null>(null);
  useEffect(() => {
    if (
      pendingUnderstandingId !== null &&
      shownUnderstanding.current !== pendingUnderstandingId
    ) {
      shownUnderstanding.current = pendingUnderstandingId;
      setLeftTab("attempts");
    }
  }, [pendingUnderstandingId]);

  function handleCheck() {
    openTask();
    setLeftTab("task");
    void assignmentCtrl.check();
  }

  function handleSubmit() {
    openTask();
    setLeftTab("attempts");
    void submissionsCtrl.submit();
  }

  const helpSlot = (
    <button
      type="button"
      className={`${helpCtrl.waiting ? "btn-danger" : "btn-help"} btn-sm`}
      disabled={helpCtrl.busy || helpCtrl.state === null}
      onClick={() => void helpCtrl.toggle()}
    >
      {helpCtrl.waiting ? t("lab.help.cancel") : t("lab.help.ask")}
    </button>
  );

  const helpStatusText = helpCtrl.waiting
    ? t("lab.help.waiting", { time: showTime(helpCtrl.state?.requested_at ?? null) })
    : helpCtrl.state?.seen_at
      ? t("lab.help.seen")
      : null;

  const helpBanner =
    helpStatusText || helpCtrl.failed ? (
      <div className="lab-help-banner">
        {helpStatusText && (
          <p className="lab-help-status" aria-live="polite">
            {helpStatusText}
          </p>
        )}
        {helpCtrl.failed && (
          <p role="alert" className="error">
            {helpCtrl.failed}
          </p>
        )}
      </div>
    ) : null;

  return (
    <main id="main" tabIndex={-1} className="app lab">
      <div className="lab-header">
        <div className="lab-header-left">
          <Breadcrumbs
            items={
              isPreview
                ? [
                    { label: t("nav.home"), to: "/" },
                    { label: t("nav.sections"), to: "/sections" },
                    {
                      label: t("preview.sectionCrumb"),
                      to: `/sections/${previewSectionId}/windows`,
                    },
                    { label: `${code} — ${t("nav.lab")}` },
                  ]
                : [
                    { label: t("nav.home"), to: "/" },
                    { label: t("nav.topics"), to: "/topics" },
                    { label: code, to: `/topics/${code}` },
                    { label: t("nav.lab") },
                  ]
            }
          />
          <h1>{t("lab.title.page", { code: title })}</h1>
        </div>
        <div className="lab-header-right">
          {!isPreview && (
            <Link
              className="btn btn-secondary btn-sm lab-independent-link"
              to={`/labs/${code}/independent`}
            >
              {t("independent.link")}
            </Link>
          )}
          {isOpenLab && (
            <>
              <button
                type="button"
                className="btn-secondary btn-sm lab-panel-toggle"
                onClick={toggleTask}
                aria-expanded={!taskCollapsed}
              >
                {taskCollapsed
                  ? `» ${t("lab.panel.expandTask")}`
                  : `« ${t("lab.panel.collapseTask")}`}
              </button>
              {!isPreview && (
                <button
                  type="button"
                  className="btn-secondary btn-sm lab-panel-toggle"
                  onClick={toggleTutor}
                  aria-expanded={!tutorCollapsed}
                >
                  {tutorCollapsed
                    ? `« ${t("lab.panel.expandTutor")}`
                    : `${t("lab.panel.collapseTutor")} »`}
                </button>
              )}
            </>
          )}
        </div>
      </div>
      {isPreview && <PreviewBanner sectionId={previewSectionId} />}
      {error && error.kind === "not_found" && (
        <ErrorState
          title={t("lab.notFoundTitle")}
          description={error.message}
          action={{ label: t("notFound.backToTopics"), to: "/topics" }}
        />
      )}
      {error && error.kind === "locked" && (
        <SequenceLockedView lock={error.lock} currentTopic={code} />
      )}
      {error && error.kind === "forbidden" && (
        <ErrorState
          title={t("lab.noAccessTitle")}
          description={error.message}
          action={{ label: t("notFound.back"), to: "/" }}
        />
      )}
      {error && error.kind === "retryable" && (
        <ErrorState
          title={t("lab.loadErrorTitle")}
          description={error.message}
          action={{
            label: t("common.retry"),
            onClick: notebook.retry,
          }}
        />
      )}
      {!loaded && !error && <Skeleton variant="card" lines={5} />}
      {loaded && policy === "closed" && (
        <p role="status" className="lab-closed">
          {lab?.status === "upcoming" && lab.opens_at
            ? t("lab.closed.upcoming", { time: showTime(lab.opens_at) })
            : t("lab.closed.now")}
        </p>
      )}
      {loaded && policy && policy !== "closed" && (
        <div
          className="lab-layout"
          data-task-collapsed={taskCollapsed ? "true" : "false"}
          data-tutor-collapsed={isPreview || tutorCollapsed ? "true" : "false"}
          style={{ ["--task-width" as string]: `${panels.taskWidth}px` }}
        >
          {!taskCollapsed && (
            <>
              <section className="lab-task" aria-labelledby="lab-task-title">
                <div className="lab-panel-head">
                  <h2 id="lab-task-title">{t("lab.task.title")}</h2>
                  <button
                    type="button"
                    className="btn-secondary btn-sm lab-panel-toggle"
                    onClick={toggleTask}
                    aria-expanded="true"
                    aria-label={t("lab.panel.collapseTask")}
                    title={t("lab.panel.collapseTask")}
                  >
                    «
                  </button>
                </div>
                <LabTabs
                  active={leftTab}
                  onSelect={setLeftTab}
                  attempts={submissionsCtrl.history.length}
                  preview={isPreview}
                />

                {/* MON-05: o'qituvchi xabari qaysi tab ochiqligidan qat'i nazar ko'rinadi ("Topshirish" boshqa tabga o'tkazadi). */}
                {!isPreview && <TeacherMessages code={code} />}

                {leftTab === "task" && (
                  <div
                    id="lab-tabpanel-task"
                    role="tabpanel"
                    aria-labelledby="lab-tab-task"
                    className="lab-pane-body"
                  >
                    {!isPreview && <StudentConnection />}
                    {!isPreview && policy !== "on_time" && (
                      <p className="badge">{t(`lab.policy.${policy}`)}</p>
                    )}
                    <AssignmentPanel
                      code={code}
                      getNotebook={getNotebook}
                      onInsertCode={notebook.appendCode}
                      controller={assignmentCtrl}
                      hideActions
                    />
                    {!isPreview && (
                      <AnnouncementsPanel
                        url="/api/me/announcements"
                        socketPath="/ws/student"
                      />
                    )}
                    <p className="lab-lecture-link">
                      <Link to={`/topics/${code}`}>{t("lab.task.lecture")}</Link>
                    </p>
                  </div>
                )}

                {!isPreview && leftTab === "comments" && (
                  <div
                    id="lab-tabpanel-comments"
                    role="tabpanel"
                    aria-labelledby="lab-tab-comments"
                    className="lab-pane-body"
                  >
                    <LabCommentsPanel
                      code={code}
                      url={`/api/labs/${code}/comments`}
                      socketPath="/ws/student"
                      proctored={Boolean(loaded.work.proctored)}
                      onCopyToLab={paste.copyFromComment}
                      showWhenClosed
                    />
                  </div>
                )}

                {leftTab === "attempts" && (
                  <div
                    id="lab-tabpanel-attempts"
                    role="tabpanel"
                    aria-labelledby="lab-tab-attempts"
                    className="lab-pane-body"
                  >
                    {hasAssignment ? (
                      <SubmitPanel
                        code={code}
                        getCode={getSubmissionCode}
                        controller={submissionsCtrl}
                        hideSubmitButton
                        preview={isPreview}
                      />
                    ) : (
                      <p className="muted">{t("lab.task.placeholder")}</p>
                    )}
                  </div>
                )}
              </section>
              <div
                className="lab-resizer"
                role="separator"
                aria-orientation="vertical"
                aria-label={t("lab.task.resize")}
                aria-valuemin={TASK_MIN_WIDTH}
                aria-valuemax={TASK_MAX_WIDTH}
                aria-valuenow={panels.taskWidth}
                tabIndex={0}
                onPointerDown={panels.startResize}
                onKeyDown={(e) => {
                  if (e.key === "ArrowRight") panels.growTask(24);
                  if (e.key === "ArrowLeft") panels.growTask(-24);
                }}
              />
            </>
          )}
          <section className="lab-main" aria-label={t("lab.notebook")}>
            {!isPreview && loaded.work.proctored && (
              <p className="badge">{t("lab.proctored")}</p>
            )}
            {paste.pasteBlocked && (
              <p role="alert" className="error">
                {paste.pasteBlocked}
              </p>
            )}
            {paste.chatCopyNotice && (
              <p role="status" className="alert alert-success">
                {paste.chatCopyNotice}
              </p>
            )}
            <NotebookView
              key={notebook.viewKey}
              initial={notebook.initial ?? loaded.notebook}
              onCheck={assignmentCtrl.tests.length > 0 ? handleCheck : undefined}
              checking={assignmentCtrl.checking}
              onSubmit={hasAssignment ? handleSubmit : undefined}
              submitting={submissionsCtrl.busy}
              helpSlot={isPreview ? undefined : helpSlot}
              banner={isPreview ? undefined : helpBanner}
              saveIndicator={
                isPreview ? undefined : (
                  <SaveIndicator status={notebook.status} onResolve={notebook.resolve} />
                )
              }
              onChange={notebook.change}
              onRun={notebook.run}
              onPaste={isPreview ? undefined : paste.onPaste}
              onError={isPreview ? undefined : onRunError}
              onOk={isPreview ? undefined : onRunOk}
            />
            {(APP_TOPICS.has(code) || notebook.hasApp) && (
              <StreamlitPanel getNotebook={getNotebook} />
            )}
          </section>
          {!isPreview && !tutorCollapsed && (
            <section className="lab-tutor" aria-labelledby="lab-tutor-title">
              <div className="lab-panel-head">
                <h2 id="lab-tutor-title">{t("lab.tutor.title")}</h2>
                <button
                  type="button"
                  className="btn-secondary btn-sm lab-panel-toggle"
                  onClick={toggleTutor}
                  aria-expanded="true"
                  aria-label={t("lab.panel.collapseTutor")}
                  title={t("lab.panel.collapseTutor")}
                >
                  »
                </button>
              </div>
              <TutorPanel
                key={code}
                code={code}
                getCode={() =>
                  getNotebook()
                    .cells
                    .filter((c) => c.type === "code" && c.source.trim())
                    .map((c) => c.source)
                    .join("\n\n")
                }
              />
            </section>
          )}
        </div>
      )}
    </main>
  );
}

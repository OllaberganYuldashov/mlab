import { type KeyboardEvent, useCallback, useEffect, useRef, useState } from "react";
import { api, type ApiSchema } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import { showTime } from "../datetime";
import { t } from "../i18n";
import { Activity, HEARTBEAT_MS } from "../lab/activity";
import { Autosave, SAVE_INTERVAL_MS, type SaveStatus } from "../lab/autosave";
import { type LabPolicy, watchLabWindow } from "../lab/windowWatch";
import { SaveIndicator } from "../lab/SaveIndicator";
import AssignmentPanel from "../lab/AssignmentPanel";
import { notebookCode } from "../lab/checker";
import SubmitPanel from "../lab/SubmitPanel";
import { useAssignment } from "../lab/useAssignment";
import { useLabHelp } from "../lab/useLabHelp";
import { useSubmissions } from "../lab/useSubmissions";
import TeacherMessages from "../lab/TeacherMessages";
import AnnouncementsPanel from "../chat/AnnouncementsPanel";
import {
  type ChatToLabPayload,
  consumePendingChatCode,
  evaluateChatCopy,
  nextChatTransferId,
  subscribeChatToLab,
} from "../chat/chatToLab";
import LabCommentsPanel from "../chat/LabCommentsPanel";
import NotebookView from "../lab/NotebookView";
import { pasteAllowed, reportPaste, reportTabHidden } from "../lab/paste";
import { getRuntime } from "../lab/runtime";
import { findAppSource } from "../lab/stlite";
import StreamlitPanel from "../lab/StreamlitPanel";
import TutorPanel from "../lab/TutorPanel";
import {
  type Notebook as NotebookState,
  emptyNotebook,
  newCellId,
} from "../lab/notebook";
import { Link } from "../Link";
import PreviewBanner from "../PreviewBanner";
import { StudentConnection } from "../live/ConnectionIndicator";
import { usePresence } from "../live/presence";
import {
  parseSequenceLock,
  type SequenceLockInfo,
} from "../sequenceLock";
import { SequenceLockedView } from "../SequenceLockedView";
import { ErrorState, Skeleton } from "../ui";

type LeftTab = "task" | "comments" | "attempts";
const LEFT_TABS: readonly LeftTab[] = ["task", "comments", "attempts"];

/** LAB-08: veb ilova paneli doim ko'rinadigan mavzu (A15, M22); boshqalarida — `# app.py` katagi bo'lsa. */
const APP_TOPICS = new Set(["M22"]);
const TASK_COLLAPSED_KEY = "mlab.lab.taskCollapsed";
const TUTOR_COLLAPSED_KEY = "mlab.lab.tutorCollapsed";

function readFlag(key: string): boolean {
  try {
    return window.localStorage.getItem(key) === "1";
  } catch {
    return false;
  }
}

function writeFlag(key: string, value: boolean): void {
  try {
    window.localStorage.setItem(key, value ? "1" : "0");
  } catch {
    // localStorage cheklangan muhitda jim o'tamiz.
  }
}

/** `LabWorkOut.notebook` JSONField (`unknown`) — `NotebookState | null` ga toraytiriladi. */
type Work = Omit<ApiSchema<"LabWorkOut">, "notebook"> & {
  notebook: NotebookState | null;
};

type TopicBrief = ApiSchema<"TopicBrief">;

interface Loaded {
  work: Work;
  topic: TopicBrief | undefined;
  notebook: NotebookState;
  version: number;
  dirty: boolean;
}

type LabLoadError =
  | { kind: "not_found"; message: string }
  | { kind: "locked"; lock: SequenceLockInfo }
  | { kind: "forbidden"; message: string }
  | { kind: "retryable"; message: string };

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
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const [error, setError] = useState<LabLoadError | null>(null);
  const [reload, setReload] = useState(0);
  usePresence(isPreview ? null : { kind: "lab", topic: code }); // #582 (MON-10)

  useEffect(() => {
    let active = true;
    void (async () => {
      if (isPreview) {
        const topics = await api<ApiSchema<"CourseTopics">>("/api/course/topics");
        if (!active) return;
        const notebook = emptyNotebook();
        setError(null);
        setLoaded({
          work: {
            version: 0,
            notebook,
            saved_at: null,
            policy: "practice",
            paste_limit: 0,
            proctored: false,
          },
          topic: topics.ok
            ? topics.data.topics.find((x) => x.code === code)
            : undefined,
          notebook,
          version: 0,
          dirty: false,
        });
        return;
      }
      const [work, topics] = await Promise.all([
        api<Work>(`/api/labs/${code}/work`),
        api<ApiSchema<"CourseTopics">>("/api/course/topics"),
      ]);
      if (!active) return;
      if (!work.ok) {
        const lock = parseSequenceLock(work);
        setError(
          lock
            ? { kind: "locked", lock }
            : work.networkError
              ? { kind: "retryable", message: t("common.networkError") }
              : work.status === 404
                ? { kind: "not_found", message: t("lecture.notFound") }
                : work.status === 403
                  ? { kind: "forbidden", message: t("topics.noAccess") }
                  : { kind: "retryable", message: t("common.unexpectedError") },
        );
        return;
      }
      setError(null);
      const start = Autosave.initial(code, work.data, emptyNotebook());
      setLoaded({
        work: work.data,
        topic: topics.ok
          ? topics.data.topics.find((x) => x.code === code)
          : undefined,
        ...start,
      });
    })();
    return () => {
      active = false;
    };
  }, [code, isPreview, reload]);

  // LAB-05: avtosaqlash — har 10 s (o'zgarish bo'lsa), har ishga tushirishda, tarmoq qaytganda, sahifadan chiqishda.
  const [status, setStatus] = useState<SaveStatus>({ kind: "idle" });
  const [notebookKey, setNotebookKey] = useState(0);
  const [shown, setShown] = useState<NotebookState | null>(null);
  const [taskWidth, setTaskWidth] = useState(290);
  const [taskCollapsed, setTaskCollapsed] = useState(() =>
    readFlag(TASK_COLLAPSED_KEY),
  );
  const [tutorCollapsed, setTutorCollapsed] = useState(() =>
    readFlag(TUTOR_COLLAPSED_KEY),
  );
  const saver = useRef<Autosave | null>(null);
  // AGR-01: "Tekshirish" notebook'ning eng so'nggi holatini oladi (saqlanmagan o'zgarishlar ham).
  const latest = useRef<NotebookState | null>(null);
  // LAB-08: tahrirdan keyin `onChange` yangilaydi; undan oldin — yuklangan notebook'dan.
  const [hasApp, setHasApp] = useState<boolean | null>(null);
  const canSave = !isPreview && loaded !== null && loaded.work.policy !== "closed";
  // NFR-02: laboratoriya ochiq bo'lsa Python fonda tayyorlanadi.
  useEffect(() => {
    if (canSave || (isPreview && loaded !== null)) getRuntime().warmup();
  }, [canSave, isPreview, loaded]);

  useEffect(() => {
    if (!loaded || !canSave) return;
    const autosave = new Autosave(code, loaded, setStatus);
    saver.current = autosave;
    const flush = () => void autosave.flush();
    const hidden = () => {
      if (document.visibilityState === "hidden") flush();
    };
    const timer = setInterval(() => autosave.tick(), SAVE_INTERVAL_MS);
    window.addEventListener("online", flush);
    document.addEventListener("visibilitychange", hidden);
    if (loaded.dirty) flush();
    return () => {
      clearInterval(timer);
      window.removeEventListener("online", flush);
      document.removeEventListener("visibilitychange", hidden);
      autosave.stop();
      saver.current = null;
    };
  }, [code, loaded, canSave]);

  // #594 (ACC-06): oyna o'zgarsa — avval oxirgi o'zgarishlar yuboriladi; qayta ochilsa saqlash davom etadi
  // (sahifa yopiq holatda ochilgan bo'lsa — qayta yuklanadi, lokal nusxa `Autosave.initial` da tiklanadi).
  const [opened, setOpened] = useState<{
    for: Loaded;
    policy: LabPolicy;
  } | null>(null);
  useEffect(() => {
    if (!loaded || isPreview) return;
    return watchLabWindow(code, {
      isClosed: () => !canSave || saver.current?.closed === true,
      onClosing: () => void saver.current?.flush(),
      onOpened: (next) => {
        if (!canSave) {
          setReload((r) => r + 1);
          return;
        }
        setOpened({ for: loaded, policy: next });
        saver.current?.resume();
      },
    });
  }, [code, loaded, canSave, isPreview]);

  // MON-06: o'qituvchi paneli uchun faollik — heartbeat, qadam, xato (xatosi laboratoriyani buzmaydi).
  const activity = useRef<Activity | null>(null);
  useEffect(() => {
    if (!canSave) return;
    const tracker = new Activity(code);
    activity.current = tracker;
    tracker.start();
    const timer = setInterval(() => tracker.tick(), HEARTBEAT_MS);
    return () => {
      clearInterval(timer);
      tracker.stop();
      activity.current = null;
    };
  }, [code, canSave]);
  const onStep = useCallback((key: string) => activity.current?.step(key), []);
  const onRunError = useCallback(
    (error: string) => activity.current?.error(error),
    [],
  );
  const onRunOk = useCallback(() => activity.current?.ok(), []);

  // INT-05, ACC-09: nazorat rejimida boshqa tab yoki oynaga o'tish qayd qilinadi (server ham tekshiradi).
  const proctored = Boolean(loaded?.work.proctored) && canSave;
  useEffect(() => {
    if (!proctored) return;
    const onVisibility = () => {
      if (document.visibilityState === "hidden") reportTabHidden(code);
    };
    document.addEventListener("visibilitychange", onVisibility);
    return () => document.removeEventListener("visibilitychange", onVisibility);
  }, [code, proctored]);

  // INT-01, ACC-09: har paste qayd qilinadi; chegaradan katta yoki nazorat rejimida — rad.
  const [pasteBlocked, setPasteBlocked] = useState<string | null>(null);
  const [chatCopyNotice, setChatCopyNotice] = useState<string | null>(null);
  const handledTransfers = useRef(new Set<string>());
  const onPaste = useCallback(
    (cell: string, size: number) => {
      if (!loaded) return true;
      reportPaste(code, cell, size);
      const rules = {
        limit: loaded.work.paste_limit,
        proctored: loaded.work.proctored,
      };
      const allowed = pasteAllowed(size, rules);
      if (!allowed) setChatCopyNotice(null);
      setPasteBlocked(
        allowed
          ? null
          : rules.proctored
            ? t("lab.paste.proctored")
            : t("lab.paste.tooLarge", { limit: rules.limit, size }),
      );
      return allowed;
    },
    [code, loaded],
  );

  // COM-09, INT-01, ACC-09 (#607): chatdan "Laboratoriyaga nusxalash" orqali kelgan kod.
  const applyChatTransfer = useCallback(
    (payload: ChatToLabPayload) => {
      if (!loaded || !canSave) return;
      if (handledTransfers.current.has(payload.id)) return;
      handledTransfers.current.add(payload.id);
      const rules = {
        limit: loaded.work.paste_limit ?? 200,
        proctored: Boolean(loaded.work.proctored),
      };
      const decision = evaluateChatCopy(payload.code, payload.authorRole, rules);
      if (!decision.allowed) {
        reportPaste(code, "chat", decision.size, payload.messageId);
        setChatCopyNotice(null);
        setPasteBlocked(
          decision.reason === "proctored"
            ? t("lab.paste.proctored")
            : t("lab.paste.tooLarge", {
                limit: rules.limit,
                size: decision.size,
              }),
        );
        return;
      }
      const cellId = newCellId();
      reportPaste(code, cellId, decision.size, payload.messageId);
      const base = latest.current ?? loaded.notebook;
      const next: NotebookState = {
        ...base,
        cells: [
          ...base.cells,
          { id: cellId, type: "code", source: payload.code },
        ],
      };
      latest.current = next;
      saver.current?.change(next);
      setShown(next);
      setNotebookKey((k) => k + 1);
      setPasteBlocked(null);
      setChatCopyNotice(t("lab.chatCopy.added"));
    },
    [code, loaded, canSave],
  );

  useEffect(() => {
    if (!loaded || !canSave) return;
    let active = true;
    queueMicrotask(() => {
      if (!active) return;
      const pending = consumePendingChatCode();
      if (pending) applyChatTransfer(pending);
    });
    const unsubscribe = subscribeChatToLab(applyChatTransfer);
    return () => {
      active = false;
      unsubscribe();
    };
  }, [loaded, canSave, applyChatTransfer]);

  function resolve(keepMine: boolean) {
    if (status.kind !== "conflict" || !saver.current) return;
    const notebook = saver.current.resolve(
      keepMine,
      status.serverVersion,
      status.serverNotebook,
    );
    if (!keepMine) {
      latest.current = notebook;
      setShown(notebook);
      setNotebookKey((k) => k + 1);
    }
  }

  const insertCode = useCallback(
    (snippet: string) => {
      if (!loaded) return;
      const base = latest.current ?? loaded.notebook;
      const next: NotebookState = {
        ...base,
        cells: [
          ...base.cells,
          { id: newCellId(), type: "code", source: snippet },
        ],
      };
      latest.current = next;
      saver.current?.change(next);
      setShown(next);
      setNotebookKey((k) => k + 1);
    },
    [loaded],
  );

  function toggleTask() {
    setTaskCollapsed((prev) => {
      const next = !prev;
      writeFlag(TASK_COLLAPSED_KEY, next);
      return next;
    });
  }

  function toggleTutor() {
    setTutorCollapsed((prev) => {
      const next = !prev;
      writeFlag(TUTOR_COLLAPSED_KEY, next);
      return next;
    });
  }

  const resizeCleanupRef = useRef<(() => void) | null>(null);
  useEffect(() => () => resizeCleanupRef.current?.(), []);

  function startResize(event: React.PointerEvent<HTMLDivElement>) {
    resizeCleanupRef.current?.();
    const startX = event.clientX;
    const startW = taskWidth;
    const onMove = (e: PointerEvent) => {
      setTaskWidth(Math.max(220, Math.min(520, startW + (e.clientX - startX))));
    };
    const cleanup = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", cleanup);
      if (resizeCleanupRef.current === cleanup) {
        resizeCleanupRef.current = null;
      }
    };
    resizeCleanupRef.current = cleanup;
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", cleanup);
  }

  const [leftTab, setLeftTab] = useState<LeftTab>("task");
  const title = loaded?.topic ? `${code}. ${loaded.topic.title}` : code;
  const policy =
    opened && opened.for === loaded ? opened.policy : loaded?.work.policy;
  const lab = loaded?.topic?.lab;
  const isOpenLab = Boolean(loaded && policy && policy !== "closed");

  const getNotebook = useCallback(
    () => latest.current ?? loaded?.notebook ?? emptyNotebook(),
    [loaded],
  );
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

  const handleCheck = useCallback(() => {
    if (taskCollapsed) {
      setTaskCollapsed(false);
      writeFlag(TASK_COLLAPSED_KEY, false);
    }
    setLeftTab("task");
    void assignmentCtrl.check();
  }, [assignmentCtrl, taskCollapsed]);

  const handleSubmit = useCallback(() => {
    if (taskCollapsed) {
      setTaskCollapsed(false);
      writeFlag(TASK_COLLAPSED_KEY, false);
    }
    setLeftTab("attempts");
    void submissionsCtrl.submit();
  }, [submissionsCtrl, taskCollapsed]);

  const visibleTabs: readonly LeftTab[] = isPreview ? ["task", "attempts"] : LEFT_TABS;

  function onTabKeyDown(event: KeyboardEvent<HTMLButtonElement>, current: LeftTab) {
    const idx = visibleTabs.indexOf(current);
    let nextIdx = -1;
    if (event.key === "ArrowRight") nextIdx = (idx + 1) % visibleTabs.length;
    else if (event.key === "ArrowLeft")
      nextIdx = (idx - 1 + visibleTabs.length) % visibleTabs.length;
    else if (event.key === "Home") nextIdx = 0;
    else if (event.key === "End") nextIdx = visibleTabs.length - 1;
    if (nextIdx === -1) return;
    event.preventDefault();
    const nextTab = visibleTabs[nextIdx];
    if (!nextTab) return;
    setLeftTab(nextTab);
    document.getElementById(`lab-tab-${nextTab}`)?.focus();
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
            onClick: () => {
              setError(null);
              setReload((n) => n + 1);
            },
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
          style={{ ["--task-width" as string]: `${taskWidth}px` }}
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
                <div
                  className="lab-pane-tabs"
                  role="tablist"
                  aria-label={t("lab.tabs.label")}
                >
                  <button
                    type="button"
                    role="tab"
                    id="lab-tab-task"
                    aria-controls="lab-tabpanel-task"
                    aria-selected={leftTab === "task"}
                    tabIndex={leftTab === "task" ? 0 : -1}
                    className="lab-pane-tab"
                    onClick={() => setLeftTab("task")}
                    onKeyDown={(e) => onTabKeyDown(e, "task")}
                  >
                    {t("lab.tabs.task")}
                  </button>
                  {!isPreview && (
                    <button
                      type="button"
                      role="tab"
                      id="lab-tab-comments"
                      aria-controls="lab-tabpanel-comments"
                      aria-selected={leftTab === "comments"}
                      tabIndex={leftTab === "comments" ? 0 : -1}
                      className="lab-pane-tab"
                      onClick={() => setLeftTab("comments")}
                      onKeyDown={(e) => onTabKeyDown(e, "comments")}
                    >
                      {t("lab.tabs.comments")}
                    </button>
                  )}
                  <button
                    type="button"
                    role="tab"
                    id="lab-tab-attempts"
                    aria-controls="lab-tabpanel-attempts"
                    aria-selected={leftTab === "attempts"}
                    tabIndex={leftTab === "attempts" ? 0 : -1}
                    className="lab-pane-tab"
                    onClick={() => setLeftTab("attempts")}
                    onKeyDown={(e) => onTabKeyDown(e, "attempts")}
                  >
                    <span>{t("lab.tabs.attempts")}</span>
                    {submissionsCtrl.history.length > 0 && (
                      <span className="tab-count">
                        {submissionsCtrl.history.length}
                      </span>
                    )}
                  </button>
                </div>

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
                      onInsertCode={insertCode}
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
                      onCopyToLab={(snippet, authorRole, messageId) =>
                        applyChatTransfer({
                          id: nextChatTransferId(),
                          code: snippet,
                          authorRole,
                          ...(messageId !== undefined ? { messageId } : {}),
                          createdAt: Date.now(),
                        })
                      }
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
                aria-valuemin={220}
                aria-valuemax={520}
                aria-valuenow={taskWidth}
                tabIndex={0}
                onPointerDown={startResize}
                onKeyDown={(e) => {
                  if (e.key === "ArrowRight")
                    setTaskWidth((w) => Math.min(520, w + 24));
                  if (e.key === "ArrowLeft")
                    setTaskWidth((w) => Math.max(220, w - 24));
                }}
              />
            </>
          )}
          <section className="lab-main" aria-label={t("lab.notebook")}>
            {!isPreview && loaded.work.proctored && (
              <p className="badge">{t("lab.proctored")}</p>
            )}
            {pasteBlocked && (
              <p role="alert" className="error">
                {pasteBlocked}
              </p>
            )}
            {chatCopyNotice && (
              <p role="status" className="alert alert-success">
                {chatCopyNotice}
              </p>
            )}
            <NotebookView
              key={notebookKey}
              initial={shown ?? loaded.notebook}
              onCheck={assignmentCtrl.tests.length > 0 ? handleCheck : undefined}
              checking={assignmentCtrl.checking}
              onSubmit={hasAssignment ? handleSubmit : undefined}
              submitting={submissionsCtrl.busy}
              helpSlot={isPreview ? undefined : helpSlot}
              banner={isPreview ? undefined : helpBanner}
              saveIndicator={
                isPreview ? undefined : (
                  <SaveIndicator status={status} onResolve={resolve} />
                )
              }
              onChange={(nb) => {
                latest.current = nb;
                saver.current?.change(nb);
                setHasApp(findAppSource(nb) !== null);
              }}
              onRun={(nb) => {
                latest.current = nb;
                saver.current?.change(nb);
                void saver.current?.flush();
              }}
              onPaste={isPreview ? undefined : onPaste}
              onError={isPreview ? undefined : onRunError}
              onOk={isPreview ? undefined : onRunOk}
            />
            {(APP_TOPICS.has(code) ||
              (hasApp ?? findAppSource(shown ?? loaded.notebook) !== null)) && (
              <StreamlitPanel
                getNotebook={() => latest.current ?? loaded.notebook}
              />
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
                  (latest.current ?? loaded.notebook).cells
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

/**
 * LAB-05, ACC-06 (#767): laboratoriya notebook'i — yuklash, avtosaqlash, oyna kuzatuvi va joriy holat.
 *
 * Eng so'nggi holat `getNotebook()` da (saqlanmagan o'zgarishlar ham); tashqaridan o'zgartirilsa
 * (katak qo'shish, serverdagi nusxani olish) `viewKey` oshadi va `NotebookView` qaytadan ochiladi.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { api, type ApiSchema } from "../api";
import { t } from "../i18n";
import { parseSequenceLock, type SequenceLockInfo } from "../sequenceLock";
import { Autosave, SAVE_INTERVAL_MS, type SaveStatus } from "./autosave";
import {
  emptyNotebook,
  newCellId,
  type Notebook as NotebookState,
} from "./notebook";
import { getRuntime } from "./runtime";
import { findAppSource } from "./stlite";
import { type LabPolicy, watchLabWindow } from "./windowWatch";

/** `LabWorkOut.notebook` JSONField (`unknown`) — `NotebookState | null` ga toraytiriladi. */
type Work = Omit<ApiSchema<"LabWorkOut">, "notebook"> & {
  notebook: NotebookState | null;
};

type TopicBrief = ApiSchema<"TopicBrief">;

export interface Loaded {
  work: Work;
  topic: TopicBrief | undefined;
  notebook: NotebookState;
  version: number;
  dirty: boolean;
}

export type LabLoadError =
  | { kind: "not_found"; message: string }
  | { kind: "locked"; lock: SequenceLockInfo }
  | { kind: "forbidden"; message: string }
  | { kind: "retryable"; message: string };

export function useLabNotebook(code: string, isPreview: boolean) {
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const [error, setError] = useState<LabLoadError | null>(null);
  const [reload, setReload] = useState(0);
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
  const [viewKey, setViewKey] = useState(0);
  const [shown, setShown] = useState<NotebookState | null>(null);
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

  const getNotebook = useCallback(
    () => latest.current ?? loaded?.notebook ?? emptyNotebook(),
    [loaded],
  );

  /** Tashqi o'zgarish: ko'rinish yangi notebook bilan qayta ochiladi. */
  const show = useCallback((notebook: NotebookState) => {
    latest.current = notebook;
    setShown(notebook);
    setViewKey((k) => k + 1);
  }, []);

  /** Oxiriga kod katagi qo'shadi (INT-01, COM-09, topshiriq namunasi). */
  const appendCode = useCallback(
    (source: string, id: string = newCellId()) => {
      if (!loaded) return;
      const base = latest.current ?? loaded.notebook;
      const next: NotebookState = {
        ...base,
        cells: [...base.cells, { id, type: "code", source }],
      };
      saver.current?.change(next);
      show(next);
    },
    [loaded, show],
  );

  function resolve(keepMine: boolean) {
    if (status.kind !== "conflict" || !saver.current) return;
    const notebook = saver.current.resolve(
      keepMine,
      status.serverVersion,
      status.serverNotebook,
    );
    if (!keepMine) show(notebook);
  }

  function change(notebook: NotebookState) {
    latest.current = notebook;
    saver.current?.change(notebook);
    setHasApp(findAppSource(notebook) !== null);
  }

  /** Har ishga tushirishda darhol saqlanadi. */
  function run(notebook: NotebookState) {
    latest.current = notebook;
    saver.current?.change(notebook);
    void saver.current?.flush();
  }

  const initial = shown ?? loaded?.notebook ?? null;
  return {
    loaded,
    error,
    retry: () => {
      setError(null);
      setReload((n) => n + 1);
    },
    policy: opened && opened.for === loaded ? opened.policy : loaded?.work.policy,
    canSave,
    status,
    resolve,
    initial,
    viewKey,
    hasApp: hasApp ?? (initial !== null && findAppSource(initial) !== null),
    getNotebook,
    appendCode,
    change,
    run,
  };
}

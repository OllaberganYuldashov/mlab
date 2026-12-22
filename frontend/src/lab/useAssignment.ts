/** Topshiriq va ko'rinadigan testlarni boshqarish hook'i (AGR-01, LAB-07; Variant B #580). */
import { useCallback, useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";
import { t } from "../i18n";
import { errorText } from "../pages/errorText";
import { currentStep } from "./activity";
import {
  type CheckResult,
  notebookCode,
  runCheck,
  type VisibleTest,
} from "./checker";
import type { Notebook } from "./notebook";
import { getRuntime } from "./runtime";

type Level = ApiSchema<"LevelEnum">;

/** `MyAssignmentOut` da `level` string va `params` JSONField (`unknown`) — shu yerda toraytiriladi. */
export type Assignment = Omit<ApiSchema<"MyAssignmentOut">, "level" | "params"> & {
  level: Level;
  params: Record<string, unknown>;
};

export type AssignmentState =
  | { kind: "loading" }
  | { kind: "none" }
  | { kind: "error"; message?: string }
  | { kind: "ready"; assignment: Assignment };

export interface AssignmentController {
  state: AssignmentState;
  tests: VisibleTest[];
  checking: boolean;
  result: CheckResult | null;
  check: () => Promise<void>;
  refresh: () => void;
}

export function useAssignment({
  code,
  previewSectionId,
  getNotebook,
  onStep,
  onError,
  onOk,
  enabled = true,
}: {
  code: string;
  previewSectionId?: number;
  getNotebook: () => Notebook;
  onStep?: (key: string) => void;
  onError?: (error: string) => void;
  onOk?: () => void;
  enabled?: boolean;
}): AssignmentController {
  const [state, setState] = useState<AssignmentState>({ kind: "loading" });
  const [checking, setChecking] = useState(false);
  const [result, setResult] = useState<CheckResult | null>(null);
  // Urinish baholangach topshiriq qayta so'raladi: challenge ochilgan bo'lishi mumkin (ADP-03).
  const [version, setVersion] = useState(0);

  useEffect(() => {
    if (!enabled) return;
    let active = true;
    const url =
      previewSectionId !== undefined
        ? `/api/sections/${previewSectionId}/preview/labs/${code}/assignment`
        : `/api/labs/${code}/assignment`;
    void api<Assignment>(url).then((res) => {
      if (!active) return;
      if (res.ok) {
        setState({ kind: "ready", assignment: res.data });
        const step = currentStep(res.data.steps, null);
        if (step) onStep?.(step);
      } else if (res.status === 404) {
        const reason = (res.data as { code?: string } | null)?.code;
        if (previewSectionId !== undefined && reason !== "no_assignment") {
          setState({ kind: "error", message: t("lecture.notFound") });
        } else {
          setState({ kind: "none" });
        }
      } else if (res.status === 409) {
        setState({ kind: "error", message: errorText(res.data) });
      } else if (res.status === 403) {
        setState({ kind: "error", message: t("topics.noAccess") });
      } else {
        setState({ kind: "error" });
      }
    });
    return () => {
      active = false;
    };
  }, [code, previewSectionId, version, onStep, enabled]);

  const assignment = state.kind === "ready" ? state.assignment : null;
  const tests: VisibleTest[] = assignment
    ? assignment.steps.flatMap((s) =>
        s.visible_test === null ? [] : [{ step: s.key, source: s.visible_test }],
      )
    : [];

  const check = useCallback(async () => {
    if (!assignment) return;
    const visibleTests: VisibleTest[] = assignment.steps.flatMap((s) =>
      s.visible_test === null ? [] : [{ step: s.key, source: s.visible_test }],
    );
    setChecking(true);
    setResult(null);
    try {
      const outcome = await runCheck(
        getRuntime(),
        notebookCode(getNotebook()),
        visibleTests,
        assignment.params,
      );
      setResult(outcome);
      const step = currentStep(assignment.steps, outcome);
      if (step) onStep?.(step);
      if (outcome.error) onError?.(outcome.error);
      else onOk?.();
    } finally {
      setChecking(false);
    }
  }, [assignment, getNotebook, onError, onOk, onStep]);

  const refresh = useCallback(() => setVersion((v) => v + 1), []);

  return { state, tests, checking, result, check, refresh };
}

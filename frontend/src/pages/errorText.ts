import { fieldErrors } from "../api";
import { t } from "../i18n";

/** API xatosi matni: `detail` (409) yoki birinchi maydon xatosi (DRF 400). */
export function errorText(data: unknown): string {
  const body = data as {
    code?: unknown;
    detail?: unknown;
    retry_after?: unknown;
  } | null;
  // #547: ketma-ket vaqt tugashi — 429 `submission_cooldown`, kutish soniyasi bilan.
  if (
    body?.code === "submission_cooldown" &&
    typeof body.retry_after === "number"
  ) {
    return t("lab.submit.cooldown", { seconds: body.retry_after });
  }
  // `detail` (409 javoblari) avval; aks holda birinchi maydon xatosi (DRF 400).
  const detail = body?.detail;
  if (typeof detail === "string") return detail;
  const first = Object.values(fieldErrors(data))[0];
  return first ?? t("common.unexpectedError");
}

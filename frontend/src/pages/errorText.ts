import { fieldErrors } from "../api";
import { t } from "../i18n";

/** API xatosi matni: `detail` (409) yoki birinchi maydon xatosi (DRF 400). */
export function errorText(data: unknown): string {
  // `detail` (409 javoblari) avval; aks holda birinchi maydon xatosi (DRF 400).
  const detail = (data as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  const first = Object.values(fieldErrors(data))[0];
  return first ?? t("common.unexpectedError");
}

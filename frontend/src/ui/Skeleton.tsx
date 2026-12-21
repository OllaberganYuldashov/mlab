import { t } from "../i18n";

export type SkeletonVariant = "lines" | "card" | "table" | "block";

export interface SkeletonProps {
  variant?: SkeletonVariant;
  lines?: number;
  width?: string;
  height?: string;
  label?: string;
  className?: string;
}

const LINE_WIDTHS = ["100%", "92%", "85%", "96%", "78%", "65%"];

function lineWidth(index: number, total: number): string {
  if (total > 1 && index === total - 1) return "65%";
  return LINE_WIDTHS[index % LINE_WIDTHS.length] ?? "100%";
}

/**
 * NFR-12 (#588): maket sakramasligi uchun yuklanish skeleti.
 * `prefers-reduced-motion: reduce` da animatsiyasiz sokin fon ko'rsatiladi (`base.css`).
 */
export default function Skeleton({
  variant = "lines",
  lines = 3,
  width,
  height,
  label,
  className,
}: SkeletonProps) {
  const count = Math.max(1, lines);
  const accessibleLabel = label ?? t("common.loading");
  const rootClass = [
    "skeleton",
    variant === "card" ? "card skeleton-card" : "",
    variant === "table" ? "skeleton-table" : "",
    className ?? "",
  ]
    .filter(Boolean)
    .join(" ");

  if (variant === "block") {
    return (
      <div
        role="status"
        aria-busy="true"
        aria-label={accessibleLabel}
        className={rootClass}
      >
        <span className="sr-only">{accessibleLabel}</span>
        <span
          className="skeleton-bar"
          aria-hidden="true"
          style={{ width: width ?? "100%", height: height ?? "4rem" }}
        />
      </div>
    );
  }

  if (variant === "table") {
    return (
      <div
        role="status"
        aria-busy="true"
        aria-label={accessibleLabel}
        className={rootClass}
      >
        <span className="sr-only">{accessibleLabel}</span>
        <div className="skeleton-table-row skeleton-table-head" aria-hidden="true">
          <span className="skeleton-bar" style={{ width: "26%" }} aria-hidden="true" />
          <span className="skeleton-bar" style={{ width: "18%" }} aria-hidden="true" />
          <span className="skeleton-bar" style={{ width: "18%" }} aria-hidden="true" />
          <span className="skeleton-bar" style={{ width: "20%" }} aria-hidden="true" />
        </div>
        {Array.from({ length: count }, (_, idx) => (
          <div key={idx} className="skeleton-table-row" aria-hidden="true">
            <span className="skeleton-bar" style={{ width: "28%" }} aria-hidden="true" />
            <span className="skeleton-bar" style={{ width: "16%" }} aria-hidden="true" />
            <span className="skeleton-bar" style={{ width: "16%" }} aria-hidden="true" />
            <span className="skeleton-bar" style={{ width: "18%" }} aria-hidden="true" />
          </div>
        ))}
      </div>
    );
  }

  return (
    <div
      role="status"
      aria-busy="true"
      aria-label={accessibleLabel}
      className={rootClass}
    >
      <span className="sr-only">{accessibleLabel}</span>
      {variant === "card" && (
        <span
          className="skeleton-bar skeleton-title"
          aria-hidden="true"
          style={{ width: width ?? "45%", height: height ?? "1.35rem" }}
        />
      )}
      {Array.from({ length: count }, (_, idx) => (
        <span
          key={idx}
          className="skeleton-bar"
          aria-hidden="true"
          style={{
            width: width ?? lineWidth(idx, count),
            ...(height ? { height } : {}),
          }}
        />
      ))}
    </div>
  );
}

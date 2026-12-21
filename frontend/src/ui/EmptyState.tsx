import type { ReactNode } from "react";
import { Link } from "../Link";

export type StateAction =
  | { label: string; to: string; onClick?: never }
  | { label: string; onClick: () => void; to?: never };

export interface EmptyStateProps {
  title: string;
  description?: string;
  action?: StateAction;
  icon?: ReactNode;
  headingLevel?: 1 | 2 | 3;
  className?: string;
}

function DefaultEmptyIcon() {
  return (
    <svg
      width="40"
      height="40"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      <circle cx="11" cy="11" r="7" />
      <line x1="20" y1="20" x2="16.2" y2="16.2" />
      <line x1="8.5" y1="11" x2="13.5" y2="11" />
    </svg>
  );
}

/** NFR-12 (#588): umumiy bo'sh / topilmadi holati — belgi, sarlavha, izoh va bitta asosiy harakat. */
export default function EmptyState({
  title,
  description,
  action,
  icon,
  headingLevel = 2,
  className,
}: EmptyStateProps) {
  const Heading = `h${headingLevel}` as const;
  return (
    <section
      className={`card state-box state-empty${className ? ` ${className}` : ""}`}
    >
      <span className="state-icon" aria-hidden="true">
        {icon ?? <DefaultEmptyIcon />}
      </span>
      <Heading className="state-title">{title}</Heading>
      {description && <p className="state-description">{description}</p>}
      {action && (
        <div className="state-actions">
          {"to" in action && action.to !== undefined ? (
            <Link className="btn btn-primary" to={action.to}>
              {action.label}
            </Link>
          ) : (
            <button
              type="button"
              className="btn btn-primary"
              onClick={action.onClick}
            >
              {action.label}
            </button>
          )}
        </div>
      )}
    </section>
  );
}

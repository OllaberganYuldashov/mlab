import type { ReactNode } from "react";
import { Link } from "../Link";
import type { StateAction } from "./EmptyState";

export interface ErrorStateProps {
  title: string;
  description?: string;
  action?: StateAction;
  icon?: ReactNode;
  headingLevel?: 1 | 2 | 3;
  className?: string;
}

function DefaultErrorIcon() {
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
      <circle cx="12" cy="12" r="9" />
      <line x1="12" y1="8" x2="12" y2="12.5" />
      <circle cx="12" cy="16" r="0.75" fill="currentColor" />
    </svg>
  );
}

/** NFR-12 (#588): umumiy xato holati — role="alert", belgi, sarlavha, izoh va bitta asosiy harakat. */
export default function ErrorState({
  title,
  description,
  action,
  icon,
  headingLevel = 2,
  className,
}: ErrorStateProps) {
  const Heading = `h${headingLevel}` as const;
  return (
    <div
      role="alert"
      className={`card state-box state-error${className ? ` ${className}` : ""}`}
    >
      <span className="state-icon state-icon-error" aria-hidden="true">
        {icon ?? <DefaultErrorIcon />}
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
    </div>
  );
}

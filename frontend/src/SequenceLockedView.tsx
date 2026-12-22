import { t } from "./i18n";
import { Link } from "./Link";
import { lockAction, type SequenceLockInfo } from "./sequenceLock";

export function LockIcon({
  size = 16,
  className,
}: {
  size?: number;
  className?: string;
}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className ? `lock-icon ${className}` : "lock-icon"}
      data-lock-icon="true"
      aria-hidden="true"
      focusable="false"
    >
      <rect x="4" y="11" width="16" height="10" rx="2" />
      <path d="M8 11V7a4 4 0 0 1 8 0v4" />
    </svg>
  );
}

/** ACC-13 (#603): qulflangan bosqich ekrani — qulf belgisi, sabab va zarur bosqichga havola. */
export function SequenceLockedView({
  lock,
  currentTopic,
}: {
  lock: SequenceLockInfo;
  currentTopic?: string;
}) {
  const action = lockAction(lock, currentTopic);
  return (
    <div
      role="alert"
      className="card state-box state-error state-locked"
      data-sequence-locked="true"
    >
      <span className="state-icon state-icon-error" aria-hidden="true">
        <LockIcon size={36} />
      </span>
      <h2 className="state-title">{t("sequence.lockedTitle")}</h2>
      <p className="state-description">{lock.detail}</p>
      <div className="state-actions">
        <Link className="btn btn-primary" to={action.to}>
          {action.label}
        </Link>
      </div>
    </div>
  );
}

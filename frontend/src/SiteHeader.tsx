/** UI-06 (#346; NFR-12, NFR-13, COM-03): standart yuqori panel — navigatsiya, e'lonlar, mavzu, avatar menyusi. */
import { useEffect, useRef, useState } from "react";
import { api, type ApiSchema, type Me } from "./api";
import Avatar from "./Avatar";
import type { Announcement } from "./chat/chat";
import { showTime } from "./datetime";
import XpChip from "./gamification/XpChip";
import { useMyXp } from "./gamification/xp";
import { type MessageKey, t } from "./i18n";
import { Link } from "./Link";
import LiveChip from "./live/LiveChip";
import LogoMark from "./LogoMark";
import { ANNOUNCEMENTS_SEEN_KEY } from "./storageKeys";
import { applyTheme, readTheme, saveTheme, type ThemeMode } from "./theme";

type MenuId = "nav" | "bell" | "theme" | "user" | null;

const MODES: readonly {
  id: ThemeMode;
  key: "theme.system" | "theme.light" | "theme.dark";
}[] = [
  { id: "system", key: "theme.system" },
  { id: "light", key: "theme.light" },
  { id: "dark", key: "theme.dark" },
];

function MenuIcon({ open }: { open: boolean }) {
  return (
    <svg
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      aria-hidden="true"
    >
      {open ? (
        <path d="M18 6 6 18M6 6l12 12" />
      ) : (
        <path d="M3 6h18M3 12h18M3 18h18" />
      )}
    </svg>
  );
}

function BellIcon() {
  return (
    <svg
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      aria-hidden="true"
    >
      <path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9" />
      <path d="M13.73 21a2 2 0 0 1-3.46 0" />
    </svg>
  );
}

function ThemeIcon({ mode }: { mode: ThemeMode }) {
  if (mode === "light") {
    return (
      <svg
        width="16"
        height="16"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        aria-hidden="true"
      >
        <circle cx="12" cy="12" r="4" />
        <path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32 1.41-1.41" />
      </svg>
    );
  }
  if (mode === "dark") {
    return (
      <svg
        width="16"
        height="16"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        aria-hidden="true"
      >
        <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
      </svg>
    );
  }
  return (
    <svg
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="9" />
      <path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor" />
    </svg>
  );
}

const ROLE_KEY: Record<Me["role"], MessageKey> = {
  student: "role.student",
  instructor: "role.instructor",
  admin: "role.admin",
  super_admin: "role.super_admin",
};

function readSeenId(): number {
  try {
    const raw = window.localStorage.getItem(ANNOUNCEMENTS_SEEN_KEY);
    const n = raw ? Number(raw) : 0;
    return Number.isFinite(n) ? n : 0;
  } catch {
    return 0;
  }
}

function saveSeenId(id: number): void {
  try {
    window.localStorage.setItem(ANNOUNCEMENTS_SEEN_KEY, String(id));
  } catch {
    // localStorage cheklangan muhitlarda e'tiborsiz qoldiriladi
  }
}

export default function SiteHeader({
  me = null,
  path = "/",
  onLogout,
}: {
  me?: Me | null;
  path?: string;
  onLogout?: () => void;
}) {
  const [mode, setMode] = useState<ThemeMode>(() => readTheme());
  const [openMenu, setOpenMenu] = useState<MenuId>(null);
  const [prevPath, setPrevPath] = useState(path);
  const [announcements, setAnnouncements] = useState<Announcement[]>([]);
  const [hasApprovedMembership, setHasApprovedMembership] = useState(false);
  const [seenId, setSeenId] = useState<number>(() => readSeenId());
  const xp = useMyXp(me?.role === "student", me?.hemis_id); // GAM-02 (#608)

  if (prevPath !== path) {
    setPrevPath(path);
    if (openMenu === "nav") setOpenMenu(null);
  }

  const headerRef = useRef<HTMLElement>(null);
  const navBtnRef = useRef<HTMLButtonElement>(null);
  const bellBtnRef = useRef<HTMLButtonElement>(null);
  const themeBtnRef = useRef<HTMLButtonElement>(null);
  const userBtnRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    applyTheme(mode);
  }, [mode]);

  useEffect(() => {
    if (me?.role !== "student") return;
    let active = true;
    void (async () => {
      try {
        // #596 (NFR-12): a'zo bo'lmagan/tasdiqlanmagan talaba /api/me/announcements chaqirmaydi (403 yo'q).
        const membershipRes = await api<{
          membership: ApiSchema<"MyMembership"> | null;
        }>("/api/me/membership");
        if (!active) return;
        const approved =
          membershipRes.ok &&
          membershipRes.data?.membership?.status === "approved";
        setHasApprovedMembership(approved);
        if (!approved) return;
        const res = await api<ApiSchema<"Announcements">>(
          "/api/me/announcements",
        );
        if (active && res.ok && Array.isArray(res.data?.announcements)) {
          setAnnouncements(res.data.announcements);
        }
      } catch {
        // tarmoq xatosida panel buzilmaydi
      }
    })();
    return () => {
      active = false;
    };
  }, [me?.role, me?.hemis_id]);

  useEffect(() => {
    if (!openMenu) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        const prev = openMenu;
        setOpenMenu(null);
        if (prev === "nav") navBtnRef.current?.focus();
        else if (prev === "bell") bellBtnRef.current?.focus();
        else if (prev === "theme") themeBtnRef.current?.focus();
        else if (prev === "user") userBtnRef.current?.focus();
      }
    };
    const onPointerDown = (event: MouseEvent) => {
      if (
        headerRef.current &&
        !headerRef.current.contains(event.target as Node)
      ) {
        setOpenMenu(null);
      }
    };
    document.addEventListener("keydown", onKeyDown);
    document.addEventListener("mousedown", onPointerDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      document.removeEventListener("mousedown", onPointerDown);
    };
  }, [openMenu]);

  useEffect(() => {
    if (openMenu !== "theme" && openMenu !== "user") return;
    const menu = menuRef.current;
    if (!menu) return;
    const items = Array.from(
      menu.querySelectorAll<HTMLElement>('[role^="menuitem"]'),
    );
    const active =
      items.find((el) => el.getAttribute("aria-checked") === "true") ??
      items[0];
    active?.focus();
  }, [openMenu]);

  const handleMenuKeyDown = (event: React.KeyboardEvent<HTMLDivElement>) => {
    const items = Array.from(
      event.currentTarget.querySelectorAll<HTMLElement>('[role^="menuitem"]'),
    );
    if (items.length === 0) return;
    const current = items.indexOf(document.activeElement as HTMLElement);
    let next = -1;
    if (event.key === "ArrowDown" || event.key === "ArrowRight") {
      next = current < 0 ? 0 : (current + 1) % items.length;
    } else if (event.key === "ArrowUp" || event.key === "ArrowLeft") {
      next = current <= 0 ? items.length - 1 : current - 1;
    } else if (event.key === "Home") {
      next = 0;
    } else if (event.key === "End") {
      next = items.length - 1;
    }
    if (next >= 0) {
      event.preventDefault();
      items[next]?.focus();
    }
  };

  const chooseTheme = (next: ThemeMode) => {
    setMode(next);
    saveTheme(next);
    setOpenMenu(null);
    themeBtnRef.current?.focus();
  };

  const unread =
    me?.role === "student"
      ? announcements.filter((item) => item.id > seenId).length
      : 0;

  const toggleBell = () => {
    if (openMenu === "bell") {
      setOpenMenu(null);
      return;
    }
    const maxId = announcements.reduce(
      (acc, item) => Math.max(acc, item.id),
      seenId,
    );
    if (maxId > seenId) {
      setSeenId(maxId);
      saveSeenId(maxId);
    }
    setOpenMenu("bell");
  };

  const isTopics = path === "/topics" || path.startsWith("/topics/");
  const isLabs = path === "/labs" || path.startsWith("/labs/");
  const isDatasets = path === "/datasets";
  const isGlossary = path === "/glossary";
  const isMyScores = path === "/my-scores";
  const isChat = path === "/chat";
  const isRating = path === "/rating";
  const isSections = path === "/sections" || path.startsWith("/sections/");
  const isReports = path === "/reports";
  const isWide = /^\/sections\/\d+/.test(path) || path === "/reports";

  return (
    <header className="site-header" ref={headerRef}>
      <a className="skip-link" href="#main">
        {t("nav.skipToMain")}
      </a>
      <div className={isWide ? "site-header-inner site-header-inner-wide" : "site-header-inner"}>
        <div className="header-left">
          <Link to="/" className="site-brand" onClick={() => setOpenMenu(null)}>
            <LogoMark className="site-brand-mark" />
            {t("app.title")}
          </Link>
          {me && (
            <button
              ref={navBtnRef}
              type="button"
              className="header-icon-btn header-menu-toggle"
              aria-label={
                openMenu === "nav" ? t("header.menuClose") : t("header.menuOpen")
              }
              aria-expanded={openMenu === "nav"}
              aria-controls="site-main-nav"
              onClick={() => setOpenMenu(openMenu === "nav" ? null : "nav")}
            >
              <MenuIcon open={openMenu === "nav"} />
            </button>
          )}
          {me && (
            <nav
              id="site-main-nav"
              className={openMenu === "nav" ? "site-nav site-nav-open" : "site-nav"}
              aria-label={t("nav.main")}
            >
              <Link
                to="/topics"
                aria-current={isTopics ? "page" : undefined}
                onClick={() => setOpenMenu(null)}
              >
                {t("nav.lectures")}
              </Link>
              <Link
                to="/labs"
                aria-current={isLabs ? "page" : undefined}
                onClick={() => setOpenMenu(null)}
              >
                {t("nav.labs")}
              </Link>
              <Link
                to="/datasets"
                aria-current={isDatasets ? "page" : undefined}
                onClick={() => setOpenMenu(null)}
              >
                {t("datasets.title")}
              </Link>
              <Link
                to="/glossary"
                aria-current={isGlossary ? "page" : undefined}
                onClick={() => setOpenMenu(null)}
              >
                {t("nav.glossary")}
              </Link>
              {me.role === "student" && (
                <Link
                  to="/my-scores"
                  aria-current={isMyScores ? "page" : undefined}
                  onClick={() => setOpenMenu(null)}
                >
                  {t("score.title")}
                </Link>
              )}
              {me.role === "student" && (
                <Link
                  to="/chat"
                  aria-current={isChat ? "page" : undefined}
                  onClick={() => setOpenMenu(null)}
                >
                  {t("nav.chat")}
                </Link>
              )}
              <Link
                to="/rating"
                aria-current={isRating ? "page" : undefined}
                onClick={() => setOpenMenu(null)}
              >
                {t("nav.rating")}
              </Link>
              {(me.role === "instructor" ||
                me.role === "admin" ||
                me.role === "super_admin") && (
                <>
                  <Link
                    to="/sections"
                    aria-current={isSections ? "page" : undefined}
                    onClick={() => setOpenMenu(null)}
                  >
                    {t("nav.sections")}
                  </Link>
                  <Link
                    to="/reports"
                    aria-current={isReports ? "page" : undefined}
                    onClick={() => setOpenMenu(null)}
                  >
                    {t("nav.reports")}
                  </Link>
                </>
              )}
            </nav>
          )}
        </div>

        <div className="header-actions">
          {xp && <XpChip xp={xp} onNavigate={() => setOpenMenu(null)} />}
          <LiveChip
            enabled={
              me?.role === "instructor" ||
              me?.role === "admin" ||
              me?.role === "super_admin"
            }
          />
          {me?.role === "student" && hasApprovedMembership && (
            <div className="header-menu-wrap">
              <button
                ref={bellBtnRef}
                type="button"
                className="header-icon-btn"
                aria-label={
                  unread > 0
                    ? `${t("header.announcements")} (${t("header.unread", { n: unread })})`
                    : t("header.announcements")
                }
                aria-expanded={openMenu === "bell"}
                aria-haspopup="true"
                onClick={toggleBell}
              >
                <BellIcon />
                {unread > 0 && (
                  <span className="bell-badge" data-testid="unread-count">
                    {unread}
                  </span>
                )}
              </button>
              {openMenu === "bell" && (
                <div
                  className="header-popover header-popover-wide"
                  role="region"
                  aria-label={t("header.announcements")}
                >
                  <p className="popover-title">{t("announcements.title")}</p>
                  {announcements.length === 0 ? (
                    <p className="muted popover-empty">
                      {t("announcements.empty")}
                    </p>
                  ) : (
                    <ul className="popover-list">
                      {announcements.slice(0, 8).map((a) => (
                        <li key={a.id}>
                          <p className="popover-meta">
                            <strong>{a.author}</strong> ·{" "}
                            {showTime(a.created_at)}
                          </p>
                          <p className="popover-text">{a.text}</p>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </div>
          )}

          <div className="header-menu-wrap theme-switcher">
            <button
              ref={themeBtnRef}
              type="button"
              className="header-icon-btn"
              aria-label={t("theme.label")}
              aria-expanded={openMenu === "theme"}
              aria-haspopup="menu"
              onClick={() => setOpenMenu(openMenu === "theme" ? null : "theme")}
            >
              <ThemeIcon mode={mode} />
            </button>
            {openMenu === "theme" && (
              <div
                ref={menuRef}
                className="header-popover"
                role="menu"
                aria-label={t("theme.label")}
                onKeyDown={handleMenuKeyDown}
              >
                {MODES.map((m) => (
                  <button
                    key={m.id}
                    type="button"
                    role="menuitemradio"
                    aria-checked={mode === m.id}
                    className={`menu-item${mode === m.id ? " menu-item-active" : ""}`}
                    onClick={() => chooseTheme(m.id)}
                  >
                    <ThemeIcon mode={m.id} /> {t(m.key)}
                  </button>
                ))}
              </div>
            )}
          </div>

          {me && (
            <div className="header-menu-wrap">
              <button
                ref={userBtnRef}
                type="button"
                className="header-avatar-btn"
                aria-label={t("header.userMenu")}
                aria-expanded={openMenu === "user"}
                aria-haspopup="menu"
                onClick={() => setOpenMenu(openMenu === "user" ? null : "user")}
              >
                <Avatar
                  fullName={me.full_name}
                  photoUrl={me.photo_url}
                  decorative
                />
              </button>
              {openMenu === "user" && (
                <div
                  ref={menuRef}
                  className="header-popover"
                  role="menu"
                  aria-label={t("header.userMenu")}
                  onKeyDown={handleMenuKeyDown}
                >
                  <div className="user-menu-head">
                    <strong>{me.full_name}</strong>
                    <span className="badge badge-info">
                      {t(ROLE_KEY[me.role])}
                    </span>
                  </div>
                  <Link
                    to="/profile"
                    role="menuitem"
                    className="menu-item"
                    onClick={() => setOpenMenu(null)}
                  >
                    {t("header.profile")}
                  </Link>
                  <Link
                    to="/my-data"
                    role="menuitem"
                    className="menu-item"
                    onClick={() => setOpenMenu(null)}
                  >
                    {t("myData.title")}
                  </Link>
                  <Link
                    to="/change-password"
                    role="menuitem"
                    className="menu-item"
                    onClick={() => setOpenMenu(null)}
                  >
                    {t("password.title")}
                  </Link>
                  {onLogout && (
                    <button
                      type="button"
                      role="menuitem"
                      className="menu-item menu-item-danger"
                      onClick={() => {
                        setOpenMenu(null);
                        onLogout();
                      }}
                    >
                      {t("nav.logout")}
                    </button>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </header>
  );
}

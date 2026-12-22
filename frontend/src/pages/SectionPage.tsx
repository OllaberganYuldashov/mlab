import { type FormEvent, type KeyboardEvent, useEffect, useRef, useState } from "react";
import { api, type ApiSchema, fieldErrors } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import ConfirmDialog from "../ConfirmDialog";
import { type MessageKey, t } from "../i18n";
import { Link } from "../Link";
import { qrDataUrl } from "../qr";
import { navigate } from "../router";
import { Skeleton } from "../ui";
import AnnouncementsPanel from "../chat/AnnouncementsPanel";
import ChatPanel from "../chat/ChatPanel";
import SectionGradebookPanel from "./SectionGradebookPanel";
import SectionIntegrityPanel from "./SectionIntegrityPanel";
import SectionSettingsPanel from "./SectionSettingsPanel";
import type { Section } from "./SectionsPage";
import SectionWindowsPanel from "./SectionWindowsPanel";
import { Members } from "./SectionMembers";
import { Requests } from "./SectionRequests";

export type SectionTab = "members" | "settings" | "windows" | "chat" | "gradebook" | "integrity";

const TABS: readonly { id: SectionTab; labelKey: MessageKey }[] = [
  { id: "members", labelKey: "section.tab.members" },
  { id: "settings", labelKey: "section.tab.settings" },
  { id: "windows", labelKey: "section.tab.windows" },
  { id: "chat", labelKey: "section.tab.chat" },
  { id: "gradebook", labelKey: "section.tab.gradebook" },
  { id: "integrity", labelKey: "section.tab.integrity" },
];

function JoinLink({
  section,
  onChange,
}: {
  section: Section;
  onChange: () => void;
}) {
  const [url, setUrl] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);
  const [confirmDisable, setConfirmDisable] = useState(false);
  const disableBtnRef = useRef<HTMLElement | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function rotate() {
    if (busyRef.current) return;
    busyRef.current = true;
    setBusy(true);
    setError(null);
    try {
      const result = await api<ApiSchema<"JoinToken">>(
        `/api/sections/${section.id}/join-token`,
        {
          method: "POST",
        },
      );
      if (result.ok) {
        setUrl(window.location.origin + result.data.join_path);
        setCopied(false);
        onChange();
      } else setError(t("common.unexpectedError"));
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  }

  async function disable() {
    if (busyRef.current) return;
    busyRef.current = true;
    setBusy(true);
    setError(null);
    try {
      const result = await api(`/api/sections/${section.id}/join-token`, {
        method: "DELETE",
      });
      if (result.ok) {
        setUrl(null);
        onChange();
      } else setError(t("common.unexpectedError"));
    } finally {
      busyRef.current = false;
      setBusy(false);
      setConfirmDisable(false);
    }
  }

  async function copy() {
    if (!url) return;
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  return (
    <section className="card section-panel" aria-labelledby="link-title">
      <h2 id="link-title">{t("section.link.title")}</h2>
      {url ? (
        <div className="join-link">
          <img
            src={qrDataUrl(url)}
            alt={t("section.link.qrAlt")}
            width={220}
            height={220}
          />
          <p>
            <code data-testid="join-url">{url}</code>
          </p>
          <button type="button" className="btn-secondary btn-sm" onClick={copy}>
            {t("section.link.copy")}
          </button>
          {copied && <span role="status"> {t("section.link.copied")}</span>}
        </div>
      ) : (
        <p className="status">
          {section.has_join_token
            ? t("section.link.hidden")
            : t("section.link.none")}
        </p>
      )}
      <p className="links">
        <button
          type="button"
          className="btn-secondary"
          disabled={busy}
          onClick={() => void rotate()}
        >
          {t("section.link.rotate")}
        </button>
        {(section.has_join_token || url) && (
          <button
            type="button"
            className="btn-danger-outline"
            disabled={busy}
            onClick={(e) => {
              disableBtnRef.current = e.currentTarget;
              setConfirmDisable(true);
            }}
          >
            {t("section.link.disable")}
          </button>
        )}
      </p>
      <ConfirmDialog
        open={confirmDisable}
        title={t("section.link.disableConfirmTitle")}
        body={t("section.link.disableConfirmBody")}
        confirmLabel={t("section.link.disableConfirmOk")}
        busy={busy}
        triggerRef={disableBtnRef}
        onConfirm={disable}
        onCancel={() => setConfirmDisable(false)}
      />
      {error && (
        <p role="alert" className="alert alert-error">
          {error}
        </p>
      )}
    </section>
  );
}

function Settings({
  section,
  onSaved,
}: {
  section: Section;
  onSaved: (s: Section) => void;
}) {
  const [capacity, setCapacity] = useState(String(section.capacity ?? 0));
  const [joinEnabled, setJoinEnabled] = useState(section.join_enabled ?? true);
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);
  const [message, setMessage] = useState<string | null>(null);
  const [errors, setErrors] = useState<Record<string, string>>({});

  async function save(event: FormEvent) {
    event.preventDefault();
    if (busyRef.current) return;
    busyRef.current = true;
    setBusy(true);
    setMessage(null);
    setErrors({});
    try {
      const result = await api<Section>(`/api/sections/${section.id}`, {
        method: "PATCH",
        body: { capacity: Number(capacity), join_enabled: joinEnabled },
      });
      if (result.ok) {
        onSaved(result.data);
        setMessage(t("section.saved"));
      } else {
        const found = fieldErrors(result.data);
        setErrors(
          Object.keys(found).length
            ? found
            : { form: t("common.unexpectedError") },
        );
      }
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  }

  return (
    <form
      className="card section-panel"
      onSubmit={(e) => void save(e)}
      aria-labelledby="settings-title"
      noValidate
    >
      <h2 id="settings-title">{t("section.settings")}</h2>
      <div className="field">
        <label htmlFor="capacity">{t("sections.field.capacity")}</label>
        <input
          id="capacity"
          type="number"
          min={1}
          max={500}
          value={capacity}
          onChange={(e) => setCapacity(e.target.value)}
        />
        {errors.capacity && (
          <p className="field-error error">{errors.capacity}</p>
        )}
      </div>
      <label className="checkbox-row">
        <input
          type="checkbox"
          checked={joinEnabled}
          onChange={(e) => setJoinEnabled(e.target.checked)}
        />{" "}
        {t("section.joinEnabled")}
      </label>
      {errors.form && (
        <p role="alert" className="alert alert-error">
          {errors.form}
        </p>
      )}
      <p className="links">
        <button type="submit" className="btn-primary" disabled={busy}>
          {t("section.save")}
        </button>
        {message && (
          <span role="status" className="ok">
            {" "}
            {message}
          </span>
        )}
      </p>
    </form>
  );
}

export default function SectionPage({
  sectionId,
  tab = "members",
}: {
  sectionId: number;
  tab?: SectionTab;
}) {
  const [section, setSection] = useState<Section | null>(null);
  const [others, setOthers] = useState<Section[]>([]);
  const [missing, setMissing] = useState(false);
  const [version, setVersion] = useState(0);
  const tabRefs = useRef<Partial<Record<SectionTab, HTMLButtonElement | null>>>({});

  function handleTabKeyDown(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    if (!section) return;
    let next = -1;
    if (event.key === "ArrowRight") next = (index + 1) % TABS.length;
    else if (event.key === "ArrowLeft") next = (index - 1 + TABS.length) % TABS.length;
    else if (event.key === "Home") next = 0;
    else if (event.key === "End") next = TABS.length - 1;
    if (next < 0) return;
    event.preventDefault();
    const target = TABS[next];
    if (!target) return;
    navigate(`/sections/${section.id}/${target.id}`);
    tabRefs.current[target.id]?.focus();
  }

  useEffect(() => {
    let active = true;
    void (async () => {
      const [one, all] = await Promise.all([
        api<Section>(`/api/sections/${sectionId}`),
        api<ApiSchema<"PaginatedSectionList">>("/api/sections"),
      ]);
      if (!active) return;
      if (one.ok) {
        setSection(one.data);
        setMissing(false);
      } else {
        setMissing(true);
      }
      if (all.ok) setOthers(all.data.results.filter((s) => s.id !== sectionId));
    })();
    return () => {
      active = false;
    };
  }, [sectionId, version]);

  const refresh = () => setVersion((v) => v + 1);

  if (missing) {
    return (
      <main id="main" tabIndex={-1} className="app app-wide">
        <h1>{t("section.notFound")}</h1>
        <Link to="/sections">{t("section.back")}</Link>
      </main>
    );
  }
  if (!section) {
    return (
      <main id="main" tabIndex={-1} className="app app-wide">
        <Skeleton variant="card" lines={4} />
      </main>
    );
  }
  return (
    <main id="main" tabIndex={-1} className="app app-wide">
      <Breadcrumbs
        items={[
          { label: t("nav.home"), to: "/" },
          { label: t("nav.sections"), to: "/sections" },
          { label: section.name },
        ]}
      />
      <header className="card section-header section-header-compact">
        <div className="section-header-row">
          <div className="section-header-meta">
            <h1>{section.name}</h1>
            <span className="badge badge-idle section-header-count">
              {t("sections.members", {
                approved: section.approved_count,
                capacity: section.capacity ?? 0,
              })}
            </span>
          </div>
          <div className="section-header-actions">
            <Link
              className="btn btn-secondary btn-sm"
              to={`/sections/${section.id}/windows`}
            >
              {t("preview.cta")}
            </Link>
            <Link
              className="btn btn-primary btn-sm"
              to={`/sections/${section.id}/monitor`}
            >
              {t("monitor.open")}
            </Link>
          </div>
        </div>
        <div className="section-tabs" role="tablist" aria-label={t("section.tabs")}>
          {TABS.map((item, index) => (
            <button
              key={item.id}
              ref={(el) => {
                tabRefs.current[item.id] = el;
              }}
              type="button"
              role="tab"
              id={`tab-${item.id}`}
              tabIndex={tab === item.id ? 0 : -1}
              aria-selected={tab === item.id}
              aria-controls={`panel-${item.id}`}
              className={`section-tab${tab === item.id ? " section-tab-active" : ""}`}
              onClick={() => navigate(`/sections/${section.id}/${item.id}`)}
              onKeyDown={(e) => handleTabKeyDown(e, index)}
            >
              {t(item.labelKey)}
            </button>
          ))}
        </div>
      </header>

      <div role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`}>
        {tab === "members" && (
          <>
            <JoinLink section={section} onChange={refresh} />
            <Requests sectionId={section.id} onDecided={refresh} />
            <Members
              section={section}
              others={others}
              version={version}
              onChanged={refresh}
            />
          </>
        )}
        {tab === "settings" && (
          <>
            <Settings
              key={`${section.id}-${version}`}
              section={section}
              onSaved={setSection}
            />
            <SectionSettingsPanel sectionId={section.id} />
          </>
        )}
        {tab === "windows" && <SectionWindowsPanel sectionId={section.id} />}
        {tab === "chat" && (
          <>
            <AnnouncementsPanel
              url={`/api/sections/${section.id}/announcements`}
              socketPath={`/ws/sections/${section.id}/chat`}
              staff
            />
            <ChatPanel
              url={`/api/sections/${section.id}/chat`}
              socketPath={`/ws/sections/${section.id}/chat`}
              settingsUrl={`/api/sections/${section.id}/settings`}
              recipientsUrl={`/api/sections/${section.id}/members?status=approved`}
              staff
            />
          </>
        )}
        {tab === "gradebook" && <SectionGradebookPanel sectionId={section.id} />}
        {tab === "integrity" && <SectionIntegrityPanel sectionId={section.id} />}
      </div>
    </main>
  );
}

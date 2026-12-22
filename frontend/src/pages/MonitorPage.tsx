/**
 * MON-01..07, MON-09 (#581, Variant B): o'qituvchining jonli paneli — ustuvor guruhlangan ro'yxat,
 * interaktiv holat va "Faqat onlayn" filtrlari, onlayn/faoliyat holati (`presence`) hamda doimiy o'ng
 * kod paneli (master-detail). Rang faqat qo'shimcha: har plitkada holat matni va belgisi bor (NFR-13).
 */
import { useEffect, useMemo, useState } from "react";
import { api, type ApiSchema } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import { t, type MessageKey } from "../i18n";
import { Link } from "../Link";
import ConnectionIndicator from "../live/ConnectionIndicator";
import { connectionState, useBrowserOnline } from "../live/connection";
import HelpQueue from "../monitor/HelpQueue";
import {
  type MonitorStep,
  type MonitorTile,
  type PresenceEntry,
  type TileColor,
  mergeTile,
  watchMonitor,
} from "../monitor/live";
import {
  DEFAULT_ONLINE_WINDOW_SECONDS,
  PRIORITY_COLORS,
  type PresenceRecord,
  type WindowSummary,
  countByColor,
  filterTiles,
  formatActivity,
  groupTiles,
  isEntryOnline,
  pickInitialTopic,
  sortTiles,
} from "../monitor/model";
import StepChart from "../monitor/StepChart";
import StudentCode from "../monitor/StudentCode";
import { EmptyState } from "../ui";

/** Belgi rangdan mustaqil: rang ajratolmaydigan foydalanuvchi ham holatni ko'radi. */
const MARKS: Record<TileColor, string> = {
  red: "!",
  yellow: "▲",
  blue: "●",
  gray: "○",
  green: "✓",
};

const PRESENCE_TICK_MS = 15_000;

function colorLabel(color: TileColor): string {
  return t(`monitor.color.${color}` as MessageKey);
}

function stateLabel(tile: MonitorTile): string {
  return tile.color === "red" && tile.help_requested_at
    ? t("monitor.help")
    : colorLabel(tile.color);
}

function windowBadgeKey(status: string | undefined): MessageKey | null {
  if (status === "open") return "monitor.window.open";
  if (status === "upcoming") return "monitor.window.upcoming";
  if (status === "closed") return "monitor.window.closed";
  return null;
}

function Tile({
  tile,
  selected,
  online,
  activity,
  onOpen,
}: {
  tile: MonitorTile;
  selected: boolean;
  online: boolean;
  activity: string;
  onOpen: () => void;
}) {
  const variant =
    tile.variant === null
      ? "—"
      : [tile.variant, tile.level].filter((v) => v !== null).join(" · ");

  // NFR-13: `aria-label` faqat ism — holat, faoliyat va xato ekran o'quvchiga tavsif sifatida beriladi.
  const detailsId = `tile-${tile.student.id}`;

  return (
    <div
      role="listitem"
      className={`tile tile-${tile.color}${selected ? " tile-selected" : ""}`}
    >
      <button
        type="button"
        className="tile-btn"
        aria-label={tile.student.full_name}
        aria-describedby={`${detailsId}-state ${detailsId}-facts${tile.last_error ? ` ${detailsId}-error` : ""}`}
        aria-pressed={selected}
        title={tile.student.full_name}
        onClick={onOpen}
      >
        <span className="tile-top">
          <span className="tile-name">{tile.student.full_name}</span>
          <span
            className={`presence-badge ${online ? "presence-online" : "presence-offline"}`}
          >
            <span aria-hidden="true">{online ? "●" : "○"} </span>
            {online
              ? t("monitor.presence.online")
              : t("monitor.presence.offline")}
          </span>
        </span>
        <span id={`${detailsId}-state`} className="tile-mid">
          <span className={`tile-state tile-state-${tile.color}`}>
            <span aria-hidden="true">{MARKS[tile.color]} </span>
            {stateLabel(tile)}
          </span>
          {activity && (
            <span className="tile-activity" title={activity}>
              {activity}
            </span>
          )}
        </span>
        <span id={`${detailsId}-facts`} className="tile-facts">
          <span className="tile-fact" title={variant}>
            <span className="tile-fact-label">{t("monitor.variant")}:</span>{" "}
            {variant}
          </span>
          <span className="tile-fact" title={tile.step || "—"}>
            <span className="tile-fact-label">{t("monitor.step")}:</span>{" "}
            <span title={tile.step || "—"}>{tile.step || "—"}</span>
          </span>
          <span className="tile-fact">
            <span className="tile-fact-label">{t("monitor.attempts")}:</span>{" "}
            {tile.attempts}
          </span>
          <span className="tile-fact">
            <span className="tile-fact-label">{t("monitor.ai")}:</span>{" "}
            {tile.ai_requests}
          </span>
          {tile.hints_used > 0 && (
            <span className="tile-fact">
              <span className="tile-fact-label">{t("monitor.hints")}:</span>{" "}
              {t("monitor.hints.count", { n: tile.hints_used })}
            </span>
          )}
        </span>
        {tile.last_error && (
          <span
            id={`${detailsId}-error`}
            className="tile-error"
            title={tile.last_error}
          >
            {tile.last_error}
          </span>
        )}
      </button>
    </div>
  );
}

export default function MonitorPage({ sectionId }: { sectionId: number }) {
  const [name, setName] = useState<string | null>(null);
  const [missing, setMissing] = useState(false);
  const [windows, setWindows] = useState<WindowSummary[]>([]);
  const [windowsLoaded, setWindowsLoaded] = useState(false);
  const [code, setCode] = useState("");
  const [tiles, setTiles] = useState<MonitorTile[] | null>(null);
  const [steps, setSteps] = useState<MonitorStep[]>([]);
  const [viewedId, setViewedId] = useState<number | null>(null);
  const [live, setLive] = useState(false);
  const online = useBrowserOnline(); // #582 (MON-10, J1)
  const [failed, setFailed] = useState(false);
  const [statusFilter, setStatusFilter] = useState<TileColor | null>(null);
  const [onlineOnly, setOnlineOnly] = useState(false);
  const [presenceMap, setPresenceMap] = useState<Map<number, PresenceRecord>>(
    () => new Map(),
  );
  const [onlineWindowSec, setOnlineWindowSec] = useState(
    DEFAULT_ONLINE_WINDOW_SECONDS,
  );
  const [nowMs, setNowMs] = useState(() => Date.now());

  useEffect(() => {
    let active = true;
    void (async () => {
      const [one, winRes] = await Promise.all([
        api<Pick<ApiSchema<"Section">, "name">>(`/api/sections/${sectionId}`),
        api<{ windows: WindowSummary[] }>(`/api/sections/${sectionId}/windows`),
      ]);
      if (!active) return;
      if (one.ok) {
        setName(one.data.name);
        setMissing(false);
      } else {
        setMissing(true);
      }
      if (winRes.ok) {
        const list = winRes.data.windows;
        setWindows(list);
        setCode((prev) => prev || pickInitialTopic(list));
      }
      setWindowsLoaded(true);
    })();
    return () => {
      active = false;
    };
  }, [sectionId]);

  useEffect(() => {
    const id = setInterval(() => setNowMs(Date.now()), PRESENCE_TICK_MS);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    if (!code) return;
    const update = (next: MonitorTile[], nextSteps: MonitorStep[]) => {
      setTiles(next);
      setSteps(nextSteps);
    };
    const updatePresence = (
      entries: PresenceEntry[],
      windowSeconds: number,
    ) => {
      const at = Date.now();
      setNowMs(at);
      setOnlineWindowSec(windowSeconds);
      setPresenceMap(
        new Map(entries.map((entry) => [entry.student.id, { entry, receivedAt: at }])),
      );
    };
    const mergePresence = (entry: PresenceEntry) => {
      const at = Date.now();
      setNowMs(at);
      setPresenceMap((prev) => {
        const next = new Map(prev);
        next.set(entry.student.id, { entry, receivedAt: at });
        return next;
      });
    };
    return watchMonitor(sectionId, code, update, {
      onConnection: setLive,
      onError: setFailed,
      onPresence: updatePresence,
      onPresenceChange: mergePresence,
    });
  }, [sectionId, code]);

  const sortedTiles = useMemo(
    () =>
      tiles ? sortTiles(tiles, presenceMap, nowMs, onlineWindowSec) : null,
    [tiles, presenceMap, nowMs, onlineWindowSec],
  );

  const counts = useMemo(
    () =>
      countByColor(
        sortedTiles ?? [],
        onlineOnly,
        presenceMap,
        nowMs,
        onlineWindowSec,
      ),
    [sortedTiles, onlineOnly, presenceMap, nowMs, onlineWindowSec],
  );

  const visibleTiles = useMemo(
    () =>
      sortedTiles
        ? filterTiles(
            sortedTiles,
            { status: statusFilter, onlineOnly },
            presenceMap,
            nowMs,
            onlineWindowSec,
          )
        : null,
    [sortedTiles, statusFilter, onlineOnly, presenceMap, nowMs, onlineWindowSec],
  );

  const groups = useMemo(
    () => (visibleTiles ? groupTiles(visibleTiles) : []),
    [visibleTiles],
  );

  const selectedTile = useMemo(
    () =>
      viewedId !== null && tiles
        ? (tiles.find((item) => item.student.id === viewedId) ?? null)
        : null,
    [tiles, viewedId],
  );

  const currentWindow = useMemo(
    () => windows.find((w) => w.topic.code === code) ?? null,
    [windows, code],
  );
  const badgeKey = windowBadgeKey(currentWindow?.state?.status);

  if (missing) {
    return (
      <main id="main" tabIndex={-1} className="app">
        <Breadcrumbs
          items={[
            { label: t("nav.home"), to: "/" },
            { label: t("nav.sections"), to: "/sections" },
            { label: t("section.notFound") },
          ]}
        />
        <h1>{t("section.notFound")}</h1>
        <Link to="/sections">{t("section.back")}</Link>
      </main>
    );
  }

  const selectedPresence = selectedTile
    ? presenceMap.get(selectedTile.student.id)
    : undefined;
  const selectedOnline = selectedTile
    ? isEntryOnline(selectedPresence, nowMs, onlineWindowSec)
    : false;
  const selectedActivity = selectedTile
    ? formatActivity(selectedPresence?.entry, selectedOnline)
    : "";

  const resetFilters = () => {
    setStatusFilter(null);
    setOnlineOnly(false);
  };

  return (
    <main id="main" tabIndex={-1} className="monitor">
      <Breadcrumbs
        items={[
          { label: t("nav.home"), to: "/" },
          { label: t("nav.sections"), to: "/sections" },
          { label: name ?? "…", to: `/sections/${sectionId}` },
          { label: t("nav.monitor") },
        ]}
      />
      <header className="monitor-head">
        <div className="monitor-head-left">
          <Link to={`/sections/${sectionId}`}>{t("monitor.back")}</Link>
          <h1>{t("monitor.title", { name: name ?? "…" })}</h1>
          <label className="monitor-topic-field">
            {t("monitor.topic")}{" "}
            <select
              value={code}
              onChange={(e) => {
                const next = e.target.value;
                if (next === code) return;
                setTiles(null);
                setViewedId(null);
                setFailed(false);
                setStatusFilter(null);
                setOnlineOnly(false);
                setCode(next);
              }}
            >
              <option value="">{t("monitor.chooseTopic")}</option>
              {windows.map(({ topic }) => (
                <option key={topic.code} value={topic.code}>
                  {topic.code}. {topic.title}
                </option>
              ))}
            </select>
          </label>
          {badgeKey && (
            <span
              className={`window-pill window-pill-${currentWindow?.state?.status ?? "closed"}`}
            >
              {t(badgeKey)}
            </span>
          )}
        </div>
        <div className="monitor-head-right">
          {sortedTiles && (
            <span className="monitor-visible-count">
              {t("monitor.filter.showing", {
                shown: visibleTiles?.length ?? 0,
                total: sortedTiles.length,
              })}
            </span>
          )}
          {code && (
            <ConnectionIndicator
              state={connectionState(live, online)}
              detail={live ? t("monitor.live") : t("monitor.polling")}
            />
          )}
        </div>
      </header>

      <div
        className="monitor-filter-bar"
        role="region"
        aria-label={t("monitor.filter.label")}
      >
        <div className="monitor-filter-chips">
          <button
            type="button"
            className="filter-chip filter-chip-all"
            aria-pressed={statusFilter === null}
            onClick={() => setStatusFilter(null)}
          >
            <span>{t("monitor.filter.all")}</span>
            <span className="chip-count">{counts.all}</span>
          </button>
          <ul className="monitor-legend" aria-label={t("monitor.legend")}>
            {PRIORITY_COLORS.map((color) => (
              <li key={color}>
                <button
                  type="button"
                  className={`filter-chip filter-chip-${color}`}
                  aria-pressed={statusFilter === color}
                  onClick={() =>
                    setStatusFilter((cur) => (cur === color ? null : color))
                  }
                >
                  <span aria-hidden="true">{MARKS[color]} </span>
                  <span>{colorLabel(color)}</span>
                  <span className="chip-count">{counts[color]}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
        <button
          type="button"
          className={`filter-chip online-toggle${onlineOnly ? " online-toggle-active" : ""}`}
          aria-pressed={onlineOnly}
          onClick={() => setOnlineOnly((v) => !v)}
        >
          <span aria-hidden="true">● </span>
          <span>{t("monitor.filter.onlineOnly")}</span>
          <span className="chip-count">{counts.online}</span>
        </button>
      </div>

      {failed && (
        <p role="alert" className="error">
          {t("monitor.loadFailed")}
        </p>
      )}

      <div className="monitor-layout">
        <div className="monitor-main">
          {tiles && tiles.length > 0 && (
            <HelpQueue
              sectionId={sectionId}
              topic={code}
              tiles={tiles}
              onSeen={(tile) =>
                setTiles((prev) => prev && mergeTile(prev, tile))
              }
            />
          )}

          {windowsLoaded && windows.length === 0 && (
            <EmptyState
              headingLevel={2}
              title={t("monitor.noTopicsTitle")}
              description={t("monitor.noTopicsBody")}
            />
          )}

          {windowsLoaded && windows.length > 0 && !code && (
            <EmptyState
              headingLevel={2}
              title={t("monitor.chooseTopicPrompt")}
              description={t("monitor.chooseTopicHint")}
            />
          )}

          {code && tiles && tiles.length === 0 && (
            <EmptyState
              headingLevel={2}
              title={t("monitor.empty")}
              description={t("monitor.emptyHint")}
            />
          )}

          {code &&
            tiles &&
            tiles.length > 0 &&
            visibleTiles &&
            visibleTiles.length === 0 && (
              <EmptyState
                headingLevel={2}
                title={t("monitor.filter.emptyTitle")}
                description={t("monitor.filter.emptyBody")}
                action={{
                  label: t("monitor.filter.reset"),
                  onClick: resetFilters,
                }}
              />
            )}

          {visibleTiles && visibleTiles.length > 0 && (
            <div
              className="monitor-groups"
              role="list"
              aria-label={t("monitor.tiles")}
            >
              {groups.map((group) => (
                <section
                  key={group.key}
                  role="group"
                  className={`monitor-group monitor-group-${group.key}`}
                  aria-labelledby={`monitor-group-${group.key}`}
                >
                  <div className="monitor-group-head">
                    <h2 id={`monitor-group-${group.key}`}>
                      {t(group.titleKey)}
                    </h2>
                    <span className="monitor-group-count">
                      {t("monitor.group.count", { n: group.tiles.length })}
                    </span>
                  </div>
                  <div className="tiles" role="none">
                    {group.tiles.map((tile) => {
                      const rec = presenceMap.get(tile.student.id);
                      const isOnline = isEntryOnline(
                        rec,
                        nowMs,
                        onlineWindowSec,
                      );
                      const activity = formatActivity(rec?.entry, isOnline);
                      return (
                        <Tile
                          key={tile.student.id}
                          tile={tile}
                          selected={viewedId === tile.student.id}
                          online={isOnline}
                          activity={activity}
                          onOpen={() => setViewedId(tile.student.id)}
                        />
                      );
                    })}
                  </div>
                </section>
              ))}
            </div>
          )}

          {tiles && tiles.length > 0 && (
            <StepChart steps={steps} tiles={tiles} />
          )}
        </div>

        <div className="monitor-drawer">
          {selectedTile && code ? (
            <StudentCode
              key={selectedTile.student.id}
              sectionId={sectionId}
              topic={code}
              student={selectedTile.student}
              tile={selectedTile}
              online={selectedOnline}
              activityLabel={selectedActivity}
              onClose={() => setViewedId(null)}
            />
          ) : (
            <section
              className="monitor-drawer-empty"
              aria-label={t("monitor.drawer.title")}
            >
              <h2>{t("monitor.drawer.emptyTitle")}</h2>
              <p className="muted">{t("monitor.drawer.emptyBody")}</p>
            </section>
          )}
        </div>
      </div>
    </main>
  );
}

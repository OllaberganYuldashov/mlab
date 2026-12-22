/**
 * MON-01, MON-02, MON-03, MON-04, MON-07: o'qituvchining jonli paneli — guruh x mavzu bo'yicha talabalar plitkalari.
 * Rang faqat qo'shimcha: har plitkada holat matni va belgisi bor (accessibility). Kirish huquqi serverda
 * (begona guruh — 404); ma'lumot `monitor/live.ts` dan (WebSocket + REST polling zaxirasi).
 */
import ConnectionIndicator from "../live/ConnectionIndicator";
import { connectionState, useBrowserOnline } from "../live/connection";
import { useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import { t, type MessageKey } from "../i18n";
import { Link } from "../Link";
import HelpQueue from "../monitor/HelpQueue";
import {
  type MonitorStep,
  type MonitorTile,
  type TileColor,
  mergeTile,
  watchMonitor,
} from "../monitor/live";
import StepChart from "../monitor/StepChart";
import StudentCode from "../monitor/StudentCode";

type Topic = ApiSchema<"TopicRef">;

const COLORS: TileColor[] = ["gray", "blue", "yellow", "red", "green"];
/** Belgi rangdan mustaqil: rang ajratolmaydigan foydalanuvchi ham holatni ko'radi. */
const MARKS: Record<TileColor, string> = {
  gray: "○",
  blue: "●",
  yellow: "▲",
  red: "!",
  green: "✓",
};

function colorLabel(color: TileColor): string {
  return t(`monitor.color.${color}` as MessageKey);
}

function stateLabel(tile: MonitorTile): string {
  return tile.color === "red" && tile.help_requested_at
    ? t("monitor.help")
    : colorLabel(tile.color);
}

function Tile({ tile, onOpen }: { tile: MonitorTile; onOpen: () => void }) {
  const variant =
    tile.variant === null
      ? "—"
      : [tile.variant, tile.level].filter((v) => v !== null).join(" · ");
  return (
    <li className={`tile tile-${tile.color}`}>
      <p className="tile-name">
        <button type="button" title={tile.student.full_name} onClick={onOpen}>
          {tile.student.full_name}
        </button>
      </p>
      <p className="tile-state">
        <span aria-hidden="true">{MARKS[tile.color]} </span>
        {stateLabel(tile)}
      </p>
      <dl className="tile-facts">
        <dt>{t("monitor.variant")}</dt>
        <dd title={variant}>{variant}</dd>
        <dt>{t("monitor.step")}</dt>
        <dd title={tile.step || "—"}>{tile.step || "—"}</dd>
        <dt>{t("monitor.attempts")}</dt>
        <dd>{tile.attempts}</dd>
        <dt>{t("monitor.ai")}</dt>
        <dd>{tile.ai_requests}</dd>
      </dl>
      {tile.last_error && (
        <p className="tile-error" title={tile.last_error}>
          {tile.last_error}
        </p>
      )}
    </li>
  );
}

export default function MonitorPage({ sectionId }: { sectionId: number }) {
  const [name, setName] = useState<string | null>(null);
  const [missing, setMissing] = useState(false);
  const [topics, setTopics] = useState<Topic[]>([]);
  const [code, setCode] = useState("");
  const [tiles, setTiles] = useState<MonitorTile[] | null>(null);
  const [steps, setSteps] = useState<MonitorStep[]>([]);
  const [viewed, setViewed] = useState<MonitorTile["student"] | null>(null);
  const [live, setLive] = useState(false);
  const online = useBrowserOnline(); // #582 (MON-10, J1)
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    void (async () => {
      const [one, windows] = await Promise.all([
        api<Pick<ApiSchema<"Section">, "name">>(`/api/sections/${sectionId}`),
        api<{ windows: { topic: Topic }[] }>(
          `/api/sections/${sectionId}/windows`,
        ),
      ]);
      if (!active) return;
      if (one.ok) {
        setName(one.data.name);
        setMissing(false);
      } else {
        setMissing(true);
      }
      if (windows.ok) setTopics(windows.data.windows.map((w) => w.topic));
    })();
    return () => {
      active = false;
    };
  }, [sectionId]);

  useEffect(() => {
    if (!code) return;
    const update = (next: MonitorTile[], nextSteps: MonitorStep[]) => {
      setTiles(next);
      setSteps(nextSteps);
    };
    return watchMonitor(sectionId, code, update, {
      onConnection: setLive,
      onError: setFailed,
    });
  }, [sectionId, code]);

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
        <Link to={`/sections/${sectionId}`}>{t("monitor.back")}</Link>
        <h1>{t("monitor.title", { name: name ?? "…" })}</h1>
        <label>
          {t("monitor.topic")}{" "}
          <select
            value={code}
            onChange={(e) => {
              setTiles(null);
              setViewed(null);
              setFailed(false);
              setCode(e.target.value);
            }}
          >
            <option value="">{t("monitor.chooseTopic")}</option>
            {topics.map((topic) => (
              <option key={topic.code} value={topic.code}>
                {topic.code}. {topic.title}
              </option>
            ))}
          </select>
        </label>
        {code && (
          <ConnectionIndicator
            state={connectionState(live, online)}
            detail={live ? t("monitor.live") : t("monitor.polling")}
          />
        )}
        <ul className="monitor-legend" aria-label={t("monitor.legend")}>
          {COLORS.map((color) => (
            <li key={color} className={`tile-${color}`}>
              <span aria-hidden="true">{MARKS[color]} </span>
              {colorLabel(color)}
            </li>
          ))}
        </ul>
      </header>
      {failed && (
        <p role="alert" className="error">
          {t("monitor.loadFailed")}
        </p>
      )}
      {viewed && code && (
        <StudentCode
          key={viewed.id}
          sectionId={sectionId}
          topic={code}
          student={viewed}
          tile={tiles?.find((item) => item.student.id === viewed.id) ?? null}
          onClose={() => setViewed(null)}
        />
      )}
      {tiles && tiles.length > 0 && (
        <HelpQueue
          sectionId={sectionId}
          topic={code}
          tiles={tiles}
          onSeen={(tile) => setTiles((prev) => prev && mergeTile(prev, tile))}
        />
      )}
      {tiles && tiles.length === 0 && <p>{t("monitor.empty")}</p>}
      {tiles && tiles.length > 0 && (
        <ul className="tiles" aria-label={t("monitor.tiles")}>
          {tiles.map((tile) => (
            <Tile
              key={tile.student.id}
              tile={tile}
              onOpen={() => setViewed(tile.student)}
            />
          ))}
        </ul>
      )}
      {tiles && tiles.length > 0 && <StepChart steps={steps} tiles={tiles} />}
    </main>
  );
}

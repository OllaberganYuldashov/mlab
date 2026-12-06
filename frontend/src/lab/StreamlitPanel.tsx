/**
 * LAB-08 (ADR-0008): "Veb ilova" — notebook'dagi `# app.py` katagini brauzerdagi Streamlit'da (stlite) ishga tushiradi.
 * NFR-02: bir vaqtda bitta Python — ishga tushirishda notebook worker'i to'xtaydi, "To'xtatish"da qayta tayyorlanadi.
 */
import { useEffect, useRef, useState } from "react";
import { t } from "../i18n";
import type { Notebook } from "./notebook";
import { getRuntime } from "./runtime";
import {
  findAppSource,
  loadStlite,
  type MountFn,
  mountOptions,
  removeStliteStyles,
  type StliteController,
} from "./stlite";

type State = "idle" | "starting" | "running";

export default function StreamlitPanel({
  getNotebook,
  loader = loadStlite,
}: {
  getNotebook: () => Notebook;
  loader?: () => Promise<MountFn>;
}) {
  const [state, setState] = useState<State>("idle");
  const [message, setMessage] = useState<string | null>(null);
  const container = useRef<HTMLDivElement>(null);
  const controller = useRef<StliteController | null>(null);

  useEffect(
    () => () => {
      controller.current?.unmount();
      controller.current = null;
      removeStliteStyles();
    },
    [],
  );

  async function start() {
    const source = findAppSource(getNotebook());
    if (source === null) {
      setMessage(t("lab.app.noCell"));
      return;
    }
    setMessage(null);
    setState("starting");
    controller.current?.unmount();
    controller.current = null;
    getRuntime().restart();
    try {
      const mount = await loader();
      if (!container.current) return;
      controller.current = mount(
        mountOptions(source, window.location.origin),
        container.current,
      );
      setState("running");
    } catch {
      setMessage(t("lab.app.failed"));
      setState("idle");
    }
  }

  function stop() {
    controller.current?.unmount();
    controller.current = null;
    removeStliteStyles();
    setState("idle");
    getRuntime().warmup();
  }

  return (
    <section className="lab-app" aria-labelledby="lab-app-title">
      <h2 id="lab-app-title">{t("lab.app.title")}</h2>
      <p className="muted">{t("lab.app.hint")}</p>
      <p>
        <button
          type="button"
          onClick={() => void start()}
          disabled={state === "starting"}
        >
          {state === "running" ? t("lab.app.restart") : t("lab.app.run")}
        </button>{" "}
        {state === "running" && (
          <button type="button" onClick={stop}>
            {t("lab.app.stop")}
          </button>
        )}
      </p>
      {state === "starting" && <p role="status">{t("lab.app.starting")}</p>}
      {message && (
        <p role="alert" className="error">
          {message}
        </p>
      )}
      <div ref={container} className="lab-app-frame" data-testid="stlite-app" />
    </section>
  );
}

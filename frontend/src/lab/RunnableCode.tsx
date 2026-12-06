import { useEffect, useState } from "react";
import { t } from "../i18n";
import { type RunEvent, type RuntimeStatus, getRuntime } from "./runtime";

interface Output {
  events: RunEvent[];
  result: string | null;
  error: string | null;
}

/** CNT-02 "O'zing sinab ko'r": kod brauzerdagi Pyodide'da bajariladi (LAB-02, AGR-03). */
export default function RunnableCode({ code, blockId }: { code: string; blockId?: string }) {
  const runtime = getRuntime();
  const key = blockId ?? code;
  const [status, setStatus] = useState<RuntimeStatus>(runtime.status);
  const [runningKey, setRunningKey] = useState<string | null>(null);
  const [outputs, setOutputs] = useState<Record<string, Output>>({});

  useEffect(() => runtime.onStatus(setStatus), [runtime]);

  const running = runningKey === key;
  const output = outputs[key] ?? null;

  async function run() {
    const targetKey = key;
    setRunningKey(targetKey);
    const events: RunEvent[] = [];
    setOutputs((prev) => ({
      ...prev,
      [targetKey]: { events, result: null, error: null },
    }));
    const result = await runtime.run(code, (event) => {
      events.push(event);
      setOutputs((prev) => ({
        ...prev,
        [targetKey]: { events: [...events], result: null, error: null },
      }));
    });
    setOutputs((prev) => ({
      ...prev,
      [targetKey]: {
        events: [...events],
        result: result.result,
        error: result.interrupted ? t("lab.interrupted") : result.error,
      },
    }));
    setRunningKey((current) => (current === targetKey ? null : current));
  }

  const text = output?.events
    .filter((e) => e.kind !== "figure")
    .map((e) => ("text" in e ? e.text : ""))
    .join("\n");
  return (
    <div className="runnable" data-block-id={key}>
      <pre>
        <code>{code}</code>
      </pre>
      <button type="button" onClick={() => void run()} disabled={running}>
        {t("lab.run")}
      </button>
      {running && (
        // LAB-06: cheksiz sikl yoki uzoq hisob — worker o'ldiriladi, muhit qayta ishga tushadi.
        <button
          type="button"
          className="btn-secondary"
          onClick={() => runtime.restart()}
        >
          {t("lab.stop")}
        </button>
      )}
      {running && status === "loading" && (
        <span role="status"> {t("lab.loading")}</span>
      )}
      {running && status !== "loading" && (
        <span role="status"> {t("lab.running")}</span>
      )}
      {output && (
        <div className="output" aria-live="polite" data-testid="run-output">
          {text && <pre>{text}</pre>}
          {output.events
            .filter(
              (e): e is { kind: "figure"; png: string } => e.kind === "figure",
            )
            .map((e, i) => (
              <img
                key={i}
                src={`data:image/png;base64,${e.png}`}
                alt={t("lab.figure", { n: i + 1 })}
              />
            ))}
          {output.result !== null && (
            <pre className="result">{output.result}</pre>
          )}
          {output.error && (
            <pre role="alert" className="error">
              {output.error}
            </pre>
          )}
        </div>
      )}
    </div>
  );
}

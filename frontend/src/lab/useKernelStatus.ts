/**
 * D-19 (#580; LAB-02): Python muhiti holati (loading / ready / busy).
 * `getRuntime()` dan holat va bandlik signallarini tinglaydi; minimal test mock'larida ham xavfsiz ishlaydi.
 */
import { useEffect, useState } from "react";
import { type RuntimeStatus, getRuntime } from "./runtime";

export type KernelStatus = "loading" | "ready" | "busy";

export function deriveKernelStatus(
  runtimeStatus: RuntimeStatus | undefined,
  busy: boolean,
): KernelStatus {
  if (runtimeStatus === "loading") return "loading";
  if (busy) return "busy";
  if (runtimeStatus === "ready") return "ready";
  return "loading";
}

export function useKernelStatus(externalBusy = false): KernelStatus {
  const runtime = getRuntime() as {
    status?: RuntimeStatus;
    isBusy?: boolean;
    onStatus?: (listener: (status: RuntimeStatus) => void) => () => void;
    onBusy?: (listener: (busy: boolean) => void) => () => void;
  };
  const [runtimeStatus, setRuntimeStatus] = useState<RuntimeStatus | undefined>(
    () => runtime.status,
  );
  const [runtimeBusy, setRuntimeBusy] = useState<boolean>(
    () => runtime.isBusy === true,
  );

  useEffect(() => {
    const offStatus =
      typeof runtime.onStatus === "function"
        ? runtime.onStatus((next) => setRuntimeStatus(next))
        : undefined;
    const offBusy =
      typeof runtime.onBusy === "function"
        ? runtime.onBusy((next) => setRuntimeBusy(next))
        : undefined;
    return () => {
      offStatus?.();
      offBusy?.();
    };
  }, [runtime]);

  return deriveKernelStatus(runtimeStatus, externalBusy || runtimeBusy);
}

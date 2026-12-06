/** Kichik router (history API): bitta bog'liqlik kam. Sahifalar soni ko'paysa ADR bilan react-router'ga o'tiladi. */
import { useEffect, useState } from "react";

const EVENT = "mlab:navigate";

export function navigate(path: string, replace = false): void {
  if (replace) window.history.replaceState(null, "", path);
  else window.history.pushState(null, "", path);
  window.dispatchEvent(new Event(EVENT));
}

export interface LocationState {
  pathname: string;
  search: string;
  hash: string;
}

function readLocation(): LocationState {
  return {
    pathname: window.location.pathname,
    search: window.location.search,
    hash: window.location.hash,
  };
}

export function useLocation(): LocationState {
  const [loc, setLoc] = useState<LocationState>(readLocation);
  useEffect(() => {
    const update = () => setLoc(readLocation());
    window.addEventListener("popstate", update);
    window.addEventListener("hashchange", update);
    window.addEventListener(EVENT, update);
    return () => {
      window.removeEventListener("popstate", update);
      window.removeEventListener("hashchange", update);
      window.removeEventListener(EVENT, update);
    };
  }, []);
  return loc;
}

export function usePath(): string {
  return useLocation().pathname;
}

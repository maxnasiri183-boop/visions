import { useEffect, useState } from "react";
import { api, ApiError } from "./types";
export function useData<T>(
  url: string | null,
  interval = 0,
  repeat?: (value?: T) => boolean,
): {
  url: string | null;
  value?: T;
  error?: string;
  retry: () => void;
  retryable?: boolean;
} {
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<{
    url: string;
    value?: T;
    error?: string;
    retryable?: boolean;
  }>({ url: "" });
  useEffect(() => {
    if (!url) return;
    const ctl = new AbortController();
    let timer = 0;
    async function load() {
      let value: T | undefined;
      try {
        value = await api<T>(url!, { signal: ctl.signal });
        if (!ctl.signal.aborted) setResult({ url: url!, value });
      } catch (error) {
        if (!ctl.signal.aborted)
          setResult((r) => ({
            url: url!,
            value:
              r.url === url &&
              (!(error instanceof ApiError) || error.status >= 500)
                ? r.value
                : undefined,
            retryable: !(error instanceof ApiError) || error.status >= 500,
            error:
              error instanceof ApiError
                ? error.message
                : "ارتباط با سرویس برقرار نشد.",
          }));
      }
      if (!ctl.signal.aborted && interval && (!repeat || repeat(value)))
        timer = window.setTimeout(load, interval);
    }
    void load();
    return () => {
      ctl.abort();
      clearTimeout(timer);
    };
  }, [url, interval, repeat, attempt]);
  return {
    ...(result.url === url ? result : { url }),
    retry: () => setAttempt((n) => n + 1),
  };
}

export function useMedia(query: string) {
  const [matches, setMatches] = useState(
    () => window.matchMedia(query).matches,
  );
  useEffect(() => {
    const mq = window.matchMedia(query);
    const update = () => setMatches(mq.matches);
    update();
    mq.addEventListener("change", update);
    return () => mq.removeEventListener("change", update);
  }, [query]);
  return matches;
}

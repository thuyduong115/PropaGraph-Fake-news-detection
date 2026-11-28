import { useCallback, useEffect, useState } from "react";

import { apiGet } from "./client";

export interface LiveState<T> {
  data: T | undefined;
  error: Error | undefined;
  loading: boolean;
  reload: () => void;
}

/**
 * Dữ liệu Sandbox thay đổi theo đồng hồ mô phỏng nên không cache như `useApi`.
 * `everyMs` > 0 thì gọi lại định kỳ khi tab đang hiện; 0 thì chỉ gọi một lần.
 */
export function useLive<T>(path: string | null, everyMs = 0): LiveState<T> {
  const [state, setState] = useState<{ path: string | null; data?: T; error?: Error }>({
    path,
  });
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    if (path === null) return;
    let alive = true;
    const load = () =>
      apiGet<T>(path)
        .then((data) => alive && setState({ path, data }))
        .catch((error: Error) => alive && setState((s) => ({ ...s, path, error })));
    load();
    if (everyMs <= 0) {
      return () => {
        alive = false;
      };
    }
    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible") load();
    }, everyMs);
    return () => {
      alive = false;
      window.clearInterval(timer);
    };
  }, [path, everyMs, nonce]);

  const reload = useCallback(() => setNonce((n) => n + 1), []);
  // Dữ liệu của path cũ không được hiện cho path mới.
  const fresh = state.path === path;
  const data = fresh ? state.data : undefined;
  const error = fresh ? state.error : undefined;
  return { data, error, loading: path !== null && data === undefined && !error, reload };
}

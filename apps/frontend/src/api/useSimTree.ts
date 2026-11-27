import { useMemo } from "react";

import { LIVE_MS } from "../lib/sim";
import type { Cascade, SimTimeline } from "./types";
import { useLive } from "./useLive";

/**
 * Cây Sandbox + timeline mọi mốc của một tin. Tin đang lan thì gọi lại mỗi LIVE_MS;
 * kéo thanh trượt không gọi API (mọi mốc đã có trong timeline).
 */
export function useSimTree(id: string | null) {
  const cPath = id ? `/sim/news/${id}/cascade` : null;
  const tPath = id ? `/sim/news/${id}/timeline` : null;
  const cascade0 = useLive<Cascade>(cPath);
  const timeline0 = useLive<SimTimeline>(tPath);
  const running = cascade0.data?.running ?? false;
  const cascadeLive = useLive<Cascade>(running ? cPath : null, LIVE_MS);
  const timelineLive = useLive<SimTimeline>(running ? tPath : null, LIVE_MS);
  const cascade = cascadeLive.data ?? cascade0.data;
  const timeline = timelineLive.data ?? timeline0.data;

  const maps = useMemo(() => {
    const kinds = new Map<number, string>();
    const names = new Map<number, string>();
    for (const n of cascade?.nodes ?? []) {
      kinds.set(n.id, n.kind);
      names.set(n.id, n.display_name ?? n.user_id);
    }
    return { kinds, names };
  }, [cascade]);

  return {
    cascade,
    timeline,
    ...maps,
    loading: cascade0.loading,
    error: cascade0.error ?? timeline0.error,
    reload: () => {
      cascade0.reload();
      timeline0.reload();
    },
  };
}

/** Chỉ số mốc đầu tiên mà kiểm chứng viên đã đăng đính chính (null = toàn bộ cây). */
export function correctionIndex(
  points: { cutoff_h: number | null }[],
  after: number | null,
): number | null {
  if (after === null) return null;
  const i = points.findIndex((p) => p.cutoff_h === null || p.cutoff_h >= after);
  return i < 0 ? null : i;
}

import type { TFunction } from "i18next";

import type { AccountKind } from "../api/types";

/** Thứ tự loại tài khoản trong chú giải. */
export const KINDS: AccountKind[] = ["bot", "outlet", "influencer", "ordinary", "factchecker"];

/** Chu kỳ gọi lại (ms) khi có tin đang lan theo đồng hồ mô phỏng. */
export const LIVE_MS = 2000;

export function kindText(kind: string, t: TFunction): string {
  return t(`sim.kinds.${kind}`, { defaultValue: kind });
}

export function scenarioText(s: string | null, t: TFunction): string {
  return s ? t(`sim.scenarios.${s}.name`, { defaultValue: s }) : "";
}

/** Chữ cái đầu cho ảnh đại diện (không dùng ảnh thật: mọi tài khoản đều hư cấu). */
export function initials(name: string | null | undefined): string {
  if (!name) return "?";
  const parts = name.replace(/[_.]/g, " ").trim().split(/\s+/);
  const first = parts[0]?.[0] ?? "?";
  const last = parts.length > 1 ? (parts[parts.length - 1][0] ?? "") : "";
  return (first + last).toUpperCase();
}

/** "3 giờ trước", "2 ngày trước" theo ngôn ngữ giao diện. */
export function timeAgo(iso: string | null, lang: string, now = Date.now()): string {
  if (!iso) return "";
  const diff = (new Date(iso).getTime() - now) / 1000;
  const rtf = new Intl.RelativeTimeFormat(lang, { numeric: "auto" });
  const abs = Math.abs(diff);
  if (abs < 60) return rtf.format(Math.round(diff), "second");
  if (abs < 3600) return rtf.format(Math.round(diff / 60), "minute");
  if (abs < 86400) return rtf.format(Math.round(diff / 3600), "hour");
  return rtf.format(Math.round(diff / 86400), "day");
}

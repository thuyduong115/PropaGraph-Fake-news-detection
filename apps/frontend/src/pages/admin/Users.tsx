import { Lock, LockOpen, Search } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { apiPost, query } from "../../api/client";
import type { Account } from "../../api/types";
import { useLive } from "../../api/useLive";
import { StateView } from "../../components/StateView";
import Avatar from "../../components/sim/Avatar";
import { formatInt } from "../../lib/format";
import { KINDS, kindText, timeAgo } from "../../lib/sim";

interface UserItem {
  user_id: string;
  handle: string | null;
  display_name: string | null;
  kind: string;
  lang: string | null;
  verified: boolean;
  banned: boolean;
  username: string | null;
  joined_at: string | null;
  n_followers: number;
  n_posts: number;
  n_reposts: number;
}

interface UserPage {
  total: number;
  counts: Record<string, number>;
  items: UserItem[];
}

const FILTER_KINDS = ["member", ...KINDS];

/** Quản lý người dùng: mọi tài khoản trong mạng mô phỏng; khoá thì không đăng nhập cổng và bài bị ẩn. */
export default function Users() {
  const { t, i18n } = useTranslation();
  const [kind, setKind] = useState("");
  const [banned, setBanned] = useState("");
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState<string>();
  const [error, setError] = useState<string>();
  const page = useLive<UserPage>(`/admin/users${query({ kind, banned, q: q.trim(), limit: 300 })}`);
  const nf = (n: number) => formatInt(n, i18n.language);

  async function toggle(u: UserItem) {
    if (!u.banned && !window.confirm(t("users.banConfirm", { name: u.display_name ?? u.handle })))
      return;
    setBusy(u.user_id);
    setError(undefined);
    try {
      await apiPost(`/admin/users/${u.user_id}/ban`, { banned: !u.banned });
      page.reload();
    } catch (e) {
      setError(t("common.error", { message: (e as Error).message }));
    } finally {
      setBusy(undefined);
    }
  }

  const counts = page.data?.counts ?? {};

  return (
    <section>
      <header className="page-head">
        <h1>{t("users.title")}</h1>
        <p className="muted lead">{t("users.lead")}</p>
      </header>

      <dl className="kpis">
        {["member", "bot", "banned"].map((k) => (
          <div key={k} className="kpi">
            <dt>{k === "banned" ? t("users.bannedCount") : kindText(k, t)}</dt>
            <dd>{nf(counts[k] ?? 0)}</dd>
          </div>
        ))}
        <div className="kpi">
          <dt>{t("users.allAccounts")}</dt>
          <dd>
            {nf(
              Object.entries(counts)
                .filter(([k]) => k !== "banned")
                .reduce((a, [, v]) => a + v, 0),
            )}
          </dd>
        </div>
      </dl>

      <div className="toolbar">
        <label className="field">
          <span>{t("users.kind")}</span>
          <select value={kind} onChange={(e) => setKind(e.target.value)}>
            <option value="">{t("moderation.all")}</option>
            {FILTER_KINDS.map((k) => (
              <option key={k} value={k}>
                {kindText(k, t)} ({nf(counts[k] ?? 0)})
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span>{t("users.state")}</span>
          <select value={banned} onChange={(e) => setBanned(e.target.value)}>
            <option value="">{t("moderation.all")}</option>
            <option value="false">{t("users.active")}</option>
            <option value="true">{t("users.banned")}</option>
          </select>
        </label>
        <label className="field field-search">
          <span>{t("moderation.search")}</span>
          <span className="input-icon">
            <Search size={16} aria-hidden="true" />
            <input
              type="search"
              value={q}
              placeholder={t("users.searchPlaceholder")}
              onChange={(e) => setQ(e.target.value)}
            />
          </span>
        </label>
      </div>

      {error && (
        <p className="state state-error" role="alert">
          {error}
        </p>
      )}
      <StateView
        loading={page.loading}
        error={page.error}
        onRetry={page.reload}
        empty={page.data?.items.length === 0}
        emptyText={t("users.empty")}
      >
        <p className="count">{t("users.count", { count: page.data?.total ?? 0 })}</p>
        <div className="table-wrap">
          <table className="data">
            <caption className="sr-only">{t("users.title")}</caption>
            <thead>
              <tr>
                <th scope="col">{t("users.col.account")}</th>
                <th scope="col">{t("users.kind")}</th>
                <th scope="col" className="num">
                  {t("users.col.followers")}
                </th>
                <th scope="col" className="num">
                  {t("users.col.posts")}
                </th>
                <th scope="col" className="num">
                  {t("users.col.reposts")}
                </th>
                <th scope="col">{t("users.col.joined")}</th>
                <th scope="col">{t("users.state")}</th>
                <th scope="col">
                  <span className="sr-only">{t("users.col.actions")}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {page.data?.items.map((u) => (
                <tr key={u.user_id} className={u.banned ? "is-banned" : undefined}>
                  <td>
                    <Avatar
                      account={{
                        user_id: u.user_id,
                        handle: u.handle,
                        display_name: u.display_name,
                        kind: u.kind as Account["kind"],
                        verified: u.verified,
                      }}
                      showKind={false}
                    />
                  </td>
                  <td>
                    <span className={`kind-tag k-${u.kind}`}>{kindText(u.kind, t)}</span>
                  </td>
                  <td className="num">{nf(u.n_followers)}</td>
                  <td className="num">{nf(u.n_posts)}</td>
                  <td className="num">{nf(u.n_reposts)}</td>
                  <td>{timeAgo(u.joined_at, i18n.language)}</td>
                  <td>
                    <span
                      className={u.banned ? "status-pill is-rejected" : "status-pill is-approved"}
                    >
                      {u.banned ? t("users.banned") : t("users.active")}
                    </span>
                  </td>
                  <td>
                    <button
                      type="button"
                      className={u.banned ? "btn" : "btn btn-reject"}
                      disabled={busy === u.user_id}
                      onClick={() => toggle(u)}
                    >
                      {u.banned ? (
                        <LockOpen size={16} aria-hidden="true" />
                      ) : (
                        <Lock size={16} aria-hidden="true" />
                      )}
                      {u.banned ? t("users.unban") : t("users.ban")}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </StateView>
    </section>
  );
}

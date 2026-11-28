import { Check, ExternalLink, GitBranch, RotateCcw, Search, X } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { apiPost, query } from "../../api/client";
import { useLive } from "../../api/useLive";
import Segmented from "../../components/Segmented";
import { StateView } from "../../components/StateView";
import { formatInt, formatPercent, labelText } from "../../lib/format";
import { kindText, timeAgo } from "../../lib/sim";

type Status = "unreviewed" | "approved" | "rejected";

interface ModItem {
  news_id: string;
  title: string;
  body: string | null;
  lang: string;
  created_at: string | null;
  author: {
    user_id: string;
    handle: string | null;
    display_name: string | null;
    kind: string;
    banned: boolean;
  };
  origin: "member" | "bot" | "sim";
  label: string;
  n_reposts: number;
  running: boolean;
  prob_fake: number | null;
  status: Status;
  moderation_note: string | null;
  moderated_at: string | null;
}

interface ModPage {
  counts: Record<string, number>;
  threshold: number;
  model: string | null;
  total: number;
  items: ModItem[];
}

/** Kiểm duyệt: mọi bài trong mạng mô phỏng kèm điểm của model; đồng ý, từ chối (ẩn) hoặc đưa về. */
export default function Moderation() {
  const { t, i18n } = useTranslation();
  const [status, setStatus] = useState<Status | "all">("unreviewed");
  const [origin, setOrigin] = useState("");
  const [risk, setRisk] = useState("");
  const [sort, setSort] = useState("risk");
  const [q, setQ] = useState("");
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState<string>();
  const [error, setError] = useState<string>();
  const path = `/admin/moderation${query({
    status: status === "all" ? null : status,
    origin,
    risk,
    sort,
    q: q.trim(),
    limit: 200,
  })}`;
  const page = useLive<ModPage>(path);
  const data = page.data;
  const nf = (n: number) => formatInt(n, i18n.language);

  async function decide(item: ModItem, decision: "approve" | "reject" | "reset") {
    setBusy(item.news_id);
    setError(undefined);
    try {
      await apiPost(`/admin/moderation/${item.news_id}`, {
        decision,
        note: notes[item.news_id] || null,
      });
      page.reload();
    } catch (e) {
      setError(t("common.error", { message: (e as Error).message }));
    } finally {
      setBusy(undefined);
    }
  }

  return (
    <section>
      <header className="page-head">
        <h1>{t("moderation.title")}</h1>
        <p className="muted lead">{t("moderation.lead")}</p>
      </header>

      {data && (
        <dl className="kpis">
          {(["unreviewed", "approved", "rejected"] as const).map((k) => (
            <div key={k} className={`kpi kpi-${k}`}>
              <dt>{t(`moderation.status.${k}`)}</dt>
              <dd>{nf(data.counts[k] ?? 0)}</dd>
            </div>
          ))}
          <div className="kpi">
            <dt>
              {t("moderation.highRisk", {
                threshold: formatPercent(data.threshold, i18n.language),
              })}
            </dt>
            <dd>{data.model ? nf(data.counts.high_risk ?? 0) : t("common.none")}</dd>
          </div>
        </dl>
      )}
      <p className="muted model-note">
        {data?.model ? t("moderation.modelNote", { model: data.model }) : t("sandbox.noModel")}
      </p>

      <div className="toolbar">
        <div className="field">
          <span className="field-label">{t("moderation.filterStatus")}</span>
          <Segmented
            label={t("moderation.filterStatus")}
            value={status}
            options={[
              { value: "unreviewed", label: t("moderation.status.unreviewed") },
              { value: "approved", label: t("moderation.status.approved") },
              { value: "rejected", label: t("moderation.status.rejected") },
              { value: "all", label: t("moderation.all") },
            ]}
            onChange={setStatus}
          />
        </div>
        <label className="field">
          <span>{t("moderation.origin")}</span>
          <select value={origin} onChange={(e) => setOrigin(e.target.value)}>
            <option value="">{t("moderation.all")}</option>
            {(["member", "bot", "sim"] as const).map((o) => (
              <option key={o} value={o}>
                {t(`moderation.origins.${o}`)}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span>{t("moderation.risk")}</span>
          <select value={risk} onChange={(e) => setRisk(e.target.value)}>
            <option value="">{t("moderation.all")}</option>
            <option value="high">{t("moderation.riskHigh")}</option>
            <option value="low">{t("moderation.riskLow")}</option>
          </select>
        </label>
        <label className="field">
          <span>{t("moderation.sort")}</span>
          <select value={sort} onChange={(e) => setSort(e.target.value)}>
            <option value="risk">{t("moderation.sorts.risk")}</option>
            <option value="new">{t("moderation.sorts.new")}</option>
            <option value="reposts">{t("moderation.sorts.reposts")}</option>
          </select>
        </label>
        <label className="field field-search">
          <span>{t("moderation.search")}</span>
          <span className="input-icon">
            <Search size={16} aria-hidden="true" />
            <input
              type="search"
              value={q}
              placeholder={t("moderation.searchPlaceholder")}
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
        empty={data?.items.length === 0}
        emptyText={t("moderation.empty")}
      >
        <p className="count">{t("moderation.count", { count: data?.total ?? 0 })}</p>
        <ol className="mod-list">
          {data?.items.map((it) => {
            const high = it.prob_fake !== null && it.prob_fake > (data?.threshold ?? 0.5);
            return (
              <li key={it.news_id} className={`mod-item is-${it.status}`}>
                <div className={high ? "mod-risk is-high" : "mod-risk"}>
                  <span className="mod-risk-value">
                    {it.prob_fake === null ? "–" : formatPercent(it.prob_fake, i18n.language)}
                  </span>
                  <span className="mod-risk-bar" aria-hidden="true">
                    <span style={{ height: `${((it.prob_fake ?? 0) * 100).toFixed(0)}%` }} />
                  </span>
                  <span className="mod-risk-label">{t("moderation.score")}</span>
                </div>
                <div className="mod-body">
                  <p className="mod-meta">
                    <strong>{it.author.display_name ?? it.author.handle}</strong>
                    <span className="muted">@{it.author.handle}</span>
                    <span className={`kind-tag k-${it.author.kind}`}>
                      {kindText(it.author.kind, t)}
                    </span>
                    {it.author.banned && (
                      <span className="badge badge-fake">{t("users.banned")}</span>
                    )}
                    <span className="muted">· {timeAgo(it.created_at, i18n.language)}</span>
                    {it.running && <span className="live">{t("blog.live")}</span>}
                  </p>
                  <p className="mod-title" lang={it.lang}>
                    {it.title}
                  </p>
                  {it.body && <p className="mod-text">{it.body}</p>}
                  <p className="mod-facts">
                    <span className={`status-pill is-${it.status}`}>
                      {t(`moderation.status.${it.status}`)}
                    </span>
                    <span>{t(`moderation.origins.${it.origin}`)}</span>
                    <span>{it.lang.toUpperCase()}</span>
                    <span>
                      {t("moderation.simLabel")}:{" "}
                      <span className={`badge badge-${it.label}`}>
                        {it.label === "unlabeled"
                          ? t("moderation.unlabeled")
                          : labelText(it.label, t)}
                      </span>
                    </span>
                    <span>
                      {t("social.nReposts", { count: it.n_reposts, value: nf(it.n_reposts) })}
                    </span>
                  </p>
                  {it.moderation_note && (
                    <p className="mod-note">
                      {t("moderation.noteShown", { note: it.moderation_note })}
                    </p>
                  )}
                  <div className="mod-actions">
                    <input
                      className="mod-note-input"
                      aria-label={t("moderation.noteLabel")}
                      placeholder={t("moderation.notePlaceholder")}
                      maxLength={300}
                      value={notes[it.news_id] ?? ""}
                      onChange={(e) => setNotes((n) => ({ ...n, [it.news_id]: e.target.value }))}
                    />
                    {it.status !== "approved" && (
                      <button
                        type="button"
                        className="btn btn-approve"
                        disabled={busy === it.news_id}
                        onClick={() => decide(it, "approve")}
                      >
                        <Check size={16} aria-hidden="true" />
                        {t("moderation.approve")}
                      </button>
                    )}
                    {it.status !== "rejected" && (
                      <button
                        type="button"
                        className="btn btn-reject"
                        disabled={busy === it.news_id}
                        onClick={() => decide(it, "reject")}
                      >
                        <X size={16} aria-hidden="true" />
                        {t("moderation.reject")}
                      </button>
                    )}
                    {it.status !== "unreviewed" && (
                      <button
                        type="button"
                        className="btn"
                        disabled={busy === it.news_id}
                        onClick={() => decide(it, "reset")}
                      >
                        <RotateCcw size={16} aria-hidden="true" />
                        {t("moderation.reset")}
                      </button>
                    )}
                    <Link className="btn" to={`/sandbox/news/${it.news_id}`}>
                      <GitBranch size={16} aria-hidden="true" />
                      {t("moderation.openTree")}
                    </Link>
                    {it.status !== "rejected" && (
                      <a
                        className="btn"
                        href={`/social/p/${it.news_id}`}
                        target="_blank"
                        rel="noreferrer"
                      >
                        <ExternalLink size={16} aria-hidden="true" />
                        {t("moderation.openSocial")}
                      </a>
                    )}
                  </div>
                </div>
              </li>
            );
          })}
        </ol>
      </StateView>
    </section>
  );
}

import { ArrowLeft, Bot, ExternalLink, GitBranch, Moon, Rocket, Sun } from "lucide-react";
import { useId, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { apiPost } from "../../api/client";
import type { Account, NewsDetail, Topic } from "../../api/types";
import { useLive } from "../../api/useLive";
import { StateView } from "../../components/StateView";
import Avatar from "../../components/sim/Avatar";
import { formatHours, formatInt } from "../../lib/format";
import { LIVE_MS } from "../../lib/sim";

interface Campaign {
  run_id: string;
  news_ids: string[];
  bots: Account[];
}

const KEY = "propagraph:last-campaign";
const SPEEDS = [5, 10, 30];

function saved(): Campaign | null {
  try {
    return JSON.parse(sessionStorage.getItem(KEY) ?? "null") as Campaign | null;
  } catch {
    return null;
  }
}

/**
 * Trại bot: tạo hàng loạt tài khoản bot mới, bot đầu đăng một tin giả (bản vi + en), các bot
 * còn lại chia sẻ ồ ạt trong vài phút đầu. Nhật ký hiện từng lượt theo đồng hồ mô phỏng.
 */
export default function BotFarm() {
  const { t, i18n } = useTranslation();
  const ids = { n: useId(), topic: useId(), speed: useId() };
  const topics = useLive<Topic[]>("/sim/topics");
  const [n, setN] = useState(20);
  const [pairId, setPairId] = useState("");
  const [speed, setSpeed] = useState(10);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [campaign, setCampaign] = useState<Campaign | null>(saved);

  const vi = useLive<NewsDetail>(campaign ? `/sim/news/${campaign.news_ids[0]}` : null, LIVE_MS);
  const en = useLive<NewsDetail>(campaign ? `/sim/news/${campaign.news_ids[1]}` : null, LIVE_MS);
  const posts = [vi.data, en.data].filter((p): p is NewsDetail => Boolean(p));
  const botIds = new Set(campaign?.bots.map((b) => b.user_id));

  const log = posts
    .flatMap((p) => [
      { key: `${p.news_id}-post`, t_h: 0, who: p.source, post: p, kind: "post" as const },
      ...p.reshares.map((r) => ({
        key: `${p.news_id}-${r.account.user_id}`,
        t_h: r.t_h,
        who: r.account,
        post: p,
        kind: botIds.has(r.account.user_id) ? ("bot" as const) : ("human" as const),
      })),
    ])
    .sort((a, b) => b.t_h - a.t_h);
  const nBotShares = log.filter((e) => e.kind === "bot").length;
  const nHuman = log.filter((e) => e.kind === "human").length;
  const running = posts.some((p) => p.running);

  async function launch(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(undefined);
    try {
      const res = await apiPost<Campaign>("/sim/bots/campaign", {
        n_new_bots: n,
        sec_per_sim_hour: speed,
        pair_id: pairId || null,
        seed: null,
      });
      sessionStorage.setItem(KEY, JSON.stringify(res));
      setCampaign(res);
    } catch (err) {
      setError(t("sandbox.runFailed", { message: (err as Error).message }));
    } finally {
      setBusy(false);
    }
  }

  const nf = (v: number) => formatInt(v, i18n.language);
  const titleOf = (tp: Topic) =>
    (i18n.language === "en" ? tp.title_en : tp.title_vi) ?? tp.title_vi ?? tp.pair_id;

  return (
    <div className="farm-shell">
      <header className="farm-top">
        <span className="farm-brand">
          <Bot size={22} aria-hidden="true" />
          {t("bots.title")}
          <span className="sim-badge">{t("sim.badge")}</span>
        </span>
        <nav className="farm-links" aria-label={t("nav.label")}>
          <Link to="/sandbox" className="btn">
            <ArrowLeft size={16} aria-hidden="true" />
            {t("bots.toConsole")}
          </Link>
          <a href="/social" className="btn" target="_blank" rel="noreferrer">
            <ExternalLink size={16} aria-hidden="true" />
            {t("bots.toSocial")}
          </a>
          <ThemeButton />
        </nav>
      </header>
      <main id="main" className="farm-main">
        <section>
          <header className="page-head">
            <h1>{t("bots.headline")}</h1>
            <p className="muted lead">{t("bots.lead")}</p>
          </header>

          <form className="farm-form" onSubmit={launch}>
            <div className="field farm-count">
              <label htmlFor={ids.n}>{t("bots.count")}</label>
              <div className="farm-count-row">
                <input
                  id={ids.n}
                  type="range"
                  min={2}
                  max={60}
                  value={n}
                  onChange={(e) => setN(Number(e.target.value))}
                />
                <output htmlFor={ids.n} className="farm-count-value">
                  {nf(n)}
                </output>
              </div>
            </div>
            <div className="field">
              <label htmlFor={ids.topic}>{t("sandbox.topic")}</label>
              <StateView loading={topics.loading} error={topics.error} onRetry={topics.reload}>
                <select id={ids.topic} value={pairId} onChange={(e) => setPairId(e.target.value)}>
                  <option value="">{t("sandbox.topicRandom")}</option>
                  {topics.data?.map((tp) => (
                    <option key={tp.pair_id} value={tp.pair_id}>
                      {titleOf(tp)}
                    </option>
                  ))}
                </select>
              </StateView>
            </div>
            <div className="field">
              <label htmlFor={ids.speed}>{t("sandbox.speed")}</label>
              <select
                id={ids.speed}
                value={speed}
                onChange={(e) => setSpeed(Number(e.target.value))}
              >
                {SPEEDS.map((s) => (
                  <option key={s} value={s}>
                    {t("sandbox.speedOption", { seconds: s })}
                  </option>
                ))}
              </select>
            </div>
            <button type="submit" className="btn btn-primary farm-launch" disabled={busy}>
              <Rocket size={16} aria-hidden="true" />
              {busy ? t("bots.launching") : t("bots.launch")}
            </button>
          </form>
          {error && (
            <p className="state state-error" role="alert">
              {error}
            </p>
          )}

          {campaign && (
            <div className="farm">
              <dl className="kpis">
                <div className="kpi">
                  <dt>{t("bots.kpiBots")}</dt>
                  <dd>{nf(campaign.bots.length)}</dd>
                </div>
                <div className="kpi">
                  <dt>{t("bots.kpiPosts")}</dt>
                  <dd>{nf(campaign.news_ids.length)}</dd>
                </div>
                <div className="kpi">
                  <dt>{t("bots.kpiBotShares")}</dt>
                  <dd>{nf(nBotShares)}</dd>
                </div>
                <div className="kpi">
                  <dt>{t("bots.kpiHumans")}</dt>
                  <dd>{nf(nHuman)}</dd>
                </div>
              </dl>

              <div className="actions">
                {campaign.news_ids.map((id, i) => (
                  <Link key={id} className="btn" to={`/sandbox/news/${id}`}>
                    <GitBranch size={16} aria-hidden="true" />
                    {t("bots.openTree", { lang: i === 0 ? "VI" : "EN" })}
                  </Link>
                ))}
                <a
                  className="btn"
                  href={`/social/p/${campaign.news_ids[0]}`}
                  target="_blank"
                  rel="noreferrer"
                >
                  <ExternalLink size={16} aria-hidden="true" />
                  {t("bots.openSocial")}
                </a>
              </div>

              <div className="farm-grid">
                <section className="farm-panel">
                  <h2>
                    <Bot size={18} aria-hidden="true" />
                    {t("bots.created", { count: campaign.bots.length })}
                  </h2>
                  <ul className="farm-bots">
                    {campaign.bots.map((b, i) => (
                      <li key={b.user_id} style={{ animationDelay: `${Math.min(i, 40) * 35}ms` }}>
                        <Avatar account={b} showKind />
                        {i === 0 && <span className="badge badge-fake">{t("bots.author")}</span>}
                      </li>
                    ))}
                  </ul>
                </section>

                <section className="farm-panel">
                  <h2>
                    {t("bots.log")}
                    {running && <span className="live">{t("blog.live")}</span>}
                  </h2>
                  {log.length === 0 ? (
                    <p className="state">{t("common.loading")}</p>
                  ) : (
                    <ol className="farm-log" aria-live="polite">
                      {log.slice(0, 80).map((e) => (
                        <li key={e.key} className={`is-${e.kind}`}>
                          <span className="farm-log-time">
                            +{formatHours(e.t_h, t, i18n.language)}
                          </span>
                          <span>
                            <strong>@{e.who.handle}</strong>{" "}
                            {t(e.kind === "post" ? "bots.didPost" : "bots.didShare")}{" "}
                            <span className="muted">
                              ({e.post.lang.toUpperCase()}) {e.post.title}
                            </span>
                          </span>
                        </li>
                      ))}
                    </ol>
                  )}
                </section>
              </div>
            </div>
          )}
        </section>
      </main>
      <footer className="footer">
        <p>{t("footer.disclaimer")}</p>
      </footer>
    </div>
  );
}

function ThemeButton() {
  const { t } = useTranslation();
  const [dark, setDark] = useState(() => document.documentElement.dataset.theme === "dark");
  return (
    <button
      type="button"
      className="icon-btn"
      aria-label={dark ? t("tools.lightMode") : t("tools.darkMode")}
      onClick={() => {
        const next = dark ? "light" : "dark";
        document.documentElement.dataset.theme = next;
        localStorage.setItem("theme", next);
        setDark(!dark);
      }}
    >
      {dark ? <Sun size={18} aria-hidden="true" /> : <Moon size={18} aria-hidden="true" />}
    </button>
  );
}

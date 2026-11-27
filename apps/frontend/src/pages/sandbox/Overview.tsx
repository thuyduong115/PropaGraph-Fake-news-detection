import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { query } from "../../api/client";
import type { Overview as OverviewData, SimLang } from "../../api/types";
import { useLive } from "../../api/useLive";
import Segmented from "../../components/Segmented";
import { StateView } from "../../components/StateView";
import SandboxNav from "../../components/sim/SandboxNav";
import { formatInt, formatPercent, labelText } from "../../lib/format";
import { LIVE_MS, scenarioText } from "../../lib/sim";

type LangFilter = SimLang | "all";

/** Tổng quan Sandbox: tin xếp theo điểm rủi ro trên phần cây đã hiện. */
export default function Overview() {
  const { t, i18n } = useTranslation();
  const [lang, setLang] = useState<LangFilter>("all");
  const path = `/sim/overview${query({ lang: lang === "all" ? null : lang })}`;
  const first = useLive<OverviewData>(path);
  const live = useLive<OverviewData>(first.data?.n_running ? path : null, LIVE_MS);
  const data = live.data ?? first.data;
  const nf = (n: number) => formatInt(n, i18n.language);

  return (
    <section>
      <header className="page-head">
        <h1>{t("sandbox.title")}</h1>
        <p className="muted lead">{t("sandbox.lead")}</p>
      </header>
      <SandboxNav />
      <StateView loading={first.loading} error={first.error} onRetry={first.reload}>
        {data && (
          <>
            <dl className="kpis">
              <div className="kpi">
                <dt>{t("sandbox.kpiNews")}</dt>
                <dd>{nf(data.n_news)}</dd>
              </div>
              <div className="kpi">
                <dt>{t("sandbox.kpiRunning")}</dt>
                <dd>{nf(data.n_running)}</dd>
              </div>
              <div className="kpi">
                <dt>
                  {t("sandbox.kpiRisk", {
                    threshold: formatPercent(data.threshold, i18n.language),
                  })}
                </dt>
                <dd>{data.can_score ? nf(data.n_high_risk) : t("common.none")}</dd>
              </div>
            </dl>
            <p className="muted model-note">
              {data.can_score
                ? t("sandbox.modelNote", { model: data.model })
                : t("sandbox.noModel")}
            </p>
            <div className="blog-bar">
              <Segmented
                label={t("blog.language")}
                value={lang}
                options={[
                  { value: "all", label: t("blog.langAll") },
                  { value: "vi", label: t("blog.langVi") },
                  { value: "en", label: t("blog.langEn") },
                ]}
                onChange={setLang}
              />
            </div>
            <div className="table-wrap">
              <table className="data">
                <caption className="sr-only">{t("sandbox.tableCaption")}</caption>
                <thead>
                  <tr>
                    <th scope="col">{t("sandbox.col.title")}</th>
                    <th scope="col">{t("sandbox.col.lang")}</th>
                    <th scope="col">{t("sandbox.col.label")}</th>
                    <th scope="col">{t("sandbox.col.scenario")}</th>
                    <th scope="col" className="num">
                      {t("sandbox.col.nodes")}
                    </th>
                    <th scope="col">{t("sandbox.col.risk")}</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((n) => (
                    <tr key={n.news_id}>
                      <td className="title-cell">
                        <Link to={`/sandbox/news/${n.news_id}`}>{n.title}</Link>
                        {n.running && <span className="live">{t("blog.live")}</span>}
                      </td>
                      <td>{n.lang.toUpperCase()}</td>
                      <td>
                        <span className={`badge badge-${n.label}`}>{labelText(n.label, t)}</span>
                      </td>
                      <td>
                        {scenarioText(n.scenario, t)}
                        {n.difficulty === "hard" && (
                          <span className="muted"> · {t("sandbox.hard")}</span>
                        )}
                      </td>
                      <td className="num">{nf(n.n_nodes)}</td>
                      <td>
                        {n.prob_fake === null ? (
                          <span className="muted">{t("common.none")}</span>
                        ) : (
                          <span className="risk">
                            <span className="risk-bar" aria-hidden="true">
                              <span
                                className={n.prob_fake > data.threshold ? "is-high" : undefined}
                                style={{ width: `${(n.prob_fake * 100).toFixed(1)}%` }}
                              />
                            </span>
                            {formatPercent(n.prob_fake, i18n.language)}
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </StateView>
    </section>
  );
}

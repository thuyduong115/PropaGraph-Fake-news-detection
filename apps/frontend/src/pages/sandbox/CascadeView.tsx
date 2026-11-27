import { ArrowLeft, Columns2, Newspaper } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";

import { correctionIndex, useSimTree } from "../../api/useSimTree";
import EarlyCurve from "../../components/EarlyCurve";
import PredictionGauge from "../../components/PredictionGauge";
import PropagationTree from "../../components/PropagationTree";
import { StateView } from "../../components/StateView";
import TimeSlider from "../../components/TimeSlider";
import KindLegend from "../../components/sim/KindLegend";
import { formatHours, formatInt, labelText } from "../../lib/format";
import { scenarioText } from "../../lib/sim";

/** Cây lan truyền của một tin mô phỏng: thanh trượt Δ giờ, điểm rủi ro, mốc đính chính. */
export default function CascadeView() {
  const { t, i18n } = useTranslation();
  const { id = "" } = useParams();
  const { cascade, timeline, kinds, names, loading, error, reload } = useSimTree(id);
  const [index, setIndex] = useState<number | null>(null);

  const points = timeline?.points ?? [];
  const current = index ?? Math.max(0, points.length - 1);
  const cutoff = points[current]?.cutoff_h ?? null;
  const markAt = correctionIndex(points, cascade?.correction_after_h ?? null);
  const after = cascade?.correction_after_h ?? null;
  const source = cascade?.nodes[0];

  return (
    <section>
      <Link to="/sandbox" className="back">
        <ArrowLeft size={16} aria-hidden="true" />
        {t("sandbox.back")}
      </Link>
      <StateView loading={loading} error={error} onRetry={reload}>
        {cascade && (
          <>
            <header className="page-head">
              <h1>{cascade.title}</h1>
              <p className="muted">
                {[
                  cascade.lang.toUpperCase(),
                  scenarioText(cascade.scenario, t),
                  cascade.running
                    ? t("sandbox.elapsed", {
                        time: formatHours(cascade.elapsed_h, t, i18n.language),
                      })
                    : null,
                ]
                  .filter(Boolean)
                  .join(" · ")}
              </p>
              <div className="actions">
                <Link className="btn" to={`/sandbox/news/${id}/compare`}>
                  <Columns2 size={16} aria-hidden="true" />
                  {t("sandbox.compare")}
                </Link>
                <Link className="btn" to={`/social/p/${id}`}>
                  <Newspaper size={16} aria-hidden="true" />
                  {t("sandbox.openBlog")}
                </Link>
              </div>
            </header>
            <div className="detail">
              <div className="detail-main">
                <div className="tree-frame">
                  <PropagationTree
                    nodes={cascade.nodes}
                    edges={cascade.edges}
                    cutoff={cutoff}
                    kinds={kinds}
                    names={names}
                  />
                </div>
                <KindLegend />
                {points.length > 0 && (
                  <TimeSlider
                    points={points}
                    index={current}
                    total={cascade.n_nodes_total}
                    onChange={setIndex}
                    mark={
                      markAt !== null && after !== null
                        ? {
                            index: markAt,
                            label: t("sandbox.correctionMark", {
                              after: formatHours(after, t, i18n.language),
                            }),
                          }
                        : undefined
                    }
                  />
                )}
              </div>
              <aside className="detail-side" aria-label={t("detail.panel")}>
                <PredictionGauge
                  probFake={points[current]?.prob_fake ?? null}
                  modelReady={timeline?.model_ready ?? false}
                  trueLabel={cascade.label}
                />
                {points.length > 0 && (
                  <EarlyCurve
                    points={points}
                    index={current}
                    total={cascade.n_nodes_total}
                    modelReady={timeline?.model_ready ?? false}
                  />
                )}
                <dl className="facts">
                  <dt>{t("detail.trueLabel")}</dt>
                  <dd>{labelText(cascade.label, t)}</dd>
                  <dt>{t("sandbox.source")}</dt>
                  <dd>{source ? `${source.display_name ?? source.user_id}` : ""}</dd>
                  <dt>{t("detail.nodes")}</dt>
                  <dd>{formatInt(cascade.n_nodes_total, i18n.language)}</dd>
                  <dt>{t("sandbox.correction")}</dt>
                  <dd>
                    {after === null
                      ? t("sandbox.noCorrection")
                      : t("sandbox.correctionAfter", {
                          after: formatHours(after, t, i18n.language),
                        })}
                  </dd>
                  <dt>{t("sandbox.model")}</dt>
                  <dd>{timeline?.model ?? t("common.none")}</dd>
                </dl>
                <p className="muted small">{t("sandbox.scoreNote")}</p>
              </aside>
            </div>
          </>
        )}
      </StateView>
    </section>
  );
}

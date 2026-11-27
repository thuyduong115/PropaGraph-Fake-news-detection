import { ArrowLeft } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";

import type { AdminNews } from "../../api/types";
import { useLive } from "../../api/useLive";
import { useSimTree } from "../../api/useSimTree";
import PropagationTree from "../../components/PropagationTree";
import { StateView } from "../../components/StateView";
import TimeSlider from "../../components/TimeSlider";
import KindLegend from "../../components/sim/KindLegend";
import { formatInt, formatPercent, labelText } from "../../lib/format";
import { scenarioText } from "../../lib/sim";

/**
 * Hai bản ngôn ngữ của cùng một câu chuyện đặt cạnh nhau, chung một thanh trượt (minh họa
 * kịch bản EN→VI của E9). Điểm ở đây do model profile chấm trên từng cây.
 */
export default function Compare() {
  const { t, i18n } = useTranslation();
  const { id = "" } = useParams();
  const story = useLive<AdminNews[]>(`/sim/news/${id}/story`);
  const ids = story.data?.map((s) => s.news_id) ?? [];
  const left = useSimTree(ids[0] ?? null);
  const right = useSimTree(ids[1] ?? null);
  const [index, setIndex] = useState<number | null>(null);

  const points = left.timeline?.points ?? [];
  const current = index ?? Math.max(0, points.length - 1);
  const cutoff = points[current]?.cutoff_h ?? null;
  const first = story.data?.[0];

  return (
    <section>
      <Link to={`/sandbox/news/${id}`} className="back">
        <ArrowLeft size={16} aria-hidden="true" />
        {t("sandbox.backTree")}
      </Link>
      <StateView loading={story.loading} error={story.error} onRetry={story.reload}>
        {first && (
          <>
            <header className="page-head">
              <h1>{t("sandbox.compareTitle")}</h1>
              <p className="muted">
                {[labelText(first.label, t), scenarioText(first.scenario, t)].join(" · ")}
              </p>
            </header>
            {points.length > 0 && left.cascade && (
              <TimeSlider
                points={points}
                index={current}
                total={left.cascade.n_nodes_total}
                onChange={setIndex}
              />
            )}
            <div className="compare">
              {[left, right].map((side, k) => {
                const news = story.data?.[k];
                if (!news) return null;
                const p = side.timeline?.points[current];
                return (
                  <article key={news.news_id} className="compare-col">
                    <header>
                      <span className="badge">{news.lang.toUpperCase()}</span>
                      <h2>
                        <Link to={`/sandbox/news/${news.news_id}`}>{news.title}</Link>
                      </h2>
                    </header>
                    <StateView loading={side.loading} error={side.error} onRetry={side.reload}>
                      {side.cascade && (
                        <div className="tree-frame">
                          <PropagationTree
                            nodes={side.cascade.nodes}
                            edges={side.cascade.edges}
                            cutoff={cutoff}
                            kinds={side.kinds}
                            names={side.names}
                          />
                        </div>
                      )}
                    </StateView>
                    <dl className="facts">
                      <dt>{t("detail.probFake")}</dt>
                      <dd>
                        {p?.prob_fake == null
                          ? t("common.none")
                          : formatPercent(p.prob_fake, i18n.language)}
                      </dd>
                      <dt>{t("sandbox.nodesSeen")}</dt>
                      <dd>
                        {p
                          ? `${formatInt(p.n_nodes_used, i18n.language)} / ${formatInt(
                              side.cascade?.n_nodes_total ?? 0,
                              i18n.language,
                            )}`
                          : ""}
                      </dd>
                    </dl>
                  </article>
                );
              })}
            </div>
            <KindLegend />
            <p className="muted small">{t("sandbox.compareNote")}</p>
          </>
        )}
      </StateView>
    </section>
  );
}

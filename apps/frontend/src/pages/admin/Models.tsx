import { CheckCircle2, CircleDashed } from "lucide-react";
import { useTranslation } from "react-i18next";

import type { Health } from "../../api/types";
import { useApi } from "../../api/useApi";
import { useLive } from "../../api/useLive";
import { StateView } from "../../components/StateView";
import { datasetText } from "../../lib/format";

type Entry = Record<string, unknown> & {
  dataset?: string;
  feature?: string;
  conv?: string;
  file?: string;
};

interface SimStatus {
  model: string | null;
  can_score: boolean;
}

/** Model: nguyên văn model_card.json do notebook xuất, kèm tình trạng nạp. Không tự tính số liệu. */
export default function Models() {
  const { t } = useTranslation();
  const card = useApi<Entry[] | Entry>("/models");
  const health = useApi<Health>("/health");
  const sim = useLive<SimStatus>("/admin/sim-status");
  const entries = Array.isArray(card.data) ? card.data : card.data ? [card.data] : [];
  const loaded = new Set(health.data?.models_loaded ?? []);
  const show = (v: unknown) =>
    v === undefined || v === null ? "" : typeof v === "object" ? JSON.stringify(v) : String(v);

  return (
    <section>
      <header className="page-head">
        <h1>{t("models.title")}</h1>
        <p className="muted lead">{t("models.lead")}</p>
      </header>
      <StateView loading={card.loading} error={card.error} onRetry={card.reload}>
        <div className="model-grid">
          {entries.map((e) => {
            const key = `${e.dataset}_${e.feature}`;
            const isLoaded = loaded.has(key);
            return (
              <article key={String(e.file ?? key)} className="model-card">
                <header>
                  <h2>
                    {datasetText(String(e.dataset ?? ""), t)} · {t(`features.${e.feature}`)} ·{" "}
                    {String(e.conv ?? "").toUpperCase()}
                  </h2>
                  <span
                    className={isLoaded ? "status-pill is-approved" : "status-pill is-unreviewed"}
                  >
                    {isLoaded ? (
                      <CheckCircle2 size={14} aria-hidden="true" />
                    ) : (
                      <CircleDashed size={14} aria-hidden="true" />
                    )}
                    {isLoaded ? t("models.loaded") : t("models.notLoaded")}
                  </span>
                </header>
                {sim.data?.model === key && (
                  <p className="model-sandbox">{t("models.sandboxModel")}</p>
                )}
                <dl className="facts">
                  {Object.entries(e)
                    .filter(([k]) => !["dataset", "feature", "conv"].includes(k))
                    .map(([k, v]) => (
                      <div key={k} className="facts-row">
                        <dt className="mono">{k}</dt>
                        <dd>{show(v)}</dd>
                      </div>
                    ))}
                </dl>
              </article>
            );
          })}
        </div>
      </StateView>
      <p className="muted small">{t("models.note")}</p>
    </section>
  );
}

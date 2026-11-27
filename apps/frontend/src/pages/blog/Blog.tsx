import { Repeat2 } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { query } from "../../api/client";
import type { FeedPage, SimLang } from "../../api/types";
import { useLive } from "../../api/useLive";
import Segmented from "../../components/Segmented";
import { StateView } from "../../components/StateView";
import Avatar from "../../components/sim/Avatar";
import CorrectionNote from "../../components/sim/CorrectionNote";
import SimBadge from "../../components/sim/SimBadge";
import { formatInt } from "../../lib/format";
import { LIVE_MS, timeAgo } from "../../lib/sim";

type LangFilter = SimLang | "all";

/** Bảng tin của mạng xã hội mô phỏng. Không có nhãn thật/giả: người đọc blog không thấy đáp án. */
export default function Blog() {
  const { t, i18n } = useTranslation();
  const [lang, setLang] = useState<LangFilter>(i18n.language === "en" ? "en" : "vi");
  const path = `/sim/news${query({ lang: lang === "all" ? null : lang, size: 100 })}`;
  const first = useLive<FeedPage>(path);
  const running = first.data?.items.some((i) => i.running) ?? false;
  const live = useLive<FeedPage>(running ? path : null, LIVE_MS);
  const data = live.data ?? first.data;

  return (
    <section className="blog">
      <header className="page-head">
        <h1>{t("blog.title")}</h1>
        <p className="muted lead">{t("blog.lead")}</p>
      </header>
      <div className="blog-bar">
        <Segmented
          label={t("blog.language")}
          value={lang}
          options={[
            { value: "vi", label: t("blog.langVi") },
            { value: "en", label: t("blog.langEn") },
            { value: "all", label: t("blog.langAll") },
          ]}
          onChange={setLang}
        />
        {data && <span className="muted">{t("blog.count", { count: data.total })}</span>}
      </div>
      <StateView
        loading={first.loading}
        error={first.error}
        onRetry={first.reload}
        empty={data?.items.length === 0}
        emptyText={t("blog.empty")}
      >
        <ol className="feed">
          {data?.items.map((item) => (
            <li key={item.news_id}>
              <article className="post card-link">
                <header className="post-head">
                  <Avatar account={item.source} />
                  <span className="post-meta">
                    <time dateTime={item.created_at ?? undefined}>
                      {timeAgo(item.created_at, i18n.language)}
                    </time>
                    <SimBadge />
                  </span>
                </header>
                <h2 className="post-title">
                  <Link to={`/blog/${item.news_id}`} className="stretched">
                    {item.title}
                  </Link>
                </h2>
                {item.body && <p className="post-body">{item.body}</p>}
                {item.correction && <CorrectionNote correction={item.correction} />}
                <footer className="post-foot">
                  <span className="shares">
                    <Repeat2 size={16} aria-hidden="true" />
                    {t("blog.shares", {
                      count: item.n_shares,
                      value: formatInt(item.n_shares, i18n.language),
                    })}
                  </span>
                  {item.running && <span className="live">{t("blog.live")}</span>}
                </footer>
              </article>
            </li>
          ))}
        </ol>
      </StateView>
    </section>
  );
}

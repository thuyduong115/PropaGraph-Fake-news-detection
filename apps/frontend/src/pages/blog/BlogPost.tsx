import { ArrowLeft, Repeat2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";

import type { Account, NewsDetail } from "../../api/types";
import { useLive } from "../../api/useLive";
import { StateView } from "../../components/StateView";
import Avatar from "../../components/sim/Avatar";
import CorrectionNote from "../../components/sim/CorrectionNote";
import SimBadge from "../../components/sim/SimBadge";
import { formatHours, formatInt } from "../../lib/format";
import { LIVE_MS, timeAgo } from "../../lib/sim";

export default function BlogPost() {
  const { t, i18n } = useTranslation();
  const { id = "" } = useParams();
  const first = useLive<NewsDetail>(`/sim/news/${id}`);
  const live = useLive<NewsDetail>(first.data?.running ? `/sim/news/${id}` : null, LIVE_MS);
  const post = live.data ?? first.data;
  const names = new Map<string, Account>();
  if (post) {
    names.set(post.source.user_id, post.source);
    for (const r of post.reshares) names.set(r.account.user_id, r.account);
  }

  return (
    <section className="blog">
      <Link to="/blog" className="back">
        <ArrowLeft size={16} aria-hidden="true" />
        {t("blog.back")}
      </Link>
      <StateView loading={first.loading} error={first.error} onRetry={first.reload}>
        {post && (
          <>
            <article className="post post-full">
              <header className="post-head">
                <Avatar account={post.source} />
                <span className="post-meta">
                  <time dateTime={post.created_at ?? undefined}>
                    {timeAgo(post.created_at, i18n.language)}
                  </time>
                  <SimBadge />
                </span>
              </header>
              <h1 className="post-title">{post.title}</h1>
              {post.body && <p className="post-body">{post.body}</p>}
              {post.correction && <CorrectionNote correction={post.correction} />}
            </article>
            <h2 className="section-title">
              <Repeat2 size={18} aria-hidden="true" />
              {t("blog.reshares", {
                count: post.reshares.length,
                value: formatInt(post.reshares.length, i18n.language),
              })}
              {post.running && <span className="live">{t("blog.live")}</span>}
            </h2>
            {post.reshares.length === 0 ? (
              <p className="state">{t("blog.noReshares")}</p>
            ) : (
              <ol className="reshares">
                {post.reshares.map((r) => {
                  const from = r.parent_user_id ? names.get(r.parent_user_id) : undefined;
                  return (
                    <li key={r.account.user_id}>
                      <Avatar account={r.account} />
                      <span className="muted reshare-meta">
                        {t("blog.resharedFrom", {
                          who: from?.display_name ?? r.parent_user_id ?? "",
                          after: formatHours(r.t_h, t, i18n.language),
                        })}
                      </span>
                    </li>
                  );
                })}
              </ol>
            )}
          </>
        )}
      </StateView>
    </section>
  );
}

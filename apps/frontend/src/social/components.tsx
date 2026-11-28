import { BadgeCheck, Heart, Link2, MessageSquareText, Repeat2, TriangleAlert } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";

import { ApiError, apiPost } from "../api/client";
import { formatHours } from "../lib/format";
import { initials, timeAgo } from "../lib/sim";
import { avatarColor, type Post, type Profile, type Toggle } from "./api";

export function Avatar({ p, size = 40 }: { p: Profile; size?: number }) {
  return (
    <span
      className="sx-avatar"
      style={{
        width: size,
        height: size,
        background: avatarColor(p.handle),
        fontSize: size * 0.36,
      }}
      aria-hidden="true"
    >
      {initials(p.display_name ?? p.handle)}
    </span>
  );
}

export function Name({ p, link = true }: { p: Profile; link?: boolean }) {
  const { t } = useTranslation();
  const name = (
    <span className="sx-name">
      <strong>{p.display_name ?? p.handle}</strong>
      {p.verified && (
        <BadgeCheck size={17} className="sx-verified" aria-label={t("social.verified")} />
      )}
    </span>
  );
  return link && p.handle ? (
    <Link to={`/social/u/${p.handle}`} className="sx-name-link">
      {name}
    </Link>
  ) : (
    name
  );
}

function compact(n: number, lang: string): string {
  return n === 0 ? "" : new Intl.NumberFormat(lang, { notation: "compact" }).format(n);
}

/** Một bài trên dòng thời gian. Thích và chia sẻ lại cập nhật ngay, gửi lên sau. */
export function PostCard({ post, big = false }: { post: Post; big?: boolean }) {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const [liked, setLiked] = useState({ on: post.liked, count: post.n_likes });
  const [shared, setShared] = useState({ on: post.reposted, count: post.n_reposts });
  const [error, setError] = useState<string>();

  useEffect(() => setLiked({ on: post.liked, count: post.n_likes }), [post.liked, post.n_likes]);
  useEffect(
    () => setShared({ on: post.reposted, count: post.n_reposts }),
    [post.reposted, post.n_reposts],
  );

  async function toggle(kind: "like" | "repost") {
    const [cur, set] = kind === "like" ? [liked, setLiked] : [shared, setShared];
    set({ on: !cur.on, count: cur.count + (cur.on ? -1 : 1) });
    setError(undefined);
    try {
      set(await apiPost<Toggle>(`/social/posts/${post.news_id}/${kind}`));
    } catch (e) {
      set(cur);
      setError(e instanceof ApiError ? e.message : t("social.actionFailed"));
    }
  }

  const open = () => navigate(`/social/p/${post.news_id}`);
  const own = post.author.is_me;

  return (
    <article className={big ? "sx-post is-big" : "sx-post"}>
      {post.reposted_by && !big && (
        <p className="sx-context">
          <Repeat2 size={15} aria-hidden="true" />
          {t("social.repostedBy", { name: post.reposted_by.display_name })}
        </p>
      )}
      <div className="sx-post-grid">
        <Avatar p={post.author} size={big ? 48 : 40} />
        <div className="sx-post-main">
          <header className="sx-post-head">
            <Name p={post.author} />
            <span className="sx-handle">@{post.author.handle}</span>
            <span className="sx-dot" aria-hidden="true">
              ·
            </span>
            <Link to={`/social/p/${post.news_id}`} className="sx-time">
              <time dateTime={post.created_at ?? undefined}>
                {timeAgo(post.created_at, i18n.language)}
              </time>
            </Link>
            {post.running && <span className="sx-live">{t("social.spreading")}</span>}
          </header>
          <div
            className="sx-text"
            lang={post.lang}
            onClick={big ? undefined : open}
            role={big ? undefined : "link"}
          >
            {post.member_post ? (
              <p>{post.title}</p>
            ) : (
              <>
                <p className="sx-headline">{post.title}</p>
                {post.body && <p>{post.body}</p>}
              </>
            )}
          </div>
          {(post.flagged || post.correction_after_h !== null) && (
            <aside className="sx-warn" role="note" aria-label={t("social.warnLabel")}>
              <TriangleAlert size={18} aria-hidden="true" className="sx-warn-icon" />
              <div>
                <p className="sx-warn-title">
                  {post.flagged ? t("social.warnTitle") : t("social.correctedTitle")}
                </p>
                {post.flagged && <p>{t("social.warnBody")}</p>}
                {post.correction_after_h !== null && (
                  <p>
                    {t("social.noteBody", {
                      who: post.correction_by?.display_name ?? t("social.factchecker"),
                      after: formatHours(post.correction_after_h, t, i18n.language),
                    })}
                  </p>
                )}
              </div>
            </aside>
          )}
          <footer className="sx-actions">
            <Link
              to={`/social/p/${post.news_id}`}
              className="sx-act"
              aria-label={t("social.openPost")}
            >
              <MessageSquareText size={18} aria-hidden="true" />
            </Link>
            <button
              type="button"
              className={shared.on ? "sx-act is-repost is-on" : "sx-act is-repost"}
              aria-pressed={shared.on}
              aria-label={t(shared.on ? "social.unrepost" : "social.repost")}
              onClick={() => toggle("repost")}
              disabled={own}
              title={own ? t("social.ownPost") : undefined}
            >
              <Repeat2 size={19} aria-hidden="true" />
              <span>{compact(shared.count, i18n.language)}</span>
            </button>
            <button
              type="button"
              className={liked.on ? "sx-act is-like is-on" : "sx-act is-like"}
              aria-pressed={liked.on}
              aria-label={t(liked.on ? "social.unlike" : "social.like")}
              onClick={() => toggle("like")}
            >
              <Heart size={18} aria-hidden="true" fill={liked.on ? "currentColor" : "none"} />
              <span>{compact(liked.count, i18n.language)}</span>
            </button>
            <button
              type="button"
              className="sx-act"
              aria-label={t("social.copyLink")}
              onClick={() =>
                navigator.clipboard?.writeText(`${window.location.origin}/social/p/${post.news_id}`)
              }
            >
              <Link2 size={18} aria-hidden="true" />
            </button>
          </footer>
          {error && (
            <p className="sx-error" role="alert">
              {error}
            </p>
          )}
        </div>
      </div>
    </article>
  );
}

const MAX = 280;

/** Ô soạn bài. Bài thành viên là dữ liệu mô phỏng, không gắn nhãn thật/giả. */
export function Composer({ me, onPosted }: { me: Profile; onPosted: () => void }) {
  const { t, i18n } = useTranslation();
  const [text, setText] = useState("");
  const [lang, setLang] = useState<"vi" | "en">(i18n.language === "en" ? "en" : "vi");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const ref = useRef<HTMLTextAreaElement>(null);
  const left = MAX - text.length;

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${el.scrollHeight}px`;
  }, [text]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!text.trim() || left < 0) return;
    setBusy(true);
    setError(undefined);
    try {
      await apiPost("/social/posts", { text: text.trim(), lang });
      setText("");
      onPosted();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("social.actionFailed"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="sx-composer" onSubmit={submit}>
      <Avatar p={me} />
      <div className="sx-composer-main">
        <label htmlFor="sx-compose" className="sr-only">
          {t("social.composeLabel")}
        </label>
        <textarea
          id="sx-compose"
          ref={ref}
          rows={2}
          value={text}
          maxLength={MAX + 40}
          placeholder={t("social.composePlaceholder")}
          onChange={(e) => setText(e.target.value)}
        />
        <div className="sx-composer-bar">
          <div className="sx-lang" role="radiogroup" aria-label={t("social.postLang")}>
            {(["vi", "en"] as const).map((l) => (
              <button
                key={l}
                type="button"
                role="radio"
                aria-checked={lang === l}
                className={lang === l ? "is-on" : undefined}
                onClick={() => setLang(l)}
              >
                {l.toUpperCase()}
              </button>
            ))}
          </div>
          <span className={left < 20 ? "sx-count is-low" : "sx-count"} aria-live="polite">
            {text.length > 0 ? left : ""}
          </span>
          <button
            type="submit"
            className="sx-btn sx-btn-primary"
            disabled={busy || !text.trim() || left < 0}
          >
            {busy ? t("social.posting") : t("social.post")}
          </button>
        </div>
        {error && (
          <p className="sx-error" role="alert">
            {error}
          </p>
        )}
      </div>
    </form>
  );
}

export function FollowButton({ p, onChange }: { p: Profile; onChange?: (on: boolean) => void }) {
  const { t } = useTranslation();
  const [on, setOn] = useState(p.followed);
  const [busy, setBusy] = useState(false);
  useEffect(() => setOn(p.followed), [p.followed]);
  if (p.is_me) return null;
  return (
    <button
      type="button"
      className={on ? "sx-btn sx-btn-outline sx-follow is-on" : "sx-btn sx-btn-dark sx-follow"}
      aria-pressed={on}
      disabled={busy}
      onClick={async () => {
        setBusy(true);
        try {
          const r = await apiPost<Toggle>(`/social/users/${p.user_id}/follow`);
          setOn(r.on);
          onChange?.(r.on);
        } finally {
          setBusy(false);
        }
      }}
    >
      <span className="sx-follow-on">{on ? t("social.following") : t("social.follow")}</span>
      {on && <span className="sx-follow-off">{t("social.unfollow")}</span>}
    </button>
  );
}

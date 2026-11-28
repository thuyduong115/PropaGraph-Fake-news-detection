import { ArrowLeft, Repeat2 } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useLocation, useNavigate, useParams } from "react-router-dom";

import { ApiError } from "../api/client";
import { useLive } from "../api/useLive";
import { formatHours, formatInt } from "../lib/format";
import type { PostDetail, Timeline, UserPage } from "./api";
import { Avatar, Composer, FollowButton, Name, PostCard } from "./components";
import { useSocialAuth } from "./SocialAuth";
import { Brand, SimFooter } from "./SocialLayout";

const LIVE_MS = 4000;

function Empty({ title, body }: { title: string; body: string }) {
  return (
    <div className="sx-empty">
      <h2>{title}</h2>
      <p>{body}</p>
    </div>
  );
}

function Loading() {
  const { t } = useTranslation();
  return <p className="sx-loading">{t("common.loading")}</p>;
}

function ErrorBox({ error, retry }: { error: Error; retry: () => void }) {
  const { t } = useTranslation();
  return (
    <div className="sx-empty" role="alert">
      <p>{t("common.error", { message: error.message })}</p>
      <button type="button" className="sx-btn sx-btn-outline" onClick={retry}>
        {t("common.retry")}
      </button>
    </div>
  );
}

/** Trang chủ: hai tab Dành cho bạn / Đang theo dõi, ô soạn bài, dòng thời gian. */
export function Home() {
  const { t } = useTranslation();
  const { me } = useSocialAuth();
  const [tab, setTab] = useState<"for_you" | "following">("for_you");
  const path = `/social/timeline?tab=${tab}`;
  const first = useLive<Timeline>(path);
  const running = first.data?.items.some((p) => p.running) ?? false;
  const live = useLive<Timeline>(running ? path : null, LIVE_MS);
  const data = live.data ?? first.data;

  return (
    <>
      <div className="sx-sticky">
        <h1 className="sr-only">{t("social.home")}</h1>
        <div className="sx-tabs" role="tablist" aria-label={t("social.timeline")}>
          {(["for_you", "following"] as const).map((k) => (
            <button
              key={k}
              type="button"
              role="tab"
              aria-selected={tab === k}
              className={tab === k ? "is-on" : undefined}
              onClick={() => setTab(k)}
            >
              <span>{t(`social.tabs.${k}`)}</span>
            </button>
          ))}
        </div>
      </div>
      {me && <Composer me={me} onPosted={first.reload} />}
      {first.error && <ErrorBox error={first.error} retry={first.reload} />}
      {first.loading && <Loading />}
      {data?.items.length === 0 &&
        (tab === "following" ? (
          <Empty title={t("social.emptyFollowingTitle")} body={t("social.emptyFollowingBody")} />
        ) : (
          <Empty title={t("social.emptyTitle")} body={t("social.emptyBody")} />
        ))}
      <div className="sx-feed">{data?.items.map((p) => <PostCard key={p.news_id} post={p} />)}</div>
    </>
  );
}

function BackBar({ title, sub }: { title: string; sub?: string }) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  return (
    <div className="sx-sticky sx-backbar">
      <button
        type="button"
        className="sx-icon-btn"
        onClick={() => (window.history.length > 1 ? navigate(-1) : navigate("/social"))}
        aria-label={t("social.back")}
      >
        <ArrowLeft size={20} aria-hidden="true" />
      </button>
      <div>
        <h1>{title}</h1>
        {sub && <p className="sx-handle">{sub}</p>}
      </div>
    </div>
  );
}

/** Một bài và danh sách người đã chia sẻ lại (ai chia sẻ từ ai, sau bao lâu). */
export function PostPage() {
  const { t, i18n } = useTranslation();
  const { id = "" } = useParams();
  const first = useLive<PostDetail>(`/social/posts/${id}`);
  const live = useLive<PostDetail>(first.data?.running ? `/social/posts/${id}` : null, LIVE_MS);
  const post = live.data ?? first.data;

  return (
    <>
      <BackBar title={t("social.postTitle")} />
      {first.error && <ErrorBox error={first.error} retry={first.reload} />}
      {first.loading && <Loading />}
      {post && (
        <>
          <PostCard post={post} big />
          <h2 className="sx-section">
            <Repeat2 size={18} aria-hidden="true" />
            {t("social.nReposts", {
              count: post.reposts.length,
              value: formatInt(post.reposts.length, i18n.language),
            })}
          </h2>
          {post.reposts.length === 0 ? (
            <Empty title={t("social.noRepostsTitle")} body={t("social.noRepostsBody")} />
          ) : (
            <ol className="sx-people">
              {post.reposts.map((r) => (
                <li key={r.account.user_id}>
                  <Avatar p={r.account} />
                  <span className="sx-people-text">
                    <Name p={r.account} />
                    <span className="sx-handle">
                      {t("social.repostedFrom", {
                        who: r.parent?.display_name ?? "",
                        after: formatHours(r.t_h, t, i18n.language),
                      })}
                    </span>
                  </span>
                  <FollowButton p={r.account} />
                </li>
              ))}
            </ol>
          )}
        </>
      )}
    </>
  );
}

/** Trang hồ sơ: ảnh bìa màu, số người theo dõi, bài đã đăng hoặc chia sẻ lại. */
export function ProfilePage() {
  const { t, i18n } = useTranslation();
  const { handle = "" } = useParams();
  const page = useLive<UserPage>(`/social/users/${handle}`);
  const [followOn, setFollowOn] = useState<boolean | null>(null);
  const p = page.data?.profile;
  const nf = (n: number) => formatInt(n, i18n.language);

  return (
    <>
      <BackBar
        title={p?.display_name ?? `@${handle}`}
        sub={page.data ? t("social.nPosts", { count: page.data.posts.length }) : undefined}
      />
      {page.error && <ErrorBox error={page.error} retry={page.reload} />}
      {page.loading && <Loading />}
      {p && page.data && (
        <>
          <section className="sx-profile">
            <div className="sx-cover" aria-hidden="true" />
            <div className="sx-profile-row">
              <span className="sx-profile-avatar">
                <Avatar p={p} size={112} />
              </span>
              <FollowButton p={p} onChange={setFollowOn} />
            </div>
            <h2 className="sx-profile-name">
              <Name p={p} link={false} />
            </h2>
            <p className="sx-handle">@{p.handle}</p>
            <p className="sx-stats">
              <span>
                <strong>{nf(p.n_following)}</strong> {t("social.followingCount")}
              </span>
              <span>
                <strong>
                  {nf(p.n_followers - Number(p.followed) + Number(followOn ?? p.followed))}
                </strong>{" "}
                {t("social.followersCount")}
              </span>
            </p>
          </section>
          {page.data.posts.length === 0 ? (
            <Empty title={t("social.noPostsTitle")} body={t("social.noPostsBody")} />
          ) : (
            <div className="sx-feed">
              {page.data.posts.map((post) => (
                <PostCard key={post.news_id} post={post} />
              ))}
            </div>
          )}
        </>
      )}
    </>
  );
}

/** Đăng nhập / đăng ký thành viên, bố cục hai cột như trang chào của X. */
export function AuthPage() {
  const { t, i18n } = useTranslation();
  const { me, checking, login, register } = useSocialAuth();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from ?? "/social";
  const [mode, setMode] = useState<"login" | "register">("login");
  const [form, setForm] = useState({ username: "", password: "", display_name: "" });
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);

  if (checking) return <Loading />;
  if (me) return <Navigate to={from.startsWith("/social") ? from : "/social"} replace />;

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm((f) => ({ ...f, [k]: e.target.value }));

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(undefined);
    try {
      if (mode === "login") await login(form.username.trim(), form.password);
      else
        await register({
          username: form.username.trim(),
          password: form.password,
          display_name: form.display_name.trim(),
          lang: i18n.language === "en" ? "en" : "vi",
        });
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) setError(t("social.auth.invalid"));
      else if (err instanceof ApiError && err.status === 409) setError(t("social.auth.taken"));
      else if (err instanceof ApiError && err.status === 422) setError(t("social.auth.rules"));
      else setError(t("social.auth.failed"));
    } finally {
      setBusy(false);
    }
  }

  const valid =
    form.username.trim().length >= (mode === "register" ? 3 : 1) &&
    form.password.length >= (mode === "register" ? 6 : 1) &&
    (mode === "login" || form.display_name.trim().length > 0);

  return (
    <div className="sx sx-auth">
      <div className="sx-auth-art" aria-hidden="true">
        <Brand />
      </div>
      <div className="sx-auth-main">
        <h1>{t("social.auth.headline")}</h1>
        <p className="sx-auth-sub">{t("social.auth.sub")}</p>
        <div className="sx-tabs sx-auth-tabs" role="tablist">
          {(["login", "register"] as const).map((m) => (
            <button
              key={m}
              type="button"
              role="tab"
              aria-selected={mode === m}
              className={mode === m ? "is-on" : undefined}
              onClick={() => {
                setMode(m);
                setError(undefined);
              }}
            >
              <span>{t(`social.auth.${m}`)}</span>
            </button>
          ))}
        </div>
        <form className="sx-form" onSubmit={submit} noValidate>
          {mode === "register" && (
            <div className="sx-field">
              <label htmlFor="sx-name">{t("social.auth.displayName")}</label>
              <input
                id="sx-name"
                autoComplete="name"
                maxLength={50}
                value={form.display_name}
                onChange={set("display_name")}
              />
            </div>
          )}
          <div className="sx-field">
            <label htmlFor="sx-user">{t("social.auth.username")}</label>
            <input
              id="sx-user"
              autoComplete="username"
              maxLength={20}
              value={form.username}
              onChange={set("username")}
              aria-describedby={mode === "register" ? "sx-user-hint" : undefined}
            />
            {mode === "register" && (
              <p id="sx-user-hint" className="sx-hint">
                {t("social.auth.usernameHint")}
              </p>
            )}
          </div>
          <div className="sx-field">
            <label htmlFor="sx-pass">{t("social.auth.password")}</label>
            <input
              id="sx-pass"
              type="password"
              autoComplete={mode === "login" ? "current-password" : "new-password"}
              value={form.password}
              onChange={set("password")}
              aria-describedby={mode === "register" ? "sx-pass-hint" : undefined}
            />
            {mode === "register" && (
              <p id="sx-pass-hint" className="sx-hint">
                {t("social.auth.passwordHint")}
              </p>
            )}
          </div>
          {error && (
            <p className="sx-error" role="alert">
              {error}
            </p>
          )}
          <button
            type="submit"
            className="sx-btn sx-btn-primary sx-btn-wide"
            disabled={busy || !valid}
          >
            {busy ? t("common.loading") : t(`social.auth.${mode}Submit`)}
          </button>
        </form>
        <p className="sx-auth-switch">
          <Link to="/">{t("social.auth.toConsole")}</Link>
        </p>
        <SimFooter />
      </div>
    </div>
  );
}

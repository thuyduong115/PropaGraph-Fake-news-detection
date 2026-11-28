import { Feather, Home, Languages, LogOut, Moon, Sun, UserRound } from "lucide-react";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, NavLink, Navigate, Outlet, useLocation, useNavigate } from "react-router-dom";

import { useLive } from "../api/useLive";
import { formatInt } from "../lib/format";
import type { Sidebar } from "./api";
import { Avatar, FollowButton, Name } from "./components";
import { SocialAuthProvider, useSocialAuth } from "./SocialAuth";
import "./social.css";

type Theme = "light" | "dark";

function useTheme(): [Theme, () => void] {
  const [theme, setTheme] = useState<Theme>(() => {
    const saved = localStorage.getItem("theme");
    if (saved === "light" || saved === "dark") return saved;
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  });
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("theme", theme);
  }, [theme]);
  return [theme, () => setTheme((t) => (t === "dark" ? "light" : "dark"))];
}

/** Logo MyCity: ô vuông bo góc, đường chân trời ba khối nhà và một chấm thông báo. */
export function Brand({ size = 32 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true" className="sx-brand">
      <rect width="32" height="32" rx="9" className="sx-brand-tile" />
      <rect x="6.5" y="15" width="5" height="11" rx="1.6" className="sx-brand-city" />
      <rect x="13.5" y="9" width="5" height="17" rx="1.6" className="sx-brand-city" />
      <rect x="20.5" y="17.5" width="5" height="8.5" rx="1.6" className="sx-brand-city" />
      <circle cx="24.5" cy="9" r="2.6" className="sx-brand-dot" />
    </svg>
  );
}

/** Ghi chú mô phỏng + câu miễn trừ bắt buộc (AGENTS.md quy tắc 9) cho mọi trang cổng. */
export function SimFooter() {
  const { t } = useTranslation();
  return (
    <footer className="sx-foot">
      <p>
        <span className="sx-sim">{t("sim.badge")}</span> {t("social.simNote")}
      </p>
      <p>{t("footer.disclaimer")}</p>
    </footer>
  );
}

function RightRail() {
  const { t, i18n } = useTranslation();
  const side = useLive<Sidebar>("/social/sidebar");
  return (
    <aside className="sx-right" aria-label={t("social.sidebar")}>
      {side.data && side.data.trending.length > 0 && (
        <section className="sx-box">
          <h2>{t("social.trending")}</h2>
          <ol>
            {side.data.trending.map((p) => (
              <li key={p.news_id}>
                <Link to={`/social/p/${p.news_id}`} className="sx-trend">
                  <span className="sx-trend-meta">
                    {p.running ? t("social.spreading") : `@${p.author.handle}`}
                  </span>
                  <span className="sx-trend-title">{p.title}</span>
                  <span className="sx-trend-meta">
                    {t("social.nReposts", {
                      count: p.n_reposts,
                      value: formatInt(p.n_reposts, i18n.language),
                    })}
                  </span>
                </Link>
              </li>
            ))}
          </ol>
        </section>
      )}
      {side.data && side.data.suggestions.length > 0 && (
        <section className="sx-box">
          <h2>{t("social.whoToFollow")}</h2>
          <ul>
            {side.data.suggestions.map((p) => (
              <li key={p.user_id} className="sx-suggest">
                <Avatar p={p} />
                <span className="sx-suggest-text">
                  <Name p={p} />
                  <span className="sx-handle">@{p.handle}</span>
                </span>
                <FollowButton p={p} />
              </li>
            ))}
          </ul>
        </section>
      )}
      <SimFooter />
    </aside>
  );
}

/** Ba cột kiểu X: điều hướng, dòng thời gian, cột gợi ý. Chưa đăng nhập thì về trang đăng nhập. */
export function Shell() {
  const { t, i18n } = useTranslation();
  const { me, checking, simReady, logout } = useSocialAuth();
  const [theme, toggleTheme] = useTheme();
  const navigate = useNavigate();
  const location = useLocation();

  if (checking) return <p className="sx-loading">{t("common.loading")}</p>;
  if (!me) {
    return <Navigate to="/social/login" replace state={{ from: location.pathname, simReady }} />;
  }

  const nav = [
    { to: "/social", icon: Home, label: t("social.home"), end: true },
    { to: `/social/u/${me.handle}`, icon: UserRound, label: t("social.profile"), end: false },
  ];

  return (
    <div className="sx">
      <a href="#sx-main" className="skip">
        {t("nav.skip")}
      </a>
      <header className="sx-left">
        <div className="sx-left-inner">
          <div className="sx-logo-row">
            <Link to="/social" className="sx-logo" aria-label={t("social.brand")}>
              <Brand />
              <span className="sx-logo-text">{t("social.brand")}</span>
            </Link>
            <span className="sx-sim sx-sim-rail">{t("sim.badge")}</span>
          </div>
          <nav aria-label={t("nav.label")} className="sx-nav">
            {nav.map((n) => (
              <NavLink key={n.to} to={n.to} end={n.end} className="sx-nav-item">
                <n.icon size={24} aria-hidden="true" />
                <span>{n.label}</span>
              </NavLink>
            ))}
          </nav>
          <button
            type="button"
            className="sx-btn sx-btn-primary sx-post-cta"
            onClick={() => {
              navigate("/social");
              window.setTimeout(() => document.getElementById("sx-compose")?.focus(), 50);
            }}
          >
            <Feather size={20} aria-hidden="true" className="sx-cta-icon" />
            <span>{t("social.post")}</span>
          </button>
          <div className="sx-rail-bottom">
            <div className="sx-prefs" role="group" aria-label={t("social.prefs")}>
              <button
                type="button"
                className="sx-pref"
                onClick={() => i18n.changeLanguage(i18n.language === "vi" ? "en" : "vi")}
                aria-label={t("tools.languageAria")}
                title={t("tools.languageAria")}
              >
                <Languages size={17} aria-hidden="true" />
                <span>{i18n.language === "vi" ? "EN" : "VI"}</span>
              </button>
              <button
                type="button"
                className="sx-pref"
                onClick={toggleTheme}
                aria-label={theme === "dark" ? t("social.themeLight") : t("social.themeDark")}
                title={theme === "dark" ? t("social.themeLight") : t("social.themeDark")}
              >
                {theme === "dark" ? (
                  <Sun size={17} aria-hidden="true" />
                ) : (
                  <Moon size={17} aria-hidden="true" />
                )}
                <span>{theme === "dark" ? t("social.light") : t("social.dark")}</span>
              </button>
            </div>
            <div className="sx-me">
              <Avatar p={me} />
              <span className="sx-me-text">
                <strong>{me.display_name}</strong>
                <span className="sx-handle">@{me.handle}</span>
              </span>
              <button
                type="button"
                className="sx-icon-btn"
                onClick={async () => {
                  await logout();
                  navigate("/social/login");
                }}
                aria-label={t("social.logout")}
                title={t("social.logout")}
              >
                <LogOut size={18} aria-hidden="true" />
              </button>
            </div>
          </div>
        </div>
      </header>
      <main id="sx-main" className="sx-center">
        <Outlet />
      </main>
      <RightRail />
    </div>
  );
}

/** Cổng mạng xã hội mô phỏng: phiên thành viên riêng cho mọi route /social/*. */
export default function SocialRoot() {
  return (
    <SocialAuthProvider>
      <Outlet />
    </SocialAuthProvider>
  );
}

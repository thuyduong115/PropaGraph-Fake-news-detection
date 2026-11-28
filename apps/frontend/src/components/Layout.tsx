import {
  Activity,
  BarChart3,
  Bot,
  Boxes,
  ExternalLink,
  FlaskConical,
  GitBranch,
  Info,
  Languages,
  LogOut,
  Menu,
  Moon,
  ShieldCheck,
  ShieldQuestion,
  Sun,
  TriangleAlert,
  Users,
  Workflow,
  X,
  type LucideIcon,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";

import type { Health } from "../api/types";
import { useApi } from "../api/useApi";
import { useAuth } from "../auth/AuthContext";

type Theme = "light" | "dark";

function initialTheme(): Theme {
  try {
    const saved = localStorage.getItem("theme");
    if (saved === "light" || saved === "dark") return saved;
  } catch {
    /* localStorage bị chặn: dùng theo hệ thống */
  }
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

interface Item {
  to: string;
  key: string;
  icon: LucideIcon;
  end?: boolean;
  external?: boolean;
}

interface Group {
  key: string;
  admin?: boolean;
  items: Item[];
}

// Nhóm điều hướng của console. Đổi route thì cập nhật DATA_BOUNDARY.md mục 5.
const GROUPS: Group[] = [
  {
    key: "nav.groupResearch",
    items: [
      { to: "/", key: "nav.explorer", icon: GitBranch, end: true },
      { to: "/results", key: "nav.results", icon: BarChart3 },
      { to: "/data-reliability", key: "nav.dataReliability", icon: ShieldQuestion },
    ],
  },
  {
    key: "nav.groupSandbox",
    admin: true,
    items: [
      { to: "/sandbox", key: "nav.sandbox", icon: Workflow, end: true },
      { to: "/sandbox/simulator", key: "nav.simulator", icon: FlaskConical },
    ],
  },
  {
    key: "nav.groupAdmin",
    admin: true,
    items: [
      { to: "/admin/moderation", key: "nav.moderation", icon: ShieldCheck },
      { to: "/admin/users", key: "nav.users", icon: Users },
      { to: "/admin/models", key: "nav.models", icon: Boxes },
      { to: "/admin/system", key: "nav.system", icon: Activity },
    ],
  },
  {
    key: "nav.groupLinks",
    items: [
      { to: "/social", key: "nav.socialLink", icon: ExternalLink, external: true },
      { to: "/botfarm", key: "nav.botfarmLink", icon: Bot, external: true },
      { to: "/about", key: "nav.about", icon: Info },
    ],
  },
];

/** Khung console quản trị: thanh bên trái theo nhóm, thanh trên chứa công cụ. */
export default function Layout() {
  const { t, i18n } = useTranslation();
  const { me, logout } = useAuth();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [theme, setTheme] = useState<Theme>(initialTheme);
  const [open, setOpen] = useState(false);
  const health = useApi<Health>("/health");
  const simulated = pathname.startsWith("/sandbox");
  const isAdmin = me?.role === "admin";

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("theme", theme);
    } catch {
      /* bỏ qua */
    }
  }, [theme]);

  useEffect(() => {
    document.documentElement.lang = i18n.language;
    try {
      localStorage.setItem("lang", i18n.language);
    } catch {
      /* bỏ qua */
    }
  }, [i18n.language]);

  useEffect(() => setOpen(false), [pathname]);

  const signedIn = me && me.username !== "anonymous";
  const groups = GROUPS.filter((g) => !g.admin || isAdmin).map((g) => ({
    ...g,
    items: g.items.filter((i) => i.to !== "/botfarm" || isAdmin),
  }));

  return (
    <div className={open ? "console is-open" : "console"}>
      <a href="#main" className="skip">
        {t("nav.skip")}
      </a>
      <aside className="side" aria-label={t("nav.label")}>
        <NavLink to="/" className="brand side-brand">
          <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">
            <circle cx="12" cy="12" r="4" className="brand-root" />
            <circle cx="4" cy="5" r="2" className="brand-leaf" />
            <circle cx="20" cy="6" r="2" className="brand-leaf" />
            <circle cx="6" cy="20" r="2" className="brand-leaf" />
            <path d="M12 12 4 5M12 12l8-6M12 12l-6 8" className="brand-edge" />
          </svg>
          <span>
            {t("app.name")}
            <small>{t("nav.console")}</small>
          </span>
        </NavLink>
        {me && (
          <nav className="side-nav">
            {groups.map((g) => (
              <div key={g.key} className="side-group">
                <p className="side-group-title">{t(g.key)}</p>
                {g.items.map((item) =>
                  item.external ? (
                    <a
                      key={item.to}
                      href={item.to}
                      target="_blank"
                      rel="noreferrer"
                      className="side-link"
                    >
                      <item.icon size={18} aria-hidden="true" />
                      <span>{t(item.key)}</span>
                    </a>
                  ) : (
                    <NavLink key={item.to} to={item.to} end={item.end} className="side-link">
                      <item.icon size={18} aria-hidden="true" />
                      <span>{t(item.key)}</span>
                    </NavLink>
                  ),
                )}
              </div>
            ))}
          </nav>
        )}
      </aside>
      <button
        type="button"
        className="side-scrim"
        aria-label={t("nav.close")}
        tabIndex={open ? 0 : -1}
        onClick={() => setOpen(false)}
      />
      <div className="console-main">
        <header className="topbar">
          <button
            type="button"
            className="icon-btn side-toggle"
            aria-expanded={open}
            aria-label={open ? t("nav.close") : t("nav.open")}
            onClick={() => setOpen(!open)}
          >
            {open ? <X size={18} aria-hidden="true" /> : <Menu size={18} aria-hidden="true" />}
          </button>
          <span
            className={health.data?.status === "ok" ? "status-dot is-ok" : "status-dot"}
            title={health.data?.status}
          >
            {health.data
              ? health.data.status === "ok"
                ? t("nav.healthOk")
                : t("nav.healthDegraded")
              : ""}
          </span>
          <div className="tools">
            <button
              type="button"
              className="icon-btn"
              onClick={() => i18n.changeLanguage(i18n.language === "vi" ? "en" : "vi")}
              aria-label={t("tools.languageAria")}
              title={t("tools.languageAria")}
            >
              <Languages size={18} aria-hidden="true" />
              <span>{t("tools.language")}</span>
            </button>
            <button
              type="button"
              className="icon-btn"
              onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
              aria-label={theme === "dark" ? t("tools.lightMode") : t("tools.darkMode")}
              title={theme === "dark" ? t("tools.lightMode") : t("tools.darkMode")}
            >
              {theme === "dark" ? (
                <Sun size={18} aria-hidden="true" />
              ) : (
                <Moon size={18} aria-hidden="true" />
              )}
            </button>
            {signedIn && (
              <button
                type="button"
                className="icon-btn"
                onClick={async () => {
                  await logout();
                  navigate("/login");
                }}
                title={t("tools.logout")}
              >
                <LogOut size={18} aria-hidden="true" />
                <span>
                  {me.username} ({t(`roles.${me.role}`)})
                </span>
              </button>
            )}
          </div>
        </header>
        {health.data?.synthetic && (
          <div className="banner" role="note">
            <TriangleAlert size={18} aria-hidden="true" />
            {t("banner.synthetic")}
          </div>
        )}
        {simulated && (
          <div className="banner banner-sim" role="note">
            <span className="sim-badge">{t("sim.badge")}</span>
            {t("sim.banner")}
          </div>
        )}
        <main id="main" className="main">
          <Outlet />
        </main>
        <footer className="footer">
          <p>{t("footer.disclaimer")}</p>
        </footer>
      </div>
    </div>
  );
}

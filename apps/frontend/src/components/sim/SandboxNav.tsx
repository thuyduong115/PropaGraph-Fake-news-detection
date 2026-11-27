import { useTranslation } from "react-i18next";
import { NavLink } from "react-router-dom";

/** Điều hướng con của khu Sandbox (chỉ admin). */
export default function SandboxNav() {
  const { t } = useTranslation();
  return (
    <nav className="subnav" aria-label={t("sandbox.navLabel")}>
      <NavLink to="/sandbox" end>
        {t("sandbox.navOverview")}
      </NavLink>
      <NavLink to="/sandbox/simulator">{t("sandbox.navSimulator")}</NavLink>
    </nav>
  );
}

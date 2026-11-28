import { useTranslation } from "react-i18next";

/** Nhãn "MÔ PHỎNG" gắn trên mọi tin và trang Sandbox (plan.md, mục An toàn). */
export default function SimBadge() {
  const { t } = useTranslation();
  return <span className="sim-badge">{t("sim.badge")}</span>;
}

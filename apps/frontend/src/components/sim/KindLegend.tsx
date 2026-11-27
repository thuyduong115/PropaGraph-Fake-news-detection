import { useTranslation } from "react-i18next";

import { KINDS, kindText } from "../../lib/sim";

/** Chú giải màu theo loại tài khoản của cây Sandbox. */
export default function KindLegend() {
  const { t } = useTranslation();
  return (
    <div className="legend" aria-label={t("tree.legend")}>
      {KINDS.map((k) => (
        <span key={k} className="legend-item">
          <span className={`swatch swatch-dot k-${k}`} aria-hidden="true" />
          {kindText(k, t)}
        </span>
      ))}
      <span className="legend-item muted">{t("sandbox.legendSource")}</span>
    </div>
  );
}

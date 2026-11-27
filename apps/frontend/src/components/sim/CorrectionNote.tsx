import { ShieldAlert } from "lucide-react";
import { useTranslation } from "react-i18next";

import type { Correction } from "../../api/types";
import { formatHours } from "../../lib/format";

/** Cảnh báo khi kiểm chứng viên mô phỏng đã đăng đính chính cho tin này. */
export default function CorrectionNote({ correction }: { correction: Correction }) {
  const { t, i18n } = useTranslation();
  const who = correction.account?.display_name ?? t("blog.factchecker");
  return (
    <p className="correction" role="note">
      <ShieldAlert size={18} aria-hidden="true" />
      <span>
        {t("blog.correction", { who, after: formatHours(correction.after_h, t, i18n.language) })}
      </span>
    </p>
  );
}

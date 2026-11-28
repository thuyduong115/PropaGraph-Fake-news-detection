import { BadgeCheck } from "lucide-react";
import { useTranslation } from "react-i18next";

import type { Account } from "../../api/types";
import { initials, kindText } from "../../lib/sim";

interface Props {
  account: Account;
  /** Hiện loại tài khoản (chỉ trang admin; blog không cho biết ai là bot). */
  showKind?: boolean;
}

/** Ảnh đại diện chữ cái, tên, dấu xác minh. Mọi tài khoản đều hư cấu. */
export default function Avatar({ account, showKind = false }: Props) {
  const { t } = useTranslation();
  const name = account.display_name ?? account.user_id;
  return (
    <span className="account">
      <span className={showKind ? `avatar k-${account.kind}` : "avatar"} aria-hidden="true">
        {initials(name)}
      </span>
      <span className="account-text">
        <span className="account-name">
          {name}
          {account.verified && (
            <BadgeCheck size={15} className="verified" aria-label={t("blog.verified")} />
          )}
        </span>
        {account.handle && <span className="account-handle">@{account.handle}</span>}
      </span>
      {showKind && (
        <span className={`kind-tag k-${account.kind}`}>{kindText(account.kind, t)}</span>
      )}
    </span>
  );
}

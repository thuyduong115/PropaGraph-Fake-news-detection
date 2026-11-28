"""Nghiệp vụ console quản trị trên database mô phỏng: kiểm duyệt bài, quản lý người dùng,
trạng thái database. Chỉ đọc/ghi database mô phỏng, không chạm `artifacts/`."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.engine import make_url

from app.services import sim_db as db
from app.services.sim import NewsTree, NotFound, SimStore

DECISIONS = {"approve": "approved", "reject": "rejected", "reset": "unreviewed"}


def origin(sim: SimStore, row: dict[str, Any]) -> str:
    """Nguồn của bài: thành viên tự viết, bot, hay tin mô phỏng có sẵn / do simulator sinh."""
    if row["scenario"] == "member":
        return "member"
    if sim.users.get(row["source_account"], {}).get("kind") == "bot":
        return "bot"
    return "sim"


def moderation_items(sim: SimStore, reg: Any) -> list[tuple[NewsTree, float | None]]:
    trees = sim.list_news()
    scores: list[float | None] = [None] * len(trees)
    if sim.can_score:
        scores = [sim.scores(reg, t, [None])[0][0] for t in trees]
    return list(zip(trees, scores, strict=True))


def decide(sim: SimStore, news_id: str, decision: str, note: str | None) -> dict[str, Any]:
    status = DECISIONS[decision]
    assert sim.engine is not None
    with sim.engine.begin() as c:
        n = c.execute(
            update(db.news)
            .where(db.news.c.news_id == news_id)
            .values(
                status=status,
                moderation_note=(note or None) if status != "unreviewed" else None,
                moderated_at=datetime.now(timezone.utc).isoformat(),
            )
        ).rowcount
    if not n:
        raise NotFound(news_id)
    return {"news_id": news_id, "status": status}


def user_rows(sim: SimStore) -> list[dict[str, Any]]:
    assert sim.engine is not None
    with sim.engine.connect() as c:
        accounts = {r.user_id: r for r in c.execute(select(db.accounts))}
        posts = dict(
            c.execute(
                select(db.news.c.source_account, func.count()).group_by(db.news.c.source_account)
            ).all()
        )
        shares = dict(
            c.execute(
                select(db.shares.c.user_id, func.count())
                .where(db.shares.c.parent_user_id.isnot(None))
                .group_by(db.shares.c.user_id)
            ).all()
        )
    out = []
    for uid, u in sim.users.items():
        acc = accounts.get(uid)
        out.append(
            {
                "user_id": uid,
                "handle": u["handle"],
                "display_name": u["display_name"],
                "kind": u["kind"],
                "lang": u["lang"],
                "verified": bool(u["verified"]),
                "banned": bool(u.get("banned")),
                "username": acc.username if acc else None,
                "joined_at": acc.created_at if acc else u["created_at"],
                "n_followers": len(sim.followers.get(uid, [])),
                "n_posts": int(posts.get(uid, 0)),
                "n_reposts": int(shares.get(uid, 0)),
            }
        )
    return out


def set_banned(sim: SimStore, user_id: str, banned: bool) -> None:
    if user_id not in sim.users:
        raise NotFound(user_id)
    assert sim.engine is not None
    with sim.engine.begin() as c:
        c.execute(update(db.users).where(db.users.c.user_id == user_id).values(banned=int(banned)))
    sim.users[user_id]["banned"] = int(banned)


def sim_status(sim: SimStore, url: str) -> dict[str, Any]:
    """Tình trạng database mô phỏng; địa chỉ không kèm mật khẩu."""
    info: dict[str, Any] = {
        "ready": sim.ready,
        "can_score": sim.can_score,
        "model": sim.model_key if sim.can_score else None,
        "database": None,
        "counts": {},
        "problems": sim.problems,
        "notes": sim.notes,
    }
    if url:
        u = make_url(url)
        info["database"] = f"{u.get_backend_name()}://{u.host or ''}:{u.port or ''}/{u.database}"
    if not sim.ready:
        return info
    assert sim.engine is not None
    with sim.engine.connect() as c:
        for name, table in (
            ("users", db.users),
            ("accounts", db.accounts),
            ("follows", db.follows),
            ("news", db.news),
            ("shares", db.shares),
            ("likes", db.likes),
            ("runs", db.sim_runs),
        ):
            info["counts"][name] = c.execute(select(func.count()).select_from(table)).scalar_one()
        info["counts"]["bots"] = sum(1 for u in sim.users.values() if u["kind"] == "bot")
        info["counts"]["banned"] = sum(1 for u in sim.users.values() if u.get("banned"))
        info["counts"]["rejected"] = c.execute(
            select(func.count()).select_from(db.news).where(db.news.c.status == "rejected")
        ).scalar_one()
    return info

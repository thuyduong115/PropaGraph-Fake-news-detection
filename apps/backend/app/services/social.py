"""Cổng mạng xã hội mô phỏng (/api/social): thành viên đăng ký, đăng bài, thích, chia sẻ lại,
theo dõi. Mọi thứ nằm trong database mô phỏng (Postgres), là dữ liệu HƯ CẤU của demo.

- Thành viên = một dòng `accounts` (tên đăng nhập + mật khẩu băm scrypt) gắn với một dòng
  `users` kind "member". Lượt chia sẻ lại của thành viên là một node mới trong cây lan truyền
  (cha = người họ theo dõi đã chia sẻ sớm nhất, nếu không có thì là người đăng).
- Bài thành viên tự viết là tin `label = "unlabeled"`: không có nhãn thật/giả, model vẫn chấm
  điểm theo cây và hồ sơ như mọi tin khác (quyết định 28/11, docs/open_questions.md #14).
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import delete, func, insert, select

from app.services import sim_db as db
from app.services.sim import NewsTree, NotFound, SimStore

MEMBER_KIND = "member"
UNLABELED = "unlabeled"
MEMBER_SCENARIO = "member"
MAX_POST = 280
REJECTED = "rejected"
RISK_FLAG = 0.7
FLAG_MIN_NODES = 5
"""Cảnh báo công khai trên cổng: chỉ khi cây đã lan (ít nhất FLAG_MIN_NODES node) và điểm model
trên cây đã hiện trên RISK_FLAG. Ngưỡng hiển thị do nhóm chọn để giảm cảnh báo thừa (bài một node
vẫn có thể bị chấm cao), khác ngưỡng phân lớp 0,5 của notebook; xem docs/open_questions.md #15.
Cổng chỉ nhận cờ, không nhận con số điểm."""


class Banned(PermissionError):
    pass


_SCRYPT = {"n": 2**14, "r": 8, "p": 1, "dklen": 32}


class Conflict(ValueError):
    pass


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, **_SCRYPT)
    return f"scrypt${salt.hex()}${digest.hex()}"


def check_password(password: str, stored: str) -> bool:
    try:
        _, salt, digest = stored.split("$")
    except ValueError:
        return False
    got = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), **_SCRYPT)
    return hmac.compare_digest(got.hex(), digest)


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ------------------------------------------------------------------ tài khoản
def register(sim: SimStore, username: str, password: str, display_name: str, lang: str) -> str:
    """Tạo thành viên mới; trả user_id. Tên đăng nhập trùng (kể cả handle có sẵn) → Conflict."""
    handle = username.lower()
    taken = {(u.get("handle") or "").lower() for u in sim.users.values()}
    assert sim.engine is not None
    with sim.engine.connect() as c:
        exists = c.execute(select(db.accounts.c.username).where(db.accounts.c.username == handle))
        if exists.first() is not None or handle in taken:
            raise Conflict(handle)
    (uid,) = sim.next_user_ids(1)
    now = _now().isoformat()
    with sim.engine.begin() as c:
        c.execute(
            insert(db.users),
            {
                "user_id": uid,
                "kind": MEMBER_KIND,
                "handle": handle,
                "display_name": display_name.strip() or handle,
                "lang": lang,
                "verified": 0,
                "geo_enabled": 0,
                "followers": 0,
                "friends": 0,
                "statuses": 0,
                "favourites": 0,
                "lists": 0,
                "account_age_months": 0,
                "name_words": len(display_name.split()) or 1,
                "desc_words": 0,
                "created_at": now,
            },
        )
        c.execute(
            insert(db.accounts),
            {
                "username": handle,
                "user_id": uid,
                "password_hash": hash_password(password),
                "created_at": now,
            },
        )
    sim.refresh_users()
    return uid


def login(sim: SimStore, username: str, password: str) -> str | None:
    assert sim.engine is not None
    with sim.engine.connect() as c:
        row = c.execute(
            select(db.accounts).where(db.accounts.c.username == username.lower())
        ).first()
    if row is None:
        hash_password(password)  # tốn thời gian như khi có tài khoản
        return None
    if not check_password(password, row.password_hash):
        return None
    if sim.users.get(row.user_id, {}).get("banned"):
        raise Banned(row.user_id)
    return row.user_id


# ------------------------------------------------------------------ đọc
def following(sim: SimStore, me: str | None) -> set[str]:
    if me is None:
        return set()
    return {b for b, fols in sim.followers.items() if me in fols}


def _likes(sim: SimStore, ids: list[str], me: str | None) -> tuple[dict[str, int], set[str]]:
    if not ids:
        return {}, set()
    assert sim.engine is not None
    with sim.engine.connect() as c:
        counts = dict(
            c.execute(
                select(db.likes.c.news_id, func.count())
                .where(db.likes.c.news_id.in_(ids))
                .group_by(db.likes.c.news_id)
            ).all()
        )
        mine = (
            {
                r[0]
                for r in c.execute(
                    select(db.likes.c.news_id).where(
                        db.likes.c.user_id == me, db.likes.c.news_id.in_(ids)
                    )
                )
            }
            if me
            else set()
        )
    return counts, mine


def post_view(
    sim: SimStore,
    t: NewsTree,
    me: str | None,
    likes: dict[str, int],
    liked: set[str],
    follows: set[str],
) -> dict[str, Any]:
    r = t.row
    vis = t.visible
    sharers = [n.user_id for n in vis[1:]]
    via = next((u for u in sharers if u in follows), None)
    fc = sim.correction_account()
    flagged = False
    if sim.can_score and sim.reg is not None:
        ((prob, _),) = sim.scores(sim.reg, t, [None])
        flagged = prob > RISK_FLAG and len(t.visible) >= FLAG_MIN_NODES
    return {
        "news_id": r["news_id"],
        "lang": r["lang"],
        "title": r["title"],
        "body": r["body"],
        "created_at": r["created_at"],
        "author": r["source_account"],
        "member_post": r["scenario"] == MEMBER_SCENARIO,
        "n_reposts": len(sharers),
        "n_likes": likes.get(r["news_id"], 0),
        "liked": r["news_id"] in liked,
        "reposted": me is not None and me in sharers,
        "reposted_by": via,
        "running": t.running,
        "correction_after_h": r["correction_after_h"] if t.correction_visible else None,
        "correction_by": fc["user_id"] if (fc and t.correction_visible) else None,
        "flagged": flagged,
    }


def visible_on_social(sim: SimStore, t: NewsTree) -> bool:
    """Tin bị console từ chối, hoặc của tài khoản bị khoá, không hiện trên mạng xã hội."""
    author = sim.users.get(t.row["source_account"], {})
    return t.row.get("status") != REJECTED and not author.get("banned")


def feed(
    sim: SimStore, me: str | None, tab: str, lang: str | None, author: str | None = None
) -> list[dict[str, Any]]:
    trees = [t for t in sim.list_news(lang=lang) if visible_on_social(sim, t)]
    follows = following(sim, me)
    if author:
        trees = [
            t
            for t in trees
            if t.row["source_account"] == author or any(n.user_id == author for n in t.visible[1:])
        ]
    elif tab == "following":
        mine = follows | ({me} if me else set())
        trees = [
            t
            for t in trees
            if t.row["source_account"] in mine or any(n.user_id in mine for n in t.visible[1:])
        ]
    ids = [t.row["news_id"] for t in trees]
    likes, liked = _likes(sim, ids, me)
    return [post_view(sim, t, me, likes, liked, follows) for t in trees]


def one(sim: SimStore, news_id: str, me: str | None) -> tuple[NewsTree, dict[str, Any]]:
    t = sim.get(news_id)
    if not visible_on_social(sim, t):
        raise NotFound(news_id)
    likes, liked = _likes(sim, [news_id], me)
    return t, post_view(sim, t, me, likes, liked, following(sim, me))


# ------------------------------------------------------------------ ghi
def create_post(sim: SimStore, me: str, text: str, lang: str) -> str:
    text = text.strip()
    assert sim.engine is not None
    with sim.engine.connect() as c:
        n = c.execute(
            select(func.count()).select_from(db.news).where(db.news.c.scenario == MEMBER_SCENARIO)
        ).scalar_one()
    nid = f"m{n + 1:05d}"
    now = _now().isoformat()
    with sim.engine.begin() as c:
        c.execute(
            insert(db.news),
            {
                "news_id": nid,
                "pair_id": MEMBER_SCENARIO,
                "topic": None,
                "label": UNLABELED,
                "lang": lang,
                "title": text,
                "body": None,
                "scenario": MEMBER_SCENARIO,
                "difficulty": None,
                "source_account": me,
                "created_at": now,
                "simulated": 1,
                "correction_after_h": None,
                "run_id": None,
            },
        )
        c.execute(
            insert(db.shares),
            {
                "share_id": f"{nid}_s000",
                "news_id": nid,
                "user_id": me,
                "parent_user_id": None,
                "depth": 0,
                "t_seconds": 0.0,
                "timestamp": now,
                "kind": "post",
            },
        )
    return nid


def toggle_like(sim: SimStore, me: str, news_id: str) -> bool:
    one(sim, news_id, me)  # 404 nếu không có hoặc đã bị gỡ
    assert sim.engine is not None
    with sim.engine.begin() as c:
        gone = c.execute(
            delete(db.likes).where(db.likes.c.user_id == me, db.likes.c.news_id == news_id)
        ).rowcount
        if gone:
            return False
        c.execute(
            insert(db.likes),
            {"user_id": me, "news_id": news_id, "created_at": _now().isoformat()},
        )
    return True


def toggle_repost(sim: SimStore, me: str, news_id: str) -> bool:
    """Chia sẻ lại: thêm node vào cây. Bỏ chia sẻ chỉ khi chưa ai chia sẻ tiếp từ mình."""
    t, _ = one(sim, news_id, me)
    vis = t.visible
    if vis and vis[0].user_id == me:
        raise Conflict("own")
    assert sim.engine is not None
    mine = next((n for n in vis[1:] if n.user_id == me), None)
    if mine is not None:
        with sim.engine.begin() as c:
            child = c.execute(
                select(db.shares.c.share_id).where(
                    db.shares.c.news_id == news_id, db.shares.c.parent_user_id == me
                )
            ).first()
            if child is not None:
                raise Conflict("children")
            c.execute(
                delete(db.shares).where(db.shares.c.news_id == news_id, db.shares.c.user_id == me)
            )
        sim.clear_scores(news_id)
        return False
    follows = following(sim, me)
    parent = next((n for n in vis[1:] if n.user_id in follows), vis[0])
    if t.elapsed_h is not None:
        t_sec = t.elapsed_h * 3600
    else:
        created = datetime.fromisoformat(t.row["created_at"]) if t.row["created_at"] else _now()
        t_sec = max((_now() - created).total_seconds(), vis[-1].t_h * 3600 if vis else 0.0)
    with sim.engine.begin() as c:
        c.execute(
            insert(db.shares),
            {
                "share_id": f"{news_id}_u{me}_{int(time.time())}",
                "news_id": news_id,
                "user_id": me,
                "parent_user_id": parent.user_id,
                "depth": parent.depth + 1,
                "t_seconds": round(t_sec, 1),
                "timestamp": _now().isoformat(),
                "kind": "repost",
            },
        )
    sim.clear_scores(news_id)
    return True


def toggle_follow(sim: SimStore, me: str, target: str) -> bool:
    if target == me or target not in sim.users:
        raise NotFound(target)
    assert sim.engine is not None
    with sim.engine.begin() as c:
        gone = c.execute(
            delete(db.follows).where(
                db.follows.c.follower_id == me, db.follows.c.followee_id == target
            )
        ).rowcount
        if not gone:
            c.execute(insert(db.follows), {"follower_id": me, "followee_id": target})
    fols = sim.followers.setdefault(target, [])
    if gone:
        fols[:] = [u for u in fols if u != me]
    else:
        fols.append(me)
    return not gone


def suggestions(sim: SimStore, me: str | None, k: int = 5) -> list[str]:
    """Người nên theo dõi: nhiều người theo dõi nhất, trừ bot, chính mình và người đã theo."""
    follows = following(sim, me)
    pool = [
        u
        for u, r in sim.users.items()
        if r["kind"] in ("influencer", "outlet", "factchecker") and u != me and u not in follows
    ]
    pool.sort(key=lambda u: -len(sim.followers.get(u, [])))
    return pool[:k]

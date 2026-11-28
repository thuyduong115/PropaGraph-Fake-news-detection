"""Database của chế độ Sandbox (mạng xã hội mô phỏng Hải Lam).

Chạy trên Postgres (docker compose service `db`); test dùng SQLite tạm, nên chỉ dùng
SQLAlchemy Core với kiểu dữ liệu chung. Bốn bảng `users`, `follows`, `news`, `shares` có đúng
cột như `artifacts/sim/*.csv` (sinh bởi `tools/sim/gen_propagraph_sim.py`), thêm:

- `news.run_id`: NULL với 60 tin nạp sẵn; mã lượt chạy với tin do `POST /api/sim/run` sinh.
- `sim_runs`: đồng hồ phát lại của mỗi lượt chạy (giây thật cho một giờ mô phỏng).

Dữ liệu ở đây là HƯ CẤU, không dùng cho số liệu của đồ án (DATA_BOUNDARY.md mục 1).
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from sqlalchemy import (
    Column,
    Engine,
    Float,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    delete,
    func,
    insert,
    select,
)

meta = MetaData()

PROFILE_COLS = (
    "verified",
    "geo_enabled",
    "followers",
    "friends",
    "statuses",
    "favourites",
    "lists",
    "account_age_months",
    "name_words",
    "desc_words",
)
"""10 cột hồ sơ thô theo đúng thứ tự đặc trưng `profile` của UPFD (artifacts/sim/README.md)."""

users = Table(
    "users",
    meta,
    Column("user_id", String(16), primary_key=True),
    Column("kind", String(16), nullable=False),
    Column("handle", String(64)),
    Column("display_name", String(128)),
    Column("lang", String(8)),
    *(Column(c, Integer, nullable=False) for c in PROFILE_COLS),
    Column("created_at", String(40)),
    # Khoá bởi console (Quản lý người dùng): không đăng nhập cổng, bài bị ẩn khỏi mạng xã hội
    Column("banned", Integer, nullable=False, default=0, server_default="0"),
)

follows = Table(
    "follows",
    meta,
    Column("follower_id", String(16), ForeignKey("users.user_id"), primary_key=True),
    Column("followee_id", String(16), ForeignKey("users.user_id"), primary_key=True),
)

news = Table(
    "news",
    meta,
    Column("news_id", String(16), primary_key=True),
    Column("pair_id", String(16), nullable=False),
    Column("topic", String(32)),
    Column("label", String(16), nullable=False),  # fake | real | unlabeled (bài thành viên)
    Column("lang", String(4), nullable=False),
    Column("title", Text, nullable=False),
    Column("body", Text),
    Column("scenario", String(32)),
    Column("difficulty", String(8)),
    Column("source_account", String(16), ForeignKey("users.user_id")),
    Column("created_at", String(40)),
    Column("simulated", Integer, nullable=False, default=1),
    Column("correction_after_h", Float),
    Column("run_id", String(16)),
    # Kiểm duyệt ở console: unreviewed | approved | rejected (rejected bị ẩn khỏi mạng xã hội)
    Column("status", String(16), nullable=False, default="unreviewed", server_default="unreviewed"),
    Column("moderation_note", Text),
    Column("moderated_at", String(40)),
)

shares = Table(
    "shares",
    meta,
    Column("share_id", String(32), primary_key=True),
    Column("news_id", String(16), ForeignKey("news.news_id"), nullable=False),
    Column("user_id", String(16), ForeignKey("users.user_id"), nullable=False),
    Column("parent_user_id", String(16)),
    Column("depth", Integer, nullable=False),
    Column("t_seconds", Float, nullable=False),
    Column("timestamp", String(40)),
    Column("kind", String(8)),
    Index("ix_shares_news", "news_id", "t_seconds"),
)

sim_runs = Table(
    "sim_runs",
    meta,
    Column("run_id", String(16), primary_key=True),
    Column("scenario", String(32), nullable=False),
    Column("pair_id", String(16), nullable=False),
    Column("seed", Integer, nullable=False),
    Column("n_bots", Integer, nullable=False),
    Column("started_at", Float, nullable=False),  # epoch giây (đồng hồ thật)
    Column("sec_per_sim_hour", Float, nullable=False),
)


accounts = Table(
    # Thành viên đăng ký ở cổng mạng xã hội mô phỏng (/api/social). Mỗi tài khoản gắn với một
    # dòng `users` (kind = "member") để lượt chia sẻ của họ đi vào cây lan truyền.
    # Mật khẩu chỉ lưu dạng băm scrypt có salt (services/social.py).
    "accounts",
    meta,
    Column("username", String(32), primary_key=True),
    Column("user_id", String(16), ForeignKey("users.user_id"), nullable=False, unique=True),
    Column("password_hash", String(200), nullable=False),
    Column("created_at", String(40), nullable=False),
)

likes = Table(
    "likes",
    meta,
    Column("user_id", String(16), ForeignKey("users.user_id"), primary_key=True),
    Column("news_id", String(16), ForeignKey("news.news_id"), primary_key=True),
    Column("created_at", String(40), nullable=False),
)


def make_engine(url: str) -> Engine:
    connect_args: dict[str, Any] = {}
    if url.startswith("postgresql"):
        connect_args["connect_timeout"] = 10
    return create_engine(url, pool_pre_ping=True, connect_args=connect_args)


# Thay đổi cột sau khi bảng đã có trên Postgres (create_all không sửa bảng cũ). Mỗi câu phải
# chạy lại được nhiều lần.
PG_MIGRATIONS = (
    "ALTER TABLE news ALTER COLUMN label TYPE VARCHAR(16)",
    "ALTER TABLE news ADD COLUMN IF NOT EXISTS status VARCHAR(16) NOT NULL DEFAULT 'unreviewed'",
    "ALTER TABLE news ADD COLUMN IF NOT EXISTS moderation_note TEXT",
    "ALTER TABLE news ADD COLUMN IF NOT EXISTS moderated_at VARCHAR(40)",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS banned INTEGER NOT NULL DEFAULT 0",
)


def ensure_schema(engine: Engine) -> None:
    meta.create_all(engine)
    if engine.dialect.name == "postgresql":
        with engine.begin() as c:
            for sql in PG_MIGRATIONS:
                c.exec_driver_sql(sql)


def is_empty(engine: Engine) -> bool:
    with engine.connect() as c:
        return c.execute(select(func.count()).select_from(users)).scalar_one() == 0


def _none(v: str) -> str | None:
    return v if v != "" else None


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


SIM_FILES = ("users.csv", "follows.csv", "news.csv", "shares.csv")


def seed_from_csv(engine: Engine, sim_dir: Path) -> dict[str, int]:
    """Xóa sạch rồi nạp lại 4 bảng từ `artifacts/sim/*.csv` (chỉ đọc artifacts). Trả số dòng."""
    missing = [f for f in SIM_FILES if not (sim_dir / f).is_file()]
    if missing:
        raise FileNotFoundError(f"Thiếu {', '.join('sim/' + f for f in missing)}")
    rows_u = [
        {
            **{k: _none(r[k]) for k in ("user_id", "kind", "handle", "display_name", "lang")},
            **{c: int(r[c]) for c in PROFILE_COLS},
            "created_at": _none(r["created_at"]),
        }
        for r in _read(sim_dir / "users.csv")
    ]
    rows_f = _read(sim_dir / "follows.csv")
    rows_n = []
    for r in _read(sim_dir / "news.csv"):
        corr = _none(r["correction_after_h"])
        rows_n.append(
            {
                **{k: r[k] for k in ("news_id", "pair_id", "label", "lang", "title")},
                **{
                    k: _none(r[k])
                    for k in (
                        "topic",
                        "body",
                        "scenario",
                        "difficulty",
                        "source_account",
                        "created_at",
                    )
                },
                "simulated": int(r["simulated"] or 1),
                "correction_after_h": float(corr) if corr is not None else None,
                "run_id": None,
            }
        )
    rows_s = [
        {
            "share_id": r["share_id"],
            "news_id": r["news_id"],
            "user_id": r["user_id"],
            "parent_user_id": _none(r["parent_user_id"]),
            "depth": int(r["depth"]),
            "t_seconds": float(r["t_seconds"]),
            "timestamp": _none(r["timestamp"]),
            "kind": _none(r["kind"]),
        }
        for r in _read(sim_dir / "shares.csv")
    ]
    with engine.begin() as c:
        for t in (likes, accounts, sim_runs, shares, news, follows, users):
            c.execute(delete(t))
        c.execute(insert(users), rows_u)
        c.execute(insert(follows), rows_f)
        c.execute(insert(news), rows_n)
        c.execute(insert(shares), rows_s)
    return {
        "users": len(rows_u),
        "follows": len(rows_f),
        "news": len(rows_n),
        "shares": len(rows_s),
    }

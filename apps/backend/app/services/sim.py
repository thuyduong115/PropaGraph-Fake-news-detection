"""Chế độ Sandbox: đọc/ghi database mô phỏng, dựng cây, chấm điểm bằng model profile.

Luồng (plan.md, "Dữ liệu giả lập và cách nối với mô hình"):

1. Dựng đồ thị: mỗi tin là một cây, node 0 là tài khoản nguồn, cạnh `parent_user_id → user_id`,
   `rt` = giờ kể từ lúc đăng. Đưa vào model qua `graph_ops.prepare` (cắt thời gian rồi vô
   hướng), đúng như Replay và notebook §10.
2. Ánh xạ phân vị: hồ sơ thô của user mô phỏng không cùng thang với `profile` đã chuẩn hóa của
   UPFD. Mỗi chiều: hạng phần trăm của user trong bộ mô phỏng → giá trị cùng hạng trong phân bố
   user UPFD (`x[1:, :10]` của `graphs/<dataset>_profile_demo.pt`). Khác đoạn mã trong plan ở
   cách xử lý giá trị bằng nhau: dùng **hạng trung bình** thay cho `argsort().argsort()`, để
   các user cùng giá trị (vd. `verified = 0`) nhận cùng một giá trị UPFD.
3. Chỉ dùng model `profile`: bộ mô phỏng không có embedding bert của lịch sử tweet.

Điểm số ở đây chỉ minh họa luồng hoạt động, không phải kết quả đánh giá (DATA_BOUNDARY.md).
"""

from __future__ import annotations

import logging
import random
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

from sqlalchemy import Engine, delete, func, insert, select
from sqlalchemy.exc import SQLAlchemyError

from app.services import sim_db as db
from app.services import sim_engine

if TYPE_CHECKING:
    from app.core.registry import Registry

log = logging.getLogger(__name__)

TIMELINE_H: tuple[float | None, ...] = (0.5, 1, 2, 3, 6, 12, 24, None)
"""Mốc của thanh trượt Sandbox (plan: Δ giờ 0,5 → 24, thêm `null` = toàn bộ cây)."""

CORRECTION_KIND = "factchecker"
HUMAN_KINDS = ("ordinary", "influencer", "outlet", "member")


class SimUnavailable(RuntimeError):
    pass


class NotFound(LookupError):
    pass


@dataclass
class Node:
    i: int
    user_id: str
    parent: int | None
    depth: int
    t_h: float


@dataclass
class NewsTree:
    row: dict[str, Any]
    nodes: list[Node]  # mọi lượt chia sẻ đã sinh, sắp theo thời gian, node 0 là gốc
    elapsed_h: float | None  # đồng hồ mô phỏng; None = đã phát hết (tin nạp sẵn)

    @property
    def visible(self) -> list[Node]:
        if self.elapsed_h is None:
            return self.nodes
        return [n for n in self.nodes if n.t_h <= self.elapsed_h]

    @property
    def running(self) -> bool:
        return self.elapsed_h is not None and any(n.t_h > self.elapsed_h for n in self.nodes)

    @property
    def correction_visible(self) -> bool:
        c = self.row.get("correction_after_h")
        return c is not None and (self.elapsed_h is None or self.elapsed_h >= c)


def _midrank_quantiles(col: Any) -> Any:
    """Hạng phần trăm (0, 1) với hạng trung bình cho giá trị bằng nhau."""
    import numpy as np

    order = np.argsort(col, kind="stable")
    ranks = np.empty(len(col), dtype=np.float64)
    ranks[order] = np.arange(len(col))
    _, inv = np.unique(col, return_inverse=True)
    mean_rank = np.bincount(inv, weights=ranks) / np.bincount(inv)
    return (mean_rank[inv] + 0.5) / len(col)


def quantile_map(raw: Any, ref: Any) -> Any:
    """raw: (n_user, 10) hồ sơ thô; ref: (m, 10) profile UPFD. Trả (n_user, 10) float32."""
    import numpy as np

    out = np.empty(raw.shape, dtype=np.float32)
    for j in range(raw.shape[1]):
        out[:, j] = np.quantile(ref[:, j], _midrank_quantiles(raw[:, j]))
    return out


@dataclass
class SimStore:
    engine: Engine | None = None
    model_key: str = ""
    problems: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    users: dict[str, dict[str, Any]] = field(default_factory=dict)
    user_index: dict[str, int] = field(default_factory=dict)
    followers: dict[str, list[str]] = field(default_factory=dict)
    features: Any = None  # torch.Tensor (n_user, 10) sau ánh xạ phân vị
    reg: Any = None  # Registry: cần để ánh xạ lại đặc trưng khi có tài khoản mới
    _score_cache: dict[tuple[str, int, float | None], tuple[float, int]] = field(
        default_factory=dict
    )

    # ------------------------------------------------------------------ nạp
    @classmethod
    def open(
        cls,
        url: str,
        sim_dir: Path,
        reg: Registry,
        model_key: str,
        autoseed: bool = True,
    ) -> SimStore:
        store = cls(model_key=model_key, reg=reg)
        if not url:
            store.notes.append("Sandbox tắt (DATABASE_URL trống).")
            return store
        try:
            engine = db.make_engine(url)
            db.ensure_schema(engine)
            if db.is_empty(engine):
                if not autoseed:
                    store.problems.append("Database mô phỏng trống (SIM_AUTOSEED=0).")
                    return store
                counts = db.seed_from_csv(engine, sim_dir)
                log.info("Đã nạp dữ liệu mô phỏng: %s", counts)
            store.engine = engine
            store._load_users()
        except (SQLAlchemyError, OSError) as exc:
            store.engine = None
            store.problems.append(f"Không mở được database mô phỏng: {_short(exc)}")
            return store
        store._map_features(reg)
        return store

    def _load_users(self) -> None:
        assert self.engine is not None
        with self.engine.connect() as c:
            rows = [dict(r._mapping) for r in c.execute(select(db.users).order_by("user_id"))]
            edges = c.execute(select(db.follows.c.follower_id, db.follows.c.followee_id)).all()
        self.users = {r["user_id"]: r for r in rows}
        self.user_index = {r["user_id"]: i for i, r in enumerate(rows)}
        self.followers = {}
        for a, b in sorted(edges):
            self.followers.setdefault(b, []).append(a)

    def refresh_users(self) -> None:
        """Nạp lại users/follows sau khi thêm tài khoản (thành viên, bot) rồi ánh xạ lại."""
        self._load_users()
        self._score_cache.clear()
        if self.reg is not None:
            self._map_features(self.reg, quiet=True)

    def clear_scores(self, news_id: str) -> None:
        """Bỏ điểm đã tính của một tin khi cây của nó đổi (thành viên chia sẻ / bỏ chia sẻ)."""
        for k in [k for k in self._score_cache if k[0] == news_id]:
            del self._score_cache[k]

    def next_user_ids(self, n: int) -> list[str]:
        nums = [int(u[1:]) for u in self.users if u[1:].isdigit()]
        start = max(nums, default=-1) + 1
        return [f"u{i:04d}" for i in range(start, start + n)]

    def spawn_bots(self, n: int, rng: random.Random) -> list[str]:
        """Tạo `n` tài khoản bot mới (hồ sơ kiểu bot của bộ sinh), cho chúng theo dõi nhau và
        theo dõi đại trà 40 người; mỗi bot có 6 người thường theo dõi. Trả user_id theo thứ tự
        tạo."""
        ids = self.next_user_ids(n)
        handles = {u["handle"] for u in self.users.values()}
        humans = sorted(u for u, r in self.users.items() if r["kind"] in HUMAN_KINDS)
        now = datetime.now(timezone.utc).isoformat()
        rows, edges = [], set()
        for uid in ids:
            while True:
                base = rng.choice(["tin_nhanh", "news_now", "hot_hai_lam", "tin_soc"])
                handle = f"{base}_{rng.randint(1000, 9999)}"
                if handle not in handles:
                    handles.add(handle)
                    break
            rows.append(
                {
                    "user_id": uid,
                    "kind": "bot",
                    "handle": handle,
                    "display_name": handle,
                    "lang": rng.choice(["vi", "vi", "both", "en"]),
                    "verified": 0,
                    "geo_enabled": 0,
                    "followers": rng.randint(0, 20),
                    "friends": rng.randint(400, 2000),
                    "statuses": rng.randint(0, 50),
                    "favourites": rng.randint(0, 10),
                    "lists": 0,
                    "account_age_months": 0,
                    "name_words": 1,
                    "desc_words": rng.randint(0, 2),
                    "created_at": now,
                }
            )
        for a in ids:
            for b in ids:
                if a != b:
                    edges.add((a, b))
            for v in rng.sample(humans, min(40, len(humans))):
                edges.add((a, v))
            # vài người thường theo dõi nhầm bot (như bộ sinh gốc), nên tin có thể lan ra ngoài
            for v in rng.sample(humans, min(6, len(humans))):
                edges.add((v, a))
        assert self.engine is not None
        with self.engine.begin() as c:
            c.execute(insert(db.users), rows)
            c.execute(
                insert(db.follows), [{"follower_id": a, "followee_id": b} for a, b in sorted(edges)]
            )
        self.refresh_users()
        return ids

    def _map_features(self, reg: Registry, quiet: bool = False) -> None:
        lm = reg.models.get(self.model_key)
        if lm is None:
            if quiet:
                return
            self.notes.append(
                f"Chưa nạp model {self.model_key}: Sandbox chỉ xem cây, chưa chấm điểm."
            )
            return
        import numpy as np
        import torch

        ref = torch.cat([g.x[1:, :10] for g in lm.graphs.values()]).float().numpy()
        raw = np.array(
            [[self.users[u][c] for c in db.PROFILE_COLS] for u in self.user_index],
            dtype=np.float64,
        )
        self.features = torch.from_numpy(quantile_map(raw, ref))

    @property
    def ready(self) -> bool:
        return self.engine is not None

    @property
    def can_score(self) -> bool:
        return self.ready and self.features is not None

    def _conn(self):  # noqa: ANN202
        if self.engine is None:
            raise SimUnavailable("Database mô phỏng chưa sẵn sàng (xem /api/health).")
        return self.engine.connect()

    # ------------------------------------------------------------------ đọc
    def _elapsed(self, run: dict[str, Any] | None, now: float) -> float | None:
        if run is None:
            return None
        return max(0.0, (now - run["started_at"]) / run["sec_per_sim_hour"])

    def _runs(self, c: Any) -> dict[str, dict[str, Any]]:
        return {r.run_id: dict(r._mapping) for r in c.execute(select(db.sim_runs))}

    def list_news(self, lang: str | None = None, pair_id: str | None = None) -> list[NewsTree]:
        now = time.time()
        with self._conn() as c:
            q = select(db.news)
            if lang:
                q = q.where(db.news.c.lang == lang)
            if pair_id:
                q = q.where(db.news.c.pair_id == pair_id)
            rows = [dict(r._mapping) for r in c.execute(q)]
            runs = self._runs(c)
            ids = [r["news_id"] for r in rows]
            shares = (
                c.execute(
                    select(db.shares)
                    .where(db.shares.c.news_id.in_(ids))
                    .order_by(db.shares.c.news_id, db.shares.c.t_seconds, db.shares.c.share_id)
                ).all()
                if ids
                else []
            )
        by_news: dict[str, list[Any]] = {}
        for s in shares:
            by_news.setdefault(s.news_id, []).append(s)
        out = [
            self._tree(r, by_news.get(r["news_id"], []), self._elapsed(runs.get(r["run_id"]), now))
            for r in rows
        ]
        out.sort(key=lambda t: t.row["created_at"] or "", reverse=True)
        return out

    def get(self, news_id: str) -> NewsTree:
        now = time.time()
        with self._conn() as c:
            row = c.execute(select(db.news).where(db.news.c.news_id == news_id)).first()
            if row is None:
                raise NotFound(news_id)
            row_d = dict(row._mapping)
            shares = c.execute(
                select(db.shares)
                .where(db.shares.c.news_id == news_id)
                .order_by(db.shares.c.t_seconds, db.shares.c.share_id)
            ).all()
            runs = self._runs(c)
        return self._tree(row_d, shares, self._elapsed(runs.get(row_d["run_id"]), now))

    @staticmethod
    def _tree(row: dict[str, Any], shares: list[Any], elapsed_h: float | None) -> NewsTree:
        # Gốc là lượt `post` (parent NULL); các lượt khác theo thời gian.
        ordered = sorted(shares, key=lambda s: (s.parent_user_id is not None, s.t_seconds))
        idx: dict[str, int] = {}
        nodes: list[Node] = []
        for s in ordered:
            parent = idx.get(s.parent_user_id) if s.parent_user_id else None
            if s.parent_user_id and parent is None:
                parent = 0  # cha chưa có trong cây (không xảy ra với dữ liệu sinh): nối vào gốc
            idx[s.user_id] = len(nodes)
            nodes.append(Node(len(nodes), s.user_id, parent, int(s.depth), s.t_seconds / 3600))
        return NewsTree(row=row, nodes=nodes, elapsed_h=elapsed_h)

    def correction_account(self) -> dict[str, Any] | None:
        return next((u for u in self.users.values() if u["kind"] == CORRECTION_KIND), None)

    # ------------------------------------------------------------- chấm điểm
    def _data(self, tree: NewsTree) -> Any:
        import torch
        from torch_geometric.data import Data

        nodes = tree.visible
        x = self.features[[self.user_index[n.user_id] for n in nodes]]
        pairs = [(n.parent, n.i) for n in nodes if n.parent is not None]
        edge_index = (
            torch.tensor(pairs, dtype=torch.long).t().contiguous()
            if pairs
            else torch.empty(2, 0, dtype=torch.long)
        )
        rt = torch.tensor([n.t_h for n in nodes], dtype=torch.float32)
        return Data(x=x, edge_index=edge_index, rt=rt, num_nodes=len(nodes))

    def scores(
        self, reg: Registry, tree: NewsTree, cutoffs: list[float | None]
    ) -> list[tuple[float, int]]:
        """(xác suất `fake`, số node model thấy) cho từng mốc; một lần forward."""
        if not self.can_score:
            raise SimUnavailable(f"Chưa nạp model {self.model_key} để chấm điểm Sandbox.")
        import torch
        from torch_geometric.data import Batch

        from app.services.graph_ops import prepare
        from app.services.inference import FAKE, _class_index

        n_vis = len(tree.visible)
        nid = tree.row["news_id"]
        todo = [c for c in cutoffs if (nid, n_vis, c) not in self._score_cache]
        if todo:
            lm = reg.models[self.model_key]
            g = self._data(tree)
            graphs = [prepare(g, c) for c in todo]
            for gi in graphs:
                gi.num_nodes = gi.num_nodes
            fake = _class_index(reg, FAKE)
            device = next(lm.module.parameters()).device
            with torch.no_grad():
                p = lm.module(Batch.from_data_list(graphs).to(device)).softmax(1)[:, fake].cpu()
            for c, pi, gi in zip(todo, p, graphs, strict=True):
                self._score_cache[(nid, n_vis, c)] = (float(pi), int(gi.num_nodes))
        return [self._score_cache[(nid, n_vis, c)] for c in cutoffs]

    # ------------------------------------------------------------------ ghi
    def run(
        self,
        scenario: str,
        seed: int | None,
        n_bots: int | None,
        sec_per_sim_hour: float,
        pair_id: str | None,
        source: str | None = None,
        amplifiers: list[str] | None = None,
    ) -> list[str]:
        """Sinh một câu chuyện mới (bản vi + en) theo kịch bản; trả `news_id` của hai bản.

        Lượt chia sẻ được ghi hết ngay, nhưng chỉ hiện dần theo đồng hồ mô phỏng
        (`sec_per_sim_hour` giây thật cho một giờ mô phỏng)."""
        label, difficulty = sim_engine.SCENARIOS[scenario]
        seed = seed if seed is not None else random.SystemRandom().randrange(1_000_000)
        rng = random.Random(seed)
        with self._conn() as c:
            templates = [
                dict(r._mapping)
                for r in c.execute(
                    select(db.news).where(db.news.c.run_id.is_(None), db.news.c.label == label)
                )
            ]
            n_runs = c.execute(select(func.count()).select_from(db.sim_runs)).scalar_one()
        topics = sorted({t["pair_id"] for t in templates})
        if not topics:
            raise SimUnavailable("Database mô phỏng không có tin mẫu để sinh tin mới.")
        if pair_id is None:
            pair_id = rng.choice(topics)
        elif pair_id not in topics:
            raise NotFound(pair_id)

        kinds = {u: r["kind"] for u, r in self.users.items()}
        langs = {u: r["lang"] for u, r in self.users.items()}
        human_fol: dict[str, int] = {}
        for b, fols in self.followers.items():
            human_fol[b] = sum(1 for a in fols if kinds[a] != "bot")
        by_kind = {
            k: sorted(u for u, kk in kinds.items() if kk == k)
            for k in ("outlet", "influencer", "ordinary")
        }
        popular = sorted(by_kind["ordinary"], key=lambda u: -human_fol.get(u, 0))[:30]
        top_infl = sorted(by_kind["influencer"], key=lambda u: -human_fol.get(u, 0))[:3]
        if amplifiers is None:
            amplifiers = sorted(
                u for u, k in kinds.items() if k == "bot" and u != sim_engine.CREATOR_BOT
            )
        src = source or sim_engine.pick_source(rng, scenario, by_kind["outlet"], top_infl, popular)
        corr = sim_engine.correction_hours(rng, label)

        run_id = f"r{n_runs + 1:03d}"
        now = datetime.now(timezone.utc)
        news_rows, share_rows = [], []
        for lang in ("vi", "en"):
            tpl = next(t for t in templates if t["pair_id"] == pair_id and t["lang"] == lang)
            nid = f"{run_id}{lang}"
            shares = sim_engine.cascade(
                rng,
                lang=lang,
                root=src,
                scenario=scenario,
                kinds=kinds,
                langs=langs,
                followers=self.followers,
                amplifiers=amplifiers,
                n_bots=n_bots,
            )
            news_rows.append(
                {
                    **{k: tpl[k] for k in ("pair_id", "topic", "label", "lang", "title", "body")},
                    "news_id": nid,
                    "scenario": scenario,
                    "difficulty": difficulty,
                    "source_account": src,
                    "created_at": now.isoformat(),
                    "simulated": 1,
                    "correction_after_h": corr,
                    "run_id": run_id,
                }
            )
            share_rows += [
                {
                    "share_id": f"{nid}_s{i:03d}",
                    "news_id": nid,
                    "user_id": s.user_id,
                    "parent_user_id": s.parent,
                    "depth": s.depth,
                    "t_seconds": round(s.t, 1),
                    "timestamp": None,
                    "kind": "post" if s.parent is None else "repost",
                }
                for i, s in enumerate(shares)
            ]
        assert self.engine is not None
        with self.engine.begin() as c:
            c.execute(
                insert(db.sim_runs),
                {
                    "run_id": run_id,
                    "scenario": scenario,
                    "pair_id": pair_id,
                    "seed": seed,
                    "n_bots": -1 if n_bots is None else n_bots,
                    "started_at": time.time(),
                    "sec_per_sim_hour": sec_per_sim_hour,
                },
            )
            c.execute(insert(db.news), news_rows)
            c.execute(insert(db.shares), share_rows)
        return [r["news_id"] for r in news_rows]

    def reset_runs(self) -> int:
        """Xóa mọi tin do `run` sinh; giữ nguyên 60 tin nạp sẵn. Trả số tin đã xóa."""
        with self._conn() as c:
            ids = [
                r[0]
                for r in c.execute(select(db.news.c.news_id).where(db.news.c.run_id.isnot(None)))
            ]
        assert self.engine is not None
        with self.engine.begin() as c:
            if ids:
                c.execute(delete(db.likes).where(db.likes.c.news_id.in_(ids)))
                c.execute(delete(db.shares).where(db.shares.c.news_id.in_(ids)))
                c.execute(delete(db.news).where(db.news.c.news_id.in_(ids)))
            c.execute(delete(db.sim_runs))
        self._score_cache.clear()
        return len(ids)


def _short(exc: BaseException) -> str:
    msg = str(exc).strip().splitlines()
    return msg[0][:200] if msg else type(exc).__name__

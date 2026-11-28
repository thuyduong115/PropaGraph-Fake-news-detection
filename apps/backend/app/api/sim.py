"""Router chế độ Sandbox: blog đọc tin (user) và theo dõi lan truyền, chấm điểm (admin).

Mọi tin, tài khoản ở đây là HƯ CẤU (artifacts/sim/README.md). `POST /sim/run` và
`POST /sim/reset` chỉ ghi vào database mô phỏng, không ghi `artifacts/`, không nhận văn bản
tin tức từ người dùng: tin mới lấy nội dung từ tin mẫu cùng chủ đề (DATA_BOUNDARY.md mục 4).
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import current_principal, get_registry, get_sim, require_admin
from app.core.registry import Registry
from app.schemas.sim import (
    Account,
    AdminNews,
    CampaignRequest,
    CampaignResponse,
    Cascade,
    CascadeNode,
    Correction,
    FeedItem,
    FeedPage,
    Lang,
    NewsDetail,
    Overview,
    Reshare,
    RunRequest,
    RunResponse,
    Score,
    ScorePoint,
    SimTimeline,
    Topic,
)
from app.services.sim import TIMELINE_H, NewsTree, NotFound, SimStore, SimUnavailable

router = APIRouter(prefix="/sim", tags=["sim"], dependencies=[Depends(current_principal)])
admin = [Depends(require_admin)]

SimDep = Annotated[SimStore, Depends(get_sim)]
RegDep = Annotated[Registry, Depends(get_registry)]
Hours = Annotated[float | None, Query(gt=0, le=10_000, description="Δ giờ; trống = toàn bộ")]

HIGH_RISK = 0.5
"""Ngưỡng "rủi ro cao" = ngưỡng phân lớp `p > .5` của notebook (inference.predict)."""


def _ready(sim: SimStore) -> SimStore:
    if not sim.ready:
        detail = "; ".join(sim.problems) or "Database mô phỏng chưa sẵn sàng."
        raise HTTPException(status_code=503, detail=detail)
    return sim


def _tree(sim: SimStore, news_id: str) -> NewsTree:
    try:
        return _ready(sim).get(news_id)
    except NotFound as exc:
        raise HTTPException(status_code=404, detail=f"Không có tin {news_id}") from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Mất kết nối database mô phỏng") from exc


def _account(sim: SimStore, user_id: str) -> Account:
    u = sim.users.get(user_id) or {"kind": "unknown"}
    return Account(
        user_id=user_id,
        handle=u.get("handle"),
        display_name=u.get("display_name"),
        kind=u["kind"],
        verified=bool(u.get("verified")),
    )


def _feed(sim: SimStore, t: NewsTree) -> dict[str, Any]:
    r = t.row
    fc = sim.correction_account()
    correction = (
        Correction(
            after_h=r["correction_after_h"],
            account=_account(sim, fc["user_id"]) if fc else None,
        )
        if t.correction_visible
        else None
    )
    return {
        "news_id": r["news_id"],
        "pair_id": r["pair_id"],
        "lang": r["lang"],
        "title": r["title"],
        "body": r["body"],
        "created_at": r["created_at"],
        "source": _account(sim, r["source_account"]),
        "n_shares": max(0, len(t.visible) - 1),
        "running": t.running,
        "correction": correction,
        "simulated": bool(r["simulated"]),
    }


def _admin(sim: SimStore, reg: Registry, t: NewsTree) -> AdminNews:
    prob = None
    if sim.can_score:
        ((prob, _),) = sim.scores(reg, t, [None])
    vis = t.visible
    return AdminNews(
        **_feed(sim, t),
        label=t.row["label"],
        scenario=t.row["scenario"],
        difficulty=t.row["difficulty"],
        run_id=t.row["run_id"],
        correction_after_h=t.row["correction_after_h"],
        elapsed_h=t.elapsed_h,
        n_nodes=len(vis),
        depth=max((n.depth for n in vis), default=0),
        prob_fake=prob,
    )


def _list(sim: SimStore, **kw: Any) -> list[NewsTree]:
    try:
        return _ready(sim).list_news(**kw)
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Mất kết nối database mô phỏng") from exc


# ---------------------------------------------------------------- blog (user)
@router.get("/news", response_model=FeedPage)
def feed(
    sim: SimDep,
    lang: Lang | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> FeedPage:
    """Dòng tin mới nhất trước; số lượt chia sẻ theo đồng hồ mô phỏng."""
    items = _list(sim, lang=lang)
    start = (page - 1) * size
    return FeedPage(
        total=len(items), items=[FeedItem(**_feed(sim, t)) for t in items[start : start + size]]
    )


@router.get("/news/{news_id}", response_model=NewsDetail)
def news_detail(sim: SimDep, news_id: str) -> NewsDetail:
    t = _tree(sim, news_id)
    by_i = {n.i: n for n in t.nodes}
    reshares = [
        Reshare(
            account=_account(sim, n.user_id),
            parent_user_id=by_i[n.parent].user_id if n.parent is not None else None,
            t_h=n.t_h,
        )
        for n in t.visible[1:]
    ]
    return NewsDetail(**_feed(sim, t), reshares=reshares)


# ---------------------------------------------------------------- admin
@router.get("/overview", response_model=Overview, dependencies=admin)
def overview(sim: SimDep, reg: RegDep, lang: Lang | None = None) -> Overview:
    """Danh sách tin xếp theo điểm rủi ro trên phần cây đã hiện (toàn bộ với tin nạp sẵn)."""
    items = [_admin(sim, reg, t) for t in _list(sim, lang=lang)]
    items.sort(key=lambda a: (a.prob_fake is None, -(a.prob_fake or 0)))
    return Overview(
        n_news=len(items),
        n_running=sum(a.running for a in items),
        n_high_risk=sum(a.prob_fake is not None and a.prob_fake > HIGH_RISK for a in items),
        threshold=HIGH_RISK,
        model=sim.model_key if sim.can_score else None,
        can_score=sim.can_score,
        items=items,
    )


@router.get("/news/{news_id}/story", response_model=list[AdminNews], dependencies=admin)
def story(sim: SimDep, reg: RegDep, news_id: str) -> list[AdminNews]:
    """Các bản ngôn ngữ của cùng một câu chuyện (cùng chủ đề, nhãn, lượt chạy), vi trước."""
    t = _tree(sim, news_id)
    same = [
        x
        for x in _list(sim, pair_id=t.row["pair_id"])
        if x.row["label"] == t.row["label"] and x.row["run_id"] == t.row["run_id"]
    ]
    same.sort(key=lambda x: x.row["lang"] != "vi")
    return [_admin(sim, reg, x) for x in same]


@router.get("/news/{news_id}/cascade", response_model=Cascade, dependencies=admin)
def cascade(sim: SimDep, news_id: str, hours: Hours = None) -> Cascade:
    """Cây đã hiện; có `hours` thì cắt như `cut_time` (node mất cha nối lại vào gốc)."""
    t = _tree(sim, news_id)
    vis = t.visible
    keep = {n.i for n in vis if hours is None or n.t_h <= hours} | {0}
    new_id = {i: k for k, i in enumerate(sorted(keep))}
    nodes, edges = [], []
    for n in vis:
        if n.i not in keep:
            continue
        parent = None
        if n.parent is not None:
            parent = new_id[n.parent] if n.parent in keep else 0
            edges.append((parent, new_id[n.i]))
        u = sim.users.get(n.user_id, {})
        nodes.append(
            CascadeNode(
                id=new_id[n.i],
                user_id=n.user_id,
                display_name=u.get("display_name"),
                kind=u.get("kind", "unknown"),
                depth=n.depth,
                t_rel_h=round(n.t_h, 4),
                parent=parent,
            )
        )
    return Cascade(
        news_id=news_id,
        title=t.row["title"],
        lang=t.row["lang"],
        label=t.row["label"],
        scenario=t.row["scenario"],
        correction_after_h=t.row["correction_after_h"],
        elapsed_h=t.elapsed_h,
        running=t.running,
        cutoff_h=hours,
        n_nodes_total=len(vis),
        nodes=nodes,
        edges=edges,
    )


@router.get("/news/{news_id}/timeline", response_model=SimTimeline, dependencies=admin)
def timeline(sim: SimDep, reg: RegDep, news_id: str) -> SimTimeline:
    """Số node và xác suất tại mọi mốc của thanh trượt, một lần forward."""
    t = _tree(sim, news_id)
    vis = t.visible
    probs: list[tuple[float | None, int]]
    if sim.can_score:
        probs = list(sim.scores(reg, t, list(TIMELINE_H)))
    else:
        probs = [
            (None, sum(1 for n in vis if c is None or n.t_h <= c or n.i == 0)) for c in TIMELINE_H
        ]
    return SimTimeline(
        news_id=news_id,
        model=sim.model_key if sim.can_score else None,
        model_ready=sim.can_score,
        elapsed_h=t.elapsed_h,
        n_nodes_total=len(vis),
        points=[
            ScorePoint(cutoff_h=c, prob_fake=p, n_nodes_used=n)
            for c, (p, n) in zip(TIMELINE_H, probs, strict=True)
        ],
    )


@router.get("/news/{news_id}/score", response_model=Score, dependencies=admin)
def score(sim: SimDep, reg: RegDep, news_id: str, hours: Hours = None) -> Score:
    """Xác suất `fake` trên cây đã cắt tại Δ giờ (đúng protocol E3), số node đã thấy."""
    t = _tree(sim, news_id)
    try:
        ((prob, n_used),) = sim.scores(reg, t, [hours])
    except SimUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return Score(
        news_id=news_id,
        model=sim.model_key,
        cutoff_h=hours,
        prob_fake=prob,
        n_nodes_used=n_used,
        n_nodes_total=len(t.visible),
    )


@router.get("/topics", response_model=list[Topic], dependencies=admin)
def topics(sim: SimDep) -> list[Topic]:
    seen: dict[str, Topic] = {}
    for t in _list(sim):
        r = t.row
        if r["run_id"] is not None or r["label"] != "real":
            continue
        tp = seen.setdefault(
            r["pair_id"],
            Topic(pair_id=r["pair_id"], topic=r["topic"], title_vi=None, title_en=None),
        )
        setattr(tp, f"title_{r['lang']}", r["title"])
    return sorted(seen.values(), key=lambda x: x.pair_id)


@router.post("/run", response_model=RunResponse, dependencies=admin)
def run(sim: SimDep, body: RunRequest) -> RunResponse:
    """Sinh một câu chuyện mới (vi + en) và phát lại lượt chia sẻ theo đồng hồ mô phỏng."""
    try:
        ids = _ready(sim).run(
            body.scenario, body.seed, body.n_bots, body.sec_per_sim_hour, body.pair_id
        )
    except NotFound as exc:
        raise HTTPException(status_code=404, detail=f"Không có chủ đề {body.pair_id}") from exc
    except SimUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Mất kết nối database mô phỏng") from exc
    return RunResponse(run_id=ids[0][:-2], news_ids=ids)


@router.post("/reset", dependencies=admin)
def reset(sim: SimDep) -> dict[str, int]:
    """Xóa mọi tin do simulator sinh; 60 tin nạp sẵn giữ nguyên."""
    try:
        return {"removed": _ready(sim).reset_runs()}
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Mất kết nối database mô phỏng") from exc


@router.post("/bots/campaign", response_model=CampaignResponse, dependencies=admin)
def bot_campaign(sim: SimDep, body: CampaignRequest) -> CampaignResponse:
    """Trại bot: tạo tài khoản bot mới, bot đầu tiên đăng tin giả (bản vi + en), các bot còn
    lại chia sẻ ồ ạt trong vài phút đầu (kịch bản bot_burst với nguồn và bot khuếch đại mới)."""
    import random as _random

    seed = body.seed if body.seed is not None else _random.SystemRandom().randrange(1_000_000)
    try:
        bots = _ready(sim).spawn_bots(body.n_new_bots, _random.Random(seed))
        ids = sim.run(
            "bot_burst",
            seed,
            len(bots) - 1,
            body.sec_per_sim_hour,
            body.pair_id,
            source=bots[0],
            amplifiers=bots[1:],
        )
    except NotFound as exc:
        raise HTTPException(status_code=404, detail=f"Không có chủ đề {body.pair_id}") from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Mất kết nối database mô phỏng") from exc
    return CampaignResponse(run_id=ids[0][:-2], news_ids=ids, bots=[_account(sim, b) for b in bots])

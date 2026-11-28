"""Console quản trị trên database mô phỏng: kiểm duyệt bài kèm dự đoán, quản lý người dùng,
trạng thái database. Chỉ `admin` (docs/accounts.md)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import get_registry, get_sim, require_admin
from app.core.registry import Registry
from app.services import console
from app.services.sim import NotFound, SimStore

router = APIRouter(prefix="/admin", tags=["console"], dependencies=[Depends(require_admin)])
SimDep = Annotated[SimStore, Depends(get_sim)]
RegDep = Annotated[Registry, Depends(get_registry)]

Status = Literal["unreviewed", "approved", "rejected"]
Origin = Literal["member", "bot", "sim"]
HIGH_RISK = 0.5


class Author(BaseModel):
    user_id: str
    handle: str | None
    display_name: str | None
    kind: str
    banned: bool


class ModItem(BaseModel):
    news_id: str
    title: str
    body: str | None
    lang: str
    created_at: str | None
    author: Author
    origin: Origin
    label: str
    n_reposts: int
    running: bool
    prob_fake: float | None
    status: Status
    moderation_note: str | None
    moderated_at: str | None


class ModPage(BaseModel):
    counts: dict[str, int]
    threshold: float
    model: str | None
    total: int
    items: list[ModItem]


class Decision(BaseModel):
    decision: Literal["approve", "reject", "reset"]
    note: str | None = Field(default=None, max_length=300)


class UserItem(BaseModel):
    user_id: str
    handle: str | None
    display_name: str | None
    kind: str
    lang: str | None
    verified: bool
    banned: bool
    username: str | None
    joined_at: str | None
    n_followers: int
    n_posts: int
    n_reposts: int


class UserPage(BaseModel):
    total: int
    counts: dict[str, int]
    items: list[UserItem]


class BanRequest(BaseModel):
    banned: bool


def _ready(sim: SimStore) -> SimStore:
    if not sim.ready:
        raise HTTPException(status_code=503, detail="Database mô phỏng chưa sẵn sàng.")
    return sim


def _author(sim: SimStore, uid: str) -> Author:
    u = sim.users.get(uid, {})
    return Author(
        user_id=uid,
        handle=u.get("handle"),
        display_name=u.get("display_name"),
        kind=u.get("kind", "unknown"),
        banned=bool(u.get("banned")),
    )


@router.get("/moderation", response_model=ModPage)
def moderation(
    sim: SimDep,
    reg: RegDep,
    status: Status | None = None,
    origin: Origin | None = None,
    risk: Annotated[Literal["high", "low"] | None, Query()] = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
    sort: Literal["risk", "new", "reposts"] = "risk",
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> ModPage:
    """Hàng chờ kiểm duyệt: mọi bài trong mạng mô phỏng kèm điểm của model trên phần cây đã hiện."""
    try:
        pairs = console.moderation_items(_ready(sim), reg)
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Mất kết nối database mô phỏng") from exc
    items: list[ModItem] = []
    for t, p in pairs:
        r = t.row
        items.append(
            ModItem(
                news_id=r["news_id"],
                title=r["title"],
                body=r["body"],
                lang=r["lang"],
                created_at=r["created_at"],
                author=_author(sim, r["source_account"]),
                origin=console.origin(sim, r),
                label=r["label"],
                n_reposts=max(0, len(t.visible) - 1),
                running=t.running,
                prob_fake=p,
                status=r.get("status") or "unreviewed",
                moderation_note=r.get("moderation_note"),
                moderated_at=r.get("moderated_at"),
            )
        )
    counts: dict[str, Any] = {s: 0 for s in ("unreviewed", "approved", "rejected")}
    for it in items:
        counts[it.status] += 1
    counts["high_risk"] = sum(1 for it in items if (it.prob_fake or 0) > HIGH_RISK)
    if status:
        items = [it for it in items if it.status == status]
    if origin:
        items = [it for it in items if it.origin == origin]
    if risk == "high":
        items = [it for it in items if (it.prob_fake or 0) > HIGH_RISK]
    elif risk == "low":
        items = [it for it in items if it.prob_fake is not None and it.prob_fake <= HIGH_RISK]
    if q:
        needle = q.casefold()
        items = [
            it
            for it in items
            if needle in it.title.casefold() or needle in (it.author.handle or "").casefold()
        ]
    if sort == "risk":
        items.sort(key=lambda it: (it.prob_fake is None, -(it.prob_fake or 0)))
    elif sort == "reposts":
        items.sort(key=lambda it: -it.n_reposts)
    else:
        items.sort(key=lambda it: it.created_at or "", reverse=True)
    return ModPage(
        counts=counts,
        threshold=HIGH_RISK,
        model=sim.model_key if sim.can_score else None,
        total=len(items),
        items=items[:limit],
    )


@router.post("/moderation/{news_id}")
def decide(sim: SimDep, news_id: str, body: Decision) -> dict[str, str]:
    """Đồng ý (giữ bài), từ chối (ẩn khỏi mạng xã hội) hoặc đưa về chưa duyệt."""
    try:
        return console.decide(_ready(sim), news_id, body.decision, body.note)
    except NotFound as exc:
        raise HTTPException(status_code=404, detail=f"Không có tin {news_id}") from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Mất kết nối database mô phỏng") from exc


@router.get("/users", response_model=UserPage)
def users(
    sim: SimDep,
    kind: str | None = Query(default=None, max_length=16),
    q: Annotated[str | None, Query(max_length=100)] = None,
    banned: bool | None = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> UserPage:
    """Mọi tài khoản trong mạng mô phỏng: thành viên đăng ký, bot, báo, influencer, người thường."""
    try:
        rows = console.user_rows(_ready(sim))
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Mất kết nối database mô phỏng") from exc
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["kind"]] = counts.get(r["kind"], 0) + 1
    counts["banned"] = sum(1 for r in rows if r["banned"])
    if kind:
        rows = [r for r in rows if r["kind"] == kind]
    if banned is not None:
        rows = [r for r in rows if r["banned"] == banned]
    if q:
        needle = q.casefold()
        rows = [
            r
            for r in rows
            if needle in (r["handle"] or "").casefold()
            or needle in (r["display_name"] or "").casefold()
        ]
    # thành viên mới nhất lên đầu, rồi theo số người theo dõi
    rows.sort(key=lambda r: (r["kind"] != "member", -(r["n_followers"])))
    return UserPage(total=len(rows), counts=counts, items=[UserItem(**r) for r in rows[:limit]])


@router.post("/users/{user_id}/ban")
def ban(sim: SimDep, user_id: str, body: BanRequest) -> dict[str, Any]:
    try:
        console.set_banned(_ready(sim), user_id, body.banned)
    except NotFound as exc:
        raise HTTPException(status_code=404, detail="Không có tài khoản này") from exc
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Mất kết nối database mô phỏng") from exc
    return {"user_id": user_id, "banned": body.banned}


@router.get("/sim-status")
def sim_status(sim: SimDep, request: Request) -> dict[str, Any]:
    """Database mô phỏng: kết nối, model chấm điểm, số dòng mỗi bảng."""
    try:
        return console.sim_status(sim, request.app.state.settings.database_url)
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Mất kết nối database mô phỏng") from exc

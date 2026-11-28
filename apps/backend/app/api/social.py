"""Cổng mạng xã hội mô phỏng: thành viên đăng ký/đăng nhập riêng (cookie `propagraph_member`),
độc lập với đăng nhập console (`admin`/`user`). Dữ liệu HƯ CẤU trong database mô phỏng.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import get_auth, get_sim
from app.core.auth import Authenticator
from app.schemas.social import (
    Lang,
    LoginRequest,
    Me,
    NewPost,
    Post,
    PostDetail,
    Profile,
    RegisterRequest,
    Repost,
    Sidebar,
    Timeline,
    Toggle,
    UserPage,
)
from app.services import social
from app.services.sim import NotFound, SimStore

router = APIRouter(prefix="/social", tags=["social"])

MEMBER_COOKIE = "propagraph_member"
BANNED_MSG = "Tài khoản đã bị quản trị viên khoá"
SimDep = Annotated[SimStore, Depends(get_sim)]
AuthDep = Annotated[Authenticator, Depends(get_auth)]


def _ready(sim: SimStore) -> SimStore:
    if not sim.ready:
        raise HTTPException(status_code=503, detail="Mạng xã hội mô phỏng chưa sẵn sàng.")
    return sim


def optional_member(request: Request, sim: SimDep, auth: AuthDep) -> str | None:
    uid = auth.read_member(request.cookies.get(MEMBER_COOKIE))
    return uid if uid in sim.users else None


def require_member(me: Annotated[str | None, Depends(optional_member)], sim: SimDep) -> str:
    if me is None:
        raise HTTPException(status_code=401, detail="Cần đăng nhập mạng xã hội")
    if sim.users.get(me, {}).get("banned"):
        raise HTTPException(status_code=403, detail=BANNED_MSG)
    return me


OptMe = Annotated[str | None, Depends(optional_member)]
ReqMe = Annotated[str, Depends(require_member)]


def _profile(sim: SimStore, uid: str | None, me: str | None) -> Profile | None:
    if uid is None:
        return None
    u = sim.users.get(uid, {})
    n_following = sum(1 for fols in sim.followers.values() if uid in fols)
    return Profile(
        user_id=uid,
        handle=u.get("handle"),
        display_name=u.get("display_name"),
        verified=bool(u.get("verified")),
        lang=u.get("lang"),
        n_followers=len(sim.followers.get(uid, [])),
        n_following=n_following,
        followed=me is not None and me in sim.followers.get(uid, []),
        is_me=uid == me,
    )


def _post(sim: SimStore, v: dict[str, Any], me: str | None) -> Post:
    return Post(
        **{k: v[k] for k in ("news_id", "lang", "title", "body", "created_at", "member_post")},
        **{k: v[k] for k in ("n_reposts", "n_likes", "liked", "reposted", "running")},
        author=_profile(sim, v["author"], me),
        reposted_by=_profile(sim, v["reposted_by"], me),
        correction_after_h=v["correction_after_h"],
        correction_by=_profile(sim, v["correction_by"], me),
        flagged=v["flagged"],
    )


def _set_cookie(request: Request, response: Response, auth: Authenticator, uid: str) -> None:
    response.set_cookie(
        MEMBER_COOKIE,
        auth.issue_member(uid),
        max_age=auth.session_seconds,
        httponly=True,
        samesite="lax",
        secure=request.app.state.settings.cookie_secure,
        path="/",
    )


def _db_errors(fn):  # noqa: ANN001, ANN202
    """Mất kết nối database → 503 thay cho 500."""
    from functools import wraps

    @wraps(fn)
    def wrapper(*a, **kw):  # noqa: ANN002, ANN003, ANN202
        try:
            return fn(*a, **kw)
        except SQLAlchemyError as exc:
            raise HTTPException(status_code=503, detail="Mất kết nối database mô phỏng") from exc
        except NotFound as exc:
            raise HTTPException(status_code=404, detail="Không tìm thấy") from exc

    return wrapper


# ---------------------------------------------------------------- tài khoản
@router.post("/register", response_model=Me, status_code=201)
@_db_errors
def register(
    body: RegisterRequest, request: Request, response: Response, sim: SimDep, auth: AuthDep
) -> Me:
    try:
        uid = social.register(
            _ready(sim), body.username, body.password, body.display_name, body.lang
        )
    except social.Conflict as exc:
        raise HTTPException(status_code=409, detail="Tên đăng nhập đã có người dùng") from exc
    _set_cookie(request, response, auth, uid)
    return Me(profile=_profile(sim, uid, uid), sim_ready=True)


@router.post("/login", response_model=Me)
@_db_errors
def login(
    body: LoginRequest, request: Request, response: Response, sim: SimDep, auth: AuthDep
) -> Me:
    try:
        uid = social.login(_ready(sim), body.username, body.password)
    except social.Banned as exc:
        raise HTTPException(status_code=403, detail=BANNED_MSG) from exc
    if uid is None:
        raise HTTPException(status_code=401, detail="Sai tên đăng nhập hoặc mật khẩu")
    _set_cookie(request, response, auth, uid)
    return Me(profile=_profile(sim, uid, uid), sim_ready=True)


@router.post("/logout", status_code=204)
def logout(response: Response) -> None:
    response.delete_cookie(MEMBER_COOKIE, path="/")


@router.get("/me", response_model=Me)
def me(sim: SimDep, me: OptMe) -> Me:
    return Me(profile=_profile(sim, me, me), sim_ready=sim.ready)


# ---------------------------------------------------------------- đọc
@router.get("/timeline", response_model=Timeline)
@_db_errors
def timeline(
    sim: SimDep,
    me: ReqMe,
    tab: Annotated[str, Query(pattern="^(for_you|following)$")] = "for_you",
    lang: Lang | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> Timeline:
    items = social.feed(_ready(sim), me, tab, lang)[:limit]
    return Timeline(items=[_post(sim, v, me) for v in items])


@router.get("/posts/{news_id}", response_model=PostDetail)
@_db_errors
def post_detail(sim: SimDep, me: ReqMe, news_id: str) -> PostDetail:
    t, v = social.one(_ready(sim), news_id, me)
    by_i = {n.i: n for n in t.nodes}
    reposts = [
        Repost(
            account=_profile(sim, n.user_id, me),
            parent=_profile(sim, by_i[n.parent].user_id if n.parent is not None else None, me),
            t_h=n.t_h,
        )
        for n in t.visible[1:]
    ]
    return PostDetail(**_post(sim, v, me).model_dump(), reposts=reposts)


@router.get("/users/{handle}", response_model=UserPage)
@_db_errors
def user_page(sim: SimDep, me: ReqMe, handle: str) -> UserPage:
    uid = next((u for u, r in _ready(sim).users.items() if r.get("handle") == handle), None)
    if uid is None:
        raise HTTPException(status_code=404, detail="Không có tài khoản này")
    items = social.feed(sim, me, "for_you", None, author=uid)
    return UserPage(profile=_profile(sim, uid, me), posts=[_post(sim, v, me) for v in items])


@router.get("/sidebar", response_model=Sidebar)
@_db_errors
def sidebar(sim: SimDep, me: ReqMe) -> Sidebar:
    items = social.feed(_ready(sim), me, "for_you", None)
    trending = sorted(items, key=lambda v: (not v["running"], -v["n_reposts"]))[:4]
    return Sidebar(
        trending=[_post(sim, v, me) for v in trending],
        suggestions=[_profile(sim, u, me) for u in social.suggestions(sim, me)],
    )


# ---------------------------------------------------------------- ghi
@router.post("/posts", response_model=Post, status_code=201)
@_db_errors
def create_post(sim: SimDep, me: ReqMe, body: NewPost) -> Post:
    nid = social.create_post(_ready(sim), me, body.text, body.lang)
    _, v = social.one(sim, nid, me)
    return _post(sim, v, me)


@router.post("/posts/{news_id}/like", response_model=Toggle)
@_db_errors
def like(sim: SimDep, me: ReqMe, news_id: str) -> Toggle:
    on = social.toggle_like(_ready(sim), me, news_id)
    _, v = social.one(sim, news_id, me)
    return Toggle(on=on, count=v["n_likes"])


@router.post("/posts/{news_id}/repost", response_model=Toggle)
@_db_errors
def repost(sim: SimDep, me: ReqMe, news_id: str) -> Toggle:
    try:
        on = social.toggle_repost(_ready(sim), me, news_id)
    except social.Conflict as exc:
        msg = (
            "Không thể chia sẻ lại bài của chính mình"
            if str(exc) == "own"
            else "Đã có người chia sẻ tiếp từ bạn nên không bỏ chia sẻ được"
        )
        raise HTTPException(status_code=409, detail=msg) from exc
    _, v = social.one(sim, news_id, me)
    return Toggle(on=on, count=v["n_reposts"])


@router.post("/users/{user_id}/follow", response_model=Toggle)
@_db_errors
def follow(sim: SimDep, me: ReqMe, user_id: str) -> Toggle:
    on = social.toggle_follow(_ready(sim), me, user_id)
    return Toggle(on=on, count=len(sim.followers.get(user_id, [])))

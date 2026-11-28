"""Schema cổng mạng xã hội mô phỏng (/api/social). Không trả loại tài khoản (bot, báo...)
và nhãn thật/giả: người dùng cổng này không thấy đáp án."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Lang = Literal["vi", "en"]


class Profile(BaseModel):
    user_id: str
    handle: str | None
    display_name: str | None
    verified: bool
    lang: str | None
    n_followers: int
    n_following: int
    followed: bool = Field(description="Thành viên đang đăng nhập có theo dõi người này")
    is_me: bool


class Post(BaseModel):
    news_id: str
    lang: str
    title: str
    body: str | None
    created_at: str | None
    author: Profile
    member_post: bool
    n_reposts: int
    n_likes: int
    liked: bool
    reposted: bool
    reposted_by: Profile | None = Field(description="Người mình theo dõi đã chia sẻ lại")
    running: bool
    correction_after_h: float | None
    correction_by: Profile | None
    flagged: bool = Field(
        default=False, description="Model thấy cây lan truyền bất thường (điểm vượt ngưỡng)"
    )
    simulated: bool = True


class Timeline(BaseModel):
    items: list[Post]


class Repost(BaseModel):
    account: Profile
    parent: Profile | None
    t_h: float


class PostDetail(Post):
    reposts: list[Repost]


class UserPage(BaseModel):
    profile: Profile
    posts: list[Post]


class Me(BaseModel):
    profile: Profile | None
    sim_ready: bool


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=20, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=6, max_length=128)
    display_name: str = Field(min_length=1, max_length=50)
    lang: Lang = "vi"


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=20)
    password: str = Field(min_length=1, max_length=128)


class NewPost(BaseModel):
    text: str = Field(min_length=1, max_length=280)
    lang: Lang = "vi"


class Toggle(BaseModel):
    on: bool
    count: int


class Sidebar(BaseModel):
    trending: list[Post]
    suggestions: list[Profile]

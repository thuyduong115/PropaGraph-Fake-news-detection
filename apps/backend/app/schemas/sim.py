"""Schema cho chế độ Sandbox (`/api/sim/*`). Mọi dữ liệu ở đây là MÔ PHỎNG (`simulated`)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Lang = Literal["vi", "en"]
Scenario = Literal[
    "bot_burst",
    "influencer_organic",
    "ordinary_slow",
    "outlet",
    "bot_amplified_real",
    "influencer_real",
]


class Account(BaseModel):
    user_id: str
    handle: str | None
    display_name: str | None
    kind: str
    verified: bool


class Correction(BaseModel):
    after_h: float
    account: Account | None


class FeedItem(BaseModel):
    """Một tin trên blog. Không có nhãn thật/giả: người đọc blog không thấy đáp án."""

    news_id: str
    pair_id: str
    lang: str
    title: str
    body: str | None
    created_at: str | None
    source: Account
    n_shares: int = Field(description="Lượt chia sẻ lại đã hiện theo đồng hồ mô phỏng")
    running: bool
    correction: Correction | None = Field(description="Chỉ có khi đính chính đã được đăng")
    simulated: bool = True


class FeedPage(BaseModel):
    total: int
    items: list[FeedItem]


class Reshare(BaseModel):
    account: Account
    parent_user_id: str | None
    t_h: float


class NewsDetail(FeedItem):
    reshares: list[Reshare]


class AdminNews(FeedItem):
    label: str
    scenario: str | None
    difficulty: str | None
    run_id: str | None
    correction_after_h: float | None
    elapsed_h: float | None
    n_nodes: int
    depth: int
    prob_fake: float | None


class Overview(BaseModel):
    n_news: int
    n_running: int
    n_high_risk: int
    threshold: float
    model: str | None
    can_score: bool
    items: list[AdminNews]


class CascadeNode(BaseModel):
    id: int
    user_id: str
    display_name: str | None
    kind: str
    depth: int
    t_rel_h: float
    parent: int | None


class Cascade(BaseModel):
    news_id: str
    title: str
    lang: str
    label: str
    scenario: str | None
    correction_after_h: float | None
    elapsed_h: float | None
    running: bool
    cutoff_h: float | None
    n_nodes_total: int
    nodes: list[CascadeNode]
    edges: list[tuple[int, int]]


class ScorePoint(BaseModel):
    cutoff_h: float | None
    n_nodes_used: int
    prob_fake: float | None


class SimTimeline(BaseModel):
    news_id: str
    model: str | None
    model_ready: bool
    elapsed_h: float | None
    n_nodes_total: int
    points: list[ScorePoint]


class Score(BaseModel):
    news_id: str
    model: str
    cutoff_h: float | None
    prob_fake: float
    n_nodes_used: int
    n_nodes_total: int


class RunRequest(BaseModel):
    scenario: Scenario
    n_bots: int | None = Field(
        default=None, ge=0, le=24, description="Số bot khuếch đại; null = mặc định của kịch bản"
    )
    seed: int | None = Field(default=None, ge=0)
    sec_per_sim_hour: float = Field(
        default=10, gt=0, le=3600, description="Giây thật cho một giờ mô phỏng"
    )
    pair_id: str | None = Field(
        default=None, max_length=16, description="Chủ đề; null = ngẫu nhiên"
    )


class CampaignRequest(BaseModel):
    n_new_bots: int = Field(default=20, ge=2, le=60, description="Số tài khoản bot tạo mới")
    seed: int | None = Field(default=None, ge=0)
    sec_per_sim_hour: float = Field(default=10, gt=0, le=3600)
    pair_id: str | None = Field(default=None, max_length=16)


class CampaignResponse(BaseModel):
    run_id: str
    news_ids: list[str]
    bots: list[Account]


class RunResponse(BaseModel):
    run_id: str
    news_ids: list[str]


class Topic(BaseModel):
    pair_id: str
    topic: str | None
    title_vi: str | None
    title_en: str | None

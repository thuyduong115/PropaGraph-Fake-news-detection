"""Bộ mô phỏng lan truyền cho `POST /api/sim/run`.

Port hàm `cascade` của `scripts/sim/gen_propagraph_sim.py` (bộ sinh đã tạo `artifacts/sim/`):
Independent Cascade có độ trễ log-normal, bot khuếch đại nối thẳng vào gốc. Khác bản gốc ở
một điểm: `n_bots` cho phép người trình diễn chọn số bot khuếch đại (bản gốc bốc 14–24 cho
`bot_burst` và `bot_amplified_real`, 0 cho kịch bản khác; `n_bots=None` giữ đúng hành vi đó).
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

SCENARIOS: dict[str, tuple[str, str]] = {
    # kịch bản: (nhãn, độ khó), khớp bảng kịch bản trong artifacts/sim/README.md
    "bot_burst": ("fake", "easy"),
    "influencer_organic": ("fake", "hard"),
    "ordinary_slow": ("fake", "hard"),
    "outlet": ("real", "easy"),
    "bot_amplified_real": ("real", "hard"),
    "influencer_real": ("real", "hard"),
}
BOT_SCENARIOS = ("bot_burst", "bot_amplified_real")
BASE_P = {
    "bot_burst": 0.10,
    "influencer_organic": 0.16,
    "ordinary_slow": 0.17,
    "outlet": 0.14,
    "bot_amplified_real": 0.10,
    "influencer_real": 0.15,
}
CREATOR_BOT = "u0000"


@dataclass(frozen=True)
class Share:
    user_id: str
    parent: str | None
    t: float  # giây kể từ lúc đăng
    depth: int


def pick_source(
    rng: random.Random,
    scenario: str,
    outlets: list[str],
    top_influencers: list[str],
    popular: list[str],
) -> str:
    """Tài khoản nguồn theo kịch bản, như `main()` của bộ sinh."""
    if scenario == "bot_burst":
        return CREATOR_BOT
    if scenario in ("bot_amplified_real", "outlet"):
        return rng.choice(outlets)
    if scenario in ("influencer_organic", "influencer_real"):
        return rng.choice(top_influencers)
    return rng.choice(popular)


def cascade(
    rng: random.Random,
    *,
    lang: str,
    root: str,
    scenario: str,
    kinds: dict[str, str],
    langs: dict[str, str],
    followers: dict[str, list[str]],
    amplifiers: list[str],
    n_bots: int | None = None,
) -> list[Share]:
    """Một cây lan truyền, sắp theo thời gian; phần tử đầu là gốc (t=0)."""

    def ok_lang(u: str) -> bool:
        return langs[u] in (lang, "both")

    out = [Share(root, None, 0.0, 0)]
    seen = {root}
    frontier: list[tuple[str, float, int]] = [(root, 0.0, 0)]
    if n_bots is None:
        n_bots = rng.randint(14, 24) if scenario in BOT_SCENARIOS else 0
    n_bots = max(0, min(n_bots, len(amplifiers)))
    for b in rng.sample(amplifiers, n_bots):
        if b in seen:
            continue
        t = rng.expovariate(1 / 600)
        out.append(Share(b, root, t, 1))
        seen.add(b)
        frontier.append((b, t, 1))

    base_p = BASE_P[scenario]
    max_nodes = rng.randint(40, 180)
    median_delay = 7200 if scenario == "ordinary_slow" else 1800
    while frontier and len(out) < max_nodes:
        frontier.sort(key=lambda x: x[1])
        u, tu, du = frontier.pop(0)
        for v in followers.get(u, []):
            if v in seen or not ok_lang(v) or kinds[v] == "bot":
                continue
            boost = 2.0 if kinds[u] in ("influencer", "outlet") else 1.0
            p = min(0.6, base_p * boost * (3 if du == 0 else 1))
            if rng.random() < p:
                tv = tu + rng.lognormvariate(math.log(median_delay), 1.0)
                out.append(Share(v, u, tv, du + 1))
                seen.add(v)
                frontier.append((v, tv, du + 1))
                if len(out) >= max_nodes:
                    break
    return sorted(out, key=lambda s: s.t)


def correction_hours(rng: random.Random, label: str) -> float | None:
    """Kiểm chứng viên đăng đính chính sau 3–12 giờ với tin giả."""
    return round(rng.uniform(3, 12), 2) if label == "fake" else None

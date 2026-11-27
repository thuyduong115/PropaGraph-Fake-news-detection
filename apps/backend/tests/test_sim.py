"""Chế độ Sandbox trên SQLite tạm, dữ liệu mô phỏng GIẢ nhỏ (không phải artifacts/sim thật)."""

from __future__ import annotations

import csv
import random
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services import sim_engine
from tests.conftest import ADMIN, USER, login, make_settings

PROFILE = dict(
    verified=0,
    geo_enabled=0,
    followers=10,
    friends=10,
    statuses=10,
    favourites=0,
    lists=0,
    account_age_months=12,
    name_words=2,
    desc_words=3,
)
KINDS = ["bot", "bot", "outlet", "factchecker", "influencer"] + ["ordinary"] * 6


def _write(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def make_sim(root: Path) -> Path:
    d = root / "sim"
    d.mkdir(parents=True, exist_ok=True)
    users = [
        dict(
            user_id=f"u{i:04d}",
            kind=k,
            handle=f"h{i}",
            display_name=f"Tài khoản {i}",
            lang="both",
            **{**PROFILE, "followers": 10 * (i + 1)},
            created_at="",
        )
        for i, k in enumerate(KINDS)
    ]
    _write(d / "users.csv", users)
    fol = [(f"u{i:04d}", "u0002") for i in range(5, 11)] + [("u0006", "u0004")]
    _write(d / "follows.csv", [dict(follower_id=a, followee_id=b) for a, b in fol])
    news = []
    for k, (label, lang) in enumerate([("fake", "vi"), ("fake", "en"), ("real", "vi")]):
        news.append(
            dict(
                news_id=f"n{k:03d}",
                pair_id="t00",
                topic="giao_thong",
                label=label,
                lang=lang,
                title=f"Tiêu đề {label} {lang}",
                body="Nội dung hư cấu.",
                scenario="bot_burst" if label == "fake" else "outlet",
                difficulty="easy",
                source_account="u0000" if label == "fake" else "u0002",
                created_at=f"2026-11-0{k + 1}T08:00:00+00:00",
                simulated=1,
                correction_after_h=4.0 if label == "fake" else "",
            )
        )
    _write(d / "news.csv", news)
    # n000: gốc u0000, u0001 sau 0,5 giờ, u0005 (con của u0001) sau 2 giờ, u0006 sau 5 giờ
    shares = [
        ("n000", "u0000", "", 0, 0.0),
        ("n000", "u0001", "u0000", 1, 1800.0),
        ("n000", "u0005", "u0001", 2, 7200.0),
        ("n000", "u0006", "u0000", 1, 18000.0),
        ("n001", "u0000", "", 0, 0.0),
        ("n002", "u0002", "", 0, 0.0),
        ("n002", "u0007", "u0002", 1, 600.0),
    ]
    _write(
        d / "shares.csv",
        [
            dict(
                share_id=f"{n}_s{i:03d}",
                news_id=n,
                user_id=u,
                parent_user_id=p,
                depth=dp,
                t_seconds=t,
                timestamp="",
                kind="post" if not p else "repost",
            )
            for i, (n, u, p, dp, t) in enumerate(shares)
        ],
    )
    return d


@pytest.fixture
def sim_app(fake_artifacts: Path, tmp_path: Path) -> Iterator[TestClient]:
    make_sim(fake_artifacts)
    url = f"sqlite:///{(tmp_path / 'sim.sqlite').as_posix()}"
    with TestClient(create_app(make_settings(fake_artifacts, database_url=url))) as c:
        yield c


@pytest.fixture
def sim_user(sim_app: TestClient) -> TestClient:
    return login(sim_app, USER)


@pytest.fixture
def sim_admin(sim_app: TestClient) -> TestClient:
    return login(sim_app, ADMIN)


def test_health_reports_sim(sim_app: TestClient) -> None:
    body = sim_app.get("/api/health").json()
    assert body["sim_ready"] is True
    assert body["sim_can_score"] is False  # artifacts giả không có model


def test_feed_hides_label_and_counts_reshares(sim_user: TestClient) -> None:
    body = sim_user.get("/api/sim/news").json()
    assert body["total"] == 3
    first = body["items"][0]
    assert first["news_id"] == "n002"  # mới nhất trước
    assert "label" not in first and "scenario" not in first
    by_id = {i["news_id"]: i for i in body["items"]}
    assert by_id["n000"]["n_shares"] == 3
    assert by_id["n000"]["correction"]["account"]["kind"] == "factchecker"
    assert by_id["n002"]["correction"] is None
    assert sim_user.get("/api/sim/news?lang=en").json()["total"] == 1


def test_news_detail_lists_reshares(sim_user: TestClient) -> None:
    body = sim_user.get("/api/sim/news/n000").json()
    assert [r["account"]["user_id"] for r in body["reshares"]] == ["u0001", "u0005", "u0006"]
    assert body["reshares"][1]["parent_user_id"] == "u0001"
    assert sim_user.get("/api/sim/news/khong-co").status_code == 404


def test_admin_endpoints_need_admin(sim_user: TestClient) -> None:
    for path in ("/api/sim/overview", "/api/sim/news/n000/cascade", "/api/sim/topics"):
        assert sim_user.get(path).status_code == 403
    assert sim_user.post("/api/sim/run", json={"scenario": "outlet"}).status_code == 403


def test_cascade_cut_reattaches_to_root(sim_admin: TestClient) -> None:
    full = sim_admin.get("/api/sim/news/n000/cascade").json()
    assert full["n_nodes_total"] == 4 and len(full["edges"]) == 3
    assert full["label"] == "fake" and full["title"] == "Tiêu đề fake vi"
    # Cắt ở 3 giờ: u0006 (5 giờ) bị bỏ; u0005 còn cha u0001
    cut = sim_admin.get("/api/sim/news/n000/cascade?hours=3").json()
    assert [n["user_id"] for n in cut["nodes"]] == ["u0000", "u0001", "u0005"]
    assert cut["edges"] == [[0, 1], [1, 2]]
    # Cắt ở 1 giờ: chỉ gốc và u0001
    assert len(sim_admin.get("/api/sim/news/n000/cascade?hours=1").json()["nodes"]) == 2


def test_timeline_without_model(sim_admin: TestClient) -> None:
    body = sim_admin.get("/api/sim/news/n000/timeline").json()
    assert body["model_ready"] is False
    assert all(p["prob_fake"] is None for p in body["points"])
    counts = {p["cutoff_h"]: p["n_nodes_used"] for p in body["points"]}
    assert counts[0.5] == 2 and counts[3] == 3 and counts[None] == 4
    assert sim_admin.get("/api/sim/news/n000/score?hours=1").status_code == 503


def test_overview_and_story(sim_admin: TestClient) -> None:
    body = sim_admin.get("/api/sim/overview").json()
    assert body["n_news"] == 3 and body["can_score"] is False and body["n_running"] == 0
    story = sim_admin.get("/api/sim/news/n001/story").json()
    assert [s["news_id"] for s in story] == ["n000", "n001"]
    assert sim_admin.get("/api/sim/topics").json()[0]["title_vi"] == "Tiêu đề real vi"


def test_run_then_reset(sim_admin: TestClient) -> None:
    resp = sim_admin.post(
        "/api/sim/run", json={"scenario": "bot_burst", "seed": 1, "n_bots": 1, "pair_id": "t00"}
    )
    assert resp.status_code == 200, resp.text
    ids = resp.json()["news_ids"]
    assert ids == ["r001vi", "r001en"]
    story = sim_admin.get(f"/api/sim/news/{ids[0]}/story").json()
    assert [s["news_id"] for s in story] == ids
    assert story[0]["label"] == "fake" and story[0]["run_id"] == "r001"
    assert sim_admin.get("/api/sim/news").json()["total"] == 5
    bad = sim_admin.post("/api/sim/run", json={"scenario": "outlet", "pair_id": "t99"})
    assert bad.status_code == 404
    assert sim_admin.post("/api/sim/reset").json() == {"removed": 2}
    assert sim_admin.get("/api/sim/news").json()["total"] == 3


def test_sim_disabled_returns_503(admin: TestClient) -> None:
    assert admin.get("/api/sim/news").status_code == 503


def test_missing_sim_csv_is_reported(fake_artifacts: Path, tmp_path: Path) -> None:
    url = f"sqlite:///{(tmp_path / 'sim.sqlite').as_posix()}"
    with TestClient(create_app(make_settings(fake_artifacts, database_url=url))) as c:
        body = c.get("/api/health").json()
    assert body["status"] == "degraded"
    assert any("sim/users.csv" in p for p in body["problems"])


def test_quantile_map_keeps_ties_together() -> None:
    np = pytest.importorskip("numpy")
    from app.services.sim import quantile_map

    raw = np.array([[0, 5], [0, 1], [1, 3], [0, 9]], dtype=float)
    ref = np.array([[0, 0.1], [0, 0.2], [0, 0.3], [1, 0.4]], dtype=float)
    out = quantile_map(raw, ref)
    assert out[0, 0] == out[1, 0] == out[3, 0]  # cùng giá trị thô → cùng giá trị UPFD
    assert out[2, 0] > out[0, 0]
    assert list(np.argsort(out[:, 1])) == [1, 2, 0, 3]  # giữ thứ hạng


def test_cascade_is_deterministic() -> None:
    kinds = {"r": "outlet", "a": "ordinary", "b": "ordinary", "x": "bot"}
    langs = dict.fromkeys(kinds, "both")
    fol = {"r": ["a", "b"], "a": ["b"]}

    def go() -> list[sim_engine.Share]:
        return sim_engine.cascade(
            random.Random(3),
            lang="vi",
            root="r",
            scenario="outlet",
            kinds=kinds,
            langs=langs,
            followers=fol,
            amplifiers=["x"],
            n_bots=1,
        )

    first = go()
    assert first == go()
    assert first[0] == sim_engine.Share("r", None, 0.0, 0)
    assert any(s.user_id == "x" and s.parent == "r" for s in first)

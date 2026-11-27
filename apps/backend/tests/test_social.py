"""Cổng mạng xã hội mô phỏng và trại bot, trên SQLite tạm với dữ liệu mô phỏng GIẢ nhỏ."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.social import check_password, hash_password
from tests.conftest import ADMIN, login, make_settings
from tests.test_sim import make_sim

NEW = {"username": "lan_hl", "password": "matkhau1", "display_name": "Lan Hải Lam"}


@pytest.fixture
def app_client(fake_artifacts: Path, tmp_path: Path) -> Iterator[TestClient]:
    make_sim(fake_artifacts)
    url = f"sqlite:///{(tmp_path / 'sim.sqlite').as_posix()}"
    with TestClient(create_app(make_settings(fake_artifacts, database_url=url))) as c:
        yield c


@pytest.fixture
def member(app_client: TestClient) -> TestClient:
    resp = app_client.post("/api/social/register", json=NEW)
    assert resp.status_code == 201, resp.text
    return app_client


def test_password_hash_roundtrip() -> None:
    h = hash_password("bí mật")
    assert h.startswith("scrypt$") and "bí mật" not in h
    assert check_password("bí mật", h) and not check_password("sai", h)


def test_register_login_logout(app_client: TestClient) -> None:
    assert app_client.get("/api/social/me").json()["profile"] is None
    assert app_client.get("/api/social/timeline").status_code == 401
    me = app_client.post("/api/social/register", json=NEW).json()["profile"]
    assert me["handle"] == "lan_hl" and me["is_me"]
    assert app_client.post("/api/social/register", json=NEW).status_code == 409
    # handle có sẵn của tài khoản mô phỏng cũng bị coi là trùng
    taken = {**NEW, "username": "h10"}
    assert app_client.post("/api/social/register", json=taken).status_code == 409
    app_client.post("/api/social/logout")
    assert app_client.get("/api/social/me").json()["profile"] is None
    bad = {"username": "lan_hl", "password": "sai-mat-khau"}
    assert app_client.post("/api/social/login", json=bad).status_code == 401
    ok = app_client.post("/api/social/login", json={"username": "LAN_HL", "password": "matkhau1"})
    assert ok.status_code == 200
    assert app_client.get("/api/social/me").json()["profile"]["display_name"] == "Lan Hải Lam"


def test_timeline_hides_labels_and_kinds(member: TestClient) -> None:
    items = member.get("/api/social/timeline").json()["items"]
    assert len(items) == 3
    assert "label" not in items[0] and "kind" not in items[0]["author"]
    fake = next(i for i in items if i["news_id"] == "n000")
    assert fake["n_reposts"] == 3 and fake["correction_by"] is not None


def test_post_like_repost_follow(member: TestClient) -> None:
    post = member.post("/api/social/posts", json={"text": "Chợ đêm hôm nay đông quá"})
    assert post.status_code == 201
    assert post.json()["member_post"] and post.json()["author"]["is_me"]
    assert member.post(f"/api/social/posts/{post.json()['news_id']}/repost").status_code == 409

    assert member.post("/api/social/posts/n002/like").json() == {"on": True, "count": 1}
    assert member.post("/api/social/posts/n002/like").json() == {"on": False, "count": 0}

    me = member.get("/api/social/me").json()["profile"]["user_id"]
    # theo dõi u0007 (đã chia sẻ n002) → lượt chia sẻ của mình có cha là u0007
    assert member.post("/api/social/users/u0007/follow").json()["on"] is True
    assert member.post("/api/social/posts/n002/repost").json() == {"on": True, "count": 2}
    detail = member.get("/api/social/posts/n002").json()
    mine = next(r for r in detail["reposts"] if r["account"]["user_id"] == me)
    assert mine["parent"]["user_id"] == "u0007"
    following = member.get("/api/social/timeline?tab=following").json()["items"]
    assert {i["news_id"] for i in following} >= {"n002"}
    assert member.post("/api/social/posts/n002/repost").json() == {"on": False, "count": 1}

    page = member.get("/api/social/users/lan_hl").json()
    assert page["profile"]["n_following"] == 1 and len(page["posts"]) == 1
    assert member.get("/api/social/users/khong_co").status_code == 404
    side = member.get("/api/social/sidebar").json()
    assert side["trending"] and all(not s["is_me"] for s in side["suggestions"])


def test_member_repost_reaches_cascade(member: TestClient) -> None:
    member.post("/api/social/posts/n000/repost")
    login(member, ADMIN)
    tree = member.get("/api/sim/news/n000/cascade").json()
    assert tree["n_nodes_total"] == 5
    assert any(n["kind"] == "member" for n in tree["nodes"])


def test_bot_campaign(app_client: TestClient) -> None:
    login(app_client, ADMIN)
    resp = app_client.post(
        "/api/sim/bots/campaign", json={"n_new_bots": 5, "seed": 3, "pair_id": "t00"}
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert len(body["bots"]) == 5 and all(b["kind"] == "bot" for b in body["bots"])
    tree = app_client.get(f"/api/sim/news/{body['news_ids'][0]}/cascade").json()
    assert tree["nodes"][0]["user_id"] == body["bots"][0]["user_id"]
    assert tree["label"] == "fake"

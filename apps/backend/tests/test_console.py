"""Console quản trị: kiểm duyệt, người dùng, trạng thái database (SQLite tạm, dữ liệu GIẢ)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import ADMIN, USER, login, make_settings
from tests.test_sim import make_sim

MEMBER = {"username": "an_hl", "password": "matkhau1", "display_name": "An"}


@pytest.fixture
def app_client(fake_artifacts: Path, tmp_path: Path) -> Iterator[TestClient]:
    make_sim(fake_artifacts)
    url = f"sqlite:///{(tmp_path / 'sim.sqlite').as_posix()}"
    with TestClient(create_app(make_settings(fake_artifacts, database_url=url))) as c:
        yield c


def test_console_needs_admin(app_client: TestClient) -> None:
    assert app_client.get("/api/admin/moderation").status_code == 401
    login(app_client, USER)
    assert app_client.get("/api/admin/moderation").status_code == 403
    assert app_client.get("/api/admin/users").status_code == 403


def test_reject_hides_post_from_social(app_client: TestClient) -> None:
    app_client.post("/api/social/register", json=MEMBER)
    assert any(
        p["news_id"] == "n000" for p in app_client.get("/api/social/timeline").json()["items"]
    )

    login(app_client, ADMIN)
    page = app_client.get("/api/admin/moderation").json()
    assert page["counts"]["unreviewed"] == 3 and page["total"] == 3
    n000 = next(i for i in page["items"] if i["news_id"] == "n000")
    assert n000["origin"] == "bot" and n000["label"] == "fake" and n000["prob_fake"] is None

    resp = app_client.post(
        "/api/admin/moderation/n000", json={"decision": "reject", "note": "spam"}
    )
    assert resp.json() == {"news_id": "n000", "status": "rejected"}
    rejected = app_client.get("/api/admin/moderation?status=rejected").json()["items"]
    assert [i["news_id"] for i in rejected] == ["n000"] and rejected[0]["moderation_note"] == "spam"

    ids = {p["news_id"] for p in app_client.get("/api/social/timeline").json()["items"]}
    assert "n000" not in ids
    assert app_client.get("/api/social/posts/n000").status_code == 404

    app_client.post("/api/admin/moderation/n000", json={"decision": "reset"})
    ids = {p["news_id"] for p in app_client.get("/api/social/timeline").json()["items"]}
    assert "n000" in ids
    assert (
        app_client.post("/api/admin/moderation/khong-co", json={"decision": "approve"}).status_code
        == 404
    )


def test_ban_member_blocks_login_and_hides_posts(app_client: TestClient) -> None:
    me = app_client.post("/api/social/register", json=MEMBER).json()["profile"]["user_id"]
    app_client.post("/api/social/posts", json={"text": "bài của An"})
    login(app_client, ADMIN)
    users = app_client.get("/api/admin/users?kind=member").json()
    assert users["total"] == 1 and users["items"][0]["username"] == "an_hl"
    assert users["items"][0]["n_posts"] == 1

    assert app_client.post(f"/api/admin/users/{me}/ban", json={"banned": True}).status_code == 200
    assert app_client.get("/api/admin/users?banned=true").json()["total"] == 1
    assert app_client.get("/api/social/timeline").status_code == 403
    app_client.post("/api/social/logout")
    bad = app_client.post("/api/social/login", json={"username": "an_hl", "password": "matkhau1"})
    assert bad.status_code == 403

    app_client.post(f"/api/admin/users/{me}/ban", json={"banned": False})
    ok = app_client.post("/api/social/login", json={"username": "an_hl", "password": "matkhau1"})
    assert ok.status_code == 200


def test_sim_status_hides_password(app_client: TestClient) -> None:
    login(app_client, ADMIN)
    body = app_client.get("/api/admin/sim-status").json()
    assert body["ready"] is True and body["counts"]["news"] == 3 and body["counts"]["bots"] == 2
    assert body["database"].startswith("sqlite://")

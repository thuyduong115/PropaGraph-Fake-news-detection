"""Cấu hình đọc từ biến môi trường hoặc .env (xem .env.example)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# Trong repo: apps/backend/app/core/config.py → gốc repo (parents[4]). Trong image Docker file
# nằm ở /app/app/core/config.py, không đủ 5 cấp: lấy /app (ARTIFACTS_DIR khi đó là tuyệt đối).
_HERE = Path(__file__).resolve()
REPO_ROOT = _HERE.parents[4] if len(_HERE.parents) > 4 else _HERE.parents[2]


class Settings(BaseSettings):
    # .env ở gốc repo (tính từ vị trí file này, không phụ thuộc thư mục đang chạy); biến môi
    # trường thật (Docker) ghi đè giá trị trong .env.
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

    artifacts_dir: Path = Path("artifacts")
    device: str = "cpu"
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]

    # Đăng nhập (docs/accounts.md). Mật khẩu mặc định chỉ dùng khi phát triển/demo.
    auth_required: bool = True
    auth_secret: str = ""
    session_hours: int = 12
    cookie_secure: bool = False
    admin_username: str = "admin"
    admin_password: str = "admin@123"
    user_username: str = "user"
    user_password: str = "user@123"

    # Chế độ Sandbox (mạng xã hội mô phỏng Hải Lam): Postgres chạy bằng docker compose (service
    # `db`, cổng 5433). Trống = tắt Sandbox. Test dùng `sqlite:///...` tạm.
    database_url: str = "postgresql+psycopg://propagraph:propagraph@127.0.0.1:5433/propagraph_sim"
    # Tạo bảng và nạp artifacts/sim/*.csv khi bảng `sim_users` còn trống
    sim_autoseed: bool = True
    # Model chấm điểm Sandbox: `<dataset>_profile` (mô phỏng không có embedding bert)
    sim_model: str = "gossipcop_profile"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [o.strip() for o in value.split(",") if o.strip()]
        return value

    @property
    def artifacts_path(self) -> Path:
        """Đường dẫn tương đối tính từ gốc repo, không phụ thuộc thư mục đang chạy."""
        p = self.artifacts_dir
        return p if p.is_absolute() else (REPO_ROOT / p)


@lru_cache
def get_settings() -> Settings:
    return Settings()

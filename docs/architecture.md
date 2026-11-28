# Kiến trúc

## Luồng dữ liệu

Chế độ Replay (UPFD, số liệu của đồ án):

```text
┌──────────────────────┐  §10 xuất   ┌────────────────────┐  copy tay  ┌──────────────┐
│ Colab notebook       │ ──────────► │ Drive: export/     │ ─────────► │ artifacts/   │
│ DACN2_v2.ipynb       │             │ VKU-Study/DACN2/v2 │            │ (read-only)  │
└──────────────────────┘             └────────────────────┘            └──────┬───────┘
                                                                              │ nạp 1 lần
                                                                              ▼ (lifespan)
┌──────────────────────┐   /api/*    ┌─────────────────────────────────────────────────┐
│ frontend (React)     │ ◄────────── │ backend (FastAPI)                               │
│ Vite + TS, i18n vi/en│  REST/JSON  │ core/registry → services/{graph_ops, inference, │
└──────────────────────┘             │ results} → api/{health, models, graphs, ...}    │
                                     └─────────────────────────────────────────────────┘
```

Chế độ Sandbox (mạng xã hội hư cấu Hải Lam, chỉ minh họa):

```text
tools/sim/gen_propagraph_sim.py ─► artifacts/sim/*.csv ─(seed khi bảng trống)─► Postgres
                                                                                    │ ▲
backend services/sim.py: đồng hồ phát lại, ánh xạ phân vị, model profile ◄─────────┘ │
        │                                    POST /api/sim/run ghi tin mới ──────────┘
        ▼ /api/sim/*
frontend: Blog (user) · Admin Sandbox (admin)
```

## Thành phần

| Thành phần | Công nghệ | Ghi chú |
| --- | --- | --- |
| Notebook | Colab, PyTorch Geometric | Nguồn sự thật của số liệu; không chạy trong repo |
| `tools/check_artifacts.py` | Python stdlib | Chạy trước backend; không cần torch để kiểm tra file |
| Backend | FastAPI, pydantic-settings, torch + torch_geometric (CPU) | Không DB, không hàng đợi; trạng thái chỉ là artifacts đã nạp trong RAM |
| Frontend | Vite + React + TypeScript | Client sinh từ OpenAPI; không CDN ngoài khi build |
| Database Sandbox | Postgres 16 (`docker compose` service `db`), SQLAlchemy Core + psycopg | Chỉ chứa mạng xã hội mô phỏng; backend tự seed từ `artifacts/sim/*.csv` |
| Docker (P4) | `docker compose` 3 service: `db`, `backend`, `frontend` | `artifacts/` mount read-only |

## Vì sao không có…

- **Cơ sở dữ liệu cho Replay**: ≤ 200 đồ thị / tập, chỉ đọc, nạp vào RAM dư sức. Thêm DB tạo
  thêm nguồn sự thật thứ hai cho số liệu. Sandbox thì cần ghi (simulator sinh tin mới), nên có
  Postgres riêng chỉ cho dữ liệu mô phỏng.
- **GPU**: model nhỏ, suy luận từng đồ thị; CPU đủ nhanh cho demo.
- **Huấn luyện trong backend**: ngoài phạm vi (docs/development.md §1); mọi thay đổi model đi qua notebook.

## Cấu trúc thư mục

Xem docs/development.md §2. Hiện trạng 12/11/2026:

```text
apps/backend/app/
  main.py                 FastAPI, CORS, lifespan nạp Registry
  core/config.py          Settings (ARTIFACTS_DIR tính từ gốc repo, AUTH_*)
  core/registry.py        nạp model card, samples, bảng, hình MỘT LẦN; model .pt: P1-1
  core/auth.py            hai tài khoản cấu hình, cookie phiên ký HMAC (docs/accounts.md)
  services/samples.py     đọc samples/*.json, tóm tắt cây, đếm node theo mốc
  services/results.py     đọc tables/*.csv, results.csv, figs/*.png (giữ nguyên chuỗi)
  services/inference.py   nạp model + đồ thị demo, xác suất fake theo label_map
  services/sim_db.py      bảng Sandbox (users, follows, news, shares, sim_runs), seed CSV
  services/sim_engine.py  Independent Cascade có độ trễ, port từ tools/sim/
  services/sim.py         đồng hồ phát lại, dựng cây, ánh xạ phân vị, chấm điểm, tạo bot
  services/social.py      thành viên (scrypt), bài, thích, chia sẻ lại, theo dõi, cờ cảnh báo
  services/console.py     kiểm duyệt, khoá tài khoản, trạng thái database mô phỏng
  api/                    health, auth, models, graphs (datasets, timeline), predict,
                          results, admin, console, sim, social
apps/backend/tests/            41 test: API, auth, graphs, results, check_artifacts
apps/frontend/src/
  api/                    client (cookie cùng origin), useApi (cache theo URL), types
  auth/                   AuthProvider, RequireAuth, RequireAdmin
  components/             PropagationTree, TimeSlider, PredictionGauge, EarlyCurve,
                          TimeLegend, Sparkline, ResultTable, Segmented, StateView, Layout
  pages/                  Login, Explorer, GraphDetail, Results, DataReliability, About,
                          Admin, NotFound; sandbox/BotFarm (trang /botfarm độc lập)
  social/                 cổng mạng xã hội kiểu X: SocialLayout (3 cột, phiên thành viên),
                          pages (Home, PostPage, ProfilePage, AuthPage), components, social.css
  pages/sandbox/          Overview, CascadeView, Compare, Simulator (chỉ admin)
  pages/admin/            Moderation, Users, Models (+ pages/Admin.tsx = Trạng thái hệ thống)
  components/Layout.tsx   khung console: thanh bên chia nhóm (Nghiên cứu, Mô phỏng, Quản trị, Khác)
  components/sim/         Avatar, SimBadge, KindLegend
  api/useSimTree.ts       cây + timeline của một tin Sandbox, gọi lại khi đang lan
  api/useLive.ts          gọi lại định kỳ khi tin đang lan (không cache)
  lib/                    tree (bố cục radial d3-hierarchy), timeScale, format, markdown
  content/                results.md, data_reliability.md (nhóm viết)
  i18n/                   vi.json (mặc định), en.json
tools/                  check_artifacts.py, make_dev_artifacts.py, run.py
```

## Giao diện

- Đọc dữ liệu (Operate): trung tính, màu dành cho dữ liệu. Token màu sáng/tối ở
  `styles/global.css`; thang thời gian 5 bậc `--t0…--t4` có bộ riêng cho chế độ tối.
- Cây radial: gốc (bản tin) ở giữa, mỗi vòng một mức độ sâu, con xếp theo thời gian; kéo thanh
  thời gian chỉ đổi class mờ/hiện, không tính lại bố cục.
- Timeline lấy một lần cho mỗi đặc trưng; `useApi` cache theo URL nên kéo thanh trượt hay quay
  lại trang không gọi API lặp lại.
- Font Be Vietnam Pro tự host (@fontsource), icon lucide-react; không CDN khi build.
- Kiểm tra trên Edge (Playwright, 12/11): không lỗi JS, không cuộn ngang ở 375 px, cây 384
  node hiện trong ~0,5 giây (dữ liệu giả).

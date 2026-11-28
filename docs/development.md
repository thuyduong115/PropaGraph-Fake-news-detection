# Đặc tả và kế hoạch phát triển PropaGraph

Tài liệu nội bộ của nhóm: đặc tả phạm vi, cấu trúc, API, giao diện, kế hoạch P0–P5, quy tắc
cho coding agent, kịch bản nghiệm thu và tiến độ. Phần giới thiệu cho người đọc ngoài nằm ở
[`README.md`](../README.md). Các chỗ ghi "`docs/development.md` §N" trong repo trỏ tới mục
tương ứng ở đây.

## 1. Phạm vi sản phẩm (đã chốt trong báo cáo tiến độ)

Hệ thống **làm**:
- Duyệt các cây lan truyền mẫu (200 đồ thị test / tập, cân bằng nhãn) của PolitiFact và GossipCop.
- Hiển thị cây lan truyền: bố cục cây/radial, màu theo thời gian, kích thước theo bậc.
- Dự đoán thật/giả kèm xác suất bằng model GNN đã huấn luyện.
- **Mô phỏng phát hiện sớm**: kéo thanh thời gian (0,5 giờ → toàn bộ), cây và xác suất cập nhật theo phần cây đã quan sát được.
- Trang kết quả thực nghiệm và trang độ tin cậy dữ liệu, đọc từ các bảng/biểu đồ notebook xuất ra.
- Chế độ **Sandbox** (thêm 28/11 theo [`plan.md`](../plan.md)): mạng xã hội hư cấu Hải Lam. Bot đăng tin giả, user mô phỏng chia sẻ tin thật, admin xem cây lan truyền và điểm rủi ro khi cây lớn dần. Dữ liệu ở Postgres, nhãn "MÔ PHỎNG" trên mọi trang; điểm ở đây không đưa vào báo cáo.

Hệ thống **không làm**:
- Không nhận URL hay văn bản tin tức mới. UPFD không có văn bản gốc, và đặc trưng user được tính từ lịch sử tweet không còn crawl được.
- Không huấn luyện lại model trong backend.
- Không phải công cụ kiểm chứng tin tức thực tế. Giao diện phải hiển thị câu miễn trừ (xem §7, quy tắc 7).

---

## 2. Cấu trúc thư mục

```
propagraph/
├── README.md                     ← giới thiệu cho người đọc ngoài
├── AGENTS.md                     ← tóm tắt quy tắc cho coding agent (tạo ở P0)
├── Makefile                      ← make setup | dev | test | lint | db | docker
├── .env.example                  ← mẫu cấu hình (cấu trúc + chú thích); giá trị thật ở .env, không commit
├── infra/docker-compose.yml      ← db (Postgres Sandbox), backend, frontend
├── notebooks/
│   └── DACN2_v2.ipynb            ← KHÔNG commit (gitignore), chỉ giữ trên máy; nguồn sự thật của mọi số liệu; chạy trên Colab
├── artifacts/                    ← KHÔNG commit (gitignore); copy từ Drive: VKU-Study/DACN2/v2/export/
│   ├── models/
│   │   ├── gnn_model.py          ← SINH TỰ ĐỘNG từ notebook, không sửa tay
│   │   ├── model_card.json       ← danh sách model: cấu hình, F1, label_map, phiên bản torch/pyg
│   │   ├── golden_predictions.json ← xác suất chuẩn để test parity
│   │   └── <dataset>_<feature>_<conv>.pt
│   ├── graphs/<dataset>_<feature>_demo.pt   ← list[torch_geometric.data.Data], x lưu float16
│   ├── samples/<dataset>.json    ← cùng 200 đồ thị ở dạng JSON nhẹ cho frontend
│   ├── tables/*.csv              ← E0–E6, độ tin cậy dữ liệu, graph_meta.csv
│   ├── figs/*.png
│   ├── sim/*.csv                 ← dữ liệu mô phỏng Hải Lam (tools/sim/), seed Postgres
│   └── results.csv
├── apps/backend/
│   ├── pyproject.toml            ← hoặc requirements.txt; PIN torch + torch_geometric theo model_card.json
│   ├── Dockerfile
│   ├── app/
│   │   ├── main.py               ← FastAPI app, CORS, mount routers, lifespan nạp artifacts
│   │   ├── core/config.py        ← Settings (pydantic-settings): ARTIFACTS_DIR, DEVICE, CORS_ORIGINS
│   │   ├── core/registry.py      ← nạp model_card, model .pt, graphs, samples MỘT LẦN khi khởi động
│   │   ├── services/graph_ops.py ← cut_time, to_undirected, keep_nodes (port 1:1 từ notebook)
│   │   ├── services/inference.py ← predict(dataset, feature, gid, cutoff_h) → prob
│   │   ├── services/results.py   ← đọc tables/*.csv, figs/*.png
│   │   ├── schemas/*.py          ← Pydantic models cho request/response
│   │   └── api/
│   │       ├── health.py
│   │       ├── models.py
│   │       ├── graphs.py
│   │       ├── predict.py
│   │       └── results.py
│   └── tests/
│       ├── test_parity.py        ← so với golden_predictions.json, sai số ≤ 1e-4
│       ├── test_graph_ops.py
│       └── test_api.py
├── apps/frontend/
│   ├── package.json              ← Vite + React + TypeScript
│   ├── src/
│   │   ├── api/client.ts         ← gọi backend, kiểu dữ liệu sinh từ OpenAPI
│   │   ├── pages/
│   │   │   ├── Explorer.tsx      ← danh sách đồ thị + bộ lọc
│   │   │   ├── GraphDetail.tsx   ← cây lan truyền + thanh thời gian + dự đoán
│   │   │   ├── Results.tsx       ← bảng E0–E5 + biểu đồ
│   │   │   ├── DataReliability.tsx
│   │   │   └── About.tsx         ← phương pháp, nhóm, miễn trừ
│   │   ├── components/
│   │   │   ├── PropagationTree.tsx   ← vẽ cây (d3-hierarchy hoặc Cytoscape.js)
│   │   │   ├── TimeSlider.tsx
│   │   │   ├── PredictionGauge.tsx
│   │   │   ├── EarlyCurve.tsx        ← xác suất theo thời gian (Recharts)
│   │   │   └── ResultTable.tsx
│   │   └── styles/
│   └── Dockerfile
├── tools/
│   ├── fetch_artifacts.md        ← hướng dẫn tải export/ từ Drive về artifacts/
│   └── check_artifacts.py        ← kiểm tra đủ file, đúng phiên bản trước khi chạy backend
└── docs/
    ├── development.md            ← file này (đặc tả, kế hoạch, tiến độ)
    ├── api.md                    ← mô tả endpoint (sinh từ OpenAPI + ví dụ)
    ├── architecture.md           ← sơ đồ luồng dữ liệu notebook → artifacts → backend → frontend
    └── report/                   ← link báo cáo, slide, video demo
```

---

## 3. Luồng dữ liệu

```
Colab notebook ──(§10 xuất)──► Drive: export/ ──(copy thủ công)──► artifacts/
                                                                     │
                       backend (FastAPI) nạp 1 lần lúc khởi động ◄────┘
                                │  REST/JSON
                       frontend (React) ◄┘
```

Số liệu trên trang Kết quả **chỉ** lấy từ `artifacts/tables` và `artifacts/results.csv`. Không được gõ tay hay tự tính lại số liệu trong frontend.

---

## 4. API (FastAPI)

| Method | Path | Mô tả |
|---|---|---|
| GET | `/api/health` | trạng thái, phiên bản torch/pyg, các model đã nạp |
| GET | `/api/models` | nội dung `model_card.json` |
| GET | `/api/datasets` | `["politifact", "gossipcop"]` kèm số đồ thị demo |
| GET | `/api/datasets/{ds}/graphs` | danh sách tóm tắt: `gid, news_id, title, label, n_nodes, depth, span_h`; query: `label`, `min_nodes`, `max_nodes`, `q` (tìm theo tiêu đề), `page`, `size` |
| GET | `/api/datasets/{ds}/graphs/{gid}` | cây đầy đủ: `nodes[{id, depth, t_rel_h}]`, `edges[[src, dst]]`, metadata |
| POST | `/api/predict` | body `{dataset, gid, feature: "profile"\|"bert", cutoff_h: number\|null}` → `{prob_fake, pred_label, n_nodes_used, n_nodes_total, model}` |
| GET | `/api/datasets/{ds}/graphs/{gid}/timeline?feature=bert` | xác suất tại các mốc `[0.5, 1, 3, 6, 12, 24, 72, 168, null]` (một lần gọi cho cả thanh trượt) |
| GET | `/api/results/tables` | danh sách bảng; `/api/results/tables/{name}` trả JSON từ CSV |
| GET | `/api/results/figures/{name}` | ảnh PNG |
| POST | `/api/auth/login`, `/api/auth/logout`; GET `/api/auth/me` | đăng nhập hai vai trò `admin` / `user` ([tài khoản thử](accounts.md)) |
| GET | `/api/admin/status`; POST `/api/admin/reload` | chỉ `admin`: tình trạng và nạp lại artifacts |
| GET | `/api/sim/news`, `/api/sim/news/{id}` | blog Sandbox (không trả nhãn) |
| GET | `/api/sim/overview`, `/api/sim/topics`, `/api/sim/news/{id}/{story,cascade,timeline,score}` | chỉ `admin`: theo dõi lan truyền và điểm rủi ro |
| POST | `/api/sim/run`, `/api/sim/reset` | chỉ `admin`: sinh câu chuyện mới theo kịch bản, xoá tin đã sinh |

Chi tiết, mã lỗi và định dạng `samples/*.json`: [`api.md`](api.md).

Quy tắc suy luận (phải khớp notebook, xem `notebooks/DACN2_v2.ipynb` §3 và §10):
1. Lấy `Data` từ `graphs/<ds>_<feature>_demo.pt`, đổi `x` sang float32.
2. Nếu có `cutoff_h`: giữ gốc + user có `rt <= cutoff_h`; user mất cha được **nối lại vào gốc** (`keep_nodes`).
3. Chuyển sang đồ thị vô hướng (`to_undirected`).
4. `model(batch).softmax(1)[:, k]` = xác suất **fake**, với `k` là lớp mang nhãn `fake` trong `label_map` (hiện là 1). Nhãn: `label_map` trong `model_card.json` (đã đối chiếu với FakeNewsNet trong notebook §1.1).

---

## 5. Giao diện (tuần 5 theo đề cương)

**GraphDetail**, màn hình chính của demo:
- Bên trái: cây lan truyền, nút gốc (bài báo) to và nằm giữa (bố cục radial); màu node theo `t_rel_h` (thang log); node chưa xuất hiện ở mốc thời gian hiện tại thì mờ đi.
- Bên dưới: `TimeSlider` có các mốc như API timeline. Khi kéo, cây mờ/hiện theo thời gian, đồng hồ xác suất cập nhật.
- Bên phải: `PredictionGauge` (xác suất fake, nhãn thật), `EarlyCurve` (xác suất theo thời gian), thông tin: số node, độ sâu, khoảng thời gian lan truyền, tiêu đề, link FakeNewsNet id.
- Chọn đặc trưng `profile` / `bert` bằng toggle.

**Explorer**: bảng có lọc theo nhãn và kích thước, tìm theo tiêu đề, mỗi dòng có mini-sparkline kích thước cây.

**Results**: bảng E0 (4 GNN × 4 đặc trưng + baseline), E1 (ablation cạnh), E2 (nút gốc), E3 (phát hiện sớm), E4 (GNN+), E5 (k-fold), kiểm định bootstrap E6. Mỗi bảng có 1–2 câu diễn giải **do nhóm viết** trong `apps/frontend/src/content/results.md`. Agent chỉ để placeholder, không tự viết diễn giải.

**DataReliability**: các phát hiện ở notebook §1 (quy ước nhãn, chỉ số node ≠ thời gian, nhiễu thời gian ở PolitiFact, id GossipCop, tiêu đề trùng, nút gốc trùng user).

Yêu cầu chung: responsive, có dark mode, tiếng Việt là mặc định (chuẩn bị i18n cho tiếng Anh vì báo cáo/slide bằng tiếng Anh), không phụ thuộc CDN ngoài khi build.

---

## 6. Kế hoạch triển khai (task cho agent)

Thứ tự bắt buộc: P0 → P1 → P2 trước khi làm frontend. Mỗi task xong phải có test hoặc tiêu chí kiểm tra bên dưới.

| Pha | Task | Tiêu chí hoàn thành | Hạn |
|---|---|---|---|
| **P0** | Khung repo, `.gitignore` (bỏ `artifacts/`, `.env`), `AGENTS.md`, Makefile, pre-commit (ruff, black, eslint, prettier) | `make lint` chạy sạch | 13/11 |
| **P0** | `tools/check_artifacts.py`: kiểm tra đủ file theo §2, so phiên bản torch/pyg với `model_card.json` | Báo lỗi rõ ràng khi thiếu file | 13/11 |
| **P1** | `core/registry.py` + `services/graph_ops.py` + `services/inference.py` | `pytest tests/test_parity.py`: mọi case trong `golden_predictions.json` sai số ≤ 1e-4 | 14/11 |
| **P1** | Router `health`, `models`, `graphs`, `predict`, `timeline` + schemas | `pytest tests/test_api.py`; `/docs` hiển thị đủ endpoint | 15/11 |
| **P2** | Router `results` (CSV → JSON, PNG) + cache | trả đúng số dòng của từng CSV | 15/11 |
| **P3** | Frontend khung: Vite + React + TS + router + layout + client sinh từ OpenAPI | `npm run build` thành công | 16/11 |
| **P3** | `PropagationTree` + `GraphDetail` với dữ liệu thật | cây 500 node render < 1 giây | 18/11 |
| **P3** | `TimeSlider` + `PredictionGauge` + `EarlyCurve` nối API timeline | kéo slider không gọi API lặp lại | 19/11 |
| **P4** | `Explorer`, `Results`, `DataReliability`, `About` | nội dung lấy 100% từ API | 21/11 |
| **P4** | Docker: `docker compose up` chạy cả hai service, artifacts mount read-only | chạy trên máy sạch theo README | 22/11 |
| **P5** | Kiểm thử thủ công theo kịch bản demo (§8), sửa lỗi, chụp ảnh màn hình cho báo cáo | checklist §8 đạt | 25/11 |
| **P5** | Quay video demo 3–5 phút, đóng băng phiên bản `v1.0.0` | tag git | 28/11 |

Song song (nhóm làm, không giao cho agent): chạy notebook trên Colab, viết báo cáo và slide, viết diễn giải kết quả.

---

## 7. Quy tắc cho coding agent

1. **Không sửa** `artifacts/**` và `artifacts/models/gnn_model.py`. Nếu cần đổi kiến trúc model thì đổi trong notebook, chạy lại §10 và copy lại artifacts.
2. **Không bịa số liệu.** Không hard-code F1, accuracy hay bất kỳ con số thực nghiệm nào trong code hoặc UI. Mọi số đi qua API từ `artifacts/`.
3. `graph_ops.py` phải port **đúng 1:1** các hàm `keep_nodes`, `cut_time`, `undirected` của notebook. Có thay đổi gì thì `test_parity.py` phải còn xanh.
4. Phiên bản `torch` và `torch_geometric` của backend phải khớp `model_card.json`. Backend chạy CPU là đủ (≤ 200 đồ thị, model nhỏ).
5. Backend nạp artifacts **một lần** trong `lifespan`, không đọc file trong mỗi request.
6. Mọi chuỗi giao diện đặt trong file i18n (`vi.json`, `en.json`), không viết cứng trong component.
7. Footer mọi trang có câu miễn trừ: *"Hệ thống minh họa cho đồ án học thuật, chỉ chạy trên dữ liệu UPFD đã công bố. Kết quả không phải là kết luận kiểm chứng thông tin."*
8. Commit nhỏ, message theo Conventional Commits (`feat(backend): …`, `fix(frontend): …`). Mỗi PR cập nhật bảng tiến độ ở §9.
9. Khi không chắc về yêu cầu, ghi câu hỏi vào `docs/open_questions.md` thay vì tự quyết định phạm vi.

---

## 8. Kịch bản demo (dùng để nghiệm thu P5)

1. Mở Explorer → lọc GossipCop, nhãn fake, 50–200 node → mở một đồ thị.
2. Kéo thanh thời gian từ 0,5 giờ đến toàn bộ: cây "lớn dần", xác suất thay đổi, đường EarlyCurve hiện đủ các mốc.
3. Đổi đặc trưng `profile` ↔ `bert`, so sánh xác suất.
4. Mở một tin thật có kích thước tương tự để so sánh hình dạng cây.
5. Mở Results → bảng E1: giải thích vì sao "star" gần với "real" (cây nông).
6. Mở DataReliability → nhiễu thời gian ở PolitiFact: lý do kết luận chính dựa trên GossipCop.

---

## 9. Tiến độ

| Hạng mục | Trạng thái |
|---|---|
| Notebook (E0–E6, xuất artifacts) | ✅ đã chạy trên Colab, `export/` đã copy về `artifacts/` |
| P0 Khung repo | ✅ |
| P1 Backend suy luận + parity test | ✅ nạp 4 model theo model card, `graph_ops` port 1:1, `predict` + xác suất trong `timeline`, parity test xanh |
| P2 API kết quả | ✅ |
| P3 Trực quan hóa cây + phát hiện sớm | ⏳ đã chạy với dữ liệu thật (cây, thanh thời gian, gauge, đường xác suất); còn đo thời gian vẽ trong trình duyệt |
| P4 Các trang còn lại + Docker | ✅ các trang xong; `docker compose --env-file .env -f infra/docker-compose.yml up --build` chạy đủ 3 service (db, backend torch CPU + 4 model, frontend :8080), đã chạy e2e qua :8080 ngày 28/11 |
| P5 Nghiệm thu, video, v1.0.0 | ⏳ kịch bản bảo vệ ở `docs/report/kich-ban-bao-ve.md`; còn: nhóm viết diễn giải `results.md`, quay video, tag `v1.0.0` |
| Sandbox (plan.md) | ⏳ S-1 backend + Postgres, S-2 thư mục, S-3 Blog, S-4 Admin Sandbox xong (đã chạy thử trọn luồng simulator trên Edge); S-6 cổng mạng xã hội `/social` (đăng ký, đăng bài, thích, chia sẻ lại, theo dõi) và Trại bot `/botfarm` xong; S-7 console dạng thanh bên (Kiểm duyệt, Người dùng, Model, Trạng thái hệ thống) xong; S-5 (E9) sau 30/11 |

Cập nhật 28/11/2026. Chi tiết từng task nằm trong `BACKLOG.md` (chỉ giữ trên máy nhóm, không có trong repo).

---

## 10. Chạy nhanh

```bash
# 0. lần đầu: .venv + thư viện backend, npm install, pre-commit
python tools/run.py setup
cp .env.example .env    # rồi điền các giá trị <...>; .env không commit
# 1. dữ liệu: tải export/ từ Drive (VKU-Study/DACN2/v2/export) về ./artifacts
python tools/check_artifacts.py --skip-models   # bỏ --skip-models khi đã có model
#    chưa có export: sinh dữ liệu GIẢ để làm giao diện, rồi đặt ARTIFACTS_DIR=.cache/dev-artifacts trong .env
python tools/run.py devdata
# 1b. database Sandbox (Windows: chạy trong WSL), backend tự seed artifacts/sim/*.csv
python tools/run.py db
# 2a. chạy dev: hai terminal
python tools/run.py dev         # backend :8000 (/docs)
cd apps/frontend && npm run dev        # frontend :5173
# 2b. hoặc Docker
docker compose -f infra/docker-compose.yml up --build   # frontend :8080
```

Đăng nhập bằng tài khoản thử trong [`accounts.md`](accounts.md)
(`admin` / `admin@123`, `user` / `user@123`; chỉ dùng cho phát triển và demo).

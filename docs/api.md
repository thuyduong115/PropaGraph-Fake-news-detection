# API

Tài liệu tương tác (OpenAPI) tại `http://localhost:8000/docs` khi backend chạy. Mọi endpoint
nằm dưới `/api` và chỉ đọc artifacts. Riêng `POST /api/sim/run` và `/api/sim/reset` ghi vào
database mô phỏng (Postgres), không ghi `artifacts/`. Đăng nhập và quyền: [`accounts.md`](accounts.md).

## Endpoint

| Method | Path | Quyền | Mô tả | Trạng thái |
| --- | --- | --- | --- | --- |
| GET | `/api/health` | công khai | `status` (`ok`/`degraded`), phiên bản torch/pyg, model đã nạp, `synthetic`, `problems`, `notes` | xong |
| POST | `/api/auth/login` | công khai | body `{username, password}` → đặt cookie phiên, trả `{username, role, auth_required}` | xong |
| POST | `/api/auth/logout` | công khai | xoá cookie, 204 | xong |
| GET | `/api/auth/me` | user | tài khoản hiện tại | xong |
| GET | `/api/models` | user | nguyên văn `model_card.json` (danh sách, mỗi mục một model); 503 khi chưa có | xong |
| GET | `/api/datasets` | user | `[{name, n_graphs, labels}]` | xong |
| GET | `/api/datasets/{ds}/graphs` | user | danh sách tóm tắt; query `label`, `min_nodes`, `max_nodes`, `q`, `sort` (`gid`, `n_nodes`, `depth`, `span_h`, thêm `-` để giảm dần), `page`, `size` (≤ 200) | xong |
| GET | `/api/datasets/{ds}/graphs/{gid}` | user | cây đầy đủ: `nodes[{id, depth, t_rel_h}]`, `edges[[src, dst]]` + tóm tắt | xong |
| GET | `/api/datasets/{ds}/graphs/{gid}/timeline?feature=` | user | mọi mốc `[0.5, 1, 3, 6, 12, 24, 72, 168, null]`: `n_nodes_used`, `prob_fake` (`null` khi chưa có model), `model_ready`; một lần forward cho cả 9 mốc | xong |
| POST | `/api/predict` | user | body `{dataset, gid, feature, cutoff_h}` → `{prob_fake, pred_label, n_nodes_used, n_nodes_total, model}` (`model` = tên file trong model card); **503** khi chưa có model | xong |
| GET | `/api/results/tables?group=` | user | `[{name, group, n_rows}]`; `group` ∈ `experiment`, `reliability`, `summary`, `meta` | xong |
| GET | `/api/results/tables/{name}` | user | `{columns, rows}`, giá trị giữ nguyên chuỗi trong CSV | xong |
| GET | `/api/results/figures` | user | `[{name, url}]` | xong |
| GET | `/api/results/figures/{name}` | user | ảnh PNG | xong |
| GET | `/api/admin/status` | admin | thư mục artifacts, thời điểm nạp, số đồ thị, bảng, hình, model | xong |
| POST | `/api/admin/reload` | admin | nạp lại artifacts từ đĩa và mở lại database mô phỏng (không ghi gì vào artifacts) | xong |
| GET | `/api/sim/news?lang=&page=&size=` | user | blog Sandbox: tin mới nhất trước, `n_shares` theo đồng hồ mô phỏng, `correction` khi kiểm chứng viên đã đính chính; **không có nhãn** | xong |
| GET | `/api/sim/news/{id}` | user | tin + danh sách lượt chia sẻ lại (`account`, `parent_user_id`, `t_h`) | xong |
| GET | `/api/sim/overview?lang=` | admin | `n_news`, `n_running`, `n_high_risk` (`prob_fake > threshold`), danh sách xếp theo điểm trên phần cây đã hiện | xong |
| GET | `/api/sim/news/{id}/story` | admin | các bản ngôn ngữ của cùng câu chuyện (cùng `pair_id`, nhãn, lượt chạy), vi trước | xong |
| GET | `/api/sim/news/{id}/cascade?hours=` | admin | `title`, `label`, `scenario`, `correction_after_h`, `running`; cây đã hiện: `nodes[{id, user_id, display_name, kind, depth, t_rel_h, parent}]`, `edges`; có `hours` thì cắt như `cut_time` | xong |
| GET | `/api/sim/news/{id}/timeline` | admin | mốc `[0.5, 1, 2, 3, 6, 12, 24, null]`: `n_nodes_used`, `prob_fake` (`null` khi chưa có model); một lần forward | xong |
| GET | `/api/sim/news/{id}/score?hours=` | admin | `{prob_fake, n_nodes_used, n_nodes_total, cutoff_h, model}`; **503** khi chưa có model | xong |
| GET | `/api/sim/topics` | admin | 15 chủ đề có sẵn (`pair_id`, tiêu đề vi/en) để chọn khi chạy simulator | xong |
| POST | `/api/sim/run` | admin | body `{scenario, n_bots?, seed?, sec_per_sim_hour=10, pair_id?}` → `{run_id, news_ids}`: sinh bản vi + en, lượt chia sẻ hiện dần theo đồng hồ | xong |
| POST | `/api/sim/reset` | admin | xoá mọi tin do simulator sinh, giữ 60 tin nạp sẵn → `{removed}` | xong |
| POST | `/api/sim/bots/campaign` | admin | body `{n_new_bots=20, seed?, sec_per_sim_hour=10, pair_id?}`: tạo tài khoản bot mới, bot đầu đăng tin giả (vi + en), các bot còn lại chia sẻ ồ ạt → `{run_id, news_ids, bots}` | xong |
| POST | `/api/sim/score/title` | admin | chấm tiêu đề bằng model E9 (e5 + profile) | chưa làm (S-5) |

Mã lỗi: `401` chưa đăng nhập, `403` sai vai trò, `404` dataset/gid/bảng/hình không có, `422`
tham số sai, `503` model, model card hoặc database mô phỏng chưa có.

## Chế độ Sandbox

Dữ liệu: `artifacts/sim/{users,follows,news,shares}.csv`, sinh bằng
`tools/sim/gen_propagraph_sim.py --seed 42`. Khi khởi động, backend tạo bảng trong Postgres
(`DATABASE_URL`) và nạp các CSV nếu bảng `users` còn trống (`SIM_AUTOSEED=1`).

- Đồng hồ: tin nạp sẵn hiện đủ cây. Tin do `/sim/run` sinh có `elapsed_h = (bây giờ − lúc
  chạy) / sec_per_sim_hour`; chỉ lượt chia sẻ có `t_h ≤ elapsed_h` được tính.
- Đặc trưng: 10 cột hồ sơ thô được ánh xạ phân vị về phân bố user của
  `graphs/<SIM_MODEL>_demo.pt` (`services/sim.py`), rồi qua `graph_ops.prepare` như Replay.
- Model: `SIM_MODEL` (mặc định `gossipcop_profile`). Bộ mô phỏng không có embedding bert.
- `prob_fake` ở đây chỉ minh họa luồng hoạt động. Số liệu của đồ án lấy từ Replay và notebook.

## Tóm tắt đồ thị

`GraphSummary`: `gid, news_id, title, label, n_nodes, depth, span_h, growth`.

- `depth`: độ sâu lớn nhất; `span_h`: `t_rel_h` lớn nhất (giờ).
- `growth[i]`: số node nhìn thấy tại mốc thứ `i` của timeline (gốc luôn tính), dùng cho
  sparkline ở Explorer.
- `label`: nếu `samples` lưu số và model card có `label_map` thì đổi sang chữ; ngược lại giữ
  nguyên giá trị trong file.

## Định dạng `samples/<dataset>.json`

Notebook §10 xuất theo định dạng này (đề xuất, chờ nhóm xác nhận: `open_questions.md` #7):

```json
{
  "dataset": "gossipcop",
  "graphs": [
    {
      "gid": 0,
      "news_id": "gossipcop-123456",
      "title": "Tiêu đề bản tin",
      "label": 1,
      "nodes": [
        { "id": 0, "depth": 0, "t_rel_h": 0.0 },
        { "id": 1, "depth": 1, "t_rel_h": 0.42 }
      ],
      "edges": [[0, 1]]
    }
  ]
}
```

- Chấp nhận cả danh sách đồ thị trực tiếp (không có object bọc ngoài).
- `nodes[].t_rel_h`: giờ kể từ bài gốc; `null` nếu không rõ (node đó chỉ hiện ở mốc "toàn
  bộ"). Nút gốc có `depth = 0`.
- `edges`: cặp `[cha, con]`; node không có cha được treo vào gốc khi vẽ.
- Khoá `"synthetic": true` ở cấp ngoài cùng đánh dấu dữ liệu giả
  (`tools/make_dev_artifacts.py`); giao diện hiện cảnh báo. Bản export thật không có khoá này.

## Nhóm bảng kết quả

Theo tên file trong `tables/` (`services/results.py`):

| Tên | Nhóm | Trang |
| --- | --- | --- |
| bắt đầu bằng `E` + số (`E0_…`, `E3_…`) | `experiment` | Kết quả |
| `results` (`results.csv`) | `summary` | Kết quả |
| `graph_meta` | `meta` | không hiển thị |
| còn lại | `reliability` | Độ tin cậy dữ liệu |

## Cổng mạng xã hội mô phỏng (`/api/social`)

Thành viên đăng ký và đăng nhập riêng (cookie `propagraph_member`), không dùng tài khoản
console. Response không có loại tài khoản (bot, báo…) và nhãn thật/giả.

| Method | Path | Quyền | Mô tả |
| --- | --- | --- | --- |
| POST | `/api/social/register` | công khai | `{username (3–20, chữ/số/_), password (≥ 6), display_name, lang}` → 201, đặt cookie; 409 khi trùng tên hoặc trùng handle có sẵn |
| POST | `/api/social/login`, `/logout`; GET `/me` | công khai | đăng nhập, đăng xuất, thành viên hiện tại (`profile = null` khi chưa đăng nhập) |
| GET | `/api/social/timeline?tab=for_you\|following&lang=` | thành viên | bài mới nhất trước; `following`: bài do người mình theo dõi đăng hoặc chia sẻ lại |
| GET | `/api/social/posts/{id}` | thành viên | bài + danh sách chia sẻ lại (người chia sẻ, chia sẻ từ ai, sau bao lâu) |
| GET | `/api/social/users/{handle}` | thành viên | hồ sơ + bài đã đăng hoặc chia sẻ |
| GET | `/api/social/sidebar` | thành viên | bài đang lan nhiều nhất, gợi ý theo dõi |
| POST | `/api/social/posts` | thành viên | `{text ≤ 280, lang}`: bài mới, `label = "unlabeled"` |
| POST | `/api/social/posts/{id}/like`, `/repost` | thành viên | bật/tắt → `{on, count}`. Chia sẻ lại thêm một node vào cây (cha = người mình theo dõi đã chia sẻ sớm nhất, không có thì là người đăng); 409 khi chia sẻ bài của mình hoặc bỏ chia sẻ khi đã có người chia sẻ tiếp |
| POST | `/api/social/users/{user_id}/follow` | thành viên | bật/tắt theo dõi → `{on, count}` |

## Console quản trị (`/api/admin/*`, chỉ `admin`)

| Method | Path | Mô tả |
| --- | --- | --- |
| GET | `/api/admin/moderation?status=&origin=&risk=&q=&sort=&limit=` | mọi bài trong mạng mô phỏng: tác giả (kèm loại, đã khoá chưa), nguồn (`member`/`bot`/`sim`), nhãn mô phỏng, số chia sẻ lại, `prob_fake` trên cây đã hiện, `status` (`unreviewed`/`approved`/`rejected`), ghi chú; `counts` theo trạng thái và số bài rủi ro cao |
| POST | `/api/admin/moderation/{news_id}` | `{decision: approve\|reject\|reset, note?}`. `rejected`: bài bị ẩn khỏi `/api/social/*` (404 khi mở) |
| GET | `/api/admin/users?kind=&banned=&q=&limit=` | mọi tài khoản: loại, tên đăng nhập (thành viên), người theo dõi, số bài, số chia sẻ lại, đã khoá chưa; `counts` theo loại |
| POST | `/api/admin/users/{user_id}/ban` | `{banned}`. Tài khoản bị khoá: đăng nhập cổng trả 403, mọi thao tác thành viên 403, bài bị ẩn khỏi mạng xã hội |
| GET | `/api/admin/sim-status` | database mô phỏng: kết nối, địa chỉ (không kèm mật khẩu), model chấm điểm, số dòng các bảng |

Bài trên `/api/social/*` có thêm `flagged`: cảnh báo "lan truyền bất thường" khi cây đã hiện có ít
nhất 5 node và điểm model trên 0,7 (`docs/open_questions.md` #15). Cổng chỉ nhận cờ, không nhận điểm.

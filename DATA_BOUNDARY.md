# PropaGraph — ranh giới dữ liệu, phạm vi và số liệu

Trạng thái: tài liệu gốc cho mọi thay đổi chạm tới artifacts, số liệu, API hay trang giao diện
(12/11/2026). Khi tài liệu khác mâu thuẫn với file này hoặc README, sửa tài liệu kia và ghi
vào `docs/open_questions.md` nếu chưa rõ bên nào đúng.

```text
Colab notebook ──(§10 xuất)──► Drive export/ ──(copy tay)──► artifacts/  (read-only)
                                                                │
                              backend registry (nạp 1 lần) ◄────┘
                                │  /api/*  REST/JSON
                              frontend (React) ◄┘
```

Không có mũi tên nào đi ngược từ backend hay frontend về `artifacts/` hoặc notebook.

## 1. Các vùng dữ liệu và chủ sở hữu

| Vùng | Lưu ở | Ghi bởi (duy nhất) | Nguồn sự thật? | Sinh lại được? |
| --- | --- | --- | --- | --- |
| Thực nghiệm | `notebooks/DACN2_v2.ipynb` | Nhóm, trên Colab | Có: nguồn của mọi số liệu | — |
| Export | Drive `VKU-Study/DACN2/v2/export/` | Notebook §10 | Có, bản phát hành của notebook | Có: chạy lại notebook |
| Artifacts | `artifacts/` (không commit) | Người copy tay từ Drive | Không: bản sao của export | Có: copy lại |
| Bộ nhớ backend | `app.state.registry` | `core/registry.py` lúc khởi động | Không: dẫn xuất | Có: khởi động lại |
| Giao diện | trình duyệt | — | Không | — |
| Diễn giải kết quả | `apps/frontend/src/content/results.md` | Nhóm (người), qua PR | Có: lời của nhóm | — |
| Mô phỏng (Sandbox) | `artifacts/sim/*.csv` → Postgres (`DATABASE_URL`) | Bộ sinh `tools/sim/`; backend ghi khi `POST /api/sim/run`, `/reset` | Không: dữ liệu hư cấu, chỉ để minh họa | Có: xoá volume `simdb` hoặc `/api/sim/reset` |

Quy tắc rút ra:

- Mã trong repo không ghi vào `artifacts/`. Sai số liệu thì sửa notebook và xuất lại.
- Database duy nhất là Postgres của chế độ Sandbox (quyết định 28/11, xem
  `docs/open_questions.md` #11). Nó chỉ chứa mạng xã hội mô phỏng, không chứa số liệu thực
  nghiệm hay tài khoản đăng nhập. Không có hàng đợi; cache trong RAM chỉ dẫn xuất từ artifacts.
- Điểm trên dữ liệu mô phỏng không được đưa vào báo cáo như kết quả. Mọi trang Sandbox gắn
  nhãn "MÔ PHỎNG".
- Diễn giải kết quả là lời của nhóm. Agent không viết, không sinh tự động.

## 2. Phạm vi sản phẩm

| Làm | Không làm |
| --- | --- |
| Duyệt cây lan truyền mẫu (200 đồ thị test / tập, cân bằng nhãn) của PolitiFact, GossipCop | Nhận URL, văn bản hay đồ thị tin tức mới |
| Hiển thị cây: bố cục cây/radial, màu theo thời gian, kích thước theo bậc | Huấn luyện hay tinh chỉnh model trong backend |
| Dự đoán thật/giả kèm xác suất bằng model GNN đã huấn luyện | Kiểm chứng tin tức thực tế |
| Mô phỏng phát hiện sớm theo mốc thời gian | Crawl Twitter hay tính lại đặc trưng user |
| Trang kết quả thực nghiệm và độ tin cậy dữ liệu, đọc từ artifacts | Tự tính, làm tròn lại hay "làm đẹp" số liệu notebook |
| Sandbox: mạng xã hội hư cấu Hải Lam (blog, cây lan truyền, simulator), chấm điểm bằng model profile | Đăng lên nền tảng thật, gọi API mạng xã hội ngoài, nhắc người hay tổ chức có thật |

Lý do không nhận tin mới: UPFD không có văn bản gốc, và đặc trưng user được tính từ lịch sử
tweet không còn crawl được.

## 3. Artifacts mong đợi

Kiểm tra bằng `python tools/check_artifacts.py`. Thiếu file bắt buộc là lỗi, không phải cảnh
báo.

| Đường dẫn | Bắt buộc | Dùng ở |
| --- | --- | --- |
| `models/gnn_model.py` | Có | `registry` (định nghĩa model, sinh tự động) |
| `models/model_card.json` | Có. Danh sách, mỗi mục một model: `dataset`, `feature`, `conv`, `file`, `in_dim`, `label_map` (giống nhau ở mọi mục), `torch`, `torch_geometric` | `/api/models`, `/api/health`, `label_map`, phiên bản |
| `models/golden_predictions.json` | Có | `tests/test_parity.py` |
| `models/<dataset>_<feature>_<conv>.pt` | Có, đúng file ghi ở mục `file` của model card cho mỗi cặp dataset × feature | `services/inference.py` |
| `graphs/<dataset>_<feature>_demo.pt` | Có, cho 2 dataset × 2 feature | `services/inference.py` |
| `samples/<dataset>.json` | Có, cho 2 dataset | `/api/datasets/{ds}/graphs*` |
| `tables/graph_meta.csv` | Có | metadata đồ thị |
| `tables/*.csv` | Có (ít nhất một) | `/api/results/tables` |
| `results.csv` | Có | trang Results |
| `figs/*.png` | Không (cảnh báo nếu trống) | `/api/results/figures` |
| `sim/{users,follows,news,shares}.csv` | Không (cảnh báo nếu thiếu) | seed database Sandbox |

Dataset: `politifact`, `gossipcop`. Feature: `profile`, `bert`.

## 4. API namespace

Mọi endpoint nằm dưới `/api`. Bảng đầy đủ ở docs/development.md §4; mỗi endpoint chỉ đọc.

| Được phép | Không được thêm |
| --- | --- |
| `GET /api/health`, `/api/models`, `/api/datasets*`, `/api/results*` | Endpoint nhận URL/văn bản tin tức |
| `POST /api/predict` trên `gid` có sẵn trong đồ thị demo | Endpoint huấn luyện, upload model hay upload đồ thị |
| `/api/auth/*`: đăng nhập hai tài khoản cấu hình (docs/accounts.md) | Bảng người dùng, đăng ký tài khoản, lưu mật khẩu vào file |
| `/api/admin/status`, `POST /api/admin/reload` (chỉ đọc lại artifacts) | Endpoint ghi vào `artifacts/` |
| `/api/admin/moderation`, `/users`, `/sim-status`: kiểm duyệt và khoá tài khoản trong database mô phỏng | Xoá dữ liệu artifacts; coi quyết định kiểm duyệt là kết luận kiểm chứng |
| `/api/sim/*`; `POST /api/sim/run`, `/reset`, `/bots/campaign` ghi vào database mô phỏng |
| `/api/social/*`: thành viên đăng ký, đăng bài ngắn, thích, chia sẻ lại, theo dõi trong mạng mô phỏng | Đăng lên nền tảng thật; dùng bài thành viên làm số liệu | Endpoint nhận nội dung tin do người dùng gõ (tin mới lấy nội dung từ tin mẫu cùng chủ đề) |

Định dạng `samples/<dataset>.json` và nhóm bảng kết quả: `docs/api.md`.

`POST /api/predict` là phép tính, không phải thao tác ghi. Nó chỉ nhận `{dataset, gid,
feature, cutoff_h}`; `gid` ngoài tập demo trả `404`.

## 5. Trang giao diện

| Route | Trang | Nguồn số liệu |
| --- | --- | --- |
| `/login` | Đăng nhập | `/api/auth/login` |
| `/` | Explorer | `/api/datasets/{ds}/graphs` |
| `/graphs/:ds/:gid` | GraphDetail | `/api/datasets/{ds}/graphs/{gid}`, `/timeline`, `/api/predict` |
| `/results` | Results | `/api/results/*` + diễn giải trong `content/results.md` |
| `/data-reliability` | DataReliability | phát hiện ở notebook §1 qua `/api/results/*` |
| `/about` | About | phương pháp, nhóm, miễn trừ (chuỗi i18n) |
| `/admin/system` | Trạng thái hệ thống (chỉ `admin`): artifacts, nạp lại, database mô phỏng | `/api/admin/status`, `/reload`, `/sim-status` |
| `/admin/models` | Model (chỉ `admin`): nguyên văn model card, tình trạng nạp | `/api/models`, `/api/health` |
| `/admin/moderation` | Kiểm duyệt bài đăng (chỉ `admin`): điểm model, đồng ý / từ chối | `/api/admin/moderation` |
| `/admin/users` | Người dùng (chỉ `admin`): mọi tài khoản mô phỏng, khoá / mở khoá | `/api/admin/users` |
| `/social/login` | Cổng mạng xã hội: đăng nhập / đăng ký thành viên | `/api/social/login`, `/register` |
| `/social` | Dòng thời gian kiểu X (Dành cho bạn / Đang theo dõi), soạn bài, thích, chia sẻ lại; không hiện nhãn | `/api/social/timeline`, `/sidebar` |
| `/social/p/:id`, `/social/u/:handle` | Bài + người chia sẻ lại; trang hồ sơ | `/api/social/posts/{id}`, `/users/{handle}` |
| `/botfarm` | Trại bot (trang độc lập, chỉ `admin`): tạo bot hàng loạt, nhật ký chia sẻ | `POST /api/sim/bots/campaign`, `/api/sim/news/{id}` |
| `/sandbox` | Tổng quan Sandbox (chỉ `admin`): tin xếp theo điểm rủi ro | `/api/sim/overview` |
| `/sandbox/news/:id` | Cây mô phỏng màu theo loại tài khoản, thanh trượt Δ giờ, mốc đính chính, điểm | `/api/sim/news/{id}/cascade`, `/timeline` |
| `/sandbox/news/:id/compare` | Bản vi và en của cùng câu chuyện, chung thanh trượt | `/api/sim/news/{id}/story`, `/cascade`, `/timeline` |
| `/sandbox/simulator` | Chọn kịch bản, chủ đề, số bot, tốc độ, seed; xoá tin đã sinh | `/api/sim/topics`, `POST /api/sim/run`, `/reset` |

Đổi route thì cập nhật bảng này và `apps/frontend/src/App.tsx`. Route `/sandbox*` hiện banner "MÔ PHỎNG"
(`components/Layout.tsx`); cổng `/social*` và `/botfarm` có nhãn MÔ PHỎNG và câu miễn trừ trong
layout riêng. `/blog*` cũ chuyển hướng sang `/social`.

Dữ liệu giả (`tools/make_dev_artifacts.py`, đánh dấu `"synthetic": true`) chỉ để làm giao
diện. Khi đang nạp dữ liệu giả, mọi trang hiện cảnh báo; không chụp màn hình hay lấy số từ đó
cho báo cáo.

## 6. Một con số được phép khẳng định gì

- Mọi số liệu là kết quả **trên tập test UPFD** (PolitiFact hoặc GossipCop), ghi rõ tập nào.
- Xác suất trên GraphDetail là đầu ra của model trên đồ thị demo, không phải "mức độ tin giả"
  của bài báo ngoài đời.
- PolitiFact có nhiễu thời gian (notebook §1); kết luận chính về phát hiện sớm dựa trên
  GossipCop. Giao diện và báo cáo không đảo thứ tự này.
- Không gộp số của paper UPFD (Dou et al., 2021) vào bảng như kết quả của đề tài; nếu so sánh,
  ghi nguồn.

## 7. Các điểm dễ hiểu sai và quyết định

| Điểm | Quyết định |
| --- | --- |
| `cutoff_h = null` | Dùng toàn bộ cây. |
| Mốc thời gian của timeline | Cố định `[0.5, 1, 3, 6, 12, 24, 72, 168, null]` (docs/development.md §4); một lần gọi cho cả thanh trượt. |
| User mất cha khi cắt thời gian | Nối lại vào gốc (`keep_nodes`), đúng như notebook. |
| Chỉ số node và thời gian | Chỉ số node không phải thứ tự thời gian; thời gian lấy từ `t_rel_h` / `rt`. |
| Nghĩa của lớp 0/1 | Theo `label_map` trong `model_card.json`, đã đối chiếu FakeNewsNet ở notebook §1.1. |
| Đặc trưng `x` | Lưu float16 trong `.pt`, đổi sang float32 trước khi suy luận. |
| Nhiều model `<conv>` cho cùng dataset × feature | Chưa chốt model nào được dùng: xem `docs/open_questions.md`. |

## 8. Tiêu chí nghiệm thu ranh giới

1. `tools/check_artifacts.py` báo lỗi rõ khi thiếu file hoặc lệch phiên bản.
2. Không file mã nào ghi vào `artifacts/`.
3. Không con số thực nghiệm nào xuất hiện trong mã nguồn hay chuỗi i18n.
4. Footer mọi trang có câu miễn trừ.
5. Không endpoint nào nhận dữ liệu tin tức mới. `POST /api/sim/run` chỉ nhận kịch bản, số bot,
   seed, tốc độ và mã chủ đề có sẵn.
6. `tests/test_parity.py` xanh trên artifacts hiện hành.

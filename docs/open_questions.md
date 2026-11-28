# Câu hỏi mở

Ghi câu hỏi ở đây thay vì tự quyết phạm vi (`AGENTS.md` quy tắc 12). Trả lời xong thì ghi
quyết định, ngày, người quyết định và cập nhật tài liệu liên quan.

| # | Câu hỏi | Ảnh hưởng | Tạm thời | Trạng thái |
|---|---|---|---|---|
| 1 | Notebook chưa có trong repo. Có commit bản không output vào `notebooks/` không? | Port 1:1 `graph_ops` (P1-1) | `notebooks/DACN2_v2.ipynb` chỉ giữ trên máy, bị `.gitignore`; `graph_ops.py` port từ §3 | Đã chốt 12/11: không commit notebook (nhóm) |
| 2 | `model_card.json` ghi phiên bản torch / torch_geometric ở khoá nào? | `check_artifacts.py` so phiên bản | Notebook §10: `torch`, `torch_geometric` ở cấp ngoài của từng mục trong danh sách | Đã chốt 12/11 theo export |
| 3 | So phiên bản: khớp đúng `2.x.y` hay bỏ hậu tố build (`+cpu`, `+cu121`)? | Chạy CPU với model huấn luyện trên GPU Colab | Bỏ hậu tố build, so phần còn lại | Mở |
| 4 | Một cặp dataset × feature có nhiều file `<conv>.pt` (E0 có 4 GNN). API `/api/predict` dùng model nào? | `inference.py`, trường `model` trong response | Notebook §10 chỉ xuất GNN có F1 trung bình E0 cao nhất cho mỗi cặp (seed 0), ghi ở mục `file` của model card | Đã chốt 12/11 theo export |
| 5 | `results.csv` và `tables/*.csv` khác nhau thế nào (bảng tổng hay bảng E0)? | Trang Results (P2-1, P4-1) | Đọc cả hai, không gộp | Mở |
| 6 | Đề cương (DCCT) mô tả phát hiện sớm **theo độ sâu quan sát d** (cắt cây bằng BFS), còn docs/development.md §4–5 (chốt trong báo cáo tiến độ) dùng **theo thời gian** (giờ). Hệ thống minh họa theo cách nào, hay cả hai? | Thanh trượt, API timeline, trang Results (E3) | Theo docs/development.md: thời gian `[0.5 … 168, null]` giờ | Mở |
| 7 | Định dạng `samples/<dataset>.json` notebook xuất ra (khoá `nodes`, `edges`, `t_rel_h`, `label` là số hay chữ)? | `services/samples.py`, Explorer, GraphDetail | Danh sách trực tiếp; `label` là chữ (`fake`/`real`); khớp `docs/api.md` | Đã chốt 12/11 theo export |
| 8 | Hệ thống có cần đăng nhập không, và vai trò `user` khác khách thế nào? | Toàn bộ API trừ `/api/health` | Đã làm theo yêu cầu 12/11: hai tài khoản `admin` / `user` (`docs/accounts.md`); bắt buộc đăng nhập, `AUTH_REQUIRED=0` để tắt khi demo công khai | Mở |
| 9 | Tên file bảng trong `tables/`: bảng thực nghiệm có bắt đầu bằng `E0`…`E6` không, bảng độ tin cậy dữ liệu tên gì? | Chia bảng giữa trang Results và DataReliability | Theo export thật: `E<số>_*` → thực nghiệm; `results`, `ALL_*` → tổng hợp (cùng lên Results); `reliability_*` và còn lại (trừ `graph_meta`) → DataReliability | Đã chốt 12/11 theo export |
| 11 | Database cho chế độ Sandbox: SQLite trong `propagraph_sim` hay Postgres? | `services/sim_db.py`, Docker | Postgres 16 chạy bằng `python tools/run.py db` (Windows: docker trong WSL), seed từ `artifacts/sim/*.csv`; test dùng SQLite tạm | Đã chốt 28/11 (Dương) |
| 12 | Model E9 (profile + title, e5) chưa có trong `export/`, chỉ có checkpoint huấn luyện trên Drive. Ghép embedding tiêu đề vào node nào, chọn seed/conv nào? | `POST /api/sim/score/title` (S-5) | Chưa làm; so sánh vi/en dùng model profile trên hai cây | Mở |
| 13 | Ánh xạ phân vị khi nhiều user có cùng giá trị (vd. `verified = 0`): plan dùng `argsort().argsort()` nên các user bằng nhau nhận giá trị UPFD khác nhau | Điểm Sandbox | Dùng hạng trung bình: cùng giá trị thô thì cùng giá trị UPFD (`services/sim.py`) | Mở |
| 14 | Cổng blog có đăng ký/đăng nhập như mạng xã hội thật, thành viên được đăng bài? Trái quy tắc cũ (không bảng người dùng, không nhận văn bản tin mới) | `services/social.py`, `accounts.md`, DATA_BOUNDARY | Có: bảng `accounts` (scrypt) trong database mô phỏng; bài thành viên `label = "unlabeled"`, chỉ là dữ liệu mô phỏng, không dùng cho số liệu | Đã chốt 28/11 (Dương) |
| 15 | Ngưỡng hiện cảnh báo vàng "lan truyền bất thường" trên cổng mạng xã hội | `services/social.py` (`RISK_FLAG`, `FLAG_MIN_NODES`) | Điểm model > 0,7 và cây ≥ 5 node; với ngưỡng 0,5 khoảng một nửa số bài bị gắn cờ, kể cả bài một node | Mở |
| 10 | `t_rel_h` trong samples và `rt` trong đồ thị `.pt` có cùng đơn vị (giờ) và cùng gốc thời gian không? | Số node hiển thị theo mốc phải khớp số node model thấy khi suy luận | Cùng công thức ở notebook §3/§10; `test_parity.py` kiểm tra số node khớp trên 240 ca golden | Đã kiểm 12/11 |

# PropaGraph: phát hiện tin giả dựa trên đồ thị lan truyền

> Đồ án chuyên ngành 2 · Lớp 23GITB · Trường ĐH CNTT và Truyền thông Việt - Hàn
> GVHD: PGS.TS. Nguyễn Thanh Bình · Nhóm: Trần Thị Thùy Dương · Lê Thái Lâm · Phạm Lan Nhi

PropaGraph là hệ thống minh họa cho đề tài *"Phát hiện tin giả dựa trên đồ thị lan truyền bằng
mạng nơ-ron đồ thị"*. Thay vì đọc nội dung bản tin, hệ thống nhìn vào **cách bản tin lan
truyền**: ai chia sẻ, chia sẻ lại từ ai, vào lúc nào. Mô hình GNN đọc cả cây lan truyền và đưa ra
xác suất tin giả, kể cả khi mới thấy vài giờ đầu của cây.

Hệ thống có hai phần:

- **Nghiên cứu (dữ liệu thật UPFD):** duyệt cây lan truyền, mô phỏng phát hiện sớm bằng thanh
  thời gian, xem kết quả thực nghiệm. Đây là phần chứng minh đề tài.
- **Mô phỏng (thành phố hư cấu Hải Lam):** một mạng xã hội nhỏ tên MyCity, một trang tạo bot
  phát tán tin giả, và console quản trị để theo dõi, chấm điểm, kiểm duyệt. Phần này cho thấy hệ
  thống vận hành ra sao khi một tin đang lan.

![Chi tiết một cây lan truyền GossipCop: cây radial màu theo thời điểm chia sẻ, thanh thời gian dừng ở 6 giờ, xác suất tin giả và đường xác suất theo thời gian](docs/images/replay-graph-detail.jpg)

## Mục lục

- [Bài toán và cách tiếp cận](#bài-toán-và-cách-tiếp-cận)
- [Phần nghiên cứu: dữ liệu UPFD](#phần-nghiên-cứu-dữ-liệu-upfd)
- [Phần mô phỏng: mạng xã hội MyCity](#phần-mô-phỏng-mạng-xã-hội-mycity)
- [Console quản trị](#console-quản-trị)
- [Kiến trúc](#kiến-trúc)
- [Chạy thử](#chạy-thử)
- [Kiểm thử và chất lượng](#kiểm-thử-và-chất-lượng)
- [Phạm vi và giới hạn](#phạm-vi-và-giới-hạn)
- [Cấu trúc repo và tài liệu](#cấu-trúc-repo-và-tài-liệu)
- [Nguồn dữ liệu và trích dẫn](#nguồn-dữ-liệu-và-trích-dẫn)

## Bài toán và cách tiếp cận

Mỗi bản tin trong bộ dữ liệu **UPFD** (PolitiFact và GossipCop) là một cây lan truyền trên
Twitter. Nút gốc là bản tin, các nút còn lại là người dùng đã chia sẻ, cạnh nối người chia sẻ với
nguồn họ chia sẻ lại. Mỗi nút mang một vector đặc trưng người dùng:

- `profile`: 10 thuộc tính hồ sơ (số người theo dõi, tuổi tài khoản, đã xác minh hay chưa…);
- `bert`: biểu diễn 768 chiều từ lịch sử bài đăng của người dùng.

Bài toán là **phân loại đồ thị**: gán cả cây nhãn *thật* hoặc *giả*. Đề tài trả lời ba câu hỏi:

1. Cấu trúc lan truyền đóng góp bao nhiêu so với đặc trưng người dùng?
2. Loại đặc trưng và kiến trúc GNN nào quan trọng nhất?
3. Phát hiện sớm được đến mức nào khi chỉ thấy một phần cây?

Thực nghiệm chạy trong notebook trên Google Colab, so sánh bốn kiến trúc GNN (GCN, GAT, GraphSAGE,
GIN) với các baseline không dùng đồ thị:

| Mã | Nội dung |
| --- | --- |
| E0 | 4 GNN × các loại đặc trưng, so với baseline |
| E1 | Ablation cấu trúc cạnh: cây thật, hình sao, cây ngẫu nhiên, không cạnh |
| E2 | Vai trò của đặc trưng nút gốc |
| E3 | Phát hiện sớm: cắt cây theo thời gian quan sát |
| E4 | Biến thể GNN+ thêm đặc trưng cấu trúc và động học |
| E5 | Stratified k-fold trên PolitiFact |
| E6 | Kiểm định bootstrap và phân tích lỗi |

Số liệu từng thí nghiệm hiển thị trên trang **Kết quả** của hệ thống, đọc thẳng từ bảng notebook
xuất ra, và trình bày trong báo cáo đồ án. README không chép lại số liệu để không lệch với nguồn.

## Phần nghiên cứu: dữ liệu UPFD

Hệ thống chạy đúng các model notebook đã huấn luyện, trên 200 cây lan truyền của tập test mỗi bộ
dữ liệu (cân bằng nhãn). Với mỗi cặp bộ dữ liệu × đặc trưng, hệ thống dùng GNN có F1 trung bình
cao nhất ở E0.

**Phát hiện sớm.** Kéo thanh *Quan sát đến* qua các mốc 30 phút, 1 giờ, 3 giờ… 7 ngày, toàn bộ.
Ở mốc *t* giờ, hệ thống giữ nút gốc và những người chia sẻ trong *t* giờ đầu; người nào có nút cha
chưa xuất hiện thì nối thẳng vào gốc. Cây sau khi cắt được chuyển thành đồ thị vô hướng rồi đưa
vào model. Quy tắc này giống hệt notebook, và một bộ kiểm thử tự động so xác suất của hệ thống với
xác suất notebook tính sẵn, sai số cho phép ≤ 10⁻⁴.

| Danh sách cây lan truyền | Độ tin cậy dữ liệu |
| --- | --- |
| ![Danh sách 200 cây GossipCop với bộ lọc nhãn, số node, tìm theo tiêu đề và sparkline tăng trưởng](docs/images/replay-explorer.jpg) | ![Trang độ tin cậy dữ liệu: quy ước nhãn, thứ tự node, nhiễu thời gian ở PolitiFact](docs/images/replay-data-reliability.jpg) |

Trang **Độ tin cậy dữ liệu** ghi những điểm cần biết về UPFD trước khi đọc kết quả. Chỉ số nút
không phải thứ tự thời gian. PolitiFact có nhiễu thời gian, nên kết luận chính về phát hiện sớm
dựa trên GossipCop. Ngoài ra còn có tiêu đề trùng và nút gốc trùng người dùng.

## Phần mô phỏng: mạng xã hội MyCity

UPFD là dữ liệu đã đóng, nên không cho thấy được hệ thống phản ứng khi một tin đang lan. Nhóm dựng
một mạng xã hội hư cấu ở thành phố **Hải Lam**: 300 tài khoản (báo, influencer, người thường,
kiểm chứng viên, bot), 60 tin song ngữ Việt–Anh theo 6 kịch bản lan truyền, chạy trên Postgres.
Mọi trang mô phỏng đều gắn nhãn **MÔ PHỎNG**. Điểm số ở đây chỉ minh họa luồng hoạt động, không
phải kết quả đánh giá (xem [Phạm vi và giới hạn](#phạm-vi-và-giới-hạn)).

### MyCity: cổng mạng xã hội

Người dùng đăng ký, đăng nhập, đăng bài, thích, chia sẻ lại và theo dõi như một mạng xã hội bình
thường, giao diện theo phong cách X, có chế độ sáng và tối. Mỗi lượt chia sẻ lại thêm một nút vào
cây lan truyền của bài, nên điểm rủi ro được tính lại ngay. Khi cây đã lan và model thấy dấu hiệu
bất thường, bài hiện **cảnh báo vàng**. Cổng không bao giờ hiện nhãn thật/giả hay loại tài khoản.

| Dòng thời gian | Bài bị cảnh báo và người đã chia sẻ lại |
| --- | --- |
| ![Dòng thời gian MyCity: ô soạn bài, bài của thành viên, bài của bot có cảnh báo vàng, cột xu hướng và gợi ý theo dõi](docs/images/mycity-home.jpg) | ![Một bài của bot với cảnh báo lan truyền bất thường và danh sách bot chia sẻ lại trong vài phút đầu](docs/images/mycity-post-warning.jpg) |

| Chế độ tối | Đăng nhập | Điện thoại |
| --- | --- | --- |
| ![MyCity ở chế độ tối](docs/images/mycity-home-dark.jpg) | ![Trang đăng nhập và tạo tài khoản MyCity](docs/images/mycity-login.jpg) | ![MyCity trên màn hình điện thoại, thanh điều hướng dưới cùng](docs/images/mycity-mobile.jpg) |

### Trại bot

Trang riêng cho quản trị viên: tạo hàng loạt tài khoản bot mới. Bot đầu tiên đăng một tin giả
bằng cả hai ngôn ngữ, các bot còn lại chia sẻ ồ ạt trong vài phút đầu. Nhật ký hiện từng lượt chia
sẻ theo đồng hồ mô phỏng, kể cả người thật bị cuốn theo.

![Trại bot: 20 bot vừa tạo, nhật ký chia sẻ trực tiếp, số người thật bị cuốn theo](docs/images/botfarm.jpg)

### Theo dõi lan truyền

Cây của một tin mô phỏng, màu theo loại tài khoản (viền đậm là tài khoản đăng). Thanh thời gian
chạy từ 30 phút tới 24 giờ, có mốc kiểm chứng viên đính chính; cây lớn dần khi tin đang phát. Trang
so sánh đặt bản tiếng Việt và tiếng Anh của cùng một câu chuyện cạnh nhau, chung một thanh trượt.

| Cây lan truyền của chiến dịch bot | So sánh bản vi và en |
| --- | --- |
| ![Cây hình sao của chiến dịch bot: bot đỏ nối thẳng vào gốc, gauge xác suất, đường xác suất theo thời gian](docs/images/sandbox-cascade.jpg) | ![Hai cây của cùng một câu chuyện bằng tiếng Việt và tiếng Anh, chung thanh trượt thời gian](docs/images/sandbox-compare.jpg) |

## Console quản trị

Console có thanh bên chia theo nhóm: Nghiên cứu (UPFD), Mô phỏng, Quản trị. Tài khoản `user` xem
được phần nghiên cứu; tài khoản `admin` dùng được mọi trang.

| Trang | Việc làm được |
| --- | --- |
| Kiểm duyệt bài đăng | Mọi bài trong mạng mô phỏng kèm điểm model, nguồn bài, nhãn mô phỏng. Đồng ý, từ chối (bài biến mất khỏi MyCity), đưa về chưa duyệt, có ghi chú |
| Người dùng | Mọi tài khoản, lọc theo loại và trạng thái. Khoá tài khoản thì không đăng nhập được và bài bị ẩn |
| Model | Nguyên văn `model_card.json` notebook xuất, kèm tình trạng nạp |
| Trạng thái hệ thống | Artifacts đã nạp (nạp lại được không cần khởi động lại), database mô phỏng, số dòng từng bảng |
| Theo dõi lan truyền, Simulator | Danh sách tin xếp theo điểm rủi ro; chạy một kịch bản với chủ đề, số bot, tốc độ, seed tuỳ chọn |

| Kiểm duyệt bài đăng | Quản lý người dùng |
| --- | --- |
| ![Kiểm duyệt: số bài chưa duyệt, đồng ý, từ chối, rủi ro cao; mỗi bài có thanh điểm, nhãn mô phỏng và nút đồng ý, từ chối](docs/images/console-moderation.jpg) | ![Quản lý người dùng lọc theo bot: số người theo dõi, số bài, chia sẻ lại, nút khoá](docs/images/console-users.jpg) |

| Theo dõi lan truyền | Trạng thái hệ thống |
| --- | --- |
| ![Tổng quan mô phỏng: số tin, tin đang lan, tin rủi ro cao và bảng xếp theo điểm](docs/images/sandbox-overview.jpg) | ![Trạng thái hệ thống: artifacts, model đã nạp, database mô phỏng](docs/images/console-system.jpg) |

## Kiến trúc

```mermaid
flowchart LR
    NB["Notebook (Colab)<br/>huấn luyện, E0–E6"] -- xuất --> AR["artifacts/<br/>model, đồ thị, bảng, hình<br/>(chỉ đọc)"]
    SIM["tools/sim<br/>bộ sinh dữ liệu Hải Lam"] -- CSV --> AR
    AR -- "nạp một lần" --> BE["Backend FastAPI<br/>PyTorch Geometric (CPU)"]
    AR -- "seed khi bảng trống" --> PG[("Postgres<br/>mạng xã hội mô phỏng")]
    PG <--> BE
    BE -- "REST /api/*" --> FE["Frontend React + TypeScript"]
    FE --> C["Console quản trị"]
    FE --> M["MyCity /social"]
    FE --> B["Trại bot /botfarm"]
```

- Dữ liệu chỉ đi một chiều từ notebook tới giao diện. Backend không ghi vào `artifacts/`; frontend
  chỉ gọi API và không chứa số liệu viết tay.
- Phần nghiên cứu không dùng database: đồ thị và model nạp vào RAM một lần khi khởi động. Chỉ phần
  mô phỏng cần ghi (bài mới, lượt chia sẻ, kiểm duyệt), nên có Postgres riêng.
- Ở phần mô phỏng, hồ sơ người dùng Hải Lam được ánh xạ phân vị về phân bố người dùng UPFD rồi
  chấm bằng model `profile`.

| Thành phần | Công nghệ |
| --- | --- |
| Thực nghiệm | Google Colab, PyTorch, PyTorch Geometric |
| Backend | Python 3.11, FastAPI, pydantic, SQLAlchemy, psycopg, torch + torch_geometric bản CPU |
| Database mô phỏng | PostgreSQL 16 (Docker); test dùng SQLite |
| Frontend | React 18, TypeScript, Vite, react-router, i18next (vi/en), d3-hierarchy, lucide-react; font tự host, không CDN |
| Đóng gói | Docker Compose: `db`, `backend`, `frontend` (nginx) |

Chi tiết: [`docs/architecture.md`](docs/architecture.md), API: [`docs/api.md`](docs/api.md).

## Chạy thử

Cần Docker (Windows: Docker trong WSL hoặc Docker Desktop). Máy chỉ cần CPU, không cần GPU.

**Dữ liệu (`artifacts/`) không nằm trong repo.** Thư mục này chứa model đã huấn luyện, đồ thị demo,
bảng kết quả và dữ liệu mô phỏng. Thầy cô hoặc người cần chạy với dữ liệu thật vui lòng liên hệ
nhóm; cách đặt thư mục ở [`tools/fetch_artifacts.md`](tools/fetch_artifacts.md). Chưa có artifacts
vẫn xem được giao diện bằng dữ liệu giả (xem phần chạy để phát triển); khi đó giao diện hiện cảnh
báo "dữ liệu giả".

### Cách nhanh: Docker

```bash
cp .env.example .env      # rồi điền các giá trị <...>: mật khẩu, AUTH_SECRET
docker compose --env-file .env -f infra/docker-compose.yml up -d --build
```

| Địa chỉ | Nội dung |
| --- | --- |
| `http://localhost:8080` | Console quản trị (đăng nhập tài khoản ở [`docs/accounts.md`](docs/accounts.md)) |
| `http://localhost:8080/social` | MyCity: tự tạo tài khoản thành viên |
| `http://localhost:8080/botfarm` | Trại bot (cần đăng nhập console bằng `admin`) |

Lần đầu khởi động, backend tự tạo bảng và nạp dữ liệu mô phỏng từ `artifacts/sim/*.csv`.

### Chạy để phát triển

Cần Python 3.11, Node.js 22.

```bash
python tools/run.py setup        # .venv, thư viện backend, npm install, pre-commit
cp .env.example .env
.venv/Scripts/python -m pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu   # Linux/macOS: .venv/bin/python
.venv/Scripts/python -m pip install -e "apps/backend[ml]"
python tools/check_artifacts.py  # kiểm tra artifacts đủ file, đúng phiên bản
# chưa có artifacts: python tools/run.py devdata, rồi đặt ARTIFACTS_DIR=.cache/dev-artifacts trong .env

python tools/run.py db           # Postgres mô phỏng (Windows: gọi docker trong WSL), cổng 5433
python tools/run.py dev          # backend  http://localhost:8000  (tài liệu API: /docs)
cd apps/frontend && npm run dev  # frontend http://localhost:5173
```

## Kiểm thử và chất lượng

```bash
python tools/run.py test   # pytest backend
python tools/run.py lint   # ruff, black, eslint, prettier
python tools/run.py web    # typecheck + build frontend
```

- 71 test backend: API, đăng nhập và phân quyền, phép cắt cây, chế độ mô phỏng, mạng xã hội,
  kiểm duyệt, khoá tài khoản.
- **Parity test** so xác suất của hệ thống với `golden_predictions.json` notebook xuất ra, sai
  số ≤ 10⁻⁴; test tự bỏ qua khi máy không có artifacts.
- CI trên GitHub Actions chạy lint, test (Python 3.10 và 3.11), build frontend, kiểm tra
  docker-compose và quy ước tên nhánh, commit.
- Giao diện đã kiểm tra thủ công trên Edge ở cỡ desktop và điện thoại, sáng và tối, qua stack
  Docker.

## Phạm vi và giới hạn

- Phần nghiên cứu **chỉ suy luận** trên đồ thị test có sẵn của UPFD. Hệ thống không huấn luyện
  lại model và không nhận URL hay văn bản tin tức ngoài đời: UPFD không công bố văn bản gốc, và
  đặc trưng người dùng tính từ lịch sử tweet không còn thu thập lại được.
- **Điểm ở phần mô phỏng chỉ để minh họa.** Model học trên người dùng Twitter của UPFD không chuyển
  được sang hồ sơ do nhóm tự sinh, kể cả khi đã ánh xạ phân vị: có tin thật bị chấm cao và tin giả
  bị chấm thấp. Mọi số liệu của đề tài lấy từ phần nghiên cứu và notebook.
- Mốc đính chính của kiểm chứng viên "Kiểm Chứng Hải Lam" là kịch bản dựng sẵn của bộ sinh dữ liệu
  (3 đến 12 giờ sau khi tin giả được đăng), không phải kết luận của người hay của model.
- Thành phố, thương hiệu, tài khoản và tin tức ở phần mô phỏng đều hư cấu; bot chỉ ghi vào database
  cục bộ, không gọi mạng xã hội thật.
- Đây **không phải công cụ kiểm chứng thông tin**. Mọi trang đều ghi: *"Hệ thống minh họa cho đồ
  án học thuật, chỉ chạy trên dữ liệu UPFD đã công bố. Kết quả không phải là kết luận kiểm chứng
  thông tin."*

## Cấu trúc repo và tài liệu

```text
apps/backend/    API FastAPI: nạp artifacts, cắt cây, suy luận, kết quả, mô phỏng, mạng xã hội, console
apps/frontend/   React + TypeScript: console (src/pages), MyCity (src/social), Trại bot
infra/           docker-compose: db, backend, frontend
tools/           cài đặt, chạy, kiểm tra artifacts, sinh dữ liệu giả, bộ sinh dữ liệu mô phỏng
docs/            kiến trúc, API, tài khoản, đặc tả, câu hỏi mở, kịch bản bảo vệ
artifacts/       (không có trong repo) model, đồ thị, bảng, hình, dữ liệu mô phỏng
notebooks/       (không có trong repo) notebook huấn luyện và thực nghiệm, chạy trên Colab
```

| Tài liệu | Nội dung |
| --- | --- |
| [`docs/architecture.md`](docs/architecture.md) | Kiến trúc, luồng dữ liệu, cấu trúc mã |
| [`docs/api.md`](docs/api.md) | Endpoint, mã lỗi, định dạng dữ liệu |
| [`docs/accounts.md`](docs/accounts.md) | Tài khoản thử, thành viên MyCity, phân quyền |
| [`DATA_BOUNDARY.md`](DATA_BOUNDARY.md) | Ranh giới dữ liệu: số liệu nào được hiển thị, lấy từ đâu |
| [`docs/open_questions.md`](docs/open_questions.md) | Các quyết định phạm vi và câu hỏi còn mở |
| [`docs/development.md`](docs/development.md) | Đặc tả, kế hoạch và tiến độ (tài liệu nội bộ của nhóm) |
| [`docs/report/kich-ban-bao-ve.md`](docs/report/kich-ban-bao-ve.md) | Kịch bản trình bày và demo bảo vệ |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Quy ước nhánh, commit, pull request |

Notebook huấn luyện và thực nghiệm được nhóm giữ riêng, không công bố trong repo này.

## Nguồn dữ liệu và trích dẫn

- **UPFD:** Y. Dou, K. Shu, C. Xia, P. S. Yu, L. Sun. *User Preference-aware Fake News
  Detection*. SIGIR 2021. [github.com/safe-graph/GNN-FakeNews](https://github.com/safe-graph/GNN-FakeNews)
- **FakeNewsNet:** K. Shu, D. Mahudeswaran, S. Wang, D. Lee, H. Liu. *FakeNewsNet: A Data
  Repository with News Content, Social Context, and Spatiotemporal Information for Studying Fake
  News on Social Media*. Big Data, 2020. [github.com/KaiDMML/FakeNewsNet](https://github.com/KaiDMML/FakeNewsNet)
- **PyTorch Geometric:** `torch_geometric.datasets.UPFD`.

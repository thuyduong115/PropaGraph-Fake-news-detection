# Tài khoản thử

Hệ thống có hai tài khoản cấu hình bằng biến môi trường. Không có bảng người dùng (database
Postgres chỉ chứa mạng xã hội mô phỏng của chế độ Sandbox, không chứa tài khoản đăng nhập); phiên đăng nhập là cookie httpOnly ký HMAC (`apps/backend/app/core/auth.py`).

## Tài khoản mặc định (phát triển và demo)

| Vai trò | Tên đăng nhập | Mật khẩu | Biến môi trường | Được làm gì |
| --- | --- | --- | --- | --- |
| Quản trị | `admin` | `admin@123` | `ADMIN_USERNAME`, `ADMIN_PASSWORD` | Mọi trang của người dùng + trang **Hệ thống** (`/admin`): xem tình trạng artifacts, nạp lại artifacts |
| Người dùng | `user` | `user@123` | `USER_USERNAME`, `USER_PASSWORD` | Đồ thị, chi tiết cây, dự đoán, Kết quả, Độ tin cậy dữ liệu, Giới thiệu |

Mật khẩu mặc định ở trên **chỉ dùng trên máy phát triển và buổi demo nội bộ**. Khi chạy ở nơi
người ngoài truy cập được, đổi cả hai mật khẩu và đặt `AUTH_SECRET` trong `.env`.

Giá trị thật nằm trong `.env` ở gốc repo (không commit). `.env.example` chỉ là mẫu: mật khẩu
và `AUTH_SECRET` để dạng `<...>`, sao chép thành `.env` rồi điền.

## Cấu hình liên quan

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `AUTH_REQUIRED` | `1` | `0` tắt đăng nhập: mọi người xem như vai trò `user`, trang Hệ thống vẫn chỉ cho `admin` |
| `AUTH_SECRET` | trống | Khoá ký phiên. Trống thì sinh ngẫu nhiên mỗi lần khởi động (phiên mất khi khởi động lại) |
| `SESSION_HOURS` | `12` | Thời hạn phiên |
| `COOKIE_SECURE` | `0` | Đặt `1` khi chạy sau HTTPS |

Đổi tên đăng nhập hoặc vai trò trong cấu hình làm các phiên cũ của tài khoản đó hết hiệu lực.

## Quyền theo endpoint

| Endpoint | Khách | `user` | `admin` |
| --- | --- | --- | --- |
| `GET /api/health`, `POST /api/auth/login` | có | có | có |
| `/api/datasets*`, `/api/predict`, `/api/results*`, `/api/models`, `/api/auth/me` | 401 | có | có |
| `GET /api/sim/news`, `GET /api/sim/news/{id}` (blog Sandbox) | 401 | có | có |
| `/api/sim/overview`, `/api/sim/topics`, `/api/sim/news/{id}/{story,cascade,timeline,score}`, `POST /api/sim/run`, `POST /api/sim/reset` | 401 | 403 | có |
| `/api/admin/*` (trạng thái, nạp lại, kiểm duyệt, người dùng, database mô phỏng) | 401 | 403 | có |

Quyền kiểm tra ở backend (`api/deps.py`). Frontend chỉ ẩn menu và trang.

## Thành viên cổng mạng xã hội mô phỏng

Cổng `/social` có đăng ký và đăng nhập riêng (quyết định 28/11, `docs/open_questions.md` #14).
Tài khoản lưu trong bảng `accounts` của database mô phỏng, mật khẩu băm scrypt có salt
(`services/social.py`), không lưu dạng rõ. Mỗi thành viên là một tài khoản `users` kind
`member` trong mạng mô phỏng. Không có tài khoản thành viên mặc định: đăng ký trên giao diện.
Xoá volume `propagraph_simdb` là xoá hết thành viên.

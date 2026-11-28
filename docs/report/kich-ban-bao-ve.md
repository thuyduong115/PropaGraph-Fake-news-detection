# Kịch bản trình bày và demo bảo vệ đồ án

Đồ án chuyên ngành 2: Phát hiện tin giả dựa trên đồ thị lan truyền bằng mạng nơ-ron đồ thị.
Tổng thời lượng dự kiến 15 phút trình bày và demo, cộng phần hỏi đáp. Mọi con số khi trình bày
đọc từ slide hoặc trang Kết quả (lấy từ `artifacts/tables`), không đọc từ tài liệu này.

Thứ tự cố ý: **nghiên cứu trước, minh họa ứng dụng sau**. Hội đồng chấm đóng góp khoa học trên
dữ liệu UPFD; phần mạng xã hội mô phỏng chỉ cho thấy hệ thống vận hành ra sao.

## 0. Chuẩn bị trước buổi (làm xong trước 30 phút)

| Việc | Cách kiểm tra |
| --- | --- |
| Bật stack: `docker compose --env-file .env -f infra/docker-compose.yml up -d` (Windows: chạy trong WSL) | `http://localhost:8080` mở được; góc trên console hiện "Hệ thống bình thường" |
| Health đủ 4 model, database mô phỏng sẵn sàng | Console → Trạng thái hệ thống: 4 model đã nạp, Database mô phỏng "Hệ thống bình thường" |
| Xoá tin do simulator sinh ở lần tập trước | Console → Simulator → "Xoá tin đã sinh" |
| Đưa mọi bài về "Chưa duyệt" nếu đã thử kiểm duyệt khi tập | Console → Kiểm duyệt → lọc "Đã từ chối" / "Đã đồng ý" → "Đưa về chưa duyệt" |
| Nhóm đã viết diễn giải trong `apps/frontend/src/content/results.md` và `data_reliability.md` | Trang Kết quả không còn dòng "Chờ nhóm viết" |
| Tạo sẵn một tài khoản thành viên trên MyCity (vd. `demo_hoidong`) và theo dõi 2–3 tài khoản | Đăng nhập được ở `http://localhost:8080/social/login` |
| Mở sẵn 4 tab: console Cây lan truyền, console Kết quả, MyCity, Trại bot | |
| Video demo dự phòng (quay ở buổi tập, 3–5 phút) để trên máy và USB | Mở được không cần mạng |
| Tắt thông báo hệ điều hành, đặt trình duyệt 100% zoom, giao diện sáng | |

Tài khoản console: `admin` / `user`, mật khẩu theo `.env` (mặc định ở `docs/accounts.md`).

## 1. Mở đầu (1 phút)

> Tin giả lan nhanh hơn tin thật trên mạng xã hội, và lúc phát hiện được bằng nội dung thì nó
> thường đã lan rộng. Đề tài của nhóm hỏi một câu khác: chỉ nhìn **cách** một tin lan truyền,
> ai chia sẻ, chia sẻ từ ai, lúc nào, thì có nhận ra tin giả được không, và nhận ra sớm đến đâu.

Slide: tên đề tài, nhóm, giảng viên hướng dẫn. Một câu nêu ba câu hỏi nghiên cứu:

1. Cấu trúc lan truyền đóng góp bao nhiêu so với đặc trưng người dùng và nội dung?
2. Loại đặc trưng và kiến trúc GNN nào quan trọng nhất?
3. Phát hiện sớm được đến mức nào khi chỉ thấy một phần cây?

## 2. Dữ liệu và độ tin cậy dữ liệu (2 phút)

> Nhóm dùng UPFD, gồm hai tập PolitiFact và GossipCop. Mỗi tin là một cây: gốc là bản tin, các
> node là người dùng đã chia sẻ, cạnh là quan hệ chia sẻ.

Slide: hình một cây lan truyền (chụp từ console, chế độ Replay).

Điểm cần nói, lấy từ trang **Độ tin cậy dữ liệu**:

- Chỉ số node không phải thứ tự thời gian; thời gian phải lấy từ trường thời gian riêng.
- PolitiFact có nhiễu thời gian, nên **kết luận chính về phát hiện sớm dựa trên GossipCop**.
- Có tiêu đề trùng và nút gốc trùng người dùng: nhóm đã kiểm tra trước khi đánh giá.

> Phần này cho thấy nhóm không đưa dữ liệu thẳng vào model mà kiểm tra nó trước.

## 3. Phương pháp (2 phút)

Slide: sơ đồ một dòng.

```text
cây lan truyền → (cắt theo thời gian Δ giờ) → đồ thị vô hướng → GNN (GCN/GAT/SAGE/GIN)
→ gộp (mean pool + nối node gốc) → xác suất tin giả
```

Điểm cần nói:

- Hai loại đặc trưng người dùng của UPFD: `profile` (10 thuộc tính hồ sơ) và `bert` (embedding
  lịch sử bài đăng).
- Phát hiện sớm theo protocol E3: chỉ giữ người dùng chia sẻ trong Δ giờ đầu; người mất cha nối
  lại vào gốc.
- Hệ thống demo chạy **đúng** model và phép cắt cây của notebook. Có test tự động so với kết quả
  notebook, sai số dưới 1e-4, nên con số trên giao diện khớp con số trong báo cáo.

## 4. Kết quả (3 phút)

Mở console → **Kết quả**. Đọc từng bảng theo thứ tự, mỗi bảng một ý (lấy diễn giải nhóm đã viết):

| Bảng | Ý cần nói |
| --- | --- |
| E0 | So sánh 4 GNN × 2 loại đặc trưng với baseline; nêu cấu hình tốt nhất mỗi tập |
| E1 | Bỏ cạnh hoặc thay bằng cạnh ngẫu nhiên: cấu trúc cây đóng góp ít so với đặc trưng người dùng, vì cây UPFD rất nông (phần lớn node nối thẳng vào gốc) |
| E2 | Vai trò của node gốc |
| E3 + hình E3 | Phát hiện sớm theo thời gian trên GossipCop: sau bao nhiêu giờ thì kết quả gần bằng khi thấy toàn bộ cây |
| E5, E6 | K-fold trên PolitiFact và kiểm định bootstrap: khác biệt nào có ý nghĩa thống kê, khác biệt nào không |
| E9 (nếu đưa vào slide) | Chuyển giao sang tiêu đề tiếng Việt; số liệu nằm ở notebook, hệ thống demo chưa tích hợp model E9 |

> Kết luận nhóm muốn hội đồng nhớ: trên UPFD, **ai chia sẻ** quan trọng hơn **hình dạng cây**,
> và có thể phát hiện khá sớm trên GossipCop.

## 5. Demo hệ thống (6 phút)

### 5A. Chế độ Replay: dữ liệu thật (3 phút)

1. Console → **Cây lan truyền**. Lọc GossipCop, nhãn Giả, 50–200 node. Mở một cây.
   > Đây là một cây thật trong tập test. Node giữa là bản tin, màu là thời điểm chia sẻ.
2. Kéo thanh **Quan sát đến** từ 30 phút tới Toàn bộ. Cây hiện dần, đồng hồ xác suất và đường
   xác suất cập nhật.
   > Model chỉ thấy phần cây đã lan tới mốc này, giống tình huống thật: tin vừa xuất hiện.
3. Đổi đặc trưng `profile` ↔ `bert`, so xác suất.
4. Mở một tin Thật có kích thước tương tự để so hình dạng cây.

### 5B. Chế độ mô phỏng: hệ thống vận hành ra sao (3 phút)

Câu chuyển tiếp:

> UPFD là dữ liệu đã đóng, không thể cho thấy hệ thống phản ứng khi một tin đang lan. Nhóm dựng
> một mạng xã hội hư cấu, thành phố Hải Lam, để minh họa luồng: bot phát tán, model cảnh báo,
> quản trị viên kiểm duyệt. **Mọi điểm số ở phần này chỉ để minh họa**, không phải kết quả.

1. Tab **Trại bot** (`/botfarm`): chọn 20 bot, tốc độ 5 giây cho một giờ mô phỏng, bấm
   **Khởi chạy chiến dịch**. Nhật ký hiện bot đăng rồi chia sẻ ồ ạt.
2. Bấm **Xem cây VI**: cây hình sao, bot nối thẳng vào gốc, điểm rủi ro trên thanh trượt.
   Chỉ mốc kiểm chứng viên đính chính trên thanh thời gian.
3. Tab **MyCity** (`/social`, đăng nhập tài khoản đã tạo sẵn): bài của bot hiện trên dòng thời
   gian kèm **cảnh báo vàng "lan truyền bất thường"**. Bấm chia sẻ lại một bài khác.
   > Lượt chia sẻ này vừa thêm một node vào cây, điểm của bài được tính lại.
4. Console → **Kiểm duyệt bài đăng**: lọc "Bot đăng", sắp "Rủi ro cao trước", bấm **Từ chối**
   bài của bot. Quay lại MyCity, bài đã biến mất.
5. (Nếu còn thời gian) Console → **Người dùng**: lọc Bot, **Khoá** một bot.

Nếu demo trực tiếp lỗi: chuyển sang video dự phòng, không sửa lỗi trước hội đồng.

## 6. Kết luận và hướng phát triển (1 phút)

- Đã làm: pipeline thực nghiệm E0–E6 trên UPFD, hệ thống minh họa chạy đúng model, phát hiện
  sớm theo thời gian, mạng xã hội mô phỏng có kiểm duyệt.
- Giới hạn, nói thẳng:
  - Cấu trúc cây UPFD nông nên đóng góp ít.
  - PolitiFact nhỏ và có nhiễu thời gian.
  - Model học trên UPFD **không chuyển được** sang hồ sơ người dùng mô phỏng (xem mục 7, câu 1).
- Hướng tiếp: dữ liệu có cây sâu hơn, tích hợp model E9 cho tiêu đề tiếng Việt, đặc trưng người
  dùng tính lại được trên dữ liệu mới.

## 7. Hỏi đáp dự kiến

**1. Trong demo mô phỏng, sao có tin thật bị cảnh báo, còn tin giả của bot lại bị chấm thấp?**
Model học trên phân bố người dùng của UPFD (Twitter 2018–2019). Hồ sơ người dùng Hải Lam do nhóm
tự sinh, được ánh xạ phân vị về phân bố UPFD, nhưng tương quan giữa các thuộc tính không giữ
được. Đây là lệch phân bố (distribution shift): model không chuyển giao sang dữ liệu khác nguồn.
Vì vậy nhóm chỉ báo cáo số liệu trên UPFD, và ghi rõ điểm ở chế độ mô phỏng chỉ để minh họa.

**2. Kiểm chứng viên "Kiểm Chứng Hải Lam" đính chính dựa trên gì?**
Không dựa trên model hay người thật. Bộ sinh dữ liệu gán sẵn cho mỗi tin giả một mốc đính chính
ngẫu nhiên 3–12 giờ, để minh họa việc đính chính thường đến muộn so với lúc tin đã lan. Đây là
kịch bản dựng sẵn của dữ liệu mô phỏng.

**3. Sao không cho nhập một tin mới hay một đường link để kiểm tra?**
UPFD không có văn bản gốc, và đặc trưng người dùng được tính từ lịch sử tweet không còn thu thập
lại được. Hệ thống không phải công cụ kiểm chứng tin tức thực tế; footer mọi trang ghi rõ điều này.

**4. Làm sao biết con số trên giao diện đúng với báo cáo?**
Backend nạp đúng file model và đồ thị notebook xuất ra; test `test_parity.py` so xác suất với
`golden_predictions.json` của notebook, sai số ≤ 1e-4. Trang Kết quả đọc thẳng CSV notebook
xuất, không tính lại.

**5. Vì sao kết luận phát hiện sớm dựa trên GossipCop?**
PolitiFact có nhiễu thời gian (nêu ở trang Độ tin cậy dữ liệu), nên đường phát hiện sớm trên
PolitiFact không đáng tin bằng.

**6. Cấu trúc đóng góp ít thì GNN có cần thiết không?**
Trả lời bằng E1, E2 và E6: so có cạnh / không cạnh / cạnh ngẫu nhiên, kèm kiểm định bootstrap.
Nói đúng phạm vi: trên UPFD, phần lớn sức mạnh đến từ đặc trưng người dùng; GNN là khung gộp
đặc trưng theo cây, không phải lý do chính của kết quả.

**7. Ngưỡng cảnh báo trên MyCity lấy ở đâu?**
Do nhóm chọn cho giao diện: cây có ít nhất 5 node và điểm trên 0,7, để tránh cảnh báo bài vừa
đăng chưa lan. Ngưỡng phân lớp trong thực nghiệm vẫn là 0,5 như notebook.

**8. Bảo mật tài khoản thành viên?**
Mật khẩu băm scrypt có salt, phiên là cookie httpOnly ký HMAC. Đây là hệ thống demo nội bộ, mật
khẩu mặc định chỉ dùng khi phát triển.

## 8. Phân vai gợi ý

| Phần | Thời lượng | Người trình bày |
| --- | --- | --- |
| 1–3 Mở đầu, dữ liệu, phương pháp | 5 phút | |
| 4 Kết quả | 3 phút | |
| 5A Demo Replay | 3 phút | |
| 5B Demo mô phỏng | 3 phút | |
| 6 Kết luận | 1 phút | |

Người không trình bày giữ máy demo và video dự phòng.

PropaGraph – Kế hoạch sản phẩm demo
Nov 28, 2026 · @Duong
Mục tiêu và phạm vi MVP
PropaGraph là một mạng xã hội mô phỏng khép kín. Bot đăng và phát tán tin giả, user giả lập chia sẻ tin thật, còn admin theo dõi cây lan truyền và nhận điểm rủi ro từ mô hình GNN khi cây đang lớn dần. Demo minh họa đúng ba kết luận của đồ án: phát hiện sớm theo thời gian, vai trò của đặc trưng user so với cấu trúc, và chuyển giao sang tin tiếng Việt (E9).
Phạm vi được chia làm hai mức, vì hạn nộp là 30/11:
Mức
Có trong demo
Hạn
MVP (bắt buộc)
Blog đọc tin song ngữ; admin xem cây lan truyền, thanh trượt thời gian, điểm rủi ro; simulator chạy kịch bản từ file dữ liệu có sẵn
29/11
Mở rộng (nếu kịp)
Bot sinh tin mới theo mẫu, user thật thao tác chia sẻ, gỡ tin và đo hiệu quả can thiệp
sau 30/11
Nguyên tắc: mọi tin, người, địa danh và thương hiệu đều hư cấu, và mọi trang đều gắn nhãn "MÔ PHỎNG". Điểm rủi ro trong demo chỉ minh họa luồng hoạt động; số liệu khoa học của đồ án nằm ở notebook.
Thiết kế mô phỏng lan truyền
Simulator đóng vai mạng xã hội: 300 tài khoản chia 5 loại, nối bằng 3.238 quan hệ theo dõi, lan truyền theo mô hình Independent Cascade có độ trễ thời gian. Mỗi tài khoản mang 10 thuộc tính hồ sơ theo đúng thứ tự đặc trưng profile của UPFD, nên cây mô phỏng đưa được vào mô hình.
Agent
Số lượng
Hồ sơ
Hành vi
Bot tạo tin (u0000)
1
Tài khoản 0–3 tháng tuổi, ít follower, rất nhiều bài đăng
Đăng tin giả theo kịch bản
Bot khuếch đại
24
Như trên
14–24 bot repost trực tiếp từ gốc trong khoảng 10 phút
Báo
5
Verified, 20k–120k follower, 5–12 năm tuổi
Đăng tin thật
Influencer
8
5k–60k follower
Nguồn của các ca khó, xác suất chia sẻ gấp đôi
Người thường
261
Phân bố log-normal
Chia sẻ theo xác suất, trễ trung vị khoảng 30 phút
Kiểm chứng viên
1
Verified
Đăng đính chính sau 3–12 giờ với mỗi tin giả
Sáu kịch bản chia hai mức độ khó. Ca dễ có hình dạng đúng khuôn mẫu (bot đăng tin giả, báo đăng tin thật). Ca khó đảo khuôn mẫu để demo không tự biến thành bài toán "có bot là tin giả":
Kịch bản
Nhãn
Độ khó
Quy mô trung bình (node)
bot_burst
Giả
Dễ
21
influencer_organic
Giả
Khó
102
ordinary_slow
Giả
Khó, phần lớn tắt sớm
3
outlet
Thật
Dễ
50
bot_amplified_real
Thật
Khó, hình sao như tin giả
51
influencer_real
Thật
Khó
77
Mỗi chủ đề có một tin giả và một tin thật, ví dụ "cầu Sông Ngân đóng cửa 3 tháng" đi cùng "cầu Sông Ngân phân luồng 2 đêm". Cây mô phỏng nông, sâu trung bình 1,2–1,9, và 80–100% cạnh nối thẳng vào gốc. Điều này khớp với cây UPFD (§1.2, E1), nên demo không hứa hẹn cấu trúc sâu như một tín hiệu mạnh.
Chức năng admin và blog
Blog là nơi tin xuất hiện và được chia sẻ. Admin là nơi nhìn thấy cây lan truyền và điểm rủi ro. Cả hai đọc chung một database mô phỏng.
Màn hình
Người dùng
Chức năng
Mức
Blog – bảng tin
Khách, user mô phỏng
Dòng tin theo thời gian, nút chuyển vi/en, số lượt chia sẻ, nhãn "MÔ PHỎNG"
MVP
Blog – chi tiết tin
Khách
Nội dung, người đăng, danh sách repost; tin bị gắn cờ hiện cảnh báo và link đính chính
MVP
Blog – đăng nhập vai user
Người trình diễn
Chọn một tài khoản mô phỏng và bấm chia sẻ, để cây lớn thêm một node trước mắt hội đồng
Mở rộng
Admin – tổng quan
Admin
Số tin đang lan, số tin rủi ro cao, danh sách xếp theo điểm
MVP
Admin – cây lan truyền
Admin
Vẽ cây, màu theo loại tài khoản; thanh trượt Δ giờ từ 0,5 đến 24, điểm rủi ro cập nhật theo cây đã cắt (đúng protocol E3); mốc đính chính trên trục thời gian
MVP
Admin – so sánh vi/en
Admin
Hai cây của cùng một câu chuyện đặt cạnh nhau, kèm điểm từng bản (minh họa E9)
MVP
Admin – xử lý
Admin
Gắn cờ, gỡ tin, khóa tài khoản bot; chạy lại mô phỏng để xem cây nhỏ đi bao nhiêu khi can thiệp sớm
Mở rộng
Admin – simulator
Admin
Chọn kịch bản, số bot, tốc độ phát lại (ví dụ 1 giờ mô phỏng = 10 giây thật), seed
MVP
Admin – kết quả thực nghiệm
Khách, hội đồng
Bảng E0–E9 đọc từ export/tables/
MVP
Trang chi tiết cây hiển thị cả ba con số gốc của mô hình: xác suất giả, số node đã thấy, và thời điểm cắt. Không hiển thị "độ chính xác" trên dữ liệu mô phỏng, vì đó không phải thước đo có ý nghĩa (xem mục An toàn và giới hạn).
Dữ liệu giả lập và cách nối với mô hình
Demo chạy hai chế độ trên cùng một giao diện. Chế độ Replay phát lại 200 cây test thật của UPFD mỗi tập (export/graphs/*_demo.pt), nên điểm số có ý nghĩa và khớp với notebook. Chế độ Sandbox chạy trên bộ mô phỏng Hải Lam, dùng để minh họa luồng bot → lan truyền → cảnh báo.
Database mô phỏng (propagraph_sim.sqlite) có 4 bảng:
Bảng
Số dòng
Cột chính
users
300
user_id, kind, lang, 10 cột hồ sơ thô từ verified đến desc_words
follows
3.238
follower_id, followee_id
news
60
news_id, pair_id, label, lang, title, body, scenario, difficulty, source_account, correction_after_h
shares
2.804
news_id, user_id, parent_user_id, depth, t_seconds, timestamp
Việc nối mô hình vào Sandbox gồm ba bước:
1.  Dựng đồ thị: mỗi tin là một cây, node 0 là tài khoản nguồn, cạnh là parent_user_id → user_id, và đưa vào mô hình dưới dạng vô hướng như lúc train.
2.  Ánh xạ đặc trưng theo phân vị: giá trị hồ sơ thô không cùng thang với profile đã chuẩn hóa của UPFD. Với mỗi chiều, lấy hạng phần trăm của user trong bộ mô phỏng rồi tra giá trị tương ứng trong phân bố user UPFD (lấy từ x của các đồ thị demo).
3.  Chọn checkpoint: Sandbox chỉ dùng được mô hình profile (đã xuất ở §11) hoặc mô hình E9 profile+title. Mô hình bert cần embedding lịch sử tweet của từng user, bộ mô phỏng không có. Mô hình E9 nhận tiêu đề qua multilingual-e5-base, nên admin gõ tiêu đề tiếng Việt là chấm điểm được, đúng kịch bản EN→VI.
# Ánh xạ phân vị: hồ sơ thô (sim) -> không gian profile đã chuẩn hóa của UPFD
import numpy as np, torch
ref = torch.cat([g.x[1:, :10] for g in torch.load('export/graphs/gossipcop_profile_demo.pt')]).float().numpy()
def to_upfd(raw):                      # raw: (n_user, 10), đúng thứ tự cột của users.csv
    out = np.empty_like(raw, dtype=np.float32)
    for j in range(10):
        q = (raw[:, j].argsort().argsort() + 0.5) / len(raw)        # hạng phần trăm trong bộ sim
        out[:, j] = np.quantile(ref[:, j], q)                       # giá trị cùng hạng trong UPFD
    return out
Ánh xạ này giữ thứ hạng giữa các user nhưng không giữ được tương quan giữa các chiều như dữ liệu thật. Vì vậy điểm trên Sandbox chỉ minh họa. Cần kiểm tra file .pt lưu danh sách Data hay một đối tượng khác trước khi chạy đoạn trên.
API và luồng dữ liệu
Backend FastAPI giữ checkpoint trong bộ nhớ, đọc SQLite, và trả mọi thứ frontend cần qua 8 endpoint. Simulator ghi lượt chia sẻ vào bảng shares theo đồng hồ mô phỏng; admin hỏi điểm với một mốc thời gian, và backend cắt cây theo mốc đó trước khi suy luận.
Method
Endpoint
Việc làm
Dùng ở
GET
/news?lang=vi&mode=sandbox
Danh sách tin kèm số lượt chia sẻ
Blog, admin
GET
/news/{id}
Nội dung tin, người đăng, cờ cảnh báo
Blog
GET
/cascade/{id}?hours=6
Cây đã cắt tại Δ giờ: node, cạnh, loại tài khoản
Admin
GET
/score/{id}?hours=6&model=gossipcop_profile_gin
Xác suất giả trên cây đã cắt, số node đã thấy
Admin
POST
/score/title
Nhận {title, lang, cascade_id}, nhúng tiêu đề bằng e5 rồi chấm bằng mô hình E9
Admin – so sánh vi/en
POST
/sim/run
Nhận {scenario, n_bots, seed, speed}, sinh tin mới và bắt đầu phát lượt chia sẻ
Admin – simulator
POST
/share
Nhận {news_id, user_id, parent_user_id}, thêm một node khi người trình diễn bấm chia sẻ
Blog (mở rộng)
POST
/moderate
Nhận {news_id, action: flag/remove/ban_source}
Admin (mở rộng)
Bảng kết quả thực nghiệm không cần endpoint riêng: frontend đọc thẳng các file CSV trong export/tables/. Golden cases đã xuất ở §11 (240 ca) dùng làm test tự động cho /score: backend phải trả đúng xác suất mà notebook đã tính.
An toàn, giới hạn và trung thực khoa học
Demo chứa tin giả do nhóm tự viết, nên phải có rào chắn để nội dung không thể bị lấy ra dùng thật, và điểm số không bị hiểu nhầm là kết quả nghiên cứu.
• Hư cấu hoàn toàn: thành phố Hải Lam, thương hiệu, tài khoản và tên người đều do nhóm đặt. Không nhắc người thật, cơ quan thật hay chủ đề y tế có thể gây hại nếu bị tin. Bản tin giả nào cũng kèm câu phủ nhận ngay trong nội dung.
• Nhãn "MÔ PHỎNG" trên mọi trang, kể cả ảnh chụp màn hình đưa vào báo cáo và slide. Cột simulated = 1 có trong bảng news.
• Khép kín: bot chỉ ghi vào database cục bộ, không có chức năng đăng lên nền tảng thật hay gọi API mạng xã hội bên ngoài.
• Điểm trên Sandbox chỉ minh họa: cây và hồ sơ do nhóm sinh theo luật có sẵn, nên mô hình đoán đúng ca bot_burst không chứng minh điều gì. Mọi con số đưa vào báo cáo lấy từ chế độ Replay hoặc notebook.
• Nói rõ điều mà đồ án đã chỉ ra: khi trình diễn, nhắc rằng trên UPFD cấu trúc cây chỉ đóng góp khoảng 0,01–0,02 F1 và PolitiFact có nhiễu thời gian. Demo minh họa một hệ thống, không hứa một bộ phát hiện tin giả sẵn sàng triển khai.

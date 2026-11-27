"""PropaGraph – sinh bộ dữ liệu MÔ PHỎNG song ngữ Việt–Anh cho demo.

Mọi tin, người, địa danh, thương hiệu đều HƯ CẤU. Không dùng để huấn luyện/đánh giá khoa học.
Chạy: python gen_propagraph_sim.py --out ./propagraph_sim --seed 42
"""
import argparse, json, math, random, sqlite3, csv
from datetime import datetime, timedelta, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# 1. Nội dung: 15 cặp chủ đề, mỗi chủ đề có 1 tin GIẢ và 1 tin THẬT cùng chủ đề
#    (ghép cặp theo chủ đề để mô hình nội dung không thể đoán nhãn chỉ nhờ chủ đề)
# ---------------------------------------------------------------------------
TOPICS = [
  dict(cat="giao_thong",
       fake_vi=("Cầu Sông Ngân đóng cửa hoàn toàn 3 tháng từ thứ Hai", "Một tài khoản lan truyền rằng cầu Sông Ngân sẽ cấm mọi phương tiện trong 3 tháng. Sở Giao thông Hải Lam chưa có thông báo nào như vậy."),
       fake_en=("Song Ngan Bridge to close completely for 3 months from Monday", "A post claims Song Ngan Bridge will ban all vehicles for three months. The Hai Lam Transport Department has issued no such notice."),
       real_vi=("Cầu Sông Ngân phân luồng 2 đêm cuối tuần để thảm lại mặt đường", "Sở Giao thông Hải Lam thông báo phân luồng từ 22h đến 5h trong hai đêm thứ Bảy và Chủ nhật."),
       real_en=("Song Ngan Bridge diverts traffic for two weekend nights for resurfacing", "The Hai Lam Transport Department will divert traffic from 10 pm to 5 am on Saturday and Sunday nights.")),
  dict(cat="giao_duc",
       fake_vi=("Đại học Hải Lam cho sinh viên nghỉ học hết tháng 12", "Ảnh chụp 'công văn' lan truyền trên mạng không có số hiệu và không xuất hiện trên cổng thông tin của trường."),
       fake_en=("Hai Lam University cancels all classes for December", "A screenshot of an 'official letter' has no reference number and does not appear on the university portal."),
       real_vi=("Đại học Hải Lam công bố lịch thi học kỳ I bắt đầu từ 15/12", "Lịch thi chi tiết được đăng trên cổng thông tin sinh viên, các phòng thi sắp xếp theo mã lớp."),
       real_en=("Hai Lam University publishes first-semester exam schedule starting 15 December", "The detailed timetable is on the student portal, with rooms assigned by class code.")),
  dict(cat="cong_nghe",
       fake_vi=("Ví điện tử VíXanh sẽ thu phí 50.000 đồng mỗi giao dịch", "Tin nhắn chuỗi kêu gọi rút hết tiền khỏi VíXanh trước cuối tuần. Doanh nghiệp đã phủ nhận."),
       fake_en=("VíXanh e-wallet to charge 50,000 VND per transaction", "A chain message urges users to withdraw all funds before the weekend. The company has denied it."),
       real_vi=("VíXanh bảo trì hệ thống 2 giờ vào rạng sáng Chủ nhật", "Trong thời gian bảo trì, chức năng chuyển tiền tạm dừng; số dư của người dùng không bị ảnh hưởng."),
       real_en=("VíXanh schedules two-hour maintenance early Sunday morning", "Transfers will pause during maintenance; user balances are unaffected.")),
  dict(cat="thoi_tiet",
       fake_vi=("Mưa đá to bằng quả cam sẽ trút xuống Hải Lam tối nay", "Bài đăng dùng ảnh cũ từ nơi khác. Đài khí tượng Hải Lam chỉ dự báo mưa rào nhẹ."),
       fake_en=("Orange-sized hail to hit Hai Lam tonight", "The post reuses an old photo from elsewhere. The Hai Lam weather station forecasts only light showers."),
       real_vi=("Đài khí tượng Hải Lam dự báo mưa rào rải rác, nhiệt độ giảm 3 độ", "Không khí lạnh tăng cường từ đêm nay, người dân vùng ven biển nên theo dõi bản tin."),
       real_en=("Hai Lam weather station forecasts scattered showers and a 3-degree drop", "A cold air mass strengthens from tonight; coastal residents should follow updates.")),
  dict(cat="the_thao",
       fake_vi=("CLB Hải Lam FC tuyên bố giải thể sau mùa giải", "Thông tin xuất phát từ một trang giả mạo logo câu lạc bộ."),
       fake_en=("Hai Lam FC announces it will dissolve after the season", "The claim comes from a page imitating the club's logo."),
       real_vi=("Hải Lam FC công bố lịch tập huấn mùa giải mới tại sân Bến Cát", "Đội sẽ tập trung từ đầu tháng 1 và đá 3 trận giao hữu."),
       real_en=("Hai Lam FC announces preseason training at Ben Cat Stadium", "The squad gathers in early January and will play three friendlies.")),
  dict(cat="mua_sam",
       fake_vi=("LamMart tặng voucher 1 triệu cho ai chia sẻ bài này", "Trang sự kiện yêu cầu nhập thông tin cá nhân; LamMart khẳng định không tổ chức chương trình này."),
       fake_en=("LamMart gives a 1-million-VND voucher to everyone who shares this post", "The event page asks for personal details; LamMart says it runs no such promotion."),
       real_vi=("LamMart giảm giá 10% đồ gia dụng dịp cuối năm tại 12 cửa hàng", "Chương trình áp dụng từ 1/12 đến 15/12, danh sách cửa hàng đăng trên website chính thức."),
       real_en=("LamMart offers 10% off household goods at 12 stores for year-end", "The offer runs 1 to 15 December; the store list is on the official website.")),
  dict(cat="do_thi",
       fake_vi=("Phố đi bộ Cửa Gió cấm xe đạp và xe lăn từ tháng sau", "Không có quyết định nào của UBND Hải Lam về nội dung này."),
       fake_en=("Cua Gio walking street to ban bicycles and wheelchairs next month", "The Hai Lam People's Committee has made no such decision."),
       real_vi=("Phố đi bộ Cửa Gió mở thêm khung giờ tối thứ Sáu", "Phố đi bộ sẽ hoạt động từ 18h thứ Sáu thay vì chỉ cuối tuần như trước."),
       real_en=("Cua Gio walking street adds Friday evening hours", "The street will open from 6 pm on Fridays, not only at weekends as before.")),
  dict(cat="nang_luong",
       fake_vi=("Giá xăng tại Hải Lam giảm một nửa từ 0 giờ ngày mai", "Bài đăng không dẫn nguồn và trái với kỳ điều chỉnh giá định kỳ."),
       fake_en=("Fuel prices in Hai Lam to halve from midnight tomorrow", "The post cites no source and contradicts the regular price-adjustment cycle."),
       real_vi=("Giá xăng điều chỉnh giảm 320 đồng mỗi lít trong kỳ này", "Mức giá mới áp dụng từ 15h chiều nay tại tất cả cửa hàng trong tỉnh."),
       real_en=("Fuel prices cut by 320 VND per litre this cycle", "New prices apply from 3 pm today at all stations in the province.")),
  dict(cat="giao_thong",
       fake_vi=("Sân bay Hải Lam tạm dừng mọi chuyến bay trong tuần tới", "Hình ảnh lan truyền là ảnh chụp màn hình bị chỉnh sửa từ một thông báo cũ."),
       fake_en=("Hai Lam Airport suspends all flights next week", "The circulating image is an edited screenshot of an old notice."),
       real_vi=("Sân bay Hải Lam mở thêm 4 chuyến bay đêm dịp Tết", "Các chuyến bổ sung khởi hành sau 23h, vé mở bán từ thứ Hai."),
       real_en=("Hai Lam Airport adds four night flights for Tet", "The extra flights depart after 11 pm; tickets go on sale Monday.")),
  dict(cat="van_hoa",
       fake_vi=("Lễ hội pháo hoa Hải Lam năm nay bị hủy vì thiếu kinh phí", "Ban tổ chức cho biết lễ hội vẫn diễn ra đúng kế hoạch."),
       fake_en=("This year's Hai Lam fireworks festival cancelled over lack of funds", "Organisers say the festival goes ahead as planned."),
       real_vi=("Lễ hội pháo hoa Hải Lam công bố 6 đội thi và lịch biểu diễn", "Các đêm thi diễn ra vào thứ Bảy hằng tuần, bắt đầu từ cuối tháng 5."),
       real_en=("Hai Lam fireworks festival announces six teams and its schedule", "Competition nights run every Saturday from late May.")),
  dict(cat="moi_truong",
       fake_vi=("Nước máy khu Đông Lam bị nhiễm bẩn, không được dùng nấu ăn", "Công ty cấp nước Hải Lam cho biết các mẫu kiểm tra định kỳ đều đạt chuẩn."),
       fake_en=("Tap water in East Lam is contaminated and unsafe for cooking", "Hai Lam Water says its routine test samples all meet the standard."),
       real_vi=("Khu Đông Lam tạm ngừng cấp nước 6 giờ để thay đường ống", "Việc cấp nước ngừng từ 8h đến 14h thứ Tư; xe bồn sẽ hỗ trợ các hộ dân."),
       real_en=("East Lam water supply paused for six hours for pipe replacement", "Supply stops from 8 am to 2 pm Wednesday; tanker trucks will serve households.")),
  dict(cat="cong_nghe",
       fake_vi=("Mạng di động LamTel sẽ ngừng hoạt động vĩnh viễn từ năm sau", "Thông tin xuất phát từ một nhóm chat ẩn danh, không có nguồn chính thức."),
       fake_en=("LamTel mobile network to shut down permanently next year", "The claim started in an anonymous chat group with no official source."),
       real_vi=("LamTel nâng cấp trạm phát sóng khu Tây, có thể gián đoạn 30 phút", "Nhà mạng khuyến nghị người dùng lưu ý trong khung 1h–1h30 sáng thứ Năm."),
       real_en=("LamTel upgrades West district towers, with up to 30 minutes of disruption", "The operator advises users of a 1:00–1:30 am window on Thursday.")),
  dict(cat="giao_duc",
       fake_vi=("Thi tuyển sinh lớp 10 Hải Lam bỏ môn Toán từ năm nay", "Sở Giáo dục Hải Lam khẳng định không có thay đổi môn thi."),
       fake_en=("Hai Lam grade-10 entrance exam drops maths this year", "The Hai Lam Education Department confirms there is no change to exam subjects."),
       real_vi=("Sở Giáo dục Hải Lam công bố chỉ tiêu tuyển sinh lớp 10", "Chỉ tiêu tăng 4% so với năm trước, tập trung ở các trường khu Bắc."),
       real_en=("Hai Lam Education Department announces grade-10 enrolment quotas", "Quotas rise 4% on last year, mostly at northern district schools.")),
  dict(cat="am_thuc",
       fake_vi=("Chợ đêm Bến Cát bị đóng cửa vĩnh viễn từ tối nay", "Ban quản lý chợ cho biết chợ vẫn hoạt động bình thường."),
       fake_en=("Ben Cat night market closed permanently from tonight", "Market management says it is operating as usual."),
       real_vi=("Chợ đêm Bến Cát sắp xếp lại 40 gian hàng để mở lối thoát hiểm", "Việc sắp xếp hoàn tất trong một tuần, chợ vẫn mở cửa trong thời gian này."),
       real_en=("Ben Cat night market rearranges 40 stalls to open fire exits", "Work finishes within a week and the market stays open meanwhile.")),
  dict(cat="do_thi",
       fake_vi=("Hải Lam phạt 5 triệu đồng nếu phơi quần áo ra ban công", "Không có văn bản pháp luật nào của tỉnh quy định mức phạt này."),
       fake_en=("Hai Lam to fine residents 5 million VND for drying clothes on balconies", "No provincial regulation sets such a fine."),
       real_vi=("Hải Lam lắp thêm 200 thùng rác phân loại tại các khu dân cư", "Đợt đầu triển khai ở 3 phường trung tâm trong tháng 12."),
       real_en=("Hai Lam installs 200 more sorted-waste bins in residential areas", "The first phase covers three central wards in December.")),
]

# Kịch bản lan truyền: (nhãn, kịch bản, số chủ đề). "hard" = khác với khuôn mẫu dễ.
SCEN_FAKE = ["bot_burst"] * 9 + ["influencer_organic"] * 4 + ["ordinary_slow"] * 2
SCEN_REAL = ["outlet"] * 10 + ["bot_amplified_real"] * 3 + ["influencer_real"] * 2
HARD = {"influencer_organic", "ordinary_slow", "bot_amplified_real", "influencer_real"}

T0 = datetime(2026, 11, 1, 8, 0, tzinfo=timezone.utc)
VN_FIRST = ["Minh", "Lan", "Hùng", "Thảo", "Quân", "Vy", "Tùng", "Ngọc", "Phúc", "Hà", "Khoa", "Mai", "Long", "Trang", "Bảo", "Linh"]
VN_LAST = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Võ", "Đặng", "Bùi", "Đỗ", "Huỳnh"]
EN_FIRST = ["Alex", "Sam", "Jamie", "Taylor", "Jordan", "Casey", "Riley", "Morgan", "Avery", "Quinn"]
EN_LAST = ["Hart", "Lane", "Reed", "Brooks", "Moss", "Hale", "Pike", "Wren"]


def make_users(rng):
    users = []
    def add(kind, n, lang_mix):
        for _ in range(n):
            uid = f"u{len(users):04d}"
            lang = rng.choices(["vi", "en", "both"], weights=lang_mix)[0]
            if kind == "bot":
                name = f"tin_nhanh_{rng.randint(100, 999)}" if lang != "en" else f"news_now_{rng.randint(100, 999)}"
                p = dict(verified=0, geo_enabled=0, followers=rng.randint(3, 60), friends=rng.randint(400, 2000),
                         statuses=rng.randint(3000, 20000), favourites=rng.randint(0, 50), lists=0,
                         account_age_months=rng.randint(0, 3), name_words=1, desc_words=rng.randint(0, 2))
            elif kind == "outlet":
                name = rng.choice(["Báo Hải Lam", "Hai Lam Daily", "Đài PT-TH Hải Lam", "Lam News", "Cổng TTĐT Hải Lam"])
                p = dict(verified=1, geo_enabled=1, followers=rng.randint(20000, 120000), friends=rng.randint(50, 400),
                         statuses=rng.randint(8000, 40000), favourites=rng.randint(100, 2000), lists=rng.randint(200, 1500),
                         account_age_months=rng.randint(60, 140), name_words=rng.randint(2, 5), desc_words=rng.randint(10, 25))
            elif kind == "factchecker":
                name = "Kiểm Chứng Hải Lam"
                p = dict(verified=1, geo_enabled=1, followers=15000, friends=300, statuses=4200, favourites=900,
                         lists=600, account_age_months=48, name_words=4, desc_words=18)
            elif kind == "influencer":
                name = f"{rng.choice(VN_FIRST)} {rng.choice(VN_LAST)} Official" if lang != "en" else f"{rng.choice(EN_FIRST)} {rng.choice(EN_LAST)}"
                p = dict(verified=rng.random() < 0.6, geo_enabled=rng.random() < 0.7, followers=rng.randint(5000, 60000),
                         friends=rng.randint(200, 1500), statuses=rng.randint(2000, 15000), favourites=rng.randint(1000, 20000),
                         lists=rng.randint(30, 400), account_age_months=rng.randint(24, 120), name_words=rng.randint(2, 4),
                         desc_words=rng.randint(5, 20))
            else:  # ordinary
                name = f"{rng.choice(VN_LAST)} {rng.choice(VN_FIRST)}" if lang != "en" else f"{rng.choice(EN_FIRST)} {rng.choice(EN_LAST)}"
                p = dict(verified=0, geo_enabled=rng.random() < 0.4, followers=int(rng.lognormvariate(4.5, 1.1)),
                         friends=int(rng.lognormvariate(5, 0.9)), statuses=int(rng.lognormvariate(6, 1.3)),
                         favourites=int(rng.lognormvariate(6, 1.4)), lists=rng.randint(0, 8),
                         account_age_months=rng.randint(6, 150), name_words=rng.randint(1, 3), desc_words=rng.randint(0, 15))
            p = {k: int(v) for k, v in p.items()}
            users.append(dict(user_id=uid, kind=kind, handle=name.lower().replace(" ", "_"), display_name=name,
                              lang=lang, **p,
                              created_at=(T0 - timedelta(days=30 * p["account_age_months"] + rng.randint(0, 29))).isoformat()))
    add("bot", 25, [6, 2, 2])          # u0000 = bot tạo tin, u0001–u0024 = bot khuếch đại
    add("outlet", 5, [6, 2, 2])
    add("factchecker", 1, [0, 0, 1])
    add("influencer", 8, [2, 1, 5])
    add("ordinary", 261, [6, 2, 2])
    return users


def make_follows(rng, users):
    by = lambda k: [u["user_id"] for u in users if u["kind"] == k]
    bots, outlets, infl, ordi = by("bot"), by("outlet"), by("influencer"), by("ordinary")
    fc = by("factchecker")
    E = set()
    humans = infl + ordi
    deg = {u: 1 for u in humans}
    for u in humans:                               # gắn kết ưu tiên (preferential attachment)
        for v in rng.choices(humans, weights=[deg[h] * (40 if h in infl else 1) for h in humans], k=rng.randint(4, 12)):
            if v != u: E.add((u, v)); deg[v] += 1
    for u in ordi:
        for o in outlets:
            if rng.random() < 0.3: E.add((u, o))
        if rng.random() < 0.15: E.add((u, fc[0]))
        if rng.random() < 0.08: E.add((u, rng.choice(bots)))   # một số người theo dõi nhầm tài khoản bot
    for b in bots:                                 # bot theo dõi nhau và theo dõi đại trà
        for b2 in bots:
            if b != b2: E.add((b, b2))
        for v in rng.sample(humans, 40): E.add((b, v))
    return sorted(E)


def cascade(rng, news, users, follows, scenario):
    """Mô phỏng lan truyền kiểu Independent Cascade có độ trễ thời gian."""
    U = {u["user_id"]: u for u in users}
    followers = {}
    for a, b in follows: followers.setdefault(b, []).append(a)
    lang = news["lang"]
    ok_lang = lambda u: U[u]["lang"] in (lang, "both")
    root = news["source_account"]
    shares = [dict(user_id=root, parent=None, t=0.0, depth=0)]
    seen = {root}
    bots = [u["user_id"] for u in users if u["kind"] == "bot" and u["user_id"] != "u0000"]
    frontier = [(root, 0.0, 0)]
    # Bot khuếch đại: bùng nổ trong 30 phút đầu, nối thẳng vào gốc (cây hình sao)
    if scenario in ("bot_burst", "bot_amplified_real"):
        for b in rng.sample(bots, rng.randint(14, 24)):
            t = rng.expovariate(1 / 600)
            shares.append(dict(user_id=b, parent=root, t=t, depth=1)); seen.add(b); frontier.append((b, t, 1))
    base_p = {"bot_burst": .10, "influencer_organic": .16, "ordinary_slow": .17,
              "outlet": .14, "bot_amplified_real": .10, "influencer_real": .15}[scenario]
    max_nodes = rng.randint(40, 180)
    while frontier and len(shares) < max_nodes:
        frontier.sort(key=lambda x: x[1]); u, tu, du = frontier.pop(0)
        for v in followers.get(u, []):
            if v in seen or not ok_lang(v) or U[v]["kind"] == "bot": continue
            p = min(.6, base_p * (2.0 if U[u]["kind"] in ("influencer", "outlet") else 1) * (3 if du == 0 else 1))
            if rng.random() < p:
                delay = rng.lognormvariate(math.log(1800 if scenario != "ordinary_slow" else 7200), 1.0)
                tv = tu + delay
                shares.append(dict(user_id=v, parent=u, t=tv, depth=du + 1)); seen.add(v); frontier.append((v, tv, du + 1))
                if len(shares) >= max_nodes: break
    # Kiểm chứng viên đăng đính chính cho tin giả sau vài giờ (không nối vào cây)
    correction_h = round(rng.uniform(3, 12), 2) if news["label"] == "fake" else None
    return sorted(shares, key=lambda s: s["t"]), correction_h


def main(out, seed):
    rng = random.Random(seed)
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    users = make_users(rng)
    follows = make_follows(rng, users)
    U = {u["user_id"]: u for u in users}
    outlets = [u["user_id"] for u in users if u["kind"] == "outlet"]
    infl = [u["user_id"] for u in users if u["kind"] == "influencer"]
    ordi = [u["user_id"] for u in users if u["kind"] == "ordinary"]
    nfol = {}
    for a, b in follows:
        if U[a]["kind"] != "bot": nfol[b] = nfol.get(b, 0) + 1     # chỉ đếm follower là người
    popular = sorted(ordi, key=lambda u: -nfol.get(u, 0))[:30]       # người thường có nhiều follower
    infl = sorted(infl, key=lambda u: -nfol.get(u, 0))[:3]            # 3 influencer lớn nhất làm nguồn

    sf, sr = SCEN_FAKE[:], SCEN_REAL[:]; rng.shuffle(sf); rng.shuffle(sr)
    news, shares_rows, cascades = [], [], []
    for k, tp in enumerate(TOPICS):
        for label, scen in (("fake", sf[k]), ("real", sr[k])):
            start = T0 + timedelta(hours=rng.randint(0, 24 * 25), minutes=rng.randint(0, 59))
            src = {"bot_burst": "u0000", "bot_amplified_real": rng.choice(outlets), "outlet": rng.choice(outlets),
                   "influencer_organic": rng.choice(infl), "influencer_real": rng.choice(infl),
                   "ordinary_slow": rng.choice(popular)}[scen]
            for lang in ("vi", "en"):
                title, body = tp[f"{label}_{lang}"]
                nid = f"n{len(news):03d}"
                nw = dict(news_id=nid, pair_id=f"t{k:02d}", topic=tp["cat"], label=label, lang=lang, title=title, body=body,
                          scenario=scen, difficulty="hard" if scen in HARD else "easy", source_account=src,
                          created_at=(start + timedelta(minutes=0 if lang == "vi" else rng.randint(5, 90))).isoformat(),
                          simulated=1)
                sh, corr = cascade(rng, nw, users, follows, scen)
                nw["correction_after_h"] = corr
                news.append(nw)
                ts0 = datetime.fromisoformat(nw["created_at"])
                for i, s in enumerate(sh):
                    shares_rows.append(dict(share_id=f"{nid}_s{i:03d}", news_id=nid, user_id=s["user_id"],
                                            parent_user_id=s["parent"], depth=s["depth"], t_seconds=round(s["t"], 1),
                                            timestamp=(ts0 + timedelta(seconds=s["t"])).isoformat(),
                                            kind="post" if s["parent"] is None else "repost"))
                idx = {s["user_id"]: i for i, s in enumerate(sh)}
                cascades.append(dict(news_id=nid, pair_id=nw["pair_id"], label=label, lang=lang, title=title,
                                     scenario=scen, difficulty=nw["difficulty"], correction_after_h=corr,
                                     nodes=[dict(i=idx[s["user_id"]], user_id=s["user_id"], kind=U[s["user_id"]]["kind"],
                                                 depth=s["depth"], t_h=round(s["t"] / 3600, 3)) for s in sh],
                                     edges=[[idx[s["parent"]], idx[s["user_id"]]] for s in sh if s["parent"]]))

    def wcsv(name, rows):
        with open(out / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    wcsv("news.csv", news); wcsv("users.csv", users); wcsv("shares.csv", shares_rows)
    wcsv("follows.csv", [dict(follower_id=a, followee_id=b) for a, b in follows])
    (out / "cascades.json").write_text(json.dumps(cascades, ensure_ascii=False), encoding="utf-8")

    db = sqlite3.connect(out / "propagraph_sim.sqlite")
    db.executescript("""
    DROP TABLE IF EXISTS users; DROP TABLE IF EXISTS follows; DROP TABLE IF EXISTS news; DROP TABLE IF EXISTS shares;
    CREATE TABLE users(user_id TEXT PRIMARY KEY, kind TEXT, handle TEXT, display_name TEXT, lang TEXT,
      verified INT, geo_enabled INT, followers INT, friends INT, statuses INT, favourites INT, lists INT,
      account_age_months INT, name_words INT, desc_words INT, created_at TEXT);
    CREATE TABLE follows(follower_id TEXT REFERENCES users, followee_id TEXT REFERENCES users, PRIMARY KEY(follower_id, followee_id));
    CREATE TABLE news(news_id TEXT PRIMARY KEY, pair_id TEXT, topic TEXT, label TEXT, lang TEXT, title TEXT, body TEXT,
      scenario TEXT, difficulty TEXT, source_account TEXT REFERENCES users, created_at TEXT, simulated INT, correction_after_h REAL);
    CREATE TABLE shares(share_id TEXT PRIMARY KEY, news_id TEXT REFERENCES news, user_id TEXT REFERENCES users,
      parent_user_id TEXT, depth INT, t_seconds REAL, timestamp TEXT, kind TEXT);
    CREATE INDEX ix_shares_news ON shares(news_id, t_seconds);
    """)
    for t, rows in [("users", users), ("news", news), ("shares", shares_rows),
                    ("follows", [dict(follower_id=a, followee_id=b) for a, b in follows])]:
        cols = list(rows[0].keys())
        db.executemany(f"INSERT INTO {t}({','.join(cols)}) VALUES({','.join('?' * len(cols))})",
                       [tuple(r[c] for c in cols) for r in rows])
    db.commit(); db.close()
    print(f"users={len(users)} follows={len(follows)} news={len(news)} shares={len(shares_rows)} -> {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="./propagraph_sim"); ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args(); main(a.out, a.seed)

"""Task 4 – Hệ thống 38 thành tựu.

Mỗi thành tựu: (id, tên, mô tả, hàm kiểm tra(city, profile, won)).
`profile` là hồ sơ người chơi (tổng sao, số màn đã qua, thống kê cộng dồn).
"""


def _total_stars(p):
    return sum(v.get("stars", 0) for v in p.get("levels", {}).values())


def _done(p, n):
    return p.get("levels", {}).get(str(n), {}).get("stars", 0) > 0


ACHIEVEMENTS = [
    ("first_build", "Viên gạch đầu tiên", "Xây công trình đầu tiên", lambda c, p, w: c.stats["built"] >= 1),
    ("eco_100", "Phố phường trong lành", "Đạt điểm lá ≥ 100", lambda c, p, w: c.eco >= 100),
    ("green_mayor", "Thị trưởng xanh", "Đạt điểm lá trên 500", lambda c, p, w: c.eco > 500),
    ("architect", "Kiến trúc sư tài ba", "Nâng cấp tối đa 10 chung cư cao tầng (cộng dồn)",
     lambda c, p, w: p.get("totals", {}).get("lv3", 0) + c.stats["lv3"] >= 10),
    ("pop_500", "Thị trấn đông vui", "Dân số đạt 500", lambda c, p, w: c.pop >= 500),
    ("pop_1000", "Thành phố sầm uất", "Dân số đạt 1000", lambda c, p, w: c.pop >= 1000),
    ("pop_2000", "Siêu đô thị", "Dân số đạt 2000", lambda c, p, w: c.pop >= 2000),
    ("rich", "Ngân khố dồi dào", "Có $50.000 trong ngân sách", lambda c, p, w: c.money >= 50000),
    ("wind", "Đón gió", "Sở hữu 5 công trình điện gió",
     lambda c, p, w: c.count("windmill") + c.count("windplant") >= 5),
    ("sun", "Vua mặt trời", "Sở hữu 3 nhà máy điện mặt trời", lambda c, p, w: c.count("solar") >= 3),
    ("clean_100", "100% năng lượng sạch", "Toàn bộ điện là tái tạo, nhu cầu ≥ 50",
     lambda c, p, w: c.demand >= 50 and c.supply >= c.demand and c.renew_supply >= c.supply),
    ("recycler", "Không rác thải", "Xây 3 trạm xử lý rác", lambda c, p, w: c.count("recycle") >= 3),
    ("forest", "Người giữ rừng", "Có 5 khu bảo tồn rừng", lambda c, p, w: c.count("forest") >= 5),
    ("carbon_tax", "Người đánh thuế khói", "Bật thuế carbon", lambda c, p, w: c.policies.is_active("carbon_tax")),
    ("ebus", "Giao thông xanh", "Vận hành xe buýt điện", lambda c, p, w: c.policies.is_active("ebus")),
    ("reforest3", "Phủ xanh đồi trọc", "Chạy 3 chương trình trồng rừng", lambda c, p, w: len(c.policies.programs) >= 3),
    ("smog", "Vượt qua khói bụi", "Sống sót qua một đợt khủng hoảng ô nhiễm", lambda c, p, w: c.stats["smog_survived"] >= 1),
    ("leak", "Ứng cứu kịp thời", "Chi tiền xử lý rò rỉ chất thải", lambda c, p, w: c.stats["leak_fixed"] >= 1),
    ("bubbles", "Nhanh tay", "Thu 50 bong bóng trong một màn", lambda c, p, w: c.stats["bubbles"] >= 50),
    ("three_stars", "Hoàn hảo", "Đạt 3 sao ở một màn", lambda c, p, w: w and c.stars() == 3),
    ("speed", "Thần tốc", "Thắng khi dùng ≤ 50% thời gian",
     lambda c, p, w: w and c.turn <= c.level["turns"] * 0.5),
    ("phase1", "Thị trấn xanh", "Hoàn thành màn 12", lambda c, p, w: _done(p, 12) or (w and c.level["id"] == 12)),
    ("phase2", "Công nghiệp sạch", "Hoàn thành màn 28", lambda c, p, w: _done(p, 28) or (w and c.level["id"] == 28)),
    ("phase3", "Đô thị bền vững", "Hoàn thành màn 48", lambda c, p, w: _done(p, 48) or (w and c.level["id"] == 48)),
    ("stars60", "Nhà sưu tập sao", "Tích lũy 60 sao", lambda c, p, w: _total_stars(p) >= 60),
    ("tech3", "Nhà khoa học", "Hoàn thành 3 nghiên cứu trong một màn", lambda c, p, w: c.stats.get("tech", 0) >= 3),
    ("listener", "Lắng nghe người dân", "Đáp ứng 5 yêu cầu của dân trong một màn",
     lambda c, p, w: c.stats.get("requests", 0) >= 5),
    ("dike", "Vững vàng trước lũ", "Đắp đê chống lũ thành công", lambda c, p, w: c.stats.get("flood_fixed", 0) >= 1),
    ("land5", "Mở mang bờ cõi", "Mua 5 lô đất trong một màn", lambda c, p, w: c.parcels_bought >= 5),
    ("daily", "Thử thách mỗi ngày", "Hoàn thành một thử thách hằng ngày",
     lambda c, p, w: any(v.get("stars") for v in p.get("daily", {}).values())),
    ("boss1", "Người hùng vùng đất", "Hạ một màn trùm",
     lambda c, p, w: any(v.get("stars") for v in p.get("boss", {}).values())),
    ("boss6", "Huyền thoại xanh", "Hạ cả 6 màn trùm",
     lambda c, p, w: sum(1 for v in p.get("boss", {}).values() if v.get("stars")) >= 6),
    ("metro", "Không còn kẹt xe", "Có tàu điện ngầm, dân ≥ 1000 mà đường dưới 70% sức chứa",
     lambda c, p, w: c.count("metro") >= 1 and c.pop >= 1000 and c.congestion < 0.7),
    ("water", "Nước sạch mọi nhà", "Có ≥ 2 nhà máy nước và đủ nước cho dân ≥ 800",
     lambda c, p, w: c.count("water_plant") >= 2 and c.pop >= 800 and c.water_supply >= c.water_demand),
    ("investor", "Nhà đầu tư", "Sở hữu tổng cộng 10 bậc nâng cấp thành phố",
     lambda c, p, w: sum(p.get("perks", {}).values()) >= 10),
    ("safe_city", "Thành phố an toàn", "Dân ≥ 600 và mọi nhà ở đều có cứu hỏa, an ninh, y tế",
     lambda c, p, w: c.pop >= 600 and all(c.society.coverage[k] >= 0.999 for k in ("fire", "police", "health"))),
    ("full_jobs", "Ai cũng có việc", "Dân ≥ 500 mà thất nghiệp dưới 5%",
     lambda c, p, w: bool(c.society.J) and c.pop >= 500 and c.society.unemployment < 0.05),
    ("exporter", "Xuất khẩu điện sạch", "Thu ≥ $100 mỗi lượt nhờ bán điện, nước",
     lambda c, p, w: c.society.trade_income >= 100),
]

assert len(ACHIEVEMENTS) == 38
BY_ID = {a[0]: a for a in ACHIEVEMENTS}


def check(city, profile, won=False):
    """Trả về danh sách id thành tựu mới mở khóa."""
    have = set(profile.setdefault("achievements", []))
    new = []
    for aid, _name, _desc, fn in ACHIEVEMENTS:
        if aid in have:
            continue
        try:
            ok = fn(city, profile, won)
        except Exception:
            ok = False
        if ok:
            profile["achievements"].append(aid)
            new.append(aid)
    return new

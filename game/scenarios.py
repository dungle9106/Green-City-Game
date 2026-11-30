"""Kịch bản giáo dục: tình huống dựa trên các vấn đề môi trường có thật ở Việt Nam.

Mỗi kịch bản là một màn chơi dựng sẵn (như màn trùm) kèm các mẩu "Bạn có biết" hiện ở bảng giới thiệu
và lần lượt hiện trong lúc chơi (mỗi FACT_EVERY lượt). Thông tin được viết ở mức khái quát, chỉ nêu
những điều đã được công bố rộng rãi; số liệu trong game là số liệu trò chơi, không phải số liệu thật.
Tất cả kịch bản mở sẵn (không cần sao); thắng lần đầu được thêm sao để mua nâng cấp.
"""
from .levels import unlocked_for, LEVEL_TUNING

FACT_EVERY = 8      # số lượt giữa hai mẩu "Bạn có biết"


def _homes(*cells, lv=0):
    return [("house", x, y, lv) for x, y in cells]


SCENARIOS = [
    {"id": "saigon_flood", "name": "Sài Gòn chống ngập", "land": "ven_bien", "turns": 64, "money": 12000,
     "co2": 60, "waste": 40, "disaster_mult": 3.0,
     "story": "Triều cường và mưa lớn khiến nhiều khu phố ngập sâu. Hãy phủ xanh thành phố, giữ cho nhà cửa "
              "không bị hư hỏng và vẫn đón thêm cư dân mới.",
     "preset": _homes((0, 0), (1, 0), (0, 1), (1, 1), (3, 0), (4, 0), (3, 1), (6, 3), (7, 3), (9, 0), (10, 0))
     + [("office", 6, 0, 0), ("shop", 4, 1, 0)],
     "goals": [("n_forest", ">=", 4, "Có ≥ 4 rừng bảo tồn"), ("n_park", ">=", 3, "Xây ≥ 3 công viên"),
               ("pop", ">=", 1300, "Dân số ≥ 1300"), ("eco", ">=", 160, "Điểm lá ≥ 160"),
               ("abandoned", "<=", 0, "Không có công trình hỏng / bỏ hoang")],
     "facts": ["Nhiều khu vực ở TP.HCM có địa hình thấp, nên dễ ngập khi triều cường xảy ra cùng lúc với mưa lớn.",
               "Cây xanh, công viên và mặt đất thấm nước giúp giữ lại nước mưa, giảm lượng nước chảy tràn trên đường phố.",
               "Rừng ngập mặn Cần Giờ được UNESCO công nhận là Khu dự trữ sinh quyển thế giới vào năm 2000.",
               "Rừng ngập mặn ven biển giúp giảm sức mạnh của sóng và bảo vệ bờ biển khỏi xói lở."]},
    {"id": "hanoi_air", "name": "Hà Nội trời xanh", "land": "dong_bang", "turns": 70, "money": 13000,
     "co2": 230, "waste": 50,
     "story": "Những ngày mùa đông, bụi mịn phủ kín bầu trời thủ đô. Giảm khói xe và khói nhà máy để người dân "
              "lại được hít thở không khí trong lành.",
     "preset": [("coal", 0, 0, 0), ("factory", 6, 6, 0), ("office", 3, 6, 0), ("office", 4, 6, 0)]
     + _homes((3, 0), (4, 0), (3, 1), (4, 1), (0, 3), (1, 3), (0, 4), (9, 9), (10, 9), (9, 10), lv=1),
     "goals": [("aqi", "<=", 45, "AQI ≤ 45"), ("n_ev_station", ">=", 3, "Có ≥ 3 trạm sạc xe điện"),
               ("ebus", ">=", 1, "Vận hành xe buýt điện"), ("pop", ">=", 1450, "Dân số ≥ 1450"),
               ("eco", ">=", 150, "Điểm lá ≥ 150")],
     "facts": ["Bụi mịn PM2.5 là các hạt nhỏ hơn 2,5 micromet, đủ nhỏ để đi sâu vào phổi.",
               "Năm 2021, Tổ chức Y tế Thế giới (WHO) khuyến nghị nồng độ PM2.5 trung bình năm không nên vượt quá 5 µg/m³.",
               "Khí thải giao thông, sản xuất công nghiệp và việc đốt rác, đốt rơm rạ đều góp phần làm tăng bụi mịn.",
               "Xe buýt, tàu điện và xe điện giúp giảm khí thải so với việc mỗi người đi một xe máy chạy xăng."]},
    {"id": "mekong_salt", "name": "Miền Tây mùa hạn mặn", "land": "kho_han", "turns": 60, "money": 12000,
     "co2": 70, "waste": 40, "disaster_mult": 2.5,
     "story": "Mùa khô kéo dài, nước mặn lấn sâu vào kênh rạch, nước ngọt ngày càng hiếm. Bảo đảm nước sạch "
              "cho mọi nhà mà vẫn giữ được ruộng vườn xanh tốt.",
     "preset": _homes((0, 0), (1, 0), (0, 1), (1, 1), (3, 3), (4, 3), (3, 4), (6, 0), (7, 0), (6, 1), lv=1)
     + [("factory", 9, 9, 0), ("shop", 4, 4, 0)],
     "goals": [("water_ok", ">=", 1, "Đủ nước cho thành phố"), ("n_water_plant", ">=", 3, "Có ≥ 3 nhà máy nước"),
               ("pop", ">=", 1550, "Dân số ≥ 1550"), ("eco", ">=", 190, "Điểm lá ≥ 190"),
               ("water_pol", "<=", 0, "Không còn nước bẩn")],
     "facts": ["Mùa khô 2019–2020, xâm nhập mặn ở Đồng bằng sông Cửu Long được đánh giá là rất nghiêm trọng.",
               "Trữ nước ngọt trong mùa mưa và dùng nước tiết kiệm giúp người dân vượt qua mùa khô.",
               "Nước thải công nghiệp chưa xử lý làm ô nhiễm nguồn nước, khiến nước sạch càng khan hiếm.",
               "Nhà máy nước lọc và khử trùng nước để người dân có nước an toàn cho sinh hoạt."]},
    {"id": "highland_green", "name": "Cao nguyên giữ rừng", "land": "cao_nguyen", "turns": 66, "money": 13000,
     "co2": 90, "waste": 40,
     "story": "Thành phố trên cao nguyên lớn nhanh, đồi rừng bị thay bằng bê tông và đường phố ngày càng đông xe. "
              "Phát triển mà vẫn giữ rừng xanh và không khí mát lành.",
     "preset": [("office", 0, 0, 1), ("office", 1, 0, 1), ("mall", 6, 6, 0)]
     + _homes((3, 0), (4, 0), (3, 1), (4, 1), (0, 3), (1, 3), (0, 4), (1, 4), (9, 6), (10, 6), lv=1),
     "goals": [("n_forest", ">=", 5, "Có ≥ 5 rừng bảo tồn"), ("traffic", "<=", 70, "Kẹt xe ≤ 70% sức chứa"),
               ("pop", ">=", 1400, "Dân số ≥ 1400"), ("eco", ">=", 230, "Điểm lá ≥ 230")],
     "facts": ["Cây xanh hấp thụ CO₂ và tạo bóng mát, giúp giảm hiệu ứng \"đảo nhiệt\" ở đô thị.",
               "Bê tông và nhựa đường hấp thụ nhiệt ban ngày và tỏa ra vào ban đêm, làm thành phố nóng hơn vùng quê.",
               "Rừng đầu nguồn giữ đất, giữ nước, giúp giảm lũ quét và sạt lở khi mưa lớn.",
               "Phương tiện công cộng chở được nhiều người hơn trên cùng một diện tích mặt đường."]},
    {"id": "zero_waste", "name": "Thành phố không rác", "land": "thung_lung", "turns": 60, "money": 12000,
     "co2": 80, "waste": 220,
     "story": "Bãi rác quá tải, mùi hôi lan khắp thung lũng. Xây hệ thống xử lý rác, khuyến khích hạn chế đồ nhựa "
              "và biến rác thành vật liệu xây dựng.",
     "preset": _homes((0, 0), (1, 0), (0, 1), (3, 0), (4, 0), (3, 3), (4, 3), (6, 6), (7, 6), (9, 0), (10, 0))
     + [("shop", 1, 1, 0), ("shop", 4, 4, 0), ("office", 6, 0, 0)],
     "goals": [("waste", "<=", 10, "Rác tồn đọng ≤ 10"), ("n_recycle", ">=", 3, "Có ≥ 3 trạm xử lý rác"),
               ("pol_plastic_ban", ">=", 1, "Bật chính sách hạn chế đồ nhựa"), ("pop", ">=", 1250, "Dân số ≥ 1250"),
               ("eco", ">=", 160, "Điểm lá ≥ 160")],
     "facts": ["Phân loại rác tại nguồn giúp tái chế được nhiều hơn và giảm lượng rác phải chôn lấp.",
               "Túi ni lông và đồ nhựa dùng một lần phải mất rất nhiều năm mới phân hủy trong tự nhiên.",
               "Rác hữu cơ có thể ủ thành phân bón, rác xây dựng có thể nghiền làm vật liệu mới.",
               "Rác tồn đọng gây mùi, thu hút ruồi muỗi và có thể làm ô nhiễm đất, nước ngầm."]},
    {"id": "net_zero", "name": "Cam kết Net Zero", "land": "dong_bang", "turns": 70, "money": 15000,
     "co2": 160, "waste": 40,
     "story": "Thành phố cam kết đạt phát thải ròng bằng 0. Dần thay nhà máy nhiệt điện than bằng điện sạch, "
              "trồng thêm rừng mà vẫn đủ điện cho dân cư đông đúc.",
     "preset": [("coal", 0, 0, 0), ("coal", 12, 12, 0), ("factory", 6, 6, 0)]
     + _homes((3, 0), (4, 0), (3, 1), (4, 1), (0, 3), (1, 3), (9, 9), (10, 9), (9, 10), (10, 10), lv=1),
     "goals": [("renew_share", ">=", 100, "Điện tái tạo 100%"), ("n_coal", "<=", 0, "Không còn nhiệt điện than"),
               ("net_co2", "<=", -10, "Hấp thụ CO₂ nhiều hơn thải ra ≥ 10"), ("supply_ok", ">=", 1, "Đủ điện cho thành phố"),
               ("pop", ">=", 1650, "Dân số ≥ 1650"), ("eco", ">=", 230, "Điểm lá ≥ 230")],
     "facts": ["Tại Hội nghị COP26 năm 2021, Việt Nam cam kết đạt mức phát thải ròng bằng 0 vào năm 2050.",
               "\"Phát thải ròng bằng 0\" nghĩa là lượng khí nhà kính thải ra được cân bằng bởi lượng được hấp thụ hoặc loại bỏ.",
               "Điện gió và điện mặt trời không thải CO₂ khi vận hành, khác với nhiệt điện than.",
               "Pin lưu trữ giúp giữ điện tái tạo dư để dùng khi trời lặng gió hoặc không có nắng."]},
]

BY_ID = {S["id"]: S for S in SCENARIOS}


def scenario_level(sid):
    S = BY_ID[sid]
    L = {"id": 0, "mode": "scenario", "scenario": sid, "name": "Kịch bản: " + S["name"],
         "seed": 7000 + SCENARIOS.index(S) * 131, "unlocked": unlocked_for(48), "hint": S["story"],
         "preset": list(S["preset"]), "land": S["land"], "stars_req": 0, "phase": 3, "size": 14,
         "money": S["money"], "mat": 220, "turns": S["turns"], "co2": S["co2"], "waste": S["waste"],
         "goals": list(S["goals"]), "eco_star": 120, "disaster_mult": S.get("disaster_mult", 1.0),
         "facts": list(S["facts"])}
    L["star_turns"] = int(L["turns"] * LEVEL_TUNING["star_turns_ratio"])
    return L


def fact_for(level, turn):
    """Mẩu "Bạn có biết" hiện ở lượt này (None nếu không đến lượt)."""
    facts = level.get("facts")
    if not facts or turn <= 0 or turn % FACT_EVERY:
        return None
    return facts[(turn // FACT_EVERY - 1) % len(facts)]

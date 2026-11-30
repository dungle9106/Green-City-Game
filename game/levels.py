"""Task 4 – 48 cấp độ chiến dịch, sinh theo công thức 3 giai đoạn.

  1 – 12 : Khởi đầu – Thị trấn xanh   (thu hút dân, đường đi dạo, giữ Eco không âm)
  13 – 28: Phát triển – Công nghiệp & năng lượng (cân bằng nhà máy / tái tạo, quản lý CO₂)
  29 – 48: Thử thách – Siêu đô thị bền vững (thời gian khắt khe, mục tiêu tài chính lớn,
           điểm môi trường bắt buộc đạt mức 3 sao)

Các hệ số trong LEVEL_TUNING có thể chỉnh và kiểm chứng bằng tools/simulate.py.
"""

LEVEL_TUNING = {
    "p1": {"pop": (80, 420), "turns": (40, 50), "money": (4200, 5000), "eco_star": (20, 80), "income": (80, 480)},
    "p2": {"pop": (380, 900), "turns": (55, 68), "money": (6000, 8000), "aqi": (130, 95),
           "cash": (4000, 15000), "eco_star": (80, 160), "income": (500, 1150)},
    "p3": {"pop": (900, 1900), "turns": (68, 85), "money": (9000, 12000), "aqi": (95, 70),
           "cash": (15000, 45000), "eco_min": (60, 220), "income": (1100, 1600)},
    "star_turns_ratio": 0.7,
}

UNLOCKS = [
    (1, ["house", "walkway", "park", "windmill", "workshop", "water_tower"]),
    (2, ["community_garden", "rain_tank"]),
    (2, ["shop"]),
    (3, ["office", "tech", "townhouse"]),
    (4, ["forest", "fire_station", "compost"]),
    (5, ["school"]),
    (6, ["recycle", "policy:reforest", "bus_stop", "bike_station"]),
    (7, ["police", "library"]),
    (8, ["farmers_market"]),
    (9, ["fountain", "clinic"]),
    (8, ["windplant", "water_plant"]),
    (11, ["pond"]),
    (9, ["policy:plastic_ban"]),
    (10, ["ev_station", "policy:bike_lane", "hospital"]),
    (11, ["policy:peak_saving"]),
    (13, ["factory", "coal", "solar", "policy:carbon_tax", "policy:pause_factory", "textile"]),
    (14, ["battery", "hydro"]),
    (15, ["hotel"]),
    (16, ["policy:ebus", "biomass"]),
    (17, ["incinerator"]),
    (18, ["mall", "metro"]),
    (20, ["policy:rooftop_solar"]),
    (21, ["eco_village"]),
    (24, ["tech_park"]),
]

PHASES = {1: "Khởi đầu – Thị trấn xanh", 2: "Phát triển – Công nghiệp & năng lượng",
          3: "Thử thách – Siêu đô thị bền vững"}

HINTS = {
    1: "Xây nhà riêng để đón dân. Đặt đường đi dạo/công viên sát nhà để tăng tiền thuê!",
    2: "Mỗi ngôi nhà cần điện và nước – xây cối xay gió, tháp nước khi chỉ số chuyển đỏ.",
    3: "Khu văn phòng lãi cao nhưng cần nhiều dân làm khách hàng. Mở bảng Ngân sách (phím B) để chỉnh thuế, bán điện dư.",
    4: "Khu bảo tồn rừng hút CO₂ mạnh. Thành phố đông dân dễ cháy nổ: đặt trạm cứu hỏa giữa khu nhà.",
    5: "Trường học làm dân vui hơn và tăng tiền thuê các nhà sát bên.",
    7: "Dân đông thì cần an ninh: đồn công an giúp dân yên tâm và cửa hàng không bị trộm.",
    9: "Nhà toàn nhà ở mà ít chỗ làm thì dân thất nghiệp. Cửa hàng, văn phòng, xưởng đều tạo việc làm.",
    6: "Rác tích tụ làm giảm điểm lá – xây trạm xử lý rác. Đường đông xe thì xây trạm xe buýt.",
    10: "Bệnh viện phủ sóng bán kính 4 ô: thiếu y tế thì dân kém vui. Trạm sạc xe điện cắt bớt khói xe.",
    14: "Trạm pin lưu trữ tăng 15% sản lượng điện gió/mặt trời – vô dụng nếu chưa có điện tái tạo.",
    20: "Chính sách điện mặt trời áp mái: thành phố càng nhiều nhà càng dư điện sạch.",
    13: "Nhà máy hóa chất rất nhiều tiền nhưng ô nhiễm, ồn, làm bẩn nguồn nước và cần nhiều công nhân: đặt xa khu dân cư!",
    18: "Thành phố lớn dễ kẹt xe: ga tàu điện ngầm chở được rất nhiều người.",
    16: "Thử chính sách xe buýt điện và thuế carbon – nhớ là có độ trễ vài lượt.",
    29: "Siêu đô thị: phải giữ điểm lá ở mức 3 sao mới được tính là hoàn thành.",
}


# Mỗi khối 4 màn thuộc một vùng đất (đặc tính vùng nằm ở mục "lands" của balance.json).
# Giai đoạn 1 chưa có điện mặt trời nên không dùng các vùng lợi về nắng.
LAND_BLOCKS = ["dong_bang", "ven_bien", "ngap_man",
               "cao_nguyen", "thung_lung", "kho_han", "ven_bien",
               "ngap_man", "cao_nguyen", "thung_lung", "kho_han", "ven_bien"]


def lerp(a, b, t):
    return a + (b - a) * t


def _round(v, step):
    return int(round(v / step) * step)


def _polluted_preset(size, i):
    """Thị trấn đang ô nhiễm có sẵn (dùng cho giai đoạn 2-3)."""
    p = [("factory", 0, 0, 0), ("coal", 0, 3, 0), ("house", 3, 0, 0), ("house", 3, 1, 0), ("office", 4, 0, 0)]
    if i % 3 == 0:
        p += [("factory", 3, 3, 0), ("house", 6, 0, 0), ("house", 7, 0, 0)]
    return p


def _income_goal(c, t):
    """Nhiệm vụ "Thu nhập ≥ X xu/lượt" (thu nhập ròng sau phí duy trì)."""
    v = _round(lerp(*c.get("income", (0, 0)), t), 10)
    return ("income", ">=", v, "Thu nhập ≥ %d xu/lượt" % v)


SIG = "◆ "   # đánh dấu nhiệm vụ đặc trưng của màn

# Nhiệm vụ đặc trưng: mỗi màn một nhiệm vụ riêng, lấy lần lượt từ danh sách của giai đoạn
# (bỏ qua nhiệm vụ cần công trình/chính sách chưa mở ở màn đó). Mỗi mục: (màn mở sớm nhất, điều kiện, hàm tạo).
# Điều kiện "odd"/"even": chỉ dùng cho màn không có thị trấn ô nhiễm có sẵn (preset).
SIGNATURES = {
    1: [(1, None, lambda n: ("bubbles", ">=", 4 + n // 2, "Thu ≥ %d bong bóng" % (4 + n // 2))),
        (2, None, lambda n: ("n_shop", ">=", 2, "Xây ≥ 2 cửa hàng")),
        (1, None, lambda n: ("n_windmill", ">=", 2, "Có ≥ 2 cối xay gió")),
        (4, None, lambda n: ("n_forest", ">=", 1, "Có ≥ 1 rừng bảo tồn")),
        (1, None, lambda n: ("n_park", ">=", 2, "Xây ≥ 2 công viên")),
        (3, None, lambda n: ("eco_upgrades", ">=", 1, "Nâng hạng xanh ≥ 1 tòa nhà")),
        (6, None, lambda n: ("reforest", ">=", 1, "Chạy ≥ 1 chương trình trồng rừng")),
        (1, None, lambda n: ("mat", ">=", 40 + 10 * n, "Tích trữ ≥ %d vật liệu" % (40 + 10 * n))),
        (6, None, lambda n: ("n_apart", ">=", 2, "Nâng ≥ 2 nhà lên Chung cư")),
        (8, None, lambda n: ("n_windplant", ">=", 1, "Có ≥ 1 trang trại điện gió")),
        (6, None, lambda n: ("n_recycle", ">=", 1, "Có ≥ 1 trạm xử lý rác")),
        (1, None, lambda n: ("happy", ">=", 95, "Độ hài lòng ≥ 95%"))],
    2: [(13, None, lambda n: ("n_windplant", ">=", 1, "Có ≥ 1 trang trại điện gió")),
        (13, "odd", lambda n: ("n_coal", "<=", 0, "Không xây nhiệt điện than")),
        (13, None, lambda n: ("n_recycle", ">=", 2, "Có ≥ 2 trạm xử lý rác")),
        (13, None, lambda n: ("eco_upgrades", ">=", 3, "Nâng hạng xanh ≥ 3 tòa nhà")),
        (16, None, lambda n: ("ebus", ">=", 1, "Vận hành xe buýt điện")),
        (13, None, lambda n: ("reforest", ">=", 2, "Chạy ≥ 2 chương trình trồng rừng")),
        (13, None, lambda n: ("n_shop", ">=", 4, "Xây ≥ 4 cửa hàng")),
        (13, "odd", lambda n: ("abandoned", "<=", 0, "Không có công trình bị bỏ hoang")),
        (13, None, lambda n: ("n_office", ">=", 3, "Có ≥ 3 khu văn phòng")),
        (13, None, lambda n: ("n_apart", ">=", 4, "Nâng ≥ 4 nhà lên Chung cư")),
        (13, None, lambda n: ("n_forest", ">=", 1, "Có ≥ 1 rừng bảo tồn")),
        (13, None, lambda n: ("bubbles", ">=", 15, "Thu ≥ 15 bong bóng")),
        (13, None, lambda n: ("mat", ">=", 150, "Tích trữ ≥ 150 vật liệu")),
        (13, None, lambda n: ("n_workshop", ">=", 2, "Có ≥ 2 xưởng vật liệu")),
        (13, None, lambda n: ("waste", "<=", 15, "Rác tồn đọng ≤ 15")),
        (13, None, lambda n: ("happy", ">=", 100, "Độ hài lòng ≥ 100%"))],
    3: [(29, None, lambda n: ("n_apart", ">=", 3, "Nâng ≥ 3 nhà lên Chung cư")),
        (29, None, lambda n: ("ebus", ">=", 1, "Vận hành xe buýt điện")),
        (29, "even", lambda n: ("n_coal", "<=", 0, "Không xây nhiệt điện than")),
        (29, None, lambda n: ("n_solar", ">=", 3, "Có ≥ 3 trang trại điện mặt trời")),
        (29, None, lambda n: ("eco_upgrades", ">=", 5, "Nâng hạng xanh ≥ 5 tòa nhà")),
        (29, None, lambda n: ("n_mall", ">=", 2, "Có ≥ 2 TT thương mại")),
        (29, None, lambda n: ("reforest", ">=", 3, "Chạy ≥ 3 chương trình trồng rừng")),
        (29, "even", lambda n: ("abandoned", "<=", 0, "Không có công trình bị bỏ hoang")),
        (29, None, lambda n: ("n_forest", ">=", 3, "Có ≥ 3 rừng bảo tồn")),
        (29, None, lambda n: ("mat", ">=", 200, "Tích trữ ≥ 200 vật liệu")),
        (29, None, lambda n: ("n_recycle", ">=", 3, "Có ≥ 3 trạm xử lý rác")),
        (29, None, lambda n: ("waste", "<=", 10, "Rác tồn đọng ≤ 10")),
        (29, None, lambda n: ("bubbles", ">=", 25, "Thu ≥ 25 bong bóng")),
        (29, None, lambda n: ("n_workshop", ">=", 2, "Có ≥ 2 xưởng vật liệu")),
        (29, None, lambda n: ("n_windplant", ">=", 3, "Có ≥ 3 trang trại điện gió")),
        (29, None, lambda n: ("n_park", ">=", 3, "Xây ≥ 3 công viên")),
        (29, None, lambda n: ("happy", ">=", 100, "Độ hài lòng ≥ 100%")),
        (29, None, lambda n: ("n_shop", ">=", 4, "Xây ≥ 4 cửa hàng")),
        (29, None, lambda n: ("n_office", ">=", 4, "Có ≥ 4 khu văn phòng")),
        (29, None, lambda n: ("n_walkway", ">=", 4, "Có ≥ 4 đường đi dạo"))],
}


def _signature(n, phase, used):
    """Nhiệm vụ đặc trưng cho màn n: mục đầu tiên trong danh sách giai đoạn mà các màn trước chưa dùng.
    Dùng hết thì bắt đầu vòng mới (nhưng vẫn khác loại với màn ngay trước)."""
    pool = [mk(n) for lv, cond, mk in SIGNATURES[phase]
            if n >= lv and not (cond == "odd" and n % 2 == 0) and not (cond == "even" and n % 2 == 1)]
    fresh = [g for g in pool if g[0] not in used]
    if not fresh:
        last = used[-1] if used else None
        del used[:]
        fresh = [g for g in pool if g[0] != last]
    g = fresh[0]
    used.append(g[0])
    return (g[0], g[1], g[2], SIG + g[3])


def unlocked_for(n):
    out = []
    for lv, items in UNLOCKS:
        if n >= lv:
            out += items
    return out


def build_levels(tuning=None):
    T = tuning or LEVEL_TUNING
    levels = []
    used = {}   # loại nhiệm vụ đặc trưng đã dùng trong từng giai đoạn
    for n in range(1, 49):
        L = {"id": n, "seed": 1000 + n * 37, "unlocked": unlocked_for(n), "hint": HINTS.get(n, ""), "preset": [],
             "land": LAND_BLOCKS[(n - 1) // 4],
             # màn đầu mỗi vùng đất cần đủ tổng số sao mới vào được
             "stars_req": (n - 1) // 4 * T.get("region_stars", 5) if (n - 1) % 4 == 0 else 0}
        if n <= 12:
            t = (n - 1) / 11.0
            c = T["p1"]
            L.update(phase=1, size=10, money=_round(lerp(*c["money"], t), 100),
                     turns=int(lerp(*c["turns"], t)), eco_star=_round(lerp(*c["eco_star"], t), 5))
            pop = _round(lerp(*c["pop"], t), 10)
            L["goals"] = [("pop", ">=", pop, "Dân số ≥ %d" % pop),
                          ("eco", ">=", 0, "Điểm lá không âm")]
            if n <= 8:   # màn hướng dẫn: đếm số nhà; về sau bản đồ cần chỗ cho văn phòng
                houses = max(3, int(round(pop / 50.0)))
                L["goals"].insert(0, ("n_house", ">=", houses, "Xây ≥ %d căn nhà" % houses))
            if n in (5, 8, 11):
                L["goals"].append(_income_goal(c, t))
            if n >= 2:
                L["goals"].append(("n_eco", ">=", 2 + n // 3, "Công trình sinh thái ≥ %d" % (2 + n // 3)))
            if n >= 6:
                L["goals"].append(("supply_ok", ">=", 1, "Đủ điện cho thành phố"))
            if n >= 9:
                k = 2 if n == 12 else 1
                L["goals"].append(("n_office", ">=", k, "Có ≥ %d khu văn phòng" % k))
        elif n <= 28:
            t = (n - 13) / 15.0
            c = T["p2"]
            L.update(phase=2, size=12, money=_round(lerp(*c["money"], t), 100),
                     turns=int(lerp(*c["turns"], t)), eco_star=_round(lerp(*c["eco_star"], t), 5))
            pop = _round(lerp(*c["pop"], t), 10)
            aqi = _round(lerp(*c["aqi"], t), 5)
            cash = _round(lerp(*c["cash"], t), 500)
            L["goals"] = [("pop", ">=", pop, "Dân số ≥ %d" % pop),
                          ("money", ">=", cash, "Ngân sách ≥ $%d" % cash),
                          ("aqi", "<=", aqi, "AQI ≤ %d" % aqi),
                          ("supply_ok", ">=", 1, "Đủ điện cho thành phố")]
            if n >= 20:
                share = _round(lerp(30, 60, (n - 20) / 8.0), 5)
                L["goals"].append(("renew_share", ">=", share, "Điện tái tạo ≥ %d%%" % share))
            if n % 2 == 1:
                L["goals"].append(_income_goal(c, t))
            if n % 2 == 0:
                L["preset"] = _polluted_preset(12, n)
                L["co2"] = 120
                L["waste"] = 40
        else:
            t = (n - 29) / 19.0
            c = T["p3"]
            eco_min = _round(lerp(*c["eco_min"], t), 10)
            L.update(phase=3, size=14, money=_round(lerp(*c["money"], t), 100),
                     turns=int(lerp(*c["turns"], t)), eco_star=eco_min)
            pop = _round(lerp(*c["pop"], t), 10)
            aqi = _round(lerp(*c["aqi"], t), 5)
            cash = _round(lerp(*c["cash"], t), 500)
            L["goals"] = [("pop", ">=", pop, "Dân số ≥ %d" % pop),
                          ("money", ">=", cash, "Ngân sách ≥ $%d" % cash),
                          ("aqi", "<=", aqi, "AQI ≤ %d" % aqi),
                          ("eco", ">=", eco_min, "Điểm lá ≥ %d (3 sao môi trường)" % eco_min),
                          ("supply_ok", ">=", 1, "Đủ điện cho thành phố")]
            if n % 2 == 0:
                L["goals"].append(_income_goal(c, t))
            if n % 2 == 1:
                L["preset"] = _polluted_preset(14, n)
                L["co2"] = 160
                L["waste"] = 60
        L["goals"].append(_signature(n, L["phase"], used.setdefault(L["phase"], [])))
        L["star_turns"] = int(L["turns"] * T["star_turns_ratio"])
        L["name"] = "Màn %d" % n
        levels.append(L)
    return levels


LANDS = ["dong_bang", "ven_bien", "ngap_man", "cao_nguyen", "thung_lung", "kho_han"]


def sandbox_level(land="dong_bang", unlimited=False, disasters=True, seed=None):
    """Chế độ Tự do: mở hết công trình, không mục tiêu, không giới hạn lượt, bản đồ rộng."""
    return {"id": 0, "mode": "sandbox", "name": "Chế độ Tự do", "seed": seed if seed is not None else 777,
            "unlocked": unlocked_for(48), "hint": "", "preset": [], "land": land, "stars_req": 0,
            "phase": 3, "size": 14, "margin": 6, "money": 1_000_000 if unlimited else 30000,
            "mat": 100000 if unlimited else 400, "leaf": 500 if unlimited else 40,
            "turns": 10 ** 6, "eco_star": 0, "star_turns": 0, "goals": [], "no_disasters": not disasters}


# Luật đặc biệt của thử thách ngày: (id, mô tả, hàm sửa màn)
def _rm(L, *kinds):
    L["unlocked"] = [k for k in L["unlocked"] if k not in kinds]


def _scale_goal(L, key, k, step):
    L["goals"] = [(g[0], g[1], int(round(g[2] * k / step) * step),
                   g[3].replace("%d" % g[2], "%d" % int(round(g[2] * k / step) * step))) if g[0] == key else g
                  for g in L["goals"]]


DAILY_RULES = [
    ("no_coal", "Cấm nhiệt điện than", lambda L: _rm(L, "coal")),
    ("clean", "Chỉ năng lượng sạch: cấm nhiệt điện than và nhà máy hóa chất", lambda L: _rm(L, "coal", "factory")),
    ("tight", "Ngân sách eo hẹp: tiền đầu màn −30%, mục tiêu ngân sách −20%",
     lambda L: (L.update(money=int(L["money"] * 0.7)), _scale_goal(L, "money", 0.8, 500))),
    ("rush", "Chạy đua thời gian: ít hơn 20% lượt chơi, tiền đầu màn +20%",
     lambda L: L.update(turns=int(L["turns"] * 0.8), money=int(L["money"] * 1.2))),
    ("no_land", "Không được mở rộng đất", lambda L: L.update(no_expand=True)),
    ("storms", "Mùa thiên tai: thiên tai xảy ra nhiều gấp 3", lambda L: L.update(disaster_mult=3.0)),
]


def daily_level(date_key):
    """Thử thách hằng ngày: cùng ngày → cùng màn, vùng đất, luật và chuỗi sự kiện cho mọi người chơi.
    date_key là số dạng YYYYMMDD."""
    import copy
    import random
    r = random.Random(date_key)
    base = LEVELS[r.randrange(12, 40)]
    L = copy.deepcopy(base)
    L["land"] = r.choice(LANDS)
    rule = r.choice(DAILY_RULES)
    rule[2](L)
    L.update(id=0, mode="daily", date=date_key, rule=rule[1], rule_id=rule[0], stars_req=0,
             seed=date_key % 100000, base_id=base["id"],
             name="Thử thách %02d/%02d" % (date_key % 100, date_key // 100 % 100))
    L["star_turns"] = int(L["turns"] * LEVEL_TUNING["star_turns_ratio"])
    L["hint"] = "Luật hôm nay: " + rule[1]
    return L


# ===================================================================================== màn trùm
# Mỗi vùng đất một màn "cứu thành phố": bản đồ 14×14 có sẵn một thành phố đang gặp khủng hoảng.
# Tọa độ preset tính trong vùng đất ban đầu (khối 2×2 bắt đầu ở 0, 3, 6, 9, 12; đường ở 2, 5, 8, 11).
def _homes(*cells, lv=0):
    return [("house", x, y, lv) for x, y in cells]


BOSSES = [
    {"land": "dong_bang", "name": "Thị trấn khói than", "stars_req": 10, "turns": 80, "money": 11000,
     "co2": 200, "waste": 60,
     "story": "Hai nhà máy nhiệt điện than cũ phủ khói lên cả thị trấn. Hãy chuyển sang điện sạch mà vẫn đủ điện "
              "cho người dân đang ở lại.",
     "preset": [("coal", 0, 0, 0), ("coal", 12, 12, 0), ("factory", 6, 6, 0), ("office", 6, 0, 0)]
     + _homes((3, 0), (4, 0), (3, 1), (4, 1), (0, 3), (1, 3), (0, 4), (1, 4), (9, 9), (10, 9), (9, 10), (10, 10)),
     "goals": [("aqi", "<=", 80, "AQI ≤ 80"), ("renew_share", ">=", 60, "Điện tái tạo ≥ 60%"),
               ("pop", ">=", 520, "Dân số ≥ 520"), ("supply_ok", ">=", 1, "Đủ điện cho thành phố")]},
    {"land": "ven_bien", "name": "Cảng biển sau bão", "stars_req": 25, "turns": 52, "money": 12000,
     "co2": 90, "waste": 140, "disaster_mult": 2.0, "cond": 35,
     "story": "Cơn bão vừa đi qua: nhà cửa xuống cấp, rác ngập bờ biển và mùa lũ vẫn chưa hết. Dọn dẹp, sửa nhà "
              "và chuẩn bị cho những đợt nước dâng tiếp theo.",
     "preset": _homes((0, 0), (1, 0), (0, 1), (1, 1), (3, 3), (4, 3), (3, 4), (4, 4), (6, 0), (7, 0), (9, 3), (10, 3))
     + [("shop", 6, 1, 0), ("office", 9, 0, 0)],
     "goals": [("waste", "<=", 20, "Rác tồn đọng ≤ 20"), ("pop", ">=", 1250, "Dân số ≥ 1250"),
               ("eco", ">=", 170, "Điểm lá ≥ 170"), ("money", ">=", 16000, "Ngân sách ≥ $16000"), ("abandoned", "<=", 0, "Không có công trình hỏng / bỏ hoang")]},
    {"land": "ngap_man", "name": "Rừng đước bị tàn phá", "stars_req": 40, "turns": 48, "money": 12000,
     "co2": 160, "waste": 100,
     "story": "Nhà máy hóa chất đã lấn vào rừng ngập mặn. Trồng lại rừng, giảm ô nhiễm và đưa người dân trở về.",
     "preset": [("factory", 6, 6, 0), ("factory", 3, 9, 0), ("coal", 9, 3, 0)]
     + _homes((0, 0), (1, 0), (0, 1), (12, 12), (13, 12), (12, 13)),
     "goals": [("n_forest", ">=", 5, "Có ≥ 5 rừng bảo tồn"), ("eco", ">=", 250, "Điểm lá ≥ 250"),
               ("aqi", "<=", 70, "AQI ≤ 70"), ("pop", ">=", 1050, "Dân số ≥ 1050")]},
    {"land": "cao_nguyen", "name": "Đô thị dốc kẹt xe", "stars_req": 60, "turns": 78, "money": 14000,
     "co2": 120, "waste": 40,
     "story": "Thành phố trên cao nguyên đông đúc, xe cộ nối đuôi nhau cả ngày. Hãy giải tỏa giao thông "
              "trong khi thành phố vẫn tiếp tục lớn lên.",
     "preset": [("office", 0, 0, 1), ("office", 1, 0, 1), ("office", 3, 3, 1), ("office", 4, 3, 1),
                ("mall", 6, 6, 0), ("office", 9, 9, 1), ("office", 10, 9, 1)]
     + _homes((0, 3), (1, 3), (0, 4), (1, 4), (3, 0), (4, 0), (3, 1), (4, 1), (6, 3), (7, 3), (6, 4), (7, 4),
              (9, 6), (10, 6), (9, 7), (10, 7), lv=1),
     "goals": [("traffic", "<=", 75, "Kẹt xe ≤ 75% sức chứa"), ("pop", ">=", 1600, "Dân số ≥ 1600"),
               ("income", ">=", 1500, "Thu nhập ≥ 1500 xu/lượt"), ("aqi", "<=", 90, "AQI ≤ 90")]},
    {"land": "thung_lung", "name": "Thung lũng sương khói", "stars_req": 80, "turns": 52, "money": 13000,
     "co2": 260, "waste": 80,
     "story": "Khói từ hai nhà máy và một nhà máy than bị núi giữ lại, CO₂ tan rất chậm. Làm sạch bầu trời "
              "thung lũng và vẫn giữ ngân sách vững vàng.",
     "preset": [("coal", 0, 12, 0), ("factory", 12, 0, 0), ("factory", 6, 6, 0)]
     + _homes((0, 0), (1, 0), (0, 1), (1, 1), (3, 3), (4, 3), (9, 9), (10, 9), (9, 10), (10, 10)),
     "goals": [("aqi", "<=", 55, "AQI ≤ 55"), ("eco", ">=", 200, "Điểm lá ≥ 200"),
               ("money", ">=", 38000, "Ngân sách ≥ $38000"), ("pop", ">=", 1300, "Dân số ≥ 1300")]},
    {"land": "kho_han", "name": "Thành phố khát nước", "stars_req": 100, "turns": 48, "money": 13000,
     "co2": 100, "waste": 50, "disaster_mult": 3.0,
     "story": "Hạn hán kéo dài, giếng cạn và nhà máy vẫn đòi nước. Bảo đảm nước sạch cho mọi nhà và giữ thành phố xanh.",
     "preset": [("factory", 6, 6, 0), ("factory", 12, 12, 0)]
     + _homes((0, 0), (1, 0), (0, 1), (1, 1), (3, 0), (4, 0), (3, 1), (4, 1), (0, 3), (1, 3), (0, 4), (1, 4), lv=1),
     "goals": [("water_ok", ">=", 1, "Đủ nước cho thành phố"), ("pop", ">=", 1550, "Dân số ≥ 1550"),
               ("eco", ">=", 170, "Điểm lá ≥ 170"), ("money", ">=", 22000, "Ngân sách ≥ $22000"), ("supply_ok", ">=", 1, "Đủ điện cho thành phố")]},
]


def boss_level(i):
    """Màn trùm thứ i (0–5)."""
    B = BOSSES[i]
    L = {"id": 0, "mode": "boss", "boss": i, "name": "Trùm: " + B["name"], "seed": 5000 + i * 97,
         "unlocked": unlocked_for(48), "hint": B["story"], "preset": list(B["preset"]), "land": B["land"],
         "stars_req": 0, "phase": 3, "size": 14, "money": B["money"], "mat": 220, "turns": B["turns"],
         "co2": B["co2"], "waste": B["waste"], "goals": list(B["goals"]), "eco_star": 140,
         "preset_cond": B.get("cond"), "disaster_mult": B.get("disaster_mult", 1.0)}
    L["star_turns"] = int(L["turns"] * LEVEL_TUNING["star_turns_ratio"])
    return L


def _default_levels():
    try:
        from .config import load_balance
        return build_levels(load_balance().get("level_tuning"))
    except Exception:
        return build_levels()


LEVELS = _default_levels()

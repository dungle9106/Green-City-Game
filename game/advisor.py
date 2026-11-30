"""Cố vấn "Cô Lá": đọc tình hình thành phố và đưa ra lời khuyên ngắn, kịp thời.

Không phụ thuộc Pygame nên có thể kiểm thử cùng City. `advise(city)` trả về danh sách lời khuyên
theo thứ tự ưu tiên; PlayScene chọn lời khuyên đầu tiên chưa nhắc gần đây (xem `Advisor.pick`).
Mỗi lời khuyên: (id, mức độ, nội dung, công trình liên quan hoặc None).
Mức độ: "bad" (nguy cấp, đỏ) • "warn" (nên xử lý, cam) • "tip" (cơ hội, xanh).
"""
import math

COOLDOWN = {"bad": 8, "warn": 12, "tip": 18}   # số lượt trước khi nhắc lại cùng một lời khuyên
GAP = 3                                          # số lượt tối thiểu giữa hai lời khuyên bất kỳ


def _first(city, pred):
    for b in city.grid.values():
        if pred(b):
            return b
    return None


def _name(city, b):
    d = city.B[b.kind]
    return d["levels"][b.level - 1]["name"] if b.level else d["name"]


def advise(city):
    B = city.B
    out = []

    def add(aid, level, msg, b=None):
        out.append((aid, level, msg, b))

    # ---- nguy cấp
    if city.money < 800 and city.net_income < 0:
        add("money", "bad", "Ngân sách sắp cạn mà mỗi lượt vẫn lỗ %d xu! Xây nhà hoặc cửa hàng để có thu nhập, "
                            "tắt bớt chính sách tốn phí." % -city.net_income)
    if city.demand > 0 and city.supply < city.demand:
        need = math.ceil(city.demand - city.supply)
        src = "điện mặt trời" if city.unlocked("solar") and city.land_mod("solar") > 1 else \
            "nhà máy điện gió" if city.unlocked("windplant") else "cối xay gió"
        add("power", "bad", "Thiếu %d điện: thu nhập giảm và dân kém vui. Hãy xây thêm %s." % (need, src))
    if city.water_demand > 0 and city.water_supply < city.water_demand:
        need = math.ceil(city.water_demand - city.water_supply)
        src = "nhà máy nước" if need > 10 and city.unlocked("water_plant") else "tháp nước"
        add("water", "bad", "Thiếu %d nước: dân kém vui, tiền thuê nhà giảm. Hãy xây thêm %s." % (need, src))
    if city.jam > 0.25:
        fix = []
        if city.unlocked("metro") and city.trips - city.transit_cap > 500:
            fix.append("ga tàu điện ngầm")
        if city.unlocked("bus_stop"):
            fix.append("trạm xe buýt")
        if city.unlocked("policy:bike_lane") and not city.policies.is_on("bike_lane"):
            fix.append("làn xe đạp")
        add("traffic", "warn", "Đường phố kẹt xe (%d%% sức chứa): CO₂ tăng, thương mại ế. %s"
            % (city.congestion * 100, ("Hãy xây " + ", ".join(fix) + ".") if fix else "Bớt nhà máy, văn phòng gần nhau."))
    b = _first(city, lambda b: B[b.kind]["cat"] in ("res", "com") and not b.abandoned and b.local_eco <= -8)
    if b:
        add("polluted", "bad", "%s đang sát nguồn ô nhiễm (môi trường lân cận %+d) và sắp bị bỏ hoang. "
                               "Đặt cây xanh cạnh nhà hoặc dời nhà máy ra xa." % (_name(city, b), b.local_eco), b)
    b = _first(city, lambda b: b.abandoned and not city.is_broken(b))
    if b:
        add("abandoned", "bad", "%s đã bị bỏ hoang vì ô nhiễm. Phá công trình gây ô nhiễm gần đó "
                                "hoặc xây rừng/công viên bên cạnh." % _name(city, b), b)
    b = _first(city, city.is_broken)
    if b:
        add("broken", "bad", "%s đã hỏng hẳn và không còn hoạt động. Phá dỡ để lấy lại đất rồi xây mới."
            % _name(city, b), b)
    if city.aqi >= 120:
        acts = ["xây rừng, công viên"]
        if city.unlocked("policy:carbon_tax") and not city.policies.is_on("carbon_tax"):
            acts.append("bật thuế carbon")
        if city.unlocked("ev_station") and city.count("ev_station") < 3:
            acts.append("xây trạm sạc xe điện")
        add("aqi", "bad", "AQI %d – không khí ô nhiễm, dễ gặp khói bụi. Hãy %s." % (city.aqi, ", ".join(acts)))

    if city.events.is_active("storm") and city.count("windmill") + city.count("windplant") and not city.count("battery"):
        tip = " Trạm pin lưu trữ giúp giữ điện khi có bão." if city.unlocked("battery") else ""
        add("storm", "warn", "Bão làm tua-bin gió giảm công suất trong vài lượt." + tip)

    # ---- xã hội: dịch vụ công, việc làm, tiếng ồn, nước bẩn
    soc = city.society
    for svc, kind, msg in (("health", "hospital", "Nhiều nhà chưa có bệnh viện gần (chỉ %d%% được phủ): dân lo lắng, kém vui. "
                                                  "Xây bệnh viện giữa khu dân cư."),
                           ("police", "police", "An ninh kém: chỉ %d%% nhà ở có đồn công an gần, cửa hàng hay bị trộm. "
                                                "Xây đồn công an."),
                           ("fire", "fire_station", "Chỉ %d%% công trình có trạm cứu hỏa gần: cháy lớn sẽ phá hỏng nhà cửa. "
                                                    "Xây trạm cứu hỏa.")):
        if soc.S.get(svc) and soc.need[svc] > 0.3 and soc.coverage[svc] < 0.6:
            add("svc_" + svc, "warn", msg % (soc.coverage[svc] * 100))
    if soc.J and soc.jobs_need > 0.3 and soc.unemployment > soc.J["tolerance"] + 0.05:
        add("jobs", "warn", "%d%% người lao động đang thất nghiệp. Cửa hàng, văn phòng, xưởng và nhà máy tạo việc làm."
            % (soc.unemployment * 100))
    if soc.J and soc.labor_fill < 0.8:
        add("labor", "warn", "Thiếu công nhân: doanh nghiệp chỉ chạy %d%% công suất. Xây thêm nhà ở để có người làm."
            % (soc.labor_fill * 100))
    if soc.water_pollution > 3:
        fix = "xây nhà máy nước để lọc" if city.unlocked("water_plant") else "bớt nhà máy gây ô nhiễm"
        add("water_pol", "warn", "Nhà máy làm bẩn %d nguồn nước sạch mỗi lượt. Hãy %s hoặc trồng rừng." % (soc.water_pollution, fix))
    b = _first(city, lambda b: B[b.kind]["cat"] == "res" and not b.abandoned and soc.noise_at(city, b) >= 4)
    if b:
        add("noise", "tip", "%s quá ồn (%.1f), tiền thuê bị giảm. Trồng rừng hoặc công viên bên cạnh để làm dịu tiếng ồn."
            % (_name(city, b), soc.noise_at(city, b)), b)
    if soc.trade_open(city) and not soc.export["power"] and city.supply - city.demand > 15:
        add("export", "tip", "Đang dư %d điện. Mở bảng Ngân sách (phím B) để bán điện cho vùng lân cận lấy tiền."
            % (city.supply - city.demand))

    # ---- thời gian
    left = city.level["turns"] - city.turn
    if 0 < left <= max(5, city.level["turns"] // 4):
        miss = [g for g in city.goal_status() if not g[1]]
        if miss:
            add("time", "warn", "Chỉ còn %d lượt! Chưa đạt: %s." % (left, "; ".join(g[0] for g in miss[:2])))

    # ---- nên xử lý
    b = _first(city, lambda b: city.is_worn(b) and city.upgrade_cost(b))
    if b:
        add("worn", "warn", "%s đang xuống cấp, thu nhập giảm. Nâng cấp sẽ cải tạo lại độ bền 100%%."
            % _name(city, b), b)
    else:
        b = _first(city, city.is_worn)
        if b:
            add("worn", "warn", "%s đang xuống cấp và sẽ hỏng khi độ bền về 0%%. Chuẩn bị tiền để phá dỡ, xây mới."
                % _name(city, b), b)
    if city.waste > 30 and city.waste_gen > city.waste_proc:
        fix = "xây trạm xử lý rác" if city.unlocked("recycle") else "bớt công trình nhiều rác"
        if city.unlocked("policy:plastic_ban") and not city.policies.is_on("plastic_ban"):
            fix += " hoặc bật chính sách hạn chế đồ nhựa"
        add("waste", "warn", "Rác tăng %.0f mỗi lượt và đang làm giảm điểm lá. Hãy %s."
            % (city.waste_gen - city.waste_proc, fix))
    if city.eco < 0:
        add("eco", "warn", "Điểm lá đang âm (%d). Xây đường đi dạo, công viên sát nhà: vừa tăng lá vừa tăng tiền thuê."
            % city.eco)
    if city.count_cat("com") and city.customers < 0.6:
        add("customers", "warn", "Thương mại thiếu khách (chỉ %d%% công suất). Xây thêm nhà ở trước khi mở cửa hàng mới."
            % (city.customers * 100))
    if city.mat < 10 and city.mat_income < 6:
        add("mat", "warn", "Sắp hết vật liệu. Xưởng vật liệu không tốn vật liệu để xây và cho thêm +8 mỗi lượt.")
    if city.capacity > 0 and city.happy < 0.85:
        fix = "xây trường học" if city.unlocked("school") else "giảm ô nhiễm, đủ điện và bớt rác"
        add("happy", "warn", "Dân chỉ vui %d%% nên nhà không kín người. Hãy %s." % (city.happy * 100, fix))
    if city.count("battery") and city.renew_supply - city.battery_bonus - city.rooftop <= 0:
        add("battery", "warn", "Trạm pin lưu trữ chỉ hoạt động khi có điện gió hoặc mặt trời để tích trữ.")

    # ---- cơ hội
    req = next((r for r in city.requests.active if r["left"] <= 3), None)
    if req:
        from .citizens import TYPES
        add("request", "tip", "Một hộ dân sắp hết kiên nhẫn: \"%s\" (còn %d lượt). Đáp ứng để nhận thưởng tiền và lá xanh."
            % (TYPES[req["type"]][0], req["left"]), req["b"])
    if city.margin and len(city.lots()) <= 3:
        ps = city.buyable_parcels()
        if ps:
            cost = min(city.parcel_cost(p) for p in ps)
            if city.money >= cost:
                add("land", "tip", "Sắp hết đất trống! Bấm nút Mở rộng đất (phím E) để mua thêm lô, giá từ $%d." % cost)
    house =_first(city, lambda b: b.kind == "house" and city.upgrade_cost(b) and not b.abandoned)
    if house:
        cost, leaf, name = city.upgrade_cost(house)
        if city.money >= cost + 300 and city.leaf >= leaf and city.mat >= city.upgrade_mat(house):
            add("upgrade", "tip", "Đủ tiền và lá xanh để nâng một nhà lên %s – chứa nhiều dân hơn mà không tốn đất." % name,
                house)
    if city.turn >= 6 and city.money > 4000 and city.net_income > 0 and city.lots():
        add("rich", "tip", "Ngân sách dồi dào ($%d). Đầu tư thêm nhà ở hoặc cây xanh để về đích sớm, lấy thêm sao."
            % city.money)
    return out


class Advisor:
    """Nhớ lời khuyên đã nói để không lặp lại liên tục."""

    def __init__(self):
        self.said = {}      # id -> lượt đã nói
        self.last = -99

    def pick(self, city):
        if city.turn - self.last < GAP:
            return None
        for item in advise(city):
            aid, level = item[0], item[1]
            if city.turn - self.said.get(aid, -99) >= COOLDOWN[level]:
                self.said[aid] = city.turn
                self.last = city.turn
                return item
        return None

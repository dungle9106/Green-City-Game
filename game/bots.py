"""Các "người chơi ảo" dùng cho script mô phỏng cân bằng (Task 4) và chế độ tự chơi demo.

  balanced – chiến lược hợp lý: đủ điện tái tạo, giữ môi trường, mở rộng dân số, rồi kiếm tiền
  greedy   – chỉ chạy theo tiền: nhà máy hóa chất + nhiệt điện than, bỏ qua môi trường
  random   – xây ngẫu nhiên
"""
import random

from .city import rect_gap


def _goal(city, key):
    for k, op, v, _ in city.level["goals"]:
        if k == key:
            return v
    return None


def _block_used(city, p):
    """Số ô đã dùng trong khối đất 2×2 chứa p: xếp công trình nhỏ gọn lại để chừa chỗ cho công trình lớn."""
    bx, by = p[0] - p[0] % 3, p[1] - p[1] % 3
    return sum(1 for i in range(2) for j in range(2) if (bx + i, by + j) in city.occ)


def _best_lot(city, kind):
    lots = city.lots(kind)
    if not lots:
        return None
    B = city.B
    cat = B[kind]["cat"]
    w, h = city.foot(kind)
    polluters = [b for b in city.grid.values() if B[b.kind].get("aura", {}).get("eco", 0) < 0]
    homes = [b for b in city.grid.values() if B[b.kind]["cat"] in ("res", "com")]

    def dist(a, b):
        return rect_gap(a[0], a[1], w, h, b.x, b.y, b.w, b.h)

    def score(p):
        tidy = 0.05 * _block_used(city, p) if w * h == 1 else 0.0
        if cat == "pub":    # dịch vụ công: phủ được nhiều nhà chưa có dịch vụ nhất
            return tidy + _service_gain(city, kind, p)
        if cat in ("res", "com"):
            s = sum(1 for b in city.neighbors(p[0], p[1], 1, w, h) if B[b.kind]["cat"] == "eco")
            s -= sum(3 for b in polluters if dist(p, b) <= 2)
            s += 0.1 * sum(1 for b in homes if dist(p, b) <= 1)
            return s + tidy
        if B[kind].get("aura", {}).get("eco", 0) < 0 or cat == "ind":
            return min([dist(p, b) for b in homes] or [99])
        if cat == "eco":
            return tidy + sum(1 for b in city.neighbors(p[0], p[1], B[kind]["aura"]["radius"], w, h)
                              if B[b.kind]["cat"] in ("res", "com"))
        return tidy - min([dist(p, b) for b in homes] or [0]) * 0.1  # nhà máy điện sạch: chỗ trống bất kỳ
    return max(lots, key=score)


def _service_gain(city, kind, p):
    """Số dân (theo sức chứa) chưa có dịch vụ `kind` mà một trạm đặt ở p sẽ phủ thêm."""
    B = city.B
    w, h = city.foot(kind)
    rad = city.society.svc_radius(kind)
    svc = city.society.service_of(kind)
    bit = {"fire": 1, "police": 2, "health": 4}.get(svc, 0)
    return sum(B[b.kind]["pop"] * city.mult(b) + (5 if kind == "fire_station" else 0) for b in city.grid.values()
               if B[b.kind]["cat"] in ("res", "com") and not b.abandoned and not b.svc & bit
               and rect_gap(p[0], p[1], w, h, b.x, b.y, b.w, b.h) <= rad)


def _try_service(city, kind, min_gain=40):
    """Xây trạm dịch vụ công ở chỗ phủ được nhiều dân chưa có dịch vụ nhất; không có chỗ nào đáng xây thì thôi."""
    if not city.unlocked(kind) or city.money < city.cost_of(kind) + 300:
        return False
    if city.mat < city.mat_of(kind):
        _get_mat(city, city.mat_of(kind))
        return False
    lots = city.lots(kind)
    if not lots:
        return False
    p = max(lots, key=lambda q: _service_gain(city, kind, q))
    if _service_gain(city, kind, p) < min_gain:
        return False
    return city.place(kind, p[0], p[1])[0]


def _get_mat(city, need, horizon=3):
    """Thiếu vật liệu: xây thêm xưởng (không tốn vật liệu), trừ khi `horizon` lượt nữa là tự đủ."""
    if city.mat + city.mat_income * horizon >= need:
        return False
    if not city.unlocked("workshop") or city.money < city.cost_of("workshop"):
        return False
    if city.count("workshop") >= 1 + city.turn // 10:
        return False
    p = _best_lot(city, "workshop")
    return bool(p) and city.place("workshop", p[0], p[1])[0]


def _try(city, kind):
    if not city.unlocked(kind) or city.money < city.cost_of(kind):
        return False
    if city.mat < city.mat_of(kind):
        _get_mat(city, city.mat_of(kind))
        return False
    p = _best_lot(city, kind)
    return bool(p) and city.place(kind, p[0], p[1])[0]


def _can_upgrade(city, b):
    u = city.upgrade_cost(b)
    return bool(u) and city.money >= u[0] and city.leaf >= u[1] and city.mat >= city.upgrade_mat(b)


class BalancedBot:
    name = "balanced"

    def __init__(self, seed=0, skill=0.7):
        self.r = random.Random(seed)
        self.skill = skill  # xác suất người chơi bấm kịp bong bóng / phản ứng

    def act(self, city):
        r = self.r
        for b in list(city.grid.values()):
            if b.bubble and r.random() < self.skill:
                city.collect(b)
        if city.events.pending_decision:
            city.resolve_event(city.money > city.events.pending_decision["cost"] + 300)
        if r.random() > self.skill + 0.2:
            return  # đôi khi người chơi chần chừ
        pol = city.policies
        if city.unlocked("policy:pause_factory"):
            want_pause = city.aqi > (_goal(city, "aqi") or 150) + 10
            if want_pause != pol.is_on("pause_factory"):
                city.toggle_policy("pause_factory")
        if (city.count("factory") + city.count("coal")) and city.unlocked("policy:carbon_tax") \
                and not pol.is_on("carbon_tax"):
            city.toggle_policy("carbon_tax")
        for _ in range(3):
            if not self._one(city):
                break
        self._buy_land(city)

    @staticmethod
    def _buy_land(city, keep=2000):
        """Hết đất trống thì mua lô rẻ nhất (dịch vụ công, trạm rác… đều cần chỗ)."""
        if len(city.lots()) <= 2:
            ps = city.buyable_parcels()
            if ps:
                p = min(ps, key=city.parcel_cost)
                if city.money > city.parcel_cost(p) + keep:
                    city.buy_parcel(p)

    def _one(self, city):
        B = city.B
        pop_goal = _goal(city, "pop") or 0
        cash_goal = _goal(city, "money")
        aqi_goal = _goal(city, "aqi")
        eco_goal = max(_goal(city, "eco") or 0, city.level.get("eco_star", 0) if city.level["phase"] == 3 else 0)
        renew_goal = _goal(city, "renew_share")
        n_eco_goal = _goal(city, "n_eco") or 0
        income_goal = _goal(city, "income")
        # 0) để dành tiền nếu chỉ còn thiếu mục tiêu ngân sách và thu nhập đủ để đạt kịp
        if cash_goal:
            others_ok = all(ok for (lbl, ok, v, val, op) in city.goal_status() if not lbl.startswith("Ngân sách"))
            left = city.level["turns"] - city.turn
            if others_ok and city.money + city.net_income * (left - 2) >= cash_goal:
                return False
        # 1) điện
        deficit = city.demand * 1.1 + 2 - city.supply
        if renew_goal and city.stat("renew_share") < min(99.9, renew_goal + 5) and deficit < 0:
            # đủ điện rồi mà tỉ lệ tái tạo vẫn thấp: bỏ bớt nhiệt điện than thay vì xây thêm mãi
            coal = next((b for b in city.grid.values() if B[b.kind].get("fossil")), None)
            if coal and city.supply - city.energy_of(coal.kind) >= city.demand * 1.05:
                city.demolish(coal)
                return True
        if (city.demand > 0 and deficit > 0) or (renew_goal and city.stat("renew_share") < min(99.9, renew_goal + 5)):
            order = ("windmill", "windplant", "solar") if deficit <= 8 else \
                ("windplant", "solar", "windmill") if deficit <= 20 else ("solar", "windplant", "windmill")
            for k in order:
                if _try(city, k):
                    return True
            return False
        # 1b) nước
        if city.bal.get("water") and city.water_demand * 1.08 + 1 > city.water_supply:
            big = city.water_demand - city.water_supply > 12
            for k in (("water_plant", "water_tower") if big else ("water_tower", "water_plant")):
                if _try(city, k):
                    return True
            if city.water_demand > city.water_supply:
                return False   # đang thiếu nước thật: để dành tiền; chỉ sắp thiếu thì làm việc khác trước
        # 1c) giao thông: kẹt xe thì mở tuyến xe buýt, thành phố lớn thì xây tàu điện ngầm
        if city.congestion > 0.78:
            order = ("metro", "bus_stop") if city.trips - city.transit_cap * 0.85 > 400 else ("bus_stop",)
            for k in order:
                if _try(city, k):
                    return True
        # 2) rác
        if city.waste > 25 and city.waste_gen >= city.waste_proc and city.unlocked("recycle"):
            if _try(city, "recycle"):
                return True
            if city.waste > 60:
                return False  # để dành tiền xây trạm xử lý rác
        # 2a) dịch vụ công: cứu hỏa, an ninh, y tế khi dân đã đông mà còn nhiều nhà chưa được phủ
        soc = city.society
        for svc, need, cov in (("health", 0.3, 0.6), ("police", 0.3, 0.6), ("fire", 0.5, 0.5)):
            kind = soc.service_kind(svc)
            if kind and soc.need[svc] > need and soc.coverage[svc] < cov and _try_service(city, kind, 70):
                return True
        # 2a') thất nghiệp: thêm chỗ làm (cửa hàng, văn phòng) khi khách hàng còn đủ
        if soc.J and soc.jobs_need > 0.3 and soc.unemployment > soc.J["tolerance"] + 0.1 and city.customers > 0.8:
            for k in ("office", "shop"):
                if _try(city, k):
                    return True
        # 2b) nhiệm vụ đặc trưng của màn: lo sau khi thành phố đã chạy ổn (40% thời gian)
        if (city.turn >= city.level["turns"] * 0.4 or self._big_signature(city)) and self._signature(city):
            return True
        # 3) môi trường
        margin = 5 + 0.1 * abs(eco_goal)
        progress = 1.0 if not pop_goal else min(1.0, city.pop / pop_goal + 0.25)
        need_eco_count = city.count_cat("eco") < n_eco_goal and city.pop >= pop_goal * 0.4
        if city.eco < eco_goal * progress + margin * (1 if city.grid else -1) or (aqi_goal and city.aqi > aqi_goal - 10) \
                or need_eco_count:
            if city.aqi > 80 and city.unlocked("policy:reforest") and city.money > 2500 \
                    and len(city.policies.programs) < 3:
                city.toggle_policy("reforest")
                return True
            for b in city.grid.values():      # nâng hạng sinh thái các tòa đang gây ô nhiễm
                u = city.eco_upgrade_cost(b)
                if u and not b.abandoned and city.money >= u[0] * 2 and city.leaf >= u[1]:
                    return city.eco_upgrade(b)[0]
            for k in ("forest", "park", "walkway"):
                if _try(city, k):
                    return True
            return False
        # 4) dân số
        if city.pop < pop_goal * 1.08 or city.capacity < pop_goal * 1.1:
            for b in city.grid.values():
                if B[b.kind]["cat"] == "res" and not b.abandoned and _can_upgrade(city, b):
                    return city.upgrade(b)[0]
            if _try(city, "house"):
                return True
            # không làm gì thêm được cho dân số: chuyển sang các mục tiêu khác
        # 5) mục tiêu đếm công trình (vd. "Có ≥ 2 khu văn phòng"), chính sách bắt buộc, bỏ nhiệt điện than
        for k, op, v, _ in city.level["goals"]:
            if k.startswith("n_") and k[2:] in B and op == ">=" and city.count(k[2:]) < v:
                if _try(city, k[2:]):
                    return True
            if k.startswith("n_") and k[2:] in B and op == "<=" and city.count(k[2:]) > v:
                if self._retire(city, k[2:]):
                    return True
            pid = "ebus" if k == "ebus" else k[4:] if k.startswith("pol_") else None
            if pid and city.unlocked("policy:" + pid) and not city.policies.is_on(pid)                     and city.money >= city.bal["policies"][pid]["cost"] + 500:
                return city.toggle_policy(pid)[0]
            if k == "net_co2" and city.stat("net_co2") > v:
                for kind in ("forest", "park"):
                    if _try(city, kind):
                        return True
        # 6) tiền / thu nhập mỗi lượt
        want_income = income_goal and city.net_income < income_goal * 1.1
        if (cash_goal and city.money < cash_goal) or want_income:
            if city.customers > 0.9:
                for k in ("mall", "office", "shop"):
                    if _try(city, k):
                        return True
            if want_income:
                for b in city.grid.values():
                    if B[b.kind]["cat"] in ("com", "res") and not b.abandoned and _can_upgrade(city, b):
                        return city.upgrade(b)[0]
            if city.money > city.cost_of("house") * 2 and _try(city, "house"):
                return True
        return False


    @staticmethod
    def _retire(city, kind):
        """Phá một công trình `kind` (vd. nhiệt điện than) khi phần điện còn lại vẫn đủ; chưa đủ thì xây điện sạch trước."""
        b = next((b for b in city.grid.values() if b.kind == kind), None)
        if not b:
            return False
        e = city.energy_of(kind)
        if e > 0 and city.supply - e < city.demand * 1.05:
            for k in ("solar", "windplant", "windmill"):
                if _try(city, k):
                    return True
            return False
        city.demolish(b)
        return True

    @staticmethod
    def _big_signature(city):
        """Nhiệm vụ cần công trình nhiều ô: phải giữ đất từ sớm, chờ lâu sẽ hết chỗ."""
        for key, op, val, lbl in city.level["goals"]:
            if lbl.startswith("◆") and key.startswith("n_") and key[2:] in city.B:
                w, h = city.foot(key[2:])
                return w * h >= 4 and city.count(key[2:]) < val
        return False

    @staticmethod
    def _signature(city):
        """Các nhiệm vụ không phải "xây N công trình" (loại đó do bước 5 lo)."""
        for (key, op, val, lbl), (_lbl, ok, v, _val, _op) in zip(city.level["goals"], city.goal_status()):
            if ok or not lbl.startswith("◆"):
                continue
            if key.startswith("n_") and key[2:] in city.B:
                if _try(city, key[2:]):
                    return True
            elif key in ("n_apart", "n_tower"):
                need = 1 if key == "n_apart" else 2
                for b in city.grid.values():
                    if b.kind == "house" and b.level < need and not b.abandoned and _can_upgrade(city, b):
                        return city.upgrade(b)[0]
            elif key == "eco_upgrades":
                for b in city.grid.values():
                    u = city.eco_upgrade_cost(b)
                    if u and not b.abandoned and city.money >= u[0] + 300 and city.leaf >= u[1]:
                        return city.eco_upgrade(b)[0]
            elif key in ("reforest", "ebus"):
                cfg = city.bal["policies"][key]
                if city.unlocked("policy:" + key) and city.money >= cfg["cost"] + 600 \
                        and (key == "reforest" or not city.policies.is_on(key)):
                    return city.toggle_policy(key)[0]
            elif key == "mat":
                left = city.level["turns"] - city.turn
                if _get_mat(city, val, max(1, left // 2)):
                    return True
            elif key == "waste":
                if _try(city, "recycle"):
                    return True
            elif key == "happy":
                for k in ("park", "walkway"):
                    if _try(city, k):
                        return True
        return False


class ExpertBot(BalancedBot):
    """Người chơi giỏi biết dùng cả nội dung mới: nghiên cứu, trạm pin, làn xe đạp, trường học,
    đáp ứng yêu cầu của dân. Chỉ dùng để kiểm chứng cân bằng của các tính năng đó (tools/simulate.py --expert);
    số liệu chính trong README vẫn dùng BalancedBot."""
    name = "expert"
    TECH_ORDER = ("battery2", "recycled", "native_tree", "smart_home", "ev", "dike", "filter", "ai_waste", "green_roof")

    def act(self, city):
        super().act(city)
        if city.finished:
            return
        self._research(city)
        self._requests(city)
        pol = city.policies
        if "storm" in city.events.disasters and not city.count("battery") and city.renew_supply > 20 \
                and city.money > city.cost_of("battery") + 1500:
            _try(city, "battery")
        if city.congestion > 0.75 and city.unlocked("policy:bike_lane") and not pol.is_on("bike_lane") \
                and city.money > city.bal["policies"]["bike_lane"]["cost"] + 1500:
            city.toggle_policy("bike_lane")
        if city.happy < 0.9 and city.capacity > 0 and city.count("school") < 2 and city.money > city.cost_of("school") + 1500:
            _try(city, "school")

    def _research(self, city):
        res = city.research
        if res.current or not city.unlocked("tech"):
            return
        for tid in self.TECH_ORDER:
            if res.state(tid) == "ready" and city.leaf >= res.cost(city, tid) + 8:
                city.start_research(tid)
                return

    def _requests(self, city):
        """Xây đúng thứ người dân xin, ngay cạnh nhà họ."""
        want = {"green": "walkway", "shop": "shop", "school": "school", "bus": "bus_stop"}
        for req in list(city.requests.active):
            b, kind = req["b"], want.get(req["type"])
            if req["type"] == "bigger" and _can_upgrade(city, b):
                city.upgrade(b)
                continue
            if not kind or not city.unlocked(kind) or city.money < city.cost_of(kind) + 800 or city.mat < city.mat_of(kind):
                continue
            radius = 1 if kind == "walkway" else 2
            w, h = city.foot(kind)
            lots = [p for p in city.lots(kind) if rect_gap(p[0], p[1], w, h, b.x, b.y, b.w, b.h) <= radius]
            if lots:
                city.place(kind, *lots[0])


class CasualBot(BalancedBot):
    """Người chơi phổ thông: phản ứng chậm hơn, hay bỏ lỡ bong bóng."""
    name = "casual"

    def __init__(self, seed=0, skill=0.4):
        super().__init__(seed, skill)


class GreedyBot(BalancedBot):
    name = "greedy"

    def act(self, city):
        for b in list(city.grid.values()):
            if b.bubble:
                city.collect(b)
        if city.events.pending_decision:
            city.resolve_event(False)
        for _ in range(3):
            if city.supply < city.demand + 4:
                if not (_try(city, "coal") or _try(city, "windmill")):
                    break
            elif city.water_supply < city.water_demand:
                if not _try(city, "water_tower"):
                    break
            elif city.pop < (_goal(city, "pop") or 0):
                if not _try(city, "house"):
                    break
            elif not (_try(city, "factory") or _try(city, "office") or _try(city, "house")):
                break


class RandomBot:
    name = "random"

    def __init__(self, seed=0, skill=0.5):
        self.r = random.Random(seed)

    def act(self, city):
        r = self.r
        for b in list(city.grid.values()):
            if b.bubble and r.random() < 0.4:
                city.collect(b)
        if city.events.pending_decision:
            city.resolve_event(r.random() < 0.5)
        if r.random() < 0.6:
            kinds = [k for k in city.B if city.unlocked(k) and city.money >= city.cost_of(k)]
            if kinds:
                kind = r.choice(kinds)
                lots = city.lots(kind)
                if lots:
                    city.place(kind, *r.choice(lots))


BOTS = {"balanced": BalancedBot, "casual": CasualBot, "greedy": GreedyBot, "random": RandomBot, "expert": ExpertBot}


def _renew(city):
    """Công trình hỏng hẳn: phá dỡ rồi xây lại đúng loại đó tại chỗ cũ (nếu đủ tiền và vật liệu)."""
    for b in [b for b in city.grid.values() if city.is_broken(b)]:
        kind, x, y = b.kind, b.x, b.y
        city.demolish(b)
        city.place(kind, x, y)


# Thứ tự người chơi giỏi hay mua nâng cấp sao: thu nhập và điện trước, tiện ích sau.
PERK_ORDER = ("rent_bonus", "start_money", "demand_cut", "wind_eff", "solar_eff", "upgrade_discount", "green_discount",
              "absorb_eff", "water_save", "smart_traffic", "waste_proc", "ind_filter", "land_discount", "start_leaf",
              "research_discount", "bubble_value")


def perk_plan(bal, stars):
    """Các nâng cấp sao một người chơi mua được với `stars` sao: lần lượt lên bậc 1 cho mọi loại theo PERK_ORDER,
    rồi bậc 2, bậc 3… cho tới khi hết sao. Trả về {id: bậc} như profile["perks"]."""
    cfg = bal.get("perks", {})
    order = [k for k in PERK_ORDER if k in cfg] + sorted(k for k in cfg if k not in PERK_ORDER)
    owned, left = {}, stars
    for tier in range(max((len(c["costs"]) for c in cfg.values()), default=0)):
        for k in order:
            costs = cfg[k]["costs"]
            if owned.get(k, 0) == tier and tier < len(costs) and costs[tier] <= left:
                owned[k] = tier + 1
                left -= costs[tier]
    return owned


def stars_before(level_id, per_level=1.7):
    """Số sao ước tính một người chơi đã có khi tới màn level_id (trung bình ~1,7 sao mỗi màn đã qua)."""
    return int(per_level * (level_id - 1))


def play(bal, level, bot_name="balanced", seed=0, skill=None, perks=None):
    from .city import City
    city = City(bal, level, seed=level["seed"] + seed * 101, perks=perks)
    bot = BOTS[bot_name](seed) if skill is None else BOTS[bot_name](seed, skill)
    while not city.finished:
        _renew(city)
        bot.act(city)
        city.step()
    return city

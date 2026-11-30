"""Task 3 – Bộ sinh sự kiện ngẫu nhiên có seed (cùng seed => cùng chuỗi sự kiện).

Sự kiện theo thiết kế:
  1. smog      – Khủng hoảng ô nhiễm không khí (AQI cao -> xác suất cao)
  2. greentech – Đột phá công nghệ xanh: giảm 30% chi phí công trình sinh thái/tái tạo
  3. leak      – Rò rỉ chất thải công nghiệp: CO₂ + rác tăng đột biến, phải chi tiền xử lý
Bổ sung: heatwave (nắng nóng, nhu cầu điện tăng), festival (lễ hội, thương mại lãi hơn).
Thiên tai theo vùng đất (từ màn 5, dùng bộ sinh ngẫu nhiên riêng để chuỗi sự kiện cũ không đổi):
  flood   – lũ lụt (ven biển, ngập mặn, thung lũng): chọn chi tiền đắp đê hay chịu thiệt hại
  drought – hạn hán (khô hạn, cao nguyên): cây hút CO₂ kém, điểm lá giảm, cần nhiều điện hơn
  storm   – bão (ven biển, đồng bằng, thung lũng): điện gió gần như ngừng; trạm pin giúp đỡ phần nào
"""
import random

GOOD = ("greentech", "festival")
DECISIONS = {   # id → (nút chi tiền, nút bỏ qua)
    "leak": ("Chi $%d xử lý ngay", "Bỏ qua (mất điểm lá)"),
    "flood": ("Chi $%d đắp đê khẩn cấp", "Chấp nhận rủi ro"),
}

INFO = {
    "smog": ("Cảnh báo khói bụi!", "AQI vượt ngưỡng nguy hại – điểm lá tụt mạnh. Hãy xây rừng hoặc tạm dừng nhà máy."),
    "greentech": ("Đột phá công nghệ xanh", "Giảm 30% chi phí công trình sinh thái, năng lượng tái tạo và nâng cấp."),
    "leak": ("Rò rỉ chất thải công nghiệp", "CO₂ và rác thải tăng đột biến. Chi ngân sách xử lý ngay?"),
    "heatwave": ("Nắng nóng kéo dài", "Nhu cầu điện tăng 25% trong vài lượt."),
    "festival": ("Lễ hội thành phố", "Thương mại đông khách, doanh thu tăng 30%."),
    "leak_ignored": ("Hậu quả rò rỉ", "Không xử lý rò rỉ – dân phản đối, điểm lá giảm."),
    "flood": ("Lũ lụt!", "Nước sông dâng cao, khu dân cư có nguy cơ ngập. Đắp đê khẩn cấp hay chấp nhận rủi ro?"),
    "flood_hit": ("Nước lũ tràn vào", "Một số công trình bị ngập, xuống cấp nặng và rác tăng. Cây xanh giúp giữ đất, giảm thiệt hại."),
    "flood_safe": ("Đê đã giữ được", "Thành phố an toàn qua mùa lũ."),
    "drought": ("Hạn hán", "Cây hút CO₂ kém đi, điểm lá giảm, nhu cầu điện tăng trong vài lượt."),
    "storm": ("Bão lớn", "Tua-bin gió phải giảm công suất, dân ngại ra đường. Trạm pin lưu trữ giúp giữ điện."),
}


def decision_detail(eid, cfg, city):
    """Dòng giải thích thêm trong bảng quyết định."""
    if eid == "leak":
        c = cfg["leak"]
        return "CO₂ +%d, rác +%d đã xả ra môi trường. Nếu bỏ qua: điểm lá %d trong %d lượt." \
            % (c["co2"], c["waste"], c["ignore_eco"], c["ignore_turns"])
    if eid == "flood":
        c = cfg["flood"]
        hits = flood_hits(cfg, city)
        return "Nếu không đắp đê: khoảng %d công trình mất %d%% độ bền và rác +%d. Mỗi rừng hoặc 2 công viên " \
               "bớt được 1 công trình bị ngập." % (hits, c["damage"], c["waste"])
    return ""


def flood_hits(cfg, city):
    c = cfg["flood"]
    shield = city.count("forest") + city.count("park") // 2 + (1 if city.has_tech("dike") else 0)
    return max(0, c["hits"] - shield)


class EventManager:
    def __init__(self, cfg, seed, level=None):
        self.cfg = cfg
        self.rng = random.Random(seed)
        self.rng2 = random.Random(seed * 13 + 5)     # riêng cho thiên tai
        level = level or {}
        land, special = level.get("land"), level.get("mode") in ("sandbox", "daily", "boss")
        self.disasters = [] if level.get("no_disasters") else [
            k for k in ("flood", "drought", "storm")
            if k in cfg and land in cfg[k]["lands"] and (special or level.get("id", 0) >= cfg[k]["min_level"])]
        self.disaster_mult = level.get("disaster_mult", 1.0)
        self.active = {}  # id -> lượt còn lại
        self.pending_decision = None
        self.history = []  # (turn, id)

    def is_active(self, eid):
        return self.active.get(eid, 0) > 0

    def step(self, city):
        """Gọi mỗi lượt. Trả về danh sách id sự kiện mới phát sinh."""
        new = []
        for k in list(self.active):
            self.active[k] -= 1
            if self.active[k] <= 0:
                del self.active[k]
                if k == "smog":
                    city.stats["smog_survived"] += 1
        if "smog" in self.active and city.aqi < 100:
            del self.active["smog"]
            city.stats["smog_survived"] += 1

        c = self.cfg
        r = self.rng.random  # luôn gọi đủ số lần để chuỗi ổn định theo seed
        rolls = [r() for _ in range(5)]
        p_smog = c["smog"]["chance_high"] if city.aqi >= c["smog"]["aqi_high"] else c["smog"]["chance_low"]
        if rolls[0] < p_smog and not self.is_active("smog") and city.aqi > 60:
            self.active["smog"] = c["smog"]["turns"]
            new.append("smog")
        if rolls[1] < c["greentech"]["chance"] and not self.is_active("greentech"):
            self.active["greentech"] = c["greentech"]["turns"]
            new.append("greentech")
        nfac = city.count("factory")
        if (nfac and rolls[2] < c["leak"]["chance_per_factory"] * nfac and self.pending_decision is None
                and not city.policies.is_active("pause_factory")):
            city.co2 += c["leak"]["co2"]
            city.waste += c["leak"]["waste"]
            self.pending_decision = {"id": "leak", "cost": c["leak"]["fix_cost"]}
            new.append("leak")
        if rolls[3] < c["heatwave"]["chance"] and not self.is_active("heatwave"):
            self.active["heatwave"] = c["heatwave"]["turns"]
            new.append("heatwave")
        if rolls[4] < c["festival"]["chance"] and not self.is_active("festival") and city.count_cat("com"):
            self.active["festival"] = c["festival"]["turns"]
            new.append("festival")
        # thiên tai theo vùng đất
        rolls2 = [self.rng2.random() for _ in range(3)]
        for i, k in enumerate(("flood", "drought", "storm")):
            if k not in self.disasters or rolls2[i] >= c[k]["chance"] * self.disaster_mult or self.is_active(k):
                continue
            if k == "flood":
                if self.pending_decision is None and city.grid:
                    phase = city.level.get("phase", 1)
                    cost = c["flood"]["fix_cost"][min(phase, 3) - 1]
                    if city.has_tech("dike"):
                        cost = int(cost * (1 - city.bal["tech"]["dike"]["value"]))
                    self.pending_decision = {"id": "flood", "cost": cost}
                    new.append("flood")
            else:
                self.active[k] = c[k]["turns"]
                new.append(k)
        for e in new:
            self.history.append((city.turn, e))
        return new

    def resolve(self, city, pay):
        d = self.pending_decision
        if not d:
            return
        self.pending_decision = None
        if d["id"] == "flood":
            return self._resolve_flood(city, pay, d["cost"])
        c = self.cfg["leak"]
        if pay and city.money >= d["cost"]:
            city.money -= d["cost"]
            city.waste = max(0, city.waste - c["waste"])
            city.stats["leak_fixed"] += 1
            city.decide("Xử lý rò rỉ", "policy")
        else:
            self.active["leak_ignored"] = c["ignore_turns"]
            city.decide("Bỏ qua rò rỉ", "bad")

    def _resolve_flood(self, city, pay, cost):
        c = self.cfg["flood"]
        if pay and city.money >= cost:
            city.money -= cost
            city.stats["spent"] += cost
            city.stats["flood_fixed"] = city.stats.get("flood_fixed", 0) + 1
            city.decide("Đắp đê chống lũ", "policy")
            city.messages.append(("event", "flood_safe"))
            return
        hits = flood_hits(self.cfg, city)
        pool = [b for b in city.grid.values() if city.wear_rate(b) > 0 and b.cond > 0]
        self.rng2.shuffle(pool)
        for b in pool[:hits]:
            b.cond = max(1.0, b.cond - c["damage"])
        city.waste += c["waste"]
        city.decide("Bỏ qua lũ lụt", "bad")
        city.messages.append(("event", "flood_hit"))

    # ---- hệ số ----
    def eco_mod(self):
        m = 0
        if self.is_active("smog"):
            m += self.cfg["smog"]["eco"]
        if self.is_active("leak_ignored"):
            m += self.cfg["leak"]["ignore_eco"]
        if self.is_active("drought"):
            m += self.cfg["drought"]["eco"]
        return m

    def happy_mod(self):
        h = self.cfg["smog"]["happy"] if self.is_active("smog") else 0.0
        if self.is_active("storm"):
            h += self.cfg["storm"]["happy"]
        return h

    def green_discount(self):
        return 1.0 - self.cfg["greentech"]["discount"] if self.is_active("greentech") else 1.0

    def demand_mult(self):
        d = self.cfg["heatwave"]["demand"] if self.is_active("heatwave") else 1.0
        if self.is_active("drought"):
            d *= self.cfg["drought"]["demand"]
        return d

    def wind_mult(self, city):
        if not self.is_active("storm"):
            return 1.0
        c = self.cfg["storm"]
        return c["battery_wind"] if city.count("battery") else c["wind"]

    def absorb_mult(self, city):
        if not self.is_active("drought"):
            return 1.0
        loss = 1 - self.cfg["drought"]["absorb"]
        if city.has_tech("native_tree"):
            loss /= 2
        return 1 - loss

    def com_mult(self):
        return self.cfg["festival"]["com_income"] if self.is_active("festival") else 1.0

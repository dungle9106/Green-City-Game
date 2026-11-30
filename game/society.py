"""Xã hội & dịch vụ đô thị (không phụ thuộc Pygame), được City.recompute / City.step gọi tới.

  Thuế        – thuế suất riêng cho nhà ở, thương mại, công nghiệp (0–20%, mặc định 10% = như bản gốc).
                Thuế cao: thu nhiều tiền hơn nhưng dân kém vui. Thuế thấp: ngược lại.
  Việc làm    – mỗi công trình tạo một số chỗ làm; một nửa dân số là người lao động.
                Thiếu việc → thất nghiệp, dân kém vui. Thiếu người → thương mại/công nghiệp thu ít đi.
  Dịch vụ công – Trạm cứu hỏa (giảm cháy nổ), Đồn công an (giảm tội phạm), Bệnh viện (sức khỏe).
                Có vùng phủ theo bán kính; chỉ bắt đầu cần khi dân số vượt ngưỡng của từng dịch vụ.
  Tiếng ồn    – nhà máy, nhiệt điện, TT thương mại… gây ồn quanh mình; cây xanh làm dịu; kẹt xe làm ồn thêm.
                Nhà ở bị ồn: tiền thuê giảm, dân kém vui.
  Ô nhiễm nước – nhà máy hóa chất, nhiệt điện than làm bẩn nguồn nước (mất bớt nước sạch);
                nhà máy nước và rừng lọc lại.
  Giao thương – bán điện/nước dư cho vùng lân cận mỗi lượt, mua/bán vật liệu theo lô.

Mọi tham số nằm ở các mục "taxes", "jobs", "services", "noise", "water_pollution", "trade" của balance.json.
Bộ tham số cũ (balance_before.json) không có các mục này thì toàn bộ module không có tác dụng.
"""
import random

SECTORS = ("res", "com", "ind")
SECTOR_NAMES = {"res": "Nhà ở", "com": "Thương mại", "ind": "Công nghiệp"}
SERVICES = ("fire", "police", "health")
SERVICE_NAMES = {"fire": "Cứu hỏa", "police": "An ninh", "health": "Y tế"}
SVC_BIT = {"fire": 1, "police": 2, "health": 4}


def gap(ax, ay, aw, ah, bx, by, bw, bh):
    gx = max(0, ax - (bx + bw - 1), bx - (ax + aw - 1))
    gy = max(0, ay - (by + bh - 1), by - (ay + ah - 1))
    return max(gx, gy)


def ramp(pop, need):
    """0 khi dân số dưới ngưỡng, tăng dần lên 1 khi dân số gấp đôi ngưỡng."""
    if need <= 0:
        return 1.0
    return max(0.0, min(1.0, (pop - need) / float(need)))


class Society:
    def __init__(self, bal, seed):
        self.T = bal.get("taxes")
        self.J = bal.get("jobs")
        self.S = bal.get("services") or {}
        self.N = bal.get("noise")
        self.WP = bal.get("water_pollution")
        self.TR = bal.get("trade")
        d = self.T["default"] if self.T else 10
        self.tax = {s: d for s in SECTORS}
        self.export = {"power": False, "water": False}
        self.rng = random.Random(seed * 13 + 5)      # cháy nổ dùng bộ sinh riêng: chuỗi sự kiện cũ không đổi
        # kết quả tính lại mỗi lần recompute
        self.jobs = self.workers = 0.0
        self._pop = 0.0
        self.unemployment = 0.0
        self.labor_fill = 1.0
        self.coverage = {k: 1.0 for k in SERVICES}
        self.need = {k: 0.0 for k in SERVICES}       # mức cần dịch vụ (0–1) theo dân số
        self.crime = 0.0
        self.noise_avg = 0.0
        self.water_pollution = 0.0
        self.trade_income = 0.0
        self.trade_parts = {"power": 0.0, "water": 0.0}

    # ------------------------------------------------------------------ thuế
    def tax_mult(self, sector):
        if not self.T:
            return 1.0
        return 1.0 + (self.tax[sector] - self.T["default"]) * self.T["income_per_pt"]

    def tax_happy(self):
        if not self.T:
            return 0.0
        return -sum((self.tax[s] - self.T["default"]) * self.T["happy_per_pt"][s] for s in SECTORS)

    def set_tax(self, sector, value):
        if not self.T:
            return False
        v = max(self.T["min"], min(self.T["max"], int(value)))
        changed = v != self.tax[sector]
        self.tax[sector] = v
        return changed

    # ------------------------------------------------------------------ dịch vụ công
    def service_kind(self, svc):
        return self.S.get(svc, {}).get("kind")

    def svc_radius(self, kind):
        for svc, cfg in self.S.items():
            if cfg.get("kind") == kind:
                return cfg["radius"]
            if kind in cfg.get("alt", {}):
                return cfg["alt"][kind]
        return 0

    def service_of(self, kind):
        """Dịch vụ mà công trình `kind` cung cấp (trạm chính hoặc trạm phụ), None nếu không phải trạm."""
        for svc, cfg in self.S.items():
            if cfg.get("kind") == kind or kind in cfg.get("alt", {}):
                return svc
        return None

    @staticmethod
    def available(city, kind):
        """Công trình đã có trong màn và đã mở bản vẽ (chưa có thì người chơi không bị phạt vì thiếu)."""
        if not kind or kind not in city.B or kind not in city.level["unlocked"]:
            return False
        bp = getattr(city, "blueprints", None)
        return not city.bal.get("blueprints") or bp is None or kind in bp or city.free

    def compute_services(self, city):
        """Gắn cờ vùng phủ (b.svc) cho nhà ở/thương mại và tính tỉ lệ phủ của từng dịch vụ."""
        B = city.B
        clients = []
        for b in city.grid.values():
            b.svc = 0
            if B[b.kind]["cat"] in ("res", "com", "ind", "srv") and not b.abandoned:
                clients.append(b)
        for svc in SERVICES:
            cfg = self.S.get(svc)
            if not cfg:
                self.coverage[svc], self.need[svc] = 1.0, 0.0
                continue
            kind = cfg["kind"]
            radius = dict(cfg.get("alt", {}), **{kind: cfg["radius"]})
            stations = [(s, radius[s.kind]) for s in city.grid.values() if s.kind in radius and not s.abandoned]
            bit = SVC_BIT[svc]
            for b in clients:
                if any(gap(b.x, b.y, b.w, b.h, s.x, s.y, s.w, s.h) <= rad for s, rad in stations):
                    b.svc |= bit
            open_ = any(self.available(city, k) for k in radius)     # trạm chính hoặc trạm phụ đã mở
            self.need[svc] = ramp(city.pop, cfg["min_pop"]) if open_ else 0.0
            # tỉ lệ phủ tính trên nhà ở (theo sức chứa); cứu hỏa tính trên mọi công trình dễ cháy
            if svc == "fire":
                pool = [(b, 1.0) for b in clients]
            else:
                pool = [(b, B[b.kind]["pop"] * city.mult(b)) for b in clients if B[b.kind]["cat"] == "res"
                        and B[b.kind]["pop"] > 0]
            tot = sum(w for _, w in pool)
            self.coverage[svc] = 1.0 if tot <= 0 else sum(w for b, w in pool if b.svc & bit) / tot
        pc = self.S.get("police")
        if pc:
            coms = [b for b in clients if B[b.kind]["cat"] == "com"]
            unc = 1.0 - (sum(1 for b in coms if b.svc & SVC_BIT["police"]) / len(coms) if coms else 1.0)
            self.crime = self.need["police"] * max(1 - self.coverage["police"], unc * 0.5)
        else:
            self.crime = 0.0

    def service_happy(self):
        """Phần độ hài lòng bị trừ vì thiếu dịch vụ (y tế, an ninh)."""
        out = 0.0
        for svc in ("health", "police"):
            cfg = self.S.get(svc)
            if cfg:
                out += cfg["happy"] * (1 - self.coverage[svc]) * self.need[svc]
        return out

    def com_crime_mult(self, b):
        cfg = self.S.get("police")
        if not cfg or b.svc & SVC_BIT["police"]:
            return 1.0
        return 1.0 - cfg["com_income"] * self.need["police"]

    def fires(self, city):
        """Cháy nổ ngẫu nhiên (gọi mỗi lượt). Trả về danh sách (công trình, có được dập kịp không)."""
        cfg = self.S.get("fire")
        if not cfg or self.need["fire"] <= 0:
            return []
        out = []
        dry = cfg.get("drought", 1.0) if city.events.is_active("drought") else 1.0
        for b in list(city.grid.values()):
            if b.abandoned or city.wear_rate(b) <= 0 or b.cond <= 0:
                continue
            covered = b.svc & SVC_BIT["fire"]
            p = cfg["chance"] * self.need["fire"] * dry * (cfg["covered_mult"] if covered else 1.0)
            if self.rng.random() < p:
                dmg = cfg["damage"] * (cfg["covered_damage"] if covered else 1.0)
                b.cond = max(0.0, b.cond - dmg)
                out.append((b, bool(covered)))
        return out

    # ------------------------------------------------------------------ tiếng ồn
    def compute_noise(self, city):
        """Tiếng ồn tĩnh tại từng công trình (chưa tính kẹt xe)."""
        for b in city.grid.values():
            b.noise = 0.0
        if not self.N:
            return
        B = city.B
        pause = city.policies.is_active("pause_factory")
        for s in city.grid.values():
            n = B[s.kind].get("noise")
            if not n or s.abandoned:
                continue
            v = n["v"]
            if pause and B[s.kind]["cat"] == "ind":
                v = 0
            if not v:
                continue
            for b in city.neighbors(s.x, s.y, n["radius"], s.w, s.h):
                b.noise += v

    def noise_at(self, city, b):
        if not self.N:
            return 0.0
        return max(0.0, b.noise + self.N["jam"] * city.jam)

    def noise_rent(self, city, b):
        if not self.N:
            return 1.0
        return 1.0 - min(self.N["rent_max"], self.noise_at(city, b) * self.N["rent_per"])

    def noise_happy(self, city):
        if not self.N:
            self.noise_avg = 0.0
            return 0.0
        homes = [b for b in city.grid.values() if city.B[b.kind]["cat"] == "res" and city.B[b.kind]["pop"] > 0
                 and not b.abandoned]
        self.noise_avg = sum(self.noise_at(city, b) for b in homes) / len(homes) if homes else 0.0
        return min(self.N["happy_max"], self.noise_avg * self.N["happy_per"])

    # ------------------------------------------------------------------ ô nhiễm nước
    def compute_water_pollution(self, city):
        if not self.WP:
            self.water_pollution = 0.0
            return 0.0
        B, pol = city.B, city.policies
        src = treat = 0.0
        for b in city.grid.values():
            if b.abandoned:
                continue
            d = B[b.kind]
            w = d.get("water_pol", 0)
            if w:
                if d["cat"] == "ind":
                    w *= 0.0 if pol.is_active("pause_factory") else pol.ind_co2_mult()
                elif d.get("fossil"):
                    w *= pol.fossil_co2_mult()
                src += w * city.eco_fx(b)["waste"]
            treat += d.get("water_treat", 0)
        self.water_pollution = max(0.0, src - treat)
        return self.water_pollution

    def water_happy(self):
        if not self.WP or self.water_pollution <= 0:
            return 0.0
        return self.WP["happy"] * min(1.0, self.water_pollution / self.WP["full_at"])

    # ------------------------------------------------------------------ việc làm
    def compute_jobs(self, city):
        if not self.J:
            self.jobs = self.workers = 0.0
            self.unemployment, self.labor_fill = 0.0, 1.0
            return
        B, pol = city.B, city.policies
        jobs = biz = 0.0
        for b in city.grid.values():
            d = B[b.kind]
            j = d.get("jobs", 0)
            if not j or b.abandoned or city.is_broken(b):
                continue
            if d["cat"] == "ind" and pol.is_active("pause_factory"):
                continue
            j *= city.mult(b) ** 0.5
            jobs += j
            if d["cat"] in ("com", "ind"):
                biz += j
        self.jobs = jobs
        self._pop = city.pop
        self.workers = city.pop * self.J["worker_share"]
        informal = self.workers * self.J["informal"]
        self.unemployment = 0.0 if self.workers <= 1 else max(0.0, 1 - (jobs + informal) / self.workers)
        commute = self.J["commute"].get(str(city.level.get("phase", 1)), 0)
        self.labor_fill = 1.0 if biz <= 0 else min(1.0, (self.workers + commute) / jobs)

    def jobs_happy(self):
        if not self.J:
            return 0.0
        return self.J["happy"] * max(0.0, self.unemployment - self.J["tolerance"]) * self.jobs_need

    @property
    def jobs_need(self):
        """Thị trấn nhỏ sống bằng nghề nông, buôn bán nhỏ: thất nghiệp chỉ thành vấn đề khi dân đông."""
        return ramp(self._pop, self.J.get("min_pop", 0)) if self.J else 0.0

    def labor_mult(self):
        if not self.J:
            return 1.0
        return 1.0 - self.J["short_income"] * (1 - self.labor_fill)

    # ------------------------------------------------------------------ giao thương
    def trade_open(self, city):
        return bool(self.TR) and (city.free or city.level.get("phase", 1) > 1
                                  or city.level.get("id", 0) >= self.TR["min_level"] or city.level.get("mode"))

    def compute_trade(self, city):
        self.trade_parts = {"power": 0.0, "water": 0.0}
        if not self.trade_open(city):
            self.trade_income = 0.0
            return 0.0
        if self.export["power"]:
            self.trade_parts["power"] = max(0.0, city.supply - city.demand) * self.TR["power"]
        if self.export["water"]:
            self.trade_parts["water"] = max(0.0, city.water_supply - city.water_demand) * self.TR["water"]
        self.trade_income = sum(self.trade_parts.values())
        return self.trade_income

    def mat_deal(self, city, sell):
        """Bán (sell=True) hoặc mua một lô vật liệu. Trả về (ok, thông báo)."""
        if not self.trade_open(city):
            return False, "Giao thương mở từ màn %d" % self.TR["min_level"] if self.TR else "Chưa có giao thương"
        lot = self.TR["lot"]
        if sell:
            if city.mat < lot:
                return False, "Không đủ %d vật liệu để bán" % lot
            gain = lot * self.TR["mat_sell"]
            city.mat -= lot
            city.money += gain
            city.stats["earned"] += gain
            city.stats["traded"] = city.stats.get("traded", 0) + gain
            return True, "Đã bán %d vật liệu (+$%d)" % (lot, gain)
        cost = lot * self.TR["mat_buy"]
        if city.money < cost:
            return False, "Không đủ tiền (cần $%d)" % cost
        city.money -= cost
        city.mat += lot
        city.stats["spent"] += cost
        return True, "Đã mua %d vật liệu (−$%d)" % (lot, cost)

    # ------------------------------------------------------------------ lưu / nạp
    def to_dict(self):
        v = self.rng.getstate()
        return {"tax": dict(self.tax), "export": dict(self.export), "rng": [v[0], list(v[1]), v[2]]}

    def load(self, d):
        if not d:
            return
        self.tax.update(d.get("tax", {}))
        self.export.update(d.get("export", {}))
        if d.get("rng"):
            s = d["rng"]
            self.rng.setstate((s[0], tuple(s[1]), s[2]))


def resident(city, b):
    """Một hộ dân tiêu biểu sống trong nhà b (tên, nghề, tâm trạng, suy nghĩ) – tính từ tình hình thành phố.
    Tên và nghề cố định theo vị trí ngôi nhà nên lần nào bấm vào cũng gặp lại đúng gia đình đó."""
    h = (b.x * 73856093) ^ (b.y * 19349663) ^ sum(ord(ch) * (i + 1) for i, ch in enumerate(b.kind))
    r = random.Random(h)
    fam = r.choice(FAMILY)
    given = r.choice(GIVEN)
    size = 2 + r.randrange(4) + b.level
    soc = city.society
    # nghề: chọn trong các công trình có việc làm, theo tỉ lệ thất nghiệp của thành phố
    workplaces = sorted({city.B[x.kind]["name"] for x in city.grid.values()
                         if city.B[x.kind].get("jobs", 0) >= 4 and not x.abandoned})
    if not soc.J or r.random() < soc.unemployment or not workplaces:
        job = "đang tìm việc" if soc.J and soc.unemployment > 0 else "làm nghề tự do"
    else:
        job = "làm ở " + r.choice(workplaces)
    # suy nghĩ: điều làm gia đình bận tâm nhất lúc này
    worries = []
    noise = soc.noise_at(city, b)
    if b.local_eco <= -8:
        worries.append((3, "Khói bụi từ nhà máy làm cả nhà ho suốt."))
    if city.supply < city.demand:
        worries.append((3, "Lại cúp điện rồi, tủ lạnh hỏng hết đồ ăn."))
    if city.water_supply < city.water_demand:
        worries.append((3, "Vòi nước nhỏ giọt, phải xách nước từ đầu ngõ."))
    if soc.need["health"] > 0 and not b.svc & SVC_BIT["health"]:
        worries.append((2.5, "Bệnh viện xa quá, con ốm phải đi cả tiếng."))
    if soc.need["police"] > 0 and not b.svc & SVC_BIT["police"]:
        worries.append((2, "Tối nay lại có trộm, ước gì có đồn công an gần đây."))
    if soc.need["fire"] > 0 and not b.svc & SVC_BIT["fire"]:
        worries.append((1.5, "Nghe nói khu này mà cháy thì xe cứu hỏa tới không kịp."))
    if noise >= 4:
        worries.append((2, "Ồn quá, đêm nào cũng mất ngủ."))
    if job == "đang tìm việc":
        worries.append((2.5, "Tháng này vẫn chưa xin được việc làm."))
    if city.jam > 0.3:
        worries.append((1.5, "Kẹt xe cả tiếng mới tới chỗ làm."))
    if soc.T and soc.tax["res"] >= soc.T["default"] + 5:
        worries.append((1.5, "Thuế nhà cao quá, cuối tháng chẳng còn đồng nào."))
    if city.waste > 60:
        worries.append((1.5, "Rác chất đống ở đầu hẻm, bốc mùi khó chịu."))
    if worries:
        worries.sort(key=lambda w: -w[0])
        thought = worries[0][1]
    elif b.local_eco >= 6:
        thought = r.choice(("Sáng nào cũng đi dạo trong công viên, thích lắm!", "Không khí trong lành, cây xanh mát rượi."))
    elif soc.T and soc.tax["res"] <= soc.T["default"] - 4:
        thought = "Thuế thấp, cuối tháng còn dư chút tiền tiết kiệm."
    else:
        thought = r.choice(("Khu phố yên bình, hàng xóm tốt bụng.", "Thành phố mỗi ngày một đẹp hơn.",
                            "Cuối tuần cả nhà đi chợ phiên, vui ghê."))
    mood = city.happy - 0.04 * len(worries)
    return {"name": "Gia đình %s %s" % (fam, given), "size": size, "job": job, "thought": thought,
            "mood": max(0.0, min(1.2, mood)), "noise": noise}


FAMILY = ("Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ", "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô",
          "Dương", "Lý")
GIVEN = ("Lan", "Minh", "Hùng", "Mai", "Tuấn", "Hoa", "Nam", "Thảo", "Quang", "Linh", "Sơn", "Hạnh", "Khoa", "Yến",
         "Phúc", "Trang", "Bảo", "Ngọc", "Dũng", "Vy")

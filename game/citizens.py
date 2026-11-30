"""Yêu cầu của người dân: thỉnh thoảng một ngôi nhà nêu mong muốn, đáp ứng kịp thì được thưởng.

Mỗi yêu cầu gắn với một công trình nhà ở và có hạn chót tính bằng lượt. Không đáp ứng kịp thì
chỉ mất phần thưởng (không bị phạt), để tính năng này là cơ hội chứ không phải gánh nặng.
Tham số ở mục "requests" của data/balance.json.
"""
import random


def _near(city, b, r, pred):
    return any(pred(n) for n in city.neighbors(b.x, b.y, r, b.w, b.h))


# id → (lời người dân, biểu tượng, điều kiện có thể nêu, điều kiện đã đáp ứng)
TYPES = {
    "green": ("Mong có cây xanh ngay cạnh nhà", "tree",
              lambda c, b: c.unlocked("walkway") or c.unlocked("park"),
              lambda c, b: _near(c, b, 1, lambda n: c.B[n.kind]["cat"] == "eco")),
    "shop": ("Cần chỗ mua sắm gần nhà", "shop",
             lambda c, b: c.unlocked("shop"),
             lambda c, b: _near(c, b, 2, lambda n: c.B[n.kind]["cat"] == "com")),
    "school": ("Con tôi cần trường học gần nhà", "school",
               lambda c, b: c.unlocked("school"),
               lambda c, b: _near(c, b, 2, lambda n: n.kind == "school")),
    "power": ("Nhà tôi hay bị cúp điện", "power",
              lambda c, b: c.supply < c.demand * 1.05,
              lambda c, b: c.supply >= c.demand),
    "clean": ("Không khí quanh nhà ô nhiễm quá", "smog",
              lambda c, b: b.local_eco < 0,
              lambda c, b: b.local_eco >= 0),
    "water": ("Nước máy nhà tôi chảy yếu quá", "water",
              lambda c, b: c.water_supply < c.water_demand * 1.05,
              lambda c, b: c.water_supply >= c.water_demand),
    "bus": ("Cần trạm xe buýt gần nhà để đi làm", "bus",
            lambda c, b: c.unlocked("bus_stop") and c.congestion > 0.6,
            lambda c, b: _near(c, b, 2, lambda n: n.kind in ("bus_stop", "metro"))),
    "bigger": ("Gia đình đông người, muốn nhà rộng hơn", "up",
               lambda c, b: b.kind == "house" and b.level == 0 and c.upgrade_cost(b) is not None,
               lambda c, b: b.level >= 1),
}


class Requests:
    def __init__(self, cfg, seed):
        self.cfg = cfg or {}
        self.rng = random.Random(seed * 17 + 3)
        self.active = []          # dict: b, type, left
        self.cool = self.cfg.get("first", 4)

    def of(self, b):
        return next((r for r in self.active if r["b"] is b), None)

    def _reward(self, city):
        ph = min(3, city.level.get("phase", 1)) - 1
        return self.cfg["money"][ph], self.cfg["leaf"]

    def check(self, city):
        """Trao thưởng cho các yêu cầu vừa được đáp ứng (gọi sau mỗi hành động và mỗi lượt)."""
        if not self.cfg:
            return
        for r in list(self.active):
            b = r["b"]
            if (b.x, b.y) not in city.grid or city.grid[(b.x, b.y)] is not b:
                self.active.remove(r)
                continue
            if TYPES[r["type"]][3](city, b):
                self.active.remove(r)
                money, leaf = self._reward(city)
                city.money += money
                city.leaf += leaf
                city.stats["requests"] = city.stats.get("requests", 0) + 1
                city.messages.append(("request_done", "Người dân cảm ơn: \"%s\" đã được đáp ứng! +$%d, +%d lá"
                                      % (TYPES[r["type"]][0], money, leaf)))

    def step(self, city):
        if not self.cfg:
            return
        self.check(city)
        for r in list(self.active):
            r["left"] -= 1
            if r["left"] <= 0:
                self.active.remove(r)
                city.messages.append(("request_fail", "Yêu cầu \"%s\" đã hết hạn." % TYPES[r["type"]][0]))
        self.cool -= 1
        if self.cool > 0 or len(self.active) >= self.cfg["max"]:
            return
        self.cool = self.rng.randint(*self.cfg["gap"])
        homes = [b for b in city.grid.values() if city.B[b.kind]["cat"] == "res" and city.B[b.kind]["pop"] > 0
                 and not b.abandoned and not self.of(b)]
        if not homes:
            return
        b = self.rng.choice(homes)
        kinds = [k for k, t in TYPES.items() if t[2](city, b) and not t[3](city, b)]
        if not kinds:
            return
        k = self.rng.choice(kinds)
        self.active.append({"b": b, "type": k, "left": self.cfg["turns"]})
        city.messages.append(("request_new", "Một hộ dân mong muốn: \"%s\" (còn %d lượt)" % (TYPES[k][0], self.cfg["turns"])))

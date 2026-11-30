"""Task 1 + Task 2 – Lõi mô phỏng thành phố theo lượt (không phụ thuộc Pygame).

Mỗi lượt (turn) = một "tháng" của thành phố. Bản Pygame chạy lượt theo thời gian
thực (mặc định 7 giây/lượt, có tạm dừng/tua nhanh), còn script cân bằng (tools/simulate.py)
gọi trực tiếp `City.step()` hàng nghìn lần không cần đồ họa.

Chỉ số chính:
  money  (B)  – ngân sách
  eco         – điểm môi trường "chiếc lá xanh" (tính lại mỗi lượt)
  leaf        – lá xanh tích lũy, dùng làm tài nguyên nâng cấp nhà ở
  mat         – nguyên vật liệu: xây/nâng cấp tốn vật liệu; xưởng vật liệu và trạm rác sản xuất thêm
  co2 / aqi   – khí thải tồn đọng và chỉ số chất lượng không khí
  supply/demand – năng lượng cung/cầu
  waste       – rác tồn đọng
  pop         – dân số
"""
import random

from .policies import PolicyManager
from .events import EventManager
from .tech import Research
from .citizens import Requests
from .perks import perk_values
from .society import Society
from .config import FOOTPRINTS

NO_ECO = {"co2": 1.0, "waste": 1.0, "energy": 1.0, "eco": 0}
ENERGY_SOURCE = {"windmill": "wind", "windplant": "wind", "solar": "solar", "hydro": "hydro"}


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


class Building:
    __slots__ = ("kind", "x", "y", "w", "h", "level", "eco_lv", "abandoned", "rent_mult", "local_eco",
                 "income", "bubble", "bubble_ttl", "built_turn", "cond", "noise", "svc")

    def __init__(self, kind, x, y, level=0, turn=0):
        self.kind, self.x, self.y, self.level = kind, x, y, level
        self.w, self.h = FOOTPRINTS.get(kind, (1, 1))
        self.eco_lv = 0         # hạng sinh thái đã mua cho riêng tòa này
        self.abandoned = False
        self.rent_mult = 1.0
        self.local_eco = 0.0
        self.income = 0.0
        self.bubble = None      # ("money"|"leaf", value)
        self.bubble_ttl = 0
        self.built_turn = turn
        self.cond = 100.0       # độ bền (%): giảm mỗi lượt, về 0 là hỏng hẳn
        self.noise = 0.0        # tiếng ồn tại công trình (xem game/society.py)
        self.svc = 0            # cờ vùng phủ dịch vụ công: 1 cứu hỏa, 2 công an, 4 y tế

    def tiles(self):
        return [(self.x + i, self.y + j) for i in range(self.w) for j in range(self.h)]


def rect_gap(ax, ay, aw, ah, bx, by, bw, bh):
    """Khoảng cách theo ô giữa hai hình chữ nhật (0 nếu chạm hoặc chồng nhau)."""
    gx = max(0, ax - (bx + bw - 1), bx - (ax + aw - 1))
    gy = max(0, ay - (by + bh - 1), by - (ay + ah - 1))
    return max(gx, gy)


def expectations(bal, level, perks):
    """Kỳ vọng của người dân: ở màn chiến dịch, thành phố càng nhiều nâng cấp sao thì mục tiêu dân số, ngân sách,
    thu nhập càng cao (mỗi sao đã tiêu +per_star, tối đa max) – nâng cấp vẫn có ích mà độ khó được giữ nguyên.
    Trả về màn mới (không sửa màn gốc); màn đã áp rồi thì giữ nguyên."""
    cfg = bal.get("expectations")
    if not cfg or level.get("mode") or level.get("expect") is not None or not perks:
        return level
    pc = bal.get("perks", {})
    spent = sum(sum(pc[k]["costs"][:t]) for k, t in perks.items() if k in pc and isinstance(t, int) and t > 0)
    k = min(cfg["max"], spent * cfg["per_star"])
    if k <= 0:
        return level
    goals = []
    for key, op, val, label in level["goals"]:
        if key in cfg["keys"] and op == ">=" and val > 0:
            step = 10 if key in ("pop", "income") else 500
            new = int(round(val * (1 + k) / step) * step)
            label = label.replace(str(val), str(new), 1)
            val = new
        goals.append((key, op, val, label))
    out = dict(level, goals=goals, expect=round(k, 3))
    return out


def road_lines(size):
    return [i for i in range(size) if i % 3 == 2]


class City:
    def __init__(self, bal, level, seed=None, perks=None):
        self.bal = bal
        self.land_id = level.get("land")
        self.land = dict(bal.get("lands", {}).get(self.land_id, {}).get("mods", {}))
        for k, v in level.get("land_mods", {}).items():      # lá bài của Hành trình ngẫu nhiên
            self.land[k] = self.land.get(k, 1.0) * v
        self.perks = perk_values(bal, perks)
        for k, v in level.get("bonus_perks", {}).items():
            self.perks[k] = self.perks.get(k, 0) + v
        self.B = bal["buildings"]
        self.E = bal["economy"]
        self.ENV = bal["environment"]
        self.P = bal["population"]
        level = expectations(bal, level, perks)
        self.level = level
        self.start_level = level          # màn gốc (Net Zero thay self.level nhưng phát lại cần màn ban đầu)
        self.perk_levels = dict(perks or {})
        self.actions = []                 # nhật ký hành động để phát lại ván: [lượt, mã, tham số…]
        # Mở rộng đất: bản đồ có thêm `margin` ô đất hoang mỗi phía, mua theo lô PARCEL×PARCEL.
        # margin là bội số của 3 để lưới đường trong vùng đất ban đầu giữ nguyên như bản đồ gốc.
        exp = bal.get("expansion")
        self.base = level["size"]
        self.free = level.get("mode") in ("sandbox", "endless", "editor")   # Tự do / Net Zero: không thắng/thua
        self.netzero = None                                     # hành trình Net Zero 2050 (game/netzero.py)
        self.margin = level.get("margin", exp["margin"]) if exp else 0
        self.size = self.base + 2 * self.margin
        M = self.margin
        self.owned = {(x, y) for x in range(M, M + self.base) for y in range(M, M + self.base)}
        self.parcels_bought = 0
        self.undo_stack = []
        self._road_key, self._road_n = None, 0
        self.trips = self.transit_cap = 0.0
        rl = set(road_lines(self.size))
        self.roads = {(x, y) for x in range(self.size) for y in range(self.size) if x in rl or y in rl}
        self.grid = {}          # ô gốc → công trình (mỗi công trình xuất hiện đúng một lần)
        self.occ = {}           # mọi ô đang bị chiếm → công trình
        self.money = float(level["money"]) + self.perk("start_money")
        self.leaf = float(level.get("leaf", bal.get("start_leaf", 0))) + self.perk("start_leaf")
        self.mat = float(level.get("mat", bal.get("start_mat", {}).get(str(level.get("phase", 1)), 0)))
        self.mat_income = 0.0
        self.pop = 0.0
        self.co2 = float(level.get("co2", 0))
        self.waste = float(level.get("waste", 0))
        self.turn = 0
        seed = level["seed"] if seed is None else seed
        self.seed = seed
        self.policies = PolicyManager(bal["policies"])
        self.events = EventManager(bal["events"], seed, level)
        self.research = Research(bal)
        self.requests = Requests(bal.get("requests"), seed)
        self.society = Society(bal, seed)   # thuế, việc làm, dịch vụ công, tiếng ồn, nước bẩn, giao thương
        self.fx_rng = random.Random(seed * 7 + 1)
        self.history = {k: [] for k in ("money", "eco", "co2", "aqi", "pop", "supply", "demand", "waste", "income",
                                        "mat", "water_s", "water_d", "traffic", "unemp", "happy")}
        self.decisions = []  # (turn, nhãn, loại) -> dùng cho "biểu đồ hậu quả quyết định"
        self.messages = []   # thông báo mới cho UI
        self.stats = {"built": 0, "upgrades": 0, "lv3": 0, "co2_cut": 0.0, "max_eco": -9999, "min_eco": 9999,
                      "bubbles": 0, "smog_survived": 0, "leak_fixed": 0, "demolished": 0, "max_money": 0,
                      "max_pop": 0, "spent": 0.0, "earned": 0.0, "mat_used": 0.0}
        self.finished = None  # "win" | "lose" | None
        self.lose_reason = ""
        for kind, x, y, lv in level.get("preset", []):
            if self.fits(kind, x + M, y + M):
                b = Building(kind, x + M, y + M, lv)
                if level.get("preset_cond") and bal.get("wear", {}).get("per_turn", {}).get(self.B[kind]["cat"]):
                    b.cond = float(level["preset_cond"])     # màn trùm: nhà cửa xuống cấp sẵn
                self._put(b)
        self.recompute()
        self.pop = self.capacity * 0.6
        self.recompute()
        self.blueprints = set()
        self.pop_scale = 0.0 if self.free else bal.get("blueprint_phase", {}).get(str(level.get("phase", 1)), 1.0)
        self._open_blueprints(announce=False)

    # ------------------------------------------------------------------ helpers
    def _log(self, op, *args):
        self.actions.append([self.turn, op] + list(args))

    def perk(self, pid):
        return self.perks.get(pid, 0)

    def land_mod(self, key, default=1.0):
        return self.land.get(key, default)

    def has_tech(self, tid):
        return self.research.has(tid)

    def tech(self, tid):
        return self.research.value(tid)

    def energy_of(self, kind):
        """Điện của công trình sau khi tính vùng đất, nâng cấp, công nghệ và bão."""
        e = self.B[kind]["energy"]
        src = ENERGY_SOURCE.get(kind)
        if src:
            e *= self.land_mod(src) * (1 + self.perk(src + "_eff")) * (1 + self.tech("battery2"))
            if src == "wind":
                e *= self.events.wind_mult(self)
        return e

    def decide(self, label, cat):
        self.decisions.append((self.turn, label, cat))

    def count(self, kind):
        return sum(1 for b in self.grid.values() if b.kind == kind)

    def count_cat(self, cat):
        return sum(1 for b in self.grid.values() if self.B[b.kind]["cat"] == cat)

    def foot(self, kind):
        return FOOTPRINTS.get(kind, (1, 1))

    def fits(self, kind, x, y):
        """Toàn bộ các ô của công trình có nằm trên đất trống không."""
        w, h = self.foot(kind)
        for i in range(w):
            for j in range(h):
                t = (x + i, y + j)
                if t not in self.owned or t in self.roads or t in self.occ:
                    return False
        return True

    # ------------------------------------------------------------------ mở rộng đất
    PARCEL = 3

    def parcel_of(self, x, y):
        return x // self.PARCEL, y // self.PARCEL

    def parcel_tiles(self, p):
        P = self.PARCEL
        return [(x, y) for x in range(p[0] * P, p[0] * P + P) for y in range(p[1] * P, p[1] * P + P)
                if 0 <= x < self.size and 0 <= y < self.size]

    def parcel_land(self, p):
        """Ô đất (không phải đường) chưa sở hữu trong lô p."""
        return [t for t in self.parcel_tiles(p) if t not in self.owned and t not in self.roads]

    def can_buy(self, p):
        """Lô mua được: còn đất chưa sở hữu và có ô (kể cả ô đường) nằm cạnh hoặc trùng đất đã có."""
        if not self.margin or self.level.get("no_expand") or not self.parcel_land(p):
            return False
        own = self.owned
        return any(t in own or (t[0] + 1, t[1]) in own or (t[0] - 1, t[1]) in own or (t[0], t[1] + 1) in own
                   or (t[0], t[1] - 1) in own for t in self.parcel_tiles(p))

    def buyable_parcels(self):
        n = (self.size + self.PARCEL - 1) // self.PARCEL
        return [(i, j) for i in range(n) for j in range(n) if self.can_buy((i, j))]

    def parcel_cost(self, p=None):
        cfg = self.bal["expansion"]
        base = cfg["cost"][str(self.level.get("phase", 1))]
        land = len(self.parcel_land(p)) / 4.0 if p else 1.0    # lô bị cắt ở mép bản đồ thì rẻ hơn
        return int(round(base * (1 + cfg["step"] * self.parcels_bought) * max(0.5, land)
                         * (1 - self.perk("land_discount")) / 10.0) * 10)

    def buy_parcel(self, p):
        if not self.can_buy(p):
            return False, "Không mua được lô này"
        cost = self.parcel_cost(p)
        if self.money < cost:
            return False, "Không đủ tiền (cần $%d)" % cost
        self.money -= cost
        self.stats["spent"] += cost
        new = set(self.parcel_tiles(p)) - self.owned
        self.owned.update(new)
        self.parcels_bought += 1
        self.stats["land"] = self.stats.get("land", 0) + 1
        self.decide("Mua lô đất", "policy")
        self.recompute()
        self._undo_push({"type": "parcel", "tiles": new, "cost": cost, "label": "mua lô đất"})
        self._log("buy", p[0], p[1])
        return True, ""

    # ------------------------------------------------------------------ hoàn tác (trong cùng một lượt)
    def _undo_push(self, entry):
        entry["req"] = self.stats.get("requests", 0)
        entry["dlen"] = len(self.decisions) - 1
        self.undo_stack.append(entry)

    def can_undo(self):
        """(được không, lý do / mô tả hành động)."""
        if not self.undo_stack:
            return False, "Không có gì để hoàn tác trong lượt này"
        e = self.undo_stack[-1]
        if self.stats.get("requests", 0) != e["req"]:
            return False, "Không thể hoàn tác: hành động này đã giúp nhận thưởng từ người dân"
        b = e.get("b")
        if b is not None and ((b.x, b.y) not in self.grid or self.grid[(b.x, b.y)] is not b):
            return False, "Không thể hoàn tác: công trình không còn"
        if e["type"] == "parcel" and any(t in self.occ for t in e["tiles"]):
            return False, "Không thể hoàn tác: đã xây trên lô đất này"
        return True, e["label"]

    def undo(self):
        ok, why = self.can_undo()
        if not ok:
            return False, why
        e = self.undo_stack.pop()
        t, b = e["type"], e.get("b")
        self.money += e.get("cost", 0)
        self.stats["spent"] -= e.get("cost", 0)
        self.leaf += e.get("leaf", 0)
        self.mat += e.get("mat", 0)
        self.stats["mat_used"] -= e.get("mat", 0)
        if t == "place":
            del self.grid[(b.x, b.y)]
            for tile in b.tiles():
                del self.occ[tile]
            self.stats["built"] -= 1
        elif t == "upgrade":
            b.level -= 1
            b.cond = e["cond"]
            self.stats["upgrades"] -= 1
            self.stats["lv3"] -= e["lv3"]
        elif t == "eco":
            b.eco_lv -= 1
            self.stats["eco_upgrades"] -= 1
        elif t == "parcel":
            self.owned -= e["tiles"]
            self.parcels_bought -= 1
            self.stats["land"] -= 1
        del self.decisions[e["dlen"]:]
        self.recompute()
        self._log("undo")
        return True, e["label"]

    def snap(self, kind, x, y):
        """Tìm ô gốc đặt vừa công trình sao cho vẫn phủ ô dưới con trỏ."""
        w, h = self.foot(kind)
        for i in range(w):
            for j in range(h):
                if self.fits(kind, x - i, y - j):
                    return x - i, y - j
        return x, y

    def _put(self, b):
        self.grid[(b.x, b.y)] = b
        for t in b.tiles():
            self.occ[t] = b

    def lots(self, kind=None):
        """Các vị trí đặt được: ô trống, hoặc ô gốc vừa với công trình `kind`."""
        cells = [(x, y) for x in range(self.size) for y in range(self.size) if (x, y) in self.owned]
        if kind is None:
            return [t for t in cells if t not in self.roads and t not in self.occ]
        return [t for t in cells if self.fits(kind, *t)]

    def neighbors(self, x, y, r, w=1, h=1):
        for (bx, by), b in self.grid.items():
            if (bx, by) != (x, y) and rect_gap(x, y, w, h, bx, by, b.w, b.h) <= r:
                yield b

    def mult(self, b):
        if b.level == 0:
            return 1.0
        return self.B[b.kind]["levels"][b.level - 1]["mult"]

    def unlocked(self, kind):
        if kind not in self.level["unlocked"]:
            return False
        if kind == "tech":
            return bool(self.bal.get("tech"))
        if not kind.startswith("policy:") and kind not in self.B:
            return False  # bộ tham số cũ (balance_before.json) chưa có công trình này
        return kind.startswith("policy:") or not self.bal.get("blueprints") or kind in self.blueprints

    def blueprint_need(self, kind):
        """Dân số cần để mở bản vẽ trong màn này; None nếu màn này không có công trình đó."""
        if kind not in self.level["unlocked"]:
            return None
        for stage in self.bal.get("blueprints", []):
            if kind in stage["kinds"]:
                return int(stage["pop"] * self.pop_scale)
        return 0

    def _open_blueprints(self, announce=True):
        fresh = []
        for stage in self.bal.get("blueprints", []):
            if self.pop >= stage["pop"] * self.pop_scale:
                for k in stage["kinds"]:
                    if k in self.level["unlocked"] and k not in self.blueprints:
                        self.blueprints.add(k)
                        fresh.append(k)
        if fresh and announce:
            self.messages.append(("blueprint", "Bản vẽ mới: " + ", ".join(self.B[k]["name"] for k in fresh)))
        return fresh

    # ------------------------------------------------------------------ hạng sinh thái
    def eco_fx(self, b):
        """Hệ số môi trường hiện có của tòa nhà; các bậc trong balance.json đã là giá trị cộng dồn."""
        if not b.eco_lv:
            return NO_ECO
        return self.bal["eco_upgrade"]["tiers"][b.eco_lv - 1]

    def eco_upgrade_cost(self, b):
        cfg = self.bal.get("eco_upgrade")
        if not cfg or self.B[b.kind]["cat"] not in cfg["cats"] or b.eco_lv >= len(cfg["tiers"]):
            return None
        t = cfg["tiers"][b.eco_lv]
        k = 1 - self.perk("upgrade_discount")
        return int(round(self.B[b.kind]["cost"] * t["cost_mult"] * k)), int(round(t["leaf"] * k))

    def eco_upgrade(self, b):
        u = self.eco_upgrade_cost(b)
        if not u:
            return False, "Đã đạt hạng sinh thái cao nhất"
        cost, leaf = u
        if self.money < cost:
            return False, "Không đủ tiền"
        if self.leaf < leaf:
            return False, "Không đủ lá xanh"
        self.money -= cost
        self.leaf -= leaf
        self.stats["spent"] += cost
        b.eco_lv += 1
        self.stats["eco_upgrades"] = self.stats.get("eco_upgrades", 0) + 1
        self.decide("Hạng xanh %d: %s" % (b.eco_lv, self.B[b.kind]["name"]), "eco")
        self.recompute()
        self._undo_push({"type": "eco", "b": b, "cost": cost, "leaf": leaf, "label": "nâng hạng xanh"})
        self._log("eco", b.x, b.y)
        self.requests.check(self)
        return True, ""

    # ------------------------------------------------------------------ chi phí
    def is_green(self, kind):
        d = self.B[kind]
        return d["cat"] == "eco" or d.get("renewable", False) or d.get("green", False)

    def cap_sum(self, key):
        """Tổng hiệu ứng `key` của các công trình đang hoạt động (trường học, trạm sạc, pin…), có trần."""
        v = sum(self.B[b.kind].get(key, 0) for b in self.grid.values() if not b.abandoned)
        return min(v, self.bal.get("building_caps", {}).get(key, 1.0))

    def cost_of(self, kind):
        c = self.B[kind]["cost"]
        if self.is_green(kind):
            c *= self.events.green_discount() * (1 - self.perk("green_discount"))
        else:
            c *= self.land_mod("build_cost")
        return int(round(c))

    def upgrade_cost(self, b):
        lv = self.B[b.kind].get("levels", [])
        if b.level >= len(lv) or self.is_broken(b):   # đã hỏng hẳn thì chỉ còn cách phá dỡ, xây mới
            return None
        u = lv[b.level]
        k = 1 - self.perk("upgrade_discount")
        if u["leaf"]:  # sự kiện công nghệ xanh chỉ giảm giá nâng cấp nhà ở
            k *= self.events.green_discount()
        return int(round(u["cost"] * k)), int(round(u["leaf"] * k)), u["name"]

    def mat_of(self, kind):
        """Vật liệu cần để xây."""
        return int(round(self.B[kind].get("mat", 0) * (1 - self.tech("recycled"))))

    def upgrade_mat(self, b):
        """Vật liệu cần cho bậc nâng cấp kế tiếp (0 nếu đã tối đa)."""
        lv = self.B[b.kind].get("levels", [])
        if b.level >= len(lv):
            return 0
        return int(round(lv[b.level].get("mat", 0) * (1 - self.perk("upgrade_discount")) * (1 - self.tech("recycled"))))

    def upgrade_gain(self, b):
        """Thu nhập tăng thêm mỗi lượt nếu nâng cấp, tính theo tình hình hiện tại."""
        lv = self.B[b.kind].get("levels", [])
        if b.level >= len(lv) or b.abandoned:
            return 0.0
        return b.income * (lv[b.level]["mult"] / self.mult(b) - 1)

    def can_place(self, kind, x, y):
        w, h = self.foot(kind)
        for i in range(w):
            for j in range(h):
                t = (x + i, y + j)
                if not (0 <= t[0] < self.size and 0 <= t[1] < self.size):
                    return False, "Ngoài bản đồ"
                if t not in self.owned and t not in self.roads:
                    return False, "Đất chưa mua – bấm nút Mở rộng đất (phím E)"
                if t in self.roads:
                    return False, "Không đủ đất: vướng đường" if w * h > 1 else "Đây là đường"
                if t in self.occ:
                    return False, "Không đủ đất: vướng công trình khác" if w * h > 1 else "Ô đã có công trình"
        if not self.unlocked(kind):
            return False, "Chưa mở khóa"
        if self.money < self.cost_of(kind):
            return False, "Không đủ tiền"
        if self.mat < self.mat_of(kind):
            return False, "Không đủ vật liệu (cần %d)" % self.mat_of(kind)
        return True, ""

    # ------------------------------------------------------------------ hành động
    def place(self, kind, x, y):
        ok, why = self.can_place(kind, x, y)
        if not ok:
            return False, why
        c = self.cost_of(kind)
        self.money -= c
        self.stats["spent"] += c
        m = self.mat_of(kind)
        self.mat -= m
        self.stats["mat_used"] += m
        b = Building(kind, x, y, 0, self.turn)
        self._put(b)
        self.stats["built"] += 1
        cat = self.B[kind]["cat"]
        self.decide("Xây " + self.B[kind]["name"], cat)
        self.recompute()
        self._undo_push({"type": "place", "b": b, "cost": c, "mat": m, "label": "xây " + self.B[kind]["name"]})
        self._log("place", kind, x, y)
        self.requests.check(self)
        return True, ""

    # ------------------------------------------------------------------ xem trước tác động
    def preview(self, kind, x, y):
        """Chỉ số thay đổi thế nào nếu xây `kind` tại (x, y): đặt thử, tính lại rồi gỡ ra.
        Không trừ tiền, không chạm tới yêu cầu của dân hay lịch sử."""
        if not self.fits(kind, x, y):
            return None
        keys = ("capacity", "net_income", "eco", "supply", "demand", "water_supply", "water_demand",
                "congestion", "happy", "emissions", "absorb", "waste_gen", "waste_proc", "mat_income")
        self.recompute()
        before = {k: getattr(self, k) for k in keys}
        was_abandoned = {id(n) for n in self.grid.values() if n.abandoned}
        b = Building(kind, x, y, 0, self.turn)
        self._put(b)
        try:
            self.recompute()
            after = {k: getattr(self, k) for k in keys}
            # nhà/cửa hàng sẽ bị bỏ hoang vì công trình này
            newly = sum(1 for n in self.grid.values() if n is not b and n.abandoned and id(n) not in was_abandoned)
        finally:
            del self.grid[(b.x, b.y)]
            for t in b.tiles():
                del self.occ[t]
            self.recompute()
        out = {k: after[k] - before[k] for k in keys}
        out["abandon"] = newly
        return out

    # ------------------------------------------------------------------ độ bền
    def wear_rate(self, b):
        return self.bal.get("wear", {}).get("per_turn", {}).get(self.B[b.kind]["cat"], 0.0)

    def is_broken(self, b):
        return self.wear_rate(b) > 0 and b.cond <= 0

    def is_worn(self, b):
        """Xuống cấp: độ bền dưới ngưỡng nhưng chưa hỏng hẳn."""
        return self.wear_rate(b) > 0 and 0 < b.cond < self.bal["wear"]["worn_below"]

    def wear_mult(self, b):
        return self.bal["wear"]["worn_mult"] if self.is_worn(b) else 1.0

    def upgrade(self, b):
        u = self.upgrade_cost(b)
        if not u:
            return False, "Đã tối đa"
        cost, leaf, name = u
        if self.money < cost:
            return False, "Không đủ tiền"
        if self.leaf < leaf:
            return False, "Không đủ lá xanh"
        m = self.upgrade_mat(b)
        if self.mat < m:
            return False, "Không đủ vật liệu (cần %d)" % m
        self.money -= cost
        self.leaf -= leaf
        self.mat -= m
        self.stats["spent"] += cost
        self.stats["mat_used"] += m
        b.level += 1
        old_cond, b.cond = b.cond, 100.0          # nâng cấp = cải tạo, độ bền trở lại như mới
        self.stats["upgrades"] += 1
        cat = self.B[b.kind]["cat"]
        lv3 = int(cat == "res" and b.level == len(self.B[b.kind]["levels"]))
        self.stats["lv3"] += lv3
        self.decide("Nâng cấp " + name, cat)
        self.recompute()
        self._undo_push({"type": "upgrade", "b": b, "cost": cost, "leaf": leaf, "mat": m, "cond": old_cond, "lv3": lv3,
                         "label": "nâng cấp " + name})
        self._log("up", b.x, b.y)
        self.requests.check(self)
        return True, ""

    def demolish(self, b):
        self._log("del", b.x, b.y)
        refund = self.B[b.kind]["cost"] * self.E["demolish_refund"]
        self.money += refund
        self.mat += int(self.mat_of(b.kind) * self.E["demolish_refund"])
        del self.grid[(b.x, b.y)]
        for t in b.tiles():
            del self.occ[t]
        self.stats["demolished"] += 1
        self.decide("Phá " + self.B[b.kind]["name"], "bad" if self.B[b.kind]["cat"] == "eco" else "policy")
        self.recompute()

    def toggle_policy(self, pid):
        if not self.unlocked("policy:" + pid):
            return False, "Chưa mở khóa"
        cfg = self.bal["policies"][pid]
        turning_on = not self.policies.is_on(pid) or pid == "reforest"
        if turning_on and self.money < cfg["cost"]:
            return False, "Không đủ tiền"
        cost = self.policies.toggle(pid)
        self.money -= cost
        self.stats["spent"] += cost
        self.decide(("Bật " if self.policies.is_on(pid) else "Tắt ") + cfg["name"], "policy")
        self.recompute()
        self._log("pol", pid)
        return True, ""

    def set_tax(self, sector, value):
        """Đổi thuế suất (0–20%) cho nhà ở / thương mại / công nghiệp."""
        if self.society.set_tax(sector, value):
            self.decide("Thuế %s %d%%" % ({"res": "nhà ở", "com": "thương mại", "ind": "công nghiệp"}[sector],
                                          self.society.tax[sector]), "policy")
            self.recompute()
            self._log("tax", sector, self.society.tax[sector])
            return True
        return False

    def toggle_export(self, what):
        soc = self.society
        if not soc.trade_open(self):
            return False, ("Giao thương mở từ màn %d" % soc.TR["min_level"]) if soc.TR else "Chưa có giao thương"
        soc.export[what] = not soc.export[what]
        self.decide(("Bật" if soc.export[what] else "Tắt") + (" bán điện" if what == "power" else " bán nước"), "policy")
        self.recompute()
        self._log("exp", what)
        return True, ""

    def trade_mat(self, sell):
        ok, msg = self.society.mat_deal(self, sell)
        if ok:
            self.decide("Bán vật liệu" if sell else "Mua vật liệu", "policy")
            self.recompute()
            self._log("mat", bool(sell))
        return ok, msg

    def start_research(self, tid):
        ok, why = self.research.start(self, tid)
        if ok:
            self._log("res", tid)
        return ok, why

    def resolve_event(self, pay):
        if not self.events.pending_decision:
            return
        self._log("ev", bool(pay))
        self.events.resolve(self, pay)
        self.recompute()

    def collect(self, b, bonus=0.0):
        if not b.bubble:
            return 0
        self._log("col", b.x, b.y, round(bonus, 3))
        kind, v = b.bubble
        v = int(round(v * (1 + bonus)))
        if kind == "money":
            self.money += v
            self.stats["earned"] += v
        else:
            self.leaf += v
        b.bubble = None
        self.stats["bubbles"] += 1
        return v

    # ------------------------------------------------------------------ mô hình chỉ số (Task 2)
    def recompute(self):
        """Tính lại các chỉ số tức thời từ trạng thái hiện tại (không tiến lượt)."""
        B, pol, ev = self.B, self.policies, self.events
        # 1) hiệu ứng lan tỏa (adjacency) cho từng tòa nhà
        for b in self.grid.values():
            b.rent_mult, b.local_eco = 1.0, 0.0
        for b in self.grid.values():
            aura = B[b.kind].get("aura")
            if not aura:
                continue
            eco_a = aura["eco"]
            if B[b.kind]["cat"] == "ind" and pol.is_active("pause_factory"):
                eco_a = 0
            elif eco_a < 0 and pol.is_active("carbon_tax"):
                eco_a *= 0.7
            for n in self.neighbors(b.x, b.y, aura["radius"], b.w, b.h):
                n.rent_mult += aura["rent"]
                n.local_eco += eco_a
        neg_floor = self.ENV["abandon_local_eco"]
        for b in self.grid.values():
            cat = B[b.kind]["cat"]
            b.abandoned = (cat in ("res", "com") and b.local_eco <= neg_floor) or self.is_broken(b)
            if b.local_eco < 0:
                b.rent_mult *= max(0.0, 1 + b.local_eco / 40.0)
        soc = self.society
        soc.compute_noise(self)

        # 2) năng lượng
        supply = demand = renew = 0.0
        for b in self.grid.values():
            d = B[b.kind]
            e = self.energy_of(b.kind)
            if e > 0:
                supply += e
                if d.get("renewable"):
                    renew += e
            elif e < 0 and not b.abandoned:
                if d["cat"] == "ind" and pol.is_active("pause_factory"):
                    continue
                demand += -e * (self.mult(b) ** 0.8) * self.eco_fx(b)["energy"]
        # pin lưu trữ giữ lại điện tái tạo dư; chính sách áp mái biến mỗi nhà ở thành nhà máy điện nhỏ
        homes = sum(1 for b in self.grid.values() if B[b.kind]["cat"] == "res" and B[b.kind]["pop"] > 0
                    and not b.abandoned)
        self.rooftop = pol.rooftop_per_home() * homes
        self.battery_bonus = renew * self.cap_sum("renew_boost")
        supply += self.rooftop + self.battery_bonus
        renew += self.rooftop + self.battery_bonus
        demand *= ev.demand_mult() * self.land_mod("demand") * (1 - self.perk("demand_cut")) * pol.demand_mult() \
            * (1 - self.tech("smart_home"))
        self.supply, self.demand, self.renew_supply = supply, demand, renew
        self.energy_ratio = 1.0 if demand <= 0 else min(1.0, supply / demand)
        ef = self.E["energy_floor"] + (1 - self.E["energy_floor"]) * self.energy_ratio

        # 2b) nước: nguồn tự nhiên theo vùng đất + tháp nước/nhà máy nước; hạn hán làm cạn bớt
        W = self.bal.get("water")
        wsup = wdem = 0.0
        if W:
            base = W.get("base_phase", {}).get(str(self.level.get("phase", 1)), W["base"])
            wsup = base * self.land_mod("water")
            for b in self.grid.values():
                d = B[b.kind]
                if b.abandoned:
                    continue
                if d.get("water", 0) > 0:
                    wsup += d["water"]
                elif d["cat"] in W["use"] and not (d["cat"] == "ind" and pol.is_active("pause_factory")):
                    wdem += W["use"][d["cat"]] * (self.mult(b) ** 0.8)
            wsup = max(0.0, wsup - soc.compute_water_pollution(self))    # nước bẩn: mất bớt nguồn sạch
            if ev.is_active("drought"):
                wsup *= W["drought"]
            wdem *= 1 - self.perk("water_save")
        self.water_supply, self.water_demand = wsup, wdem
        self.water_ratio = 1.0 if wdem <= 0 else min(1.0, wsup / wdem)

        # 2c) giao thông: lượt đi lại so với sức chứa của đường + xe buýt, tàu điện
        T = self.bal.get("traffic")
        self.congestion = self.jam = 0.0
        if T:
            if self._road_key != len(self.owned):
                self._road_key = len(self.owned)
                self._road_n = len(self.roads & self.owned)
            cap = self._road_n * T["per_road"] + sum(B[b.kind].get("transit", 0) for b in self.grid.values()
                                                     if not b.abandoned)
            if pol.is_active("ebus"):
                cap *= 1 + T["ebus_cap"]
            cap *= 1 + self.perk("smart_traffic")
            n_com = sum(1 for b in self.grid.values() if B[b.kind]["cat"] == "com" and not b.abandoned)
            n_ind = 0 if pol.is_active("pause_factory") else \
                sum(1 for b in self.grid.values() if B[b.kind]["cat"] == "ind" and not b.abandoned)
            trips = (self.pop * T["pop"] + T["com"] * n_com + T["ind"] * n_ind) * pol.trips_mult()
            self.transit_cap, self.trips = cap, trips
            self.congestion = trips / max(1.0, cap)
            self.jam = clamp((self.congestion - T["free"]) / T["span"], 0.0, 1.0)

        # 2d) dịch vụ công (vùng phủ) và việc làm
        soc.compute_services(self)
        soc.compute_jobs(self)

        # 3) khí thải, hấp thụ, rác
        emis = absorb = gen = proc = 0.0
        jam_co2 = 1 + (T["co2"] * self.jam if T else 0)
        self.traffic_cut = self.cap_sum("traffic_cut")     # trạm sạc xe điện
        for b in self.grid.values():
            d = B[b.kind]
            c, cat = d["co2"], d["cat"]
            m = self.mult(b)
            fx = self.eco_fx(b)
            if c > 0:
                if b.abandoned:
                    continue
                if cat == "ind":
                    c *= pol.ind_co2_mult() * (1 - self.perk("ind_filter")) * (1 - self.tech("filter"))
                elif d.get("fossil"):
                    c *= pol.fossil_co2_mult() * (1 - self.tech("filter"))
                else:
                    c *= pol.city_co2_mult() * (m ** 0.7) * (1 - self.traffic_cut) * (1 - self.tech("ev")) * jam_co2
                emis += c * fx["co2"]
            else:
                absorb += -c * self.land_mod("absorb") * (1 + self.perk("absorb_eff")) * (1 + self.tech("native_tree")) \
                    * ev.absorb_mult(self)
            w = d["waste"]
            if w > 0:
                if not b.abandoned and not (cat == "ind" and pol.is_active("pause_factory")):
                    gen += w * m * fx["waste"]
            else:
                proc += -w
        gen *= pol.waste_mult() * (1 - self.tech("ai_waste"))
        rf_eco, rf_abs = pol.reforest_effect()
        absorb += rf_abs
        self.emissions, self.absorb = emis, absorb
        self.waste_gen, self.waste_proc = gen, proc + self.ENV["landfill"] * self.land_mod("landfill") + self.perk("waste_proc")
        self.aqi = clamp(self.co2 * self.ENV["aqi_per_co2"], 0, 500)

        # 4) điểm môi trường (chiếc lá)
        eco = sum(B[b.kind]["eco"] + (2 * b.level if B[b.kind]["cat"] == "res" else 0) + self.eco_fx(b)["eco"]
                  for b in self.grid.values())
        eco += rf_eco + ev.eco_mod()
        eco += self.tech("green_roof") * homes      # mái nhà xanh
        eco -= min(self.ENV["waste_eco_cap"], self.waste / self.ENV["waste_eco_div"])
        if self.aqi > self.ENV["aqi_eco_threshold"]:
            eco -= (self.aqi - self.ENV["aqi_eco_threshold"]) / self.ENV["aqi_eco_div"]
        self.eco = round(eco)

        # 5) dân số
        cap = sum(B[b.kind]["pop"] * self.mult(b) for b in self.grid.values() if not b.abandoned)
        self.capacity = cap
        P = self.P
        parts = {
            "Môi trường (điểm lá)": clamp(self.eco / P["happy_eco_div"], -0.5, 0.2),
            "Không khí ô nhiễm": -max(0.0, self.aqi - 100) / P["happy_aqi_div"],
            "Thiếu điện": -(1 - self.energy_ratio) * 0.5,
            "Rác tồn đọng": -self.waste / P["happy_waste_div"],
            "Chính sách & sự kiện": pol.happy_bonus() + ev.happy_mod(),
            "Trường học": self.cap_sum("happy"),
            "Thiếu nước": -(1 - self.water_ratio) * W["happy"] if W else 0.0,
            "Kẹt xe": -T["happy"] * self.jam if T else 0.0,
            "Thuế": soc.tax_happy(),
            "Thất nghiệp": -soc.jobs_happy(),
            "Thiếu y tế & an ninh": -soc.service_happy(),
            "Tiếng ồn": -soc.noise_happy(self),
            "Nước bẩn": -soc.water_happy(),
        }
        self.happy_parts = parts
        self.happy = clamp(1.0 + sum(parts.values()), 0.1, 1.2)
        self.pop_target = cap * min(1.0, self.happy)

        # 6) thu nhập dự kiến mỗi lượt
        eco_m = 1 + clamp(self.eco / self.E["eco_income_div"], self.E["eco_income_min"], self.E["eco_income_max"])
        occ = 0.0 if cap <= 0 else min(1.0, self.pop / cap)
        ncom = sum(B[b.kind].get("need", 1) for b in self.grid.values() if B[b.kind]["cat"] == "com")
        cust = 1.0 if ncom == 0 else clamp(self.pop / (self.E["com_need_pop"] * ncom), 0.3, 1.0)
        self.occupancy, self.customers = occ, cust
        income = 0.0
        parts = {"res": 0.0, "com": 0.0, "ind": 0.0, "other": 0.0}
        labor = soc.labor_mult()
        wf = W["res_income_min"] + (1 - W["res_income_min"]) * self.water_ratio if W else 1.0   # thiếu nước
        tf = 1 - T["com_income"] * self.jam if T else 1.0                                       # kẹt xe
        for b in self.grid.values():
            d = B[b.kind]
            cat, base = d["cat"], d["income"]
            if b.abandoned or base <= 0:
                b.income = 0.0
            elif cat == "res":
                b.income = base * self.mult(b) * occ * b.rent_mult * ef * eco_m \
                    * self.land_mod("res_income") * (1 + self.perk("rent_bonus")) * wf \
                    * soc.tax_mult("res") * soc.noise_rent(self, b)
            elif cat == "com":
                b.income = base * self.mult(b) * b.rent_mult * cust * ef * eco_m * ev.com_mult() * self.land_mod("com_income") \
                    * pol.com_income_mult() * tf * soc.tax_mult("com") * labor * soc.com_crime_mult(b)
            elif cat == "ind":
                b.income = base * ef * pol.ind_income_mult() * soc.tax_mult("ind") * labor
            else:
                b.income = base
            b.income *= self.wear_mult(b)
            income += b.income
            parts[cat if cat in parts else "other"] += b.income
        tax = 0.0
        if pol.is_active("carbon_tax"):
            tax = self.bal["policies"]["carbon_tax"]["tax_per_co2"] * sum(
                B[b.kind]["co2"] for b in self.grid.values() if B[b.kind]["cat"] == "ind" or B[b.kind].get("fossil"))
        b_upkeep = sum(B[b.kind]["upkeep"] for b in self.grid.values())
        upkeep = b_upkeep + pol.upkeep()
        trade = soc.compute_trade(self)
        parts.update(carbon=tax, trade=trade, upkeep_b=-b_upkeep, upkeep_p=-pol.upkeep())
        self.income_parts = parts
        self.gross_income = income + tax + trade
        self.upkeep = upkeep
        self.net_income = income + tax + trade - upkeep

        # 7) nguyên vật liệu: nguồn cơ bản + xưởng/trạm rác (cần điện để chạy hết công suất)
        prod = sum(B[b.kind].get("mat_prod", 0) for b in self.grid.values() if not b.abandoned)
        self.mat_income = self.E.get("mat_base", 0) + prod * ef

    # ------------------------------------------------------------------ tiến 1 lượt
    def step(self):
        if self.finished:
            return
        self.undo_stack.clear()     # chỉ hoàn tác được trong lượt đang chơi
        self.recompute()
        self.turn += 1
        # tiền + vật liệu
        self.money += self.net_income
        self.mat += self.mat_income
        self.stats["earned"] += self.gross_income
        # lá xanh tích lũy
        if self.eco > 0:
            self.leaf += self.eco * self.E["leaf_per_eco"]
        # CO₂ tồn đọng
        decay = self.ENV["co2_decay"] + self.land_mod("co2_decay", 0.0)
        self.co2 = max(0.0, self.co2 * decay + self.emissions - self.absorb)
        # CO₂ cắt giảm nhờ năng lượng tái tạo (so với cùng lượng điện từ than)
        used_renew = min(self.renew_supply, self.demand)
        self.stats["co2_cut"] += used_renew * self.ENV["fossil_co2_per_energy"]
        # rác
        self.waste = max(0.0, self.waste + self.waste_gen - self.waste_proc)
        # dân số dịch dần về mục tiêu
        self.pop += (self.pop_target - self.pop) * self.P["move_rate"]
        # công trình xuống cấp dần theo thời gian
        for b in self.grid.values():
            r = self.wear_rate(b)
            if r > 0 and b.cond > 0:
                b.cond = max(0.0, b.cond - r)
                if b.cond <= 0:
                    self.messages.append(("broken", self.B[b.kind]["name"]))
        for b, saved in self.society.fires(self):     # cháy nổ (trạm cứu hỏa dập kịp thì thiệt hại nhỏ)
            self.stats["fires"] = self.stats.get("fires", 0) + 1
            self.messages.append(("fire", (self.B[b.kind]["name"], saved, (b.x, b.y))))
        self._open_blueprints()
        # chính sách + sự kiện + nghiên cứu + yêu cầu của dân
        for m in self.policies.step():
            self.messages.append(("policy", m))
        for e in self.events.step(self):
            self.messages.append(("event", e))
        self.research.step(self)
        self.requests.step(self)
        if self.netzero:
            for m in self.netzero.step(self):
                self.messages.append(("netzero", m))
        # bong bóng thu hoạch (time-management)
        self._bubbles()
        self.recompute()
        # lịch sử cho dashboard
        h = self.history
        for k, v in (("money", self.money), ("eco", self.eco), ("co2", self.co2), ("aqi", self.aqi),
                     ("pop", self.pop), ("supply", self.supply), ("demand", self.demand),
                     ("waste", self.waste), ("income", self.net_income), ("mat", self.mat),
                     ("water_s", self.water_supply), ("water_d", self.water_demand),
                     ("traffic", self.congestion * 100), ("unemp", self.society.unemployment * 100),
                     ("happy", self.happy * 100)):
            h[k].append(round(v, 1))
        s = self.stats
        s["max_eco"] = max(s["max_eco"], self.eco)
        s["min_eco"] = min(s["min_eco"], self.eco)
        s["max_money"] = max(s["max_money"], self.money)
        s["max_pop"] = max(s["max_pop"], self.pop)
        self.check_end()

    def _bubbles(self):
        r = self.fx_rng
        for b in self.grid.values():
            if b.bubble:
                b.bubble_ttl -= 1
                if b.bubble_ttl <= 0:
                    b.bubble = None
                continue
            cat = self.B[b.kind]["cat"]
            if r.random() >= self.E["bubble_chance"] or b.abandoned:
                continue
            bonus = 1 + self.perk("bubble_value")
            if b.income > 0:
                b.bubble = ("money", int(b.income * self.E["bubble_value_turns"] * bonus))
            elif cat == "eco":
                b.bubble = ("leaf", int(round((2 + b.level) * bonus)))
            else:
                continue
            b.bubble_ttl = self.E["bubble_ttl"]

    # ------------------------------------------------------------------ mục tiêu (Task 4)
    def stat(self, key):
        if key == "pop":
            return self.pop
        if key == "money":
            return self.money
        if key == "eco":
            return self.eco
        if key == "aqi":
            return self.aqi
        if key == "supply_ok":
            return 1 if self.supply >= self.demand and self.demand > 0 else 0
        if key == "water_ok":
            return 1 if self.water_supply >= self.water_demand else 0
        if key == "traffic":
            return round(self.congestion * 100)
        if key == "renew_share":
            return 0 if self.supply <= 0 else 100.0 * self.renew_supply / self.supply
        if key == "co2_cut":
            return self.stats["co2_cut"]
        if key == "leaf":
            return self.leaf
        if key == "income":
            return self.net_income
        if key == "mat":
            return self.mat
        # --- chỉ số cho nhiệm vụ đặc trưng từng màn
        if key == "waste":
            return self.waste
        if key == "happy":
            return round(self.happy * 100)
        if key == "bubbles":
            return self.stats["bubbles"]
        if key == "eco_upgrades":
            return self.stats.get("eco_upgrades", 0)
        if key == "reforest":
            return len(self.policies.programs)
        if key == "ebus":
            return 1 if self.policies.is_on("ebus") else 0
        if key == "unemployment":
            return round(self.society.unemployment * 100)
        if key.startswith("cov_"):
            return round(self.society.coverage.get(key[4:], 1.0) * 100)
        if key == "net_co2":
            return round(self.emissions - self.absorb, 1)
        if key.startswith("pol_"):
            return 1 if self.policies.is_on(key[4:]) else 0
        if key == "water_pol":
            return self.society.water_pollution
        if key == "abandoned":
            return sum(1 for b in self.grid.values() if b.abandoned)
        if key in ("n_apart", "n_tower"):   # nhà đã nâng lên Chung cư / Chung cư cao tầng
            need = 1 if key == "n_apart" else 2
            return sum(1 for b in self.grid.values() if b.kind == "house" and b.level >= need)
        if key.startswith("n_"):
            k = key[2:]
            if k in self.B:
                return self.count(k)
            return self.count_cat(k)
        return 0

    def goal_status(self):
        res = []
        for key, op, val, label in self.level["goals"]:
            v = self.stat(key)
            ok = v >= val if op == ">=" else v <= val
            res.append((label, ok, v, val, op))
        return res

    def goals_done(self):
        g = self.goal_status()
        return sum(1 for x in g if x[1]), len(g)

    def check_end(self):
        if self.free:
            return
        done, total = self.goals_done()
        if done == total and self.turn > 0:
            self.finished = "win"
            return
        if self.money <= self.E["bankrupt_at"]:
            self.finished, self.lose_reason = "lose", "Thành phố phá sản!"
        elif self.turn >= self.level["turns"]:
            self.finished, self.lose_reason = "lose", "Hết thời gian!"

    def stars(self):
        if self.finished != "win":
            return 0
        s = 1
        if self.turn <= self.level["star_turns"]:
            s += 1
        if self.eco >= self.level["eco_star"]:
            s += 1
        return s

    def star_preview(self):
        """Số sao dự kiến nếu hoàn thành mục tiêu với tình hình hiện tại (hiện trên HUD)."""
        return 1 + (self.turn <= self.level["star_turns"]) + (self.eco >= self.level["eco_star"])

    def summary_line(self):
        return ("Lượt %d | $%d (%+d) | VL %d (+%d) | Lá %d | Dân %d | AQI %d | Điện %d/%d | Rác %d"
                % (self.turn, self.money, self.net_income, self.mat, self.mat_income, self.eco, self.pop, self.aqi,
                   self.supply, self.demand, self.waste))

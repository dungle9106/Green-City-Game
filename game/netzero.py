"""Hành trình Net Zero 2050: chơi tiếp thành phố sau khi thắng, không giới hạn lượt, với các cột mốc dài hạn.

Mỗi YEAR_TURNS lượt là một năm, bắt đầu từ START_YEAR. Mỗi cột mốc có hạn chót (năm) và điều kiện;
đạt trước hoặc đúng hạn thì được ghi nhận, quá hạn mà chưa đạt thì tính là trễ hẹn (vẫn chơi tiếp được).
Hết năm 2050 thì hành trình kết thúc, thành phố vẫn mở để xây tiếp như chế độ Tự do.
"""
START_YEAR = 2026
END_YEAR = 2050
YEAR_TURNS = 4      # 4 lượt = 1 năm → 24 năm ≈ 96 lượt (khoảng 11 phút ở tốc độ x1)

# (id, năm hạn chót, mô tả, danh sách (chỉ số, phép so, ngưỡng))
MILESTONES = [
    ("m2030", 2030, "Điện tái tạo ≥ 50% và AQI ≤ 80", [("renew_share", ">=", 50), ("aqi", "<=", 80)]),
    ("m2035", 2035, "Điện tái tạo ≥ 70% và rác tồn đọng ≤ 30", [("renew_share", ">=", 70), ("waste", "<=", 30)]),
    ("m2040", 2040, "Điện tái tạo ≥ 85%, AQI ≤ 60, y tế phủ ≥ 80% nhà ở",
     [("renew_share", ">=", 85), ("aqi", "<=", 60), ("cov_health", ">=", 80)]),
    ("m2045", 2045, "Không còn nhiệt điện than, thất nghiệp ≤ 10%", [("n_coal", "<=", 0), ("unemployment", "<=", 10)]),
    ("m2050", 2050, "NET ZERO: điện tái tạo 100%, CO₂ thải ≤ hấp thụ, đủ điện",
     [("renew_share", ">=", 99.5), ("net_co2", "<=", 0), ("supply_ok", ">=", 1)]),
]


def _ok(city, conds):
    for key, op, val in conds:
        v = city.stat(key)
        if not (v >= val if op == ">=" else v <= val):
            return False
    return True


class NetZero:
    def __init__(self, start_turn=0, state=None):
        self.start_turn = start_turn
        self.done = {}        # id cột mốc → năm đạt được
        self.missed = []      # id cột mốc quá hạn chưa đạt
        self.finished = False
        if state:
            self.start_turn = state["start"]
            self.done = dict(state["done"])
            self.missed = list(state["missed"])
            self.finished = state["finished"]

    def to_dict(self):
        return {"start": self.start_turn, "done": self.done, "missed": self.missed, "finished": self.finished}

    def year(self, city):
        return START_YEAR + (city.turn - self.start_turn) // YEAR_TURNS

    def status(self, city):
        """[(id, năm, mô tả, trạng thái: 'done' | 'missed' | 'ok_now' | 'todo')]."""
        out = []
        for mid, year, label, conds in MILESTONES:
            if mid in self.done:
                st = "done"
            elif mid in self.missed:
                st = "missed"
            else:
                st = "ok_now" if _ok(city, conds) else "todo"
            out.append((mid, year, label, st))
        return out

    def score(self):
        return len(self.done)

    def step(self, city):
        """Gọi sau mỗi lượt. Trả về danh sách thông báo."""
        if self.finished:
            return []
        msgs = []
        y = self.year(city)
        for mid, year, label, conds in MILESTONES:
            if mid in self.done or mid in self.missed:
                continue
            if _ok(city, conds):
                self.done[mid] = y
                msgs.append("Cột mốc %d đạt được (năm %d): %s" % (year, y, label))
            elif y > year:
                self.missed.append(mid)
                msgs.append("Trễ hẹn cột mốc %d: %s" % (year, label))
        if y > END_YEAR:
            self.finished = True
            msgs.append("Năm %d: hành trình kết thúc – đạt %d/%d cột mốc%s" % (
                END_YEAR, len(self.done), len(MILESTONES),
                ". Thành phố đã đạt NET ZERO!" if "m2050" in self.done else "."))
        return msgs


def go_endless(city):
    """Biến thành phố vừa thắng thành ván không giới hạn với hành trình Net Zero 2050."""
    L = dict(city.level)
    L.update(mode="endless", from_mode=city.level.get("mode") or "campaign", from_id=city.level.get("id", 0),
             name="Net Zero 2050", turns=10 ** 6, goals=[], hint="", stars_req=0, id=0)
    city.level = L
    city.free = True
    city.finished = None
    city.lose_reason = ""
    city.netzero = NetZero(city.turn)
    city.decide("Bắt đầu hành trình Net Zero", "policy")
    city._log("endless")
    return city

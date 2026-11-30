"""Task 3 – Chính sách có hiệu ứng trễ (delay) theo lượt.

Mỗi chính sách đi qua trạng thái: off -> pending (đếm ngược) -> active.
Trồng rừng là chính sách "cộng dồn": mỗi lần kích hoạt tạo một chương trình,
hiệu quả tăng dần trong `delay` lượt (cây cần thời gian lớn).
"""

DESCRIPTIONS = {
    "carbon_tax": "Sau 3 lượt: CO₂ công nghiệp/than giảm 40%, lợi nhuận nhà máy giảm 20%, thu thuế theo lượng xả.",
    "ebus": "Sau 2 lượt: CO₂ giao thông dân cư/thương mại giảm 35%, dân vui hơn. Tốn phí vận hành mỗi lượt.",
    "reforest": "Mỗi chương trình: điểm lá và hấp thụ CO₂ tăng dần trong 4 lượt rồi giữ mãi.",
    "pause_factory": "Có hiệu lực ngay: nhà máy hóa chất ngừng xả thải nhưng cũng ngừng tạo tiền.",
    "plastic_ban": "Sau 2 lượt: rác thải sinh ra giảm 25%, nhưng doanh thu thương mại giảm 5%.",
    "peak_saving": "Sau 1 lượt: nhu cầu điện giảm 12%, dân hơi phiền lòng (độ hài lòng -3%). Không tốn tiền.",
    "rooftop_solar": "Sau 3 lượt: mỗi nhà ở có điện mặt trời áp mái (+1,8 điện sạch/nhà). Càng nhiều nhà càng lợi.",
    "bike_lane": "Sau 2 lượt: lượng xe trên đường giảm 12%, dân vui hơn một chút (+2%).",
}

# Thứ tự hiển thị trong bảng chính sách
ORDER = ["carbon_tax", "ebus", "reforest", "pause_factory", "plastic_ban", "peak_saving", "rooftop_solar", "bike_lane"]


class PolicyManager:
    def __init__(self, cfg):
        self.cfg = cfg
        self.state = {k: {"state": "off", "left": 0} for k in cfg if k != "reforest"}
        self.programs = []  # tuổi các chương trình trồng rừng

    # ---- điều khiển ----
    def is_active(self, pid):
        return pid in self.state and self.state[pid]["state"] == "active"

    def status(self, pid):
        if pid == "reforest":
            return "x%d" % len(self.programs) if self.programs else "off"
        s = self.state[pid]
        if s["state"] == "pending":
            return "chờ %d lượt" % s["left"]
        return "hiệu lực" if s["state"] == "active" else "off"

    def toggle(self, pid):
        """Bật/tắt. Trả về chi phí kích hoạt (city tự trừ tiền)."""
        c = self.cfg[pid]
        if pid == "reforest":
            self.programs.append(0)
            return c["cost"]
        s = self.state[pid]
        if s["state"] == "off":
            if c["delay"] <= 0:
                s.update(state="active", left=0)
            else:
                s.update(state="pending", left=c["delay"])
            return c["cost"]
        s.update(state="off", left=0)
        return 0

    def is_on(self, pid):
        if pid == "reforest":
            return bool(self.programs)
        return self.state[pid]["state"] != "off"

    def step(self):
        msgs = []
        for pid, s in self.state.items():
            if s["state"] == "pending":
                s["left"] -= 1
                if s["left"] <= 0:
                    s["state"] = "active"
                    msgs.append("Chính sách '%s' đã có hiệu lực" % self.cfg[pid]["name"])
        self.programs = [a + 1 for a in self.programs]
        return msgs

    # ---- hệ số tác động ----
    def upkeep(self):
        return sum(self.cfg[p]["upkeep"] for p, s in self.state.items() if s["state"] != "off")

    def ind_co2_mult(self):
        if self.is_active("pause_factory"):
            return 0.0
        return self.cfg["carbon_tax"]["ind_co2"] if self.is_active("carbon_tax") else 1.0

    def fossil_co2_mult(self):
        return self.cfg["carbon_tax"]["ind_co2"] if self.is_active("carbon_tax") else 1.0

    def ind_income_mult(self):
        if self.is_active("pause_factory"):
            return 0.0
        return self.cfg["carbon_tax"]["ind_income"] if self.is_active("carbon_tax") else 1.0

    def city_co2_mult(self):
        return self.cfg["ebus"]["city_co2"] if self.is_active("ebus") else 1.0

    def happy_bonus(self):
        h = self.cfg["ebus"]["happy"] if self.is_active("ebus") else 0.0
        if self.is_active("peak_saving"):
            h += self.cfg["peak_saving"]["happy"]
        if self.is_active("bike_lane"):
            h += self.cfg["bike_lane"]["happy"]
        return h

    def trips_mult(self):
        return self.cfg["bike_lane"]["trips"] if self.is_active("bike_lane") else 1.0

    def waste_mult(self):
        return self.cfg["plastic_ban"]["waste"] if self.is_active("plastic_ban") else 1.0

    def com_income_mult(self):
        return self.cfg["plastic_ban"]["com_income"] if self.is_active("plastic_ban") else 1.0

    def demand_mult(self):
        return self.cfg["peak_saving"]["demand"] if self.is_active("peak_saving") else 1.0

    def rooftop_per_home(self):
        return self.cfg["rooftop_solar"]["per_home"] if self.is_active("rooftop_solar") else 0.0

    def reforest_effect(self):
        c = self.cfg["reforest"]
        eco = absorb = 0.0
        for age in self.programs:
            k = min(1.0, age / float(c["delay"]))
            eco += c["eco"] * k
            absorb += c["absorb"] * k
        return eco, absorb

    def to_dict(self):
        return {"state": self.state, "programs": self.programs}

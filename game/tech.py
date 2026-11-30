"""Cây công nghệ: dùng lá xanh để nghiên cứu, mỗi lúc một đề tài, xong sau vài lượt.

Có 3 nhánh, mỗi nhánh 3 bậc (bậc sau cần bậc trước). Chi phí và hiệu lực ở mục "tech" của
data/balance.json; tên và mô tả nằm ở đây. Công nghệ chỉ có hiệu lực trong màn đang chơi.
"""

BRANCHES = [
    ("Năng lượng", ["battery2", "smart_home", "filter"]),
    ("Đô thị", ["recycled", "ev", "ai_waste"]),
    ("Thiên nhiên", ["native_tree", "dike", "green_roof"]),
]

INFO = {
    "battery2": ("Pin thế hệ mới", "Điện gió và mặt trời +{p}%"),
    "smart_home": ("Nhà thông minh", "Nhu cầu điện toàn thành phố −{p}%"),
    "filter": ("Lọc khí công nghiệp", "CO₂ nhà máy hóa chất và nhiệt điện −{p}%"),
    "recycled": ("Vật liệu tái chế", "Xây và nâng cấp tốn ít vật liệu hơn {p}%"),
    "ev": ("Xe điện phổ thông", "Khói xe của nhà ở và thương mại −{p}%"),
    "ai_waste": ("Phân loại rác AI", "Rác thải sinh ra −{p}%"),
    "native_tree": ("Cây bản địa chịu hạn", "Cây hút CO₂ +{p}%, hạn hán chỉ còn một nửa tác hại"),
    "dike": ("Đê sinh thái", "Đắp đê chống lũ rẻ hơn {p}%, lũ làm hỏng ít hơn 1 công trình"),
    "green_roof": ("Mái nhà xanh", "Mỗi nhà ở +{v} điểm lá"),
}


def describe(bal, tid):
    v = bal["tech"][tid]["value"]
    return INFO[tid][1].format(p=int(round(v * 100)), v=v)


class Research:
    def __init__(self, bal):
        self.cfg = bal.get("tech", {})
        self.done = set()
        self.current = None     # [id, số lượt còn lại]

    def has(self, tid):
        return tid in self.done

    def value(self, tid):
        return self.cfg[tid]["value"] if tid in self.done else 0.0

    def state(self, tid):
        """done | running | ready | locked"""
        if tid in self.done:
            return "done"
        if self.current and self.current[0] == tid:
            return "running"
        req = self.cfg[tid].get("req")
        return "locked" if req and req not in self.done else "ready"

    def cost(self, city, tid):
        """Số lá xanh cần để nghiên cứu (đã trừ nâng cấp Viện nghiên cứu)."""
        return int(round(self.cfg[tid]["leaf"] * (1 - city.perk("research_discount"))))

    def start(self, city, tid):
        if not city.unlocked("tech"):
            return False, "Nghiên cứu mở từ màn %d" % self.cfg.get("min_level", 1)
        if self.current:
            return False, "Đang nghiên cứu đề tài khác"
        st = self.state(tid)
        if st != "ready":
            return False, "Cần hoàn thành nghiên cứu trước đó" if st == "locked" else "Đã có công nghệ này"
        c = self.cfg[tid]
        leaf = self.cost(city, tid)
        if city.leaf < leaf:
            return False, "Không đủ lá xanh (cần %d)" % leaf
        city.leaf -= leaf
        self.current = [tid, c["turns"]]
        city.decide("Nghiên cứu " + INFO[tid][0], "eco")
        return True, ""

    def step(self, city):
        if not self.current:
            return
        self.current[1] -= 1
        if self.current[1] <= 0:
            tid = self.current[0]
            self.done.add(tid)
            self.current = None
            city.stats["tech"] = city.stats.get("tech", 0) + 1
            city.messages.append(("tech", "Nghiên cứu xong: %s – %s" % (INFO[tid][0], describe(city.bal, tid))))

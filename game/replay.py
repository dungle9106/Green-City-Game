"""Phát lại ván (replay): ghi lại mọi hành động của người chơi rồi chạy lại trên một City mới.

Game chạy theo seed (sự kiện, bong bóng, yêu cầu của dân, cháy nổ đều dùng bộ sinh ngẫu nhiên có seed), nên
cùng màn + cùng nâng cấp sao + cùng hành động ở cùng lượt ⇒ ván đấu y hệt. Nhật ký nằm ở City.actions,
mỗi mục là [lượt, mã, tham số…] (xem City._log). Mã phát lại "GCR1:…" chứa tham chiếu màn (game/share.py),
nâng cấp sao, nhật ký và kết quả cuối để kiểm tra.
"""
import datetime

from . import share

PREFIX = "GCR1:"
KEEP = 8               # số ván phát lại giữ trong hồ sơ
MAX_ACTIONS = 20000

OPS = ("place", "up", "eco", "del", "buy", "undo", "pol", "col", "tax", "exp", "mat", "res", "ev", "endless")


def build(city, player, seconds):
    """Dữ liệu phát lại của một ván (None nếu màn này không phát lại được, vd. trình tạo màn)."""
    ref = share.level_ref(city.start_level)
    if not ref:
        return None
    return {"v": 1, "ref": ref, "seed": city.seed, "perks": dict(city.perk_levels), "actions": list(city.actions)[:MAX_ACTIONS],
            "turns": city.turn, "result": city.finished or "", "stars": city.stars(), "player": str(player)[:24],
            "seconds": round(seconds, 1), "final": city.summary_line(), "name": share.describe_ref(ref),
            "date": datetime.date.today().isoformat()}


def to_code(data):
    return share.encode(PREFIX, data)


def from_code(code):
    d = share.decode(PREFIX, code)
    return clean(d)


def clean(d):
    """Kiểm tra dữ liệu phát lại (từ mã người khác gửi). Trả về dict sạch hoặc None."""
    if not isinstance(d, dict) or d.get("v") != 1 or not isinstance(d.get("actions"), list):
        return None
    try:
        acts = []
        for a in d["actions"][:MAX_ACTIONS]:
            if not isinstance(a, list) or len(a) < 2 or a[1] not in OPS:
                return None
            acts.append([int(a[0])] + list(a[1:8]))
        perks = {str(k)[:30]: max(0, min(3, int(v))) for k, v in (d.get("perks") or {}).items()}
        seed = d.get("seed")
        return {"v": 1, "ref": d["ref"], "seed": None if seed is None else int(seed) % 10 ** 9, "perks": perks,
                "actions": acts, "turns": max(0, int(d.get("turns", 0))),
                "result": str(d.get("result", ""))[:8], "stars": max(0, min(3, int(d.get("stars", 0)))),
                "player": str(d.get("player", "?"))[:24], "seconds": float(d.get("seconds", 0)),
                "final": str(d.get("final", ""))[:200], "name": share.describe_ref(d["ref"]),
                "date": str(d.get("date", ""))[:10]}
    except (TypeError, ValueError, KeyError):
        return None


def make_city(bal, data):
    from .city import City
    L = share.level_from_ref(data["ref"], bal)
    if L is None:
        return None
    return City(bal, L, seed=data.get("seed"), perks=data.get("perks"))


def apply(city, a):
    """Thực hiện lại một hành động. Trả về nhãn ngắn để hiện lên màn hình (hoặc None nếu bỏ qua)."""
    op, args = a[1], a[2:]
    B = city.B
    try:
        if op == "place":
            kind, x, y = args[0], int(args[1]), int(args[2])
            if kind in B and city.place(kind, x, y)[0]:
                return "Xây " + B[kind]["name"], (x, y)
        elif op in ("up", "eco", "del", "col"):
            b = city.grid.get((int(args[0]), int(args[1])))
            if b is None:
                return None
            if op == "up" and city.upgrade(b)[0]:
                return "Nâng cấp " + B[b.kind]["name"], (b.x, b.y)
            if op == "eco" and city.eco_upgrade(b)[0]:
                return "Hạng xanh: " + B[b.kind]["name"], (b.x, b.y)
            if op == "del":
                city.demolish(b)
                return "Phá " + B[b.kind]["name"], (b.x, b.y)
            if op == "col" and b.bubble:
                city.collect(b, float(args[2]))
                return None
        elif op == "buy":
            if city.buy_parcel((int(args[0]), int(args[1])))[0]:
                return "Mua lô đất", None
        elif op == "undo":
            if city.undo()[0]:
                return "Hoàn tác", None
        elif op == "pol":
            if args[0] in city.bal["policies"] and city.toggle_policy(args[0])[0]:
                return ("Bật " if city.policies.is_on(args[0]) else "Tắt ") + city.bal["policies"][args[0]]["name"], None
        elif op == "tax":
            if city.set_tax(args[0], int(args[1])):
                return "Thuế %s %d%%" % ({"res": "nhà ở", "com": "thương mại", "ind": "công nghiệp"}.get(args[0], "?"),
                                         int(args[1])), None
        elif op == "exp":
            if city.toggle_export(args[0])[0]:
                return "Bán điện/nước: đổi", None
        elif op == "mat":
            if city.trade_mat(bool(args[0]))[0]:
                return ("Bán" if args[0] else "Mua") + " vật liệu", None
        elif op == "res":
            if city.start_research(args[0])[0]:
                return "Nghiên cứu: " + args[0], None
        elif op == "ev":
            city.resolve_event(bool(args[0]))
            return "Quyết định sự kiện", None
        elif op == "endless":
            from .netzero import go_endless
            go_endless(city)
            return "Bắt đầu Net Zero 2050", None
    except (TypeError, ValueError, IndexError, KeyError):
        return None
    return None


class Player:
    """Chạy lại nhật ký từng lượt: apply_turn() rồi step()."""

    def __init__(self, city, data):
        self.city, self.data = city, data
        self.i = 0
        city.actions = []          # nhật ký mới sẽ được ghi lại đúng như cũ khi phát lại

    def apply_turn(self):
        out = []
        acts = self.data["actions"]
        while self.i < len(acts) and acts[self.i][0] <= self.city.turn:
            label = apply(self.city, acts[self.i])
            if label:
                out.append(label)
            self.i += 1
        return out

    def finished(self):
        c = self.city
        no_more = self.i >= len(self.data["actions"])
        return (c.finished and no_more) or (no_more and c.turn >= self.data["turns"])

    def step(self):
        """Một lượt phát lại. Trả về danh sách nhãn hành động vừa làm."""
        labels = self.apply_turn()
        if self.finished():
            return labels
        if not self.city.finished:
            self.city.step()
        return labels

    def matches(self):
        return self.city.summary_line() == self.data["final"]


def simulate(bal, data, max_turns=10000):
    """Chạy hết ván (không đồ họa). Trả về (City, khớp với kết quả gốc?)."""
    c = make_city(bal, data)
    if c is None:
        return None, False
    p = Player(c, data)
    for _ in range(max_turns):
        if p.finished():
            break
        p.step()
        c.messages.clear()
    p.apply_turn()
    return c, p.matches()


def store(profile, data):
    """Lưu ván vừa chơi vào hồ sơ (giữ KEEP ván gần nhất)."""
    lst = profile.setdefault("replays", [])
    lst.append(data)
    del lst[:-KEEP]

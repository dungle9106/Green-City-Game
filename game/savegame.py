"""Lưu / tiếp tục ván đang chơi dở (một ô lưu, nằm trong hồ sơ người chơi: profile["resume"]).

Ghi lại toàn bộ trạng thái của City kể cả trạng thái các bộ sinh ngẫu nhiên, nên ván tiếp tục
diễn ra y hệt như khi chưa thoát. Màn chiến dịch chỉ lưu số màn; Tự do, Thử thách ngày và màn trùm
lưu cả định nghĩa màn. Lịch sử hoàn tác và trí nhớ của cố vấn không được lưu.
"""
from .city import City, Building

VERSION = 1


def _rng_get(r):
    v = r.getstate()
    return [v[0], list(v[1]), v[2]]


def _rng_set(r, s):
    r.setstate((s[0], tuple(s[1]), s[2]))


def dump(city, elapsed=0.0):
    ev, pol = city.events, city.policies
    L = city.level
    return {
        "v": VERSION,
        "level_id": L["id"] if not L.get("mode") else 0,
        "level": None if not L.get("mode") else L,
        "label": describe_level(L),
        "elapsed": round(elapsed, 1),
        "money": city.money, "leaf": city.leaf, "mat": city.mat, "pop": city.pop,
        "co2": city.co2, "waste": city.waste, "turn": city.turn,
        "owned": sorted(list(t) for t in city.owned), "parcels": city.parcels_bought,
        "buildings": [[b.kind, b.x, b.y, b.level, b.eco_lv, round(b.cond, 3), b.built_turn,
                       list(b.bubble) if b.bubble else None, b.bubble_ttl] for b in city.grid.values()],
        "stats": city.stats, "history": city.history, "decisions": [list(d) for d in city.decisions],
        "blueprints": sorted(city.blueprints),
        "policies": {"state": pol.state, "programs": pol.programs},
        "events": {"active": ev.active, "pending": ev.pending_decision, "history": [list(h) for h in ev.history],
                   "rng": _rng_get(ev.rng), "rng2": _rng_get(ev.rng2)},
        "research": {"done": sorted(city.research.done), "current": city.research.current},
        "requests": {"active": [[r["b"].x, r["b"].y, r["type"], r["left"]] for r in city.requests.active],
                     "cool": city.requests.cool, "rng": _rng_get(city.requests.rng)},
        "fx_rng": _rng_get(city.fx_rng),
        "society": city.society.to_dict(),
        "netzero": city.netzero.to_dict() if city.netzero else None,
        "actions": city.actions,
        "start_level": city.start_level if city.start_level is not city.level else None,
    }


def describe_level(L):
    mode = L.get("mode")
    if mode == "sandbox":
        return "Chế độ Tự do"
    if mode in ("daily", "boss", "scenario", "run", "custom", "endless"):
        return L.get("name", "")
    return "Màn %d" % L["id"]


def load(bal, data, levels, perks=None):
    """Dựng lại City từ dữ liệu đã lưu. Trả về None nếu dữ liệu hỏng hoặc khác phiên bản."""
    if not isinstance(data, dict) or data.get("v") != VERSION:
        return None
    try:
        level = levels[data["level_id"] - 1] if data["level_id"] else data["level"]
        c = City(bal, level, perks=perks)
        c.grid.clear()
        c.occ.clear()
        for kind, x, y, lv, eco_lv, cond, built, bubble, ttl in data["buildings"]:
            if kind not in c.B:
                continue
            b = Building(kind, x, y, lv, built)
            b.eco_lv, b.cond, b.bubble_ttl = eco_lv, cond, ttl
            b.bubble = tuple(bubble) if bubble else None
            c._put(b)
        for k in ("money", "leaf", "mat", "pop", "co2", "waste", "turn"):
            setattr(c, k, data[k])
        c.owned = {tuple(t) for t in data["owned"]}
        c.parcels_bought = data["parcels"]
        c.stats.update(data["stats"])
        for k, v in data["history"].items():
            c.history[k] = list(v)
        c.decisions = [tuple(d) for d in data["decisions"]]
        c.blueprints = set(data["blueprints"])
        c.policies.state.update(data["policies"]["state"])
        c.policies.programs = list(data["policies"]["programs"])
        e = data["events"]
        c.events.active = dict(e["active"])
        c.events.pending_decision = e["pending"]
        c.events.history = [tuple(h) for h in e["history"]]
        _rng_set(c.events.rng, e["rng"])
        _rng_set(c.events.rng2, e["rng2"])
        c.research.done = set(data["research"]["done"])
        c.research.current = data["research"]["current"]
        rq = data["requests"]
        c.requests.active = [{"b": c.grid[(x, y)], "type": t, "left": left}
                             for x, y, t, left in rq["active"] if (x, y) in c.grid]
        c.requests.cool = rq["cool"]
        _rng_set(c.requests.rng, rq["rng"])
        _rng_set(c.fx_rng, data["fx_rng"])
        c.society.load(data.get("society"))      # ô lưu cũ chưa có mục này: giữ thuế mặc định
        c.actions = [list(a) for a in data.get("actions", [])]
        if data.get("start_level"):
            c.start_level = data["start_level"]
        if data.get("netzero"):
            from .netzero import NetZero
            c.netzero = NetZero(state=data["netzero"])
        c.recompute()
        return c
    except (KeyError, TypeError, ValueError, IndexError):
        return None

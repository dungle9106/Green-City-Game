"""Nâng cấp vĩnh viễn: dùng sao kiếm được ở các màn để mua, áp dụng cho mọi màn chơi.

Tham số nằm trong data/balance.json (mục "perks"). Mỗi nâng cấp có nhiều bậc:
`values[i]` là hiệu lực của bậc i+1, `costs[i]` là số sao để lên bậc đó.
Số liệu cân bằng chính (tools/simulate.py) đo khi chưa mua nâng cấp; `--perks` đo thêm trường hợp đã mua
(bot mua theo game.bots.perk_plan với số sao ước tính có được trước mỗi màn).
"""


def _cfg(bal):
    return bal.get("perks", {})


def tier(profile, pid):
    return int(profile.get("perks", {}).get(pid, 0))


def perk_values(bal, owned):
    """Từ {id: bậc} trả về {id: hiệu lực}, bỏ qua dữ liệu lưu không hợp lệ."""
    out = {}
    cfg = _cfg(bal)
    for pid, t in (owned or {}).items():
        if pid in cfg and isinstance(t, int) and t > 0:
            values = cfg[pid]["values"]
            out[pid] = values[min(t, len(values)) - 1]
    return out


def stars_spent(bal, profile):
    cfg = _cfg(bal)
    return sum(sum(cfg[p]["costs"][:t]) for p, t in profile.get("perks", {}).items() if p in cfg)


def stars_free(bal, profile):
    total = sum(v.get("stars", 0) for v in profile.get("levels", {}).values()) + profile.get("bonus_stars", 0)
    return total - stars_spent(bal, profile)


def next_cost(bal, profile, pid):
    """Số sao cho bậc kế tiếp, None nếu đã tối đa."""
    costs = _cfg(bal)[pid]["costs"]
    t = tier(profile, pid)
    return costs[t] if t < len(costs) else None


def buy(bal, profile, pid):
    cost = next_cost(bal, profile, pid)
    if cost is None or stars_free(bal, profile) < cost:
        return False
    profile.setdefault("perks", {})[pid] = tier(profile, pid) + 1
    return True


def reset(profile):
    """Hoàn lại toàn bộ sao để phân bổ lại."""
    profile["perks"] = {}


def describe(bal, pid, t):
    """Mô tả hiệu lực ở bậc t (1 = bậc đầu)."""
    c = _cfg(bal)[pid]
    v = c["values"][t - 1]
    x = round(v * 100, 1) if c.get("percent") else v
    return c["desc"].format(("%g" % x).replace(".", ","))     # 2,5 / 0,5 (dấu phẩy thập phân)

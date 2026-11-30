"""Hành trình ngẫu nhiên (kiểu roguelite): 5 chặng liên tiếp, độ khó tăng dần, vùng đất ngẫu nhiên.

Trước mỗi chặng người chơi chọn 1 trong 3 lá bài. Lá bài có hiệu lực tới hết hành trình:
  - "boon": lợi thế thuần (vd. điện gió +20%),
  - "deal": thỏa thuận – một bất lợi đi kèm phần thưởng lớn hơn (vd. thiên tai gấp 2,5 nhưng thêm tiền).
Thua một chặng là hết hành trình. Trạng thái hành trình lưu trong hồ sơ (profile["run"]), là dữ liệu JSON thuần.
"""
import copy
import random

from .levels import LEVELS, LANDS, LEVEL_TUNING

STAGES = 5
# chặng k lấy ngẫu nhiên một màn chiến dịch trong khoảng này
STAGE_POOL = [(4, 12), (13, 20), (21, 28), (29, 38), (39, 48)]
RUN_BONUS = 3       # sao thưởng lần đầu đi hết hành trình

# id: (tên, loại, mô tả, hiệu ứng). Hiệu ứng: perks = cộng vào nâng cấp; level = sửa màn; land = nhân đặc tính vùng.
CARDS = {
    "wind": ("Mùa gió lộng", "boon", "Điện gió +20%", {"perks": {"wind_eff": 0.2}}),
    "sun": ("Nắng vàng", "boon", "Điện mặt trời +20%", {"perks": {"solar_eff": 0.2}}),
    "fund": ("Quỹ đầu tư xanh", "boon", "Tiền đầu mỗi chặng +25%", {"level": {"money_mult": 0.25}}),
    "rent": ("Phố phường đáng sống", "boon", "Tiền thuê nhà +10%", {"perks": {"rent_bonus": 0.1}}),
    "filter": ("Bộ lọc khí thải", "boon", "CO₂ nhà máy −20%", {"perks": {"ind_filter": 0.2}}),
    "stock": ("Kho vật liệu", "boon", "Vật liệu đầu mỗi chặng +120", {"level": {"mat_add": 120}}),
    "time": ("Thời gian vàng", "boon", "Mỗi chặng thêm 10% số lượt", {"level": {"turns_mult": 0.1}}),
    "seed": ("Hạt giống quý", "boon", "Cây xanh hút CO₂ +25%", {"perks": {"absorb_eff": 0.25}}),
    "saver": ("Nhà tiết kiệm điện", "boon", "Nhu cầu điện −8%", {"perks": {"demand_cut": 0.08}}),
    "land": ("Quy hoạch thông minh", "boon", "Mua đất rẻ hơn 25%", {"perks": {"land_discount": 0.25}}),
    "hands": ("Tay nhanh mắt tinh", "boon", "Bong bóng thưởng +40%", {"perks": {"bubble_value": 0.4}}),
    "sort": ("Phân loại tại nguồn", "boon", "Xử lý thêm 5 rác mỗi lượt", {"perks": {"waste_proc": 5}}),
    "modular": ("Kiến trúc mô-đun", "boon", "Nâng cấp rẻ hơn 15%", {"perks": {"upgrade_discount": 0.15}}),
    "leaf": ("Vườn ươm", "boon", "Lá xanh đầu chặng +30", {"perks": {"start_leaf": 30}}),
    # thỏa thuận: bất lợi + phần thưởng
    "storms": ("Mùa bão lũ", "deal", "Thiên tai gấp 2,5 lần, nhưng tiền đầu chặng +$3000",
               {"level": {"disaster_add": 1.5, "money_add": 3000}}),
    "austerity": ("Thắt lưng buộc bụng", "deal", "Tiền đầu chặng −30%, nhưng tiền thuê nhà +15%",
                  {"level": {"money_mult": -0.3}, "perks": {"rent_bonus": 0.15}}),
    "dry": ("Hạn hán kéo dài", "deal", "Nước tự nhiên −30%, nhưng điện mặt trời +30%",
            {"land": {"water": 0.7}, "perks": {"solar_eff": 0.3}}),
    "rush": ("Chạy nước rút", "deal", "Ít hơn 15% số lượt, nhưng tiền +20% và bong bóng +50%",
             {"level": {"turns_mult": -0.15, "money_mult": 0.2}, "perks": {"bubble_value": 0.5}}),
    "smog": ("Khói bụi tồn đọng", "deal", "CO₂ đầu chặng +120, nhưng cây hút CO₂ +40%",
             {"level": {"co2_add": 120}, "perks": {"absorb_eff": 0.4}}),
    "crowd": ("Thành phố chật chội", "deal", "Không được mua đất, nhưng nâng cấp rẻ hơn 25%",
              {"level": {"no_expand": True}, "perks": {"upgrade_discount": 0.25}}),
}


def new_run(seed):
    return {"seed": int(seed), "stage": 0, "cards": [], "stars": 0, "over": False, "won": False, "history": []}


def choices(run):
    """3 lá bài để chọn trước chặng hiện tại (cố định theo seed và chặng): 2 lợi thế + 1 thỏa thuận."""
    r = random.Random(run["seed"] * 31 + run["stage"] * 7 + 1)
    have = set(run["cards"])
    boons = sorted(k for k, c in CARDS.items() if c[1] == "boon" and k not in have)
    deals = sorted(k for k, c in CARDS.items() if c[1] == "deal" and k not in have)
    out = r.sample(boons, min(2, len(boons))) + r.sample(deals, min(1, len(deals)))
    return out


def pick(run, card):
    run["cards"].append(card)


def effects(run):
    """Gộp hiệu ứng mọi lá bài đã chọn."""
    perks, lv, land = {}, {}, {}
    for cid in run["cards"]:
        fx = CARDS[cid][3]
        for k, v in fx.get("perks", {}).items():
            perks[k] = perks.get(k, 0) + v
        for k, v in fx.get("level", {}).items():
            lv[k] = (lv.get(k, False) or v) if isinstance(v, bool) else lv.get(k, 0) + v
        for k, v in fx.get("land", {}).items():
            land[k] = land.get(k, 1.0) * v
    return perks, lv, land


def stage_level(run):
    """Màn chơi của chặng hiện tại, đã áp hiệu ứng lá bài."""
    k = run["stage"]
    r = random.Random(run["seed"] * 17 + k * 101)
    lo, hi = STAGE_POOL[min(k, len(STAGE_POOL) - 1)]
    base = LEVELS[r.randint(lo, hi) - 1]
    L = copy.deepcopy(base)
    perks, lv, land = effects(run)
    L["land"] = r.choice(LANDS)
    L["money"] = int(L["money"] * max(0.3, 1 + lv.get("money_mult", 0)) + lv.get("money_add", 0))
    L["turns"] = max(10, int(round(L["turns"] * (1 + lv.get("turns_mult", 0)))))
    if lv.get("mat_add"):
        L["mat"] = L.get("mat", 0) or {1: 30, 2: 80, 3: 160}[L["phase"]]
        L["mat"] += lv["mat_add"]
    if lv.get("co2_add"):
        L["co2"] = L.get("co2", 0) + lv["co2_add"]
    L["disaster_mult"] = 1.0 + lv.get("disaster_add", 0)
    if lv.get("no_expand"):
        L["no_expand"] = True
    L.update(id=0, mode="run", stage=k, base_id=base["id"], seed=run["seed"] % 100000 + k * 977, stars_req=0,
             bonus_perks=perks, land_mods=land, name="Hành trình – chặng %d/%d" % (k + 1, STAGES),
             run_ref={"seed": run["seed"], "stage": k, "cards": list(run["cards"])})
    L["star_turns"] = int(L["turns"] * LEVEL_TUNING["star_turns_ratio"])
    L["hint"] = "Chặng %d/%d dựa trên màn %d. Lá bài đang có: %s" % (
        k + 1, STAGES, base["id"], ", ".join(CARDS[c][0] for c in run["cards"]) or "chưa có")
    return L


def finish_stage(run, won, stars, turn, seconds=0.0):
    """Cập nhật hành trình sau một chặng. Trả về True nếu hành trình vừa kết thúc (thắng hết hoặc thua)."""
    run["history"].append({"stage": run["stage"], "won": bool(won), "stars": stars, "turns": turn,
                           "seconds": round(seconds, 1)})
    if not won:
        run["over"] = True
        return True
    run["stars"] += stars
    run["stage"] += 1
    if run["stage"] >= STAGES:
        run["over"] = run["won"] = True
        return True
    return False

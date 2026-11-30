"""Màn chơi tự tạo (trình tạo màn): bản thiết kế (spec) ⇄ màn chơi, lưu file JSON, mã chia sẻ.

Bản thiết kế là dict JSON thuần:
  {"id", "name", "author", "land", "size", "money", "turns", "eco_star", "disasters",
   "preset": [[kind, x, y, bậc], ...],  # tọa độ trong vùng đất ban đầu (chưa cộng vành đất hoang)
   "goals": [[khóa, ngưỡng], ...]}
Mục tiêu chọn từ GOAL_TYPES (phép so, nhãn, bước chỉnh, giá trị mặc định, nhỏ nhất, lớn nhất).
Máy tính: lưu thêm file trong thư mục custom_levels/ cạnh game để chia sẻ; web: chỉ lưu trong hồ sơ.
"""
import base64
import json
import os
import re
import zlib

from .config import BASE_DIR, FOOTPRINTS
from .levels import unlocked_for, LEVEL_TUNING, LANDS

FOLDER = os.path.join(BASE_DIR, "custom_levels")
SIZES = (10, 12, 14)
CODE_PREFIX = "GC1:"

# khóa: (phép so, mẫu nhãn, bước, mặc định, nhỏ nhất, lớn nhất)
GOAL_TYPES = {
    "pop": (">=", "Dân số ≥ %d", 50, 500, 50, 3000),
    "money": (">=", "Ngân sách ≥ $%d", 1000, 10000, 1000, 80000),
    "income": (">=", "Thu nhập ≥ %d xu/lượt", 50, 500, 50, 3000),
    "eco": (">=", "Điểm lá ≥ %d", 10, 100, -100, 600),
    "aqi": ("<=", "AQI ≤ %d", 5, 80, 10, 200),
    "renew_share": (">=", "Điện tái tạo ≥ %d%%", 10, 60, 10, 100),
    "supply_ok": (">=", "Đủ điện cho thành phố", 0, 1, 1, 1),
    "water_ok": (">=", "Đủ nước cho thành phố", 0, 1, 1, 1),
    "waste": ("<=", "Rác tồn đọng ≤ %d", 5, 20, 0, 200),
    "traffic": ("<=", "Kẹt xe ≤ %d%% sức chứa", 5, 80, 30, 150),
    "unemployment": ("<=", "Thất nghiệp ≤ %d%%", 5, 15, 0, 60),
    "cov_health": (">=", "Y tế phủ ≥ %d%% nhà ở", 10, 80, 10, 100),
    "n_forest": (">=", "Có ≥ %d rừng bảo tồn", 1, 2, 1, 12),
    "abandoned": ("<=", "Không có công trình hỏng / bỏ hoang", 0, 0, 0, 0),
}
GOAL_ORDER = list(GOAL_TYPES)
MAX_GOALS = 6


def blank_spec(name="Màn của tôi", author="Thị trưởng"):
    return {"id": "", "name": name, "author": author, "land": "dong_bang", "size": 12, "money": 8000, "turns": 60,
            "eco_star": 100, "disasters": True, "preset": [], "goals": [["pop", 500], ["supply_ok", 1]]}


def goal_label(key, val):
    op, fmt, *_ = GOAL_TYPES[key]
    return fmt % val if "%" in fmt else fmt


def clean(spec):
    """Kiểm tra và chuẩn hóa bản thiết kế (dữ liệu từ file/mã chia sẻ không đáng tin). Trả về spec mới hoặc None."""
    try:
        size = int(spec.get("size", 12))
        if size not in SIZES:
            size = 12
        out = {"id": re.sub(r"[^a-z0-9_]", "", str(spec.get("id", "")).lower())[:40],
               "name": str(spec.get("name", "Màn tự tạo"))[:30] or "Màn tự tạo",
               "author": str(spec.get("author", ""))[:18],
               "land": spec.get("land") if spec.get("land") in LANDS else "dong_bang",
               "size": size,
               "money": max(1000, min(200000, int(spec.get("money", 8000)))),
               "turns": max(10, min(300, int(spec.get("turns", 60)))),
               "eco_star": max(-100, min(600, int(spec.get("eco_star", 100)))),
               "disasters": bool(spec.get("disasters", True)), "preset": [], "goals": []}
        for item in spec.get("preset", [])[:150]:
            kind, x, y, lv = str(item[0]), int(item[1]), int(item[2]), int(item[3])
            if 0 <= x < size and 0 <= y < size and 0 <= lv <= 2:
                out["preset"].append([kind, x, y, lv])
        for key, val in spec.get("goals", [])[:MAX_GOALS]:
            if key in GOAL_TYPES and key not in [g[0] for g in out["goals"]]:
                lo, hi = GOAL_TYPES[key][4], GOAL_TYPES[key][5]
                out["goals"].append([key, max(lo, min(hi, int(val)))])
        if not out["goals"]:
            out["goals"] = [["pop", 300]]
        return out
    except (TypeError, ValueError, IndexError, AttributeError):
        return None


def make_level(spec, bal=None):
    """Màn chơi từ bản thiết kế (bỏ công trình không có trong bộ tham số hoặc đặt chồng/vướng đường)."""
    phase = {10: 1, 12: 2, 14: 3}[spec["size"]]
    preset = []
    used = set()
    for kind, x, y, lv in spec["preset"]:
        if bal is not None and kind not in bal["buildings"]:
            continue
        w, h = FOOTPRINTS.get(kind, (1, 1))
        tiles = {(x + i, y + j) for i in range(w) for j in range(h)}
        if tiles & used or any(t[0] % 3 == 2 or t[1] % 3 == 2 or max(t) >= spec["size"] for t in tiles):
            continue
        used |= tiles
        preset.append((kind, x, y, lv))
    L = {"id": 0, "mode": "custom", "custom_id": spec["id"], "name": spec["name"],
         "seed": 3000 + sum(ord(ch) for ch in spec["id"] or spec["name"]) % 5000,
         "unlocked": unlocked_for(48), "hint": "Màn tự tạo" + (" của " + spec["author"] if spec["author"] else "") + ".",
         "preset": preset, "land": spec["land"], "stars_req": 0, "phase": phase, "size": spec["size"],
         "money": spec["money"], "turns": spec["turns"], "eco_star": spec["eco_star"],
         "goals": [(k, GOAL_TYPES[k][0], v, goal_label(k, v)) for k, v in spec["goals"]],
         "no_disasters": not spec["disasters"], "spec": spec}
    L["star_turns"] = int(L["turns"] * LEVEL_TUNING["star_turns_ratio"])
    return L


# ------------------------------------------------------------------ mã chia sẻ
def to_code(spec):
    raw = json.dumps(spec, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return CODE_PREFIX + base64.urlsafe_b64encode(zlib.compress(raw, 9)).decode("ascii")


def from_code(code):
    code = (code or "").strip()
    if not code.startswith(CODE_PREFIX):
        return None
    try:
        raw = zlib.decompress(base64.urlsafe_b64decode(code[len(CODE_PREFIX):].encode("ascii")), bufsize=65536)
        if len(raw) > 200000:
            return None
        return clean(json.loads(raw.decode("utf-8")))
    except Exception:
        return None


# ------------------------------------------------------------------ lưu trữ
def new_id(profile):
    n = profile.get("custom_seq", 0) + 1
    profile["custom_seq"] = n
    return "m%d" % n


def all_specs(profile):
    return profile.setdefault("custom", [])


def save_spec(profile, spec):
    spec = clean(spec) or blank_spec()
    if not spec["id"]:
        spec["id"] = new_id(profile)
    lst = all_specs(profile)
    for i, s in enumerate(lst):
        if s["id"] == spec["id"]:
            lst[i] = spec
            break
    else:
        lst.append(spec)
    export_file(spec)
    return spec


def delete_spec(profile, sid):
    profile["custom"] = [s for s in all_specs(profile) if s["id"] != sid]
    try:
        os.remove(_path(sid))
    except OSError:
        pass


def _path(sid):
    return os.path.join(FOLDER, "%s.json" % sid)


def export_file(spec):
    """Ghi file custom_levels/<id>.json (bỏ qua nếu không ghi được, ví dụ trên web). Trả về đường dẫn hoặc None."""
    try:
        os.makedirs(FOLDER, exist_ok=True)
        with open(_path(spec["id"]), "w", encoding="utf-8") as f:
            json.dump(spec, f, ensure_ascii=False, indent=1)
        return _path(spec["id"])
    except OSError:
        return None


def import_folder(profile):
    """Nạp các file JSON người khác gửi vào thư mục custom_levels/. Trả về số màn mới."""
    try:
        names = sorted(os.listdir(FOLDER))
    except OSError:
        return 0
    have = {s["id"] for s in all_specs(profile)}
    n = 0
    for fn in names:
        if not fn.endswith(".json"):
            continue
        try:
            with open(os.path.join(FOLDER, fn), encoding="utf-8") as f:
                spec = clean(json.load(f))
        except (OSError, ValueError):
            continue
        if not spec:
            continue
        if not spec["id"]:
            spec["id"] = re.sub(r"[^a-z0-9_]", "", fn[:-5].lower())[:40] or new_id(profile)
        if spec["id"] in have:
            continue
        all_specs(profile).append(spec)
        have.add(spec["id"])
        n += 1
    return n


def import_code(profile, code):
    spec = from_code(code)
    if not spec:
        return None
    spec["id"] = new_id(profile)      # luôn là màn mới, không ghi đè màn đang có
    return save_spec(profile, spec)

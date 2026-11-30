"""Chia sẻ: tham chiếu màn chơi, mã thách đấu, ảnh chụp thành phố, clipboard.

Tham chiếu màn (ref) là cách mô tả gọn một màn để dựng lại y hệt trên máy khác (cùng bản đồ, cùng chuỗi sự kiện):
  {"t": "level", "n": 12} • {"t": "daily", "d": 20261130} • {"t": "boss", "i": 2} • {"t": "scenario", "s": "hanoi_air"}
  {"t": "run", "seed": …, "stage": …, "cards": […]} • {"t": "custom", "spec": {…}}
  {"t": "sandbox", "land": …, "unlimited": …, "disasters": …, "seed": …}
Mã thách đấu "GCC1:…" = ref + thành tích của người thách đấu. Người nhận dán mã để chơi đúng màn đó và so điểm.
Mọi dữ liệu giải mã đều được kiểm tra lại (không tin dữ liệu từ mã).
"""
import base64
import datetime
import json
import os
import zlib

from .config import BASE_DIR

CHALLENGE_PREFIX = "GCC1:"
SHOT_DIR = os.path.join(BASE_DIR, "screenshots")


# ------------------------------------------------------------------ mã hóa chung
def encode(prefix, obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return prefix + base64.urlsafe_b64encode(zlib.compress(raw, 9)).decode("ascii")


def decode(prefix, code, limit=400000):
    code = (code or "").strip()
    if not code.startswith(prefix):
        return None
    try:
        d = zlib.decompressobj()
        raw = d.decompress(base64.urlsafe_b64decode(code[len(prefix):].encode("ascii")), limit)
        if d.unconsumed_tail:
            return None        # quá lớn
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return None


# ------------------------------------------------------------------ tham chiếu màn
def level_ref(L):
    mode = L.get("mode")
    if L.get("ref"):                    # màn thách đấu: giữ tham chiếu gốc
        return L["ref"]
    if not mode:
        return {"t": "level", "n": L["id"]}
    if mode == "daily":
        return {"t": "daily", "d": L["date"]}
    if mode == "boss":
        return {"t": "boss", "i": L["boss"]}
    if mode == "scenario":
        return {"t": "scenario", "s": L["scenario"]}
    if mode == "run" and L.get("run_ref"):
        return dict(L["run_ref"], t="run")
    if mode == "custom" and L.get("spec"):
        return {"t": "custom", "spec": L["spec"]}
    if mode == "sandbox":
        return {"t": "sandbox", "land": L["land"], "unlimited": L["money"] >= 10 ** 6,
                "disasters": not L.get("no_disasters"), "seed": L["seed"]}
    return None


def level_from_ref(ref, bal=None):
    """Dựng lại màn từ tham chiếu (None nếu tham chiếu sai)."""
    from .levels import LEVELS, LANDS, daily_level, boss_level, BOSSES, sandbox_level
    try:
        t = ref["t"]
        if t == "level" and 1 <= int(ref["n"]) <= len(LEVELS):
            return LEVELS[int(ref["n"]) - 1]
        if t == "daily":
            d = int(ref["d"])
            datetime.date(d // 10000, d // 100 % 100, d % 100)       # kiểm tra ngày hợp lệ
            return daily_level(d)
        if t == "boss" and 0 <= int(ref["i"]) < len(BOSSES):
            return boss_level(int(ref["i"]))
        if t == "scenario":
            from .scenarios import BY_ID, scenario_level
            return scenario_level(ref["s"]) if ref["s"] in BY_ID else None
        if t == "run":
            from . import run as RUN
            cards = [c for c in ref.get("cards", []) if c in RUN.CARDS][:RUN.STAGES]
            stage = int(ref["stage"])
            if not 0 <= stage < RUN.STAGES:
                return None
            return RUN.stage_level({"seed": int(ref["seed"]), "stage": stage, "cards": cards})
        if t == "custom":
            from . import custom as CU
            spec = CU.clean(ref.get("spec") or {})
            if spec is None:
                return None
            if ref.get("spec", {}).get("id"):
                spec["id"] = CU.clean({"id": ref["spec"]["id"]})["id"]
            return CU.make_level(spec, bal)
        if t == "sandbox" and ref.get("land") in LANDS:
            return sandbox_level(ref["land"], bool(ref.get("unlimited")), bool(ref.get("disasters", True)),
                                 seed=int(ref.get("seed", 777)) % 10 ** 6)
    except (KeyError, TypeError, ValueError, IndexError):
        return None
    return None


def describe_ref(ref):
    t = ref.get("t") if isinstance(ref, dict) else None
    if t == "level":
        return "Màn %d" % ref["n"]
    if t == "daily":
        d = int(ref["d"])
        return "Thử thách ngày %02d/%02d/%d" % (d % 100, d // 100 % 100, d // 10000)
    if t == "boss":
        from .levels import BOSSES
        return "Trùm: " + BOSSES[int(ref["i"])]["name"]
    if t == "scenario":
        from .scenarios import BY_ID
        return "Kịch bản: " + BY_ID.get(ref["s"], {}).get("name", ref["s"])
    if t == "run":
        return "Hành trình – chặng %d" % (int(ref["stage"]) + 1)
    if t == "custom":
        return "Màn tự tạo: " + str(ref.get("spec", {}).get("name", "?"))[:30]
    if t == "sandbox":
        return "Chế độ Tự do"
    return "?"


# ------------------------------------------------------------------ mã thách đấu
def challenge_code(city, player, seconds):
    ref = level_ref(city.start_level)
    if not ref:
        return None
    return encode(CHALLENGE_PREFIX, {"ref": ref, "by": str(player)[:24], "stars": city.stars(), "turns": city.turn,
                                     "seconds": round(seconds, 1), "won": city.finished == "win"})


def challenge_level(code, bal=None):
    """Màn chơi từ mã thách đấu (chế độ "challenge": không cộng sao, chỉ so với người thách đấu)."""
    d = decode(CHALLENGE_PREFIX, code)
    if not isinstance(d, dict):
        return None
    base = level_from_ref(d.get("ref"), bal)
    if base is None:
        return None
    try:
        info = {"by": str(d.get("by", "?"))[:24], "stars": max(0, min(3, int(d.get("stars", 0)))),
                "turns": max(0, int(d.get("turns", 0))), "seconds": max(0.0, float(d.get("seconds", 0))),
                "won": bool(d.get("won"))}
    except (TypeError, ValueError):
        return None
    L = dict(base)
    L.update(mode="challenge", ref=d["ref"], challenge=info, id=0,
             name="Thách đấu: " + describe_ref(d["ref"]))
    return L


# ------------------------------------------------------------------ clipboard
def clip_put(text):
    import pygame
    try:
        if not pygame.scrap.get_init():
            pygame.scrap.init()
        pygame.scrap.put_text(text)
        return True
    except Exception:
        return False


def clip_get():
    import pygame
    try:
        if not pygame.scrap.get_init():
            pygame.scrap.init()
        return pygame.scrap.get_text() or ""
    except Exception:
        return ""


# ------------------------------------------------------------------ ảnh chụp
def save_png(surface, name=None):
    """Lưu ảnh PNG. Máy tính: thư mục screenshots/. Web: trình duyệt tải file về. Trả về đường dẫn/tên hoặc None."""
    import pygame
    import sys
    name = name or "greencity_%s.png" % datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    try:
        if sys.platform == "emscripten":
            import io
            import platform as pf
            buf = io.BytesIO()
            pygame.image.save(surface, buf, "png")
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            pf.window.eval("(function(){var a=document.createElement('a');a.href='data:image/png;base64,%s';"
                           "a.download='%s';document.body.appendChild(a);a.click();a.remove();})()" % (b64, name))
            return name
        os.makedirs(SHOT_DIR, exist_ok=True)
        path = os.path.join(SHOT_DIR, name)
        pygame.image.save(surface, path)
        return path
    except Exception:
        return None

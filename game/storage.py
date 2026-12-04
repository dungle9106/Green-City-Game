"""Lưu tiến độ người chơi (Task 5).

- Máy tính: file JSON `save_data.json` cạnh game.
- Trình duyệt (pygbag/WASM): window.localStorage.
- Nếu có server FastAPI (server/app.py) thì đồng bộ kết quả lên leaderboard qua REST.
"""
import json
import os
import sys

from .config import BASE_DIR

KEY = "greencity_save_v1"
SAVE_PATH = os.path.join(BASE_DIR, "save_data.json")
IS_WEB = sys.platform == "emscripten"
API_URL = os.environ.get("GREENCITY_API", "http://127.0.0.1:8000")


def _default():
    return {"name": "Thị trưởng", "levels": {}, "achievements": [], "totals": {"lv3": 0, "co2_cut": 0.0},
            "leaderboard": [], "perks": {}}


def _unmangle(s):
    """Sửa chuỗi tiếng Việt bị đọc nhầm bảng mã ("Thá»‹" → "Thị").

    Bản web cũ ghi chữ có dấu vào localStorage và bị đọc lại sai: mỗi byte UTF-8
    thành một ký tự Latin-1. Chuỗi đúng (có ký tự ngoài Latin-1, hoặc không phải
    UTF-8 hợp lệ) thì giữ nguyên.
    """
    for _ in range(4):                      # có thể bị hỏng nhiều lớp
        try:
            fixed = s.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            break
        if fixed == s:
            break
        s = fixed
    return s


def fix_text(obj):
    """Áp dụng _unmangle cho mọi chuỗi (cả khóa) trong dữ liệu JSON."""
    if isinstance(obj, str):
        return _unmangle(obj)
    if isinstance(obj, list):
        return [fix_text(x) for x in obj]
    if isinstance(obj, dict):
        return {fix_text(k): fix_text(v) for k, v in obj.items()}
    return obj


def load():
    try:
        if IS_WEB:
            import platform as pf  # pygbag cung cấp module platform.window
            raw = pf.window.localStorage.getItem(KEY)
            data = fix_text(json.loads(str(raw))) if raw else None
        else:
            with open(SAVE_PATH, encoding="utf-8") as f:
                data = json.load(f)
    except Exception:
        data = None
    d = _default()
    if isinstance(data, dict):
        d.update(data)
    return d


def save(profile):
    try:
        # Trên web chỉ ghi ký tự ASCII (ị…): chuyển chuỗi có dấu qua localStorage làm hỏng bảng mã.
        raw = json.dumps(profile, ensure_ascii=IS_WEB)
        if IS_WEB:
            import platform as pf
            pf.window.localStorage.setItem(KEY, raw)
        else:
            with open(SAVE_PATH, "w", encoding="utf-8") as f:
                f.write(raw)
    except Exception as e:  # pragma: no cover
        print("Không lưu được tiến độ:", e)


def record_result(profile, city, seconds):
    """Cập nhật tiến độ màn chơi + bảng xếp hạng cục bộ. Trả về bản ghi kết quả."""
    lid = str(city.level["id"])
    stars = city.stars()
    rec = {"level": city.level["id"], "stars": stars, "turns": city.turn, "seconds": round(seconds, 1),
           "eco": city.eco, "co2_cut": round(city.stats["co2_cut"]), "money": int(city.money),
           "pop": int(city.pop), "player": profile["name"], "board": "level:%d" % city.level["id"]}
    local_board(profile, rec)
    if stars:
        old = profile["levels"].get(lid, {})
        best = {"stars": max(stars, old.get("stars", 0)),
                "best_turns": min(city.turn, old.get("best_turns", 10 ** 9)),
                "best_seconds": min(round(seconds, 1), old.get("best_seconds", 10 ** 9))}
        profile["levels"][lid] = best
        profile["leaderboard"].append(rec)
        profile["leaderboard"] = sorted(profile["leaderboard"], key=lambda r: (r["level"], r["turns"], r["seconds"]))[-300:]
    t = profile["totals"]
    t["lv3"] = t.get("lv3", 0) + city.stats["lv3"]
    t["co2_cut"] = t.get("co2_cut", 0) + city.stats["co2_cut"]
    save(profile)
    return rec


def total_stars(profile):
    return sum(v.get("stars", 0) for v in profile["levels"].values())


DAILY_BONUS = 2   # sao thưởng cho lần đầu hoàn thành thử thách mỗi ngày (chỉ dùng để mua nâng cấp)


def record_daily(profile, city, seconds):
    """Lưu kết quả thử thách ngày. Trả về (bản ghi, số sao thưởng vừa nhận)."""
    day = str(city.level["date"])
    stars = city.stars()
    rec = {"level": city.level["date"], "stars": stars, "turns": city.turn, "seconds": round(seconds, 1),
           "eco": city.eco, "co2_cut": round(city.stats["co2_cut"]), "money": int(city.money),
           "pop": int(city.pop), "player": profile["name"], "board": "daily:%d" % city.level["date"]}
    local_board(profile, rec)
    daily = profile.setdefault("daily", {})
    old = daily.get(day)
    bonus = 0
    if stars:
        if not old or not old.get("stars"):
            bonus = DAILY_BONUS
            profile["bonus_stars"] = profile.get("bonus_stars", 0) + bonus
        if not old or (stars, -city.turn) > (old.get("stars", 0), -old.get("turns", 10 ** 9)):
            daily[day] = {"stars": stars, "turns": city.turn}
    elif not old:
        daily[day] = {"stars": 0, "turns": city.turn}
    save(profile)
    return rec, bonus


BOSS_BONUS = 3    # sao thưởng cho lần đầu hạ một màn trùm


def record_boss(profile, city, seconds):
    """Lưu kết quả màn trùm. Trả về (bản ghi, số sao thưởng vừa nhận)."""
    i = str(city.level["boss"])
    stars = city.stars()
    rec = {"level": 900 + city.level["boss"], "stars": stars, "turns": city.turn, "seconds": round(seconds, 1),
           "eco": city.eco, "co2_cut": round(city.stats["co2_cut"]), "money": int(city.money),
           "pop": int(city.pop), "player": profile["name"], "board": "boss:%d" % city.level["boss"]}
    local_board(profile, rec)
    boss = profile.setdefault("boss", {})
    old = boss.get(i, {})
    bonus = 0
    if stars:
        if not old.get("stars"):
            bonus = BOSS_BONUS
            profile["bonus_stars"] = profile.get("bonus_stars", 0) + bonus
        if (stars, -city.turn) > (old.get("stars", 0), -old.get("turns", 10 ** 9)):
            boss[i] = {"stars": stars, "turns": city.turn}
    save(profile)
    return rec, bonus


SCENARIO_BONUS = 2   # sao thưởng lần đầu hoàn thành một kịch bản giáo dục


def _mode_rec(profile, city, seconds, level_no, board=None):
    rec = {"level": level_no, "stars": city.stars(), "turns": city.turn, "seconds": round(seconds, 1),
           "eco": city.eco, "co2_cut": round(city.stats["co2_cut"]), "money": int(city.money),
           "pop": int(city.pop), "player": profile["name"], "board": board}
    if board:
        local_board(profile, rec)
    return rec


def local_board(profile, rec, keep=15):
    """Bảng xếp hạng trên máy này (dùng khi không có server): các lần thắng tốt nhất của mỗi bảng."""
    if not rec.get("board") or (not rec.get("stars") and rec["board"] != "run"):
        return
    boards = profile.setdefault("boards", {})
    rows = boards.setdefault(rec["board"], [])
    rows.append({k: rec.get(k) for k in ("player", "stars", "turns", "seconds", "score")})
    key = (lambda r: (-(r.get("score") or 0), r["seconds"])) if rec["board"] == "run" else \
        (lambda r: (-r["stars"], r["turns"], r["seconds"]))
    rows.sort(key=key)
    del rows[keep:]
    if len(boards) > 60:        # giữ hồ sơ gọn: bỏ bớt thử thách ngày cũ nhất
        for k in sorted(b for b in boards if b.startswith("daily:"))[:len(boards) - 60]:
            del boards[k]


def _best(table, key, city, bonus_if_first=0, profile=None):
    """Ghi kết quả tốt nhất vào profile[table][key]; trả về số sao thưởng (lần đầu thắng)."""
    old = table.get(key, {})
    stars = city.stars()
    bonus = 0
    if stars:
        if not old.get("stars") and bonus_if_first and profile is not None:
            bonus = bonus_if_first
            profile["bonus_stars"] = profile.get("bonus_stars", 0) + bonus
        if (stars, -city.turn) > (old.get("stars", 0), -old.get("turns", 10 ** 9)):
            table[key] = {"stars": stars, "turns": city.turn}
    return bonus


def record_scenario(profile, city, seconds):
    sid = city.level["scenario"]
    bonus = _best(profile.setdefault("scenario", {}), sid, city, SCENARIO_BONUS, profile)
    rec = _mode_rec(profile, city, seconds, 800, "scenario:%s" % sid)
    save(profile)
    return rec, bonus


def record_custom(profile, city, seconds):
    """Màn tự tạo: chỉ ghi thành tích, không thưởng sao (để không "cày" sao bằng màn dễ)."""
    _best(profile.setdefault("custom_best", {}), city.level.get("custom_id", ""), city)
    save(profile)
    return _mode_rec(profile, city, seconds, 700), 0


def record_run_stage(profile, city, seconds):
    """Một chặng của Hành trình ngẫu nhiên. Trả về (bản ghi, sao thưởng – chỉ khi đi hết lần đầu)."""
    from . import run as RUN
    r = profile.get("run")
    bonus = 0
    rec = _mode_rec(profile, city, seconds, 600 + city.level.get("stage", 0))
    if r and not r.get("over"):
        ended = RUN.finish_stage(r, city.finished == "win", city.stars(), city.turn, seconds)
        if ended:
            best = profile.get("run_best", {"stages": 0, "stars": 0})
            stages = sum(1 for h in r["history"] if h["won"])
            if (stages, r["stars"]) > (best.get("stages", 0), best.get("stars", 0)):
                profile["run_best"] = {"stages": stages, "stars": r["stars"]}
            if r["won"]:
                profile["runs_won"] = profile.get("runs_won", 0) + 1
                if profile["runs_won"] == 1:
                    bonus = RUN.RUN_BONUS
                    profile["bonus_stars"] = profile.get("bonus_stars", 0) + bonus
            # cả hành trình là một kết quả trên bảng "run": điểm = số chặng qua × 100 + tổng sao
            rec = {"board": "run", "player": profile["name"], "stars": min(3, stages // 2), "turns": sum(
                h["turns"] for h in r["history"]), "seconds": round(sum(h.get("seconds", 0) for h in r["history"]), 1),
                "score": stages * 100 + r["stars"],
                "eco": city.eco, "pop": int(city.pop), "level": 600}
            local_board(profile, rec)
    save(profile)
    return rec, bonus


def daily_streak(profile, today):
    """Số ngày liên tiếp (tính đến hôm nay hoặc hôm qua) đã hoàn thành thử thách."""
    import datetime
    d = datetime.date(today // 10000, today // 100 % 100, today % 100)
    done = {k for k, v in profile.get("daily", {}).items() if v.get("stars")}
    if d.strftime("%Y%m%d") not in done:
        d -= datetime.timedelta(days=1)
    n = 0
    while d.strftime("%Y%m%d") in done:
        n += 1
        d -= datetime.timedelta(days=1)
    return n


# ---------------------------------------------------------------- REST API (tùy chọn)
def api_submit(rec, achievements=()):
    """Gửi kết quả lên server ở luồng nền (game/online.py). Không có server thì thôi, game vẫn chơi offline."""
    from . import online
    return online.submit_score(rec, achievements)


def api_submit_v1(rec, achievements=()):
    """(Cũ) Gửi kết quả màn chiến dịch qua API v1 – giữ lại cho công cụ/thử nghiệm cũ."""
    payload = dict(rec)
    payload["achievements"] = list(achievements)
    if IS_WEB:
        try:
            import platform as pf
            pf.window.fetch(API_URL + "/api/runs", pf.window.JSON.parse(json.dumps(
                {"method": "POST", "headers": {"Content-Type": "application/json"}, "body": json.dumps(payload)})))
        except Exception:
            pass
        return False
    try:
        import urllib.request
        req = urllib.request.Request(API_URL + "/api/runs", data=json.dumps(payload).encode("utf-8"),
                                     headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=1.0).read()
        return True
    except Exception:
        return False


def api_leaderboard(level=None):
    if IS_WEB:
        return None
    try:
        import urllib.request
        url = API_URL + ("/api/leaderboard?level=%d" % level if level else "/api/leaderboard/stars")
        with urllib.request.urlopen(url, timeout=1.0) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None

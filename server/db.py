"""Task 5 – Tầng dữ liệu SQLite cho leaderboard / tiến độ (chỉ dùng thư viện chuẩn).

Bảng:
  players(id, name UNIQUE, created_at)
  progress(player_id, level, stars, best_turns, best_seconds)   -- tiến độ 48 cấp độ
  achievements(player_id, ach_id, unlocked_at)                  -- 25 thành tựu
  runs(id, player_id, level, stars, turns, seconds, eco, co2_cut, money, pop, created_at)
Có thể đổi sang PostgreSQL bằng cách thay hàm connect() (câu SQL là chuẩn).
"""
import os
import sqlite3
import time

DB_PATH = os.environ.get("GREENCITY_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "greencity.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS players(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT UNIQUE NOT NULL,
  created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS progress(
  player_id INTEGER NOT NULL REFERENCES players(id),
  level INTEGER NOT NULL CHECK(level BETWEEN 1 AND 48),
  stars INTEGER NOT NULL CHECK(stars BETWEEN 0 AND 3),
  best_turns INTEGER NOT NULL,
  best_seconds REAL NOT NULL,
  PRIMARY KEY(player_id, level)
);
CREATE TABLE IF NOT EXISTS achievements(
  player_id INTEGER NOT NULL REFERENCES players(id),
  ach_id TEXT NOT NULL,
  unlocked_at REAL NOT NULL,
  PRIMARY KEY(player_id, ach_id)
);
CREATE TABLE IF NOT EXISTS runs(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  player_id INTEGER NOT NULL REFERENCES players(id),
  level INTEGER NOT NULL, stars INTEGER NOT NULL, turns INTEGER NOT NULL, seconds REAL NOT NULL,
  eco INTEGER, co2_cut INTEGER, money INTEGER, pop INTEGER, created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_runs_level ON runs(level, turns, seconds);
"""


def connect(path=None):
    con = sqlite3.connect(path or DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def get_player(con, name):
    name = (name or "Thị trưởng").strip()[:40]
    row = con.execute("SELECT id FROM players WHERE name=?", (name,)).fetchone()
    if row:
        return row["id"]
    cur = con.execute("INSERT INTO players(name, created_at) VALUES(?,?)", (name, time.time()))
    con.commit()
    return cur.lastrowid


def submit_run(con, rec):
    pid = get_player(con, rec.get("player"))
    now = time.time()
    con.execute("INSERT INTO runs(player_id, level, stars, turns, seconds, eco, co2_cut, money, pop, created_at)"
                " VALUES(?,?,?,?,?,?,?,?,?,?)",
                (pid, rec["level"], rec["stars"], rec["turns"], rec["seconds"], rec.get("eco"), rec.get("co2_cut"),
                 rec.get("money"), rec.get("pop"), now))
    if rec["stars"] > 0:
        old = con.execute("SELECT * FROM progress WHERE player_id=? AND level=?", (pid, rec["level"])).fetchone()
        if old:
            con.execute("UPDATE progress SET stars=?, best_turns=?, best_seconds=? WHERE player_id=? AND level=?",
                        (max(old["stars"], rec["stars"]), min(old["best_turns"], rec["turns"]),
                         min(old["best_seconds"], rec["seconds"]), pid, rec["level"]))
        else:
            con.execute("INSERT INTO progress VALUES(?,?,?,?,?)",
                        (pid, rec["level"], rec["stars"], rec["turns"], rec["seconds"]))
    for a in rec.get("achievements", []) or []:
        con.execute("INSERT OR IGNORE INTO achievements VALUES(?,?,?)", (pid, a, now))
    con.commit()
    return pid


def level_leaderboard(con, level, limit=20):
    rows = con.execute(
        "SELECT p.name AS player, r.stars AS stars, r.best_turns AS turns, r.best_seconds AS seconds "
        "FROM progress r JOIN players p ON p.id = r.player_id "
        "WHERE r.level = ? ORDER BY r.best_turns, r.best_seconds LIMIT ?", (level, limit)).fetchall()
    return [dict(r) for r in rows]


def stars_leaderboard(con, limit=20):
    rows = con.execute(
        "SELECT p.name AS player, SUM(r.stars) AS stars, COUNT(*) AS levels FROM progress r "
        "JOIN players p ON p.id=r.player_id GROUP BY p.id ORDER BY stars DESC, levels DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def player_progress(con, name):
    pid = get_player(con, name)
    lv = [dict(r) for r in con.execute("SELECT level, stars, best_turns, best_seconds FROM progress WHERE player_id=?"
                                       " ORDER BY level", (pid,))]
    ach = [r["ach_id"] for r in con.execute("SELECT ach_id FROM achievements WHERE player_id=?", (pid,))]
    return {"player": name, "levels": lv, "achievements": ach, "total_stars": sum(x["stars"] for x in lv)}


# ====================================================================== API v2: nhiều loại bảng xếp hạng + mã chia sẻ
import random as _random
import re as _re

SCHEMA_V2 = """
CREATE TABLE IF NOT EXISTS scores(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  player_id INTEGER NOT NULL REFERENCES players(id),
  board TEXT NOT NULL,
  stars INTEGER NOT NULL, turns INTEGER NOT NULL, seconds REAL NOT NULL, score INTEGER NOT NULL DEFAULT 0,
  eco INTEGER, pop INTEGER, created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_scores_board ON scores(board);
CREATE TABLE IF NOT EXISTS shares(
  id TEXT PRIMARY KEY, kind TEXT NOT NULL, code TEXT NOT NULL, created_at REAL NOT NULL
);
"""
# level:1–48 • daily:YYYYMMDD • boss:0–5 • scenario:<id> • run (hành trình ngẫu nhiên)
BOARD_RE = _re.compile(r"^(level:([1-9]|[1-3][0-9]|4[0-8])|daily:(20[2-9][0-9])(0[1-9]|1[0-2])(0[1-9]|[12][0-9]|3[01])"
                       r"|boss:[0-5]|scenario:[a-z_]{1,30}|run)$")
SHARE_KINDS = ("replay", "challenge", "level")
SHARE_MAX = 60000
SHARE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"     # bỏ I, O, 0, 1 cho dễ đọc


def connect_v2(con):
    con.executescript(SCHEMA_V2)
    return con


_connect_v1 = connect


def connect(path=None):   # noqa: F811 – mở rộng hàm connect ở trên: tạo thêm bảng v2
    return connect_v2(_connect_v1(path))


def clean_name(name):
    name = _re.sub(r"[\x00-\x1f\x7f]", "", str(name or "")).strip()[:24]
    return name or "Thị trưởng"


def clean_score(rec):
    """Kiểm tra một kết quả gửi lên. Trả về dict sạch hoặc ném ValueError."""
    if not isinstance(rec, dict):
        raise ValueError("dữ liệu phải là object JSON")
    board = str(rec.get("board", ""))
    if not BOARD_RE.match(board):
        raise ValueError("board không hợp lệ")
    try:
        out = {"board": board, "player": clean_name(rec.get("player")), "stars": int(rec["stars"]),
               "turns": int(rec["turns"]), "seconds": float(rec["seconds"]), "score": int(rec.get("score") or 0),
               "eco": int(rec["eco"]) if rec.get("eco") is not None else None,
               "pop": int(rec["pop"]) if rec.get("pop") is not None else None,
               "achievements": [str(a)[:40] for a in (rec.get("achievements") or [])][:60]}
    except (KeyError, TypeError, ValueError):
        raise ValueError("thiếu hoặc sai kiểu stars/turns/seconds")
    if not (0 <= out["stars"] <= 3 and 0 <= out["turns"] <= 100000 and 0 <= out["seconds"] <= 10 ** 7
            and 0 <= out["score"] <= 10 ** 6):
        raise ValueError("giá trị ngoài phạm vi")
    return out


def submit_score(con, rec):
    rec = clean_score(rec)
    pid = get_player(con, rec["player"])
    con.execute("INSERT INTO scores(player_id, board, stars, turns, seconds, score, eco, pop, created_at)"
                " VALUES(?,?,?,?,?,?,?,?,?)", (pid, rec["board"], rec["stars"], rec["turns"], rec["seconds"],
                                               rec["score"], rec["eco"], rec["pop"], time.time()))
    con.commit()
    if rec["board"].startswith("level:"):           # giữ bảng tiến độ / tổng sao cũ
        submit_run(con, dict(rec, level=int(rec["board"][6:])))
    return pid


def board_leaderboard(con, board, limit=20):
    """Thành tích tốt nhất của mỗi người chơi trên một bảng."""
    if not BOARD_RE.match(board or ""):
        raise ValueError("board không hợp lệ")
    limit = max(1, min(100, int(limit)))
    order = "s.score DESC, s.seconds ASC" if board == "run" else "s.stars DESC, s.turns ASC, s.seconds ASC"
    rows = con.execute(
        "SELECT player, stars, turns, seconds, score FROM ("
        "  SELECT p.name AS player, s.stars, s.turns, s.seconds, s.score,"
        "         ROW_NUMBER() OVER (PARTITION BY s.player_id ORDER BY %s) AS rk"
        "  FROM scores s JOIN players p ON p.id = s.player_id WHERE s.board = ?"
        ") WHERE rk = 1 ORDER BY %s LIMIT ?" % (order, order.replace("s.", "")), (board, limit)).fetchall()
    return [dict(r) for r in rows]


def create_share(con, kind, code):
    if kind not in SHARE_KINDS:
        raise ValueError("kind không hợp lệ")
    code = str(code or "")
    if not code or len(code) > SHARE_MAX or not _re.match(r"^GC[A-Z0-9]{1,3}:[A-Za-z0-9_=-]+$", code):
        raise ValueError("mã không hợp lệ")
    row = con.execute("SELECT id FROM shares WHERE code=?", (code,)).fetchone()
    if row:
        return row["id"]
    for _ in range(20):
        sid = "".join(_random.choice(SHARE_ALPHABET) for _ in range(6))
        try:
            con.execute("INSERT INTO shares VALUES(?,?,?,?)", (sid, kind, code, time.time()))
            con.commit()
            return sid
        except sqlite3.IntegrityError:
            continue
    raise ValueError("không tạo được mã")


def get_share(con, sid):
    sid = str(sid or "").strip().upper()
    if not _re.match(r"^[%s]{6}$" % SHARE_ALPHABET, sid):
        return None
    row = con.execute("SELECT kind, code FROM shares WHERE id=?", (sid,)).fetchone()
    return dict(row) if row else None


class RateLimit:
    """Giới hạn số lần ghi theo địa chỉ IP (cửa sổ trượt), chống gửi rác."""

    def __init__(self, n=30, per=60.0):
        self.n, self.per, self.hits = n, per, {}

    def allow(self, ip):
        now = time.time()
        q = [t for t in self.hits.get(ip, []) if now - t < self.per]
        if len(q) >= self.n:
            self.hits[ip] = q
            return False
        q.append(now)
        self.hits[ip] = q
        if len(self.hits) > 5000:
            self.hits = {k: v for k, v in self.hits.items() if v and now - v[-1] < self.per}
        return True

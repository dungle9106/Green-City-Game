"""Kết nối server bảng xếp hạng (tùy chọn). Không có server thì game vẫn chơi bình thường.

Địa chỉ server: biến môi trường GREENCITY_API > "api_url" trong data/online.json > http://127.0.0.1:8000.
Máy tính: mọi yêu cầu chạy ở luồng nền (không làm khựng game), kết quả đọc qua đối tượng Request.
Web (pygbag): dùng XMLHttpRequest của trình duyệt.

    req = online.leaderboard("daily:20261130")
    ... mỗi khung hình: if req.done: dùng req.result (hoặc req.error)
"""
import json
import os
import sys
import threading

from .config import DATA_DIR

IS_WEB = sys.platform == "emscripten"
OFFLINE = False          # kiểm thử đặt True để không gọi mạng
TIMEOUT = 5.0


def _configured_url():
    env = os.environ.get("GREENCITY_API")
    if env:
        return env
    try:
        with open(os.path.join(DATA_DIR, "online.json"), encoding="utf-8") as f:
            url = json.load(f).get("api_url", "")
        if url:
            return url
    except (OSError, ValueError):
        pass
    return "http://127.0.0.1:8000"


API_URL = _configured_url().rstrip("/")


def is_remote():
    return not any(h in API_URL for h in ("127.0.0.1", "localhost"))


class Request:
    """Kết quả một yêu cầu: done (xong chưa), ok, result (JSON), error (thông báo)."""

    def __init__(self):
        self.done = False
        self.ok = False
        self.result = None
        self.error = ""

    def _finish(self, ok, result=None, error=""):
        self.ok, self.result, self.error = ok, result, error
        self.done = True


def _http(method, path, payload):
    url = API_URL + path
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    if IS_WEB:
        import platform as pf          # pygbag: platform.window là đối tượng window của trình duyệt
        xhr = pf.window.XMLHttpRequest.new()
        xhr.open(method, url, False)
        xhr.setRequestHeader("Content-Type", "application/json")
        xhr.send(body.decode("utf-8") if body else None)
        status, text = int(xhr.status), str(xhr.responseText)
    else:
        import urllib.error
        import urllib.request
        req = urllib.request.Request(url, data=body, method=method, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                status, text = r.status, r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            status, text = e.code, e.read().decode("utf-8", "replace")
    data = json.loads(text) if text else None
    if status >= 400:
        detail = data.get("detail") if isinstance(data, dict) else None
        raise RuntimeError(detail if isinstance(detail, str) else "lỗi server (%d)" % status)
    return data


def _run(method, path, payload=None):
    req = Request()
    if OFFLINE:
        req._finish(False, error="ngoại tuyến")
        return req

    def work():
        try:
            req._finish(True, _http(method, path, payload))
        except Exception as e:          # mạng lỗi, server tắt, JSON hỏng…
            msg = str(e) if isinstance(e, RuntimeError) else "không kết nối được server"
            req._finish(False, error=msg)
    if IS_WEB:
        work()
    else:
        threading.Thread(target=work, daemon=True).start()
    return req


# ------------------------------------------------------------------ các lệnh
def health():
    return _run("GET", "/api/health")


def submit_score(rec, achievements=()):
    """Gửi một kết quả có khóa "board" (level:N, daily:YYYYMMDD, boss:N, scenario:id, run)."""
    if not rec.get("board"):
        return None
    payload = {k: rec.get(k) for k in ("board", "player", "stars", "turns", "seconds", "score", "eco", "pop")
               if rec.get(k) is not None}
    payload["achievements"] = list(achievements)
    return _run("POST", "/api/v2/scores", payload)


def leaderboard(board, limit=20):
    from urllib.parse import quote
    return _run("GET", "/api/v2/leaderboard?board=%s&limit=%d" % (quote(board), limit))


def stars_leaderboard(limit=20):
    return _run("GET", "/api/leaderboard/stars?limit=%d" % limit)


def share_upload(kind, code):
    return _run("POST", "/api/v2/shares", {"kind": kind, "code": code})


def share_fetch(sid):
    return _run("GET", "/api/v2/shares/%s" % sid.strip().upper())

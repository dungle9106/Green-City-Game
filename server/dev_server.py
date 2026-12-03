"""Server dự phòng chỉ dùng thư viện chuẩn (khi máy chưa cài được FastAPI).
Cùng các endpoint với server/app.py (v1 và v2):

    python -m server.dev_server                 # http://127.0.0.1:8000
    python -m server.dev_server --host 0.0.0.0 --port 9000
"""
import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote

from . import db

con = None              # mở cơ sở dữ liệu khi server khởi động (import module không tạo file)
limiter = db.RateLimit()
MAX_BODY = db.SHARE_MAX + 4096


class H(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        try:
            if u.path == "/api/health":
                return self._send(200, {"ok": True, "version": 2, "db": con.kind})
            if u.path == "/api/leaderboard":
                return self._send(200, db.level_leaderboard(con, int(q.get("level", ["1"])[0])))
            if u.path == "/api/leaderboard/stars":
                return self._send(200, db.stars_leaderboard(con))
            if u.path.startswith("/api/progress/"):
                return self._send(200, db.player_progress(con, unquote(u.path.split("/")[-1])))
            if u.path == "/api/v2/leaderboard":
                return self._send(200, db.board_leaderboard(con, q.get("board", [""])[0], int(q.get("limit", ["20"])[0])))
            if u.path.startswith("/api/v2/shares/"):
                row = db.get_share(con, u.path.rsplit("/", 1)[-1])
                return self._send(200, row) if row else self._send(404, {"detail": "không tìm thấy mã"})
        except ValueError as e:
            return self._send(400, {"detail": str(e)})
        self._send(404, {"detail": "not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        if path not in ("/api/runs", "/api/v2/scores", "/api/v2/shares"):
            return self._send(404, {"detail": "not found"})
        if not limiter.allow(self.client_address[0]):
            return self._send(429, {"detail": "Gửi quá nhiều, thử lại sau ít phút"})
        n = int(self.headers.get("Content-Length", 0))
        if n > MAX_BODY:
            return self._send(413, {"detail": "quá lớn"})
        try:
            rec = json.loads(self.rfile.read(n).decode("utf-8"))
            if path == "/api/runs":
                if not (1 <= int(rec["level"]) <= 48 and 0 <= int(rec["stars"]) <= 3):
                    raise ValueError("level/stars không hợp lệ")
                return self._send(200, {"ok": True, "player_id": db.submit_run(con, rec)})
            if path == "/api/v2/scores":
                return self._send(200, {"ok": True, "player_id": db.submit_score(con, rec)})
            return self._send(200, {"id": db.create_share(con, rec.get("kind"), rec.get("code"))})
        except (ValueError, KeyError, TypeError) as e:
            self._send(400, {"detail": str(e)})

    def log_message(self, *a):
        pass


def make_server(host="127.0.0.1", port=8000):
    global con
    if con is None:
        con = db.connect()
    return ThreadingHTTPServer((host, port), H)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8000)))
    a = ap.parse_args()
    print("Green City dev API: http://%s:%d" % (a.host, a.port))
    make_server(a.host, a.port).serve_forever()

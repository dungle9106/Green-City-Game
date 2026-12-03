"""Task 5 – REST API FastAPI: tiến độ 48 cấp độ, thành tựu, bảng xếp hạng nhiều loại, mã chia sẻ ngắn.

Chạy trên máy:
    pip install -r server/requirements.txt
    uvicorn server.app:app --reload --port 8000
Tài liệu API tự sinh: http://127.0.0.1:8000/docs
Deploy (Render, Railway, Docker…): xem mục "Leaderboard online" trong README.

API v1 (giữ tương thích):  POST /api/runs • GET /api/leaderboard?level= • GET /api/leaderboard/stars • GET /api/progress/{tên}
API v2:
    POST /api/v2/scores            {board, player, stars, turns, seconds, score?, eco?, pop?, achievements?}
    GET  /api/v2/leaderboard?board=daily:20261130&limit=20
    POST /api/v2/shares            {kind: replay|challenge|level, code: "GC…:…"}  → {"id": "ABC234"}
    GET  /api/v2/shares/{id}
board: level:1–48 • daily:YYYYMMDD • boss:0–5 • scenario:<id> • run
"""
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from . import db

app = FastAPI(title="Green City API – Nhóm 10", version="2.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
con = db.connect()
limiter = db.RateLimit()


def _ip(request: Request):
    fwd = request.headers.get("x-forwarded-for", "")
    return fwd.split(",")[0].strip() or (request.client.host if request.client else "?")


def _check_rate(request: Request):
    if not limiter.allow(_ip(request)):
        raise HTTPException(429, "Gửi quá nhiều, thử lại sau ít phút")


class RunIn(BaseModel):
    player: str = Field("Thị trưởng", max_length=40)
    level: int = Field(..., ge=1, le=48)
    stars: int = Field(..., ge=0, le=3)
    turns: int = Field(..., ge=0)
    seconds: float = Field(..., ge=0)
    eco: Optional[int] = None
    co2_cut: Optional[int] = None
    money: Optional[int] = None
    pop: Optional[int] = None
    achievements: List[str] = []


class ScoreIn(BaseModel):
    board: str = Field(..., max_length=40)
    player: str = Field("Thị trưởng", max_length=40)
    stars: int = Field(..., ge=0, le=3)
    turns: int = Field(..., ge=0, le=100000)
    seconds: float = Field(..., ge=0)
    score: int = Field(0, ge=0, le=10 ** 6)
    eco: Optional[int] = None
    pop: Optional[int] = None
    achievements: List[str] = []


class ShareIn(BaseModel):
    kind: str = Field(..., max_length=12)
    code: str = Field(..., max_length=db.SHARE_MAX)


def _dump(m):
    return m.model_dump() if hasattr(m, "model_dump") else m.dict()


@app.get("/api/health")
def health():
    return {"ok": True, "version": 2, "db": con.kind}


@app.post("/api/runs")
def submit_run(run: RunIn, request: Request):
    _check_rate(request)
    pid = db.submit_run(con, _dump(run))
    return {"ok": True, "player_id": pid}


@app.get("/api/leaderboard")
def leaderboard(level: int, limit: int = 20):
    if not 1 <= level <= 48:
        raise HTTPException(400, "level phải từ 1 đến 48")
    return db.level_leaderboard(con, level, limit)


@app.get("/api/leaderboard/stars")
def leaderboard_stars(limit: int = 20):
    return db.stars_leaderboard(con, limit)


@app.get("/api/progress/{name}")
def progress(name: str):
    return db.player_progress(con, name)


@app.post("/api/v2/scores")
def submit_score(score: ScoreIn, request: Request):
    _check_rate(request)
    try:
        pid = db.submit_score(con, _dump(score))
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"ok": True, "player_id": pid}


@app.get("/api/v2/leaderboard")
def board_leaderboard(board: str, limit: int = 20):
    try:
        return db.board_leaderboard(con, board, limit)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/v2/shares")
def create_share(share: ShareIn, request: Request):
    _check_rate(request)
    try:
        return {"id": db.create_share(con, share.kind, share.code)}
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/v2/shares/{sid}")
def get_share(sid: str):
    row = db.get_share(con, sid)
    if not row:
        raise HTTPException(404, "không tìm thấy mã")
    return row

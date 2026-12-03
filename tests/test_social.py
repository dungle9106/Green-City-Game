"""Server bảng xếp hạng v2, client online, phát lại ván, mã thách đấu, tham chiếu màn, bảng xếp hạng trên máy."""
import json
import os
import tempfile
import threading
import time

from helpers import BAL, LEVELS, City
from game import savegame, storage, online, replay as REPLAY, share as SHARE, run as RUN, custom as CU
from game.levels import daily_level, boss_level, sandbox_level
from game.scenarios import scenario_level
from game.bots import play
from server import db

storage.save = lambda p: None


# ------------------------------------------------------------------ server
def test_db_scores_best_per_player_and_validation():
    con = db.connect(":memory:")
    for name, st, t, sec in (("An", 2, 30, 9), ("An", 3, 40, 9), ("Bình", 3, 35, 9), ("Chi", 3, 35, 5)):
        db.submit_score(con, {"board": "boss:2", "player": name, "stars": st, "turns": t, "seconds": sec})
    rows = db.board_leaderboard(con, "boss:2")
    assert [(r["player"], r["stars"], r["turns"]) for r in rows] == [("Chi", 3, 35), ("Bình", 3, 35), ("An", 3, 40)]
    for bad in ({"board": "level:0"}, {"board": "level:49"}, {"board": "daily:20261332"}, {"board": "boss:6"},
                {"board": "scenario:Abc"}, {"board": "run", "stars": 4, "turns": 1, "seconds": 1},
                {"board": "run", "stars": 1, "turns": -1, "seconds": 1}, "không phải dict"):
        try:
            db.clean_score(bad)
            raise AssertionError("phải từ chối %r" % (bad,))
        except ValueError:
            pass
    assert db.clean_score({"board": "run", "player": "\x00An\n", "stars": 0, "turns": 1, "seconds": 1})["player"] == "An"


def test_db_run_board_orders_by_score_and_level_board_updates_stars():
    con = db.connect(":memory:")
    db.submit_score(con, {"board": "run", "player": "A", "stars": 1, "turns": 9, "seconds": 9, "score": 205})
    db.submit_score(con, {"board": "run", "player": "B", "stars": 3, "turns": 9, "seconds": 9, "score": 512})
    assert [r["player"] for r in db.board_leaderboard(con, "run")] == ["B", "A"]
    db.submit_score(con, {"board": "level:7", "player": "A", "stars": 2, "turns": 20, "seconds": 60})
    assert db.stars_leaderboard(con)[0] == {"player": "A", "stars": 2, "levels": 1}


def test_db_shares():
    con = db.connect(":memory:")
    sid = db.create_share(con, "challenge", "GCC1:abc")
    assert len(sid) == 6 and db.create_share(con, "challenge", "GCC1:abc") == sid
    assert db.get_share(con, sid.lower())["code"] == "GCC1:abc"
    for kind, code in (("virus", "GCC1:x"), ("replay", "<script>"), ("replay", "GCR1:" + "a" * (db.SHARE_MAX + 1))):
        try:
            db.create_share(con, kind, code)
            raise AssertionError("phải từ chối")
        except ValueError:
            pass
    assert db.get_share(con, "'; DROP") is None


def test_rate_limit():
    rl = db.RateLimit(3, 60)
    assert [rl.allow("1.2.3.4") for _ in range(5)] == [True, True, True, False, False]
    assert rl.allow("5.6.7.8")


def _wait(req):
    for _ in range(300):
        if req.done:
            return req
        time.sleep(0.01)
    raise AssertionError("hết giờ chờ")


def test_dev_server_end_to_end_with_game_client():
    from server import dev_server
    old_con, old_url, old_off = dev_server.con, online.API_URL, online.OFFLINE
    dev_server.con = db.connect(os.path.join(tempfile.mkdtemp(), "t.db"))   # DB tạm, không tạo file trong dự án
    dev_server.limiter = db.RateLimit(1000, 60)
    srv = dev_server.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    online.API_URL, online.OFFLINE = "http://127.0.0.1:%d" % srv.server_address[1], False
    try:
        assert _wait(online.health()).result["version"] == 2
        assert _wait(online.submit_score({"board": "daily:20261130", "player": "Lan", "stars": 3, "turns": 30,
                                          "seconds": 200.5})).ok
        assert not _wait(online.submit_score({"board": "daily:2026", "player": "x", "stars": 1, "turns": 1,
                                              "seconds": 1})).ok
        rows = _wait(online.leaderboard("daily:20261130")).result
        assert rows[0]["player"] == "Lan" and rows[0]["stars"] == 3
        sid = _wait(online.share_upload("replay", "GCR1:abcDEF_-")).result["id"]
        assert _wait(online.share_fetch(sid)).result["code"] == "GCR1:abcDEF_-"
        assert not _wait(online.share_fetch("ZZZZZ2")).ok
    finally:
        srv.shutdown()
        dev_server.con, online.API_URL, online.OFFLINE = old_con, old_url, old_off


def test_client_offline_never_blocks():
    old = online.OFFLINE
    online.OFFLINE = True
    try:
        req = online.leaderboard("run")
        assert req.done and not req.ok
    finally:
        online.OFFLINE = old


# ------------------------------------------------------------------ tham chiếu màn, thách đấu
def test_level_ref_roundtrip_for_every_kind():
    r = RUN.new_run(11)
    RUN.pick(r, "sun")
    levels = [LEVELS[0], LEVELS[47], daily_level(20261130), boss_level(3), scenario_level("zero_waste"),
              RUN.stage_level(r), CU.make_level(CU.clean(dict(CU.blank_spec("X"), id="m7")), BAL),
              sandbox_level("ven_bien", True, False, seed=4242)]
    for L in levels:
        ref = json.loads(json.dumps(SHARE.level_ref(L)))
        L2 = SHARE.level_from_ref(ref, BAL)
        assert L2 is not None, ref
        a, b = City(BAL, L), City(BAL, L2)
        for _ in range(3):
            a.step()
            b.step()
        assert a.summary_line() == b.summary_line(), SHARE.describe_ref(ref)
    for bad in ({"t": "level", "n": 99}, {"t": "daily", "d": 20261340}, {"t": "boss", "i": 7}, {"t": "scenario", "s": "x"},
                {"t": "run", "seed": 1, "stage": 9}, {"t": "nope"}, {}, None):
        assert SHARE.level_from_ref(bad, BAL) is None


def test_challenge_code_does_not_credit_progress():
    c = play(BAL, LEVELS[9], "balanced", seed=0)
    code = SHARE.challenge_code(c, "Lan", 120)
    L = SHARE.challenge_level(code, BAL)
    assert L["mode"] == "challenge" and L["challenge"]["by"] == "Lan" and L["challenge"]["stars"] == c.stars()
    assert SHARE.challenge_level("GCC1:rác", BAL) is None and SHARE.challenge_level("", BAL) is None
    c2 = City(BAL, L)
    assert c2.level["seed"] == LEVELS[9]["seed"] and SHARE.level_ref(c2.start_level) == {"t": "level", "n": 10}


def test_local_board_keeps_best_wins():
    p = storage._default()
    for st, t in ((1, 30), (3, 40), (0, 5), (3, 35)):
        storage.local_board(p, {"board": "boss:1", "player": "A", "stars": st, "turns": t, "seconds": 9})
    rows = p["boards"]["boss:1"]
    assert [(r["stars"], r["turns"]) for r in rows] == [(3, 35), (3, 40), (1, 30)]


# ------------------------------------------------------------------ phát lại
def test_replay_reproduces_games_exactly():
    for L, bot in ((LEVELS[6], "balanced"), (scenario_level("hanoi_air"), "expert")):
        c = play(BAL, L, bot, seed=2)
        data = REPLAY.from_code(REPLAY.to_code(REPLAY.build(c, "bot", 60)))
        c2, ok = REPLAY.simulate(BAL, data)
        assert ok and c2.finished == c.finished and c2.stars() == c.stars()


def test_replay_survives_save_and_resume():
    from game.bots import BalancedBot, _renew
    c = City(BAL, LEVELS[11])
    bot = BalancedBot(0)
    for _ in range(10):
        _renew(c)
        bot.act(c)
        c.step()
    c = savegame.load(BAL, json.loads(json.dumps(savegame.dump(c, 30))), LEVELS)
    while not c.finished:
        _renew(c)
        bot.act(c)
        c.step()
    assert REPLAY.simulate(BAL, REPLAY.build(c, "bot", 90))[1]


def test_replay_clean_rejects_tampering():
    c = play(BAL, LEVELS[2], "balanced", seed=0)
    d = REPLAY.build(c, "bot", 10)
    assert REPLAY.clean(dict(d, v=2)) is None
    assert REPLAY.clean(dict(d, actions=[[1, "rm -rf"]])) is None
    assert REPLAY.clean(dict(d, actions="x")) is None
    assert REPLAY.from_code("GCR1:!!!") is None
    bad = REPLAY.clean(dict(d, actions=[[0, "place", "ufo", 1, 1], [0, "up", 99, 99]]))
    city = REPLAY.make_city(BAL, bad)
    for a in bad["actions"]:
        assert REPLAY.apply(city, a) is None       # hành động vô nghĩa bị bỏ qua, không lỗi


def test_finished_game_is_stored_as_replay():
    p = storage._default()
    for i in range(REPLAY.KEEP + 3):
        REPLAY.store(p, {"v": 1, "i": i})
    assert len(p["replays"]) == REPLAY.KEEP and p["replays"][-1]["i"] == REPLAY.KEEP + 2


def test_web_request_polls_without_blocking():
    """Bản web: req.done chỉ hỏi trạng thái XMLHttpRequest, không chờ; mất mạng (status 0) là lỗi chứ không phải thành công."""
    from game import online

    class Xhr:
        readyState, status, responseText = 1, 0, ""
    for status, text, ok in ((200, '{"ok": true}', True), (0, "", False), (429, '{"detail": "chậm lại"}', False)):
        req, xhr = online.Request(), Xhr()
        req._xhr = xhr
        assert not req.done
        xhr.readyState, xhr.status, xhr.responseText = 4, status, text
        assert req.done and req.ok is ok
        assert req.result == ({"ok": True} if ok else None)
    assert req.error == "chậm lại"

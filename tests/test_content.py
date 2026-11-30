"""Màn chơi, màn trùm, thử thách ngày, lưu/tiếp tục, thành tựu, dịch, chế độ màu, lớp bản đồ, cố vấn."""
import json

from helpers import BAL, LEVELS, City, new_city
from game import savegame, i18n, access, overlays, achievements
from game.levels import BOSSES, boss_level, daily_level, sandbox_level
from game.advisor import Advisor
from game.bots import play


def test_campaign_has_48_levels_with_valid_presets():
    assert len(LEVELS) == 48
    for L in LEVELS:
        c = City(BAL, L)
        assert len(c.grid) == len(L["preset"]), "preset màn %d đặt sai chỗ" % L["id"]
        assert L["goals"] and L["turns"] > 0 and L["star_turns"] < L["turns"]


def test_boss_levels_presets_fit():
    for i, B in enumerate(BOSSES):
        L = boss_level(i)
        c = City(BAL, L)
        assert len(c.grid) == len(B["preset"]), B["name"]
        assert L["mode"] == "boss" and c.events.disaster_mult == B.get("disaster_mult", 1.0)


def test_daily_is_deterministic_and_varies():
    assert daily_level(20261121) == daily_level(20261121)
    days = {daily_level(20261100 + d)["rule_id"] for d in range(1, 29)}
    assert len(days) >= 3, "luật thử thách phải thay đổi theo ngày"


def test_save_load_roundtrip_is_exact():
    for L in (LEVELS[29], sandbox_level("ngap_man"), boss_level(2)):
        a = new_city(level=L, turns=12)
        a.leaf += 50
        a.research.start(a, "native_tree")
        b = savegame.load(BAL, json.loads(json.dumps(savegame.dump(a, 10))), LEVELS)
        assert b is not None
        for _ in range(12):
            if a.finished:
                break
            a.step()
            b.step()
            assert a.summary_line() == b.summary_line()
            assert a.events.active == b.events.active


def test_broken_save_is_rejected():
    assert savegame.load(BAL, {"v": 999}, LEVELS) is None
    assert savegame.load(BAL, {"v": savegame.VERSION, "level_id": 1}, LEVELS) is None


def test_achievements_unique_and_counted():
    ids = [a[0] for a in achievements.ACHIEVEMENTS]
    assert len(ids) == len(set(ids)) == 38


def test_translation_exact_patterns_and_fallback():
    i18n.set_lang("en")
    try:
        assert i18n.tr("Dân số ≥ 840") == "Population ≥ 840"
        assert i18n.tr("◆ Có ≥ 3 khu văn phòng") == "◆ ≥ 3 office blocks"
        assert i18n.tr("Màn 20 • Lượt 15/48") == "Level 20 • Turn 15/48"
        assert i18n.tr("Một câu chưa có bản dịch") == "Một câu chưa có bản dịch"
    finally:
        i18n.set_lang("vi")
    assert i18n.tr("Dân số ≥ 840") == "Dân số ≥ 840"


def test_every_building_name_is_translated():
    i18n.set_lang("en")
    try:
        for k, d in BAL["buildings"].items():
            assert i18n.tr(d["name"]) != d["name"], k
    finally:
        i18n.set_lang("vi")


def test_colorblind_mapping():
    access.set_colorblind(True)
    try:
        g, r = access.cb((60, 170, 60)), access.cb((214, 60, 52))
        assert g[2] > g[1], "xanh lá → xanh dương"
        assert r[1] > 100 and r[2] < 60, "đỏ → cam"
        assert access.cb((40, 90, 40)) == (40, 90, 40), "chữ xanh nhạt giữ nguyên"
    finally:
        access.set_colorblind(False)
    assert access.cb((60, 170, 60)) == (60, 170, 60)


def test_overlays_only_color_owned_land():
    c = new_city(20, turns=12)
    for mode, _name in overlays.LAYERS:
        tiles = overlays.compute(c, mode)
        assert all(t in c.owned and t not in c.roads for t in tiles), mode
        assert all(len(col) == 4 and all(0 <= v <= 255 for v in col) for col in tiles.values()), mode
        t = next(iter(tiles), None)
        if t:
            assert overlays.describe(c, mode, t)


def test_advisor_does_not_repeat_immediately():
    c = new_city(35, turns=4)
    a = Advisor()
    said = []
    for _ in range(20):
        c.step()
        item = a.pick(c)
        if item:
            said.append((c.turn, item[0]))
    turns = [t for t, _ in said]
    assert all(b - a_ >= 3 for a_, b in zip(turns, turns[1:])), said


def test_expert_bot_uses_new_content():
    c = play(BAL, LEVELS[33], "expert", seed=1)
    assert c.stats.get("tech", 0) >= 1, "bot chuyên gia phải biết nghiên cứu"
    assert c.finished in ("win", "lose")


def test_balanced_bot_wins_first_levels():
    for n in (1, 2, 3):
        assert play(BAL, LEVELS[n - 1], "balanced", seed=0).finished == "win", "màn %d" % n

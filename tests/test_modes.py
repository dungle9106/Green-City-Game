"""Kịch bản giáo dục, Net Zero 2050, Hành trình ngẫu nhiên, trình tạo màn (bản thiết kế, mã chia sẻ, file)."""
import json
import os
import tempfile

from helpers import BAL, LEVELS, City, new_city
from game import savegame, storage, scenarios as SC, netzero as NZ, run as RUN, custom as CU
from game.bots import play

storage.save = lambda p: None         # không ghi đè save_data.json thật


def _profile():
    return storage._default()


# ------------------------------------------------------------------ kịch bản
def test_scenarios_presets_fit_and_have_facts():
    assert len(SC.SCENARIOS) == 6
    for S in SC.SCENARIOS:
        L = SC.scenario_level(S["id"])
        c = City(BAL, L)
        assert len(c.grid) == len(S["preset"]), S["id"]
        assert len(S["facts"]) >= 3 and L["star_turns"] < L["turns"]
        for key, op, val, label in L["goals"]:
            c.stat(key)      # mọi chỉ số mục tiêu đều tính được


def test_fact_schedule_cycles():
    L = SC.scenario_level("hanoi_air")
    shown = [SC.fact_for(L, t) for t in range(1, 6 * SC.FACT_EVERY + 1)]
    facts = [f for f in shown if f]
    assert len(facts) == 6 and facts[0] == L["facts"][0] and set(facts) == set(L["facts"])
    assert SC.fact_for(LEVELS[0], 8) is None


def test_scenario_bonus_only_first_win():
    p = _profile()
    c = play(BAL, SC.scenario_level("saigon_flood"), "balanced", seed=0)
    assert c.finished == "win"
    assert storage.record_scenario(p, c, 100)[1] == storage.SCENARIO_BONUS
    assert storage.record_scenario(p, c, 90)[1] == 0
    assert p["scenario"]["saigon_flood"]["stars"] == c.stars()


# ------------------------------------------------------------------ Net Zero 2050
def test_go_endless_keeps_city_and_never_ends():
    c = play(BAL, LEVELS[3], "balanced", seed=0)
    assert c.finished == "win"
    pop, n = c.pop, len(c.grid)
    NZ.go_endless(c)
    assert c.free and c.finished is None and c.level["mode"] == "endless" and len(c.grid) == n
    for _ in range(NZ.YEAR_TURNS * 26):
        c.step()
    assert c.finished is None and c.netzero.finished
    assert c.netzero.year(c) > NZ.END_YEAR
    assert len(c.netzero.done) + len(c.netzero.missed) == len(NZ.MILESTONES)
    assert pop > 0


def test_milestone_done_or_missed():
    c = new_city(20, turns=5)
    nz = NZ.NetZero(c.turn)
    c.netzero = nz
    c.stat = lambda key: {"renew_share": 60, "aqi": 40}.get(key, 0)   # đạt cột mốc 2030 ngay
    nz.step(c)
    assert "m2030" in nz.done
    c.turn += NZ.YEAR_TURNS * 20         # năm 2046: cột mốc 2035–2045 quá hạn
    c.stat = lambda key: 0
    nz.step(c)
    assert {"m2035", "m2040"} <= set(nz.missed)


def test_endless_save_load_roundtrip():
    c = play(BAL, LEVELS[3], "balanced", seed=1)
    NZ.go_endless(c)
    for _ in range(6):
        c.step()
    d = json.loads(json.dumps(savegame.dump(c, 50)))
    b = savegame.load(BAL, d, LEVELS)
    assert b is not None and b.free and b.netzero.to_dict() == c.netzero.to_dict()
    for _ in range(4):
        c.step()
        b.step()
        assert c.summary_line() == b.summary_line()


# ------------------------------------------------------------------ Hành trình ngẫu nhiên
def test_run_choices_are_deterministic_two_boons_one_deal():
    r = RUN.new_run(42)
    a, b = RUN.choices(r), RUN.choices(dict(r))
    assert a == b and len(set(a)) == 3
    assert [RUN.CARDS[x][1] for x in a].count("deal") == 1


def test_run_cards_change_the_stage_and_the_city():
    r = RUN.new_run(7)
    L0 = RUN.stage_level(r)
    RUN.pick(r, "fund")
    RUN.pick(r, "wind")
    RUN.pick(r, "dry")
    L = RUN.stage_level(r)
    assert L["money"] == int(L0["money"] * 1.25) and L["base_id"] == L0["base_id"]
    c = City(BAL, L)
    assert abs(c.perk("wind_eff") - 0.2) < 1e-9 and abs(c.perk("solar_eff") - 0.3) < 1e-9
    assert abs(c.land_mod("water") - BAL["lands"][L["land"]]["mods"].get("water", 1.0) * 0.7) < 1e-9


def test_run_progress_and_rewards():
    p = _profile()
    p["run"] = RUN.new_run(5)
    for k in range(RUN.STAGES):
        RUN.pick(p["run"], RUN.choices(p["run"])[0])
        c = City(BAL, RUN.stage_level(p["run"]))
        c.finished, c.turn = "win", 5            # giả lập thắng nhanh
        rec, bonus = storage.record_run_stage(p, c, 60)
        assert bonus == (RUN.RUN_BONUS if k == RUN.STAGES - 1 else 0)
    assert p["run"]["won"] and p["run_best"]["stages"] == RUN.STAGES and p["runs_won"] == 1
    p["run"] = RUN.new_run(6)
    c = City(BAL, RUN.stage_level(p["run"]))
    c.finished = "lose"
    assert storage.record_run_stage(p, c, 60)[1] == 0 and p["run"]["over"] and not p["run"]["won"]


# ------------------------------------------------------------------ màn tự tạo
def test_custom_clean_rejects_junk_and_clamps():
    assert CU.clean("not a dict") is None
    s = CU.clean({"name": "x" * 99, "size": 13, "money": -5, "land": "mars", "turns": 9999,
                  "preset": [["house", 0, 0, 9], ["house", 99, 0, 0], ["park", 3, 0, 0]],
                  "goals": [["pop", 10 ** 9], ["pop", 5], ["hack", 1]]})
    assert len(s["name"]) == 30 and s["size"] == 12 and s["money"] == 1000 and s["land"] == "dong_bang"
    assert s["turns"] == 300 and s["preset"] == [["park", 3, 0, 0]]
    assert s["goals"] == [["pop", CU.GOAL_TYPES["pop"][5]]]


def test_custom_level_drops_bad_presets_and_plays():
    spec = CU.clean(dict(CU.blank_spec(), preset=[["house", 0, 0, 0], ["mall", 0, 0, 0], ["house", 2, 0, 0],
                                                  ["factory", 9, 9, 0], ["ufo", 3, 3, 0]]))
    L = CU.make_level(spec, BAL)
    assert [p[0] for p in L["preset"]] == ["house", "factory"]
    c = City(BAL, L)
    assert len(c.grid) == 2 and c.level["mode"] == "custom"
    assert play(BAL, L, "balanced", seed=0).finished in ("win", "lose")


def test_share_code_roundtrip_and_garbage():
    spec = CU.clean(dict(CU.blank_spec("Sông Hồng"), preset=[["house", 0, 0, 1]], goals=[["aqi", 50], ["eco", 80]]))
    code = CU.to_code(spec)
    assert code.startswith(CU.CODE_PREFIX) and CU.from_code(code) == spec
    for bad in ("", "GC1:@@@", "hello", CU.CODE_PREFIX + "AAAA"):
        assert CU.from_code(bad) is None


def test_custom_save_delete_and_folder_import():
    tmp = tempfile.mkdtemp()
    old = CU.FOLDER
    CU.FOLDER = tmp
    try:
        p = _profile()
        sp = CU.save_spec(p, CU.blank_spec("A"))
        assert sp["id"] and os.path.exists(os.path.join(tmp, sp["id"] + ".json"))
        sp["name"] = "B"
        CU.save_spec(p, sp)
        assert [s["name"] for s in CU.all_specs(p)] == ["B"]
        with open(os.path.join(tmp, "ban_be.json"), "w", encoding="utf-8") as f:
            json.dump(CU.blank_spec("Của bạn"), f)
        with open(os.path.join(tmp, "hong.json"), "w", encoding="utf-8") as f:
            f.write("{không phải json")
        assert CU.import_folder(p) == 1 and CU.import_folder(p) == 0
        got = CU.import_code(p, CU.to_code(sp))
        assert got["id"] != sp["id"] and len(CU.all_specs(p)) == 3
        CU.delete_spec(p, sp["id"])
        assert not os.path.exists(os.path.join(tmp, sp["id"] + ".json")) and len(CU.all_specs(p)) == 2
    finally:
        CU.FOLDER = old


def test_new_mode_levels_survive_save_and_load():
    r = RUN.new_run(3)
    RUN.pick(r, "wind")
    for L in (SC.scenario_level("zero_waste"), RUN.stage_level(r), CU.make_level(CU.clean(CU.blank_spec()), BAL)):
        a = City(BAL, L)
        for _ in range(3):
            a.step()
        b = savegame.load(BAL, json.loads(json.dumps(savegame.dump(a, 5))), LEVELS)
        assert b is not None and b.level["mode"] == L["mode"]
        assert abs(b.perk("wind_eff") - a.perk("wind_eff")) < 1e-9
        a.step()
        b.step()
        assert a.summary_line() == b.summary_line()

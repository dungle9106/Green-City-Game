"""Sự kiện, nghiên cứu, chính sách, nâng cấp sao, lưu trữ, cố vấn, bot dùng nâng cấp sao."""
import json
import os
import tempfile

from helpers import BAL, LEVELS, City, new_city, rich, REAL_SAVE, REAL_LOAD
from game import storage, perks as PERKS, events as EV, advisor, bots
from game.levels import boss_level, daily_level, sandbox_level

_real_save, _real_load = REAL_SAVE, REAL_LOAD


# ------------------------------------------------------------------ sự kiện
def _force(city, monkey_rolls):
    """Cho EventManager dùng chuỗi số ngẫu nhiên định sẵn."""
    vals = iter(monkey_rolls)
    city.events.rng.random = lambda: next(vals)


def test_smog_needs_high_aqi_and_ends_when_air_clears():
    c = new_city(20)
    c.co2 = 300
    c.recompute()
    assert c.aqi >= BAL["events"]["smog"]["aqi_high"]
    _force(c, [0.0, 1, 1, 1, 1])
    assert "smog" in c.events.step(c) and c.events.is_active("smog")
    assert c.events.eco_mod() < 0 and c.events.happy_mod() < 0
    c.co2 = 0
    c.recompute()
    _force(c, [1] * 5)
    c.events.step(c)
    assert not c.events.is_active("smog") and c.stats["smog_survived"] == 1


def test_leak_pay_or_ignore():
    for pay in (True, False):
        c = rich(City(BAL, LEVELS[13]))         # màn 14 có sẵn nhà máy hóa chất
        assert c.count("factory")
        _force(c, [1, 1, 0.0, 1, 1])
        co2, waste = c.co2, c.waste
        assert "leak" in c.events.step(c)
        assert c.co2 == co2 + BAL["events"]["leak"]["co2"] and c.events.pending_decision["id"] == "leak"
        m = c.money
        c.resolve_event(pay)
        assert c.events.pending_decision is None
        if pay:
            assert c.money == m - BAL["events"]["leak"]["fix_cost"] and c.stats["leak_fixed"] == 1
        else:
            assert c.money == m and c.events.is_active("leak_ignored")
        assert c.actions[-1][1] == "ev"


def test_disasters_follow_land_and_level():
    cfg = BAL["events"]
    for land in ("dong_bang", "ven_bien", "ngap_man", "cao_nguyen", "thung_lung", "kho_han"):
        L = dict(LEVELS[20], land=land)
        ev = EV.EventManager(cfg, 1, L)
        expect = {k for k in ("flood", "drought", "storm") if land in cfg[k]["lands"]}
        assert set(ev.disasters) == expect, land
    assert EV.EventManager(cfg, 1, dict(LEVELS[1], land="ven_bien")).disasters == []   # trước màn 5: chưa có
    assert EV.EventManager(cfg, 1, sandbox_level("ven_bien", disasters=False)).disasters == []


def test_events_are_deterministic_per_seed():
    def run(seed):
        c = City(BAL, LEVELS[25], seed=seed)
        out = []
        for _ in range(40):
            out += c.events.step(c)
            if c.events.pending_decision:
                c.resolve_event(False)
        return out
    assert run(5) == run(5)
    assert any(run(s) != run(5) for s in (6, 7, 8))


def test_flood_resolution():
    c = rich(City(BAL, boss_level(1)))
    c.events.pending_decision = {"id": "flood", "cost": 500}
    m = c.money
    c.resolve_event(True)
    assert c.money == m - 500 and c.stats.get("flood_fixed", 0) == 1
    c.events.pending_decision = {"id": "flood", "cost": 500}
    cond = sum(b.cond for b in c.grid.values())
    c.resolve_event(False)
    assert sum(b.cond for b in c.grid.values()) < cond


# ------------------------------------------------------------------ nghiên cứu
def test_research_prerequisites_cost_and_effect():
    c = rich(new_city(20))
    res = c.research
    assert res.state("smart_home") == "locked"
    assert not c.start_research("smart_home")[0]
    cost = res.cost(c, "battery2")
    leaf = c.leaf
    assert c.start_research("battery2")[0] and c.leaf == leaf - cost
    assert not c.start_research("recycled")[0], "mỗi lúc chỉ một đề tài"
    for _ in range(BAL["tech"]["battery2"]["turns"]):
        c.step()
    assert res.has("battery2") and res.state("smart_home") == "ready"
    c2 = City(BAL, LEVELS[19], perks={"research_discount": 3})
    assert res.cost(c2, "battery2") < cost


def test_research_locked_before_its_level():
    c = rich(new_city(1))
    assert not c.unlocked("tech") and not c.start_research("battery2")[0]


# ------------------------------------------------------------------ chính sách
def test_policy_delay_reforest_stacking_and_upkeep():
    c = rich(new_city(20))
    delay = BAL["policies"]["ebus"]["delay"]
    assert c.toggle_policy("ebus")[0]
    assert not c.policies.is_active("ebus") and c.policies.status("ebus").startswith("chờ")
    for _ in range(delay):
        c.step()
    assert c.policies.is_active("ebus") and c.policies.upkeep() == BAL["policies"]["ebus"]["upkeep"]
    c.toggle_policy("ebus")
    assert not c.policies.is_on("ebus") and c.policies.upkeep() == 0
    c.toggle_policy("reforest")
    c.toggle_policy("reforest")
    assert len(c.policies.programs) == 2 and c.policies.reforest_effect() == (0.0, 0.0)
    for _ in range(BAL["policies"]["reforest"]["delay"]):
        c.policies.step()
    eco, absorb = c.policies.reforest_effect()
    assert eco == 2 * BAL["policies"]["reforest"]["eco"] and absorb == 2 * BAL["policies"]["reforest"]["absorb"]


def test_policy_locked_or_unaffordable():
    c = new_city(1)
    assert not c.toggle_policy("carbon_tax")[0]
    c = new_city(20)
    c.money = 0
    assert not c.toggle_policy("ebus")[0]


# ------------------------------------------------------------------ nâng cấp sao
def test_perks_buy_limits_and_reset():
    p = storage._default()
    p["levels"] = {"1": {"stars": 3}, "2": {"stars": 3}}
    p["bonus_stars"] = 2
    assert PERKS.stars_free(BAL, p) == 8
    assert PERKS.buy(BAL, p, "rent_bonus") and PERKS.buy(BAL, p, "rent_bonus")
    assert PERKS.stars_free(BAL, p) == 8 - sum(BAL["perks"]["rent_bonus"]["costs"][:2])
    assert not PERKS.buy(BAL, p, "rent_bonus"), "bậc 3 cần nhiều sao hơn số còn lại"
    vals = PERKS.perk_values(BAL, p["perks"])
    assert vals == {"rent_bonus": BAL["perks"]["rent_bonus"]["values"][1]}
    assert PERKS.perk_values(BAL, {"rent_bonus": "hack", "nope": 3, "start_money": 0}) == {}
    PERKS.reset(p)
    assert PERKS.stars_free(BAL, p) == 8
    assert "%" in PERKS.describe(BAL, "rent_bonus", 1) or "+" in PERKS.describe(BAL, "rent_bonus", 1)


def test_perks_change_the_city():
    base = City(BAL, LEVELS[9])
    boosted = City(BAL, LEVELS[9], perks={"start_money": 3, "wind_eff": 3})
    assert boosted.money == base.money + BAL["perks"]["start_money"]["values"][2]
    assert boosted.energy_of("windmill") > base.energy_of("windmill")


def test_bot_perk_plan_spends_within_budget():
    for budget in (0, 5, 20, 80, 500):
        owned = bots.perk_plan(BAL, budget)
        spent = sum(sum(BAL["perks"][k]["costs"][:t]) for k, t in owned.items())
        assert spent <= budget
        assert all(1 <= t <= len(BAL["perks"][k]["values"]) for k, t in owned.items())
    assert len(bots.perk_plan(BAL, 500)) == len(BAL["perks"])


# ------------------------------------------------------------------ lưu trữ
def test_storage_fixes_mangled_vietnamese_from_web():
    good = "Thị trưởng – Chế độ Tự do"
    once = good.encode("utf-8").decode("latin-1")            # "Thá»\x8b trÆ°á»\x9fng…" như trên bản web cũ
    twice = once.encode("utf-8").decode("latin-1")
    assert storage.fix_text(once) == good and storage.fix_text(twice) == good
    for s in (good, "café", "Minh An", "", "50% • lượt 11"):   # chuỗi đúng giữ nguyên
        assert storage.fix_text(s) == s
    data = {"name": once, "resume": {"mode": [twice, 3]}, once: True}
    assert storage.fix_text(data) == {"name": good, "resume": {"mode": [good, 3]}, good: True}
    assert json.dumps({"name": good}, ensure_ascii=True).isascii()   # dạng ghi vào localStorage


def test_storage_file_roundtrip_and_results():
    tmp = os.path.join(tempfile.mkdtemp(), "save.json")
    old = storage.SAVE_PATH
    storage.SAVE_PATH = tmp
    try:
        storage.save = _real_save
        storage.load = _real_load
        p = storage.load()
        assert p["name"] and p["levels"] == {}
        c = new_city(4, turns=40)
        c.finished = "win"
        rec = storage.record_result(p, c, 99.5)
        assert rec["board"] == "level:4" and p["levels"]["4"]["stars"] == c.stars()
        assert json.load(open(tmp, encoding="utf-8"))["levels"]["4"]["stars"] == c.stars()
        with open(tmp, "w", encoding="utf-8") as f:
            f.write("{hỏng")
        assert storage.load()["levels"] == {}          # file hỏng: về hồ sơ mặc định, không văng
    finally:
        storage.SAVE_PATH = old
        storage.save = lambda p: None


def test_daily_record_bonus_once_and_streak():
    storage.save = lambda p: None
    p = storage._default()
    for day in (20261128, 20261129, 20261130):
        L = daily_level(day)
        c = City(BAL, L)
        c.finished, c.turn = "win", 5
        rec, bonus = storage.record_daily(p, c, 30)
        assert bonus == storage.DAILY_BONUS and rec["board"] == "daily:%d" % day
        assert storage.record_daily(p, c, 30)[1] == 0
    assert storage.daily_streak(p, 20261130) == 3
    assert storage.daily_streak(p, 20261201) == 3     # hôm nay chưa chơi: vẫn tính chuỗi tới hôm qua
    assert storage.daily_streak(p, 20261203) == 0


def test_boss_record():
    storage.save = lambda p: None
    p = storage._default()
    c = City(BAL, boss_level(2))
    c.finished, c.turn = "win", 10
    rec, bonus = storage.record_boss(p, c, 50)
    assert bonus == storage.BOSS_BONUS and rec["board"] == "boss:2" and p["boss"]["2"]["stars"] >= 1


# ------------------------------------------------------------------ cố vấn
def _ids(c):
    c.recompute()
    return {a[0] for a in advisor.advise(c)}


def test_advisor_reacts_to_problems():
    c = new_city(25, turns=10)
    c.demand, c.supply = 100, 10
    assert "power" in {a[0] for a in advisor.advise(c)}
    c = new_city(25, turns=10)
    c.money, c.net_income = 100, -50
    assert "money" in {a[0] for a in advisor.advise(c)}
    c = new_city(25, turns=10)
    c.co2 = 400
    assert "aqi" in _ids(c)
    c = new_city(25, turns=10)
    c.waste = 300
    assert "waste" in _ids(c)
    c = new_city(25, turns=8)
    c.turn = c.level["turns"] - 2
    assert "time" in _ids(c)


def test_advisor_cooldown():
    c = new_city(25, turns=10)
    a = advisor.Advisor()
    first = a.pick(c)
    assert first is not None and a.pick(c) is None, "phải chờ vài lượt mới nhắc tiếp"
    c.turn += advisor.GAP
    second = a.pick(c)
    assert second is None or second[0] != first[0] or advisor.COOLDOWN[first[1]] <= advisor.GAP


def test_expectations_raise_campaign_goals_with_upgrades():
    from game.city import expectations
    L = LEVELS[30]
    assert City(BAL, L).level is L or City(BAL, L).level.get("expect") is None      # chưa nâng cấp: giữ nguyên
    big = {k: 3 for k in BAL["perks"]}
    c = City(BAL, L, perks=big)
    k = c.level["expect"]
    assert k == BAL["expectations"]["max"]
    for (key, op, v0, _l0), (_k, _o, v1, l1) in zip(L["goals"], c.level["goals"]):
        if key in BAL["expectations"]["keys"] and op == ">=":
            assert v1 > v0 and str(v1) in l1
        else:
            assert v1 == v0
    assert expectations(BAL, c.level, big) is c.level                  # không áp hai lần
    assert expectations(BAL, boss_level(0), big)["goals"] == boss_level(0)["goals"]   # chế độ đặc biệt: không áp
    assert LEVELS[30]["goals"] == L["goals"] and "expect" not in LEVELS[30]           # không sửa màn gốc
    small = City(BAL, L, perks={"rent_bonus": 1}).level["expect"]
    assert 0 < small < k


def test_expectations_survive_save_load_and_replay():
    import json as _json
    from game import savegame, replay
    from game.bots import BalancedBot, _renew
    perks = {"rent_bonus": 2, "wind_eff": 1}
    c = City(BAL, LEVELS[14], perks=perks)
    bot = BalancedBot(0)
    for _ in range(6):
        _renew(c)
        bot.act(c)
        c.step()
    b = savegame.load(BAL, _json.loads(_json.dumps(savegame.dump(c, 9))), LEVELS, perks)
    assert b.level["goals"] == c.level["goals"]
    while not c.finished:
        _renew(c)
        bot.act(c)
        c.step()
    assert replay.simulate(BAL, replay.build(c, "bot", 10))[1]

"""Thuế, việc làm, dịch vụ công (cứu hỏa, an ninh, y tế), tiếng ồn, ô nhiễm nước, giao thương, hộ dân có tên."""
import json

from helpers import BAL, LEVELS, City, new_city, rich
from game import savegame
from game.society import SVC_BIT, resident


def _homes(c):
    return [b for b in c.grid.values() if c.B[b.kind]["cat"] == "res" and c.B[b.kind]["pop"] > 0]


def test_default_tax_changes_nothing_and_tax_trades_money_for_happiness():
    c = new_city(20, turns=12)
    inc, happy = c.net_income, c.happy
    assert all(v == BAL["taxes"]["default"] for v in c.society.tax.values())
    assert c.set_tax("res", 18)
    assert c.net_income > inc and c.happy < happy
    assert c.set_tax("res", 2)
    assert c.net_income < inc and c.happy > happy
    assert not c.set_tax("res", 99) or c.society.tax["res"] == BAL["taxes"]["max"]
    c.set_tax("res", -5)
    assert c.society.tax["res"] == BAL["taxes"]["min"]


def test_hospital_covers_homes_and_removes_the_penalty():
    c = rich(new_city(30, turns=20))
    c.pop = max(c.pop, BAL["services"]["health"]["min_pop"] * 2.5)
    c.recompute()
    soc = c.society
    assert soc.need["health"] == 1.0
    before_cov, before_pen = soc.coverage["health"], soc.service_happy()
    # đặt bệnh viện ở chỗ phủ được nhiều nhà nhất
    best = max(c.lots("hospital"), key=lambda p: sum(1 for h in _homes(c) if not h.svc & SVC_BIT["health"]
                                                       and abs(h.x - p[0]) <= 5 and abs(h.y - p[1]) <= 5))
    assert c.place("hospital", *best)[0]
    assert soc.coverage["health"] > before_cov
    assert soc.service_happy() < before_pen


def test_services_not_needed_in_small_towns_or_before_unlock():
    c = new_city(1)
    c.recompute()
    assert all(v == 0 for v in c.society.need.values())
    assert c.happy_parts["Thiếu y tế & an ninh"] == 0


def test_jobs_unemployment_and_labor_shortage():
    c = rich(new_city(20, turns=8))
    soc = c.society
    c.pop = 900.0
    c.recompute()
    u0 = soc.unemployment
    assert u0 > 0
    for _ in range(3):
        if c.lots("office"):
            c.place("office", *c.lots("office")[0])
    assert soc.unemployment < u0, "văn phòng tạo việc làm"
    c.pop = 10.0
    c.recompute()
    assert soc.labor_fill < 1 and soc.labor_mult() < 1, "ít dân thì doanh nghiệp thiếu người làm"


def test_noise_lowers_rent_and_greenery_softens_it():
    c = rich(new_city(20, turns=4))
    h = next(b for b in _homes(c) if not b.abandoned)
    c.recompute()
    clean = c.society.noise_rent(c, h)
    h.noise = 6.0
    assert c.society.noise_rent(c, h) < clean
    assert c.society.noise_at(c, h) >= 6.0
    # rừng làm dịu tiếng ồn quanh mình
    c.blueprints.add("forest")
    lot = c.lots("forest")[0]
    assert c.place("forest", *lot)[0]
    f = c.grid[lot]
    near = [b for b in c.neighbors(f.x, f.y, 2, f.w, f.h)]
    assert all(b.noise <= 0 for b in near if not c.B[b.kind].get("noise"))


def test_factories_pollute_water_and_water_plants_clean_it():
    L = LEVELS[13]          # màn 14: thị trấn ô nhiễm có sẵn nhà máy
    c = rich(City(BAL, L))
    c.recompute()
    assert c.society.water_pollution > 0
    raw = c.water_supply
    for _ in range(2):
        lots = c.lots("water_plant")
        if lots:
            c.unlocked = lambda k: True     # bỏ qua bản vẽ để thử
            c.place("water_plant", *lots[0])
    assert c.society.water_pollution < 1e-9 or c.water_supply > raw


def test_trade_exports_spare_power_and_trades_materials():
    c = rich(new_city(20, turns=15))
    for _ in range(4):
        if c.lots("windmill"):
            c.place("windmill", *c.lots("windmill")[0])
    assert c.supply > c.demand
    inc = c.net_income
    assert c.toggle_export("power")[0]
    assert c.society.trade_income > 0 and c.net_income > inc
    m, mat = c.money, c.mat
    assert c.trade_mat(True)[0] and c.mat == mat - BAL["trade"]["lot"] and c.money > m
    assert c.trade_mat(False)[0] and c.mat == mat


def test_trade_locked_in_first_levels():
    c = new_city(1)
    assert not c.toggle_export("power")[0]
    assert not c.trade_mat(True)[0]


def test_fires_are_deterministic_and_fire_stations_reduce_damage():
    base = BAL["services"]["fire"]["chance"]

    def burn(with_station):
        c = rich(new_city(30, turns=10))
        c.pop = 2000.0
        if with_station:
            from game.bots import _service_gain
            for _ in range(3):
                lots = c.lots("fire_station")
                c.place("fire_station", *max(lots, key=lambda q: _service_gain(c, "fire_station", q)))
            c.recompute()
            assert c.society.coverage["fire"] > 0.5
        c.recompute()
        c.society.S["fire"]["chance"] = 0.2          # cháy thường xuyên để thấy rõ khác biệt
        total = 0.0
        try:
            for _ in range(6):
                before = {id(b): b.cond for b in c.grid.values()}
                c.recompute()
                c.society.fires(c)
                total += sum(before[id(b)] - b.cond for b in c.grid.values() if id(b) in before)
        finally:
            c.society.S["fire"]["chance"] = base     # S là chính BAL["services"]: phải trả lại giá trị gốc
        return total
    assert burn(False) == burn(False)
    assert burn(True) < burn(False)


def test_society_survives_save_and_load():
    a = new_city(20, turns=10)
    a.set_tax("com", 14)
    a.society.export["water"] = True
    a.recompute()
    b = savegame.load(BAL, json.loads(json.dumps(savegame.dump(a, 5))), LEVELS)
    assert b.society.tax == a.society.tax and b.society.export == a.society.export
    for _ in range(6):
        a.step()
        b.step()
        assert a.summary_line() == b.summary_line()


def test_old_balance_without_society_sections_still_works():
    import copy
    old = copy.deepcopy(BAL)
    for k in ("taxes", "jobs", "services", "noise", "water_pollution", "trade"):
        old.pop(k)
    c = City(old, LEVELS[19])
    for _ in range(5):
        c.step()
    assert c.society.unemployment == 0 and c.society.trade_income == 0
    assert not c.set_tax("res", 15)


def test_resident_is_stable_and_reflects_city():
    c = new_city(25, turns=12)
    h = _homes(c)[0]
    a, b = resident(c, h), resident(c, h)
    assert a == b and a["name"].startswith("Gia đình ")
    c.demand, c.supply = 50, 10        # cúp điện thì gia đình than phiền
    assert "điện" in resident(c, h)["thought"]



# ------------------------------------------------------------------ công trình bộ mở rộng
NEW_KINDS = ["townhouse", "eco_village", "library", "farmers_market", "hotel", "community_garden", "fountain", "pond",
             "hydro", "biomass", "textile", "tech_park", "compost", "incinerator", "rain_tank", "bike_station", "clinic"]


def test_new_buildings_unlock_place_and_draw():
    from game.levels import unlocked_for
    from game.config import CATEGORIES
    from game import art
    assert all(k in unlocked_for(48) for k in NEW_KINDS)
    for kind in NEW_KINDS:
        c = rich(City(BAL, dict(LEVELS[47], unlocked=unlocked_for(48))))
        c.blueprints.add(kind)
        lot = c.lots(kind)[0]
        assert c.place(kind, *lot)[0], kind
        assert c.B[kind]["cat"] in dict(CATEGORIES)
        art.paint_building(kind, 0)
    for cat, _name in CATEGORIES:       # thẻ công trình của mỗi nhóm vừa một hàng màn hình
        assert 84 + 136 * (sum(1 for d in BAL["buildings"].values() if d["cat"] == cat) + 1) <= 1280, cat


def _city_with(kind, land="dong_bang", level=30):
    from game.levels import unlocked_for
    c = rich(City(BAL, dict(LEVELS[level - 1], land=land, unlocked=unlocked_for(48))))
    c.blueprints.add(kind)
    return c


def test_hydro_depends_on_land():
    vals = {land: _city_with("hydro", land).energy_of("hydro") for land in ("dong_bang", "thung_lung", "kho_han")}
    assert vals["thung_lung"] > vals["dong_bang"] > vals["kho_han"]


def test_clinic_gives_small_health_coverage():
    c = _city_with("clinic")
    c.blueprints.add("house")
    for lot in c.lots("house")[:6]:            # tự xây một khu dân cư (chưa có bệnh viện)
        c.place("house", *lot)
    c.pop = 1500.0
    c.recompute()
    before = c.society.coverage["health"]
    from game.bots import _service_gain
    lot = max(c.lots("clinic"), key=lambda q: _service_gain(c, "clinic", q))
    assert c.place("clinic", *lot)[0]
    assert c.society.coverage["health"] > before
    assert c.society.svc_radius("clinic") < c.society.svc_radius("hospital")
    assert c.society.service_of("clinic") == "health" and c.society.service_of("house") is None


def test_incinerator_and_bike_station_effects():
    c = _city_with("incinerator")
    c.recompute()
    proc, sup, ren = c.waste_proc, c.supply, c.renew_supply
    assert c.place("incinerator", *c.lots("incinerator")[0])[0]
    assert c.waste_proc > proc + 30 and c.supply > sup and c.renew_supply == ren   # điện từ rác không tính là tái tạo
    c = _city_with("bike_station")
    c.recompute()
    cap = c.transit_cap
    assert c.place("bike_station", *c.lots("bike_station")[0])[0]
    assert c.transit_cap > cap

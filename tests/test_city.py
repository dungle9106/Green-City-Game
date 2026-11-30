"""Lõi mô phỏng: xây, nâng cấp, phá, hoàn tác, xem trước, mở rộng đất, nước, giao thông, nghiên cứu."""
from helpers import BAL, LEVELS, City, new_city, rich, snapshot


def test_place_costs_money_and_materials():
    c = rich(new_city(1))
    lot = c.lots("house")[0]
    m0, mat0 = c.money, c.mat
    ok, why = c.place("house", *lot)
    assert ok, why
    assert c.money == m0 - c.cost_of("house")
    assert c.mat == mat0 - c.mat_of("house")
    assert c.occ[lot].kind == "house"


def test_cannot_place_on_road_unowned_or_occupied():
    c = rich(new_city(1))
    road = next(iter(c.roads & c.owned))
    assert not c.can_place("house", *road)[0]
    wild = next(t for t in c.lots() + [(0, 0)] if t not in c.owned) if c.margin else None
    if wild:
        assert not c.can_place("house", *wild)[0]
    lot = c.lots("house")[0]
    c.place("house", *lot)
    assert not c.can_place("house", *lot)[0]


def test_upgrade_and_demolish_refund():
    c = rich(new_city(10))
    c.place("house", *c.lots("house")[0])
    b = next(b for b in c.grid.values() if b.kind == "house")
    assert c.upgrade(b)[0] and b.level == 1
    m0 = c.money
    c.demolish(b)
    assert (b.x, b.y) not in c.grid
    assert c.money == m0 + c.B["house"]["cost"] * c.E["demolish_refund"]


def test_undo_restores_state_and_is_per_turn():
    c = rich(new_city(20, turns=10))
    for action in ("place", "upgrade", "parcel"):
        before = snapshot(c)
        if action == "place":
            assert c.place("house", *c.lots("house")[0])[0]
        elif action == "upgrade":
            b = next(b for b in c.grid.values() if c.upgrade_cost(b))
            assert c.upgrade(b)[0]
        else:
            assert c.buy_parcel(c.buyable_parcels()[0])[0]
        assert c.undo()[0], action
        assert snapshot(c) == before, action
    assert not c.undo()[0]
    c.place("house", *c.lots("house")[0])
    c.step()
    assert not c.undo()[0], "không được hoàn tác sang lượt sau"


def test_preview_has_no_side_effects_and_predicts():
    c = rich(new_city(20, turns=10))
    before = snapshot(c)
    lot = c.lots("factory")[0]
    pv = c.preview("factory", *lot)
    assert snapshot(c) == before
    assert pv["net_income"] > 0 and pv["eco"] < 0 and pv["emissions"] > 0
    pv_park = c.preview("park", *c.lots("park")[0])
    assert pv_park["eco"] > 0


def test_land_expansion():
    c = rich(new_city(1))
    lots0 = len(c.lots())
    ps = c.buyable_parcels()
    assert ps, "phải có lô đất để mua"
    cost1 = c.parcel_cost(ps[0])
    assert c.buy_parcel(ps[0])[0]
    assert len(c.lots()) > lots0
    full = [p for p in c.buyable_parcels() if len(c.parcel_land(p)) == 4]
    if full:
        assert c.parcel_cost(full[0]) > cost1 * 0.99, "lô sau phải đắt hơn"


def test_no_expand_rule_blocks_buying():
    L = dict(LEVELS[0], no_expand=True)
    c = City(BAL, L)
    assert c.buyable_parcels() == []


def test_water_shortage_hurts_happiness_and_tower_fixes_it():
    c = rich(new_city(20, turns=8), money=200000, mat=2000)
    c.land = dict(c.land, water=0.05)         # vùng đất gần như không có nước tự nhiên
    c.recompute()
    assert c.water_demand > c.water_supply, "không có nguồn nước thì phải thiếu nước"
    happy_short = c.happy
    while c.water_supply < c.water_demand:
        assert c.place("water_tower", *c.lots("water_tower")[0])[0]
    assert c.happy > happy_short


def test_traffic_capacity_and_transit():
    c = new_city(20, turns=10)
    c.pop = 3000
    c.recompute()
    jam = c.jam
    assert c.congestion > 1 and jam > 0
    rich(c)
    c.place("bus_stop", *c.lots("bus_stop")[0])
    assert c.congestion < c.trips / max(1.0, c.transit_cap - 220) + 1e-9
    assert c.jam <= jam


def test_research_requires_prerequisite_and_takes_turns():
    c = rich(new_city(20, turns=2))
    assert not c.research.start(c, "smart_home")[0]
    assert c.research.start(c, "battery2")[0]
    assert not c.research.start(c, "recycled")[0], "chỉ một đề tài mỗi lúc"
    for _ in range(BAL["tech"]["battery2"]["turns"]):
        c.step()
    assert c.has_tech("battery2")


def test_events_are_deterministic_per_seed():
    def run():
        c = new_city(20)
        out = []
        for _ in range(30):
            c.step()
            out.append(tuple(sorted(c.events.active)))
        return out
    assert run() == run()


def test_disasters_follow_land_and_level():
    from game.events import EventManager
    assert EventManager(BAL["events"], 1, LEVELS[0]).disasters == []          # màn 1: chưa có thiên tai
    coast = next(L for L in LEVELS if L["land"] == "ven_bien" and L["id"] >= 5)
    assert set(EventManager(BAL["events"], 1, coast).disasters) == {"flood", "storm"}
    dry = next(L for L in LEVELS if L["land"] == "kho_han")
    assert EventManager(BAL["events"], 1, dry).disasters == ["drought"]


def test_citizen_request_reward():
    c = rich(new_city(10, turns=6))
    home = next(b for b in c.grid.values() if b.kind == "house")
    c.requests.active = [{"b": home, "type": "green", "left": 5}]
    m0 = c.money
    lots = sorted(c.lots("walkway"), key=lambda t: abs(t[0] - home.x) + abs(t[1] - home.y))
    c.place("walkway", *lots[0])
    assert not c.requests.active and c.money > m0 - c.cost_of("walkway") + 1


def test_sandbox_never_finishes():
    from game.levels import sandbox_level
    c = City(BAL, sandbox_level("ven_bien"))
    for _ in range(40):
        c.step()
    assert c.finished is None

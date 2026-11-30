"""Nhập liệu thật: gửi sự kiện phím/chuột của pygame vào màn chơi như người chơi bấm, đi hết hướng dẫn màn 1,
chạy vòng lặp Game với hàng đợi sự kiện."""
import pygame

from test_ui_smoke import game, frames
from game.render import Renderer


def key(scene, k, mod=0):
    scene.handle(pygame.event.Event(pygame.KEYDOWN, key=k, mod=mod, unicode=""))


def click(scene, pos, button=1):
    scene.handle(pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(0, 0), buttons=(0, 0, 0)))
    scene.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=button))
    scene.handle(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=pos, button=button))


def tile_pos(p, x, y, foot=(1, 1)):
    wx, wy = Renderer.world(*Renderer.center(x, y, foot))
    return int(p.camx + wx * p.r.zoom), int(p.camy + wy * p.r.zoom)


def _play(level_no):
    from game import app as A
    from game.levels import LEVELS
    g = game()
    p = A.PlayScene(g, LEVELS[level_no - 1])
    g.goto(p)
    frames(p, 1)
    key(p, pygame.K_RETURN)                 # đóng bảng giới thiệu
    assert p.overlay is None
    return g, p


def test_hotkeys_open_and_close_panels():
    g, p = _play(20)
    for k, ov in ((pygame.K_p, "policy"), (pygame.K_TAB, "dash"), (pygame.K_g, "goals"), (pygame.K_r, "tech"),
                  (pygame.K_b, "budget")):
        key(p, k)
        assert p.overlay == ov, ov
        frames(p, 1)
        key(p, k)
        assert p.overlay is None, ov
    key(p, pygame.K_ESCAPE)
    assert p.overlay == "menu"
    key(p, pygame.K_ESCAPE)
    speed = p.speed
    key(p, pygame.K_SPACE)
    assert p.speed != speed
    turn = p.city.turn
    key(p, pygame.K_n)
    assert p.city.turn == turn + 1
    for k in (pygame.K_v, pygame.K_l, pygame.K_c, pygame.K_l, pygame.K_c):
        key(p, k)
        frames(p, 1)
    assert p.layer is not None
    key(p, pygame.K_x)
    assert p.bulldoze
    key(p, pygame.K_ESCAPE)
    assert not p.bulldoze


def test_build_with_mouse_then_undo_and_bulldoze():
    g, p = _play(20)
    c = p.city
    key(p, pygame.K_1)                      # phím 1 bật/tắt nhóm Dân cư (đang mở sẵn → đóng)
    assert p.cat is None
    key(p, pygame.K_1)
    assert p.cat == "res"
    card = next(r for r, k in p._cards() if k == "house")
    click(p, card.center)
    assert p.kind == "house"
    lot = c.lots("house")[0]
    n = len(c.grid)
    click(p, tile_pos(p, *lot))
    assert len(c.grid) == n + 1 and c.occ[lot].kind == "house"
    key(p, pygame.K_z)                      # hoàn tác
    assert len(c.grid) == n
    click(p, tile_pos(p, *lot))
    click(p, (5, 5), button=3)              # chuột phải: thôi chọn công trình
    assert p.kind is None
    click(p, tile_pos(p, *lot))             # bấm vào nhà: mở bảng thông tin
    assert p.selected is c.occ[lot]
    frames(p, 1)
    key(p, pygame.K_ESCAPE)
    key(p, pygame.K_x)
    click(p, tile_pos(p, *lot))             # chế độ phá bỏ
    assert lot not in c.occ


def test_drag_zoom_and_expand_land():
    g, p = _play(20)
    x0 = p.camx
    p.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(600, 400), button=3))
    p.handle(pygame.event.Event(pygame.MOUSEMOTION, pos=(640, 420), rel=(40, 20), buttons=(0, 0, 1)))
    p.handle(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=(640, 420), button=3))
    assert p.camx == x0 + 40
    z = p.r.zoom
    p.handle(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=1, flipped=False, precise_x=0.0, precise_y=1.0))
    assert p.r.zoom != z
    p.city.money += 100000
    key(p, pygame.K_e)
    assert p.expand
    parcel = p.city.buyable_parcels()[0]
    tiles = p.city.parcel_land(parcel)
    owned = len(p.city.owned)
    click(p, tile_pos(p, *tiles[0]))
    assert len(p.city.owned) > owned


def test_tutorial_walkthrough_level_1():
    from game import app as A
    from game.levels import LEVELS
    g = game()
    g.profile["tutorial_done"] = False
    try:
        p = A.PlayScene(g, LEVELS[0])
        g.goto(p)
        key(p, pygame.K_RETURN)
        t = p.tutorial
        assert t is not None and t.STEPS[t.i][0] == "house"
        for kind in ("house", "windmill", "walkway"):
            assert t.STEPS[t.i][0] == kind
            for _ in range(3):                 # bấm đúng chỗ mũi tên chỉ: nút nhóm → thẻ → ô đất gợi ý
                frames(p, 1)
                _msg, target = t.guide()
                if p.kind == kind:
                    lot = t._suggest(kind)
                    click(p, tile_pos(p, *lot, p.city.foot(kind)))
                    break
                click(p, target.center)
            p.update(1 / 30)
        assert t.STEPS[t.i][0] == "bubble" and p.speed == 1
        b = next(iter(p.city.grid.values()))
        b.bubble, b.bubble_ttl = ("money", 10), 3
        p._collect_bubble(b)
        p.update(1 / 30)
        assert t.STEPS[t.i][0] == "goals"
        frames(p, 1)
        t.finish()
        assert p.tutorial is None and g.profile["tutorial_done"]
    finally:
        g.profile["tutorial_done"] = True


def test_game_loop_processes_queued_events():
    from game import app as A
    g = game()
    g.goto(A.MenuScene(g))
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.MOUSEMOTION, pos=(10, 10), rel=(0, 0), buttons=(0, 0, 0)))
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m, mod=0, unicode="m"))
    from game import audio
    music = audio.music_on
    g.frame(1 / 30)
    assert audio.music_on != music                     # phím M bật/tắt nhạc
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m, mod=0, unicode="m"))
    g.frame(1 / 30)
    assert audio.music_on == music


def test_settings_every_button_then_restore():
    from game import app as A, i18n, access
    g = game()
    before = {k: g.profile.get(k) for k in ("lang", "colorblind", "advisor", "daynight", "seasons", "scale")}
    sc = A.SettingsScene(g)
    frames(sc, 1)
    for _ in range(2):                         # bấm mọi nút hai lần: bật rồi tắt lại
        for b in list(sc.buttons):
            if b.enabled and "Menu" not in b.label and "‹" not in b.label and "Quay" not in b.label:
                b.cb()
                frames(g.scene, 1)
                if g.scene is not sc:
                    g.goto(sc)
    for k, v in before.items():
        if v is None:
            g.profile.pop(k, None)
        else:
            g.profile[k] = v
    i18n.set_lang("vi")
    access.set_colorblind(False)


def test_editor_name_typing_and_menu():
    from game import app as A
    g = game()
    ed = A.EditorScene(g, overlay="editor")
    g.goto(ed)
    frames(ed, 1)
    click(ed, ed._name_rect().center)
    assert ed.name_edit
    for _ in range(len(ed.spec["name"])):
        key(ed, pygame.K_BACKSPACE)
    ed.handle(pygame.event.Event(pygame.TEXTINPUT, text="Sông Hồng"))
    key(ed, pygame.K_RETURN)
    assert ed.spec["name"] == "Sông Hồng" and not ed.name_edit
    key(ed, pygame.K_n)                         # phím chơi thật bị chặn trong trình tạo màn
    assert ed.city.turn == 0
    ed._close()
    key(ed, pygame.K_ESCAPE)
    assert ed.overlay == "menu"
    frames(ed, 1)
    for b in ed.overlay_buttons():
        if b.label == "Tiếp tục sửa":
            b.cb()
    assert ed.overlay is None



def test_hover_collects_bubbles_and_can_be_turned_off():
    g, p = _play(20)
    c = p.city
    b = next(iter(c.grid.values()))

    def bubble_under_mouse():
        b.bubble, b.bubble_ttl = ("money", 50), 3
        frames(p, 1)                                     # vẽ để có vị trí bong bóng trên màn hình
        rect = next(r for r, bb in p.r.bubble_rects if bb is b)
        return rect.center
    pos = bubble_under_mouse()
    money = c.money
    p.handle(pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(1, 0), buttons=(0, 0, 0)))
    assert b.bubble is None and c.money == money + 50 and c.actions[-1][1] == "col"
    g.profile["hover_collect"] = False
    try:
        pos = bubble_under_mouse()
        p.handle(pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(1, 0), buttons=(0, 0, 0)))
        assert b.bubble is not None, "đã tắt trong Cài đặt thì phải bấm mới thu"
        click(p, pos)
        assert b.bubble is None
    finally:
        g.profile.pop("hover_collect", None)


def test_replay_never_collects_on_hover():
    from game import app as A, replay
    from game.levels import LEVELS
    from game.bots import play
    from helpers import BAL
    data = replay.clean(replay.build(play(BAL, LEVELS[4], "balanced", seed=0), "bot", 9))
    rs = A.ReplayScene(game(), data)
    game().goto(rs)
    b = next(iter(rs.city.grid.values()), None)
    for _ in range(6):
        rs._advance()
    frames(rs, 1)
    for rect, bb in rs.r.bubble_rects:
        rs.handle(pygame.event.Event(pygame.MOUSEMOTION, pos=rect.center, rel=(1, 0), buttons=(0, 0, 0)))
        rs.update(1 / 30)
    while not rs.done:
        rs._advance()
    assert rs.player.matches(), "rê chuột khi xem lại không được làm lệch ván"

"""Mở thử mọi màn hình với màn hình ảo (không cửa sổ) để bắt lỗi giao diện sau khi sửa code."""
import pygame

import helpers  # noqa: F401  (đặt SDL_VIDEODRIVER=dummy trước khi khởi tạo pygame)
from game import storage

_GAME = None


def game():
    """Một Game dùng chung, hồ sơ trong bộ nhớ: không đụng vào save_data.json thật."""
    global _GAME
    if _GAME is None:
        storage.save = lambda p: None
        storage.load = lambda: dict(storage._default(), tutorial_done=True)
        storage.api_submit = lambda *a, **k: False
        storage.api_leaderboard = lambda *a, **k: None
        from game import online
        online.OFFLINE = True          # không gọi mạng trong kiểm thử
        pygame.init()
        from game.display import Stage
        from game.app import Game
        _GAME = Game(Stage(1.0))
    return _GAME


def frames(scene, n=2):
    g = game()
    g.goto(scene)
    for _ in range(n):
        g.scene.update(1 / 30)
        g.scene.draw(g.stage.ui)


def test_every_menu_scene_draws():
    from game import app as A
    g = game()
    for make in (A.MenuScene, A.LevelSelectScene, A.SandboxScene, A.DailyScene, A.BossScene, A.UpgradeScene,
                 A.AchievementScene, A.LeaderboardScene, A.HelpScene, A.SettingsScene):
        frames(make(g))


def test_play_scene_overlays_layers_and_modes():
    from game import app as A
    from game.levels import LEVELS
    g = game()
    p = A.PlayScene(g, LEVELS[19])
    frames(p)                         # bảng giới thiệu
    p.overlay = None
    for name in ("policy", "dash", "goals", "tech", "menu", "budget"):
        p._open(name)
        frames(p, 1)
        p._close()
    # bảng ngân sách: bấm các nút thuế, bán điện, mua bán vật liệu
    p._open("budget")
    for b in p.overlay_buttons():
        if b.enabled and b.label != "Đóng":
            b.cb()
            frames(p, 1)
    p._close()
    for _ in range(7):
        p._cycle_layer()
        frames(p, 1)
    # chọn một ngôi nhà: thẻ hộ dân + bảng phân tích độ hài lòng
    home = next(b for b in p.city.grid.values() if b.kind == "house")
    p._select(home)
    p._happy_tip = True
    frames(p, 1)
    p.selected = None
    p._set_cat("pub")
    p.kind = "hospital"
    frames(p, 1)
    p.kind = None
    p._toggle_expand()
    frames(p, 1)
    p._toggle_expand()
    p._set_cat("inf")
    p.kind = "water_tower"
    frames(p, 1)
    for _ in range(3):
        p._advance()
    frames(p)


def test_english_and_colorblind_render():
    from game import app as A, i18n, access
    g = game()
    i18n.set_lang("en")
    access.set_colorblind(True)
    try:
        frames(A.MenuScene(g))
        frames(A.SettingsScene(g))
    finally:
        i18n.set_lang("vi")
        access.set_colorblind(False)


def test_summary_scene_for_each_mode():
    from game import app as A
    from game.levels import LEVELS, boss_level, daily_level
    g = game()
    for L in (LEVELS[0], daily_level(20261121), boss_level(0)):
        p = A.PlayScene(g, L)
        p.city.finished = "win"
        frames(A.SummaryScene(g, p.city, 60.0, [], p, 0))


def test_touch_tap_drag_and_long_press():
    from game import app as A
    from game.levels import LEVELS
    g = game()
    p = A.PlayScene(g, LEVELS[0])
    p.overlay, p.tutorial = None, None
    g.goto(p)
    E = pygame.event.Event
    cam = (p.camx, p.camy)
    g.touch.handle(E(pygame.MOUSEBUTTONDOWN, pos=(600, 400), button=1, touch=True))
    for i in range(1, 5):
        g.touch.handle(E(pygame.MOUSEMOTION, pos=(600 + 20 * i, 400), rel=(20, 0), buttons=(1, 0, 0), touch=True))
    g.touch.handle(E(pygame.MOUSEBUTTONUP, pos=(680, 400), button=1, touch=True))
    assert p.camx > cam[0], "kéo một ngón phải di chuyển bản đồ"
    p.kind = "house"
    g.touch.handle(E(pygame.MOUSEBUTTONDOWN, pos=(640, 300), button=1, touch=True))
    g.touch.down[1] -= 1.0
    g.touch.handle(E(pygame.MOUSEBUTTONUP, pos=(640, 300), button=1, touch=True))
    assert p.kind is None, "giữ lâu phải hủy chế độ xây"


def test_resume_from_menu():
    from game import app as A
    from game.levels import LEVELS
    g = game()
    p = A.PlayScene(g, LEVELS[4])
    p.overlay = None
    g.goto(p)
    for _ in range(3):
        p._advance()
    line = p.city.summary_line()
    p._leave(A.MenuScene(g))
    g.resume()
    assert isinstance(g.scene, A.PlayScene) and g.scene.city.summary_line() == line


def test_new_modes_editor_and_endless_screens():
    from game import app as A, custom as CU
    from game.scenarios import scenario_level
    from game.bots import BalancedBot, _renew
    from game.scenes.summary import SummaryScene
    CU.export_file = lambda spec: None
    g = game()
    frames(A.ScenarioScene(g))
    rs = A.RunScene(g)
    frames(rs)
    rs._new()
    frames(rs)
    rs._pick(rs.card_rects[0][1])
    frames(rs)
    rs._go()
    frames(g.scene)
    frames(A.CustomScene(g))
    ed = A.EditorScene(g, overlay="editor")
    frames(ed, 1)
    for b in list(ed.overlay_buttons()):       # bấm mọi nút trong bảng thiết lập (đổi vùng đất sẽ dựng lại màn)
        if b.enabled and b.label != "Xong":
            b.cb()
            g.scene.update(1 / 30)
            g.scene.draw(g.stage.ui)
    ed = g.scene
    ed._close()
    ed.kind = "house"
    ok = ed.city.place("house", *ed.city.lots("house")[0])[0]
    assert ok
    ed._save()
    frames(ed, 1)
    spec = CU.all_specs(g.profile)[-1]
    assert spec["preset"] and spec["preset"][0][0] == "house"
    cs = A.CustomScene(g)
    frames(cs)
    p = A.PlayScene(g, scenario_level("mekong_salt"))
    frames(p)
    c = p.city
    bot = BalancedBot(0)
    while not c.finished:
        _renew(c)
        bot.act(c)
        c.step()
    sm = SummaryScene(g, c, 100, [], p, 0)
    frames(sm)
    if c.finished == "win":
        sm._endless()
        frames(g.scene)
        g.scene.overlay = None
        for _ in range(5):
            g.scene._advance()
        frames(g.scene)
        assert g.scene.city.netzero is not None


def test_leaderboard_share_replay_screens():
    import tempfile
    from game import app as A, share, replay, custom as CU
    from game.levels import LEVELS
    from game.bots import BalancedBot, _renew
    share.SHOT_DIR = tempfile.mkdtemp()
    CU.export_file = lambda spec: None
    g = game()
    lb = A.LeaderboardScene(g)
    for tid, _ in __import__("game.scenes.social", fromlist=["TABS"]).TABS:
        lb._set_tab(tid)
        frames(lb, 1)
        if tid in ("level", "daily", "boss", "scenario"):
            lb._move(1)
            lb._move(-1)
            frames(lb, 1)
    p = A.PlayScene(g, LEVELS[4])
    g.goto(p)
    p.overlay = None
    c, bot = p.city, BalancedBot(0)
    while not c.finished:
        _renew(c)
        bot.act(c)
        p._advance()
    sm = g.scene
    assert sm.play.replay_data and g.profile["replays"]
    sm._shot()
    assert sm.msg.startswith("Đã lưu ảnh")
    sm._challenge()
    frames(sm, 2)
    code = share.challenge_code(c, "Bạn", 99)
    sh = A.ShareScene(g)
    frames(sh)
    sh._open("mã sai")
    assert "không hợp lệ" in sh.msg
    sh._open(code)
    assert g.scene.city.level["mode"] == "challenge"
    frames(g.scene)
    sh = A.ShareScene(g)
    sh._open(replay.to_code(g.profile["replays"][-1]))
    rs = g.scene
    assert isinstance(rs, A.ReplayScene)
    frames(rs)
    while not rs.done:
        rs._advance()
    frames(rs)
    assert rs.player.matches()
    sh = A.ShareScene(g)
    sh._watch(0)
    frames(g.scene)

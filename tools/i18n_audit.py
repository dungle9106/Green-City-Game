"""Đo độ phủ bản dịch tiếng Anh: chạy một vòng qua mọi màn hình bằng tiếng Anh (bot tự chơi để có lời khuyên,
sự kiện, thông báo…) và liệt kê các câu còn tiếng Việt.

    python tools/i18n_audit.py              # in tóm tắt + 40 câu chưa dịch gặp nhiều nhất
    python tools/i18n_audit.py --all        # in tất cả
"""
import os
import re
import sys
from collections import Counter

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

KEEP = {"Tiếng Việt"}      # cố ý giữ nguyên (tên ngôn ngữ); tên tác giả là nội dung người chơi tự đặt
VI = re.compile(r"[ăâđêôơưàáạảãầấậẩẫằắặẳẵèéẹẻẽềếệểễìíịỉĩòóọỏõồốộổỗờớợởỡùúụủũừứựửữỳýỵỷỹ]", re.I)


def run_tour():
    import pygame
    from game import storage, online, custom as CU, share, i18n
    storage.save = lambda p: None
    storage.load = lambda: dict(storage._default(), tutorial_done=True)
    online.OFFLINE = True
    CU.export_file = lambda spec: None
    share.save_png = lambda *a, **k: None
    seen, missing = Counter(), Counter()
    orig = i18n._translate

    def spy(s):
        out = orig(s)
        seen[s] += 1
        if VI.search(out) and out not in KEEP and not out.startswith("Author: "):
            missing[out] += 1
        return out
    i18n._translate = spy
    pygame.init()
    from game.display import Stage
    from game import app as A
    from game.levels import LEVELS, daily_level, boss_level, sandbox_level
    from game.scenarios import scenario_level, SCENARIOS
    from game.bots import ExpertBot, _renew
    from game import run as RUN
    g = A.Game(Stage(1.0))
    i18n.set_lang("en")

    def frames(scene, n=1):
        g.goto(scene)
        for _ in range(n):
            g.scene.update(1 / 30)
            g.scene.draw(g.stage.ui)

    for S in (A.MenuScene, A.LevelSelectScene, A.SandboxScene, A.DailyScene, A.BossScene, A.UpgradeScene,
              A.AchievementScene, A.HelpScene, A.SettingsScene, A.ScenarioScene, A.RunScene, A.CustomScene,
              A.LeaderboardScene, A.ShareScene):
        frames(S(g), 2)
    r = RUN.new_run(5)
    RUN.pick(r, RUN.choices(r)[2])
    levels = [LEVELS[0], LEVELS[5], LEVELS[12], LEVELS[19], LEVELS[33], LEVELS[46], daily_level(20261130), boss_level(1),
              scenario_level(SCENARIOS[0]["id"]), RUN.stage_level(r), sandbox_level("kho_han")]
    for L in levels:
        p = A.PlayScene(g, L)
        frames(p, 2)
        p.overlay = None
        bot = ExpertBot(1)
        c = p.city
        for t in range(80 if not L.get("mode") == "sandbox" else 25):
            if c.finished:
                break
            _renew(c)
            bot.act(c)
            p._advance()
            if g.scene is not p:
                frames(g.scene, 1)          # màn tổng kết
                break
            p.advice.update(5)
            if t % 7 == 0:
                p.toasts = p.toasts[-3:]
                frames(p, 1)
                if p.advisor and p.advice:
                    p.advice.draw(g.stage.ui)
        if g.scene is p:
            for ov in ("policy", "dash", "goals", "tech", "budget", "menu", "event", "intro"):
                p.overlay = ov
                p._ob_cache = (None, None)
                frames(p, 1)
            p.overlay = None
            homes = [b for b in c.grid.values() if c.B[b.kind]["cat"] == "res"][:15]
            for b in homes + [b for b in c.grid.values() if c.B[b.kind]["cat"] != "res"][:20]:
                p._select(b)
                frames(p, 1)
            p.selected = None
            p.buttons = []
            for kind in c.B:
                p._set_cat(c.B[kind]["cat"])
                p.kind = kind
                lot = c.lots(kind)
                p.hover_tile = lot[0] if lot else None
                p.mouse = (640, 400)
                frames(p, 1)
            p.kind = None
            for layer in ("env", "value", "transit", "status", "service", "noise"):
                p.layer = layer
                p._ov_key = None
                p.hover_tile = next(iter(c.grid))
                frames(p, 1)
            p.layer = None
            p.mouse = (760, 75)
            frames(p, 1)
        from game.advisor import advise
        for item in advise(c):
            i18n.tr(item[2])
    frames(A.EditorScene(g, overlay="editor"), 2)
    i18n.set_lang("vi")
    return seen, missing


def main():
    seen, missing = run_tour()
    total = len(seen)
    miss = len(missing)
    print("Chuỗi khác nhau đã hiển thị: %d • còn tiếng Việt: %d • đã dịch: %.1f%%" % (
        total, miss, 100.0 * (total - miss) / max(1, total)))
    items = missing.most_common(None if "--all" in sys.argv else 40)
    for s, n in items:
        print("%4d  %s" % (n, s))


if __name__ == "__main__":
    main()

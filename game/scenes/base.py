"""Phần dùng chung của các màn hình: lớp Scene, tiêu đề, nút âm thanh, thành phố nền ở menu."""
import math

from .. import audio, storage, ui
from ..config import SCREEN_W, SCREEN_H
from ..gfx import draw
from ..city import City
from ..levels import LEVELS
from ..render import Renderer
from ..bots import BalancedBot


class Scene:
    def __init__(self, game):
        self.game = game
        self.buttons = []

    def handle(self, ev):
        for b in list(self.buttons):
            if b.handle(ev):
                return True
        return False

    def update(self, dt):
        pass

    def draw(self, s):
        for b in self.buttons:
            b.draw(s)


def sound_buttons(game, y, x0, on_change=None):
    """Hai nút bật/tắt nhạc nền và hiệu ứng; nhãn được cập nhật ngay khi bấm."""
    B = ui.Button
    music, sfx = B((x0, y, 150, 36), "", None, (70, 150, 170), 19), B((x0 + 158, y, 150, 36), "", None, (70, 150, 170), 19)

    def refresh():
        music.label = "Nhạc: " + ("Bật" if audio.music_on else "Tắt")
        sfx.label = "Hiệu ứng: " + ("Bật" if audio.sfx_on else "Tắt")

    def toggle(fn):
        fn(game.profile)
        storage.save(game.profile)
        refresh()
        if on_change:
            on_change()
    music.cb = lambda: toggle(audio.toggle_music)
    sfx.cb = lambda: toggle(audio.toggle_sfx)
    refresh()
    return [music, sfx]


def title_banner(s, msg, y, size=64):
    ui.text(s, msg, (SCREEN_W // 2 + 2, y + 4), size, (30, 70, 30), "center")
    ui.text(s, msg, (SCREEN_W // 2, y), size, (255, 255, 255), "center", shadow=(60, 120, 50))


class BackdropCity:
    """Thành phố tự xây (bot) làm nền cho menu."""

    def __init__(self, game):
        L = dict(LEVELS[33])
        L["turns"] = 999
        self.city = City(game.bal, L)
        bot = BalancedBot(3, 0.9)
        for _ in range(30):
            bot.act(self.city)
            self.city.step()
            self.city.finished = None
        self.city.co2 = 0
        self.city.recompute()
        self.r = Renderer(self.city, zoom=0.8)
        self.t = 0.0

    def draw(self, s, dt):
        self.t += dt
        self.r.update(dt)
        n = self.city.size
        cx, cy = Renderer.world(n / 2, n / 2)
        z = self.r.zoom
        self.r.draw(s, SCREEN_W // 2 - cx * z + math.sin(self.t * 0.1) * 120, SCREEN_H // 2 - cy * z + 40)
        draw.rect(s, (20, 40, 20, 90), (0, 0, SCREEN_W, SCREEN_H))


def today_key():
    import datetime
    d = datetime.date.today()
    return d.year * 10000 + d.month * 100 + d.day

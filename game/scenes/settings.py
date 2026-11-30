"""Màn Cài đặt: ngôn ngữ, âm thanh, cố vấn, ngày/đêm, mù màu, độ nét, mùa & thời tiết."""
import pygame

from .. import audio, storage, access, i18n, ui
from ..config import SCREEN_W, SCREEN_H
from ..gfx import draw
from .base import Scene, title_banner
from . import menus


class SettingsScene(Scene):
    """Gom mọi tùy chọn vào một chỗ: ngôn ngữ, âm thanh, cố vấn, ngày/đêm, mù màu, độ nét, hướng dẫn."""
    ROW0, ROW_H = 146, 52

    def __init__(self, game, back=None):
        super().__init__(game)
        self.back = back
        self.dt = 0
        self.note = ""
        self._build()

    def _y(self, i):
        return self.ROW0 + i * self.ROW_H

    def _build(self):
        g, B, p = self.game, ui.Button, self.game.profile
        x = SCREEN_W // 2 + 10
        on_col, off_col = (90, 185, 70), (150, 150, 145)
        self.buttons = [B((20, 16, 140, 40), "‹ Quay lại", self._back, (120, 130, 120), 22)]

        def choice(row, options, current, cb, w=150):
            for k, (label, value) in enumerate(options):
                b = B((x + k * (w + 8), self._y(row), w, 40), label, lambda v=value: cb(v), (70, 150, 200), 19)
                b.active = current == value
                self.buttons.append(b)

        def toggle(row, on, cb):
            self.buttons.append(B((x, self._y(row), 110, 40), "Bật" if on else "Tắt", cb, on_col if on else off_col, 20))

        choice(0, (("Tiếng Việt", "vi"), ("English (beta)", "en")), p.get("lang", "vi"), self._lang, 170)
        for row, kind, on, vol in ((1, "music", audio.music_on, audio.music_vol), (2, "sfx", audio.sfx_on, audio.sfx_vol)):
            toggle(row, on, lambda k=kind: self._sound_toggle(k))
            self.buttons.append(B((x + 122, self._y(row), 40, 40), "−", lambda k=kind: self._vol(k, -0.1), (110, 120, 112), 24))
            self.buttons.append(B((x + 344, self._y(row), 40, 40), "+", lambda k=kind: self._vol(k, 0.1), (110, 120, 112), 24))
        toggle(3, p.get("advisor", True), lambda: self._flag("advisor", True))
        toggle(4, p.get("daynight", True), lambda: self._flag("daynight", True))
        toggle(5, p.get("colorblind", False), lambda: self._flag("colorblind", False))
        choice(6, (("Tự động", None), ("1x", 1.0), ("1.5x", 1.5), ("2x", 2.0)), p.get("scale"), self._scale, 100)
        self.buttons.append(B((x, self._y(7), 200, 40), "Bật lại", self._tutorial, (150, 120, 200), 20))
        toggle(8, p.get("seasons", True), lambda: self._flag("seasons", True))
        toggle(9, p.get("hover_collect", True), lambda: self._flag("hover_collect", True))

    def _save(self):
        storage.save(self.game.profile)
        self._build()

    def _back(self):
        self.game.goto(self.back or menus.MenuScene(self.game))

    def _lang(self, v):
        self.game.profile["lang"] = v
        i18n.set_lang(v)
        self._save()

    def _sound_toggle(self, kind):
        (audio.toggle_music if kind == "music" else audio.toggle_sfx)(self.game.profile)
        self._save()

    def _vol(self, kind, d):
        cur = audio.music_vol if kind == "music" else audio.sfx_vol
        audio.set_volume(self.game.profile, kind, cur + d)
        audio.play("click")
        self._save()

    def _flag(self, key, default):
        p = self.game.profile
        p[key] = not p.get(key, default)
        if key == "colorblind":
            access.set_colorblind(p[key])
        self._save()

    def _scale(self, v):
        p = self.game.profile
        if v is None:
            p.pop("scale", None)
        else:
            p["scale"] = v
        self._save()

    def _tutorial(self):
        self.game.profile["tutorial_done"] = False
        self.note = "Hướng dẫn màn 1 sẽ hiện lại lần tới."
        self._save()

    def update(self, dt):
        self.dt = dt

    def draw(self, s):
        self.game.backdrop.draw(s, self.dt)
        ui.panel(s, pygame.Rect(SCREEN_W // 2 - 440, 64, 880, SCREEN_H - 84), (240, 248, 235), 238, 20)
        title_banner(s, "Cài đặt", 100, 50)
        labels = ["Ngôn ngữ", "Nhạc nền", "Hiệu ứng âm thanh", "Cố vấn Cô Lá", "Ngày/đêm & mây trôi",
                  "Màu cho người mù màu (đỏ–lục)", "Độ nét màn hình (mở lại game để áp dụng)", "Xem lại hướng dẫn màn 1",
                  "Mùa & thời tiết (chỉ là hình ảnh)", "Rê chuột qua bong bóng là thu luôn"]
        for i, label in enumerate(labels):
            y = self._y(i)
            if i:
                draw.line(s, (215, 222, 212), (SCREEN_W // 2 - 410, y - 8), (SCREEN_W // 2 + 410, y - 8), 1)
            ui.text(s, label, (SCREEN_W // 2 - 400, y + 20), 21, (40, 60, 40), "midleft")
        x = SCREEN_W // 2 + 10
        for row, vol in ((1, audio.music_vol), (2, audio.sfx_vol)):      # thanh âm lượng
            ui.bar(s, (x + 170, self._y(row) + 14, 166, 12), vol, (90, 160, 210))
            ui.text(s, "%d%%" % round(vol * 100), (x + 253, self._y(row) + 36), 15, (90, 100, 90), "center")
        if self.note:
            ui.text(s, self.note, (x + 214, self._y(7) + 20), 17, (120, 90, 160), "midleft")
        if access.colorblind:
            for k, (col, lbl) in enumerate((((60, 170, 60), "Tốt"), ((214, 60, 52), "Xấu"))):
                ui.text(s, "■ " + lbl, (x + 130 + k * 80, self._y(5) + 20), 20, col, "midleft")
        ui.text(s, "Cảm ứng: chạm để bấm • kéo một ngón để di chuyển bản đồ • chụm hai ngón để phóng to • giữ lâu để hủy",
                (SCREEN_W // 2, SCREEN_H - 40), 17, (90, 100, 90), "center")
        super().draw(s)

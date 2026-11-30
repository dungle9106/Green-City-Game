"""Vòng lặp game (Game) và điều khiển cảm ứng (TouchInput)."""
import math
import pygame

from . import audio, storage, savegame, access, i18n
from .config import SCREEN_W, SCREEN_H, load_balance
from .levels import LEVELS
from .render import SpriteBook
from .scenes import menus, play


class Game:
    def __init__(self, stage):
        self.stage = stage
        self.screen = stage.ui
        self.bal = load_balance()
        self.profile = storage.load()
        self.scene = None
        self.running = True
        self.unlock_all = False
        self.book = SpriteBook()
        i18n.set_lang(self.profile.get("lang", "vi"))
        access.set_colorblind(self.profile.get("colorblind", False))
        self.touch = TouchInput(self)
        audio.init(self.profile)
        self.goto(menus.MenuScene(self))

    def goto(self, scene):
        self.scene = scene

    def resume(self):
        """Mở lại ván đang chơi dở (nếu ô lưu còn dùng được)."""
        data = self.profile.get("resume")
        city = savegame.load(self.bal, data, LEVELS, self.profile.get("perks"))
        if city is None:
            self.profile.pop("resume", None)
            storage.save(self.profile)
            audio.play("error")
            return
        self.goto(play.PlayScene(self, city.level, city=city, elapsed=data.get("elapsed", 0.0)))

    def stars_missing(self, n):
        """Số sao còn thiếu để vào màn n. Tính trên sao đã kiếm, không trừ sao đã tiêu."""
        return max(0, LEVELS[n - 1]["stars_req"] - storage.total_stars(self.profile))

    def level_unlocked(self, n):
        levels = self.profile["levels"]
        if self.unlock_all or n == 1 or str(n) in levels:
            return True
        return str(n - 1) in levels and not self.stars_missing(n)

    def frame(self, dt):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                if isinstance(self.scene, play.PlayScene) and not self.scene.city.finished:
                    self.scene.autosave()     # đóng cửa sổ giữa chừng: vẫn giữ ván dở
                self.running = False
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_m and not getattr(self.scene, "editing", False):
                audio.toggle_music(self.profile)
                storage.save(self.profile)
            else:
                ev = self.stage.to_logical(ev)
                if not self.touch.handle(ev):
                    self.scene.handle(ev)
        if not isinstance(self.scene, play.PlayScene):
            audio.ambient({}, dt)          # ngoài màn chơi: tắt dần âm thanh môi trường
        self.scene.update(dt)
        self.scene.draw(self.screen)


class TouchInput:
    """Điều khiển cảm ứng (máy tính bảng, điện thoại qua bản web).

    SDL giả lập chuột cho mỗi lần chạm (sự kiện chuột có ev.touch = True). Ở đây đổi lại cho hợp tay:
      • chạm rồi nhấc  → một cú bấm chuột trái (thực hiện lúc nhấc tay, để còn phân biệt với kéo)
      • kéo một ngón   → di chuyển bản đồ
      • chụm/mở 2 ngón → thu nhỏ/phóng to
      • giữ lâu        → như chuột phải (hủy xây, bỏ chọn)
    """
    TAP_MOVE, LONG = 14, 0.6

    def __init__(self, game):
        self.g = game
        self.down = None          # [vị trí, thời điểm, đã kéo?]
        self.fingers = {}
        self.pinch = None

    def _now(self):
        return pygame.time.get_ticks() / 1000.0

    def _send(self, etype, pos, **kw):
        self.g.scene.handle(pygame.event.Event(etype, pos=pos, **kw))

    def handle(self, ev):
        t = ev.type
        ps = self.g.scene if isinstance(self.g.scene, play.PlayScene) else None
        if t in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
            pos = (ev.x * SCREEN_W, ev.y * SCREEN_H)
            if t == pygame.FINGERUP:
                self.fingers.pop(ev.finger_id, None)
            else:
                self.fingers[ev.finger_id] = pos
            if len(self.fingers) >= 2:
                if self.down:
                    self.down[2] = True        # đang chụm hai ngón: không tính là chạm
                (ax, ay), (bx, by) = list(self.fingers.values())[:2]
                d = math.hypot(ax - bx, ay - by)
                ratio = d / max(1.0, self.pinch or d)
                if self.pinch is None:
                    self.pinch = d
                elif ps and (ratio > 1.25 or ratio < 0.8):
                    step = 1 if ratio > 1 else -1
                    ps.camx, ps.camy = ps.r.zoom_step(step, (ax + bx) / 2, (ay + by) / 2, ps.camx, ps.camy)
                    self.pinch = d
            else:
                self.pinch = None
            return True
        if t not in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP) or not getattr(ev, "touch", False):
            return False
        if t == pygame.MOUSEBUTTONDOWN:
            self.down = [ev.pos, self._now(), False]
            self._send(pygame.MOUSEMOTION, ev.pos, rel=(0, 0), buttons=(0, 0, 0))     # cập nhật ô đang trỏ
        elif t == pygame.MOUSEMOTION:
            if self.down and not self.down[2] and math.hypot(ev.pos[0] - self.down[0][0], ev.pos[1] - self.down[0][1]) > self.TAP_MOVE:
                self.down[2] = True
            if self.down and self.down[2] and ps and len(self.fingers) < 2:
                ps.camx += ev.rel[0]
                ps.camy += ev.rel[1]
            self._send(pygame.MOUSEMOTION, ev.pos, rel=ev.rel, buttons=(0, 0, 0))
        else:
            d, self.down = self.down, None
            if d and not d[2]:
                button = 3 if self._now() - d[1] >= self.LONG else 1
                self._send(pygame.MOUSEBUTTONDOWN, d[0], button=button)
                self._send(pygame.MOUSEBUTTONUP, d[0], button=button)
        return True

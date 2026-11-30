"""Cửa sổ game: chọn độ phân giải theo màn hình và đổi tọa độ chuột về hệ 1280×720.

Thành phố và giao diện đều vẽ thẳng lên cửa sổ ở độ phân giải thật. Bố cục giao diện vẫn
tính theo 1280×720 (xem game/gfx.py), nên sự kiện chuột được đổi về hệ tọa độ đó.
"""
import os
import sys

import pygame

from .config import SCREEN_W, SCREEN_H
from .gfx import Screen

_current = None
SCALES = (2.0, 1.5, 1.25, 1.0)
MOUSE_EVENTS = (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)


def current():
    return _current


def enable_hidpi():
    """Báo Windows rằng game tự lo tỉ lệ màn hình, để hệ điều hành không kéo giãn làm nhòe hình."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass


def pick_scale():
    env = os.environ.get("GREENCITY_SCALE")
    if env:
        try:
            return max(1.0, min(3.0, float(env)))
        except ValueError:
            pass
    if sys.platform == "emscripten":
        return 1.0
    try:
        w, h = pygame.display.get_desktop_sizes()[0]
    except (AttributeError, IndexError, pygame.error):
        return 1.0
    for s in SCALES:
        if SCREEN_W * s <= w * 0.97 and SCREEN_H * s + 60 <= h * 0.97:
            return s
    return 1.0


class Stage:
    def __init__(self, scale=None):
        global _current
        self.scale = scale or pick_scale()
        self.size = (int(SCREEN_W * self.scale), int(SCREEN_H * self.scale))
        self.world = pygame.display.set_mode(self.size)
        self.ui = Screen(self.world, self.scale)
        _current = self

    def to_logical(self, ev):
        """Đổi tọa độ chuột của cửa sổ thật về hệ 1280×720 mà giao diện đang dùng."""
        if self.scale == 1.0 or ev.type not in MOUSE_EVENTS:
            return ev
        d = dict(ev.dict)
        d["pos"] = (int(ev.pos[0] / self.scale), int(ev.pos[1] / self.scale))
        if "rel" in d:
            d["rel"] = (ev.rel[0] / self.scale, ev.rel[1] / self.scale)
        return pygame.event.Event(ev.type, d)

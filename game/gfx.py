"""Lớp vẽ giao diện: nhận tọa độ 1280×720 nhưng vẽ thẳng ở độ phân giải thật, có khử răng cưa.

`Screen` đại diện cho màn hình mà giao diện đang vẽ lên. `draw` có cùng cách gọi với pygame.draw,
màu có 4 thành phần thì được trộn trong suốt đúng như mong đợi.
"""
import pygame

from .config import SCREEN_W, SCREEN_H

PREMUL = pygame.BLEND_PREMULTIPLIED
_CACHE_LIMIT = 24_000_000      # tổng số pixel tối đa của ảnh bo góc lưu sẵn
_cache = {}
_cached_px = 0


class Screen:
    def __init__(self, raw, scale):
        self.raw, self.R = raw, scale

    def get_size(self):
        return SCREEN_W, SCREEN_H

    def pt(self, x, y):
        return x * self.R, y * self.R


def _store(key, surf):
    global _cached_px
    px = surf.get_width() * surf.get_height()
    if _cached_px + px > _CACHE_LIMIT:
        _cache.clear()
        _cached_px = 0
    _cache[key] = surf
    _cached_px += px
    return surf


def _shape(w, h, radius, rgba, width):
    """Hình chữ nhật bo góc/viền, vẽ siêu mẫu rồi thu nhỏ, đã nhân alpha."""
    key = (w, h, radius, rgba, width)
    surf = _cache.get(key)
    if surf is not None:
        return surf
    ss = 1 if radius == 0 and width == 0 else 3 if w * h <= 160_000 else 2
    big = pygame.Surface((w * ss, h * ss), pygame.SRCALPHA)
    big.fill(rgba[:3] + (0,))
    pygame.draw.rect(big, rgba, big.get_rect(), width * ss, border_radius=radius * ss)
    surf = big.premul_alpha()
    if ss > 1:
        surf = pygame.transform.smoothscale(surf, (w, h))
    return _store(key, surf)


class draw:
    """Thay cho pygame.draw khi vẽ lên Screen."""

    @staticmethod
    def rect(s, color, rect, width=0, border_radius=0):
        R = s.R
        x, y, w, h = rect
        x0, y0 = round(x * R), round(y * R)
        W, H = round((x + w) * R) - x0, round((y + h) * R) - y0
        if W <= 0 or H <= 0:
            return
        alpha = color[3] if len(color) > 3 else 255
        wpx = max(1, round(width * R)) if width else 0
        rad = min(round(border_radius * R), W // 2, H // 2) if border_radius > 0 else 0
        if rad == 0 and alpha == 255:
            pygame.draw.rect(s.raw, color[:3], (x0, y0, W, H), wpx)
            return
        rgba = tuple(color[:3]) + (alpha,)
        s.raw.blit(_shape(W, H, rad, rgba, wpx), (x0, y0), special_flags=PREMUL)

    @staticmethod
    def polygon(s, color, points, width=0):
        pts = [(x * s.R, y * s.R) for x, y in points]
        pygame.draw.polygon(s.raw, color, pts, max(1, round(width * s.R)) if width else 0)
        pygame.draw.aalines(s.raw, color, True, pts)

    @staticmethod
    def circle(s, color, center, radius, width=0):
        c = (center[0] * s.R, center[1] * s.R)
        r = max(1, radius * s.R)
        w = max(1, round(width * s.R)) if width else 0
        if hasattr(pygame.draw, "aacircle"):
            pygame.draw.aacircle(s.raw, color, c, r, w)
        else:
            pygame.draw.circle(s.raw, color, c, r, w)

    @staticmethod
    def ellipse(s, color, rect):
        x, y, w, h = rect
        pygame.draw.ellipse(s.raw, color, (x * s.R, y * s.R, w * s.R, h * s.R))

    @staticmethod
    def line(s, color, a, b, width=1):
        R = s.R
        p, q = (a[0] * R, a[1] * R), (b[0] * R, b[1] * R)
        w = width * R
        if w < 1.5:
            pygame.draw.aaline(s.raw, color, p, q)
            return
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = (dx * dx + dy * dy) ** 0.5 or 1.0
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        quad = [(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny), (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)]
        pygame.draw.polygon(s.raw, color, quad)
        pygame.draw.aalines(s.raw, color, True, quad)

    @staticmethod
    def lines(s, color, closed, points, width=1):
        pts = list(points) + ([points[0]] if closed else [])
        for a, b in zip(pts, pts[1:]):
            draw.line(s, color, a, b, width)

"""Renderer – phần marks (mixin của Renderer, xem render.py). Chỉ nạp qua game/render.py."""
import math
import pygame
from . import art, access
from .render import HH, HW, PREMUL


class RenderMarksMixin:
    """Dấu hiệu trên bản đồ: bong bóng thưởng, yêu cầu của dân, độ bền, lấp lánh, lớp bản đồ."""

    def _draw_requests(self, surf, R):
        """Bong bóng lời thoại của người dân: biểu tượng mong muốn + số lượt còn lại."""
        self.request_rects = []
        city = self.city
        for req in city.requests.active:
            b = req["b"]
            if (b.x, b.y) not in city.grid or (b.x, b.y) in self.sites:
                continue
            tx, ty = self.center(b.x, b.y, (b.w, b.h))
            top = min(self.book.top(b.kind, b.level, b.abandoned) * self.k, 250 * self.k)
            x = (tx - ty) * HW * self.m + self.ox - 30 * R
            y = (tx + ty) * HH * self.m + self.oy - top - 10 * R + math.sin(self.time * 2.4 + b.y) * 3 * R
            r = 16 * R
            urgent = req["left"] <= 2
            edge = (230, 90, 70) if urgent else (90, 130, 200)
            pygame.draw.polygon(surf, edge, [(x - 5 * R, y + r - 3 * R), (x + 5 * R, y + r - 3 * R), (x + 2 * R, y + r + 8 * R)])
            pygame.draw.circle(surf, edge, (x, y), r + 2 * R)
            pygame.draw.circle(surf, (255, 255, 255), (x, y), r)
            self._req_icon(surf, req["type"], x, y, R)
            pygame.draw.circle(surf, edge, (x + r * 0.8, y - r * 0.8), 8 * R)
            n = str(req["left"])
            f = self._num_font(R)
            t = f.render(n, True, (255, 255, 255))
            surf.blit(t, t.get_rect(center=(x + r * 0.8, y - r * 0.8)))
            self.request_rects.append((pygame.Rect(x / R - 18, y / R - 18, 36, 36), b))

    def _num_font(self, R):
        f = self.book.views.get(("numfont", R))
        if f is None:
            from .ui import _real_font
            f = self.book.views[("numfont", R)] = _real_font(15, True, R)
        return f

    @staticmethod
    def _req_icon(surf, kind, x, y, R):
        s = R
        if kind == "green":
            pygame.draw.rect(surf, (120, 84, 50), (x - 1.5 * s, y + 1 * s, 3 * s, 7 * s))
            pygame.draw.circle(surf, (70, 160, 70), (x, y - 2 * s), 7 * s)
        elif kind == "shop":
            pygame.draw.rect(surf, (236, 140, 50), (x - 7 * s, y - 3 * s, 14 * s, 11 * s), border_radius=int(2 * s))
            pygame.draw.arc(surf, (150, 80, 30), (x - 4 * s, y - 8 * s, 8 * s, 9 * s), 0, math.pi, max(1, int(2 * s)))
        elif kind == "school":
            pygame.draw.rect(surf, (250, 220, 140), (x - 7 * s, y - 1 * s, 14 * s, 9 * s))
            pygame.draw.polygon(surf, (200, 70, 50), [(x - 9 * s, y), (x, y - 8 * s), (x + 9 * s, y)])
            pygame.draw.rect(surf, (60, 110, 160), (x - 2 * s, y + 3 * s, 4 * s, 5 * s))
        elif kind == "power":
            pts = [(x + 2 * s, y - 9 * s), (x - 5 * s, y + 1 * s), (x, y + 1 * s), (x - 2 * s, y + 9 * s), (x + 5 * s, y - 2 * s), (x, y - 2 * s)]
            pygame.draw.polygon(surf, (246, 196, 40), pts)
        elif kind == "smog":
            for dx, dy, rr in ((-4, 1, 5), (3, -2, 6), (6, 3, 4)):
                pygame.draw.circle(surf, (140, 140, 140), (x + dx * s, y + dy * s), rr * s)
        elif kind == "water":
            pygame.draw.circle(surf, (60, 150, 230), (x, y + 2 * s), 6 * s)
            pygame.draw.polygon(surf, (60, 150, 230), [(x, y - 9 * s), (x - 5.5 * s, y + 1 * s), (x + 5.5 * s, y + 1 * s)])
        elif kind == "bus":
            pygame.draw.rect(surf, (64, 164, 104), (x - 8 * s, y - 6 * s, 16 * s, 11 * s), border_radius=int(2 * s))
            pygame.draw.rect(surf, (200, 236, 250), (x - 6 * s, y - 4 * s, 12 * s, 4 * s))
            for dx in (-4, 4):
                pygame.draw.circle(surf, (40, 40, 44), (x + dx * s, y + 6 * s), 2.2 * s)
        else:   # nhà rộng hơn: mũi tên lên
            pygame.draw.polygon(surf, (60, 170, 80), [(x, y - 9 * s), (x + 8 * s, y), (x + 3 * s, y), (x + 3 * s, y + 8 * s),
                                                      (x - 3 * s, y + 8 * s), (x - 3 * s, y), (x - 8 * s, y)])

    def _draw_overlay(self, surf, ht, hh):
        """Tô màu bán trong suốt lên từng ô theo lớp bản đồ đang bật."""
        W, H = surf.get_size()
        if self._ov_layer is None or self._ov_layer.get_size() != (W, H):
            self._ov_layer = pygame.Surface((W, H), pygame.SRCALPHA)
        layer = self._ov_layer
        layer.fill((0, 0, 0, 0))
        ox, oy = self.ox, self.oy
        e = 0.47
        occ = self.city.occ
        for (x, y), col in self.overlay_tiles.items():
            col = access.cb(col)
            cx, cy = (x - y) * ht + ox, (x + y) * hh + oy
            if -ht < cx < W + ht and -hh < cy < H + hh:
                pts = [(cx, cy - 2 * hh * e), (cx + 2 * ht * e, cy), (cx, cy + 2 * hh * e), (cx - 2 * ht * e, cy)]
                if (x, y) in occ:     # ô có công trình: phủ nhạt hơn + viền đậm để vẫn thấy nhà
                    pygame.draw.polygon(layer, col[:3] + (int(col[3] * 0.55),), pts)
                    pygame.draw.polygon(layer, col[:3] + (230,), pts, max(2, int(3 * self.k * 3)))
                else:
                    pygame.draw.polygon(layer, col, pts)
        surf.blit(layer, (0, 0))

    def _draw_sparkles(self, surf):
        if not self.sparkles:
            return
        m, ox, oy = self.m, self.ox, self.oy
        W, H = surf.get_size()
        for x, y, ph in self.sparkles:
            b = math.sin(self.time * 1.7 + ph)
            if b < 0.72:
                continue
            px, py = (x - y) * HW * m + ox, (x + y) * HH * m + oy
            if 0 <= px < W and 0 <= py < H:
                L = (b - 0.72) * 40 * self.k + 1
                pygame.draw.line(surf, (244, 252, 255), (px - L, py), (px + L, py), 1)
                pygame.draw.line(surf, (244, 252, 255), (px, py - L * 0.45), (px, py + L * 0.45), 1)
        self._draw_sailboats(surf)

    def _draw_sailboats(self, surf):
        """Vài thuyền buồm chạy chậm ngoài khơi, nhấp nhô theo sóng (chỉ là hình ảnh)."""
        from .render_ground import draw_boat
        from .render import SEA_OFF, GROUND_MARGIN
        n = self.city.size
        if not hasattr(self, "sail"):
            lo, hi = -GROUND_MARGIN + 0.5, n + GROUND_MARGIN - 1.5
            d = SEA_OFF + 1.6
            self.sail = [(lo, -d, 1, 0, 0.18, (240, 240, 236)), (hi, n - 1 + d, -1, 0, 0.14, (220, 80, 60)),
                         (-d, hi, 0, -1, 0.16, (70, 130, 200)), (n - 1 + d, lo, 0, 1, 0.12, (250, 250, 246))]
            self.sail_span = hi - lo
        m, ox, oy = self.m, self.ox, self.oy
        W, H = surf.get_size()
        for x0, y0, dx, dy, v, col in self.sail:
            t = (self.time * v) % self.sail_span
            x, y = x0 + dx * t, y0 + dy * t
            px, py = (x - y) * HW * m + ox, (x + y) * HH * m + oy + math.sin(self.time * 1.3 + x0) * 2 * self.k
            if -80 < px < W + 80 and -80 < py < H + 80:
                draw_boat(surf, px, py, self.k * 1.1, col, dx - dy < 0, sail=True)

    def _draw_wear(self, surf, R):
        """Dấu "!" cam trên công trình xuống cấp, đỏ trên công trình đã hỏng hẳn."""
        city = self.city
        for b in city.grid.values():
            worn, broken = city.is_worn(b), city.is_broken(b)
            if not (worn or broken) or (b.x, b.y) in self.sites:
                continue
            tx, ty = self.center(b.x, b.y, (b.w, b.h))
            wx = (tx - ty) * HW * self.m + self.ox + 26 * R
            wy = (tx + ty) * HH * self.m + self.oy - min(self.book.top(b.kind, b.level, b.abandoned) * self.k,
                                                         250 * self.k) * 0.6
            r = int(11 * R)
            col = (214, 60, 52) if broken else (240, 150, 50)
            pygame.draw.circle(surf, (255, 255, 255), (int(wx), int(wy)), r + max(1, int(2 * R)))
            pygame.draw.circle(surf, col, (int(wx), int(wy)), r)
            lw = max(2, int(3 * R))
            pygame.draw.line(surf, (255, 255, 255), (wx, wy - r * 0.55), (wx, wy + r * 0.15), lw)
            pygame.draw.circle(surf, (255, 255, 255), (int(wx), int(wy + r * 0.5)), max(1, lw // 2 + 1))

    def _draw_bubbles(self, surf, R):
        self.bubble_rects = []
        r = 17
        for b in self.city.grid.values():
            if not b.bubble or (b.x, b.y) in self.sites:
                continue
            k = self.k
            top = self.book.top(b.kind, b.level, b.abandoned)
            tx, ty = self.center(b.x, b.y, (b.w, b.h))
            wx = (tx - ty) * HW * self.m + self.ox
            wy = (tx + ty) * HH * self.m + self.oy
            bob = math.sin(self.time * 3 + b.x) * 4 * R
            # bong bóng nằm trên nóc, riêng công trình rất cao thì hạ xuống để không che HUD
            py = wy - min(top * k, 250 * k) - (r + 6) * R + bob
            kind = b.bubble[0]
            spr = self.bubbles.get((kind, R))
            if spr is None:
                spr = self.bubbles[(kind, R)] = art.bubble_surface(kind, r * R)
            surf.blit(spr, spr.get_rect(center=(wx, py)), special_flags=PREMUL)
            lx, ly = wx / R, py / R
            self.bubble_rects.append((pygame.Rect(lx - r, ly - r, 2 * r, 2 * r), b))

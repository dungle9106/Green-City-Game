"""Đồ họa isometric vẽ hoàn toàn bằng code (không cần file ảnh) – phong cách giống Green City.

- Mặt đất: cỏ, đường nhựa có vạch, vỉa hè, vạch qua đường, viền đất quanh đảo.
- Công trình: hộp isometric có cửa sổ, mái, cây xanh, tua-bin quay, pin mặt trời…
- Hiệu ứng: khói nhà máy, bụi ô nhiễm quanh nhà bị bỏ hoang, bong bóng $/lá,
  xe chạy trên đường, lớp sương khói khi AQI cao.
"""
import math
import random

import pygame

from .config import TILE_W, TILE_H, COL
from .city import road_lines

HW, HH = TILE_W // 2, TILE_H // 2

# Diện mạo từng vùng đất. inner/outer: số cây mỗi ô trong/ngoài bản đồ; pine: tỉ lệ cây lá kim.
LAND_LOOK = {
    "dong_bang": {"grass": (120, 186, 72), "grass2": (112, 178, 66), "edge": (88, 150, 52), "shadow": (60, 110, 45),
                  "tree": (70, 150, 60), "pine_col": (40, 120, 60), "inner": (0, 0, 1, 1, 2), "outer": (0, 1, 1, 2, 3),
                  "pine": 0.35, "water": None},
    "ven_bien": {"grass": (150, 196, 96), "grass2": (142, 188, 90), "edge": (116, 160, 74), "shadow": (96, 136, 62),
                 "tree": (56, 160, 96), "pine_col": (50, 130, 90), "inner": (0, 0, 0, 1), "outer": (0, 0, 1, 1, 2),
                 "pine": 0.1, "water": (64, 156, 206), "shore": (232, 216, 164)},
    "cao_nguyen": {"grass": (96, 160, 84), "grass2": (88, 150, 78), "edge": (68, 124, 62), "shadow": (52, 96, 48),
                   "tree": (60, 128, 70), "pine_col": (30, 100, 62), "inner": (0, 1, 1, 2), "outer": (1, 2, 2, 3),
                   "pine": 0.85, "water": None},
    "ngap_man": {"grass": (112, 156, 92), "grass2": (104, 146, 88), "edge": (82, 122, 74), "shadow": (70, 104, 66),
                 "tree": (38, 118, 74), "pine_col": (34, 104, 72), "inner": (0, 1, 1, 2), "outer": (0, 1, 2, 3),
                 "pine": 0.0, "water": (84, 142, 138), "shore": (126, 116, 86)},
    "kho_han": {"grass": (212, 184, 120), "grass2": (204, 174, 112), "edge": (176, 146, 92), "shadow": (168, 138, 88),
                "tree": (138, 150, 72), "pine_col": (112, 128, 66), "inner": (0, 0, 0, 0, 1), "outer": (0, 0, 0, 1),
                "pine": 0.1, "water": None},
    "thung_lung": {"grass": (158, 192, 78), "grass2": (150, 184, 72), "edge": (124, 156, 60), "shadow": (104, 134, 52),
                   "tree": (196, 160, 60), "pine_col": (70, 130, 60), "inner": (0, 0, 1, 1, 2), "outer": (1, 1, 2, 3),
                   "pine": 0.3, "water": None},
}
SPR_W, SPR_H = TILE_W + 16, 200
ANCHOR = (SPR_W // 2, SPR_H - HH - 6)  # vị trí tâm ô trong sprite


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def diamond(cx, cy, fw=HW, fh=HH):
    return [(cx, cy - fh), (cx + fw, cy), (cx, cy + fh), (cx - fw, cy)]


# ---------------------------------------------------------------- primitives
def box(s, cx, cy, fw, fh, h, color, top=None, outline=True):
    N, E, S, W = (cx, cy - fh), (cx + fw, cy), (cx, cy + fh), (cx - fw, cy)
    left = [W, S, (S[0], S[1] - h), (W[0], W[1] - h)]
    right = [S, E, (E[0], E[1] - h), (S[0], S[1] - h)]
    topp = [(N[0], N[1] - h), (E[0], E[1] - h), (S[0], S[1] - h), (W[0], W[1] - h)]
    pygame.draw.polygon(s, shade(color, 0.86), left)
    pygame.draw.polygon(s, shade(color, 0.66), right)
    pygame.draw.polygon(s, top or shade(color, 1.08), topp)
    if outline:
        oc = shade(color, 0.45)
        pygame.draw.lines(s, oc, False, [(W[0], W[1] - h), W, S, E, (E[0], E[1] - h)], 1)
        pygame.draw.line(s, oc, S, (S[0], S[1] - h), 1)
        pygame.draw.polygon(s, oc, topp, 1)
    return topp


def face_quad(cx, cy, fw, fh, face, u0, u1, v0, v1):
    if face == "L":
        a, b = (cx - fw, cy), (cx, cy + fh)
    else:
        a, b = (cx, cy + fh), (cx + fw, cy)

    def p(u, v):
        return (a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1]) - v)
    return [p(u0, v0), p(u1, v0), p(u1, v1), p(u0, v1)]


def windows(s, cx, cy, fw, fh, h, rows, cols, color, z0=4, frame=None, lit=None, rng=None, wfill=0.6):
    for face, k in (("L", 1.0), ("R", 0.78)):
        for j in range(rows):
            span = (h - z0 - 3) / rows
            v0 = z0 + j * span + span * 0.2
            v1 = v0 + span * wfill
            for i in range(cols):
                u0 = (i + 0.18) / cols
                u1 = (i + 0.82) / cols
                c = color
                if lit and rng and rng.random() < 0.18:
                    c = lit
                pygame.draw.polygon(s, shade(c, k), face_quad(cx, cy, fw, fh, face, u0, u1, v0, v1))


def hip_roof(s, cx, cy, fw, fh, h, rh, color):
    apex = (cx, cy - h - rh)
    N, E, S, W = (cx, cy - fh - h), (cx + fw + 2, cy - h), (cx, cy + fh - h + 1), (cx - fw - 2, cy - h)
    pygame.draw.polygon(s, shade(color, 1.1), [N, W, apex])
    pygame.draw.polygon(s, shade(color, 0.9), [E, N, apex])
    pygame.draw.polygon(s, color, [W, S, apex])
    pygame.draw.polygon(s, shade(color, 0.7), [S, E, apex])
    pygame.draw.lines(s, shade(color, 0.45), True, [W, S, E, apex], 1)
    pygame.draw.line(s, shade(color, 0.45), S, apex, 1)


def tree_round(s, x, y, r, col=(70, 150, 60), ground=(60, 110, 45)):
    pygame.draw.ellipse(s, ground, (x - r, y - 3, r * 2, 6))
    pygame.draw.rect(s, (110, 80, 50), (x - 1, y - r - 2, 3, r + 2))
    pygame.draw.circle(s, shade(col, 0.7), (x + 1, y - r - 3), r)
    pygame.draw.circle(s, col, (x - 1, y - r - 5), r - 1)
    pygame.draw.circle(s, shade(col, 1.3), (x - r // 3 - 1, y - r - 7), max(2, r // 3))


def tree_pine(s, x, y, h, col=(40, 120, 60), ground=(50, 100, 40)):
    pygame.draw.ellipse(s, ground, (x - h // 4, y - 2, h // 2, 5))
    pygame.draw.rect(s, (100, 70, 45), (x - 1, y - 4, 3, 5))
    for i in range(3):
        w = h * (0.32 - i * 0.07)
        yb = y - 3 - i * h * 0.24
        pygame.draw.polygon(s, shade(col, 0.8 + i * 0.12), [(x - w, yb), (x + w, yb), (x, yb - h * 0.42)])
        pygame.draw.polygon(s, shade(col, 0.6 + i * 0.1), [(x, yb), (x + w, yb), (x, yb - h * 0.42)])


def plate(s, cx, cy, color, k=0.92):
    pygame.draw.polygon(s, color, diamond(cx, cy, int(HW * k), int(HH * k)))
    pygame.draw.polygon(s, shade(color, 0.8), diamond(cx, cy, int(HW * k), int(HH * k)), 1)


def cylinder(s, x, ybase, r, h, color, stripes=False):
    pygame.draw.rect(s, shade(color, 0.85), (x - r, ybase - h, r * 2, h))
    pygame.draw.rect(s, shade(color, 0.65), (x, ybase - h, r, h))
    if stripes:
        for i in range(0, h, 8):
            pygame.draw.rect(s, (230, 230, 230), (x - r, ybase - h + i, r * 2, 3))
    pygame.draw.ellipse(s, shade(color, 1.1), (x - r, ybase - h - r // 2, r * 2, r))
    pygame.draw.ellipse(s, (50, 50, 50), (x - r + 2, ybase - h - r // 2 + 1, r * 2 - 4, r - 2))


# ---------------------------------------------------------------- sprites
class SpriteBook:
    """Tạo & cache sprite cho từng loại công trình (kind, level, bỏ hoang)."""

    def __init__(self):
        self.cache = {}
        # điểm phụ (tâm cánh quạt, ống khói…) tương đối so với tâm ô
        self.hubs = {"windmill": [(0, -66, 22)], "windplant": [(-14, -46, 13), (10, -54, 13), (18, -36, 11)]}
        self.smoke = {"factory": [(-10, -66), (2, -72)], "coal": [(16, -78), (-12, -56)]}

    def get(self, kind, level=0, abandoned=False):
        key = (kind, level, abandoned)
        if key not in self.cache:
            s = pygame.Surface((SPR_W, SPR_H), pygame.SRCALPHA)
            getattr(self, "_" + kind)(s, ANCHOR[0], ANCHOR[1], level)
            if abandoned:
                s = self._ruin(s)
            self.cache[key] = s
        return self.cache[key]

    def thumb(self, kind):
        """Sprite tĩnh cho thẻ xây dựng (vẽ sẵn cánh quạt)."""
        key = ("thumb", kind)
        if key not in self.cache:
            t = self.get(kind).copy()
            for (dx, dy, L) in self.hubs.get(kind, []):
                hx, hy = ANCHOR[0] + dx, ANCHOR[1] + dy
                for k in range(3):
                    a = 0.4 + k * 2 * math.pi / 3
                    pygame.draw.line(t, (235, 235, 235), (hx, hy), (hx + L * math.cos(a), hy + L * math.sin(a) * 0.9), 3)
            self.cache[key] = t
        return self.cache[key]

    def _ruin(self, s):
        try:
            g = pygame.transform.grayscale(s)
        except AttributeError:
            g = s.copy()
            g.fill((150, 150, 150, 255), special_flags=pygame.BLEND_RGBA_MULT)
        dark = pygame.Surface(g.get_size(), pygame.SRCALPHA)
        dark.fill((150, 140, 125, 255))
        g.blit(dark, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        r = random.Random(7)
        cx, cy = ANCHOR
        for _ in range(4):
            x = cx + r.randint(-18, 18)
            y = cy - r.randint(10, 40)
            pts = [(x, y)]
            for _ in range(3):
                x += r.randint(-4, 4)
                y += r.randint(3, 7)
                pts.append((x, y))
            pygame.draw.lines(g, (40, 36, 32, 255), False, pts, 1)
        return g

    # --- dân cư
    def _house(self, s, cx, cy, lv):
        if lv == 0:
            plate(s, cx, cy, (150, 200, 110))
            pygame.draw.polygon(s, (190, 190, 180), [(cx - 4, cy + 12), (cx + 4, cy + 12), (cx + 2, cy + 6), (cx - 2, cy + 6)])
            box(s, cx - 2, cy - 1, 18, 9, 16, (240, 226, 196))
            windows(s, cx - 2, cy - 1, 18, 9, 16, 1, 2, (90, 140, 190), z0=3)
            pygame.draw.polygon(s, (120, 80, 50), face_quad(cx - 2, cy - 1, 18, 9, "L", 0.42, 0.58, 0, 9))
            hip_roof(s, cx - 2, cy - 1, 18, 9, 16, 14, (205, 82, 62))
            tree_round(s, cx + 20, cy + 4, 6)
            tree_round(s, cx - 22, cy + 2, 5, (90, 160, 70))
        elif lv == 1:
            plate(s, cx, cy, (200, 200, 190))
            box(s, cx, cy, 24, 12, 46, (176, 150, 128))
            windows(s, cx, cy, 24, 12, 46, 4, 3, (110, 160, 205), lit=(255, 235, 160), rng=random.Random(3))
            for j in range(4):  # ban công
                v = 6 + j * 10
                pygame.draw.polygon(s, (235, 235, 235), face_quad(cx, cy, 24, 12, "L", 0.05, 0.95, v, v + 1.5))
            box(s, cx + 6, cy - 46 - 2, 7, 3, 6, (150, 130, 110))
            tree_round(s, cx - 22, cy + 6, 6)
        else:
            plate(s, cx, cy, (205, 210, 205))
            box(s, cx, cy, 24, 12, 88, (226, 232, 240))
            windows(s, cx, cy, 24, 12, 88, 8, 3, (80, 140, 205), lit=(190, 225, 255), rng=random.Random(5))
            for v in (30, 60):
                pygame.draw.polygon(s, (240, 150, 60), face_quad(cx, cy, 24, 12, "L", 0, 1, v, v + 3))
                pygame.draw.polygon(s, (200, 120, 50), face_quad(cx, cy, 24, 12, "R", 0, 1, v, v + 3))
            pygame.draw.polygon(s, (110, 180, 80), diamond(cx, cy - 88, 18, 9))
            tree_round(s, cx - 6, cy - 86, 4)
            tree_round(s, cx + 7, cy - 88, 4, (90, 170, 70))
            pygame.draw.circle(s, (240, 240, 240), (cx + 12, cy - 98), 3)

    # --- thương mại
    def _office(self, s, cx, cy, lv):
        plate(s, cx, cy, (200, 202, 200))
        h, floors = ((60, 6), (78, 8), (100, 10))[lv]
        box(s, cx, cy, 26, 13, h, (232, 236, 240))
        for j in range(floors):
            v = 6 + j * 9
            for face, k in (("L", 1), ("R", 0.78)):
                pygame.draw.polygon(s, shade((70, 170, 190), k), face_quad(cx, cy, 26, 13, face, 0.06, 0.94, v, v + 5))
        pygame.draw.polygon(s, (240, 140, 50), face_quad(cx, cy, 26, 13, "L", 0.44, 0.56, 0, h))
        box(s, cx - 4, cy - h - 2, 10, 5, 10, (200, 205, 210))
        pygame.draw.line(s, (90, 90, 90), (cx + 8, cy - h - 4), (cx + 8, cy - h - 24), 2)
        pygame.draw.circle(s, (230, 60, 50), (cx + 8, cy - h - 25), 2)

    def _mall(self, s, cx, cy, lv):
        plate(s, cx, cy, (210, 205, 195), 0.98)
        box(s, cx, cy, 29, 14, 26, (245, 214, 150))
        windows(s, cx, cy, 29, 14, 26, 1, 4, (100, 175, 210), z0=3, wfill=0.7)
        box(s, cx - 3, cy - 27, 18, 9, 16, (160, 210, 230))
        for face, k in (("L", 1), ("R", 0.75)):
            pygame.draw.polygon(s, shade((220, 60, 60), k), face_quad(cx, cy, 29, 14, face, 0.0, 1.0, 20, 25))
        pygame.draw.polygon(s, (255, 255, 255), face_quad(cx, cy, 29, 14, "L", 0.3, 0.7, 21, 24))
        if lv >= 1:  # tầng mở rộng
            box(s, cx - 3, cy - 43, 13, 6, 14, (245, 214, 150))
        if lv >= 2:
            box(s, cx - 3, cy - 57, 9, 4, 14, (160, 210, 230))
        sign_y = cy - (52, 66, 80)[lv]
        pygame.draw.circle(s, (250, 200, 60), (cx - 3, sign_y), 5)
        pygame.draw.circle(s, (230, 60, 60), (cx - 3, sign_y), 5, 2)

    # --- sinh thái
    def _walkway(self, s, cx, cy, lv):
        plate(s, cx, cy, (226, 214, 186), 0.96)
        for t in (-0.5, 0, 0.5):
            pygame.draw.line(s, (200, 186, 156), (cx - HW * 0.9 + (1 + t) * HW * 0.45, cy - (1 + t) * HH * 0.45 + HH * 0.45 * 0),
                             (cx + (1 + t) * HW * 0.45 - HW * 0.45, cy + HH * 0.9 - (1 + t) * HH * 0.45), 1)
        for (dx, dy, c) in ((-14, 0, (230, 90, 120)), (12, 6, (250, 210, 60)), (0, -8, (230, 120, 200)), (16, -4, (255, 255, 255))):
            for k in range(4):
                pygame.draw.circle(s, c, (cx + dx + (k % 2) * 3, cy + dy + (k // 2) * 2), 1)
        tree_round(s, cx - 18, cy - 2, 6)
        tree_round(s, cx + 18, cy + 2, 6, (90, 165, 70))
        for x, y in ((cx - 4, cy - 6), (cx + 6, cy + 8)):
            pygame.draw.line(s, (60, 60, 60), (x, y), (x, y - 16), 1)
            pygame.draw.circle(s, (255, 240, 180), (x, y - 17), 2)
        pygame.draw.rect(s, (140, 90, 50), (cx + 2, cy - 2, 8, 2))

    def _park(self, s, cx, cy, lv):
        plate(s, cx, cy, (100, 175, 70), 0.98)
        pygame.draw.polygon(s, (220, 205, 170), [(cx - HW * 0.9, cy), (cx - HW * 0.75, cy - 2), (cx + HW * 0.9, cy), (cx + HW * 0.75, cy + 2)])
        pygame.draw.ellipse(s, (200, 200, 200), (cx - 9, cy - 4, 18, 9))
        pygame.draw.ellipse(s, (90, 170, 230), (cx - 7, cy - 3, 14, 6))
        pygame.draw.line(s, (180, 220, 250), (cx, cy), (cx, cy - 8), 2)
        for (dx, dy, r) in ((-18, -4, 7), (16, -6, 7), (-6, 9, 6), (12, 8, 6), (0, -12, 6)):
            tree_round(s, cx + dx, cy + dy, r, (60 + (dx % 30), 150, 60))

    def _forest(self, s, cx, cy, lv):
        plate(s, cx, cy, (70, 140, 60), 0.98)
        r = random.Random(11)
        pts = [(r.uniform(-0.8, 0.8), r.uniform(-0.8, 0.8)) for _ in range(9)]
        pts = sorted(pts, key=lambda p: p[0] + p[1])
        for u, v in pts:
            x = cx + (u - v) * HW * 0.55
            y = cy + (u + v) * HH * 0.55
            tree_pine(s, int(x), int(y), r.randint(22, 32), (40 + r.randint(0, 30), 120 + r.randint(0, 30), 55))

    # --- năng lượng
    def _windmill(self, s, cx, cy, lv):
        plate(s, cx, cy, (140, 196, 100))
        pygame.draw.ellipse(s, (180, 180, 180), (cx - 6, cy - 3, 12, 6))
        pygame.draw.polygon(s, (245, 245, 245), [(cx - 3, cy), (cx + 3, cy), (cx + 1, cy - 66), (cx - 1, cy - 66)])
        pygame.draw.line(s, (200, 200, 200), (cx + 2, cy), (cx + 1, cy - 66), 1)
        pygame.draw.rect(s, (230, 230, 230), (cx - 4, cy - 70, 10, 6))

    def _windplant(self, s, cx, cy, lv):
        plate(s, cx, cy, (150, 200, 110), 0.98)
        pygame.draw.rect(s, (220, 220, 220), (cx - 6, cy - 2, 14, 8))
        for (dx, dy, _r) in self.hubs["windplant"]:
            base = {-14: 2, 10: -6, 18: 10}[dx]
            pygame.draw.line(s, (245, 245, 245), (cx + dx, cy + base), (cx + dx, cy + dy), 3)
            pygame.draw.rect(s, (230, 230, 230), (cx + dx - 3, cy + dy - 3, 7, 4))

    def _solar(self, s, cx, cy, lv):
        plate(s, cx, cy, (190, 190, 180), 0.98)
        for row in range(4):
            for col in range(2):
                u = -0.7 + row * 0.42
                v = -0.6 + col * 0.65
                x = cx + (u - v) * HW * 0.85
                y = cy + (u + v) * HH * 0.85
                pts = [(x - 12, y), (x, y - 6), (x + 9, y - 12), (x - 3, y - 6 - 2)]
                pts = [(x - 11, y - 1), (x + 1, y + 5), (x + 9, y - 6), (x - 3, y - 12)]
                pygame.draw.line(s, (90, 90, 90), (x, y + 4), (x, y - 2), 1)
                pygame.draw.polygon(s, (40, 70, 140), pts)
                pygame.draw.line(s, (120, 160, 220), pts[0], pts[2], 1)
                pygame.draw.line(s, (120, 160, 220), pts[1], pts[3], 1)
                pygame.draw.polygon(s, (170, 200, 240), pts, 1)

    def _coal(self, s, cx, cy, lv):
        plate(s, cx, cy, (120, 118, 110), 0.98)
        box(s, cx - 8, cy + 2, 16, 8, 26, (130, 92, 80))
        windows(s, cx - 8, cy + 2, 16, 8, 26, 2, 2, (60, 50, 50), z0=4)
        # tháp giải nhiệt
        tx, ty = cx + 12, cy - 4
        pts = [(tx - 14, ty), (tx - 9, ty - 22), (tx - 11, ty - 38), (tx + 11, ty - 38), (tx + 9, ty - 22), (tx + 14, ty)]
        pygame.draw.polygon(s, (200, 200, 195), pts)
        pygame.draw.polygon(s, (165, 165, 160), [(tx, ty), (tx + 14, ty), (tx + 9, ty - 22), (tx + 11, ty - 38), (tx, ty - 38)])
        pygame.draw.ellipse(s, (90, 90, 90), (tx - 11, ty - 41, 22, 6))
        cylinder(s, cx - 12, cy - 22, 3, 34, (200, 70, 60), stripes=True)

    def _factory(self, s, cx, cy, lv):
        plate(s, cx, cy, (150, 150, 145), 0.98)
        box(s, cx, cy, 26, 13, 24, (176, 176, 168))
        windows(s, cx, cy, 26, 13, 24, 1, 4, (90, 110, 120), z0=4)
        for i in range(4):  # mái răng cưa
            u = i / 4.0
            p = face_quad(cx, cy, 26, 13, "L", u, u + 0.25, 24, 24)
            x0, y0 = p[0]
            x1, y1 = p[1]
            pygame.draw.polygon(s, (150, 150, 145), [(x0 + 13, y0 - 6), (x1 + 13, y1 - 6), (x1 + 13, y1 - 14)])
        cylinder(s, cx - 10, cy - 18, 4, 44, (210, 70, 60), stripes=True)
        cylinder(s, cx + 2, cy - 22, 4, 46, (210, 70, 60), stripes=True)
        cylinder(s, cx + 18, cy + 4, 7, 16, (190, 200, 205))
        pygame.draw.polygon(s, (250, 210, 50), face_quad(cx, cy, 26, 13, "R", 0.3, 0.7, 14, 18))

    def _recycle(self, s, cx, cy, lv):
        plate(s, cx, cy, (190, 200, 185), 0.98)
        box(s, cx - 2, cy - 1, 22, 11, 24, (100, 175, 100))
        windows(s, cx - 2, cy - 1, 22, 11, 24, 1, 3, (230, 240, 230), z0=5)
        top = (cx - 2, cy - 1 - 24)
        for i in range(3):
            a = i * 2 * math.pi / 3 - math.pi / 2
            x, y = top[0] + 7 * math.cos(a), top[1] + 3.5 * math.sin(a)
            pygame.draw.circle(s, (255, 255, 255), (int(x), int(y)), 2)
        pygame.draw.ellipse(s, (255, 255, 255), (top[0] - 8, top[1] - 4, 16, 8), 1)
        for i, c in enumerate(((60, 120, 220), (250, 200, 50), (60, 170, 80))):
            box(s, cx + 6 + i * 6, cy + 10 - i * 3, 3, 2, 7, c)


# ---------------------------------------------------------------- particle / effects
class Particles:
    def __init__(self):
        self.items = []
        self.puffs = {}

    def puff(self, r, color, a):
        key = (r, color, a)
        if key not in self.puffs:
            p = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(p, color + (a,), (r, r), r)
            pygame.draw.circle(p, shade(color, 1.12) + (a,), (r - r // 3, r - r // 3), r // 2)
            self.puffs[key] = p
        return self.puffs[key]

    def emit(self, wx, wy, kind):
        if kind == "smoke":
            self.items.append([wx, wy, random.uniform(0.15, 0.4), random.uniform(-0.7, -0.4), 0.0, 3.2, (120, 115, 105)])
        else:  # dust quanh nhà bỏ hoang
            self.items.append([wx + random.uniform(-20, 20), wy + random.uniform(-6, 6), random.uniform(-0.2, 0.2),
                               random.uniform(-0.25, -0.1), 0.0, 2.6, (160, 130, 90)])

    def update(self, dt):
        k = dt * 60
        for p in self.items:
            p[0] += p[2] * k
            p[1] += p[3] * k
            p[4] += dt
        self.items = [p for p in self.items if p[4] < p[5]]

    def draw(self, surf, camx, camy):
        for x, y, _vx, _vy, age, life, col in self.items:
            t = age / life
            r = int(5 + t * 14)
            a = int(170 * (1 - t))
            if a <= 8:
                continue
            p = self.puff(r, col, max(10, a // 12 * 12))
            surf.blit(p, (x + camx - r, y + camy - r))


class Car:
    COLORS = [(220, 60, 50), (60, 120, 220), (245, 245, 240), (250, 200, 60), (80, 80, 90), (80, 170, 90)]

    def __init__(self, size, rng):
        lines = road_lines(size)
        self.axis = rng.choice("xy")
        self.line = rng.choice(lines)
        self.pos = rng.uniform(0, size - 1)
        self.dir = rng.choice((-1, 1))
        self.speed = rng.uniform(0.8, 1.6)
        self.color = rng.choice(self.COLORS)
        self.size = size

    def update(self, dt):
        self.pos += self.dir * self.speed * dt
        if self.pos < -0.4 or self.pos > self.size - 0.6:
            self.dir *= -1

    def tile(self):
        lane = 0.18 * self.dir
        if self.axis == "x":
            return self.pos, self.line + lane
        return self.line - lane, self.pos


# ---------------------------------------------------------------- renderer
class Renderer:
    def __init__(self, city):
        self.city = city
        self.book = SpriteBook()
        self.fx = Particles()
        self.angle = 0.0
        self.time = 0.0
        self.rng = random.Random(42)
        self.cars = []
        self.margin = 5
        self.look = LAND_LOOK.get(city.land_id, LAND_LOOK["dong_bang"])
        self.backdrop = self.look["water"] or self.look["grass2"]
        self._build_ground()
        self.bubble_rects = []
        self.smog = None

    # tọa độ thế giới (pixel) của tâm ô
    @staticmethod
    def world(x, y):
        return (x - y) * HW, (x + y) * HH

    def screen_to_tile(self, sx, sy, camx, camy):
        wx, wy = sx - camx, sy - camy
        a = wx / HW
        b = wy / HH
        x = (a + b) / 2.0
        y = (b - a) / 2.0
        return int(math.floor(x + 0.5)), int(math.floor(y + 0.5))

    def _build_ground(self):
        n, m = self.city.size, self.margin
        xs, ys = [], []
        for x in (-m, n + m):
            for y in (-m, n + m):
                wx, wy = self.world(x, y)
                xs.append(wx)
                ys.append(wy)
        self.gx0, self.gy0 = min(xs) - HW, min(ys) - HH
        w, h = max(xs) - min(xs) + TILE_W, max(ys) - min(ys) + TILE_H + 30
        g = pygame.Surface((int(w), int(h)))
        look = self.look
        g.fill(self.backdrop)
        roads = self.city.roads
        rl = set(road_lines(n))
        r = random.Random(5)
        self.decor = {}
        for x in range(-m, n + m):
            for y in range(-m, n + m):
                wx, wy = self.world(x, y)
                cx, cy = wx - self.gx0, wy - self.gy0
                inside = 0 <= x < n and 0 <= y < n
                if (x, y) in roads:
                    pygame.draw.polygon(g, COL["road"], diamond(cx, cy))
                    hx, hy = x in rl, y in rl
                    if hx and hy:
                        for t in (-0.6, 0.6):  # vạch qua đường
                            for k in range(-2, 3):
                                px, py = cx + t * HW * 0.5 + k * 3, cy + t * HH * 0.5 - k * 1.5
                                pygame.draw.line(g, COL["line"], (px - 2, py - 1), (px + 2, py + 1), 1)
                    elif hy:  # đường chạy theo trục x
                        pygame.draw.line(g, COL["line"], (cx - HW * 0.3, cy - HH * 0.3), (cx + HW * 0.3, cy + HH * 0.3), 2)
                    else:
                        pygame.draw.line(g, COL["line"], (cx + HW * 0.3, cy - HH * 0.3), (cx - HW * 0.3, cy + HH * 0.3), 2)
                    continue
                col = look["grass"] if (x + y) % 2 == 0 else look["grass2"]
                if not inside:
                    col = shade(col, 0.97)
                    off = max(-x, -y, x - n + 1, y - n + 1)  # khoảng cách tới mép bản đồ
                    if look["water"] and off >= 2:
                        wave = 1.0 + 0.03 * ((x * 3 + y * 5) % 3 - 1)
                        pygame.draw.polygon(g, shade(look["water"], wave), diamond(cx, cy))
                        continue
                    if look["water"]:
                        pygame.draw.polygon(g, look["shore"], diamond(cx, cy))
                        continue
                pygame.draw.polygon(g, col, diamond(cx, cy))
                if inside:
                    N, E, S, W = diamond(cx, cy)
                    C = (cx, cy)
                    for (nx, ny), (p1, p2) in (((x - 1, y), (W, N)), ((x + 1, y), (S, E)),
                                               ((x, y - 1), (N, E)), ((x, y + 1), (W, S))):
                        if (nx, ny) in roads:
                            k = 0.22
                            band = [p1, p2, (p2[0] + k * (C[0] - p2[0]), p2[1] + k * (C[1] - p2[1])),
                                    (p1[0] + k * (C[0] - p1[0]), p1[1] + k * (C[1] - p1[1]))]
                            pygame.draw.polygon(g, COL["sidewalk"], band)
                    pygame.draw.polygon(g, look["edge"], diamond(cx, cy), 1)
                # cây trang trí
                cnt = r.choice(look["inner"] if inside else look["outer"])
                self.decor[(x, y)] = [(r.uniform(-0.55, 0.55), r.uniform(-0.55, 0.55), r.randint(5, 8),
                                       r.random() < look["pine"]) for _ in range(cnt)]
        self.ground = g

    def ensure_cars(self):
        want = int(min(26, 3 + self.city.pop / 35))
        while len(self.cars) < want:
            self.cars.append(Car(self.city.size, self.rng))
        if len(self.cars) > want:
            self.cars = self.cars[:want]

    def update(self, dt):
        self.time += dt
        self.angle += dt * 4.0
        self.fx.update(dt)
        self.ensure_cars()
        for c in self.cars:
            c.update(dt)
        city = self.city
        paused = city.policies.is_active("pause_factory")
        for b in city.grid.values():
            if b.kind in self.book.smoke and not (paused and b.kind == "factory"):
                for (dx, dy) in self.book.smoke[b.kind]:
                    if random.random() < dt * 5:
                        wx, wy = self.world(b.x, b.y)
                        self.fx.emit(wx + dx, wy + dy, "smoke")
            if b.abandoned and random.random() < dt * 4:
                wx, wy = self.world(b.x, b.y)
                self.fx.emit(wx, wy - 8, "dust")

    def draw(self, surf, camx, camy, hover=None, ghost=None, selected=None, aura=None):
        city = self.city
        surf.blit(self.ground, (self.gx0 + camx, self.gy0 + camy))
        # vùng ảnh hưởng (aura) khi đặt công trình
        if aura:
            ax, ay, r, good = aura
            hl = (255, 245, 150) if good else (255, 150, 120)
            for x in range(ax - r, ax + r + 1):
                for y in range(ay - r, ay + r + 1):
                    if 0 <= x < city.size and 0 <= y < city.size:
                        wx, wy = self.world(x, y)
                        pygame.draw.polygon(surf, hl, diamond(wx + camx, wy + camy, HW - 4, HH - 2), 2)
        if hover:
            hx, hy, ok = hover
            wx, wy = self.world(hx, hy)
            pygame.draw.polygon(surf, (90, 230, 90) if ok else (240, 80, 70), diamond(wx + camx, wy + camy), 3)
        if selected:
            wx, wy = self.world(selected.x, selected.y)
            pygame.draw.polygon(surf, (255, 230, 60), diamond(wx + camx, wy + camy), 3)

        # gom các đối tượng cần sắp xếp theo chiều sâu
        objs = []
        for (x, y), trees in self.decor.items():
            if (x, y) in city.grid or (x, y) in city.roads:
                continue
            for u, v, rr, pine in trees:
                objs.append((x + y + (u + v) * 0.5, 0, (x, y, u, v, rr, pine)))
        for b in city.grid.values():
            objs.append((b.x + b.y + 0.01, 1, b))
        for c in self.cars:
            tx, ty = c.tile()
            objs.append((tx + ty, 2, c))
        if ghost:
            gx, gy, kind = ghost
            objs.append((gx + gy + 0.02, 3, (gx, gy, kind)))
        objs.sort(key=lambda o: (o[0], o[1]))

        for _d, typ, o in objs:
            if typ == 0:
                x, y, u, v, rr, pine = o
                wx, wy = self.world(x + u * 0.8, y + v * 0.8)
                look = self.look
                if pine:
                    tree_pine(surf, int(wx + camx), int(wy + camy), rr * 4, look["pine_col"], look["shadow"])
                else:
                    tree_round(surf, int(wx + camx), int(wy + camy), rr, look["tree"], look["shadow"])
            elif typ == 1:
                self._draw_building(surf, o, camx, camy)
            elif typ == 2:
                tx, ty = o.tile()
                wx, wy = self.world(tx, ty)
                cx, cy = wx + camx, wy + camy
                if o.axis == "x":
                    box(surf, cx, cy - 1, 7, 5, 5, o.color, outline=False)
                else:
                    box(surf, cx, cy - 1, 5, 4, 5, o.color, outline=False)
                pygame.draw.polygon(surf, (150, 200, 230), diamond(cx, cy - 7, 3, 2))
            else:
                gx, gy, kind = o
                spr = self.book.get(kind, 0).copy()
                spr.set_alpha(170)
                wx, wy = self.world(gx, gy)
                surf.blit(spr, (wx + camx - ANCHOR[0], wy + camy - ANCHOR[1]))

        self.fx.draw(surf, camx, camy)
        self._draw_bubbles(surf, camx, camy)
        self._draw_smog(surf)

    def _draw_building(self, surf, b, camx, camy):
        wx, wy = self.world(b.x, b.y)
        cx, cy = wx + camx, wy + camy
        spr = self.book.get(b.kind, b.level, b.abandoned)
        surf.blit(spr, (cx - ANCHOR[0], cy - ANCHOR[1]))
        hubs = self.book.hubs.get(b.kind)
        if hubs:
            for (dx, dy, L) in hubs:
                hx, hy = cx + dx, cy + dy
                for k in range(3):
                    a = self.angle * (1 + 0.1 * (dx % 3)) + k * 2 * math.pi / 3
                    ex, ey = hx + L * math.cos(a), hy + L * math.sin(a) * 0.9
                    pygame.draw.polygon(surf, (250, 250, 250), [(hx, hy), (ex, ey),
                                                                (hx + 4 * math.cos(a + 0.5), hy + 4 * math.sin(a + 0.5))])
                    pygame.draw.line(surf, (190, 190, 190), (hx, hy), (ex, ey), 1)
                pygame.draw.circle(surf, (210, 210, 210), (int(hx), int(hy)), 2)
        if b.kind == "factory" and self.city.policies.is_active("pause_factory"):
            pygame.draw.circle(surf, (230, 60, 50), (int(cx + 20), int(cy - 40)), 8)
            pygame.draw.rect(surf, (255, 255, 255), (cx + 15, cy - 41, 10, 3))

    def _draw_bubbles(self, surf, camx, camy):
        self.bubble_rects = []
        for b in self.city.grid.values():
            if not b.bubble:
                continue
            wx, wy = self.world(b.x, b.y)
            heights = {"house": [40, 70, 110], "office": [80, 98, 120], "mall": [60, 75, 92]}.get(b.kind, [80])
            h = heights[min(b.level, len(heights) - 1)]
            bob = math.sin(self.time * 3 + b.x) * 4
            x, y = int(wx + camx), int(wy + camy - h - 14 + bob)
            kind, val = b.bubble
            r = 14
            glow = pygame.Surface((r * 2 + 8, r * 2 + 8), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 255, 255, 90), (r + 4, r + 4), r + 4)
            surf.blit(glow, (x - r - 4, y - r - 4))
            if kind == "money":
                pygame.draw.circle(surf, (250, 200, 40), (x, y), r)
                pygame.draw.circle(surf, (200, 140, 20), (x, y), r, 2)
                draw_dollar(surf, x, y, (255, 255, 240))
            else:
                pygame.draw.circle(surf, (245, 255, 240), (x, y), r)
                pygame.draw.circle(surf, (60, 150, 50), (x, y), r, 2)
                draw_leaf(surf, x, y, 9, (90, 190, 70))
            pygame.draw.circle(surf, (255, 255, 255), (x - 5, y - 6), 3)
            self.bubble_rects.append((pygame.Rect(x - r, y - r, 2 * r, 2 * r), b))

    def _draw_smog(self, surf):
        aqi = self.city.aqi
        smog_event = self.city.events.is_active("smog")
        a = 0 if aqi < 70 else min(120, int((aqi - 70) * 0.5))
        if smog_event:
            a = max(a, 110)
        if a <= 0:
            return
        if self.smog is None or self.smog.get_size() != surf.get_size():
            self.smog = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        self.smog.fill((150, 125, 90, a))
        surf.blit(self.smog, (0, 0))


def draw_dollar(s, x, y, col):
    f = _font(18)
    t = f.render("$", True, col)
    s.blit(t, t.get_rect(center=(x, y + 1)))


def draw_leaf(s, x, y, r, col, vein=(60, 130, 50)):
    pts = []
    for i in range(16):
        a = i / 15.0 * math.pi
        pts.append((x - r + 2 * r * i / 15.0, y - math.sin(a) * r * 0.7))
    for i in range(16):
        a = i / 15.0 * math.pi
        pts.append((x + r - 2 * r * i / 15.0, y + math.sin(a) * r * 0.5))
    rot = []
    ang = -0.6
    for px, py in pts:
        dx, dy = px - x, py - y
        rot.append((x + dx * math.cos(ang) - dy * math.sin(ang), y + dx * math.sin(ang) + dy * math.cos(ang)))
    pygame.draw.polygon(s, col, rot)
    pygame.draw.line(s, vein, rot[0], rot[15], 1)


_FONTS = {}


def _font(size, bold=True):
    key = (size, bold)
    if key not in _FONTS:
        _FONTS[key] = pygame.font.Font(None, size)
    return _FONTS[key]

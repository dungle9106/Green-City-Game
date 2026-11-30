"""Họa sĩ vector – các công trình: nhà ở, thương mại, sinh thái, năng lượng, công nghiệp, dịch vụ, hạ tầng,
dịch vụ công. Mỗi hàm _<loại>(c, bậc) vẽ một công trình lên Canvas (xem game/art.py).

Chỉ nạp module này qua game/art.py (art.py nạp lại paint_building, HUBS, SMOKE… ở cuối file)."""
import math
import random

from .config import FOOTPRINTS
from .art import (Canvas, HH, HW, ZS, hash_seed, mix, shade)


# ===================================================================================== nhà ở
CREAM, TERRA = (246, 232, 204), (190, 88, 56)


GREEN_SHUT = (70, 128, 96)


def house0(c):
    c.lawn()
    c.pavers(-0.06, 0.2, 0.08, 0.47, 0.008, 2, 5, (204, 184, 154))
    # sân trước, tường rào thấp
    for u in (-0.42, -0.26, -0.1, 0.12, 0.28):
        c.box(u, 0.425, u + 0.15, 0.445, 0, 0.05, (222, 206, 180), cast=False)
    # nhà trệt
    u0, v0, u1, v1 = -0.3, -0.3, 0.26, 0.2
    L, R = c.box(u0, v0, u1, v1, 0.006, 0.27, CREAM)
    L.rect(0, 1, 0.006, 0.045, (156, 136, 118))
    R.rect(0, 1, 0.006, 0.045, (156, 136, 118))
    L.window(0.07, 0.25, 0.1, 0.235, shutter=GREEN_SHUT)
    L.door(0.46, 0.58, 0.042, 0.215, (120, 76, 46))
    L.window(0.76, 0.93, 0.1, 0.235, shutter=None)
    R.window(0.12, 0.34, 0.1, 0.235, shutter=GREEN_SHUT)
    R.window(0.62, 0.84, 0.1, 0.235, shutter=GREEN_SHUT)
    # mái hiên trên cửa
    c.poly([(-0.08, 0.2, 0.235), (0.1, 0.2, 0.235), (0.1, 0.28, 0.205), (-0.08, 0.28, 0.205)], (178, 84, 54))
    c.line((-0.08, 0.28, 0.205), (0.1, 0.28, 0.205), (240, 230, 214), 2)
    # tầng lầu + sân thượng
    Lu, Ru = c.box(-0.3, -0.3, 0.02, 0.2, 0.27, 0.52, shade(CREAM, 1.02), cast=False)
    Lu.window(0.12, 0.42, 0.34, 0.47, shutter=GREEN_SHUT)
    Lu.window(0.62, 0.9, 0.34, 0.47)
    Ru.window(0.08, 0.3, 0.34, 0.47)
    Ru.door(0.56, 0.74, 0.272, 0.47, (150, 112, 74))
    c.poly([(0.02, -0.3, 0.272), (0.26, -0.3, 0.272), (0.26, 0.2, 0.272), (0.02, 0.2, 0.272)], (206, 170, 132))
    c.cast(-0.3, -0.3, 0.02, 0.2, 0.68)
    # lan can + chậu cây
    for k in range(13):
        v = -0.3 + 0.5 * k / 12
        c.line((0.26, v, 0.272), (0.26, v, 0.34), (86, 92, 96))
    for k in range(10):
        u = 0.02 + 0.24 * k / 9
        c.line((u, 0.2, 0.272), (u, 0.2, 0.34), (86, 92, 96))
    c.line((0.26, -0.3, 0.34), (0.26, 0.2, 0.34), (70, 74, 78), 2)
    c.line((0.02, 0.2, 0.34), (0.26, 0.2, 0.34), (70, 74, 78), 2)
    c.bush(0.16, 0.14, 0.05, (88, 164, 72), 0.272, cast=False)
    c.flowers(0.2, -0.1, 0.05, [(236, 96, 120), (255, 214, 96)], 14, 0.272)
    c.hip(-0.3, -0.3, 0.02, 0.2, 0.52, 0.2, TERRA, rows=8, cols=10)
    # ống khói + cây sân
    c.box(-0.2, -0.14, -0.13, -0.07, 0.62, 0.76, (176, 112, 86), cast=False)
    c.box(-0.21, -0.15, -0.12, -0.06, 0.76, 0.78, (214, 204, 190), cast=False)
    c.flowers(-0.26, 0.32, 0.075, [(240, 110, 130), (255, 220, 110), (250, 250, 250)], 26)
    c.flowers(0.24, 0.32, 0.075, [(250, 160, 80), (255, 90, 110)], 26)
    c.bush(0.38, -0.28, 0.09)
    c.bush(0.38, 0.08, 0.07, (92, 160, 70))
    x, y = c.xy(-0.4, -0.38)
    c.tree(x, y, 82, (86, 158, 68), 3)


def apartments(c):
    c.box(-0.47, -0.47, 0.47, 0.47, 0, 0.012, (196, 192, 182), top=(214, 208, 196), cast=False)
    c.pavers(-0.46, 0.36, 0.46, 0.46, 0.012, 12, 1, (196, 184, 166))
    e, fh, floors = 0.34, 0.2, 5
    h = 0.05 + fh * floors
    brick, white = (206, 146, 108), (244, 240, 230)
    L, R = c.box(-e, -e, e, e, 0.012, h, brick)
    for f in (L, R):
        f.rect(0, 1, 0.012, 0.09, (150, 140, 130))
        f.window(0.1, 0.34, 0.03, 0.08, cross=False, sill=False)
        f.window(0.66, 0.9, 0.03, 0.08, cross=False, sill=False)
    L.rect(0.42, 0.58, 0.012, 0.1, (88, 102, 112))
    L.window(0.44, 0.56, 0.018, 0.09, cross=True, sill=False)
    c.poly([(-0.1, e, 0.112), (0.1, e, 0.112), (0.1, e + 0.075, 0.106), (-0.1, e + 0.075, 0.106)], white)
    lit_rng = random.Random(4)
    for j in range(floors):
        z0 = 0.09 + j * fh
        for f in (R, L):
            f.rect(0, 1, z0 - 0.006, z0 + 0.008, white)
            for i in range(3):
                s0 = (i + 0.2) / 3
                s1 = (i + 0.8) / 3
                f.window(s0, s1, z0 + 0.04, z0 + fh - 0.05, sill=False, lit=lit_rng.random() < 0.12)
                # ban công + cây
                f.rect(s0 - 0.03, s1 + 0.03, z0 + 0.01, z0 + 0.018, white)
                f.rect(s0 - 0.03, s1 + 0.03, z0 + 0.018, z0 + 0.062, (232, 232, 226))
                for k in range(1, 9):
                    s = s0 - 0.03 + (s1 - s0 + 0.06) * k / 9
                    f.vline(s, z0 + 0.018, z0 + 0.062, (118, 124, 128))
                if lit_rng.random() < 0.7:
                    px, py = c.xy(*f.pt((s0 + s1) / 2 + lit_rng.uniform(-0.05, 0.05), z0 + 0.07))
                    c.foliage(px, py, 9, 5, (92, 166, 76) if f.side == "L" else (60, 118, 72), n=7, specks=10)
    # mái
    c.box(-e - 0.012, -e - 0.012, e + 0.012, e + 0.012, h, h + 0.03, white, top=(150, 152, 150), cast=False)
    c.box(-0.12, -0.26, 0.08, -0.08, h + 0.03, h + 0.14, (222, 216, 204), cast=False)
    c.lathe(0.18, -0.22, h + 0.03, h + 0.13, lambda t: 0.04, (224, 228, 232), cap=(244, 246, 248), cast=False, rows=1)
    for u, v, col in ((-0.2, 0.18, (88, 164, 72)), (0.12, 0.2, (72, 150, 70)), (0.22, 0.02, (96, 170, 76))):
        c.bush(u, v, 0.075, col, h + 0.03, cast=False)
    c.bush(-0.42, 0.4, 0.05)
    c.bush(0.42, -0.36, 0.05, (92, 160, 70))
    c.lamp(0.42, 0.42, 0.012)


def green_tower(c):
    c.box(-0.47, -0.47, 0.47, 0.47, 0, 0.012, (204, 208, 204), top=(222, 226, 222), cast=False)
    c.pavers(-0.46, 0.36, 0.46, 0.46, 0.012, 12, 1, (200, 200, 192))
    e, floors, fh = 0.32, 11, 0.16
    h = 0.14 + floors * fh
    white, glass = (240, 244, 248), ((44, 106, 164), (150, 212, 244))
    L, R = c.box(-e, -e, e, e, 0.012, h, white)
    r = random.Random(9)
    for f in (R, L):
        f.grad(0.02, 0.98, 0.02, 0.13, (60, 92, 118), (120, 182, 214), n=4)
        for k in range(1, 8):
            f.vline(k / 8, 0.02, 0.13, (230, 236, 240))
        for j in range(floors):
            z0 = 0.14 + j * fh
            f.grad(0.03, 0.97, z0 + 0.03, z0 + fh - 0.024, glass[0], glass[1], n=4)
            for k in range(1, 8):
                f.vline(0.03 + 0.94 * k / 8, z0 + 0.03, z0 + fh - 0.024, (226, 232, 238))
            f.rect(0, 1, z0 - 0.002, z0 + 0.02, (250, 250, 250))
            f.hline(0, 1, z0 - 0.002, (160, 168, 176))
            for i in range(4):
                if r.random() < 0.46:
                    s = (i + 0.5) / 4 + r.uniform(-0.05, 0.05)
                    px, py = c.xy(*f.pt(s, z0 + 0.03))
                    col = (86, 166, 74) if f.side == "L" else (56, 118, 72)
                    c.foliage(px, py, 15, 7, col, n=9, specks=14)
    # vườn trên mái + pin mặt trời
    c.box(-e - 0.015, -e - 0.015, e + 0.015, e + 0.015, h, h + 0.035, white, top=(118, 170, 84), cast=False)
    for u, v in ((-0.16, -0.14), (-0.18, 0.12)):
        x, y = c.xy(u, v, h + 0.035)
        c.tree(x, y, 58, (84, 162, 72), int(abs(u * 100)))
    c.bush(-0.26, 0.26, 0.06, (92, 170, 76), h + 0.035, cast=False)
    for v in (-0.2, -0.04, 0.12):
        z = h + 0.05
        c.poly([(0.06, v, z), (0.26, v, z), (0.26, v + 0.13, z + 0.07), (0.06, v + 0.13, z + 0.07)], (42, 76, 146))
        c.line((0.06, v + 0.065, z + 0.035), (0.26, v + 0.065, z + 0.035), (136, 176, 232))
    c.bush(-0.42, 0.42, 0.05)
    c.bush(0.42, -0.4, 0.05, (92, 160, 70))
    c.lamp(0.42, 0.42, 0.012)


def _house(c, lv):
    (house0, apartments, green_tower)[min(lv, 2)](c)


# ===================================================================================== thương mại
def _office(c, lv):
    c.box(-0.47, -0.47, 0.47, 0.47, 0, 0.014, (190, 192, 190), top=(208, 208, 202), cast=False)
    c.pavers(-0.47, -0.47, 0.47, 0.47, 0.014, 11, 11, (208, 206, 198))
    h = (1.05, 1.5, 2.05)[min(lv, 2)]
    e = 0.33
    col = (60, 148, 176)
    L, R = c.box(-e, -e, e, e, 0.014, h, (214, 226, 234))
    r = random.Random(21 + lv)
    floors = int((h - 0.13) / 0.095)
    for f in (R, L):
        f.grad(0.0, 1.0, 0.13, h - 0.03, shade(col, 0.72), mix(col, (214, 240, 250), 0.62), n=18)
        fh = (h - 0.16) / floors
        for j in range(floors + 1):
            z = 0.13 + j * fh
            f.hline(0, 1, z, (214, 228, 236), 1)
        cols = f.cnt(12)
        for i in range(1, cols):
            f.vline(i / cols, 0.13, h - 0.03, (196, 216, 228))
        for _ in range(int(floors * 0.1 * cols)):   # ô kính sáng
            i, j = r.randrange(cols), r.randrange(floors)
            f.rect(i / cols + 0.006, (i + 1) / cols - 0.006, 0.13 + j * fh + 0.006, 0.13 + (j + 1) * fh - 0.006,
                   mix(col, (246, 252, 255), r.uniform(0.3, 0.8)))
        # dải phản chiếu chéo
        a = 0.14
        f.c.poly([f.pt(a, 0.13), f.pt(a + 0.16, 0.13), f.pt(a + 0.46, h - 0.03), f.pt(a + 0.3, h - 0.03)],
                 f.tint(mix(col, (240, 250, 255), 0.5)))
        f.rect(0, 1, 0.014, 0.13, (72, 84, 94))
        f.window(0.08, 0.46, 0.022, 0.12, frame=(190, 198, 206), cross=True, sill=False)
        f.window(0.54, 0.92, 0.022, 0.12, frame=(190, 198, 206), cross=True, sill=False)
    # sảnh + đỉnh tòa nhà
    c.poly([(-0.14, e, 0.135), (0.14, e, 0.135), (0.14, e + 0.1, 0.125), (-0.14, e + 0.1, 0.125)], (236, 148, 56))
    c.line((-0.14, e + 0.1, 0.125), (0.14, e + 0.1, 0.125), (255, 214, 150), 2)
    c.box(-e - 0.012, -e - 0.012, e + 0.012, e + 0.012, h, h + 0.03, (232, 236, 240), top=(160, 166, 172), cast=False)
    if lv >= 1:
        c.box(-0.2, -0.2, 0.2, 0.2, h + 0.03, h + 0.16, (214, 226, 234), top=(170, 176, 182), cast=False)
    c.box(0.06, -0.26, 0.24, -0.1, h + 0.03, h + 0.09, (190, 196, 202), cast=False)
    tip = h + (0.34 if lv >= 1 else 0.2)
    x0, y0 = c.xy(-0.04, 0.0, h + 0.14)
    x1, y1 = c.xy(-0.04, 0.0, tip + 0.15)
    c.line2((x0, y0), (x1, y1), (120, 128, 134), 1.5)
    c.circ(x1, y1, 2.6, (240, 66, 56))
    for u, v in ((-0.4, 0.4), (0.4, -0.4), (0.4, 0.38)):
        c.box(u - 0.05, v - 0.05, u + 0.05, v + 0.05, 0.014, 0.05, (176, 170, 160), cast=False)
        c.bush(u, v, 0.05, (84, 156, 70), 0.05, cast=False)


def _mall(c, lv):
    c.box(-0.48, -0.48, 0.48, 0.48, 0, 0.012, (116, 120, 124), top=(138, 142, 146), cast=False)
    for t in range(6):   # vạch đỗ xe
        u = -0.44 + t * 0.16
        c.line((u, 0.36, 0.013), (u, 0.47, 0.013), (236, 236, 228))
    for u, col in ((-0.34, (200, 70, 60)), (0.14, (70, 120, 200))):
        c.box(u, 0.38, u + 0.1, 0.45, 0.012, 0.05, col, cast=False)
        c.box(u + 0.016, 0.39, u + 0.08, 0.44, 0.05, 0.075, (150, 200, 226), cast=False)
    e0, e1 = -0.42, 0.42
    v1 = 0.32
    sand, red = (244, 222, 176), (214, 62, 58)
    L, R = c.box(e0, e0, e1, v1, 0.012, 0.32, sand)
    for f in (L, R):
        f.window(0.03, 0.97, 0.03, 0.2, frame=(226, 228, 228), cross=False, sill=False, glass=((62, 124, 160), (176, 226, 240)))
        bays = f.cnt(10)
        for i in range(1, bays):
            f.vline(i / bays, 0.03, 0.2, (226, 228, 228), 1)
        stripes = f.cnt(14)
        for i in range(stripes):   # mái che sọc
            s0, s1 = i / stripes, (i + 1) / stripes
            f.rect(s0, s1, 0.205, 0.235, red if i % 2 == 0 else (250, 246, 236))
        f.rect(0, 1, 0.255, 0.302, red)
        marks = f.cnt(9)
        for i in range(marks):
            f.rect((i + 0.6) / (marks + 1), (i + 1.2) / (marks + 1), 0.27, 0.288, (255, 244, 214))
    L.window(0.42, 0.58, 0.018, 0.195, frame=(200, 206, 210), glass=((70, 134, 170), (200, 240, 250)), sill=False)
    # atrium kính
    c.box(-0.26, -0.26, 0.22, 0.2, 0.32, 0.5, (150, 208, 232), top=(200, 232, 244))
    L2, R2 = c.faces(-0.26, -0.26, 0.22, 0.2)
    for f in (L2, R2):
        for i in range(1, 8):
            f.vline(i / 8, 0.32, 0.5, (236, 244, 248), 1)
        f.hline(0, 1, 0.41, (236, 244, 248), 1)
    z = 0.5
    if lv >= 1:
        L3, R3 = c.box(-0.16, -0.18, 0.12, 0.1, 0.5, 0.74, sand)
        for f in (L3, R3):
            for i in range(4):
                f.window((i + 0.14) / 4, (i + 0.86) / 4, 0.56, 0.7, cross=False, sill=False)
        z = 0.74
    if lv >= 2:
        c.lathe(-0.02, -0.04, z, z + 0.08, lambda t: 0.13, (150, 208, 232), rows=1, cast=False)
        c.lathe(-0.02, -0.04, z + 0.08, z + 0.26, lambda t: 0.13 * math.sqrt(max(0, 1 - t * t)) + 0.002, (140, 204, 232), cast=False)
        z += 0.26
    x, y = c.xy(-0.02, -0.04, z)
    c.line2((x, y), (x, y - 26), (120, 126, 130), 2)
    c.circ(x, y - 26, 7, (250, 204, 66))
    c.circ(x - 2, y - 28, 2.6, (255, 244, 190))
    c.bush(0.44, -0.44, 0.04)


# ===================================================================================== sinh thái
def _walkway(c, lv):
    c.lawn(col=(122, 180, 82))
    c.pavers(-0.13, -0.47, 0.13, 0.47, 0.008, 3, 12, (226, 208, 172))
    c.pavers(-0.47, -0.1, -0.13, 0.1, 0.008, 4, 2, (216, 198, 164))
    c.pavers(0.13, -0.1, 0.47, 0.1, 0.008, 4, 2, (216, 198, 164))
    flowers = [(240, 96, 124), (255, 212, 90), (232, 130, 210), (250, 250, 250), (250, 150, 80)]
    for u, v in ((-0.3, -0.3), (0.3, -0.32), (-0.31, 0.3), (0.31, 0.3)):
        c.disc(u, v, 0.012, 0.11, (146, 106, 72))
        c.flowers(u, v, 0.1, flowers, 40, 0.012)
    c.bench(-0.19, 0.24, axis="v")
    c.bench(0.19, -0.24, axis="v")
    c.lamp(-0.17, -0.42, 0.008, 0.34)
    c.lamp(0.17, 0.42, 0.008, 0.34)
    for u, v, col, seed in ((-0.42, -0.42, (88, 160, 70), 1), (0.43, -0.43, (72, 148, 70), 2)):
        x, y = c.xy(u, v)
        c.tree(x, y, 70, col, seed)
    x, y = c.xy(0.43, 0.43)
    c.tree(x, y, 58, (96, 170, 72), 4)


def _park(c, lv):
    c.lawn(col=(104, 170, 70))
    c.pavers(-0.07, -0.47, 0.07, 0.47, 0.008, 2, 12, (224, 208, 174))
    c.pavers(-0.47, -0.07, 0.47, 0.07, 0.008, 12, 2, (224, 208, 174))
    c.disc(0, 0, 0.009, 0.22, (214, 200, 170))
    c.disc(0, 0, 0.018, 0.19, (178, 174, 164))
    c.disc(0, 0, 0.022, 0.17, (66, 150, 204))
    c.disc(-0.03, -0.03, 0.022, 0.11, (112, 190, 232))
    c.lathe(0, 0, 0.022, 0.09, lambda t: 0.035 * (1 - t * 0.5), (226, 222, 210), cast=False, rows=2)
    x, y = c.xy(0, 0, 0.09)
    for k in range(7):
        a = k / 7 * math.tau
        pts = [(x + math.cos(a) * 12 * t, y - 18 * math.sin(t * math.pi) * 1.1 + 18 * t * 0.8 + math.sin(a) * 6 * t) for t in [i / 8 for i in range(9)]]
        for i in range(8):
            c.line2(pts[i], pts[i + 1], (206, 236, 250), 1)
    c.line2((x, y), (x, y - 20), (232, 246, 252), 2)
    trees = [(-0.34, -0.3, 118, (76, 152, 66), 1), (0.3, -0.34, 104, (96, 166, 72), 2),
             (-0.3, 0.31, 96, (66, 142, 66), 3), (0.33, 0.28, 112, (86, 158, 68), 5)]
    trees.sort(key=lambda t: t[0] + t[1])
    for u, v, h, col, seed in trees:
        px, py = c.xy(u, v)
        c.tree(px, py, h, col, seed)
    c.flowers(-0.2, 0.12, 0.07, [(240, 96, 124), (255, 212, 90)], 20, 0.008)
    c.flowers(0.14, -0.2, 0.07, [(232, 130, 210), (250, 250, 250)], 20, 0.008)
    c.bench(0.22, 0.12, axis="v")
    c.lamp(-0.1, 0.41, 0.008, 0.34)


def _forest(c, lv):
    c.lawn(col=(74, 134, 62))
    r = random.Random(31)
    pts = [(r.uniform(-0.44, 0.44), r.uniform(-0.44, 0.44)) for _ in range(15 * c.fu * c.fv)]
    pts.sort(key=lambda p: p[0] + p[1])
    for i, (u, v) in enumerate(pts):
        x, y = c.xy(u, v)
        pine = r.random() < 0.6
        if pine:
            c.tree(x, y, r.randint(120, 175), mix((36, 116, 62), (66, 140, 66), r.random()), i, "pine")
        else:
            c.tree(x, y, r.randint(96, 132), mix((70, 146, 62), (100, 166, 70), r.random()), i)


# ===================================================================================== năng lượng
def _turbine_mast(c, u, v, h):
    c.disc(u, v, 0.01, 0.075, (176, 176, 170))
    c.disc(u, v, 0.02, 0.055, (206, 206, 200))
    c.lathe(u, v, 0.02, h, lambda t: 0.032 - 0.018 * t, (246, 248, 248), rows=2)
    x, y = c.xy(u, v, h)
    c.poly2([(x - 13, y - 2), (x + 13, y - 8), (x + 13, y - 1), (x - 12, y + 6)], (214, 220, 224))
    c.poly2([(x - 13, y - 2), (x + 13, y - 8), (x + 8, y - 12), (x - 16, y - 7)], (244, 246, 248))


def _windmill(c, lv):
    c.lawn(col=(128, 186, 88))
    c.pavers(-0.05, 0.08, 0.05, 0.47, 0.008, 1, 6, (188, 184, 170))
    _turbine_mast(c, 0, 0, 2.0)
    c.bush(-0.34, 0.26, 0.07)
    c.bush(0.32, -0.3, 0.06, (92, 160, 70))
    c.flowers(0.28, 0.28, 0.08, [(255, 212, 90), (250, 250, 250)], 22)


WINDPLANT = ((-0.25, -0.2, 1.3), (0.24, -0.26, 1.5), (0.14, 0.26, 1.15))


def _windplant(c, lv):
    c.lawn(col=(132, 188, 92))
    c.pavers(-0.05, -0.1, 0.05, 0.47, 0.008, 1, 7, (188, 184, 170))
    for u, v, h in sorted(WINDPLANT, key=lambda q: q[0] + q[1]):
        _turbine_mast(c, u, v, h)
    L, R = c.box(-0.36, 0.14, -0.14, 0.34, 0.008, 0.13, (222, 224, 220))
    L.window(0.2, 0.42, 0.05, 0.11, sill=False, cross=False)
    L.door(0.6, 0.78, 0.008, 0.1, (90, 110, 130))


def _solar(c, lv):
    c.lawn(col=(146, 176, 104))
    r = random.Random(5)
    panels = []
    for row in range(4 * c.fu):
        for col in range(3 * c.fv):
            panels.append((-0.38 + row * 0.2 / c.fu, -0.36 + col * 0.26 / c.fv))
    panels.sort(key=lambda p: p[0] + p[1])
    for u, v in panels:
        w, d = 0.08 / c.fu, 0.1 / c.fv
        z0, z1 = 0.05, 0.15
        c.cast(u - w, v - d, u + w, v + d, 0.14)
        for s in (-1, 1):
            c.line((u + s * w * 0.7, v, 0.0), (u + s * w * 0.7, v, 0.1), (106, 112, 116), 1.5)
        a, b, cc, dd = (u + w, v - d, z0), (u + w, v + d, z0), (u - w, v + d, z1), (u - w, v - d, z1)
        for i in range(4):
            for j in range(6):
                def at(s, t):
                    return tuple(b[k] + (a[k] - b[k]) * s + (cc[k] - b[k]) * t + (b[k] - a[k] + dd[k] - cc[k]) * s * t for k in range(3))
                s0, s1, t0, t1 = j / 6, (j + 1) / 6, i / 4, (i + 1) / 4
                k = 0.86 + 0.34 * t0 + r.uniform(-0.05, 0.05)
                c.poly([at(s0, t0), at(s1, t0), at(s1, t1), at(s0, t1)], shade((36, 70, 150), k))
                c.line(at(s0, t0), at(s1, t0), (108, 150, 216))
                c.line(at(s1, t0), at(s1, t1), (108, 150, 216))
        for p, q in ((a, b), (b, cc), (cc, dd), (dd, a)):
            c.line(p, q, (222, 230, 238), 1.5)
    L, R = c.box(0.36, 0.34, 0.46, 0.44, 0.006, 0.09, (216, 220, 222))
    L.rect(0.3, 0.7, 0.03, 0.07, (250, 204, 66))


# ===================================================================================== công nghiệp
def _coal(c, lv):
    c.box(-0.48, -0.48, 0.48, 0.48, 0, 0.012, (112, 110, 104), top=(132, 130, 122), cast=False)
    r = random.Random(3)
    for _ in range(90):
        u, v = r.uniform(-0.45, -0.12), r.uniform(0.2, 0.44)
        x, y = c.xy(u, v, 0.02 + r.random() * 0.05 * (1 - abs(u + 0.28) * 4))
        c.circ(x, y, r.uniform(2.4, 4.2), shade((48, 46, 48), r.uniform(0.7, 1.5)))
    # tháp giải nhiệt
    def hyper(t):
        return (0.27 - 0.19 * math.sin(min(1.0, t * 1.3) * math.pi / 2) + 0.07 * t * t) * 1.5
    c.lathe(0.18, -0.18, 0.012, 1.3, hyper, (214, 212, 204), cap=(92, 92, 92), n=26, rows=16)
    # thân nhà máy
    L, R = c.box(-0.4, -0.3, 0.1, 0.12, 0.012, 0.44, (150, 96, 82))
    for f in (L, R):
        f.rect(0, 1, 0.012, 0.05, (92, 80, 76))
        n = f.cnt(5)
        for i in range(n):
            f.window((i + 0.2) / n, (i + 0.8) / n, 0.14, 0.36, frame=(110, 92, 84), glass=((60, 70, 76), (130, 150, 156)), sill=False)
        f.hline(0, 1, 0.42, (198, 170, 150), 2)
    c.gable(-0.4, -0.3, 0.1, 0.12, 0.44, 0.1, (92, 88, 86), (150, 96, 82), rows=4, cols=14)
    # ống khói sọc
    c.lathe(-0.28, -0.08, 0.5, 1.72, lambda t: 0.05 - 0.018 * t, (210, 66, 56),
            colf=lambda t: (238, 238, 232) if int(t * 7) % 2 else (210, 66, 56), rows=14, cast=False)
    c.cast_round(-0.28, -0.08, 0.05, 1.7)
    L2, _ = c.box(0.2, 0.2, 0.42, 0.42, 0.012, 0.22, (120, 124, 128))
    L2.rect(0.2, 0.8, 0.08, 0.14, (250, 204, 66))


def _factory(c, lv):
    c.box(-0.48, -0.48, 0.48, 0.48, 0, 0.012, (150, 150, 144), top=(170, 170, 162), cast=False)
    u0, v0, u1, v1 = -0.4, -0.38, 0.28, 0.24
    L, R = c.box(u0, v0, u1, v1, 0.012, 0.34, (186, 186, 176))
    for f in (L, R):
        f.rect(0, 1, 0.012, 0.06, (112, 112, 108))
        n = f.cnt(6)
        for i in range(n):
            f.window((i + 0.14) / n, (i + 0.86) / n, 0.12, 0.28, frame=(138, 142, 140), glass=((76, 96, 108), (150, 180, 190)), sill=False)
    R.rect(0.34, 0.66, 0.012, 0.2, (246, 196, 60))
    for i in range(8):
        R.rect(0.34 + i * 0.04, 0.36 + i * 0.04, 0.012, 0.2, (60, 60, 60))
    R.rect(0.37, 0.63, 0.03, 0.18, (120, 124, 126))
    # mái răng cưa
    n = 5 * c.fu
    for i in range(n):
        a0, a1 = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        z = 0.34
        c.poly([(a0, v0, z), (a0, v0, z + 0.14), (a1, v0, z), (a1, v1, z), (a0, v1, z + 0.14)], (120, 120, 118))
        c.poly([(a0, v1, z + 0.14), (a1, v1, z), (a1, v0, z), (a0, v0, z + 0.14)], (162, 164, 158))
        c.poly([(a0, v1, z), (a1, v1, z), (a0, v1, z + 0.14)], (176, 176, 168))
        c.poly([(a0, v0, z), (a0, v1, z), (a0, v1, z + 0.14), (a0, v0, z + 0.14)], (136, 186, 210))
    for u, v, hh in ((-0.3, -0.26, 1.42), (-0.1, -0.26, 1.6)):
        c.lathe(u, v, 0.34, hh, lambda t: 0.05 - 0.015 * t, (206, 70, 58),
                colf=lambda t: (238, 238, 232) if int(t * 6) % 2 else (206, 70, 58), rows=12, cast=False)
        c.cast_round(u, v, 0.05, hh)
    c.lathe(0.38, -0.3, 0.012, 0.38, lambda t: 0.09, (196, 208, 214), cap=(226, 232, 236), rows=1)
    c.lathe(0.38, -0.06, 0.012, 0.3, lambda t: 0.07, (184, 198, 204), cap=(218, 224, 228), rows=1)
    c.line((0.3, -0.3, 0.26), (0.28, -0.3, 0.26), (110, 114, 118), 3)
    for i in range(3):
        u = -0.3 + i * 0.22
        c.box(u, 0.34, u + 0.14, 0.44, 0.012, 0.09, (120, 90, 62), cast=False)


def _recycle(c, lv):
    c.box(-0.48, -0.48, 0.48, 0.48, 0, 0.012, (176, 188, 170), top=(196, 206, 188), cast=False)
    L, R = c.box(-0.38, -0.36, 0.24, 0.16, 0.012, 0.3, (98, 172, 104))
    for f in (L, R):
        f.rect(0, 1, 0.012, 0.05, (72, 120, 82))
        n = f.cnt(5)
        for i in range(n):
            f.window((i + 0.16) / n, (i + 0.84) / n, 0.12, 0.25, frame=(236, 244, 236), sill=False, cross=False)
    R.rect(0.3, 0.7, 0.012, 0.2, (232, 236, 228))
    for i in range(1, 7):
        R.hline(0.3, 0.7, 0.012 + 0.188 * i / 7, (168, 176, 170))
    c.box(-0.4, -0.38, 0.26, 0.18, 0.3, 0.33, (236, 244, 232), top=(120, 182, 112), cast=False)
    # biểu tượng vòng tuần hoàn trên mái
    u0, v0 = -0.06, -0.1
    for k in range(3):
        a = k * math.tau / 3
        pts = []
        for i in range(12):
            t = a + i / 11 * 1.7
            pts.append((u0 + 0.14 * math.cos(t), v0 + 0.14 * math.sin(t), 0.335))
        for i in range(11):
            c.line(pts[i], pts[i + 1], (255, 255, 255), 3.4)
        t = a + 1.7
        tip = (u0 + 0.14 * math.cos(t), v0 + 0.14 * math.sin(t), 0.335)
        off = 0.05
        c.poly([(tip[0] - math.sin(t) * off * 1.1, tip[1] + math.cos(t) * off * 1.1, 0.335),
                (tip[0] + math.cos(t) * off, tip[1] + math.sin(t) * off, 0.335),
                (tip[0] - math.cos(t) * off, tip[1] - math.sin(t) * off, 0.335)], (255, 255, 255))
    for i, col in enumerate(((58, 122, 220), (250, 200, 50), (64, 172, 86), (150, 150, 150))):
        u = -0.3 + i * 0.17
        c.box(u, 0.3, u + 0.12, 0.42, 0.012, 0.12, col)
        c.box(u - 0.006, 0.294, u + 0.126, 0.426, 0.12, 0.135, shade(col, 0.8), cast=False)
    c.bush(0.4, -0.38, 0.06)
    c.bush(0.4, 0.38, 0.05, (92, 160, 70))


def _awning(f, s0, s1, z0, z1, a, b, n=8):
    """Mái che sọc trên một mặt tường."""
    for i in range(n):
        f.rect(s0 + (s1 - s0) * i / n, s0 + (s1 - s0) * (i + 1) / n, z0, z1, a if i % 2 == 0 else b)


def _shop(c, lv):
    """Cửa hàng: tạp hóa nhỏ → cửa hàng tiện lợi → siêu thị mini."""
    c.box(-0.48, -0.48, 0.48, 0.48, 0, 0.012, (200, 196, 186), top=(220, 214, 202), cast=False)
    c.pavers(-0.46, 0.3, 0.46, 0.47, 0.012, 9, 2, (214, 206, 192))
    wall = ((250, 236, 210), (236, 244, 236), (236, 240, 246))[min(lv, 2)]
    accent = ((214, 70, 60), (40, 150, 90), (40, 110, 200))[min(lv, 2)]
    u0, v0, u1, v1 = -0.34, -0.34, 0.3, 0.24
    h = (0.3, 0.42, 0.5)[min(lv, 2)]
    L, R = c.box(u0, v0, u1, v1, 0.012, h, wall)
    for f in (L, R):
        f.rect(0, 1, 0.012, 0.04, shade(wall, 0.7))
    # mặt tiền kính + cửa
    L.window(0.06, 0.4, 0.04, 0.2, frame=(236, 236, 230), cross=False, sill=False, lit=lv >= 1)
    L.door(0.46, 0.6, 0.04, 0.2, (90, 120, 140))
    L.window(0.66, 0.94, 0.04, 0.2, frame=(236, 236, 230), cross=False, sill=False, lit=lv >= 1)
    R.window(0.1, 0.9, 0.06, 0.19, frame=(236, 236, 230), cross=True, sill=False)
    _awning(L, 0.0, 1.0, 0.205, 0.245, accent, (250, 246, 236), 9)
    _awning(R, 0.0, 1.0, 0.205, 0.245, accent, (250, 246, 236), 7)
    if lv >= 1:  # tầng trên
        for f in (L, R):
            for i in range(3):
                f.window((i + 0.2) / 3, (i + 0.8) / 3, 0.29, h - 0.04, cross=False, sill=False)
    # bảng hiệu trên mái
    c.box(u0 + 0.08, v1 - 0.06, u1 - 0.08, v1 - 0.02, h, h + 0.1, accent, top=shade(accent, 1.2), cast=False)
    Ls, _ = c.faces(u0 + 0.08, v1 - 0.06, u1 - 0.08, v1 - 0.02)
    for i in range(5):
        Ls.rect((i + 0.25) / 5, (i + 0.75) / 5, h + 0.03, h + 0.07, (255, 246, 220))
    # thùng hàng, chậu cây trước cửa
    for u, col in ((-0.4, (196, 150, 96)), (-0.3, (210, 168, 108))):
        c.box(u, 0.32, u + 0.08, 0.4, 0.012, 0.07, col, cast=False)
    c.bush(0.38, 0.38, 0.05, (84, 156, 70))
    c.bush(0.4, -0.3, 0.06)
    c.flowers(0.36, 0.0, 0.05, [(240, 110, 130), (255, 220, 110)], 12)


def _workshop(c, lv):
    """Xưởng vật liệu: nhà xưởng mái dốc, cửa cuốn, bãi gạch và gỗ tái chế."""
    c.box(-0.48, -0.48, 0.48, 0.48, 0, 0.012, (184, 176, 160), top=(202, 194, 176), cast=False)
    u0, v0, u1, v1 = -0.38, -0.4, 0.2, 0.12
    wall = (226, 214, 190)
    L, R = c.box(u0, v0, u1, v1, 0.012, 0.3, wall)
    for f in (L, R):
        f.rect(0, 1, 0.012, 0.05, (150, 136, 112))
    # cửa cuốn
    L.rect(0.12, 0.56, 0.012, 0.24, (150, 156, 160))
    for i in range(1, 9):
        L.hline(0.12, 0.56, 0.012 + 0.228 * i / 9, (120, 126, 130))
    L.window(0.66, 0.9, 0.12, 0.24, cross=True, sill=False)
    for i in range(3):
        R.window((i + 0.2) / 3, (i + 0.8) / 3, 0.15, 0.25, cross=False, sill=False)
    c.gable(u0, v0, u1, v1, 0.3, 0.16, (92, 150, 96), wall, axis="u", rows=6, cols=10)
    # ống khói nhỏ
    c.box(-0.3, -0.34, -0.24, -0.28, 0.3, 0.56, (170, 160, 150), cast=False)
    # bãi gạch đỏ
    for k, (u, v) in enumerate(((0.28, -0.4), (0.28, -0.22), (0.28, -0.04))):
        for j in range(3 if k != 1 else 2):
            c.box(u, v, u + 0.14, v + 0.12, 0.012 + j * 0.04, 0.012 + (j + 1) * 0.04,
                  (196, 92, 62) if (j + k) % 2 == 0 else (210, 112, 76), cast=j == 0)
    # chồng gỗ
    for j in range(3):
        c.box(-0.4, 0.22 + j * 0.0, 0.0, 0.3, 0.012 + j * 0.035, 0.012 + (j + 1) * 0.035,
              (176, 128, 80) if j % 2 == 0 else (196, 148, 96), cast=j == 0)
    # bao xi măng / pallet
    c.box(0.08, 0.22, 0.22, 0.36, 0.012, 0.03, (170, 128, 84), cast=False)
    for i in range(2):
        c.box(0.09 + i * 0.065, 0.23, 0.15 + i * 0.065, 0.35, 0.03, 0.08, (232, 226, 210), cast=False)
    c.bush(0.4, 0.4, 0.05)


def _school(c, lv):
    """Trường học 2×1: dãy lớp học mái ngói đỏ, cột cờ, sân trường kẻ vạch."""
    c.box(-0.48, -0.48, 0.48, 0.48, 0, 0.012, (196, 190, 176), top=(214, 206, 190), cast=False)
    # sân trường
    c.box(-0.46, 0.18, 0.46, 0.46, 0.012, 0.016, (170, 120, 96), top=(196, 140, 110), cast=False)
    for u in (-0.3, 0.0, 0.3):
        c.line((u, 0.2, 0.017), (u, 0.44, 0.017), (246, 240, 230), 1.5)
    c.line((-0.44, 0.32, 0.017), (0.44, 0.32, 0.017), (246, 240, 230), 1.5)
    u0, v0, u1, v1 = -0.44, -0.42, 0.44, 0.08
    wall = (250, 226, 150)
    L, R = c.box(u0, v0, u1, v1, 0.012, 0.36, wall)
    for f in (L, R):
        f.rect(0, 1, 0.012, 0.05, (176, 150, 110))
        f.hline(0, 1, 0.19, (236, 206, 130), 2)
        n = f.cnt(4)
        for i in range(n):
            for z0, z1 in ((0.07, 0.17), (0.22, 0.32)):
                f.window((i + 0.22) / n, (i + 0.78) / n, z0, z1, cross=True, sill=False)
    L.door(0.46, 0.54, 0.012, 0.15, (60, 110, 160))
    c.hip(u0, v0, u1, v1, 0.36, 0.16, (196, 70, 52), rows=6, cols=16)
    # cột cờ
    x0, y0 = c.xy(0.38, 0.4, 0.016)
    x1, y1 = c.xy(0.38, 0.4, 0.9)
    c.line2((x0, y0), (x1, y1), (200, 204, 208), 1.6)
    c.poly2([(x1, y1), (x1 + 22, y1 + 4), (x1, y1 + 12)], (220, 40, 40))
    c.circ(x1 + 8, y1 + 6, 2.2, (255, 220, 60))
    for u, v in ((-0.42, 0.42), (0.1, 0.43)):
        x, y = c.xy(u, v)
        c.tree(x, y, 70, (86, 160, 70), int(u * 100) & 7)
    c.bench(-0.2, 0.24, 0.016)


def _ev_station(c, lv):
    """Trạm sạc xe điện: mái che có pin mặt trời, trụ sạc, xe đang sạc."""
    c.box(-0.48, -0.48, 0.48, 0.48, 0, 0.012, (110, 116, 122), top=(132, 138, 144), cast=False)
    for v in (-0.3, 0.0, 0.3):
        c.line((-0.44, v, 0.013), (0.44, v, 0.013), (236, 236, 228))
    for v in (-0.15, 0.15):  # ô đỗ sơn xanh
        c.poly([(-0.42, v - 0.13, 0.013), (0.0, v - 0.13, 0.013), (0.0, v + 0.13, 0.013), (-0.42, v + 0.13, 0.013)],
               (70, 150, 110))
    # xe con đang sạc
    for v, col in ((-0.15, (230, 230, 236)), (0.15, (60, 130, 210))):
        c.box(-0.36, v - 0.08, -0.06, v + 0.08, 0.03, 0.09, col)
        c.box(-0.3, v - 0.07, -0.13, v + 0.07, 0.09, 0.14, (150, 200, 226), cast=False)
    # trụ sạc
    for v in (-0.15, 0.15):
        c.box(0.06, v - 0.03, 0.12, v + 0.03, 0.013, 0.2, (240, 244, 246))
        Lp, _ = c.faces(0.06, v - 0.03, 0.12, v + 0.03)
        Lp.rect(0.2, 0.8, 0.13, 0.17, (60, 200, 120))
    # mái che pin mặt trời trên 4 cột
    for u, v in ((-0.42, -0.38), (0.18, -0.38), (-0.42, 0.38), (0.18, 0.38)):
        c.box(u - 0.012, v - 0.012, u + 0.012, v + 0.012, 0.013, 0.42, (190, 196, 200), cast=False)
    c.cast(-0.46, -0.42, 0.22, 0.42, 0.44)
    z0, z1 = 0.42, 0.47
    c.poly([(0.22, -0.42, z0), (0.22, 0.42, z0), (-0.46, 0.42, z1), (-0.46, -0.42, z1)], (40, 72, 140))
    for i in range(1, 6):
        t = i / 6
        c.line((0.22 - 0.68 * t, -0.42, z0 + 0.05 * t), (0.22 - 0.68 * t, 0.42, z0 + 0.05 * t), (110, 150, 214))
    c.line((0.22, 0.0, z0), (-0.46, 0.0, z1), (110, 150, 214))
    c.line((0.22, 0.42, z0), (-0.46, 0.42, z1), (226, 232, 238), 2)
    c.line((0.22, -0.42, z0), (0.22, 0.42, z0), (226, 232, 238), 2)
    # biển báo tia sét
    x, y = c.xy(0.38, 0.38, 0.4)
    c.line2(c.xy(0.38, 0.38, 0.0), (x, y), (120, 126, 130), 1.5)
    c.circ(x, y - 6, 9, (60, 180, 110))
    c.poly2([(x + 1, y - 13), (x - 4, y - 5), (x, y - 5), (x - 2, y + 1), (x + 4, y - 7), (x, y - 7)], (255, 240, 120))
    c.bush(0.4, -0.4, 0.05)


def _battery(c, lv):
    """Trạm pin lưu trữ: dãy tủ pin dạng container, máy biến áp, hàng rào."""
    c.box(-0.48, -0.48, 0.48, 0.48, 0, 0.014, (178, 180, 176), top=(198, 200, 194), cast=False)
    units = [(-0.4, -0.38), (-0.4, -0.06), (0.0, -0.38), (0.0, -0.06)]
    units.sort(key=lambda p: p[0] + p[1])
    for u, v in units:
        L, R = c.box(u, v, u + 0.32, v + 0.26, 0.014, 0.24, (240, 242, 244))
        for f in (L, R):
            f.rect(0, 1, 0.16, 0.19, (60, 180, 110))
            n = f.cnt(4)
            for i in range(1, n):
                f.vline(i / n, 0.02, 0.15, (200, 206, 210))
        R.rect(0.7, 0.9, 0.05, 0.1, (90, 100, 110))
        c.box(u + 0.04, v + 0.04, u + 0.14, v + 0.12, 0.24, 0.28, (200, 206, 210), cast=False)
    # máy biến áp
    L, R = c.box(0.12, 0.26, 0.34, 0.42, 0.014, 0.2, (120, 140, 130))
    for f in (L, R):
        for i in range(1, 6):
            f.vline(i / 6, 0.03, 0.17, (90, 108, 100))
    for k in range(3):
        u = 0.16 + k * 0.07
        c.lathe(u, 0.3, 0.2, 0.3, lambda t: 0.012, (210, 200, 180), rows=1, cast=False)
    # hàng rào
    for i in range(10):
        t = -0.46 + i * 0.1
        c.line((t, 0.46, 0.014), (t, 0.46, 0.12), (150, 156, 160))
        c.line((0.46, t, 0.014), (0.46, t, 0.12), (150, 156, 160))
    c.line((-0.46, 0.46, 0.11), (0.46, 0.46, 0.11), (150, 156, 160))
    c.line((0.46, -0.46, 0.11), (0.46, 0.46, 0.11), (150, 156, 160))
    # ký hiệu pin trên mặt đất
    c.box(-0.36, 0.3, -0.12, 0.4, 0.014, 0.02, (60, 180, 110), cast=False)
    c.bush(-0.42, 0.42, 0.04)


def _water_tower(c, lv):
    """Tháp nước: bồn tròn trên bốn chân thép, thang leo, ống dẫn xuống đất."""
    c.lawn(col=(126, 182, 90))
    c.pavers(-0.2, -0.2, 0.2, 0.2, 0.008, 4, 4, (196, 192, 182))
    h = 0.9
    steel = (150, 160, 170)
    for u, v in ((-0.14, -0.14), (0.14, -0.14), (-0.14, 0.14), (0.14, 0.14)):
        c.box(u - 0.018, v - 0.018, u + 0.018, v + 0.018, 0.008, h, steel)
    for z in (0.3, 0.6):     # giằng ngang
        c.line((-0.14, 0.14, z), (0.14, 0.14, z), shade(steel, 0.8), 2)
        c.line((0.14, -0.14, z), (0.14, 0.14, z), shade(steel, 0.7), 2)
    c.lathe(0, 0, h, h + 0.42, lambda t: 0.25 - 0.03 * t, (90, 160, 214),
            colf=lambda t: (236, 242, 248) if 0.42 < t < 0.58 else (90, 160, 214), rows=8, cap=(70, 130, 186))
    c.lathe(0, 0, h + 0.42, h + 0.52, lambda t: 0.22 * (1 - t), (70, 130, 186), rows=2, cast=False)
    x0, y0 = c.xy(0.2, 0.06, 0.0)
    x1, y1 = c.xy(0.2, 0.06, h)
    c.line2((x0, y0), (x1, y1), (110, 116, 120), 1.4)          # thang
    c.line2((x0 + 5, y0 + 2), (x1 + 5, y1 + 2), (110, 116, 120), 1.4)
    for i in range(10):
        t = i / 9
        c.line2((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t), (x0 + 5 + (x1 - x0) * t, y0 + 2 + (y1 - y0) * t), (110, 116, 120), 1)
    c.lathe(-0.05, 0.0, 0.008, h, lambda t: 0.028, (120, 130, 140), rows=1, cast=False)
    c.bush(-0.38, 0.36, 0.06)
    c.bush(0.36, -0.36, 0.05, (92, 160, 70))


def _water_plant(c, lv):
    """Nhà máy nước 2×1: nhà điều hành, bể lắng tròn, bồn chứa xanh."""
    c.box(-0.48, -0.48, 0.48, 0.48, 0, 0.012, (186, 192, 190), top=(204, 210, 206), cast=False)
    for u in (-0.26, 0.04):           # bể lắng lộ thiên
        c.disc(u, 0.22, 0.013, 0.13, (170, 176, 176))
        c.disc(u, 0.22, 0.05, 0.12, (196, 200, 200))
        c.disc(u, 0.22, 0.052, 0.105, (70, 150, 200))
        c.disc(u - 0.02, 0.2, 0.053, 0.06, (120, 190, 230))
        c.line((u - 0.1, 0.22, 0.06), (u + 0.1, 0.22, 0.06), (230, 232, 230), 2)
    L, R = c.box(-0.4, -0.42, 0.1, -0.08, 0.012, 0.3, (236, 240, 244))
    for f in (L, R):
        f.rect(0, 1, 0.012, 0.05, (120, 140, 160))
        f.rect(0, 1, 0.26, 0.29, (60, 140, 200))
        n = f.cnt(4)
        for i in range(n):
            f.window((i + 0.2) / n, (i + 0.8) / n, 0.1, 0.22, cross=False, sill=False)
    c.box(-0.42, -0.44, 0.12, -0.06, 0.3, 0.32, (220, 226, 230), top=(150, 160, 170), cast=False)
    for v in (-0.36, -0.12):          # bồn chứa
        c.lathe(0.3, v, 0.012, 0.42, lambda t: 0.09, (70, 150, 200), cap=(120, 190, 230), rows=3)
    c.line((0.1, -0.24, 0.12), (0.22, -0.24, 0.12), (110, 120, 130), 3)
    c.bush(0.42, 0.42, 0.04)


def _bus_stop(c, lv):
    """Trạm xe buýt: mái che kính, ghế chờ, biển tuyến, xe buýt xanh đỗ cạnh."""
    c.lawn(col=(124, 180, 88))
    c.box(-0.47, 0.02, 0.47, 0.3, 0.006, 0.02, (200, 198, 188), top=(214, 212, 202), cast=False)
    # xe buýt
    bus = (64, 164, 104)
    L, R = c.box(-0.4, -0.36, 0.34, -0.12, 0.04, 0.3, bus)
    for f in (L, R):
        f.rect(0, 1, 0.16, 0.26, (160, 214, 236))
        n = f.cnt(5) if f.side == "L" else 1
        for i in range(1, n):
            f.vline(i / n, 0.16, 0.26, bus)
        f.rect(0, 1, 0.04, 0.07, (40, 50, 56))
    c.box(-0.4, -0.36, 0.34, -0.12, 0.3, 0.32, (236, 240, 240), cast=False)
    for u in (-0.28, 0.2):
        x, y = c.xy(u, -0.12, 0.04)
        c.circ(x, y, 6, (40, 44, 48))
    # mái che
    for u in (-0.24, 0.24):
        c.box(u - 0.012, 0.24, u + 0.012, 0.264, 0.02, 0.34, (120, 126, 132), cast=False)
    c.box(-0.26, 0.24, 0.26, 0.27, 0.02, 0.3, (180, 220, 236), cast=False)
    c.box(-0.3, 0.06, 0.3, 0.28, 0.34, 0.36, (90, 160, 110), top=(110, 186, 128))
    c.bench(0.0, 0.2, 0.02)
    # biển trạm
    x0, y0 = c.xy(0.38, 0.12, 0.02)
    x1, y1 = c.xy(0.38, 0.12, 0.5)
    c.line2((x0, y0), (x1, y1), (120, 126, 132), 1.6)
    c.circ(x1, y1, 8, (40, 110, 200))
    c.circ(x1, y1, 5, (250, 250, 250))
    c.bush(-0.42, 0.42, 0.05)


def _metro(c, lv):
    """Ga tàu điện ngầm 2×1: lối xuống có mái kính cong, chữ M, quảng trường lát gạch."""
    c.box(-0.48, -0.48, 0.48, 0.48, 0, 0.012, (196, 194, 186), top=(214, 210, 200), cast=False)
    c.pavers(-0.46, -0.46, 0.46, 0.46, 0.012, 16, 8, (216, 210, 198))
    # hố cầu thang
    c.box(-0.3, -0.2, 0.22, 0.12, 0.0, 0.013, (90, 94, 100), top=(70, 74, 80), cast=False)
    for i in range(6):
        u = -0.26 + i * 0.07
        c.line((u, -0.18, 0.014), (u, 0.1, 0.014), (150, 154, 160), 2)
    # vòm kính
    for k in range(8):
        a0, a1 = k / 8 * math.pi, (k + 1) / 8 * math.pi
        z0, z1 = 0.05 + 0.26 * math.sin(a0), 0.05 + 0.26 * math.sin(a1)
        v0, v1 = -0.2 + 0.32 * (1 - math.cos(a0)) / 2, -0.2 + 0.32 * (1 - math.cos(a1)) / 2
        col = mix((120, 190, 226), (220, 240, 250), abs(math.cos((a0 + a1) / 2)) * 0.6)
        c.poly([(-0.32, v0, z0), (0.24, v0, z0), (0.24, v1, z1), (-0.32, v1, z1)], col)
        c.line((-0.32, v1, z1), (0.24, v1, z1), (90, 110, 130), 1)
    c.cast(-0.32, -0.2, 0.24, 0.12, 0.3)
    for u in (-0.32, -0.04, 0.24):
        c.line((u, -0.2, 0.05), (u, 0.12, 0.05), (90, 110, 130), 2)
    # trụ biển chữ M
    c.box(0.32, 0.22, 0.4, 0.3, 0.012, 0.6, (60, 70, 80))
    x, y = c.xy(0.36, 0.3, 0.68)
    c.circ(x, y, 13, (230, 60, 50))
    c.line2((x - 6, y + 5), (x - 6, y - 5), (255, 255, 255), 2.2)
    c.line2((x - 6, y - 5), (x, y + 1), (255, 255, 255), 2.2)
    c.line2((x, y + 1), (x + 6, y - 5), (255, 255, 255), 2.2)
    c.line2((x + 6, y - 5), (x + 6, y + 5), (255, 255, 255), 2.2)
    for u, v in ((-0.42, 0.38), (0.0, 0.4), (0.42, -0.4)):
        c.bush(u, v, 0.045, (84, 156, 70), 0.012)
    c.bench(-0.2, 0.32, 0.012)


def _siren(c, x, y, k=1.0):
    """Đèn báo hiệu đỏ – xanh trên nóc xe (tọa độ màn hình)."""
    c.poly2([(x - 7 * k, y), (x, y - 3 * k), (x, y + 1 * k), (x - 7 * k, y + 4 * k)], (230, 40, 40))
    c.poly2([(x, y - 3 * k), (x + 7 * k, y), (x + 7 * k, y + 4 * k), (x, y + 1 * k)], (50, 110, 230))


def _fire_station(c, lv):
    """Trạm cứu hỏa: nhà gạch đỏ hai cửa xe, tháp phơi vòi, xe thang đỗ trước sân kẻ vạch."""
    c.box(-0.48, -0.48, 0.48, 0.48, 0, 0.012, (150, 150, 146), top=(178, 178, 172), cast=False)
    c.box(-0.46, 0.12, 0.3, 0.46, 0.012, 0.016, (186, 186, 180), top=(204, 204, 198), cast=False)
    for u in (-0.3, -0.07, 0.16):
        c.line((u, 0.14, 0.017), (u, 0.44, 0.017), (240, 200, 60), 2)
    wall = (184, 64, 50)
    # tháp phơi vòi (phía sau, vẽ trước)
    T, TR = c.box(0.3, -0.44, 0.44, -0.3, 0.012, 0.86, wall)
    for f in (T, TR):
        f.hline(0, 1, 0.3, (236, 230, 218), 2)
        f.window(0.3, 0.7, 0.62, 0.76, cross=False, sill=False)
    c.box(0.29, -0.45, 0.45, -0.29, 0.86, 0.9, (130, 44, 36), cast=False)
    L, R = c.box(-0.44, -0.42, 0.3, 0.1, 0.012, 0.42, wall)
    for f in (L, R):
        f.rect(0, 1, 0.012, 0.04, (120, 42, 34))
        f.hline(0, 1, 0.31, (238, 234, 222), 3)
    for s0, s1 in ((0.07, 0.45), (0.55, 0.93)):       # hai cửa cuốn cho xe
        L.rect(s0 - 0.02, s1 + 0.02, 0.012, 0.28, (238, 234, 222))
        L.rect(s0, s1, 0.012, 0.26, (212, 214, 218))
        for k in range(1, 6):
            L.hline(s0, s1, 0.012 + k * 0.042, (168, 172, 178))
    n = R.cnt(3)
    for i in range(n):
        R.window((i + 0.2) / n, (i + 0.8) / n, 0.12, 0.25, sill=False)
    for i in range(4):
        L.window(0.06 + i * 0.235, 0.2 + i * 0.235, 0.33, 0.4, cross=False, sill=False)
    c.box(-0.46, -0.44, 0.32, 0.12, 0.42, 0.45, (140, 48, 38), top=(120, 122, 120), cast=False)
    # xe cứu hỏa có thang
    red = (222, 40, 36)
    L2, R2 = c.box(-0.38, 0.2, 0.12, 0.36, 0.03, 0.2, red)
    for f in (L2, R2):
        f.rect(0, 1, 0.1, 0.13, (246, 246, 240))
    L2.rect(0.74, 0.97, 0.13, 0.19, (150, 200, 226))
    R2.rect(0.12, 0.88, 0.13, 0.19, (150, 200, 226))
    c.line((-0.36, 0.28, 0.24), (0.02, 0.28, 0.27), (230, 230, 226), 3)     # thang
    c.line((-0.36, 0.25, 0.23), (0.02, 0.25, 0.26), (230, 230, 226), 2)
    for k in range(6):
        u = -0.34 + k * 0.065
        c.line((u, 0.25, 0.23 + 0.0045 * k), (u, 0.28, 0.24 + 0.0045 * k), (200, 200, 196), 1)
    for u in (-0.3, 0.04):
        x, y = c.xy(u, 0.36, 0.03)
        c.circ(x, y, 6, (40, 44, 48))
    x, y = c.xy(0.08, 0.28, 0.2)
    _siren(c, x, y - 3, 0.9)
    # trụ nước cứu hỏa
    c.lathe(0.38, 0.38, 0.012, 0.12, lambda t: 0.03 if t < 0.8 else 0.022, (220, 50, 40), rows=2)
    c.bush(0.42, 0.18, 0.05)


def _police(c, lv):
    """Đồn công an: nhà hai tầng tường vàng nhạt mái xanh, huy hiệu sao, cột cờ, xe tuần tra."""
    c.lawn(col=(124, 180, 88))
    c.pavers(-0.46, 0.14, 0.46, 0.46, 0.008, 8, 3, (200, 198, 190))
    wall = (246, 234, 190)
    L, R = c.box(-0.42, -0.42, 0.34, 0.1, 0.008, 0.46, wall)
    for f in (L, R):
        f.rect(0, 1, 0.008, 0.05, (150, 140, 110))
        f.hline(0, 1, 0.24, (226, 210, 160), 2)
        n = f.cnt(4)
        for i in range(n):
            if f.side == "L" and i in (1, 2):
                continue        # chừa chỗ cho cửa chính
            for z0, z1 in ((0.09, 0.2), (0.29, 0.4)):
                f.window((i + 0.22) / n, (i + 0.78) / n, z0, z1, cross=True, sill=True)
    L.door(0.4, 0.6, 0.008, 0.19, (40, 70, 130))
    L.window(0.3, 0.7, 0.29, 0.4, cross=True, sill=True)
    c.hip(-0.44, -0.44, 0.36, 0.12, 0.46, 0.14, (52, 92, 164), rows=6, cols=12)
    # huy hiệu sao vàng trên mặt tiền
    x, y = c.xy(-0.04, 0.1, 0.235)
    c.circ(x, y, 10, (200, 40, 40))
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = 8 if k % 2 == 0 else 3.4
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    c.poly2(pts, (255, 220, 60))
    # cột cờ
    x0, y0 = c.xy(-0.38, 0.4, 0.008)
    x1, y1 = c.xy(-0.38, 0.4, 0.95)
    c.line2((x0, y0), (x1, y1), (200, 204, 208), 1.6)
    c.poly2([(x1, y1), (x1 + 24, y1 + 4), (x1, y1 + 13)], (220, 40, 40))
    c.circ(x1 + 8, y1 + 6, 2.4, (255, 220, 60))
    # xe tuần tra trắng – xanh
    L2, R2 = c.box(0.04, 0.22, 0.36, 0.36, 0.03, 0.1, (244, 246, 250))
    for f in (L2, R2):
        f.rect(0, 1, 0.05, 0.075, (40, 80, 170))
    c.box(0.1, 0.23, 0.28, 0.35, 0.1, 0.155, (150, 200, 226), cast=False)
    x, y = c.xy(0.19, 0.29, 0.155)
    _siren(c, x, y - 2, 0.8)
    for u in (0.1, 0.3):
        x, y = c.xy(u, 0.36, 0.03)
        c.circ(x, y, 5, (40, 44, 48))
    c.bush(0.42, -0.4, 0.05)
    c.bush(0.42, 0.06, 0.045, (92, 160, 70))


def _hospital(c, lv):
    """Bệnh viện 2×1: khối nhà trắng nhiều tầng, biển chữ thập đỏ, khu cấp cứu có sân trực thăng, xe cứu thương."""
    c.box(-0.48, -0.48, 0.48, 0.48, 0, 0.012, (196, 198, 196), top=(214, 216, 212), cast=False)
    c.pavers(-0.46, 0.16, 0.46, 0.46, 0.012, 12, 3, (216, 214, 206))
    wall = (246, 248, 250)
    # khu cấp cứu thấp tầng (bên phải, phía sau)
    E, ER = c.box(0.24, -0.42, 0.46, 0.1, 0.012, 0.26, wall)
    for f in (E, ER):
        f.rect(0, 1, 0.012, 0.04, (150, 170, 190))
        f.rect(0, 1, 0.2, 0.225, (220, 50, 50))
    E.rect(0.25, 0.75, 0.012, 0.14, (140, 190, 224))
    n = ER.cnt(3)
    for i in range(n):
        ER.window((i + 0.25) / n, (i + 0.75) / n, 0.07, 0.16, cross=False, sill=False)
    c.disc(0.35, -0.16, 0.262, 0.085, (78, 86, 92))             # sân trực thăng
    c.disc(0.35, -0.16, 0.263, 0.07, (96, 104, 110))
    for a, b in (((0.32, -0.2), (0.32, -0.12)), ((0.38, -0.2), (0.38, -0.12)), ((0.32, -0.16), (0.38, -0.16))):
        c.line((a[0], a[1], 0.264), (b[0], b[1], 0.264), (250, 250, 250), 2)
    # khối nhà chính 5 tầng
    L, R = c.box(-0.44, -0.42, 0.2, 0.1, 0.012, 0.64, wall)
    for f in (L, R):
        f.rect(0, 1, 0.012, 0.05, (150, 170, 190))
        n = f.cnt(4)
        for i in range(n):
            for z0, z1 in ((0.16, 0.23), (0.28, 0.35), (0.4, 0.47), (0.52, 0.59)):
                if f.side == "L" and z0 < 0.2 and 0.35 < (i + 0.5) / n < 0.65:
                    continue
                f.window((i + 0.18) / n, (i + 0.82) / n, z0, z1, cross=False, sill=False,
                         glass=((70, 130, 170), (190, 230, 246)))
        f.hline(0, 1, 0.13, (60, 150, 200), 3)
    L.rect(0.38, 0.62, 0.012, 0.14, (140, 190, 224))             # sảnh kính
    L.vline(0.5, 0.012, 0.14, (240, 244, 248), 2)
    c.box(-0.46, -0.44, 0.22, 0.12, 0.64, 0.665, (222, 226, 230), top=(182, 188, 194), cast=False)
    # biển chữ thập đỏ trên mái
    S, _ = c.box(-0.2, 0.05, -0.04, 0.09, 0.665, 0.82, (252, 252, 252))
    S.rect(0.38, 0.62, 0.685, 0.8, (222, 36, 40))
    S.rect(0.14, 0.86, 0.722, 0.762, (222, 36, 40))
    # xe cứu thương
    L2, R2 = c.box(-0.34, 0.24, -0.02, 0.38, 0.03, 0.17, (250, 250, 250))
    for f in (L2, R2):
        f.rect(0, 1, 0.08, 0.105, (226, 50, 50))
    L2.rect(0.74, 0.97, 0.11, 0.16, (150, 200, 226))
    x, y = c.xy(-0.18, 0.31, 0.17)
    _siren(c, x, y - 2, 0.8)
    for u in (-0.28, -0.06):
        x, y = c.xy(u, 0.38, 0.03)
        c.circ(x, y, 5, (40, 44, 48))
    for u, v in ((0.44, 0.42), (0.26, 0.44)):
        x, y = c.xy(u, v)
        c.tree(x, y, 46, (86, 160, 70), int(u * 100) & 7)
    c.bench(0.12, 0.3, 0.012)


# ===================================================================================== công trình mới (bộ mở rộng)
def _slab(c, col=(200, 196, 186), top=(216, 212, 200)):
    c.box(-0.48, -0.48, 0.48, 0.48, 0, 0.012, col, top=top, cast=False)


def _windows_rows(f, rows, n, z0=0.08, step=0.2, h=0.12, **kw):
    cnt = f.cnt(n)
    for j in range(rows):
        z = z0 + j * step
        for i in range(cnt):
            f.window((i + 0.2) / cnt, (i + 0.8) / cnt, z, z + h, **kw)


def _townhouse(c, lv):
    """Nhà phố: dãy hai căn ba tầng mặt tiền hẹp, mái ngói hồi, ban công, hoa trước cửa."""
    _slab(c)
    for u0, u1, wall, roof in ((-0.42, -0.02, (244, 216, 170), (186, 86, 58)),
                               (0.02, 0.42, (214, 230, 238), (66, 104, 150))):
        L, R = c.box(u0, -0.36, u1, 0.2, 0.012, 0.7, wall)
        for f in (L, R):
            f.rect(0, 1, 0.012, 0.05, shade(wall, 0.72))
            f.hline(0, 1, 0.27, shade(wall, 0.84), 2)
            f.hline(0, 1, 0.49, shade(wall, 0.84), 2)
        _windows_rows(R, 3, 2, 0.08, 0.22, 0.12, cross=True, sill=False)
        L.door(0.36, 0.64, 0.012, 0.17, (112, 74, 48))
        for z in (0.3, 0.52):
            L.window(0.22, 0.78, z, z + 0.13, cross=True, sill=True)
        c.box(u0 + 0.04, 0.2, u1 - 0.04, 0.26, 0.29, 0.31, (240, 240, 234), cast=False)      # ban công
        c.line((u0 + 0.04, 0.26, 0.36), (u1 - 0.04, 0.26, 0.36), (90, 96, 100), 2)
        c.gable(u0 - 0.01, -0.37, u1 + 0.01, 0.21, 0.7, 0.15, roof, wall, axis="v", rows=6, cols=8)
    c.flowers(-0.22, 0.36, 0.06, [(240, 110, 130), (255, 220, 110)], 18)
    c.flowers(0.22, 0.36, 0.06, [(250, 150, 80), (250, 250, 240)], 18)
    c.lamp(0.0, 0.42, 0.012, 0.34)


def _eco_village(c, lv):
    """Khu nhà sinh thái 2×2: các căn nhà gỗ mái cỏ xanh, pin mặt trời, vườn rau và lối đi lát gỗ."""
    c.lawn(col=(126, 186, 88))
    c.pavers(-0.06, -0.46, 0.06, 0.46, 0.008, 1, 12, (196, 160, 112))
    c.pavers(-0.46, -0.06, 0.46, 0.06, 0.008, 12, 1, (196, 160, 112))
    spots = [(-0.3, -0.3), (0.3, -0.3), (-0.3, 0.3), (0.3, 0.3)]
    for i, (u, v) in enumerate(spots):
        wood = ((196, 146, 98), (214, 170, 120), (186, 138, 92), (204, 158, 108))[i]
        L, R = c.box(u - 0.13, v - 0.11, u + 0.13, v + 0.11, 0.008, 0.36, wood)
        for f in (L, R):
            for k in range(1, 8):
                f.hline(0, 1, 0.008 + k * 0.045, shade(wood, 0.86), 1)
            f.window(0.2, 0.45, 0.12, 0.26, cross=True, sill=False)
            f.window(0.58, 0.82, 0.12, 0.26, cross=True, sill=False)
        L.door(0.47, 0.56, 0.008, 0.2, (120, 80, 50))
        c.gable(u - 0.14, v - 0.12, u + 0.14, v + 0.12, 0.36, 0.12, (96, 156, 70), wood, axis="u", rows=5, cols=8)
        x, y = c.xy(u + 0.04, v - 0.04, 0.42)     # pin mặt trời trên mái
        c.poly2([(x - 9, y - 1), (x + 3, y - 7), (x + 11, y - 3), (x - 1, y + 3)], (48, 82, 150))
        c.line2((x - 4, y - 4), (x + 6, y), (120, 160, 220), 1)
        c.flowers(u + 0.16, v + 0.16, 0.05, [(250, 210, 80), (240, 120, 140)], 12)
    for j in range(4):                  # luống rau
        u = -0.44 + j * 0.06
        c.box(u, 0.12, u + 0.04, 0.2, 0.008, 0.03, (120, 84, 52), top=(96, 160, 70), cast=False)
    x, y = c.xy(0.44, -0.44)
    c.tree(x, y, 70, (84, 160, 72), 2)
    x, y = c.xy(-0.44, 0.44)
    c.tree(x, y, 62, (96, 170, 76), 5)


def _library(c, lv):
    """Thư viện: nhà gạch có hàng cột trắng, bậc thềm, mái vòm xanh, sân đọc sách."""
    _slab(c, (198, 192, 180), (220, 214, 200))
    c.pavers(-0.46, 0.14, 0.46, 0.46, 0.012, 8, 3, (214, 208, 194))
    wall = (196, 112, 82)
    L, R = c.box(-0.38, -0.38, 0.34, 0.1, 0.012, 0.46, wall)
    for f in (L, R):
        f.rect(0, 1, 0.012, 0.06, (226, 222, 210))
        f.rect(0, 1, 0.4, 0.46, (236, 232, 220))
        _windows_rows(f, 2, 3, 0.1, 0.16, 0.12, cross=True, sill=True)
    L.door(0.43, 0.57, 0.06, 0.24, (70, 60, 52))
    for i in range(5):                 # hàng cột
        u = -0.3 + i * 0.14
        c.lathe(u, 0.16, 0.05, 0.4, lambda t: 0.018, (246, 244, 236), rows=2)
    c.box(-0.36, 0.1, 0.32, 0.22, 0.012, 0.05, (232, 228, 216), cast=False)          # bậc thềm
    c.box(-0.38, 0.1, 0.34, 0.2, 0.4, 0.44, (244, 240, 230), cast=False)             # mái hiên
    c.lathe(-0.02, -0.14, 0.46, 0.62, lambda t: 0.14 * math.sqrt(max(0.0, 1 - t * t)), (80, 150, 140), rows=6,
            cast=False)
    c.bench(-0.3, 0.36, 0.012)
    c.bench(0.24, 0.36, 0.012)
    x, y = c.xy(0.42, -0.4)
    c.tree(x, y, 60, (88, 160, 70), 1)


def _farmers_market(c, lv):
    """Chợ nông sản 2×1: dãy sạp mái bạt sọc, thùng rau quả nhiều màu, người mua đông vui."""
    _slab(c, (190, 180, 160), (212, 200, 176))
    c.pavers(-0.46, -0.46, 0.46, 0.46, 0.012, 14, 8, (214, 204, 182))
    stripes = ((226, 72, 58), (62, 150, 90), (240, 170, 40), (60, 120, 200))
    produce = ((230, 60, 50), (250, 190, 40), (110, 180, 70), (240, 130, 40), (150, 80, 160))
    for i in range(4):
        u0 = -0.44 + i * 0.23
        col = stripes[i]
        c.box(u0, -0.2, u0 + 0.2, 0.06, 0.012, 0.1, (170, 124, 80))      # quầy gỗ
        for k in range(4):            # thùng hàng
            cu = u0 + 0.025 + k * 0.045
            c.box(cu, -0.04, cu + 0.04, 0.04, 0.1, 0.13, produce[(i + k) % 5], cast=False)
        for p in ((u0 + 0.01, -0.2), (u0 + 0.19, -0.2), (u0 + 0.01, 0.06), (u0 + 0.19, 0.06)):
            c.box(p[0] - 0.006, p[1] - 0.006, p[0] + 0.006, p[1] + 0.006, 0.012, 0.32, (110, 90, 70), cast=False)
        # mái bạt sọc
        for k in range(6):
            a0, a1 = u0 - 0.01 + k * 0.037, u0 - 0.01 + (k + 1) * 0.037
            c.poly([(a0, -0.22, 0.34), (a1, -0.22, 0.34), (a1, 0.09, 0.28), (a0, 0.09, 0.28)],
                   col if k % 2 == 0 else (250, 250, 244))
    for u, v in ((-0.3, 0.3), (0.0, 0.34), (0.3, 0.28)):
        c.flowers(u, v, 0.05, [(250, 210, 80), (240, 110, 130), (250, 250, 240)], 10, 0.012)
    c.lamp(0.44, 0.4, 0.012, 0.3)


def _hotel(c, lv):
    """Khách sạn 1×2: tòa tháp kính nhiều tầng, sảnh có mái che, hồ bơi xanh trên sân."""
    _slab(c, (190, 192, 190), (210, 210, 204))
    c.box(-0.4, 0.08, 0.4, 0.44, 0.012, 0.03, (220, 230, 236), top=(80, 180, 220), cast=False)   # hồ bơi
    c.box(-0.36, 0.12, 0.36, 0.4, 0.03, 0.031, (110, 200, 230), cast=False)
    for k in range(3):
        c.line((-0.32 + k * 0.03, 0.16, 0.032), (0.3 - k * 0.04, 0.38, 0.032), (200, 240, 250), 1)
    for u in (-0.3, 0.3):
        c.box(u - 0.05, 0.42, u + 0.05, 0.46, 0.03, 0.05, (240, 240, 236), cast=False)
    for u, v in ((-0.44, -0.46), (0.44, -0.46)):      # cọ phía sau: vẽ trước tòa tháp
        x, y = c.xy(u, v)
        c.tree(x, y, 70, (70, 150, 70), 3, "palm")
    wall = (236, 228, 214)
    h = 1.25
    L, R = c.box(-0.3, -0.42, 0.3, 0.0, 0.012, h, wall)
    for f in (L, R):
        f.rect(0, 1, 0.012, 0.1, (110, 90, 70))
        n = 9
        for j in range(n):
            z = 0.14 + j * 0.12
            f.rect(0.04, 0.96, z, z + 0.08, (70, 130, 170))
            f.hline(0.04, 0.96, z + 0.09, (250, 250, 246), 2)
        f.rect(0, 1, h - 0.06, h, (200, 160, 80))
    c.box(-0.32, -0.44, 0.32, 0.02, h, h + 0.03, (246, 240, 230), top=(170, 170, 166), cast=False)
    x, y = c.xy(0.0, 0.0, h - 0.04)
    c.circ(x, y, 6, (250, 214, 90))
    c.box(-0.2, 0.0, 0.2, 0.08, 0.1, 0.12, (200, 160, 80), cast=False)             # mái sảnh


def _community_garden(c, lv):
    """Vườn cộng đồng: các luống rau hoa có viền gỗ, giàn leo, thùng tưới, ghế nghỉ."""
    c.lawn(col=(122, 180, 84))
    crops = ((110, 176, 70), (240, 180, 60), (220, 90, 80), (90, 150, 60), (160, 110, 190), (250, 220, 90))
    for i in range(3):
        for j in range(2):
            u, v = -0.32 + i * 0.25, -0.24 + j * 0.3
            c.box(u - 0.09, v - 0.1, u + 0.09, v + 0.1, 0.006, 0.05, (150, 104, 66), top=(110, 78, 50))
            c.flowers(u, v, 0.07, [crops[(i * 2 + j) % 6], crops[(i + j + 3) % 6]], 18, 0.05)
    for u in (-0.44, 0.44):           # giàn leo
        c.box(u - 0.01, -0.44, u + 0.01, -0.42, 0.006, 0.3, (130, 96, 64), cast=False)
    c.line((-0.44, -0.43, 0.3), (0.44, -0.43, 0.3), (130, 96, 64), 2)
    c.bush(0.0, -0.43, 0.05, (80, 150, 60), 0.25, cast=False)
    c.bench(0.2, 0.38, 0.006)
    c.lathe(-0.36, 0.36, 0.006, 0.08, lambda t: 0.035, (70, 140, 200), cap=(50, 110, 170), rows=2)


def _fountain(c, lv):
    """Đài phun nước: quảng trường lát đá tròn, bể nước nhiều tầng, tia nước, ghế và đèn."""
    _slab(c, (196, 190, 178), (214, 208, 196))
    c.pavers(-0.46, -0.46, 0.46, 0.46, 0.012, 8, 8, (222, 214, 198))
    c.disc(0, 0, 0.013, 0.36, (196, 186, 170))
    c.lathe(0, 0, 0.013, 0.07, lambda t: 0.3, (220, 214, 204), cap=(80, 170, 220), rows=2)
    c.disc(0, 0, 0.071, 0.26, (110, 196, 236))
    c.lathe(0, 0, 0.07, 0.24, lambda t: 0.05 - 0.02 * t, (232, 228, 220), rows=3, cast=False)
    c.lathe(0, 0, 0.24, 0.28, lambda t: 0.12, (226, 220, 210), cap=(110, 196, 236), rows=1, cast=False)
    x, y = c.xy(0, 0, 0.28)
    for k in range(7):                  # tia nước
        a = -1.2 + k * 0.4
        c.line2((x, y), (x + math.sin(a) * 18, y - 26 + abs(a) * 8), (210, 240, 255), 2)
        c.circ(x + math.sin(a) * 22, y - 18 + abs(a) * 10, 2.4, (230, 248, 255))
    c.line2((x, y), (x, y - 34), (230, 248, 255), 3)
    for u, v, ax in ((-0.4, 0.0, "v"), (0.0, 0.4, "u")):
        c.bench(u, v, 0.012, ax)
    c.lamp(0.38, -0.38, 0.012, 0.36)
    c.flowers(-0.38, 0.38, 0.06, [(240, 110, 130), (250, 214, 90)], 16, 0.012)


def _pond(c, lv):
    """Hồ điều hòa 2×2: mặt hồ xanh có bờ đá và cỏ lau, cây cầu gỗ, sen nở, đường đi dạo quanh hồ."""
    c.lawn(col=(120, 182, 86))
    c.disc(0.02, 0.02, 0.006, 0.42, (196, 184, 150), n=40, sq=0.92)
    c.disc(0.02, 0.02, 0.007, 0.39, (60, 140, 180), n=40, sq=0.92)
    c.disc(-0.04, -0.04, 0.008, 0.28, (86, 170, 210), n=36, sq=0.9)
    r = random.Random(4)
    for _ in range(9):                  # lá sen, hoa sen
        u, v = r.uniform(-0.25, 0.3), r.uniform(-0.25, 0.3)
        c.disc(u, v, 0.009, 0.03, (70, 150, 70), n=10)
        if r.random() < 0.5:
            x, y = c.xy(u, v, 0.012)
            c.circ(x, y - 2, 3, (246, 170, 200))
    for k in range(10):                 # cỏ lau ven bờ
        a = k / 10 * math.tau
        u, v = 0.02 + 0.4 * math.cos(a), 0.02 + 0.37 * math.sin(a)
        c.bush(u, v, 0.035, (92, 150, 70), 0.006, cast=False)
    c.box(-0.08, 0.16, 0.08, 0.44, 0.02, 0.04, (178, 132, 86), top=(196, 150, 100))      # cầu gỗ
    for v in (0.18, 0.3, 0.42):
        c.box(-0.08, v - 0.005, 0.08, v + 0.005, 0.04, 0.05, (150, 108, 70), cast=False)
    for u, v in ((-0.44, -0.44), (0.44, -0.4)):
        x, y = c.xy(u, v)
        c.tree(x, y, 72, (86, 156, 74), 6)


def _hydro(c, lv):
    """Thủy điện nhỏ 2×1: đập bê tông có nước xả trắng xóa, nhà máy phát điện, đường dây."""
    c.box(-0.48, -0.48, 0.48, 0.48, 0, 0.012, (120, 150, 110), top=(130, 176, 100), cast=False)
    c.box(-0.46, -0.46, 0.46, -0.06, 0.012, 0.02, (60, 130, 170), top=(70, 150, 196), cast=False)   # hồ chứa
    L, R = c.box(-0.46, -0.1, 0.46, 0.02, 0.012, 0.34, (196, 198, 192))             # thân đập
    for f in (L, R):
        f.rect(0, 1, 0.3, 0.34, (176, 178, 172))
        for i in range(1, 8):
            f.vline(i / 8, 0.02, 0.3, (170, 172, 168))
    for i in range(3):                  # cửa xả
        u = -0.3 + i * 0.3
        c.poly([(u - 0.06, 0.02, 0.2), (u + 0.06, 0.02, 0.2), (u + 0.08, 0.22, 0.02), (u - 0.08, 0.22, 0.02)],
               (220, 240, 250))
        c.poly([(u - 0.03, 0.02, 0.2), (u + 0.03, 0.02, 0.2), (u + 0.04, 0.22, 0.02), (u - 0.04, 0.22, 0.02)],
               (250, 254, 255))
    c.box(-0.46, 0.22, 0.46, 0.46, 0.012, 0.02, (70, 150, 196), top=(90, 170, 210), cast=False)    # kênh xả
    L, R = c.box(0.18, -0.4, 0.42, -0.16, 0.34, 0.52, (230, 232, 226))              # nhà máy
    for f in (L, R):
        f.window(0.15, 0.85, 0.38, 0.47, cross=False, sill=False)
    c.box(0.17, -0.41, 0.43, -0.15, 0.52, 0.55, (90, 120, 150), cast=False)
    for u in (-0.36, -0.1):            # cột điện
        c.box(u - 0.01, -0.3, u + 0.01, -0.28, 0.34, 0.66, (130, 136, 140), cast=False)
    c.line((-0.36, -0.29, 0.64), (0.3, -0.28, 0.54), (80, 84, 88), 1)


def _biomass(c, lv):
    """Điện sinh khối 2×1: lò đốt cao có ống khói hơi nước trắng, bãi chứa củi trấu, băng chuyền."""
    _slab(c, (176, 172, 160), (196, 190, 176))
    for i in range(3):                  # đống trấu, gỗ vụn
        u = -0.38 + i * 0.16
        c.lathe(u, 0.24, 0.012, 0.14, lambda t: 0.09 * (1 - t * 0.85), (186, 150, 90), rows=4)
    c.line((-0.1, 0.24, 0.12), (0.1, 0.0, 0.3), (90, 96, 100), 4)        # băng chuyền
    wall = (214, 216, 206)
    L, R = c.box(0.0, -0.4, 0.42, 0.1, 0.012, 0.5, wall)
    for f in (L, R):
        f.rect(0, 1, 0.012, 0.06, (120, 140, 110))
        f.rect(0, 1, 0.42, 0.46, (110, 170, 90))
        _windows_rows(f, 2, 4, 0.12, 0.16, 0.1, cross=False, sill=False)
    c.box(-0.01, -0.41, 0.43, 0.11, 0.5, 0.53, (190, 196, 186), top=(150, 156, 150), cast=False)
    c.lathe(0.28, -0.26, 0.53, 1.05, lambda t: 0.06, (226, 228, 222), colf=lambda t: (110, 170, 90) if t > 0.86 else (226, 228, 222), rows=6)
    x, y = c.xy(0.28, -0.26, 1.1)
    for k in range(4):                  # hơi nước
        c.circ(x + k * 4, y - k * 8, 7 + k * 2, (244, 246, 246))
    c.bush(-0.42, -0.4, 0.05)


def _textile(c, lv):
    """Xưởng dệt may 2×1: nhà xưởng mái răng cưa, cửa cuốn, xe tải giao hàng, cuộn vải trên bãi."""
    _slab(c, (176, 176, 170), (196, 196, 190))
    wall = (226, 214, 196)
    L, R = c.box(-0.44, -0.4, 0.3, 0.1, 0.012, 0.34, wall)
    for f in (L, R):
        f.rect(0, 1, 0.012, 0.05, (150, 120, 90))
        f.hline(0, 1, 0.26, (196, 120, 90), 4)
    L.rect(0.1, 0.36, 0.012, 0.2, (160, 166, 170))
    L.rect(0.56, 0.82, 0.012, 0.2, (160, 166, 170))
    for k in range(1, 6):
        L.hline(0.1, 0.36, 0.012 + k * 0.035, (130, 136, 140))
        L.hline(0.56, 0.82, 0.012 + k * 0.035, (130, 136, 140))
    for i in range(5):                  # mái răng cưa có kính
        u0, u1 = -0.44 + i * 0.148, -0.44 + (i + 1) * 0.148
        c.poly([(u0, -0.4, 0.34), (u0, 0.1, 0.34), (u1, 0.1, 0.48), (u1, -0.4, 0.48)], (196, 106, 80))
        c.poly([(u1, -0.4, 0.48), (u1, 0.1, 0.48), (u1, 0.1, 0.34), (u1, -0.4, 0.34)], (150, 200, 226))
    c.lathe(0.38, -0.3, 0.012, 0.72, lambda t: 0.035, (170, 90, 70), rows=6)          # ống khói nhỏ
    L2, R2 = c.box(0.34, 0.18, 0.46, 0.4, 0.02, 0.16, (240, 240, 236))                   # xe tải
    c.box(0.34, 0.12, 0.46, 0.18, 0.02, 0.12, (60, 120, 190))
    for u in (-0.36, -0.24, -0.12):     # cuộn vải
        c.lathe(u, 0.3, 0.012, 0.09, lambda t: 0.04, ((220, 80, 90), (80, 140, 210), (250, 200, 80))[int((u + 0.4) / 0.12) % 3],
                cap=(240, 236, 226), rows=2)


def _tech_park(c, lv):
    """Khu công nghệ cao 2×2: hai tòa kính cong nối cầu kính, mái xanh, quảng trường và cây xanh."""
    c.lawn(col=(124, 184, 90))
    c.pavers(-0.3, -0.06, 0.46, 0.46, 0.008, 10, 7, (220, 216, 206))
    for (u0, v0, u1, v1, h, col) in ((-0.44, -0.44, -0.06, -0.12, 0.9, (90, 170, 200)),
                                     (0.06, -0.44, 0.44, -0.12, 0.66, (120, 190, 160))):
        L, R = c.box(u0, v0, u1, v1, 0.008, h, (226, 236, 240))
        for f in (L, R):
            f.grad(0, 1, 0.06, h - 0.03, shade(col, 0.75), mix(col, (230, 248, 252), 0.6), n=14)
            for j in range(int(h / 0.1)):
                f.hline(0, 1, 0.06 + j * 0.1, (230, 244, 248), 1)
            for i in range(1, f.cnt(8)):
                f.vline(i / f.cnt(8), 0.06, h - 0.03, (200, 226, 236))
        c.box(u0 - 0.01, v0 - 0.01, u1 + 0.01, v1 + 0.01, h, h + 0.03, (240, 244, 244), top=(96, 170, 90), cast=False)
    c.box(-0.06, -0.34, 0.06, -0.22, 0.4, 0.5, (170, 220, 240), cast=False)            # cầu kính
    c.lathe(-0.25, -0.28, 0.93, 1.1, lambda t: 0.012, (200, 206, 210), rows=1, cast=False)
    L, R = c.box(-0.36, 0.08, -0.1, 0.34, 0.008, 0.3, (236, 240, 242))                  # tòa thấp
    for f in (L, R):
        f.rect(0.05, 0.95, 0.08, 0.24, (90, 160, 200))
    c.box(-0.37, 0.07, -0.09, 0.35, 0.3, 0.32, (246, 246, 244), top=(110, 180, 96), cast=False)
    for u, v in ((0.1, 0.1), (0.38, 0.1), (0.1, 0.4), (0.38, 0.4)):
        x, y = c.xy(u, v)
        c.tree(x, y, 52, (86, 164, 74), int(u * 10 + v * 7))


def _compost(c, lv):
    """Trạm ủ phân hữu cơ: các ô ủ bằng gỗ, đống phân xanh nâu, thùng chứa và bao phân bón."""
    _slab(c, (160, 150, 130), (182, 170, 146))
    for i in range(3):
        u = -0.36 + i * 0.26
        c.box(u - 0.11, -0.36, u + 0.11, -0.08, 0.012, 0.16, (160, 116, 72), top=(110, 84, 60))
        c.lathe(u, -0.22, 0.1, 0.2, lambda t: 0.09 * (1 - t), ((110, 84, 56), (100, 140, 60), (120, 96, 60))[i], rows=3,
                cast=False)
    for u in (-0.3, -0.18):             # thùng xanh
        c.lathe(u, 0.24, 0.012, 0.16, lambda t: 0.05, (60, 140, 80), cap=(40, 110, 60), rows=3)
    for k in range(3):                  # bao phân bón
        c.box(0.08 + k * 0.1, 0.18, 0.16 + k * 0.1, 0.3, 0.012, 0.07, (230, 220, 190), top=(120, 170, 80))
    c.bush(0.4, 0.4, 0.05)
    c.bush(-0.42, 0.42, 0.045, (92, 160, 70))


def _incinerator(c, lv):
    """Lò đốt rác phát điện 2×1: nhà lò lớn, ống khói cao sọc đỏ trắng, xe rác chờ đổ."""
    _slab(c, (168, 168, 164), (188, 188, 184))
    wall = (200, 204, 210)
    L, R = c.box(-0.44, -0.4, 0.2, 0.12, 0.012, 0.56, wall)
    for f in (L, R):
        f.rect(0, 1, 0.012, 0.06, (120, 126, 132))
        f.rect(0, 1, 0.34, 0.4, (90, 140, 120))
        _windows_rows(f, 1, 5, 0.42, 0.1, 0.09, cross=False, sill=False)
    L.rect(0.2, 0.46, 0.012, 0.24, (110, 116, 120))
    c.box(-0.45, -0.41, 0.21, 0.13, 0.56, 0.59, (186, 190, 196), top=(140, 146, 150), cast=False)
    c.lathe(0.34, -0.26, 0.012, 1.35, lambda t: 0.07 - 0.02 * t, (240, 240, 236),
            colf=lambda t: (210, 60, 50) if int(t * 7) % 2 else (240, 240, 236), rows=14)
    x, y = c.xy(0.34, -0.26, 1.4)
    for k in range(3):
        c.circ(x + 5 * k, y - 8 * k, 8 + 2 * k, (196, 196, 196))
    c.box(0.26, 0.2, 0.44, 0.42, 0.012, 0.13, (60, 150, 90))                             # xe rác
    c.box(0.26, 0.14, 0.44, 0.2, 0.012, 0.1, (240, 240, 236))


def _rain_tank(c, lv):
    """Bể chứa nước mưa: bồn tròn màu xanh, máng thu nước, ống dẫn, vòi và chậu cây."""
    c.lawn(col=(126, 182, 90))
    c.pavers(-0.3, -0.3, 0.3, 0.3, 0.008, 5, 5, (200, 196, 186))
    c.lathe(-0.08, -0.08, 0.008, 0.52, lambda t: 0.2, (70, 150, 200), colf=lambda t: (90, 170, 220) if int(t * 8) % 2 else (70, 150, 200),
            cap=(60, 130, 180), rows=8)
    c.lathe(-0.08, -0.08, 0.52, 0.6, lambda t: 0.2 * (1 - t), (60, 130, 180), rows=2, cast=False)
    c.line((0.12, -0.08, 0.5), (0.3, -0.08, 0.5), (110, 120, 130), 3)          # máng
    c.line((0.3, -0.08, 0.5), (0.3, -0.08, 0.02), (110, 120, 130), 3)
    c.lathe(0.18, 0.2, 0.008, 0.06, lambda t: 0.05, (190, 110, 70), rows=1)
    c.bush(0.18, 0.2, 0.05, (90, 160, 70), 0.06, cast=False)
    c.flowers(-0.36, 0.34, 0.05, [(250, 210, 80), (240, 110, 130)], 12)


def _bike_station(c, lv):
    """Trạm xe đạp công cộng: hàng xe đạp màu xanh trong khung đỗ, cột thanh toán, mái che nhỏ."""
    c.lawn(col=(124, 180, 88))
    c.box(-0.46, -0.2, 0.46, 0.3, 0.006, 0.016, (200, 198, 188), top=(214, 212, 202), cast=False)
    for i in range(6):
        u = -0.38 + i * 0.14
        x, y = c.xy(u, 0.06, 0.016)
        col = (60, 160, 110)
        c.circ(x - 6, y - 5, 5, (40, 44, 48))
        c.circ(x - 6, y - 5, 3.2, (214, 216, 220))
        c.circ(x + 6, y - 2, 5, (40, 44, 48))
        c.circ(x + 6, y - 2, 3.2, (214, 216, 220))
        c.line2((x - 6, y - 5), (x, y - 14), col, 2)
        c.line2((x, y - 14), (x + 6, y - 2), col, 2)
        c.line2((x - 6, y - 5), (x + 6, y - 2), col, 2)
        c.line2((x, y - 14), (x - 2, y - 18), (40, 44, 48), 2)
    c.box(0.36, -0.34, 0.44, -0.26, 0.016, 0.3, (60, 160, 110))                          # cột thanh toán
    Lp, _ = c.faces(0.36, -0.34, 0.44, -0.26)
    Lp.rect(0.2, 0.8, 0.18, 0.26, (200, 236, 250))
    c.box(-0.44, -0.18, 0.3, 0.0, 0.34, 0.36, (60, 160, 110), top=(90, 190, 130))        # mái che
    for u in (-0.42, 0.28):
        c.box(u - 0.008, -0.1, u + 0.008, -0.08, 0.016, 0.34, (110, 116, 120), cast=False)
    c.bush(-0.42, 0.42, 0.05)


def _clinic(c, lv):
    """Trạm y tế: nhà một tầng trắng viền xanh, biển chữ thập xanh lá, mái hiên, xe cứu thương nhỏ."""
    _slab(c, (198, 200, 196), (216, 218, 212))
    wall = (246, 248, 248)
    L, R = c.box(-0.4, -0.4, 0.3, 0.06, 0.012, 0.34, wall)
    for f in (L, R):
        f.rect(0, 1, 0.012, 0.05, (120, 160, 180))
        f.hline(0, 1, 0.3, (70, 170, 120), 4)
        _windows_rows(f, 1, 3, 0.1, 0.1, 0.13, cross=False, sill=False, glass=((70, 130, 170), (190, 230, 246)))
    L.rect(0.4, 0.6, 0.012, 0.22, (140, 190, 224))
    c.box(-0.42, -0.42, 0.32, 0.08, 0.34, 0.37, (236, 240, 240), top=(170, 180, 182), cast=False)
    c.box(-0.15, 0.06, 0.15, 0.2, 0.26, 0.28, (70, 170, 120), cast=False)                # mái hiên
    S, _ = c.box(0.0, -0.1, 0.12, -0.07, 0.37, 0.52, (252, 252, 252))
    S.rect(0.38, 0.62, 0.39, 0.5, (50, 170, 90))
    S.rect(0.14, 0.86, 0.425, 0.465, (50, 170, 90))
    c.box(0.18, 0.22, 0.42, 0.36, 0.012, 0.13, (250, 250, 250))                           # xe cứu thương
    c.box(0.18, 0.22, 0.42, 0.36, 0.06, 0.08, (220, 60, 60), cast=False)
    c.flowers(-0.36, 0.34, 0.05, [(240, 110, 130), (250, 214, 90)], 12)


BUILDERS = {k: v for k, v in globals().items() if k.startswith("_") and k[1:] in (
    "house", "office", "mall", "walkway", "park", "forest", "windmill", "windplant", "solar", "coal", "factory", "recycle",
    "shop", "workshop", "school", "ev_station", "battery", "water_tower", "water_plant", "bus_stop", "metro",
    "fire_station", "police", "hospital", "townhouse", "eco_village", "library", "farmers_market", "hotel", "community_garden", "fountain", "pond", "hydro", "biomass", "textile", "tech_park", "compost", "incinerator", "rain_tank", "bike_station", "clinic")}


WITH_LEVEL = {"_house", "_office", "_mall", "_shop"}


# điểm phụ (dx, dy, độ dài cánh) và điểm xả khói, tính theo px của master, so với tâm ô
HUBS = {"windmill": [(0, -2.0 * ZS - 2, 118)]}


def _at(kind, u, v, z):
    """Vị trí px trên master (so với tâm công trình) của một điểm trên công trình nhiều ô."""
    fu, fv = FOOTPRINTS.get(kind, (1, 1))
    u, v = u * fu, v * fv
    return (u - v) * HW, (u + v) * HH - z * ZS


HUBS["windplant"] = [_at("windplant", u, v, h) + (70 * h / 1.3,) for u, v, h in WINDPLANT]


SMOKE = {"factory": [_at("factory", -0.3, -0.26, 1.42), _at("factory", -0.1, -0.26, 1.6)],
         "coal": [_at("coal", 0.18, -0.18, 1.25), _at("coal", -0.28, -0.08, 1.72)]}


def canvas_for(fu, fv, seed):
    """Khung vẽ đủ chỗ cho công trình fu×fv ô, gồm cả bóng đổ về bên phải."""
    ext = fu + fv
    height = 700 + (ext - 2) * 64
    return Canvas(ext * 128 + 360, height, ext * 64 + 100, height - ext * 32 - 60, seed, fu, fv)


def paint_building(kind, level):
    fu, fv = FOOTPRINTS.get(kind, (1, 1))
    c = canvas_for(fu, fv, hash_seed(kind, level))
    fn = "_" + kind
    if fn in WITH_LEVEL:
        BUILDERS[fn](c, level)
    else:
        BUILDERS[fn](c, 0)
    return c

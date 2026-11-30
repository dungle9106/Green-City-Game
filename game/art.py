"""Họa sĩ vector: vẽ nhà, xe, cây… bằng code ở độ phân giải cao rồi thu nhỏ để khử răng cưa.

Mỗi hình được vẽ trên "master" (ô đất rộng 256 px, siêu mẫu SS lần), sau đó Book thu về
đúng kích thước đang hiển thị. Tọa độ dùng hệ ô đất: u, v trong khoảng [-0.5, 0.5], z là chiều cao.
Mặt L nhìn về bên trái màn hình (sáng), mặt R nhìn về bên phải (khuất nắng).
"""
import math
import random
import sys

import pygame


HW, HH, ZS = 128, 64, 156    # nửa rộng, nửa cao ô master; số px cho 1 đơn vị chiều cao
SS = 1 if sys.platform == "emscripten" else 2
SUN = (0.55, -0.25)           # hướng đổ bóng trên mặt đất (theo u, v) cho mỗi đơn vị chiều cao
E_X, E_Y = 1.414 * HW, 1.414 * HH  # bán kính ellipse của hình tròn bán kính 1 ô


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def clamp01(t):
    return 0.0 if t < 0 else 1.0 if t > 1 else t


def _hull(pts):
    pts = sorted(set(pts))

    def half(seq):
        out = []
        for p in seq:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(pts) + half(pts[::-1])


class Face:
    """Một mặt tường thẳng đứng. s chạy 0→1 từ trái sang phải màn hình, z là độ cao thật."""

    def __init__(self, c, side, a0, a1, plane):
        self.c, self.side, self.a0, self.a1, self.plane = c, side, a0, a1, plane
        self.len = abs(a1 - a0)

    def cnt(self, n):
        """Số ô cửa/cột theo chiều dài thật của mặt này khi công trình chiếm nhiều ô."""
        return max(1, round(n * (self.c.fu if self.side == "L" else self.c.fv)))

    def pt(self, s, z):
        if self.side == "L":
            return (self.a0 + (self.a1 - self.a0) * s, self.plane, z)
        return (self.plane, self.a1 + (self.a0 - self.a1) * s, z)

    def tint(self, col):
        if self.side == "L":
            return tuple(col[:3])
        return (int(col[0] * 0.68), int(col[1] * 0.72), int(col[2] * 0.82))

    def rect(self, s0, s1, z0, z1, col, raw=False):
        self.c.poly([self.pt(s0, z0), self.pt(s1, z0), self.pt(s1, z1), self.pt(s0, z1)], col if raw else self.tint(col))

    def grad(self, s0, s1, z0, z1, bot, top, n=8):
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            self.rect(s0, s1, z0 + (z1 - z0) * t0, z0 + (z1 - z0) * t1 + 0.002, mix(bot, top, (t0 + t1) / 2))

    def hline(self, s0, s1, z, col, w=1):
        self.c.line(self.pt(s0, z), self.pt(s1, z), self.tint(col), w)

    def vline(self, s, z0, z1, col, w=1):
        self.c.line(self.pt(s, z0), self.pt(s, z1), self.tint(col), w)

    def window(self, s0, s1, z0, z1, frame=(248, 246, 238), glass=((58, 104, 150), (176, 222, 244)), cross=True,
               sill=True, shutter=None, lit=False):
        ds, dz = (s1 - s0) * 0.08, (z1 - z0) * 0.07
        if shutter:
            w = (s1 - s0) * 0.42
            for a, b in ((s0 - w, s0), (s1, s1 + w)):
                self.rect(a, b, z0, z1, shutter)
                n = max(3, int((z1 - z0) / 0.018))
                for i in range(1, n):
                    z = z0 + (z1 - z0) * i / n
                    self.hline(a, b, z, shade(shutter, 0.72))
        self.rect(s0, s1, z0, z1, frame)
        gb, gt = glass
        if lit:
            gb, gt = (236, 190, 96), (255, 238, 170)
        self.grad(s0 + ds, s1 - ds, z0 + dz, z1 - dz, gb, gt, n=5)
        # vệt phản chiếu chéo
        a, b = s0 + (s1 - s0) * 0.22, s0 + (s1 - s0) * 0.5
        hi = mix(gt, (255, 255, 255), 0.55)
        self.c.poly([self.pt(a, z0 + dz), self.pt(a + (s1 - s0) * 0.14, z0 + dz),
                     self.pt(b + (s1 - s0) * 0.14, z1 - dz), self.pt(b, z1 - dz)], self.tint(hi))
        if cross:
            self.vline((s0 + s1) / 2, z0 + dz, z1 - dz, frame, 1)
            self.hline(s0 + ds, s1 - ds, z0 + (z1 - z0) * 0.62, frame, 1)
        self.hline(s0 + ds, s1 - ds, z1 - dz, shade(gb, 0.55), 1)
        if sill:
            self.rect(s0 - ds, s1 + ds, z0 - dz * 0.7, z0, shade(frame, 0.98))
            self.hline(s0 - ds, s1 + ds, z0 - dz * 0.7, (90, 80, 70), 1)

    def door(self, s0, s1, z0, z1, col=(126, 80, 48), frame=(244, 240, 228)):
        self.rect(s0 - 0.012, s1 + 0.012, z0, z1 + 0.012, frame)
        self.grad(s0, s1, z0, z1, shade(col, 0.82), col, n=4)
        for a in (0.2, 0.62):
            self.rect(s0 + (s1 - s0) * 0.18, s1 - (s1 - s0) * 0.18, z0 + (z1 - z0) * a,
                      z0 + (z1 - z0) * (a + 0.28), shade(col, 1.18))
        self.rect(s1 - (s1 - s0) * 0.2, s1 - (s1 - s0) * 0.1, z0 + (z1 - z0) * 0.45, z0 + (z1 - z0) * 0.52, (235, 200, 90))


class Canvas:
    def __init__(self, w, h, ax, ay, seed=1, fu=1, fv=1):
        self.w, self.h, self.ax, self.ay = w, h, ax, ay
        self.fu, self.fv = fu, fv       # số ô công trình chiếm theo u và v; chiều cao z không đổi
        self.s = pygame.Surface((w * SS, h * SS), pygame.SRCALPHA)
        self.sh = pygame.Surface((w, h), pygame.SRCALPHA)
        self.rng = random.Random(seed)

    # --- chiếu tọa độ
    def xy(self, u, v, z=0):
        u, v = u * self.fu, v * self.fv
        return (self.ax + (u - v) * HW, self.ay + (u + v) * HH - z * ZS)

    def p(self, u, v, z=0):
        x, y = self.xy(u, v, z)
        return (x * SS, y * SS)

    # --- nét vẽ cơ bản
    def poly(self, pts, col):
        pygame.draw.polygon(self.s, col, [self.p(*q) for q in pts])

    def line(self, a, b, col, w=1):
        pygame.draw.line(self.s, col, self.p(*a), self.p(*b), max(1, int(w * SS)))

    def poly2(self, pts, col):
        pygame.draw.polygon(self.s, col, [(x * SS, y * SS) for x, y in pts])

    def line2(self, a, b, col, w=1):
        pygame.draw.line(self.s, col, (a[0] * SS, a[1] * SS), (b[0] * SS, b[1] * SS), max(1, int(w * SS)))

    def circ(self, x, y, r, col):
        pygame.draw.circle(self.s, col, (x * SS, y * SS), max(1, r * SS))

    def disc(self, u, v, z, r, col, n=28, sq=1.0):
        pts = []
        for i in range(n):
            a = i / n * math.tau
            pts.append((u + r * math.cos(a), v + r * sq * math.sin(a), z))
        self.poly(pts, col)

    # --- bóng đổ (vẽ vào lớp riêng, được làm mờ khi hoàn tất)
    def cast(self, u0, v0, u1, v1, h, z0=0.0):
        du, dv = SUN[0] / self.fu, SUN[1] / self.fv      # bóng dài theo chiều cao, không theo số ô
        pts = []
        for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)):
            pts.append(self.xy(u + z0 * du, v + z0 * dv))
            pts.append(self.xy(u + du * h, v + dv * h))
        pygame.draw.polygon(self.sh, (16, 28, 40, 255), _hull(pts))

    def cast_round(self, u, v, r, h):
        x0, y0 = self.xy(u, v)
        x1, y1 = self.xy(u + SUN[0] * h / self.fu, v + SUN[1] * h / self.fv)
        rx, ry = r * E_X, r * E_Y
        n = 8
        for i in range(n + 1):
            t = i / n
            cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            k = 1 - 0.25 * t
            pygame.draw.ellipse(self.sh, (16, 28, 40, 255), (cx - rx * k, cy - ry * k, 2 * rx * k, 2 * ry * k))

    # --- khối
    def faces(self, u0, v0, u1, v1):
        return Face(self, "L", u0, u1, v1), Face(self, "R", v0, v1, u1)

    def box(self, u0, v0, u1, v1, z0, z1, col, top=None, cast=True, ao=0.82, rim=True):
        if cast:
            self.cast(u0, v0, u1, v1, z1, z0)
        L, R = self.faces(u0, v0, u1, v1)
        for f in (R, L):
            f.grad(0, 1, z0, z1, shade(col, ao), shade(col, 1.02))
        tc = top or shade(col, 1.1)
        self.poly([(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)], tc)
        if rim:
            hi = mix(tc, (255, 255, 255), 0.45)
            self.line((u0, v1, z1), (u1, v1, z1), hi)
            self.line((u1, v1, z1), (u1, v0, z1), shade(hi, 0.9))
            self.line((u1, v1, z0), (u1, v1, z1), shade(col, 1.14))
        return L, R

    def tiled(self, a, b, c, d, col, rows, cols, light=1.0):
        """Mái ngói: a,b là mép dưới (trái→phải), d,c là mép trên."""
        def at(s, t):
            return tuple(a[i] + (b[i] - a[i]) * s + (d[i] - a[i]) * t + (a[i] - b[i] + c[i] - d[i]) * s * t for i in range(3))
        r = self.rng
        for j in range(rows):
            t0, t1 = j / rows, (j + 1) / rows
            off = 0.5 / cols if j % 2 else 0.0
            for i in range(-1, cols):
                s0, s1 = max(0.0, i / cols + off), min(1.0, (i + 1) / cols + off)
                if s1 <= s0:
                    continue
                k = light * (0.93 + 0.14 * r.random()) * (0.92 + 0.14 * t0)
                self.poly([at(s0, t0), at(s1, t0), at(s1, t1), at(s0, t1)], shade(col, k))
                self.line(at(s0, t0), at(s0, t1), shade(col, light * 0.72))
            self.line(at(0, t0), at(1, t0), shade(col, light * 0.62), 1)

    def gable(self, u0, v0, u1, v1, z, rh, col, wall, axis="u", ov=0.03, rows=8, cols=12):
        if axis == "u":
            m = (v0 + v1) / 2
            a, b = (u0 - ov, v0 - ov, z), (u1 + ov, v0 - ov, z)
            ridge0, ridge1 = (u0 - ov, m, z + rh), (u1 + ov, m, z + rh)
            self.tiled(b, a, ridge0, ridge1, col, rows, cols, 0.82)
            Rf = Face(self, "R", v0, v1, u1)
            self.poly([Rf.pt(0, z), Rf.pt(1, z), (u1, m, z + rh)], Rf.tint(wall))
            self.tiled((u0 - ov, v1 + ov, z), (u1 + ov, v1 + ov, z), ridge1, ridge0, col, rows, cols, 1.04)
            self.poly([(u1 + ov, v1 + ov, z), (u1 + ov, v1 + ov, z - 0.012), (u1 + ov, m, z + rh - 0.012), (u1 + ov, m, z + rh)], (246, 240, 226))
            self.poly([(u1 + ov, v0 - ov, z), (u1 + ov, v0 - ov, z - 0.012), (u1 + ov, m, z + rh - 0.012), (u1 + ov, m, z + rh)], (214, 206, 190))
            self.line(ridge0, ridge1, shade(col, 1.3), 2)
        else:
            m = (u0 + u1) / 2
            ridge0, ridge1 = (m, v0 - ov, z + rh), (m, v1 + ov, z + rh)
            self.tiled((u0 - ov, v1 + ov, z), (u0 - ov, v0 - ov, z), ridge0, ridge1, col, rows, cols, 0.92)
            Lf = Face(self, "L", u0, u1, v1)
            self.poly([Lf.pt(0, z), Lf.pt(1, z), (m, v1, z + rh)], Lf.tint(wall))
            self.tiled((u1 + ov, v1 + ov, z), (u1 + ov, v0 - ov, z), ridge0, ridge1, col, rows, cols, 0.76)
            self.poly([(u0 - ov, v1 + ov, z), (u0 - ov, v1 + ov, z - 0.012), (m, v1 + ov, z + rh - 0.012), (m, v1 + ov, z + rh)], (250, 245, 232))
            self.poly([(u1 + ov, v1 + ov, z), (u1 + ov, v1 + ov, z - 0.012), (m, v1 + ov, z + rh - 0.012), (m, v1 + ov, z + rh)], (222, 214, 198))
            self.line(ridge0, ridge1, shade(col, 1.3), 2)

    def hip(self, u0, v0, u1, v1, z, rh, col, ov=0.035, rows=8, cols=14):
        a, b, c, d = (u0 - ov, v0 - ov, z), (u1 + ov, v0 - ov, z), (u1 + ov, v1 + ov, z), (u0 - ov, v1 + ov, z)
        m = (v0 + v1) / 2
        ins = (v1 - v0) / 2
        r0, r1 = (u0 + ins, m, z + rh), (max(u0 + ins, u1 - ins), m, z + rh)
        self.tiled(b, a, r0, r1, col, rows, cols, 0.84)
        self.tiled(a, d, r0, r0, col, rows, cols // 2, 0.9)
        self.tiled(c, b, r1, r1, col, rows, cols // 2, 0.74)
        self.tiled(d, c, r1, r0, col, rows, cols, 1.05)
        self.poly([d, c, (c[0], c[1], z - 0.016), (d[0], d[1], z - 0.016)], (240, 234, 220))
        self.poly([c, b, (b[0], b[1], z - 0.016), (c[0], c[1], z - 0.016)], (196, 190, 180))
        hi = shade(col, 1.32)
        self.line(c, r1, hi, 1)
        self.line(d, r0, hi, 1)
        self.line(r0, r1, hi, 2)

    def lathe(self, u, v, z0, z1, rf, col, colf=None, cap=None, n=18, rows=10, cast=True):
        """Khối tròn xoay (bồn, ống khói, tháp giải nhiệt). rf(t) là bán kính theo t∈[0,1]."""
        if cast:
            self.cast_round(u, v, rf(0), z1)
        bx, by = self.xy(u, v, 0)
        def P(a, t):
            r = rf(t)
            z = z0 + (z1 - z0) * t
            return (bx + a * r * E_X, by - z * ZS + math.sqrt(max(0, 1 - a * a)) * r * E_Y)
        for i in range(n):
            a0, a1 = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
            am = (a0 + a1) / 2
            light = 1.16 - 0.5 * abs(am + 0.42) - 0.16 * max(0, am)
            for j in range(rows):
                t0, t1 = j / rows, (j + 1) / rows
                c = colf((t0 + t1) / 2) if colf else col
                self.poly2([P(a0, t0), P(a1, t0), P(a1, t1), P(a0, t1)], shade(c, light))
        if cap is not None:
            r = rf(1)
            y = by - z1 * ZS
            pts = [(bx + r * E_X * math.cos(a / 24 * math.tau), y + r * E_Y * math.sin(a / 24 * math.tau)) for a in range(24)]
            self.poly2(pts, cap)

    # --- cây lá
    def foliage(self, x, y, rx, ry, col, n=26, specks=70):
        r = self.rng
        lobes = []
        for _ in range(n):
            a, d = r.uniform(0, math.tau), math.sqrt(r.random())
            lobes.append((math.cos(a) * d, math.sin(a) * d))
        lobes.sort(key=lambda q: -q[0] - q[1])
        lobes.reverse()
        dark = shade(col, 0.52)
        base = min(rx, ry) * 0.34
        for dx, dy in lobes:
            self.circ(x + dx * rx, y + dy * ry + 2, base * 1.12, dark)
        bright = mix(col, (236, 240, 130), 0.42)
        for dx, dy in lobes:
            t = clamp01(0.5 - dx * 0.42 - dy * 0.55)
            lc = mix(shade(col, 0.7), bright, t * t * 0.9 + 0.08)
            self.circ(x + dx * rx - 1, y + dy * ry - 1, base * (0.74 + 0.2 * r.random()), lc)
        for _ in range(specks):
            a, d = r.uniform(0, math.tau), math.sqrt(r.random())
            dx, dy = math.cos(a) * d, math.sin(a) * d
            t = clamp01(0.5 - dx * 0.5 - dy * 0.6)
            sc = mix(shade(col, 0.55), mix(bright, (250, 250, 170), 0.3), t)
            self.circ(x + dx * rx * 1.04, y + dy * ry * 1.04, r.uniform(0.9, 2.2), sc)

    def bush(self, u, v, r, col=(74, 142, 66), z=0.0, cast=True):
        x, y = self.xy(u, v, z)
        if cast:
            self.cast_round(u, v, r * 0.9, r * 1.6)
        self.foliage(x, y - r * HW * 0.5, r * HW * 1.05, r * HW * 0.72, col, n=10, specks=int(30 + r * 200))

    def flowers(self, u, v, r, cols, n=24, z=0.0):
        rg = self.rng
        self.bush(u, v, r * 0.8, (66, 140, 66), z, cast=False)
        for _ in range(n):
            a, d = rg.uniform(0, math.tau), math.sqrt(rg.random()) * r
            x, y = self.xy(u + d * math.cos(a), v + d * math.sin(a), z + r * 0.55 + rg.uniform(0, r * 0.5))
            self.circ(x, y, rg.uniform(1.6, 2.8), rg.choice(cols))

    def tree(self, x, y, h, col, seed=0, shape="round"):
        r = random.Random(seed)
        keep, self.rng = self.rng, r
        if shape == "pine":
            self._pine(x, y, h, col, r)
        elif shape == "palm":
            self._palm(x, y, h, col, r)
        elif shape == "dry":
            self._dry(x, y, h, col, r)
        else:
            self._round(x, y, h, col, r)
        self.rng = keep

    def _ground_shadow(self, x, y, rx, ry, reach):
        for i in range(7):
            t = i / 6
            cx, cy = x + reach * t, y + reach * 0.22 * t
            k = 1 - 0.3 * t
            pygame.draw.ellipse(self.sh, (16, 28, 40, 255), (cx - rx * k, cy - ry * k, 2 * rx * k, 2 * ry * k))

    def _round(self, x, y, h, col, r):
        self._ground_shadow(x, y, h * 0.30, h * 0.14, h * 0.5)
        tw = h * 0.05
        lean = r.uniform(-0.05, 0.05) * h
        bark = (104, 76, 54)
        self.poly2([(x - tw, y), (x + tw, y), (x + tw * 0.55 + lean, y - h * 0.6), (x - tw * 0.55 + lean, y - h * 0.6)], shade(bark, 0.92))
        self.poly2([(x - tw, y), (x, y), (x + lean, y - h * 0.6), (x - tw * 0.55 + lean, y - h * 0.6)], shade(bark, 1.2))
        self.line2((x + lean, y - h * 0.42), (x + lean - h * 0.2, y - h * 0.66), bark, max(1, h * 0.022))
        self.line2((x + lean, y - h * 0.38), (x + lean + h * 0.2, y - h * 0.62), shade(bark, 0.82), max(1, h * 0.022))
        cx, cy = x + lean, y - h * 0.66
        crowns = [(-0.24, 0.06, 0.26), (0.25, 0.08, 0.25), (0.0, -0.2, 0.32), (0.0, 0.1, 0.3)]
        r.shuffle(crowns)
        crowns.sort(key=lambda q: q[1])
        for dx, dy, cr in crowns:
            self.foliage(cx + dx * h, cy + dy * h, cr * h * r.uniform(1.0, 1.15), cr * h * 0.88, col,
                         n=int(14 + h * 0.08), specks=int(26 + h * 0.5))

    def _pine(self, x, y, h, col, r):
        self._ground_shadow(x, y, h * 0.2, h * 0.09, h * 0.5)
        self.poly2([(x - h * 0.03, y), (x + h * 0.03, y), (x + h * 0.02, y - h * 0.18), (x - h * 0.02, y - h * 0.18)], (88, 62, 44))
        tiers = 6
        for i in range(tiers):
            t = i / tiers
            w = h * (0.31 - 0.24 * t) * r.uniform(0.94, 1.06)
            yb = y - h * (0.12 + 0.74 * t)
            yt = yb - h * (0.28 - 0.1 * t)
            teeth = 7
            left, right = [], []
            for k in range(teeth + 1):
                a = k / teeth
                px = x - w + 2 * w * a
                drop = (1 - abs(2 * a - 1)) * h * 0.05 + (h * 0.022 if k % 2 else 0)
                (left if a <= 0.5 else right).append((px, yb + drop))
            mid = left[-1]
            k = 0.86 + 0.14 * t
            self.poly2(left + [(x, yt)], mix(shade(col, 1.12 * k), (200, 220, 110), 0.14))
            self.poly2([mid] + right + [(x, yt)], shade(col, 0.62 * k))
            for _ in range(int(5 + h * 0.06)):
                a = r.random()
                d = r.uniform(-1, 0.1)
                self.circ(x + d * w * a, yt + (yb - yt) * a, 1.1, mix(col, (216, 232, 130), 0.45))

    def _palm(self, x, y, h, col, r):
        self._ground_shadow(x, y, h * 0.09, h * 0.04, h * 0.5)
        self._ground_shadow(x + h * 0.32, y + h * 0.07, h * 0.3, h * 0.11, h * 0.08)
        bend = r.uniform(-0.28, 0.28) * h
        def trunk(t):
            return (x + bend * t * t, y - h * 0.86 * t)
        n = 14
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            a, b = trunk(t0), trunk(t1)
            w0, w1 = h * (0.05 - 0.024 * t0), h * (0.05 - 0.024 * t1)
            self.poly2([(a[0] - w0, a[1]), (a[0] + w0, a[1]), (b[0] + w1, b[1] - 1), (b[0] - w1, b[1] - 1)], (128, 100, 72) if i % 2 else (146, 116, 84))
            self.poly2([(a[0], a[1]), (a[0] + w0, a[1]), (b[0] + w1, b[1] - 1), (b[0], b[1] - 1)], (98, 76, 56))
        tx, ty = trunk(1)
        fronds = 11
        order = sorted(range(fronds), key=lambda i: -math.sin(i / fronds * math.tau))
        for i in order:
            a = i / fronds * math.tau + r.uniform(-0.15, 0.15)
            L = h * r.uniform(0.42, 0.56)
            dx, up = math.cos(a), math.sin(a)
            pts = []
            for k in range(11):
                t = k / 10
                pts.append((tx + dx * L * t, ty - up * L * 0.34 * t - h * 0.2 * math.sin(t * 2.0) + h * 0.5 * t * t * 0.62))
            depth = 0.76 + 0.3 * (0.5 - 0.5 * up) - 0.14 * dx
            fc = shade(col, depth)
            lit = mix(fc, (226, 238, 110), 0.34)
            for k in range(1, 11):
                t = k / 10
                px, py = pts[k]
                qx, qy = pts[k - 1]
                nx, ny = -(py - qy), px - qx
                d = math.hypot(nx, ny) or 1
                nx, ny = nx / d, ny / d
                w = h * 0.14 * math.sin(min(1, t * 1.1) * math.pi) ** 0.7 + 1
                self.poly2([(qx, qy), (px, py), (px + nx * w - dx * w * 0.5, py + ny * w + w * 0.5)], fc)
                self.poly2([(qx, qy), (px, py), (px - nx * w - dx * w * 0.5, py - ny * w + w * 0.5)], lit)
            for k in range(10):
                self.line2(pts[k], pts[k + 1], shade(col, 0.5), 1)
        for dx in (-3, 3, 0):
            self.circ(tx + dx, ty + 4 + abs(dx) * 0.3, 3.6, (118, 84, 42))

    def _dry(self, x, y, h, col, r):
        self._ground_shadow(x, y, h * 0.22, h * 0.1, h * 0.35)
        bark = (118, 92, 62)
        for dx in (-0.2, -0.08, 0.06, 0.2):
            self.line2((x, y), (x + dx * h, y - h * 0.5), bark, max(1, h * 0.022))
        self.foliage(x, y - h * 0.52, h * 0.34, h * 0.22, col, n=16, specks=40)

    def lawn(self, e=0.47, col=(112, 172, 74), z=0.006):
        self.box(-e, -e, e, e, 0, z, shade(col, 0.8), top=col, cast=False, rim=False)
        r = self.rng
        for _ in range(420 * self.fu * self.fv):
            u, v = r.uniform(-e, e), r.uniform(-e, e)
            x, y = self.xy(u, v, z)
            self.line2((x, y), (x + r.uniform(-1.4, 1.4), y - r.uniform(1.2, 3.0)), shade(col, r.uniform(0.74, 1.24)), 1)

    def pavers(self, u0, v0, u1, v1, z, nu, nv, col):
        r = self.rng
        for i in range(nu):
            for j in range(nv):
                a0, a1 = u0 + (u1 - u0) * i / nu, u0 + (u1 - u0) * (i + 1) / nu
                b0, b1 = v0 + (v1 - v0) * j / nv, v0 + (v1 - v0) * (j + 1) / nv
                c = shade(col, r.uniform(0.92, 1.08))
                self.poly([(a0, b0, z), (a1, b0, z), (a1, b1, z), (a0, b1, z)], c)
                self.line((a0, b1, z), (a1, b1, z), shade(col, 0.72))
                self.line((a1, b0, z), (a1, b1, z), shade(col, 0.72))

    def bench(self, u, v, z=0.01, axis="u"):
        wood, iron = (150, 104, 62), (58, 62, 66)
        du, dv = (0.05, 0.016) if axis == "u" else (0.016, 0.05)
        for a, b in ((u - du * 0.8, v - dv * 0.8), (u + du * 0.8, v + dv * 0.8)):
            self.box(a - 0.006, b - 0.006, a + 0.006, b + 0.006, z, z + 0.035, iron, cast=False, rim=False)
        self.box(u - du, v - dv, u + du, v + dv, z + 0.035, z + 0.045, wood)

    def lamp(self, u, v, z=0.0, h=0.42):
        x, y = self.xy(u, v, z)
        self.cast(u - 0.006, v - 0.006, u + 0.006, v + 0.006, h)
        dark = (66, 74, 80)
        self.poly2([(x - 1.6, y), (x + 1.6, y), (x + 1, y - h * ZS), (x - 1, y - h * ZS)], dark)
        self.line2((x - 0.7, y), (x - 0.5, y - h * ZS), (146, 156, 162), 1)
        top = y - h * ZS
        self.line2((x, top), (x + 10, top - 4), dark, 1.5)
        self.poly2([(x + 6, top - 5), (x + 15, top - 8), (x + 16, top - 4), (x + 8, top - 1)], (214, 222, 226))
        self.circ(x + 11, top - 2.5, 2.4, (255, 244, 184))

    def finish(self, shadow=0.42):
        body = pygame.transform.smoothscale(self.s.premul_alpha(), (self.w, self.h))
        w, h = max(1, self.w // 5), max(1, self.h // 5)
        sh = pygame.transform.smoothscale(self.sh, (w, h))
        sh = pygame.transform.smoothscale(sh, (self.w, self.h))
        sh.fill((255, 255, 255, int(255 * shadow)), special_flags=pygame.BLEND_RGBA_MULT)
        return body, sh.premul_alpha()


def hash_seed(*parts):
    h = 17
    for ch in "|".join(str(p) for p in parts):
        h = (h * 31 + ord(ch)) & 0xFFFF
    return h


# ===================================================================================== xe cộ
def paint_vehicle(kind, color, axis, sgn):
    c = Canvas(230, 190, 115, 120, seed=hash_seed(kind, color))
    Vehicle(c, axis, sgn, color).draw(kind)
    return c


class Vehicle:
    """Xe dựng từ các mặt cắt: mỗi profile là (f dọc thân, z đỉnh, nửa rộng), đầu xe ở f dương."""

    def __init__(self, c, axis, sgn, col):
        self.c, self.axis, self.sgn, self.col = c, axis, sgn, col

    def tx(self, f, w, z):
        return (f * self.sgn, w, z) if self.axis == "x" else (w, f * self.sgn, z)

    def quad(self, pts, col):
        self.c.poly([self.tx(*q) for q in pts], col)

    def side_tint(self, col):
        return tuple(col) if self.axis == "x" else (int(col[0] * 0.72), int(col[1] * 0.76), int(col[2] * 0.84))

    def end_tint(self, col):
        return (int(col[0] * 0.72), int(col[1] * 0.76), int(col[2] * 0.84)) if self.axis == "x" else tuple(col)

    def shadow(self, L, W):
        a = self.tx(-L, -W, 0)
        b = self.tx(L, W, 0)
        self.c.cast(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]), 0.1)

    def extrude(self, prof, zb, col, glass=()):
        """Đùn mặt cắt: vẽ các dải trên (xa→gần), hông xe nhìn thấy (w=+hw), rồi mặt đuôi/đầu gần người xem."""
        n = len(prof)
        idx = list(range(n - 1))
        if self.sgn < 0:
            idx.reverse()
        for i in idx:
            (f0, z0, w0), (f1, z1, w1) = prof[i], prof[i + 1]
            flat = abs(z1 - z0) < 0.006
            dz = z1 - z0
            light = 1.2 if flat else (1.02 if (dz > 0) == (self.sgn > 0) else 1.14)
            col_i = (70, 112, 142) if i in glass else col
            q = [(f0, -w0, z0), (f1, -w1, z1), (f1, w1, z1), (f0, w0, z0)]
            self.quad(q, shade(col_i, light if i not in glass else 1.0))
            if i in glass:
                hi = mix(col_i, (214, 240, 250), 0.7)
                self.quad([(f0 + (f1 - f0) * 0.15, -w0 * 0.55, z0 + dz * 0.15), (f0 + (f1 - f0) * 0.4, -w0 * 0.55, z0 + dz * 0.4),
                           (f0 + (f1 - f0) * 0.75, w0 * 0.75, z0 + dz * 0.75), (f0 + (f1 - f0) * 0.5, w0 * 0.75, z0 + dz * 0.5)], hi)
        # hông xe (mặt w=+)
        for i in range(n - 1):
            (f0, z0, w0), (f1, z1, w1) = prof[i], prof[i + 1]
            self.quad([(f0, w0, zb), (f1, w1, zb), (f1, w1, z1), (f0, w0, z0)], self.side_tint(col))
            self.quad([(f0, w0, zb), (f1, w1, zb), (f1, w1, zb + (z1 - zb) * 0.34), (f0, w0, zb + (z0 - zb) * 0.34)], self.side_tint(shade(col, 0.84)))
        # mặt gần người xem
        endp = prof[-1] if self.sgn > 0 else prof[0]
        fe, ze, we = endp
        self.quad([(fe, -we, zb), (fe, we, zb), (fe, we, ze), (fe, -we, ze)], self.end_tint(shade(col, 0.92)))
        return fe, ze, we

    def wheel(self, f, w, r=0.042, z0=0.0):
        pts, hub = [], []
        for i in range(16):
            a = i / 16 * math.tau
            pts.append((f + r * math.cos(a), w, z0 + r * 1.05 + r * 0.72 * math.sin(a) * 1.3))
            hub.append((f + r * 0.5 * math.cos(a), w + 0.001, z0 + r * 1.05 + r * 0.36 * math.sin(a) * 1.3))
        self.quad(pts, (26, 28, 32))
        self.quad(hub, (186, 192, 198))

    def side_quad(self, f0, f1, z0, z1, w, col, dz_top=0.0):
        self.quad([(f0, w, z0), (f1, w, z0), (f1, w + 0.0, z1 - dz_top), (f0, w, z1)], self.side_tint(col))

    def lights(self, fe, zb, ze, we, col_front=(255, 244, 190), col_rear=(232, 48, 44)):
        col = col_front if self.sgn > 0 else col_rear
        z0, z1 = zb + (ze - zb) * 0.46, zb + (ze - zb) * 0.82
        for a, b in ((-we * 0.92, -we * 0.5), (we * 0.5, we * 0.92)):
            self.quad([(fe, a, z0), (fe, b, z0), (fe, b, z1), (fe, a, z1)], self.end_tint(col) if False else col)
        self.quad([(fe, -we * 0.26, zb + (ze - zb) * 0.14), (fe, we * 0.26, zb + (ze - zb) * 0.14),
                   (fe, we * 0.26, zb + (ze - zb) * 0.38), (fe, -we * 0.26, zb + (ze - zb) * 0.38)], (244, 240, 226))

    def draw(self, kind):
        getattr(self, "_" + kind)()

    def _car(self, L, W, roof, belt, nose, tail, cab):
        col, zb = self.col, 0.03
        self.shadow(L, W)
        wheels = (-L * 0.62, L * 0.62)
        tub = [(-L, belt * 0.78, W * 0.88), (-L * 0.92, belt, W), (L * 0.84, belt * 0.96, W), (L, belt * 0.7, W * 0.86)]
        cf0, cf1, cf2, cf3 = cab
        cabin = [(cf0, belt, W * 0.92), (cf1, roof, W * 0.76), (cf2, roof, W * 0.76), (cf3, belt, W * 0.92)]
        order = [("cabin", cabin), ("tub", tub)] if False else None
        fe, ze, we = self.extrude(tub, zb, col)
        self.extrude(cabin, belt, col, glass=(0, 2))
        # kính hông
        w = W * 0.84
        pad = 0.012
        self.quad([(cf0 + 0.02, w, belt + 0.004), (cf3 - 0.02, w, belt + 0.004), (cf2 + 0.004, w, roof - pad), (cf1 - 0.004, w, roof - pad)], self.side_tint((68, 108, 136)))
        mid = (cf1 + cf2) / 2
        self.quad([(mid - 0.005, w, belt), (mid + 0.005, w, belt), (mid + 0.005, w, roof - pad), (mid - 0.005, w, roof - pad)], self.side_tint(col))
        hi = mix((68, 108, 136), (214, 240, 250), 0.5)
        self.quad([(cf0 + 0.05, w, belt + 0.01), (cf0 + 0.09, w, belt + 0.01), (cf1 + 0.05, w, roof - pad * 1.5), (cf1 + 0.02, w, roof - pad * 1.5)], self.side_tint(hi))
        for f in wheels:
            self.wheel(f, W)
        self.lights(fe, zb, ze, we)
        self.quad([(mid - 0.05, W + 0.001, belt * 0.8), (mid - 0.03, W + 0.001, belt * 0.8), (mid - 0.03, W + 0.001, belt * 0.87), (mid - 0.05, W + 0.001, belt * 0.87)], (232, 232, 228))

    def _sedan(self):
        self._car(0.215, 0.09, 0.158, 0.1, 0, 0, (-0.145, -0.085, 0.025, 0.095))

    def _hatch(self):
        self._car(0.18, 0.09, 0.17, 0.105, 0, 0, (-0.17, -0.14, 0.03, 0.095))

    def _suv(self):
        self._car(0.22, 0.1, 0.205, 0.128, 0, 0, (-0.205, -0.17, 0.05, 0.11))

    def _van(self):
        col, zb = self.col, 0.03
        L, W = 0.26, 0.1
        self.shadow(L, W)
        body = [(-L, 0.24, W), (L * 0.42, 0.24, W), (L * 0.76, 0.13, W), (L, 0.11, W * 0.92)]
        fe, ze, we = self.extrude(body, zb, col, glass=(1,))
        self.side_quad(L * 0.4, L * 0.72, 0.135, 0.215, W, (68, 108, 136))
        self.side_quad(-L * 0.9, L * 0.28, 0.09, 0.17, W, shade(col, 1.14))
        self.wheel(-L * 0.62, W)
        self.wheel(L * 0.62, W)
        self.lights(fe, zb, ze, we)

    def _bus(self):
        col, zb = self.col, 0.03
        L, W = 0.41, 0.11
        self.shadow(L, W)
        body = [(-L, 0.29, W), (L, 0.29, W)]
        white = (244, 248, 244)
        fe, ze, we = self.extrude(body, zb, white)
        self.side_quad(-L, L, zb, 0.13, W, col)
        self.side_quad(-L * 0.96, L * 0.96, 0.15, 0.255, W, (60, 98, 124))
        n = 7
        for i in range(n + 1):
            f = -L * 0.96 + 2 * L * 0.96 * i / n
            self.side_quad(f - 0.005, f + 0.005, 0.15, 0.255, W, white)
        hi = mix((60, 98, 124), (214, 240, 250), 0.46)
        for i in (1, 4):
            f = -L * 0.96 + 2 * L * 0.96 * i / n
            self.quad([(f + 0.015, W, 0.155), (f + 0.04, W, 0.155), (f + 0.075, W, 0.25), (f + 0.05, W, 0.25)], self.side_tint(hi))
        self.quad([(fe, -we * 0.88, 0.15), (fe, we * 0.88, 0.15), (fe, we * 0.88, 0.265), (fe, -we * 0.88, 0.265)], self.end_tint((68, 108, 136)))
        self.quad([(fe, -we, zb), (fe, we, zb), (fe, we, 0.13), (fe, -we, 0.13)], self.end_tint(col))
        self.lights(fe, zb, 0.17, we)
        self.wheel(-L * 0.64, W, 0.052)
        self.wheel(L * 0.62, W, 0.052)
        # pin / điều hòa trên nóc
        self.quad([(-L * 0.6, -W * 0.6, 0.31), (L * 0.2, -W * 0.6, 0.31), (L * 0.2, W * 0.6, 0.31), (-L * 0.6, W * 0.6, 0.31)], (214, 222, 220))
        self.quad([(-L * 0.6, W * 0.6, 0.29), (L * 0.2, W * 0.6, 0.29), (L * 0.2, W * 0.6, 0.31), (-L * 0.6, W * 0.6, 0.31)], self.side_tint((172, 180, 180)))

    def _truck(self):
        col, zb = self.col, 0.04
        L, W = 0.31, 0.11
        self.shadow(L, W)
        cargo = [(-L, 0.31, W), (L * 0.34, 0.31, W)]
        cab = [(L * 0.38, 0.22, W * 0.96), (L * 0.74, 0.22, W * 0.96), (L, 0.15, W * 0.9)]
        boxc = (84, 156, 92)
        if self.sgn > 0:
            self.extrude(cargo, zb + 0.04, boxc)
            fe, ze, we = self.extrude(cab, zb, col, glass=(1,))
        else:
            fe0 = self.extrude(cab, zb, col, glass=(1,))
            fe, ze, we = self.extrude(cargo, zb + 0.04, boxc)
        self.side_quad(L * 0.48, L * 0.72, 0.13, 0.205, W * 0.96, (68, 108, 136))
        self.side_quad(-L * 0.9, L * 0.26, 0.16, 0.23, W, (240, 246, 238))
        self.wheel(-L * 0.6, W, 0.05)
        self.wheel(L * 0.6, W, 0.05)
        self.lights(fe, zb, min(ze, 0.17), we)

    def _scooter(self):
        c, col = self.c, self.col
        L, W = 0.1, 0.022
        self.shadow(L, W * 1.3)
        self.wheel(-L * 0.8, W, 0.03)
        self.wheel(L * 0.8, W, 0.03)
        body = [(-L * 0.9, 0.1, W * 1.4), (-L * 0.1, 0.08, W * 1.4), (L * 0.55, 0.08, W * 1.1), (L * 0.75, 0.2, W), (L * 0.9, 0.2, W)]
        self.extrude(body, 0.03, col)
        # người lái
        x, y = c.xy(*self.tx(-L * 0.2, 0, 0.1))
        shirt = (68, 118, 196) if sum(col) % 2 else (226, 90, 80)
        c.poly2([(x - 6.4, y), (x + 6.4, y), (x + 5, y - 22), (x - 5, y - 22)], shirt)
        c.poly2([(x, y), (x + 6.4, y), (x + 5, y - 22), (x, y - 22)], shade(shirt, 0.76))
        c.circ(x, y - 28, 7, (232, 190, 150))
        helmet = (244, 244, 240) if sum(col) % 3 else (240, 200, 70)
        pygame.draw.circle(c.s, helmet, (x * SS, (y - 30) * SS), 8 * SS, draw_top_left=True, draw_top_right=True)
        pygame.draw.circle(c.s, shade(helmet, 0.76), (x * SS, (y - 30) * SS), 8 * SS, draw_top_right=True)


# ===================================================================================== công trường
CRANE_U, CRANE_V = -0.42, -0.42
CRANE_ORANGE = (236, 134, 44)


def paint_site_back(h, fu=1, fv=1):
    """Nền đất đang thi công, đống vật liệu và thân cần cẩu cao h."""
    c = canvas_for(fu, fv, 77)
    dirt = (156, 122, 86)
    c.box(-0.48, -0.48, 0.48, 0.48, 0, 0.01, shade(dirt, 0.76), top=dirt, cast=False, rim=False)
    r = c.rng
    for _ in range(520 * fu * fv):
        u, v = r.uniform(-0.47, 0.47), r.uniform(-0.47, 0.47)
        x, y = c.xy(u, v, 0.01)
        c.circ(x, y, r.uniform(0.7, 2.3), shade(dirt, r.uniform(0.72, 1.18)))
    # vệt bánh xe
    for off in (0.0, 0.05):
        for i in range(16):
            t = i / 16
            c.line((-0.46 + t * 0.92, 0.22 + off, 0.011), (-0.46 + (t + 0.035) * 0.92, 0.22 + off, 0.011), shade(dirt, 0.68), 2)
    # đống cát, cọc thép, gỗ
    for _ in range(70):
        u, v = r.uniform(-0.45, -0.2), r.uniform(0.14, 0.42)
        x, y = c.xy(u, v, 0.012 + r.random() * 0.05)
        c.circ(x, y, r.uniform(2, 3.8), shade((214, 184, 126), r.uniform(0.84, 1.1)))
    for i in range(4):
        v = 0.06 + i * 0.02
        c.box(0.16, v - 0.28, 0.42, v - 0.265, 0.012 + (i % 2) * 0.012, 0.024 + (i % 2) * 0.012, (178, 132, 82), cast=False)
    # thân cần cẩu dạng giàn
    u, v = CRANE_U, CRANE_V
    c.box(u - 0.075, v - 0.075, u + 0.075, v + 0.075, 0.01, 0.06, (120, 124, 128))
    c.cast(u - 0.02, v - 0.02, u + 0.02, v + 0.02, h)
    w = 0.026
    steps = int(h / 0.1)
    for a, b in (((u - w, v + w), (u - w, v + w)), ((u + w, v + w), (u + w, v + w)), ((u + w, v - w), (u + w, v - w))):
        c.line((a[0], a[1], 0.06), (b[0], b[1], h), CRANE_ORANGE, 2)
    for i in range(steps):
        z0, z1 = 0.06 + (h - 0.06) * i / steps, 0.06 + (h - 0.06) * (i + 1) / steps
        c.line((u - w, v + w, z0), (u + w, v + w, z1), shade(CRANE_ORANGE, 0.86), 1.2)
        c.line((u + w, v + w, z0), (u + w, v - w, z1), shade(CRANE_ORANGE, 0.66), 1.2)
    c.box(u - 0.05, v - 0.05, u + 0.05, v + 0.05, h, h + 0.08, (244, 240, 226), cast=False)
    return c


def paint_site_front(fu=1, fv=1):
    """Rào chắn sọc và cọc tiêu ở hai cạnh gần người xem."""
    c = canvas_for(fu, fv, 78)
    e = 0.46
    def stripes(p0, p1):
        n = 10 * max(fu, fv)
        for i in range(n):
            a = tuple(p0[k] + (p1[k] - p0[k]) * i / n for k in range(2))
            b = tuple(p0[k] + (p1[k] - p0[k]) * (i + 1) / n for k in range(2))
            col = (226, 60, 50) if i % 2 == 0 else (248, 246, 238)
            c.poly([(a[0], a[1], 0.08), (b[0], b[1], 0.08), (b[0], b[1], 0.12), (a[0], a[1], 0.12)], col)
            c.line((a[0], a[1], 0.0), (a[0], a[1], 0.12), (108, 110, 112), 1.4)
    stripes((-e, e), (e, e))
    stripes((e, e), (e, -e))
    for u, v in ((-0.1, e + 0.02), (0.24, e + 0.02), (e + 0.02, 0.12)):
        c.lathe(u, v, 0, 0.09, lambda t: 0.024 * (1 - t * 0.85), (240, 120, 44), colf=lambda t: (248, 246, 238) if 0.45 < t < 0.7 else (240, 120, 44), rows=6, n=10)
    return c


# ===================================================================================== người đi bộ, cây rời
def paint_tree(shape, col, seed):
    c = Canvas(300, 320, 130, 280, seed=seed)
    h = {"round": 96 + seed * 13, "pine": 130 + seed * 15, "palm": 132 + seed * 14, "dry": 62 + seed * 8}[shape] * 0.78
    c.tree(130, 280, h, col, seed * 7 + 2, shape)
    return c


def paint_person(i, frame):
    r = random.Random(i * 13 + 1)
    c = Canvas(42, 66, 21, 56, seed=i)
    x, y = 21, 56
    shirt = r.choice([(226, 92, 82), (70, 122, 204), (250, 200, 76), (88, 172, 110), (244, 244, 240), (170, 110, 190)])
    pants = r.choice([(56, 70, 100), (84, 72, 62), (200, 196, 180)])
    skin = r.choice([(240, 200, 164), (222, 176, 136), (188, 140, 104)])
    hair = r.choice([(40, 32, 28), (70, 46, 30), (150, 110, 60)])
    pygame.draw.ellipse(c.sh, (16, 28, 40, 255), (x - 4, y - 3, 22, 7))
    sw = 3 if frame else -3
    c.line2((x - 2, y - 15), (x - 2 + sw, y), pants, 3)
    c.line2((x + 2, y - 15), (x + 2 - sw, y), shade(pants, 0.8), 3)
    c.poly2([(x - 6, y - 15), (x + 6, y - 15), (x + 5, y - 33), (x - 5, y - 33)], shirt)
    c.poly2([(x, y - 15), (x + 6, y - 15), (x + 5, y - 33), (x, y - 33)], shade(shirt, 0.74))
    c.line2((x - 6, y - 32), (x - 7 - sw * 0.6, y - 18), skin, 2.4)
    c.circ(x, y - 39, 5.6, skin)
    pygame.draw.circle(c.s, hair, (x * SS, (y - 41) * SS), 5.8 * SS, draw_top_left=True, draw_top_right=True)
    return c


def paint_lamp():
    c = Canvas(70, 150, 30, 136)
    c.lamp(0, 0, 0, 0.72)
    return c


def paint_sign():
    """Biển "Bán đất" cắm trên lô đất hoang: hai cọc gỗ, bảng trắng viền đỏ, đồng xu vàng."""
    c = Canvas(150, 150, 70, 120)
    wood = (132, 92, 56)
    for u in (-0.14, 0.14):
        c.box(u - 0.012, -0.012, u + 0.012, 0.012, 0, 0.34, wood)
    L, _ = c.box(-0.2, -0.01, 0.2, 0.01, 0.17, 0.4, (250, 248, 240), cast=True)
    L.rect(0, 1, 0.35, 0.4, (214, 58, 50))
    L.rect(0, 1, 0.17, 0.19, (214, 58, 50))
    x, y = c.xy(0.0, 0.01, 0.27)
    c.circ(x, y, 9, (196, 130, 18))
    c.circ(x, y, 7.4, (250, 196, 44))
    c.line2((x, y - 5), (x, y + 5), (150, 96, 10), 1.6)
    c.line2((x - 3, y - 2), (x + 3, y + 2), (150, 96, 10), 1.6)
    c.bush(-0.26, 0.12, 0.05, (96, 150, 70))
    return c


def bubble_surface(kind, r):
    """Bong bóng thu thưởng dạng cầu kính, đã nhân sẵn alpha; r là bán kính px thật."""
    q = 3
    size = int(r * 2.5) * q
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    cx, cy, R = size / 2, size / 2, r * q
    for i in range(int(R), 0, -1):
        t = i / R
        a = int(36 + 110 * t ** 3)
        pygame.draw.circle(s, (255, 255, 255, a), (cx, cy), i)
    if kind == "money":
        coin, edge, gl = (250, 196, 44), (196, 130, 18), (255, 240, 166)
    else:
        coin, edge, gl = (104, 196, 82), (46, 128, 54), (206, 244, 168)
    rc = R * 0.68
    pygame.draw.circle(s, edge + (255,), (cx, cy + q), rc + q)
    pygame.draw.circle(s, coin + (255,), (cx, cy), rc)
    pygame.draw.circle(s, gl + (255,), (cx - rc * 0.1, cy - rc * 0.12), rc * 0.84, int(q * 1.4))
    if kind == "money":
        f = pygame.font.Font(None, int(rc * 1.9))
        t = f.render("$", True, (255, 252, 232))
        d = f.render("$", True, edge)
        s.blit(d, d.get_rect(center=(cx + q, cy + q * 1.6)))
        s.blit(t, t.get_rect(center=(cx, cy)))
    else:
        L = rc * 0.74
        ang = -0.72
        pts = []
        for i in range(25):
            t = i / 24
            pts.append((-L + 2 * L * t, -math.sin(t * math.pi) * L * 0.62))
        for i in range(25):
            t = i / 24
            pts.append((L - 2 * L * t, math.sin(t * math.pi) * L * 0.5))
        ca, sa = math.cos(ang), math.sin(ang)
        rot = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]
        pygame.draw.polygon(s, (240, 255, 226, 255), rot)
        pygame.draw.line(s, (72, 150, 66, 255), rot[0], rot[24], int(q * 1.1))
    pygame.draw.ellipse(s, (255, 255, 255, 190), (cx - R * 0.56, cy - R * 0.76, R * 0.62, R * 0.3))
    out = pygame.transform.smoothscale(s.premul_alpha(), (size // q, size // q))
    return out


def soft_puff(r, col):
    """Cụm khói mềm (đã nhân alpha) bán kính r."""
    size = max(4, int(r * 2))
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size / 2
    for i in range(int(c), 0, -1):
        t = i / c
        pygame.draw.circle(s, col + (int(150 * (1 - t) ** 1.2),), (c, c), i)
    return s.premul_alpha()


# Các công trình được vẽ ở art_buildings.py; nạp lại ở đây để code cũ vẫn gọi art.paint_building, art.HUBS…
from .art_buildings import (BUILDERS, HUBS, SMOKE, WINDPLANT, WITH_LEVEL, canvas_for,  # noqa: E402,F401
                            paint_building)

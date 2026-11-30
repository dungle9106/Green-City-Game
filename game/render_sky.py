"""Renderer – phần sky (mixin của Renderer, xem render.py). Chỉ nạp qua game/render.py."""
import math
import random
import pygame
from . import art, display
from .art import mix
from .render import DAY_KEYS, DAY_TURNS, GLOW_LEVELS, GROUND_MARGIN, HH, HW, PREMUL, RAIN_CHANCE, RAIN_SEASON, SEASONS, SEASON_TURNS


class RenderSkyMixin:
    """Bầu trời và thời tiết: mùa, mưa, cánh hoa/lá rơi, ngày–đêm và đèn, mây, chim, khói bụi."""

    def _update_season(self, dt):
        if self.day_t is None or not self.seasons:
            s = "ha"
        else:
            s = SEASONS[(int(self.day_t * DAY_TURNS) // SEASON_TURNS + self.season0) % 4][0]
        if s != self.season:
            if self.day_t is not None and self.seasons:
                self.season_changed = dict(SEASONS)[s]
            self.season = s
            self.ground_t = None            # vẽ lại nền với màu cỏ và cây xa theo mùa
            self.petals = []
        # mưa nhẹ ngẫu nhiên, hay gặp hơn ở vùng ven biển và mùa hạ
        if self.rain_t > 0:
            self.rain_t -= dt
        elif self.seasons and self.day_t is not None:
            p = 0.004 * RAIN_CHANCE.get(self.city.land_id, 1.0) * RAIN_SEASON[self.season]
            if random.random() < p * dt:
                self.rain_t = random.uniform(25, 45)

    def raining(self):
        """Cường độ mưa hiện tại: 1 khi có bão, 0,45 khi mưa nhẹ, 0 khi tạnh."""
        if self.city.events.is_active("storm"):
            return 1.0
        return 0.45 if self.rain_t > 0 else 0.0

    # ------------------------------------------------------------ thời tiết & yêu cầu của dân
    def _draw_weather(self, surf, R):
        ev = self.city.events
        W, H = surf.get_size()
        dt = self._dt
        if ev.is_active("drought"):
            surf.fill((255, 238, 204), special_flags=pygame.BLEND_RGB_MULT)
        elif self.season == "dong":
            surf.fill((236, 240, 248), special_flags=pygame.BLEND_RGB_MULT)    # mùa đông: trời se lạnh
        self._draw_petals(surf, R, W, H, dt)
        rain = self.raining()
        if not rain:
            self.rain, self.ripples = [], []
            return
        k = int(255 - 59 * rain)
        surf.fill((k, k + 8 if k < 247 else 255, min(255, k + 22)), special_flags=pygame.BLEND_RGB_MULT)
        want = int(220 * R * rain)
        while len(self.rain) < want:
            self.rain.append([random.uniform(0, W), random.uniform(-H, H), random.uniform(0.7, 1.3)])
        del self.rain[want:]
        col = (210, 220, 236)
        for d in self.rain:
            d[0] -= 260 * R * dt * d[2] * rain
            d[1] += 900 * R * dt * d[2]
            if d[1] > H or d[0] < 0:
                d[0], d[1] = random.uniform(0, W + 200 * R), random.uniform(-80 * R, 0)
            L = 16 * R * d[2]
            pygame.draw.aaline(surf, col, (d[0], d[1]), (d[0] - L * 0.28 * rain, d[1] + L))
        # gợn nước trên mặt đất
        if random.random() < dt * 40 * rain:
            self.ripples.append([random.uniform(0, W), random.uniform(H * 0.15, H), 0.0])
        keep = []
        for rp in self.ripples:
            rp[2] += dt
            if rp[2] < 0.6:
                rr = (4 + 26 * rp[2]) * R * self.zoom
                c = int(200 + 40 * (1 - rp[2] / 0.6))
                pygame.draw.ellipse(surf, (c, c, min(255, c + 12)), (rp[0] - rr, rp[1] - rr * 0.45, 2 * rr, rr * 0.9), 1)
                keep.append(rp)
        self.ripples = keep

    def _draw_petals(self, surf, R, W, H, dt):
        """Cánh hoa (xuân) và lá vàng (thu) bay chéo qua màn hình."""
        if self.season not in ("xuan", "thu") or not self.seasons or self.day_t is None:
            self.petals = []
            return
        cols = ((246, 186, 210), (255, 222, 234), (236, 150, 186)) if self.season == "xuan" else \
            ((232, 170, 60), (214, 118, 44), (240, 200, 80))
        while len(self.petals) < 26:
            self.petals.append([random.uniform(-0.1, 1.0) * W, random.uniform(-0.2, 1.0) * H, random.uniform(0.6, 1.3),
                                random.uniform(0, 6.28), random.choice(cols)])
        for p in self.petals:
            p[3] += dt * 2.2
            p[0] += (34 + 20 * math.sin(p[3])) * R * dt * p[2]
            p[1] += 46 * R * dt * p[2]
            if p[1] > H + 10 or p[0] > W + 10:
                p[0], p[1] = random.uniform(-0.2, 0.8) * W, -10 * R
            w = (5 + 2.5 * math.sin(p[3] * 1.7)) * R * p[2]
            pygame.draw.ellipse(surf, p[4], (p[0] - w, p[1] - 2.2 * R, 2 * w, 4.4 * R))

    # ------------------------------------------------------------ ngày / đêm, mây, chim
    def light(self):
        """(màu nhân toàn cảnh, mức tối 0→1) theo giờ trong ngày."""
        if self.day_t is None or not self.daynight:
            return (255, 255, 255), 0.0
        f = self.day_t % 1.0
        for (f0, c0, n0), (f1, c1, n1) in zip(DAY_KEYS, DAY_KEYS[1:]):
            if f0 <= f <= f1:
                t = (f - f0) / max(1e-6, f1 - f0)
                return mix(c0, c1, t), n0 + (n1 - n0) * t
        return (255, 255, 255), 0.0

    def _glow(self, r, col, level):
        key = ("glow", int(r), col, level)
        s = self.book.views.get(key)
        if s is None:
            r = max(2, int(r))
            s = pygame.Surface((2 * r, 2 * r))
            s.fill((0, 0, 0))
            for i in range(r, 0, -1):
                t = (1 - i / r) ** 1.6 * level / GLOW_LEVELS
                pygame.draw.circle(s, tuple(int(v * t) for v in col), (r, r), i)
            self.book.views[key] = s
        return s

    def _draw_light(self, surf, objs):
        tint, night = self.light()
        if night <= 0.01:
            return
        surf.fill(tint, special_flags=pygame.BLEND_RGB_MULT)
        level = max(1, round(night * GLOW_LEVELS))
        k = self.k
        W, H = surf.get_size()
        add = pygame.BLEND_RGB_ADD
        lamp_head = self._glow(40 * k, (220, 176, 110), level)
        lamp_pool = self._glow(84 * k, (110, 82, 44), level)
        car = self._glow(24 * k, (220, 210, 170), level)
        for _d, typ, o, wx, wy in objs:
            if not (-200 < wx < W + 200 and -300 < wy < H + 200):
                continue
            if typ == 0 and o[0] == "lamp":
                surf.blit(lamp_pool, lamp_pool.get_rect(center=(wx + 10 * k, wy + 4 * k)), special_flags=add)
                surf.blit(lamp_head, lamp_head.get_rect(center=(wx + 11 * k, wy - 112 * k)), special_flags=add)
            elif typ == 0 and o[0] == "v":
                surf.blit(car, car.get_rect(center=(wx, wy - 8 * k)), special_flags=add)
            elif typ == 1 and not o.abandoned and (o.x, o.y) not in self.sites \
                    and self.city.B[o.kind]["cat"] in ("res", "com", "srv", "ind", "pub"):
                # ánh đèn hắt ra từ cửa sổ: một quầng ấm ở giữa thân nhà
                top = min(self.book.top(o.kind, o.level), 420) * k
                win = self._glow((o.w + o.h) * 26 * k + top * 0.12, (150, 100, 44), level)
                surf.blit(win, win.get_rect(center=(wx, wy - top * 0.42)), special_flags=add)

    def _cloud(self, i, k):
        key = ("cloud", i, round(k, 3))
        s = self.book.views.get(key)
        if s is None:
            r = random.Random(i * 31 + 7)
            w, h = int(1500 * k), int(760 * k)
            s = pygame.Surface((w, h))
            s.fill((255, 255, 255))
            blobs = [(r.uniform(0.28, 0.72) * w, r.uniform(0.38, 0.62) * h, r.uniform(0.13, 0.22) * w) for _ in range(7)]
            for step in range(24, 0, -1):     # vẽ từ ngoài vào trong: mép mềm dần
                t = step / 24
                c = int(255 - (1 - t) ** 0.7 * 68)
                for bx, by, br in blobs:
                    pygame.draw.ellipse(s, (c, c, min(255, c + 6)), (bx - br * t, by - br * t * 0.5, 2 * br * t, br * t))
            self.book.views[key] = s
        return s

    def _draw_clouds(self, surf):
        """Bóng mây trôi chậm trên mặt đất (nhân màu, không che mất chi tiết)."""
        if not self.daynight or self.light()[1] > 0.6:
            return
        W, H = surf.get_size()
        k = self.k
        n = self.city.size
        span = (n + 2 * GROUND_MARGIN) * HW * 2 * self.m
        for i in range(3):
            spr = self._cloud(i, k)
            sx = ((self.time * 9 * self.m + i * span / 3) % (span + spr.get_width())) - spr.get_width()
            cx = self.ox - span / 2 + sx
            cy = self.oy + (n * 0.25 + i * n * 0.3) * HH * self.m * 2 - spr.get_height() / 2 + math.sin(self.time * 0.05 + i) * 40 * k
            if cx < W and cx + spr.get_width() > 0 and cy < H and cy + spr.get_height() > 0:
                surf.blit(spr, (cx, cy), special_flags=pygame.BLEND_RGB_MULT)

    def _draw_birds(self, surf, R):
        """Đàn chim bay ngang khi không khí trong lành và trời còn sáng."""
        W, H = surf.get_size()
        if self.flock is None:
            if self.city.aqi < 70 and self.light()[1] < 0.3 and random.random() < 0.004:
                y = random.uniform(0.15, 0.55) * H
                d = random.choice((-1, 1))
                # đội hình chữ V: con đầu đàn ở mũi, các con sau lùi dần sang hai bên
                birds = [((i + 1) // 2 * 20 * R, (1 if i % 2 else -1) * (i + 1) // 2 * 11 * R, random.random())
                         for i in range(random.randint(5, 7))]
                self.flock = {"x": -60 * R if d > 0 else W + 60 * R, "y": y, "d": d, "t": 0.0, "birds": birds}
            return
        f = self.flock
        f["x"] += f["d"] * 70 * R * self._dt
        f["t"] += self._dt
        if f["x"] < -200 * R or f["x"] > W + 200 * R:
            self.flock = None
            return
        for dx, dy, ph in f["birds"]:
            x, y = f["x"] - f["d"] * abs(dx), f["y"] + dy + math.sin(f["t"] * 1.3 + ph * 6) * 5 * R
            flap = math.sin(f["t"] * 10 + ph * 6.28) * 5 * R
            s = 7 * R
            col = (50, 56, 60)
            pygame.draw.aaline(surf, col, (x - s, y - flap), (x, y))
            pygame.draw.aaline(surf, col, (x, y), (x + s, y - flap))
            pygame.draw.aaline(surf, col, (x - s, y - flap + 1), (x, y + 1))
            pygame.draw.aaline(surf, col, (x, y + 1), (x + s, y - flap + 1))

    def _draw_smog(self, surf):
        """Khói bụi khi AQI cao: một lớp mờ nhẹ + các mảng sương nâu trôi chậm (thay cho phủ màu phẳng)."""
        aqi = self.city.aqi
        a = 0 if aqi < 70 else min(120, int((aqi - 70) * 0.5))
        if self.city.events.is_active("smog"):
            a = max(a, 110)
        if a <= 0:
            return
        W, H = surf.get_size()
        if self.smog is None or self.smog.get_size() != surf.get_size():
            self.smog = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        self.smog.fill((150, 125, 90, int(a * 0.45)))
        surf.blit(self.smog, (0, 0))
        R = display.current().scale
        level = max(1, min(6, a // 20))
        rad = int(260 * R)
        key = ("haze", rad, level)
        puff = self.book.views.get(key)
        if puff is None:
            base = art.soft_puff(rad, (168, 146, 112))
            puff = base.copy()
            puff.blit(base, (0, 0), special_flags=PREMUL)        # chồng hai lớp cho đặc hơn
            k = int(255 * level / 6)
            puff.fill((k, k, k, k), special_flags=pygame.BLEND_RGBA_MULT)
            puff = self.book.views[key] = pygame.transform.smoothscale(puff, (rad * 4, rad * 2))
        pw, ph = puff.get_size()
        for i in range(7):
            x = ((self.time * (12 + i * 3) * R + i * W / 3.5) % (W + pw)) - pw
            y = (i * 0.17 % 1.0) * H - ph / 3 + math.sin(self.time * 0.2 + i) * 30 * R
            surf.blit(puff, (x, y), special_flags=PREMUL)

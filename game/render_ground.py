"""Renderer – phần ground (mixin của Renderer, xem render.py). Chỉ nạp qua game/render.py."""
import math
import random
import pygame
from . import art
from .art import shade, mix
from .city import road_lines
from .render import DEAD_END, GROUND_MARGIN, LINE, PREMUL, ROAD, SEA_OFF, SIDEWALK, aapoly, fill_tex, make_texture, season_ground, stamp


def draw_boat(g, x, y, k, col, flip=False, sail=False):
    """Thuyền nhỏ nhìn chéo: thân màu, mép trắng, cabin; tùy chọn có buồm."""
    sgn = -1 if flip else 1
    L, W = 22 * k, 8 * k
    hull = [(x - L, y - W * 0.2 * sgn), (x + L * 0.7, y - W * 0.9 * sgn + W * 0.2), (x + L, y),
            (x + L * 0.7, y + W * 0.8), (x - L * 0.9, y + W * 0.6)]
    pygame.draw.ellipse(g, (30, 70, 110), (x - L * 1.1, y - W * 0.3, L * 2.2, W * 1.6))      # bóng trên nước
    pygame.draw.polygon(g, shade(col, 0.75), [(px, py + 3 * k) for px, py in hull])
    pygame.draw.polygon(g, col, hull)
    pygame.draw.lines(g, (250, 250, 246), True, hull, max(1, int(2 * k)))
    pygame.draw.rect(g, (246, 244, 236), (x - L * 0.35, y - W * 1.1, L * 0.6, W * 0.9), border_radius=max(1, int(2 * k)))
    pygame.draw.rect(g, (120, 170, 210), (x - L * 0.3, y - W * 1.0, L * 0.5, W * 0.35))
    if sail:
        pygame.draw.line(g, (110, 90, 70), (x, y - W), (x, y - W - 30 * k), max(1, int(2 * k)))
        pygame.draw.polygon(g, (250, 250, 246), [(x + 2 * k, y - W - 28 * k), (x + 2 * k, y - W - 3 * k), (x + 18 * k, y - W - 4 * k)])
        pygame.draw.polygon(g, (236, 236, 228), [(x - 2 * k, y - W - 24 * k), (x - 2 * k, y - W - 4 * k), (x - 12 * k, y - W - 5 * k)])


class RenderGroundMixin:
    """Dựng nền bản đồ một lần: bố cục bờ biển/vành đất hoang, cỏ, đường, vỉa hè, vạch kẻ."""

    # ------------------------------------------------------------ bố cục tĩnh
    def _layout(self):
        n, M = self.city.size, GROUND_MARGIN
        rl = road_lines(n)
        self.rl = set(rl)
        look = self.look
        # vùng ven nước chỉ có một cây cầu trên mỗi trục, các đường khác kết thúc ở vòng xoay trên đất liền
        self.through = {rl[len(rl) // 2]} if look["water"] else set(rl)
        self.road_ext = set()
        self.dead_ends = []
        for i in rl:
            reach = M + 4 if i in self.through else DEAD_END
            for t in range(-reach, n + reach):
                self.road_ext |= {(i, t), (t, i)}
            if i not in self.through:
                self.dead_ends += [(i, -reach), (i, n + reach - 1), (-reach, i), (n + reach - 1, i)]
        r = random.Random(5)
        self.decor, self.baked, self.wild = {}, [], {}
        for x in range(-M - 3, n + M + 3):
            for y in range(-M - 3, n + M + 3):
                if (x, y) in self.road_ext:
                    continue
                inside = 0 <= x < n and 0 <= y < n
                off = max(-x, -y, x - n + 1, y - n + 1)
                if look["water"] and off >= SEA_OFF:
                    continue
                cnt = r.choice(look["inner"] if inside else look["outer"])
                wild_cnt = r.choice(look["outer"]) + 1 if inside else 0    # đất hoang chưa mua: cây rậm hơn
                items, wild = [], []
                for i in range(cnt + wild_cnt):
                    u, v = r.uniform(-0.36, 0.36), r.uniform(-0.36, 0.36)
                    roll = r.random()
                    if roll < look["palm"]:
                        shape, col = "palm", look["tree"]
                    elif roll < look["palm"] + look["dry"]:
                        shape, col = "dry", look["tree"]
                    elif roll < look["palm"] + look["dry"] + look["pine"]:
                        shape, col = "pine", look["pine_col"]
                    else:
                        shape, col = "round", mix(look["tree"], (96, 164, 66), round(r.random() * 3) * 0.28)
                    (items if i < cnt else wild).append((u, v, ("t", shape, col, r.randrange(5))))
                if inside:
                    self.decor[(x, y)] = items
                    if wild:
                        self.wild[(x, y)] = wild
                    continue
                if not items:
                    continue
                front = (x >= n or y >= n) and off <= 3
                if front:
                    self.decor[(x, y)] = items
                else:
                    self.baked.append((x, y, items))
        self.baked.sort(key=lambda q: q[0] + q[1])
        self.lamps = []
        for i in rl:
            for t in range(0, n, 3):
                self.lamps.append((i + 0.59, t + 0.2))
                self.lamps.append((t + 0.2, i - 0.59))
        self.sparkles = []
        if look["water"]:
            for _ in range(70):
                side = r.random()
                d = r.uniform(SEA_OFF + 1.0, M + 1)
                a = r.uniform(-M, n + M)
                x, y = (a, -d) if side < 0.25 else (a, n - 1 + d) if side < 0.5 else (-d, a) if side < 0.75 else (n - 1 + d, a)
                self.sparkles.append((x, y, r.uniform(0, 6.28)))

    def _coast(self, n, off, seed):
        """Đường bờ uốn lượn quanh bản đồ, trả về danh sách tọa độ ô."""
        r = random.Random(seed)
        a, b = -off, n - 1 + off
        ph = [r.uniform(0, 6.28) for _ in range(3)]
        pts = []
        step = 0.5
        L = b - a
        corners = [(a, a, 1, 0, 0, -1), (b, a, 0, 1, 1, 0), (b, b, -1, 0, 0, 1), (a, b, 0, -1, -1, 0)]
        s = 0.0
        for cx, cy, dx, dy, nx, ny in corners:
            t = 0.0
            while t < L:
                w = 0.32 * math.sin(s * 0.71 + ph[0]) + 0.2 * math.sin(s * 1.63 + ph[1]) + 0.1 * math.sin(s * 3.7 + ph[2])
                pts.append((cx + dx * t + nx * w, cy + dy * t + ny * w))
                t += step
                s += step
        for _ in range(2):   # bo tròn góc
            out = []
            for i, p in enumerate(pts):
                q = pts[(i + 1) % len(pts)]
                out.append((p[0] * 0.75 + q[0] * 0.25, p[1] * 0.75 + q[1] * 0.25))
                out.append((p[0] * 0.25 + q[0] * 0.75, p[1] * 0.25 + q[1] * 0.75))
            pts = out
        return pts

    # ------------------------------------------------------------ mặt đất
    def _paint_ground(self, T):
        city = self.city
        look = dict(self.look)                  # màu cỏ theo mùa
        for k in ("grass", "grass2"):
            look[k] = season_ground(look[k], self.season)
        self.backdrop = look["water"] or look["grass2"]
        n, M = city.size, GROUND_MARGIN
        ht, hh = T / 2, T / 4
        k = T / 256
        span = n + 2 * M
        w, h = int(span * T), int(span * T / 2 + T / 2)
        ox = span * ht          # vị trí trên ảnh nền của tâm ô (0,0)
        oy = M * T / 2 + hh
        self.g_ox, self.g_oy, self.g_T = ox, oy, T
        def P(x, y):
            return (ox + (x - y) * ht, oy + (x + y) * hh)
        def D(x, y):
            return [P(x - 0.5, y - 0.5), P(x + 0.5, y - 0.5), P(x + 0.5, y + 0.5), P(x - 0.5, y + 0.5)]
        def lerp(a, b, t):
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

        g = pygame.Surface((w, h)).convert()
        size = max(128, int(T * 3))
        grass = make_texture(size, look["grass"], art.hash_seed(city.land_id), "grass")
        if look["water"]:
            fill_tex(g, make_texture(size, look["water"], 3, "water"))
            shallow = mix(look["water"], (150, 226, 216), 0.4)
            stamp(g, make_texture(size, shallow, 4, "water"), [P(*q) for q in self._coast(n, SEA_OFF - 0.55, 11)])
            sand = self._coast(n, SEA_OFF - 1.35, 12)
            foam = [P(*q) for q in sand]
            for w_foam, c_foam in ((7, mix(shallow, (255, 255, 255), 0.4)), (3, (236, 248, 246))):
                pygame.draw.lines(g, c_foam, True, [(x, y + 3 * k) for x, y in foam], max(1, int(w_foam * k)))
            stamp(g, make_texture(size, look["shore"], 5, "sand"), foam)
            stamp(g, grass, [P(*q) for q in self._coast(n, SEA_OFF - 2.3, 13)])
            self._paint_coast(g, P, k, sand, look)
        else:
            fill_tex(g, grass)

        # các khu đất 2×2 giữa các con đường: bệ đất có viền đá, bãi cỏ cắt tỉa (đất đã mua) hoặc cỏ hoang (chưa mua)
        roads = self.road_ext
        rough_l = random.Random(17)
        wild = shade(look["grass"], 0.8)
        lawn = mix(look["grass"], (172, 222, 110), 0.28)
        stripe = mix(lawn, (214, 244, 160), 0.35)
        curb_top, curb_side = (232, 228, 212), (176, 170, 152)
        owned = city.owned
        lift = 5 * k
        blocks = sorted({(x - x % 3, y - y % 3) for x in range(n) for y in range(n) if (x, y) not in roads},
                        key=lambda q: q[0] + q[1])
        for bx, by in blocks:
            tiles = [(bx + i, by + j) for i in range(2) for j in range(2) if bx + i < n and by + j < n]
            x1, y1 = max(t[0] for t in tiles), max(t[1] for t in tiles)
            corners = [P(bx - 0.5, by - 0.5), P(x1 + 0.5, by - 0.5), P(x1 + 0.5, y1 + 0.5), P(bx - 0.5, y1 + 0.5)]
            mid = P((bx + x1) / 2, (by + y1) / 2)
            if not all(t in owned for t in tiles):      # đất hoang chưa mua: cỏ sẫm, lấm tấm bụi
                for x, y in tiles:
                    if (x, y) in owned:
                        continue
                    d = D(x, y)
                    aapoly(g, wild, d)
                    for _ in range(10):
                        s_, t_ = rough_l.random(), rough_l.random()
                        q = lerp(lerp(d[0], d[1], s_), lerp(d[3], d[2], s_), t_)
                        pygame.draw.circle(g, shade(wild, rough_l.uniform(0.78, 1.18)), q, max(1, 3 * k))
                if not any(t in owned for t in tiles):
                    continue
            outer = [lerp(q, mid, 0.02) for q in corners]
            top = [(q[0], q[1] - lift) for q in outer]
            # thành bệ (hai mặt nhìn thấy) rồi mặt trên
            for i0, i1 in ((1, 2), (2, 3)):
                aapoly(g, curb_side, [outer[i0], outer[i1], top[i1], top[i0]])
            aapoly(g, curb_top, top)
            inner = [lerp(q, (mid[0], mid[1] - lift), 0.07) for q in top]
            aapoly(g, lawn, inner)
            # vệt cắt cỏ song song một cạnh
            for i in range(1, 8):
                if i % 2:
                    s0, s1 = i / 8, (i + 1) / 8
                    band = [lerp(inner[0], inner[1], s0), lerp(inner[0], inner[1], s1),
                            lerp(inner[3], inner[2], s1), lerp(inner[3], inner[2], s0)]
                    pygame.draw.polygon(g, stripe, band)
            pygame.draw.aalines(g, shade(curb_top, 0.86), True, inner)
            # vài khóm hoa nhỏ ở góc bệ
            for ci in (0, 2):
                fx, fy = lerp(inner[ci], (mid[0], mid[1] - lift), 0.12)
                for j in range(5):
                    col = ((250, 214, 80), (240, 120, 150), (255, 250, 240))[(bx + by + j) % 3]
                    pygame.draw.circle(g, col, (fx + (j - 2) * 3 * k, fy + ((j % 2) - 0.5) * 3 * k), max(1, 2.2 * k))
            # phần đất hoang còn lại trong khu (lô mua dở) vẽ đè lên
            for x, y in tiles:
                if (x, y) not in owned:
                    aapoly(g, wild, [(q[0], q[1] - lift) for q in D(x, y)])
        # hàng rào gỗ giữa đất đã có và đất hoang
        post, rail = (120, 86, 54), (170, 128, 82)
        ph = 14 * k
        for x in range(n):
            for y in range(n):
                if (x, y) not in owned or (x, y) in roads:
                    continue
                d = D(x, y)
                for (nx, ny), (a, b) in (((x, y - 1), (d[0], d[1])), ((x + 1, y), (d[1], d[2])),
                                         ((x, y + 1), (d[2], d[3])), ((x - 1, y), (d[3], d[0]))):
                    if (nx, ny) in owned or (nx, ny) in roads or not (0 <= nx < n and 0 <= ny < n):
                        continue
                    for lift_r in (ph * 0.45, ph * 0.85):
                        pygame.draw.line(g, rail, (a[0], a[1] - lift_r), (b[0], b[1] - lift_r), max(1, int(3 * k)))
                    for i in range(4):
                        q = lerp(a, b, i / 3)
                        pygame.draw.line(g, post, q, (q[0], q[1] - ph), max(1, int(4 * k)))

        # đường: mỗi ô đường có vỉa hè lát gạch hai bên, lòng đường nhựa chỉ chiếm phần giữa (±0,3 ô)
        rough = random.Random(9)
        is_sea = lambda x, y: look["water"] and max(-x, -y, x - n + 1, y - n + 1) >= SEA_OFF
        HALF = 0.3
        verge = mix(look["grass"], (150, 206, 96), 0.2)

        def band(x, y, axis, h0=-HALF, h1=HALF, l0=-0.5, l1=0.5):
            """Dải chữ nhật trong ô (x, y): dọc trục `axis` từ l0→l1, ngang từ h0→h1 (tọa độ ô)."""
            if axis == "x":
                pts = [(x + l0, y + h0), (x + l1, y + h0), (x + l1, y + h1), (x + l0, y + h1)]
            else:
                pts = [(x + h0, y + l0), (x + h1, y + l0), (x + h1, y + l1), (x + h0, y + l1)]
            return [P(*q) for q in pts]

        for x, y in roads:
            if not (-M - 2 <= x <= n + M + 1 and -M - 2 <= y <= n + M + 1):
                continue
            d = D(x, y)
            if is_sea(x, y):   # đoạn cầu qua nước: chân cầu và mặt cầu đường nhựa toàn bộ
                pier = [(q[0], q[1] + 16 * k) for q in d]
                pygame.draw.polygon(g, shade(look["water"], 0.62), pier)
                aapoly(g, ROAD, d)
                continue
            hx, hy = x in self.rl, y in self.rl
            aapoly(g, verge, d)                       # dải cỏ sát bệ đất
            for axis, on in (("x", hy), ("y", hx)):   # vỉa hè lát gạch hai bên lòng đường
                if on:
                    aapoly(g, SIDEWALK, band(x, y, axis, -0.43, 0.43))
                    for i in range(1, 6):
                        l0 = -0.5 + i / 6
                        for h in (-0.43, 0.3):
                            pygame.draw.aaline(g, shade(SIDEWALK, 0.84), *band(x, y, axis, h, h + 0.13, l0, l0)[1:3])
            if hy:
                aapoly(g, ROAD, band(x, y, "x"))
            if hx:
                aapoly(g, ROAD, band(x, y, "y"))
            if hx and hy:      # giao lộ: lấp đầy ô vuông giữa
                aapoly(g, ROAD, [P(x - HALF, y - HALF), P(x + HALF, y - HALF), P(x + HALF, y + HALF), P(x - HALF, y + HALF)])
            # mép bó vỉa
            for axis, on in (("x", hy), ("y", hx)):
                if on:
                    for h in (-HALF, HALF):
                        e = band(x, y, axis, h - 0.015, h + 0.015)
                        pygame.draw.polygon(g, (168, 166, 156), e)
        for x, y in self.dead_ends:   # vòng xoay cuối đường cụt
            cx, cy = P(x, y)
            rx, ry = ht * 1.05, hh * 1.05
            pygame.draw.ellipse(g, SIDEWALK, (cx - rx * 1.14, cy - ry * 1.14, 2.28 * rx, 2.28 * ry))
            pygame.draw.ellipse(g, ROAD, (cx - rx, cy - ry, 2 * rx, 2 * ry))
        for x, y in roads:
            if not (-M - 2 <= x <= n + M + 1 and -M - 2 <= y <= n + M + 1):
                continue
            d = D(x, y)
            hx, hy = x in self.rl, y in self.rl
            sea = is_sea(x, y)
            axes = ([("x", y)] if hy else []) + ([("y", x)] if hx else [])
            for _ in range(24):   # hạt nhựa đường
                ax = rough.choice(axes) if axes else ("x", y)
                l, h = rough.uniform(-0.5, 0.5), rough.uniform(-HALF, HALF)
                q = P(x + l, y + h) if ax[0] == "x" else P(x + h, y + l)
                g.set_at((int(q[0]), int(q[1])), shade(ROAD, rough.uniform(0.84, 1.2)))
            if hx and hy:
                # vạch qua đường chỉ ở một nửa số giao lộ cho đỡ rối, hai phía trước mặt người xem
                if not sea and (x // 3 + y // 3) % 2 == 0:
                    for axis in ("x", "y"):
                        for i in range(5):
                            h0 = -HALF + 0.04 + i * 0.115
                            stripe_pts = band(x, y, axis, h0, h0 + 0.06, 0.32, 0.46)
                            aapoly(g, LINE, stripe_pts)
            else:
                axis = "x" if hy else "y"
                for s0 in (-0.4, 0.1):          # vạch giữa đứt quãng
                    p0 = P(x + s0, y) if axis == "x" else P(x, y + s0)
                    p1 = P(x + s0 + 0.3, y) if axis == "x" else P(x, y + s0 + 0.3)
                    pygame.draw.line(g, LINE, p0, p1, max(1, int(3 * k)))
                    pygame.draw.aaline(g, LINE, p0, p1)
                if rough.random() < 0.2:   # nắp cống sát mép
                    l = rough.uniform(-0.3, 0.3)
                    cx, cy = P(x + l, y + 0.22) if axis == "x" else P(x + 0.22, y + l)
                    rx, ry = 7 * k, 3.5 * k
                    pygame.draw.ellipse(g, shade(ROAD, 0.68), (cx - rx, cy - ry, 2 * rx, 2 * ry))
                if sea:    # lan can cầu
                    rail = (232, 228, 214)
                    if hy:
                        pygame.draw.line(g, rail, d[0], d[1], max(1, int(4 * k)))
                        pygame.draw.line(g, rail, d[3], d[2], max(1, int(4 * k)))
                    else:
                        pygame.draw.line(g, rail, d[0], d[3], max(1, int(4 * k)))
                        pygame.draw.line(g, rail, d[1], d[2], max(1, int(4 * k)))

        # cây xa bản đồ được in thẳng vào nền cho nhẹ
        tk = k * 0.86
        for x, y, items in self.baked:
            cx, cy = P(x, y)
            if not (-T * 2 < cx < w + T * 2 and -T * 2 < cy < h + T * 2):
                continue
            for u, v, key in items:
                body, sh, ax, ay, sx, sy = self.book.view(self.skey(key), tk)
                px, py = cx + (u - v) * ht, cy + (u + v) * hh
                g.blit(sh, (px - sx, py - sy), special_flags=PREMUL)
                g.blit(body, (px - ax, py - ay), special_flags=PREMUL)
        return g

    def _paint_coast(self, g, P, k, sand, look):
        """Kè đá dọc mép nước, vài cầu tàu gỗ chìa ra biển có thuyền neo bên cạnh."""
        n = self.city.size
        r = random.Random(21)
        mid = ((n - 1) / 2, (n - 1) / 2)
        # kè đá: những viên đá tròn xám nằm ngay mép nước
        for i, q in enumerate(sand):
            if i % 2:
                continue
            x, y = P(q[0], q[1])
            for _ in range(2):
                rx, ry = r.uniform(5, 9) * k, r.uniform(3, 5) * k
                cx, cy = x + r.uniform(-6, 6) * k, y + r.uniform(1, 6) * k
                base = r.choice(((150, 146, 138), (168, 162, 150), (132, 130, 126)))
                pygame.draw.ellipse(g, shade(base, 0.7), (cx - rx, cy - ry + 2 * k, 2 * rx, 2 * ry))
                pygame.draw.ellipse(g, base, (cx - rx, cy - ry, 2 * rx, 2 * ry))
                pygame.draw.ellipse(g, mix(base, (255, 255, 255), 0.35), (cx - rx * 0.6, cy - ry * 0.8, rx, ry * 0.7))
        # cầu tàu: chọn vài điểm đều nhau quanh bờ, tránh chỗ có cầu đường bộ
        deck, dark, post = (190, 146, 98), (140, 102, 66), (96, 70, 46)
        step = max(1, len(sand) // 7)
        for j in range(3, len(sand), step):
            qx, qy = sand[j]
            if any(abs(qx - i) < 1.5 or abs(qy - i) < 1.5 for i in self.through):
                continue
            dx, dy = qx - mid[0], qy - mid[1]
            L = math.hypot(dx, dy) or 1
            dx, dy = dx / L, dy / L
            px, py = -dy * 0.14, dx * 0.14
            a, b = (qx - dx * 0.2, qy - dy * 0.2), (qx + dx * 1.5, qy + dy * 1.5)
            for t in (0.2, 0.5, 0.8, 1.0):     # cột chống dưới mặt cầu
                cx, cy = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                for sgn in (-1, 1):
                    x, y = P(cx + px * sgn * 0.9, cy + py * sgn * 0.9)
                    pygame.draw.line(g, post, (x, y), (x, y + 9 * k), max(1, int(3 * k)))
            poly = [P(a[0] - px, a[1] - py), P(b[0] - px, b[1] - py), P(b[0] + px, b[1] + py), P(a[0] + px, a[1] + py)]
            aapoly(g, shade(deck, 0.7), [(x, y + 3 * k) for x, y in poly])
            aapoly(g, deck, poly)
            for i in range(1, 12):                 # ván gỗ
                t = i / 12
                pygame.draw.aaline(g, dark, P(a[0] + (b[0] - a[0]) * t - px, a[1] + (b[1] - a[1]) * t - py),
                                   P(a[0] + (b[0] - a[0]) * t + px, a[1] + (b[1] - a[1]) * t + py))
            # thuyền neo bên cạnh cầu tàu
            side = 1 if (j // step) % 2 else -1
            bx, by = P(b[0] - dx * 0.5 + px * side * 2.6, b[1] - dy * 0.5 + py * side * 2.6)
            draw_boat(g, bx, by, k, r.choice(((240, 240, 236), (220, 80, 60), (70, 130, 200))), dx - dy > 0)

    def _ensure_ground(self, T):
        if self.owned_n != len(self.city.owned):     # vừa mua thêm đất: vẽ lại nền
            self.owned_n = len(self.city.owned)
            self.ground_t = None
        if self.ground_t != T:
            self.ground = None       # giải phóng trước khi vẽ cỡ mới
            self.ground = self._paint_ground(T)
            self.ground_t = T

"""Vẽ thế giới isometric: mặt đất, đường, nước, cây, công trình, xe cộ, người đi bộ và hiệu ứng.

Hình vẽ nằm ở game/art.py. Tại đây chỉ chọn hình đúng kích thước đang hiển thị và ghép thành khung cảnh.
Vị trí camera dùng hệ 1280×720, mọi thứ được đổi sang pixel thật theo zoom và tỉ lệ màn hình.
"""
import math
import random

import pygame

from . import art, audio, display
from .art import shade, mix
from .config import TILE_W, TILE_H, FOOTPRINTS
from .city import road_lines

HW, HH = TILE_W // 2, TILE_H // 2
ZOOMS = (0.6, 0.8, 1.0, 1.3, 1.6, 2.0)
PREMUL = pygame.BLEND_PREMULTIPLIED
GROUND_MARGIN = 6       # số ô mặt đất quanh bản đồ
SEA_OFF = 4             # từ khoảng cách này (tính bằng ô, kể từ mép bản đồ) trở ra là biển
DEAD_END = 2            # đường cụt kéo dài ra ngoài mép bản đồ bao nhiêu ô
MAX_PARTICLES = 90
ROAD = (92, 96, 104)
SIDEWALK = (206, 204, 192)
LINE = (238, 236, 222)

# Diện mạo từng vùng đất. inner/outer: số cây mỗi ô trong/ngoài bản đồ; pine: tỉ lệ cây lá kim.
LAND_LOOK = {
    "dong_bang": {"grass": (112, 176, 68), "grass2": (102, 166, 62), "edge": (88, 150, 52), "shadow": (60, 110, 45),
                  "tree": (74, 150, 60), "pine_col": (40, 120, 60), "inner": (0, 0, 0, 1), "outer": (0, 1, 1, 2, 2),
                  "pine": 0.3, "palm": 0.0, "dry": 0.0, "water": None},
    "ven_bien": {"grass": (138, 186, 84), "grass2": (128, 178, 78), "edge": (116, 160, 74), "shadow": (96, 136, 62),
                 "tree": (70, 156, 72), "pine_col": (50, 130, 90), "inner": (0, 0, 0, 1), "outer": (0, 1, 1, 2),
                 "pine": 0.0, "palm": 0.7, "dry": 0.0, "water": (38, 124, 186), "shore": (238, 220, 164)},
    "cao_nguyen": {"grass": (92, 154, 80), "grass2": (84, 144, 74), "edge": (68, 124, 62), "shadow": (52, 96, 48),
                   "tree": (60, 128, 70), "pine_col": (30, 100, 62), "inner": (0, 0, 1, 1), "outer": (1, 1, 2, 2),
                   "pine": 0.85, "palm": 0.0, "dry": 0.0, "water": None},
    "ngap_man": {"grass": (106, 150, 86), "grass2": (98, 140, 82), "edge": (82, 122, 74), "shadow": (70, 104, 66),
                 "tree": (46, 124, 76), "pine_col": (34, 104, 72), "inner": (0, 0, 1, 1), "outer": (0, 1, 2, 2),
                 "pine": 0.0, "palm": 0.15, "dry": 0.0, "water": (66, 128, 124), "shore": (136, 124, 90)},
    "kho_han": {"grass": (208, 180, 116), "grass2": (198, 170, 108), "edge": (176, 146, 92), "shadow": (168, 138, 88),
                "tree": (140, 150, 72), "pine_col": (112, 128, 66), "inner": (0, 0, 0, 0, 1), "outer": (0, 0, 1, 1),
                "pine": 0.05, "palm": 0.1, "dry": 0.75, "water": None},
    "thung_lung": {"grass": (150, 186, 74), "grass2": (140, 176, 68), "edge": (124, 156, 60), "shadow": (104, 134, 52),
                   "tree": (202, 160, 58), "pine_col": (70, 130, 60), "inner": (0, 0, 1, 1), "outer": (0, 1, 1, 1, 2),
                   "pine": 0.3, "palm": 0.0, "dry": 0.0, "water": None},
}
# Chu kỳ ngày/đêm: (thời điểm trong ngày 0→1, màu nhân toàn cảnh, mức tối dùng cho đèn)
DAY_KEYS = [(0.0, (255, 255, 255), 0.0), (0.56, (255, 255, 255), 0.0), (0.64, (255, 210, 172), 0.3),
            (0.71, (146, 154, 204), 1.0), (0.9, (146, 154, 204), 1.0), (0.96, (238, 210, 204), 0.3),
            (1.0, (255, 255, 255), 0.0)]
DAY_TURNS = 12          # số lượt cho một ngày
SEASON_TURNS = 24       # số lượt cho một mùa
SEASONS = [("xuan", "Mùa xuân"), ("ha", "Mùa hạ"), ("thu", "Mùa thu"), ("dong", "Mùa đông")]
# vùng hay mưa hơn (lần mưa mỗi giây, nhân thêm theo mùa)
RAIN_CHANCE = {"ven_bien": 1.6, "ngap_man": 1.8, "thung_lung": 1.2, "kho_han": 0.3}
RAIN_SEASON = {"xuan": 1.0, "ha": 1.6, "thu": 0.9, "dong": 0.4}


def season_color(col, season, shape="round", seed=0):
    """Màu tán cây / cỏ theo mùa (chỉ là hình ảnh)."""
    if season == "ha" or shape == "palm":
        return col
    if season == "xuan":
        if shape == "round" and seed % 3 == 0:
            return (236, 162, 192)                    # cây trổ hoa hồng
        return mix(col, (150, 214, 96), 0.25)
    if season == "thu":
        if shape == "pine":
            return mix(col, (90, 110, 60), 0.2)
        return mix(col, (250, 190, 52) if seed % 2 else (238, 132, 44), 0.55) if seed % 3 else col
    if shape == "pine":                               # đông
        return mix(col, (70, 100, 92), 0.15)
    return mix(col, (150, 160, 140), 0.3)


def season_ground(col, season):
    return {"xuan": lambda c: mix(c, (150, 210, 100), 0.12), "ha": lambda c: c,
            "thu": lambda c: mix(c, (196, 176, 92), 0.15), "dong": lambda c: mix(c, (172, 180, 160), 0.2)}[season](col)
GLOW_LEVELS = 6         # số bậc độ sáng của đèn (để dùng lại ảnh đã vẽ)
CAR_COLORS = [(214, 58, 50), (54, 112, 204), (240, 240, 236), (246, 196, 56), (66, 70, 80), (70, 164, 96), (232, 128, 56), (150, 158, 168)]
FLEET = ["sedan", "sedan", "hatch", "hatch", "suv", "scooter", "scooter", "scooter", "van", "bus", "truck"]


def diamond(cx, cy, fw, fh):
    return [(cx, cy - fh), (cx + fw, cy), (cx, cy + fh), (cx - fw, cy)]


def aapoly(s, col, pts):
    """Đa giác đặc có cạnh mượt (dùng trên nền đục)."""
    pygame.draw.polygon(s, col, pts)
    pygame.draw.aalines(s, col, True, pts)


# ---------------------------------------------------------------- kho hình
class Book:
    """Vẽ một lần ở bản master rồi lưu sẵn các cỡ thu nhỏ theo độ phóng."""

    def __init__(self):
        self.masters = {}
        self.views = {}
        self.hubs = art.HUBS
        self.smoke = art.SMOKE

    def master(self, key):
        m = self.masters.get(key)
        if m is None:
            m = self.masters[key] = self._paint(key)
        return m

    @staticmethod
    def _paint(key):
        t = key[0]
        if t == "b":
            c = art.paint_building(key[1], key[2])
        elif t == "t":
            c = art.paint_tree(key[1], key[2], key[3])
        elif t == "v":
            c = art.paint_vehicle(key[1], key[2], key[3], key[4])
        elif t == "p":
            c = art.paint_person(key[1], key[2])
        elif t == "sb":
            c = art.paint_site_back(key[1], key[2], key[3])
        elif t == "sf":
            c = art.paint_site_front(key[1], key[2])
        elif t == "sign":
            c = art.paint_sign()
        else:
            c = art.paint_lamp()
        ax, ay = c.ax, c.ay
        body, sh = c.finish()
        if t == "b" and key[3]:
            body = _ruin(body, ax, ay)
        if t in ("b", "sb", "sf"):
            body = _outline(body)
        # cắt riêng thân và bóng để không tốn công blit vùng trong suốt
        r_b = body.get_bounding_rect().inflate(2, 2).clip(body.get_rect())
        r_s = sh.get_bounding_rect(min_alpha=3).inflate(2, 2).clip(sh.get_rect())
        return {"body": body.subsurface(r_b).copy(), "shadow": sh.subsurface(r_s).copy(),
                "ax": ax - r_b.x, "ay": ay - r_b.y, "sx": ax - r_s.x, "sy": ay - r_s.y, "top": ay - r_b.y}

    def view(self, key, k):
        """Trả về (thân, bóng, neo x, neo y của thân, neo x, neo y của bóng) ở tỉ lệ k."""
        vk = (key, round(k, 3))
        v = self.views.get(vk)
        if v is None:
            m = self.master(key)
            bw, bh = m["body"].get_size()
            sw, sh = m["shadow"].get_size()
            bsize = (max(1, round(bw * k)), max(1, round(bh * k)))
            ssize = (max(1, round(sw * k)), max(1, round(sh * k)))
            v = self.views[vk] = (pygame.transform.smoothscale(m["body"], bsize), pygame.transform.smoothscale(m["shadow"], ssize),
                                  m["ax"] * bsize[0] / bw, m["ay"] * bsize[1] / bh,
                                  m["sx"] * ssize[0] / sw, m["sy"] * ssize[1] / sh)
        return v

    def building_key(self, b_kind, level=0, abandoned=False):
        lv = level if b_kind in ("house", "office", "mall", "shop") else 0
        return ("b", b_kind, lv, abandoned)

    def top(self, kind, level, abandoned=False):
        return self.master(self.building_key(kind, level, abandoned))["top"]

    def thumb(self, kind, w, h):
        """Ảnh thu nhỏ cho thẻ xây dựng, đã nhân alpha: vẽ bằng BLEND_PREMULTIPLIED."""
        key = ("thumb", kind, w, h)
        t = self.views.get(key)
        if t is None:
            bkey = self.building_key(kind)
            m = self.master(bkey)
            k = min(w / m["body"].get_width(), h / m["body"].get_height())
            t = pygame.transform.smoothscale(m["body"], (max(1, int(m["body"].get_width() * k)), max(1, int(m["body"].get_height() * k))))
            self.views[key] = t
        return t


SpriteBook = Book
BOOK = Book()


def _outline(body, col=(44, 52, 48), alpha=170, width=2):
    """Viền tối mảnh quanh hình (kiểu tranh hoạt hình): công trình nổi khối, tách bạch khỏi nền."""
    m = pygame.mask.from_surface(body, 60)
    a = alpha / 255.0
    sil = m.to_surface(setcolor=(int(col[0] * a), int(col[1] * a), int(col[2] * a), alpha), unsetcolor=(0, 0, 0, 0))
    out = pygame.Surface(body.get_size(), pygame.SRCALPHA)
    for dx, dy in ((-width, 0), (width, 0), (0, -width), (0, width), (-1, -1), (1, 1), (-1, 1), (1, -1)):
        out.blit(sil, (dx, dy), special_flags=PREMUL)
    out.blit(body, (0, 0), special_flags=PREMUL)
    return out


def _ruin(body, ax, ay):
    """Biến công trình thành nhà bỏ hoang: bạc màu, tối và nứt tường."""
    try:
        g = pygame.transform.grayscale(body)
    except AttributeError:
        g = body.copy()
    g.fill((168, 156, 140, 255), special_flags=pygame.BLEND_RGBA_MULT)
    r = random.Random(7)
    for _ in range(9):
        x, y = ax + r.randint(-70, 70), ay - r.randint(40, 200)
        if g.get_at((int(x), int(y)))[3] < 200:
            continue
        pts = [(x, y)]
        for _ in range(5):
            x += r.randint(-9, 9)
            y += r.randint(6, 16)
            pts.append((x, y))
        pygame.draw.lines(g, (36, 32, 28, 255), False, pts, 2)
    return g


# ---------------------------------------------------------------- họa tiết nền
def _dab(r, col, a):
    s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
    for i in range(r, 0, -1):
        t = i / r
        pygame.draw.circle(s, col + (int(a * (1 - t * t)),), (r, r), i)
    return s


def _wrap_blit(tex, spr, x, y):
    size = tex.get_width()
    w = spr.get_width()
    for dx in (0, -size) if x + w > size else (0,):
        for dy in (0, -size) if y + w > size else (0,):
            tex.blit(spr, (x + dx, y + dy))


def make_texture(size, base, seed, kind):
    """Họa tiết lặp liền mép: cỏ, cát hoặc mặt nước."""
    r = random.Random(seed)
    tex = pygame.Surface((size, size)).convert()
    tex.fill(base)
    unit = max(1, size // 384)
    if kind == "water":
        light, dark = shade(base, 1.22), shade(base, 0.82)
        dabs = [_dab(70 * unit, light, 40), _dab(90 * unit, dark, 46), _dab(40 * unit, light, 50)]
        for _ in range(46):
            _wrap_blit(tex, r.choice(dabs), r.randrange(size), r.randrange(size))
        for _ in range(240):   # gợn sóng
            x, y, w = r.randrange(size), r.randrange(size), r.randint(10, 34) * unit
            c = shade(base, r.uniform(1.08, 1.42))
            for dx in (0, -size):
                for dy in (0, -size):
                    pygame.draw.arc(tex, c, (x + dx, y + dy, w, w // 3), 0.3, 2.7, max(1, unit))
        return tex
    if kind == "sand":
        for _ in range(size * 8):
            tex.set_at((r.randrange(size), r.randrange(size)), shade(base, r.uniform(0.86, 1.1)))
        return tex
    light, dark = mix(base, (216, 226, 110), 0.3), shade(base, 0.8)
    dabs = [_dab(64 * unit, light, 36), _dab(80 * unit, dark, 40), _dab(30 * unit, dark, 50), _dab(26 * unit, light, 56)]
    for _ in range(90):
        _wrap_blit(tex, r.choice(dabs), r.randrange(size), r.randrange(size))
    for _ in range(int(size * size / 90)):   # ngọn cỏ
        x, y = r.randrange(size), r.randrange(size)
        c = shade(base, r.uniform(0.74, 1.26))
        pygame.draw.line(tex, c, (x, y), (x + r.randint(-2, 2) * unit, y - r.randint(2, 6) * unit), max(1, unit))
    return tex


def fill_tex(g, tex):
    w, h = g.get_size()
    size = tex.get_width()
    for x in range(0, w, size):
        for y in range(0, h, size):
            g.blit(tex, (x, y))


def stamp(g, tex, poly):
    """Phủ họa tiết lên g theo đa giác poly, mép hơi mềm."""
    w, h = g.get_size()
    q = 2
    mask = pygame.Surface((w // q + 1, h // q + 1), pygame.SRCALPHA)
    mask.fill((255, 255, 255, 0))
    pygame.draw.polygon(mask, (255, 255, 255, 255), [(x / q, y / q) for x, y in poly])
    mask = pygame.transform.smoothscale(mask, (w, h))
    layer = pygame.Surface((w, h), pygame.SRCALPHA)
    fill_tex(layer, tex)
    layer.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    g.blit(layer, (0, 0))


# ---------------------------------------------------------------- hiệu ứng
class Particles:
    def __init__(self):
        self.items = []
        self.puffs = {}

    def puff(self, r, col, a):
        key = (r, col, a)
        p = self.puffs.get(key)
        if p is None:
            p = art.soft_puff(r, col)
            p.fill((a, a, a, a), special_flags=pygame.BLEND_RGBA_MULT)
            self.puffs[key] = p
        return p

    def emit(self, wx, wy, kind):
        if len(self.items) >= MAX_PARTICLES:
            return
        if kind == "smoke":
            self.items.append([wx, wy, random.uniform(0.2, 0.5), random.uniform(-0.7, -0.4), 0.0, 3.6, (138, 134, 126), 1.0])
        else:
            self.items.append([wx + random.uniform(-22, 22), wy + random.uniform(-6, 6), random.uniform(-0.2, 0.2),
                               random.uniform(-0.25, -0.1), 0.0, 2.0, (168, 150, 124), 1.0])

    def burst(self, wx, wy, count, spread, cols, life, size, speed):
        """Một loạt hạt tỏa ra cùng lúc: bụi công trường, hoa giấy khi xây xong."""
        for _ in range(count):
            if len(self.items) >= MAX_PARTICLES + 40:
                return
            a = random.uniform(0, math.tau)
            self.items.append([wx + random.uniform(-spread, spread), wy + random.uniform(-spread * 0.5, spread * 0.5),
                               math.cos(a) * speed * random.random(), math.sin(a) * speed * 0.5 * random.random() - speed * 0.55,
                               0.0, life * random.uniform(0.7, 1.1), random.choice(cols), size])

    def update(self, dt):
        k = dt * 60
        for p in self.items:
            p[0] += p[2] * k
            p[1] += p[3] * k
            p[4] += dt
        self.items = [p for p in self.items if p[4] < p[5]]

    def draw(self, surf, ox, oy, m):
        for x, y, _vx, _vy, age, life, col, size in self.items:
            t = age / life
            r = max(2, int((7 + t * 22) * m * size) // 4 * 4)
            spr = self.puff(r, col, int((1 - t) * 8 + 1) * 24)   # chia bậc độ mờ để dùng lại ảnh đã tạo
            surf.blit(spr, (x * m + ox - r, y * m + oy - r), special_flags=PREMUL)


class Vehicle:
    def __init__(self, n, reach_of, rng, others):
        lines = road_lines(n)
        self.n = n
        for _ in range(30):
            self.axis, self.line = rng.choice("xy"), rng.choice(lines)
            self.dir = rng.choice((-1, 1))
            self.reach, self.through = reach_of(self.line)
            self.pos = rng.uniform(-self.reach, n + self.reach - 1)
            if all(o.lane() != self.lane() or abs(o.pos - self.pos) > 1.2 for o in others):
                break
        self.kind = rng.choice(FLEET)
        self.color = rng.choice(CAR_COLORS)
        if self.kind == "bus":
            self.color = (64, 164, 104)
        elif self.kind == "truck":
            self.color = (240, 240, 232)
        self.long = {"bus": 0.55, "truck": 0.45, "van": 0.38}.get(self.kind, 0.3)
        self.vmax = 1.05 + 0.13 * (hash(self.lane()) % 4)
        self.v = self.vmax
        self._set_key()

    def _set_key(self):
        self.key = ("v", self.kind, self.color, self.axis, self.dir)

    def lane(self):
        return (self.axis, self.line, self.dir)

    def tile(self):
        lane = 0.2 * self.dir
        return (self.pos, self.line + lane) if self.axis == "x" else (self.line - lane, self.pos)

    def update(self, dt, others, green, flow=1.0):
        target = self.vmax * flow
        for o in others:
            if o is not self and o.lane() == self.lane():
                d = (o.pos - self.pos) * self.dir
                if 0 < d < self.long + o.long + 0.25:
                    target = 0.0
        if self.axis != green:
            for i in road_lines(self.n):
                d = (i - self.pos) * self.dir - 0.62
                if -0.02 < d < 0.4:
                    target = 0.0
        self.v += (target - self.v) * min(1.0, dt * 6)
        self.pos += self.dir * self.v * dt
        lo, hi = -self.reach, self.n + self.reach - 1
        if self.pos < lo or self.pos > hi:
            if self.through:      # đường đi tiếp ra khỏi khung cảnh: xe quay lại từ đầu kia
                self.pos = hi if self.pos < lo else lo
            else:                 # đường cụt: quay đầu ở vòng xoay cuối đường
                self.pos = max(lo, min(hi, self.pos))
                self.dir *= -1
                self._set_key()


class Walker:
    def __init__(self, n, rng):
        lines = road_lines(n)
        self.axis = rng.choice("xy")
        self.line = rng.choice(lines) + rng.choice((-0.61, 0.61))
        self.pos = rng.uniform(0, n - 1)
        self.dir = rng.choice((-1, 1))
        self.v = rng.uniform(0.16, 0.3)
        self.n = n
        self.i = rng.randrange(8)
        self.t = rng.random()

    def update(self, dt):
        self.pos += self.dir * self.v * dt
        self.t += dt
        if self.pos < -0.3 or self.pos > self.n - 0.7:
            self.dir *= -1

    def tile(self):
        return (self.pos, self.line) if self.axis == "x" else (self.line, self.pos)


class Site:
    """Công trường đang thi công tại một ô. Chỉ là hiệu ứng hình ảnh, không ảnh hưởng mô phỏng."""
    BUILD_TIME, UPGRADE_TIME = 2.6, 2.0

    def __init__(self, duration, mast, foot):
        self.t, self.duration, self.mast, self.foot = 0.0, duration, mast, foot
        self.next_hammer = 0.25
        self.turn = random.uniform(0, math.tau)
        self.phase = random.uniform(0, math.tau)

    @property
    def progress(self):
        """Mức nhà đã nhô lên, 0→1: dọn nền ở đầu, hoàn thiện ở cuối."""
        p = max(0.0, min(1.0, (self.t / self.duration - 0.14) / 0.74))
        return p * p * (3 - 2 * p)


# ---------------------------------------------------------------- renderer
# Các phần của Renderer tách ra file riêng (nạp ở đây, sau khi các hằng số/hàm phụ phía trên đã có)
from .render_ground import RenderGroundMixin  # noqa: E402
from .render_sky import RenderSkyMixin  # noqa: E402
from .render_marks import RenderMarksMixin  # noqa: E402


class Renderer(RenderGroundMixin, RenderSkyMixin, RenderMarksMixin):
    def __init__(self, city, zoom=1.0):
        self.city = city
        self.book = BOOK
        self.fx = Particles()
        self.zoom = zoom
        self.angle = 0.0
        self.time = 0.0
        self.rng = random.Random(42)
        self.cars, self.walkers = [], []
        self.look = LAND_LOOK.get(city.land_id, LAND_LOOK["dong_bang"])
        self.backdrop = self.look["water"] or self.look["grass2"]
        self.bubble_rects = []
        self.request_rects = []
        self.smog = None
        self.bubbles = {}
        self.ground = None
        self.ground_t = None
        self.owned_n = len(city.owned)
        self.sale, self.sale_pos, self._sale_key = [], [], None
        self.expand = None          # (lô đang trỏ, đủ tiền?) khi đang ở chế độ mở rộng đất
        self.overlay_tiles = None   # {ô: rgba} của lớp bản đồ đang bật
        self._ov_layer = None
        self.day_t = None           # thời gian tính bằng ngày; None = luôn ban ngày (menu)
        self.daynight = True
        self.flock = None
        self.shake = 0.0            # rung màn hình khi thiên tai ập tới (giây còn lại)
        self.rain = []
        self.seasons = True         # bật/tắt mùa & thời tiết (Cài đặt)
        self.season = "ha"
        self.season0 = city.level.get("seed", 0) % 4      # mỗi màn bắt đầu ở một mùa khác nhau
        self.season_changed = None  # tên mùa vừa đổi, để PlayScene thông báo
        self.rain_t = 0.0           # mưa nhẹ (chỉ là hình ảnh): số giây còn lại
        self.ripples, self.petals = [], []
        self._skeys = {}
        self._dt = 0.0
        self.sites = {}
        self.known = {(b.x, b.y): (b.kind, b.level) for b in city.grid.values()}   # công trình có sẵn không cần hoạt cảnh
        self.eco_seen = {(b.x, b.y): b.eco_lv for b in city.grid.values()}
        self.badges = {}
        self._layout()

    # tọa độ thế giới (đơn vị 1280×720, zoom 1) của tâm ô
    @staticmethod
    def world(x, y):
        return (x - y) * HW, (x + y) * HH

    @staticmethod
    def center(x, y, foot=(1, 1)):
        """Tâm của vùng foot ô có ô gốc (x, y), tính theo tọa độ ô."""
        return x + (foot[0] - 1) / 2, y + (foot[1] - 1) / 2

    @staticmethod
    def fit_zoom(n, width=1180):
        """Mức zoom mặc định khi vào màn: nhìn gần để thấy rõ công trình (kéo/lăn chuột để xem toàn cảnh)."""
        return 1.3 if n <= 12 else 1.0

    def screen_to_tile(self, sx, sy, camx, camy):
        a = (sx - camx) / self.zoom / HW
        b = (sy - camy) / self.zoom / HH
        return int(math.floor((a + b) / 2.0 + 0.5)), int(math.floor((b - a) / 2.0 + 0.5))

    def zoom_step(self, direction, mx, my, camx, camy):
        """Đổi zoom giữ nguyên điểm dưới con trỏ; trả về camera mới."""
        i = ZOOMS.index(self.zoom) + direction
        if not 0 <= i < len(ZOOMS):
            return camx, camy
        old, self.zoom = self.zoom, ZOOMS[i]
        k = self.zoom / old
        return mx - (mx - camx) * k, my - (my - camy) * k

    def clamp_cam(self, camx, camy, w, h):
        """Giữ bản đồ trong khung nhìn: kéo được tới mọi góc nhưng không trôi mất ra ngoài."""
        n = self.city.size
        cx, cy = self.world((n - 1) / 2, (n - 1) / 2)
        cx, cy = cx * self.zoom, cy * self.zoom
        hx, hy = n * HW * self.zoom * 0.5, n * HH * self.zoom * 0.5
        lo_x, hi_x = min(60, w / 2 - hx), max(w - 60, w / 2 + hx)
        lo_y, hi_y = min(40, h / 2 - hy), max(h - 40, h / 2 + hy)
        return max(lo_x - cx, min(hi_x - cx, camx)), max(lo_y - cy, min(hi_y - cy, camy))

    # ------------------------------------------------------------ cập nhật
    def ensure_cars(self):
        city = self.city
        # kẹt xe: đường đông hơn hẳn; có trạm xe buýt/tàu điện thì nhiều xe buýt hơn
        want = int(min(30 + 18 * city.jam, (7 + city.pop / 30) * (0.8 + 0.6 * min(1.2, city.congestion))))
        n = city.size
        reach_of = lambda line: (GROUND_MARGIN + 1, True) if line in self.through else (DEAD_END, False)
        transit = city.count("bus_stop") + 2 * city.count("metro")
        while len(self.cars) < want:
            v = Vehicle(n, reach_of, self.rng, self.cars)
            if transit and self.rng.random() < min(0.4, 0.08 * transit):
                v.kind, v.color, v.long = "bus", (64, 164, 104), 0.55
                v._set_key()
            self.cars.append(v)
        del self.cars[want:]
        want_w = int(min(26, 8 + self.city.pop / 40))
        while len(self.walkers) < want_w:
            self.walkers.append(Walker(n, self.rng))
        del self.walkers[want_w:]

    def green_axis(self):
        t = self.time % 10.0
        return "x" if t < 4.4 else "" if t < 5.0 else "y" if t < 9.4 else ""

    def skey(self, key):
        """Khóa hình cây đã đổi màu theo mùa."""
        if self.season == "ha" or key[0] != "t":
            return key
        k2 = (self.season, key)
        out = self._skeys.get(k2)
        if out is None:
            out = self._skeys[k2] = ("t", key[1], season_color(key[2], self.season, key[1], key[3]), key[3])
        return out

    def update(self, dt):
        self.time += dt
        self._dt = dt
        self.shake = max(0.0, self.shake - dt)
        self._update_season(dt)
        self.angle += dt * 2.6
        self.fx.update(dt)
        self.ensure_cars()
        green = self.green_axis()
        flow = 1.0 - 0.6 * self.city.jam      # kẹt xe: xe bò chậm
        for c in self.cars:
            c.update(dt, self.cars, green, flow)
        for p in self.walkers:
            p.update(dt)
        self._update_sites(dt)
        if self.city.aqi < 100 and random.random() < dt * 0.05:
            audio.play("bird")
        city = self.city
        paused = city.policies.is_active("pause_factory")
        s = TILE_W / 256
        for b in city.grid.values():
            if (b.x, b.y) in self.sites:
                continue
            wx, wy = self.world(*self.center(b.x, b.y, (b.w, b.h)))
            if b.kind in self.book.smoke and not (paused and b.kind == "factory"):
                for (dx, dy) in self.book.smoke[b.kind]:
                    if random.random() < dt * 5:
                        self.fx.emit(wx + dx * s, wy + dy * s, "smoke")
            if b.abandoned and random.random() < dt * 4:
                self.fx.emit(wx, wy - 14, "dust")

    def _update_sites(self, dt):
        """So với khung trước để phát hiện công trình mới xây, nâng cấp hoặc bị phá."""
        grid = self.city.grid
        dust = ((168, 150, 124), (196, 176, 142))
        for pos, b in grid.items():
            old = self.known.get(pos)
            if old == (b.kind, b.level):
                continue
            top = self.book.top(b.kind, b.level)
            mast = 1.0 if top < 190 else 1.7 if top < 300 else 2.5
            is_new = old is None or old[0] != b.kind
            self.sites[pos] = Site(Site.BUILD_TIME if is_new else Site.UPGRADE_TIME, mast, (b.w, b.h))
            self.known[pos] = (b.kind, b.level)
            wx, wy = self.world(*self.center(*pos, (b.w, b.h)))
            self.fx.burst(wx, wy, 12, 26, dust, 0.9, 0.7, 0.6)
        for pos in [p for p in self.known if p not in grid]:
            foot = FOOTPRINTS.get(self.known.pop(pos)[0], (1, 1))
            self.sites.pop(pos, None)
            self.eco_seen.pop(pos, None)
            wx, wy = self.world(*self.center(*pos, foot))
            self.fx.burst(wx, wy - 18, 34 * foot[0] * foot[1], 30, dust + ((120, 112, 104),), 1.5, 1.2, 1.1)
        leaves = ((120, 214, 96), (176, 236, 120), (255, 255, 255))
        for pos, b in grid.items():         # lá xanh bay lên khi nâng hạng sinh thái
            if self.eco_seen.get(pos, 0) != b.eco_lv:
                self.eco_seen[pos] = b.eco_lv
                wx, wy = self.world(*self.center(*pos, (b.w, b.h)))
                self.fx.burst(wx, wy - 40, 22, 30, leaves, 1.2, 0.26, 1.8)
        for pos, site in list(self.sites.items()):
            site.t += dt
            site.turn += dt * 0.9
            wx, wy = self.world(*self.center(*pos, site.foot))
            if site.t >= site.next_hammer and site.t < site.duration * 0.9:
                site.next_hammer += random.uniform(0.3, 0.55)
                audio.play("hammer")
                self.fx.burst(wx + random.uniform(-18, 18), wy - 10, 3, 14, dust, 0.7, 0.5, 0.5)
            if site.t >= site.duration:
                del self.sites[pos]
                audio.play("done")
                self.fx.burst(wx, wy - 46, 26, 26, ((255, 214, 80), (120, 214, 96), (255, 255, 255), (96, 186, 240)), 1.1, 0.22, 2.0)

    # ------------------------------------------------------------ vẽ
    def draw(self, _ui, camx, camy, hover=None, ghost=None, selected=None, aura=None):
        stage = display.current()
        surf, R = stage.world, stage.scale
        city, z = self.city, self.zoom
        m = z * R                         # đổi tọa độ thế giới sang pixel thật
        if self.shake > 0:
            a = self.shake * 9
            camx += random.uniform(-a, a)
            camy += random.uniform(-a, a) * 0.6
        ox, oy = camx * R, camy * R
        T = round(TILE_W * m)
        k = T / 256
        self._ensure_ground(T)
        self._refresh_sale()
        self.m, self.ox, self.oy, self.k = m, ox, oy, k
        surf.fill(self.backdrop)
        surf.blit(self.ground, (ox - self.g_ox, oy - self.g_oy))
        self._draw_sparkles(surf)

        ht, hh = HW * m, HH * m
        if self.expand is not None:          # chế độ mở rộng đất: viền các lô mua được
            hover_p, afford = self.expand
            for p, _t in self.sale:
                if p == hover_p:
                    continue
                for x, y in city.parcel_land(p):
                    self._outline(surf, x, y, (255, 226, 90), 2, 0.86)
            if hover_p is not None and city.can_buy(hover_p):
                col = (120, 240, 110) if afford else (245, 90, 76)
                for x, y in city.parcel_land(hover_p):
                    self._outline(surf, x, y, col, 3, 0.92)
        if aura:
            ax, ay, r, good, (fw, fh) = aura
            hl = (255, 245, 150) if good else (255, 150, 120)
            for x in range(ax - r, ax + fw + r):
                for y in range(ay - r, ay + fh + r):
                    if 0 <= x < city.size and 0 <= y < city.size:
                        self._outline(surf, x, y, hl, 2, 0.9)
        if hover:
            self._outline(surf, hover[0], hover[1], (120, 240, 110) if hover[2] else (245, 90, 76), 3, 1.0, hover[3])
        if selected:
            self._outline(surf, selected.x, selected.y, (255, 230, 70), 3, 1.0, (selected.w, selected.h))

        W, H = surf.get_size()
        pad = T * 2
        book = self.book

        def visible(px, py, top=T * 2):
            return -pad < px < W + pad and -T < py < H + top

        objs = []
        signs = {t for _p, t in self.sale}
        for (x, y), items in self.decor.items():
            if (x, y) in city.occ or (x, y) in city.roads:
                continue
            if (x, y) not in city.owned and 0 <= x < city.size and 0 <= y < city.size:
                items = [] if (x, y) in signs else items + self.wild.get((x, y), [])
            for u, v, key in items:
                tx, ty = x + u, y + v
                wx, wy = (tx - ty) * ht + ox, (tx + ty) * hh + oy
                if visible(wx, wy):
                    objs.append((tx + ty, 0, self.skey(key), wx, wy))
        for lx, ly in self.lamps:
            wx, wy = (lx - ly) * ht + ox, (lx + ly) * hh + oy
            if visible(wx, wy):
                objs.append((lx + ly, 0, ("lamp",), wx, wy))
        self.sale_pos = []
        for p, (sx, sy) in self.sale:
            wx, wy = (sx - sy) * ht + ox, (sx + sy) * hh + oy
            if visible(wx, wy):
                objs.append((sx + sy, 0, ("sign",), wx, wy))
                self.sale_pos.append((p, wx / R, (wy - 62 * k) / R))
        for b in city.grid.values():
            tx, ty = self.center(b.x, b.y, (b.w, b.h))
            wx, wy = (tx - ty) * ht + ox, (tx + ty) * hh + oy
            if visible(wx, wy, T * 4):
                objs.append((tx + ty + 0.01, 1, b, wx, wy))
        for c in self.cars:
            tx, ty = c.tile()
            wx, wy = (tx - ty) * ht + ox, (tx + ty) * hh + oy
            if visible(wx, wy):
                objs.append((tx + ty, 0, c.key, wx, wy))
        for p in self.walkers:
            tx, ty = p.tile()
            wx, wy = (tx - ty) * ht + ox, (tx + ty) * hh + oy
            if visible(wx, wy):
                objs.append((tx + ty, 0, ("p", p.i, int(p.t * 5) % 2), wx, wy))
        if ghost:
            tx, ty = self.center(ghost[0], ghost[1], FOOTPRINTS.get(ghost[2], (1, 1)))
            wx, wy = (tx - ty) * ht + ox, (tx + ty) * hh + oy
            objs.append((tx + ty + 0.02, 2, ghost[2], wx, wy))
        objs.sort(key=lambda o: (o[0], o[1]))

        # bóng đổ xuống đất trước, thân vật thể sau
        far = self.zoom <= 0.6          # nhìn xa: bóng cây, người, xe chỉ còn vài pixel → bỏ qua cho nhẹ
        for _d, typ, o, wx, wy in objs:
            if typ == 2 or (far and typ == 0 and o[0] != "b"):
                continue
            if typ == 1 and (o.x, o.y) in self.sites:
                key = ("sb", self.sites[(o.x, o.y)].mast, o.w, o.h)
            else:
                key = book.building_key(o.kind, o.level, o.abandoned) if typ == 1 else o
            sh, sx, sy = (lambda v: (v[1], v[4], v[5]))(book.view(key, k))
            surf.blit(sh, (wx - sx, wy - sy), special_flags=PREMUL)
        for _d, typ, o, wx, wy in objs:
            if typ == 0:
                v = book.view(o, k)
                surf.blit(v[0], (wx - v[2], wy - v[3]), special_flags=PREMUL)
            elif typ == 1:
                self._draw_building(surf, o, wx, wy)
            else:
                self._draw_ghost(surf, o, wx, wy)

        if self.overlay_tiles:          # lớp bản đồ phủ lên trên cả công trình
            self._draw_overlay(surf, ht, hh)
        self.fx.draw(surf, ox, oy, m)
        self._draw_clouds(surf)
        self._draw_weather(surf, R)
        self._draw_light(surf, objs)
        self._draw_birds(surf, R)
        self._draw_wear(surf, R)
        self._draw_bubbles(surf, R)
        self._draw_requests(surf, R)
        self._draw_smog(surf)

    # ------------------------------------------------------------ mở rộng đất
    def _refresh_sale(self):
        """Lô đất đang rao bán và ô cắm biển (ô đất gần tâm lô nhất)."""
        city = self.city
        if self._sale_key == len(city.owned):
            return
        self._sale_key = len(city.owned)
        self.sale = []
        for p in city.buyable_parcels():
            land = city.parcel_land(p)
            cx, cy = p[0] * city.PARCEL + 1, p[1] * city.PARCEL + 1
            self.sale.append((p, min(land, key=lambda t: abs(t[0] - cx) + abs(t[1] - cy))))

    def _outline(self, surf, x, y, col, width, inset=1.0, foot=(1, 1)):
        m, ox, oy = self.m, self.ox, self.oy
        e = (1 - inset) / 2
        x0, y0, x1, y1 = x - 0.5 + e, y - 0.5 + e, x + foot[0] - 0.5 - e, y + foot[1] - 0.5 - e
        pts = [((u - v) * HW * m + ox, (u + v) * HH * m + oy) for u, v in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        pygame.draw.polygon(surf, col, pts, max(1, int(width * display.current().scale)))
        pygame.draw.aalines(surf, col, True, pts)

    def _draw_ghost(self, surf, kind, wx, wy):
        vk = ("ghost", kind, round(self.k, 3))
        spr = self.book.views.get(vk)
        if spr is None:
            body, _s, ax, ay, _sx, _sy = self.book.view(self.book.building_key(kind), self.k)
            ghost = body.copy()
            ghost.fill((178, 178, 178, 178), special_flags=pygame.BLEND_RGBA_MULT)
            spr = self.book.views[vk] = (ghost, ax, ay)
        surf.blit(spr[0], (wx - spr[1], wy - spr[2]), special_flags=PREMUL)

    def _draw_site(self, surf, b, site, wx, wy):
        k, book = self.k, self.book
        back = book.view(("sb", site.mast, b.w, b.h), k)
        surf.blit(back[0], (wx - back[2], wy - back[3]), special_flags=PREMUL)
        # công trình nhô dần lên từ dưới, phần chưa xây được cắt đi
        v = book.view(book.building_key(b.kind, b.level), k)
        body, ax, ay = v[0], v[2], v[3]
        top = book.top(b.kind, b.level) * k
        p = site.progress
        height = top * p
        if p > 0:
            y0 = wy - ay
            cut = max(0, int(wy - height - y0))
            surf.blit(body, (wx - ax, y0 + cut), (0, cut, body.get_width(), body.get_height() - cut), special_flags=PREMUL)
        if p < 1:
            self._scaffold(surf, wx, wy, height, k, site.foot)
        front = book.view(("sf", b.w, b.h), k)
        surf.blit(front[0], (wx - front[2], wy - front[3]), special_flags=PREMUL)
        self._crane_jib(surf, site, wx, wy, height, k)

    def _scaffold(self, surf, wx, wy, height, k, foot):
        """Giàn giáo bám theo mép công trình đang lên."""
        steel = (112, 118, 124)
        plank = (196, 158, 104)
        e = 0.41
        fu, fv = foot
        def corner(u, v):
            u, v = u * fu, v * fv
            return (u - v) * art.HW * k, (u + v) * art.HH * k
        left, front, right = corner(-e, e), corner(e, e), corner(e, -e)
        level = 24 * k
        levels = max(1, min(5, int((height + level) / level)))
        for j in range(levels + 1):
            y = wy - height - 10 * k + j * level
            a, b, c = (wx + left[0], y + left[1]), (wx + front[0], y + front[1]), (wx + right[0], y + right[1])
            col = plank if j == 0 else steel
            width = max(1, int(3 * k)) if j == 0 else 1
            pygame.draw.line(surf, col, a, b, width)
            pygame.draw.line(surf, shade(col, 0.74), b, c, width)
            pygame.draw.aaline(surf, col, a, b)
            pygame.draw.aaline(surf, shade(col, 0.74), b, c)
        y0, y1 = wy - height - 22 * k, wy
        for t in (0.0, 0.33, 0.66, 1.0):
            x1 = wx + left[0] * (1 - t) + front[0] * t
            d1 = left[1] * (1 - t) + front[1] * t
            x2 = wx + front[0] * (1 - t) + right[0] * t
            d2 = front[1] * (1 - t) + right[1] * t
            pygame.draw.aaline(surf, steel, (x1, y0 + d1), (x1, y1 + d1))
            pygame.draw.aaline(surf, shade(steel, 0.74), (x2, y0 + d2), (x2, y1 + d2))

    def _crane_jib(self, surf, site, wx, wy, height, k):
        """Tay cần quay chậm phía trên công trường, kéo theo móc cẩu."""
        cu, cv = art.CRANE_U * site.foot[0], art.CRANE_V * site.foot[1]
        hx, hy = (cu - cv) * art.HW * k + wx, (cu + cv) * art.HH * k + wy - (site.mast + 0.09) * art.ZS * k
        swing = -0.25 + 0.55 * math.sin(site.turn + site.phase)    # giữ tay cần vươn ngang trên màn hình
        ca, sa = math.cos(swing), math.sin(swing)
        def on_jib(L):
            return hx + (ca - sa) * L * art.HW * k, hy + (ca + sa) * L * art.HH * k
        tip, back = on_jib(1.0), on_jib(-0.36)
        orange = art.CRANE_ORANGE
        width = max(2, int(5 * k))
        pygame.draw.line(surf, shade(orange, 0.72), (hx, hy + width), tip, max(1, width // 2))
        pygame.draw.line(surf, orange, (hx, hy), tip, width)
        pygame.draw.aaline(surf, shade(orange, 1.2), (hx, hy), tip)
        pygame.draw.line(surf, (120, 124, 128), (hx, hy), back, width)
        cw = 7 * k
        pygame.draw.rect(surf, (88, 92, 96), (back[0] - cw, back[1] - cw * 0.6, 2 * cw, 2 * cw))
        # móc cẩu chạy dọc tay cần rồi thả xuống mức đang xây
        tx, ty = on_jib(0.42 + 0.34 * math.sin(site.t * 1.1 + site.phase))
        hook = max(ty + 20 * k, min(wy - height - 26 * k, wy - 34 * k))
        pygame.draw.aaline(surf, (70, 74, 78), (tx, ty), (tx, hook))
        load = 11 * k
        pygame.draw.rect(surf, (156, 112, 70), (tx - load, hook, 2 * load, load * 0.8))
        pygame.draw.rect(surf, (116, 82, 50), (tx - load, hook + load * 0.5, 2 * load, load * 0.3))
        top_y = hy - 22 * k
        pygame.draw.aaline(surf, (86, 90, 94), (hx, top_y), tip)
        pygame.draw.aaline(surf, (86, 90, 94), (hx, top_y), back)
        pygame.draw.line(surf, (120, 124, 128), (hx, hy), (hx, top_y), max(1, width // 2))

    def _draw_building(self, surf, b, wx, wy):
        site = self.sites.get((b.x, b.y))
        if site:
            self._draw_site(surf, b, site, wx, wy)
            return
        k = self.k
        v = self.book.view(self.book.building_key(b.kind, b.level, b.abandoned), k)
        surf.blit(v[0], (wx - v[2], wy - v[3]), special_flags=PREMUL)
        for (dx, dy, L) in self.book.hubs.get(b.kind, ()):
            self._rotor(surf, wx + dx * k, wy + dy * k, L * k, dx)
        if b.kind == "factory" and self.city.policies.is_active("pause_factory"):
            r = max(6, int(22 * k))
            x, y = int(wx + 50 * k), int(wy - 120 * k)
            pygame.draw.circle(surf, (230, 60, 50), (x, y), r)
            pygame.draw.rect(surf, (255, 255, 255), (x - r * 0.65, y - r * 0.18, r * 1.3, r * 0.36))
        if b.eco_lv:
            self._draw_badge(surf, b, wx, wy)

    def _draw_badge(self, surf, b, wx, wy):
        """Huy hiệu lá xanh ở góc trước công trình, mỗi hạng sinh thái một lá."""
        R = display.current().scale
        spr = self.badges.get(R)
        if spr is None:
            spr = self.badges[R] = art.bubble_surface("leaf", 9 * R)
        y = wy + (b.w + b.h) / 2 * HH * self.m - 15 * R
        step = 19 * R
        for i in range(b.eco_lv):
            surf.blit(spr, spr.get_rect(center=(wx + (i - (b.eco_lv - 1) / 2) * step, y)), special_flags=PREMUL)

    def _rotor(self, surf, hx, hy, L, seed):
        for i in range(3):
            a = self.angle * (1 + 0.04 * (seed % 5)) + i * math.tau / 3
            ca, sa = math.cos(a), math.sin(a) * 0.96
            nx, ny = -sa, ca
            b = L * 0.075
            pts = [(hx + nx * b * 0.5, hy + ny * b * 0.5), (hx + ca * L * 0.25 + nx * b, hy + sa * L * 0.25 + ny * b),
                   (hx + ca * L, hy + sa * L), (hx + ca * L * 0.25 - nx * b * 0.3, hy + sa * L * 0.25 - ny * b * 0.3),
                   (hx - nx * b * 0.5, hy - ny * b * 0.5)]
            pygame.draw.polygon(surf, (250, 252, 252), pts)
            pygame.draw.aalines(surf, (178, 186, 190), True, pts)
        r = max(2, L * 0.07)
        pygame.draw.circle(surf, (226, 230, 232), (hx, hy), r)
        pygame.draw.circle(surf, (150, 158, 164), (hx, hy), r, 1)





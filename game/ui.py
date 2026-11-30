"""Widget giao diện: chữ, nút, viên thuốc (pill) HUD, biểu tượng vẽ tay, biểu đồ đường."""
import math
import os

import pygame

from . import audio, display
from .access import cb
from .i18n import tr
from .config import COL, BASE_DIR
from .gfx import draw
from .render import shade

_F = {}
_TEXT = {}
FONT_DIR = os.path.join(BASE_DIR, "assets", "fonts")


def _load_font(size, scale, bold):
    name = "DejaVuSansCondensed-Bold.ttf" if bold else "DejaVuSansCondensed.ttf"
    try:
        return pygame.font.Font(os.path.join(FONT_DIR, name), max(8, int(size * 0.68 * scale)))
    except Exception:
        return pygame.font.Font(None, int(size * scale))


class _Metrics:
    """Đo chữ bằng đúng font sẽ được vẽ, rồi đổi kết quả về hệ 1280×720 để tính bố cục."""

    def __init__(self, real, scale):
        self.real, self.scale = real, scale

    def size(self, msg):
        return self.size_raw(tr(str(msg)))

    def size_raw(self, msg):
        """Đo chữ đã dịch sẵn (không dịch lại)."""
        w, h = self.real.size(msg)
        return math.ceil(w / self.scale), math.ceil(h / self.scale)

    def get_height(self):
        return math.ceil(self.real.get_height() / self.scale)


def _real_font(size, bold, scale):
    key = (size, bold, scale)
    if key not in _F:
        _F[key] = _load_font(size, scale, bold)
    return _F[key]


def font(size, bold=True):
    """Dùng để đo bố cục; DejaVu Sans Condensed hiển thị đủ dấu tiếng Việt."""
    scale = display.current().scale
    return _Metrics(_real_font(size, bold, scale), scale)


def _rendered(msg, size, color, scale):
    """Dựng chữ đúng cỡ pixel thật của màn hình và giữ lại để khỏi dựng lại mỗi khung hình."""
    key = (msg, size, tuple(color), scale)
    t = _TEXT.get(key)
    if t is None:
        if len(_TEXT) > 1500:
            _TEXT.clear()
        t = _TEXT[key] = _real_font(size, True, scale).render(msg, True, color)
    return t


def text(s, msg, pos, size=22, color=COL["text"], anchor="topleft", shadow=None, raw=False):
    R = s.R
    msg = str(msg) if raw else tr(str(msg))     # đa ngôn ngữ (game/i18n.py); raw: đã dịch sẵn
    color = cb(color)           # chế độ mù màu (game/access.py)
    t = _rendered(msg, size, color, R)
    r = t.get_rect(**{anchor: (pos[0] * R, pos[1] * R)})
    if shadow:
        s.raw.blit(_rendered(msg, size, shadow, R), r.move(round(R), round(2 * R)))
    s.raw.blit(t, r)
    return pygame.Rect(r.x / R, r.y / R, r.w / R, r.h / R)


def draw_dollar(s, x, y, col):
    text(s, "$", (x, y + 1), 20, col, "center")


def draw_leaf(s, x, y, r, col, vein=(60, 130, 50)):
    pts = []
    for i in range(16):
        a = i / 15.0 * math.pi
        pts.append((x - r + 2 * r * i / 15.0, y - math.sin(a) * r * 0.7))
    for i in range(16):
        a = i / 15.0 * math.pi
        pts.append((x + r - 2 * r * i / 15.0, y + math.sin(a) * r * 0.5))
    rot = []
    ca, sa = math.cos(-0.6), math.sin(-0.6)
    for px, py in pts:
        dx, dy = px - x, py - y
        rot.append((x + dx * ca - dy * sa, y + dx * sa + dy * ca))
    draw.polygon(s, col, rot)
    draw.line(s, vein, rot[0], rot[15], 1)


def wrap(msg, size, width):
    """Dịch cả câu một lần rồi ngắt dòng; các dòng trả về đã ở ngôn ngữ đang chọn."""
    words, lines, cur = tr(str(msg)).split(), [], ""
    f = font(size)
    for w in words:
        t = (cur + " " + w).strip()
        if f.size_raw(t)[0] > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def text_block(s, msg, pos, size, width, color=COL["text"], gap=2):
    x, y = pos
    for line in wrap(msg, size, width):
        text(s, line, (x, y), size, color, raw=True)
        y += font(size).get_height() + gap
    return y


def rrect(s, rect, color, radius=10, border=0, bcolor=None):
    draw.rect(s, color, rect, border_radius=radius)
    if border:
        draw.rect(s, bcolor or shade(color, 0.6), rect, border, border_radius=radius)


def panel(s, rect, color=(246, 248, 240), alpha=240, radius=14, border=(120, 150, 110)):
    """Khung bảng: bóng đổ mềm, viền kép (ngoài đậm, trong sáng) – kiểu game casual."""
    rect = pygame.Rect(rect)
    light = sum(color[:3]) > 450
    if light:
        draw.rect(s, (20, 30, 24, 60), rect.move(0, 5), border_radius=radius + 2)
    draw.rect(s, tuple(color) + (alpha,), rect, border_radius=radius)
    if light:   # dải sáng nhẹ ở phần đầu khung
        top = pygame.Rect(rect.x + 3, rect.y + 3, rect.w - 6, min(36, rect.h // 3))
        draw.rect(s, (255, 255, 255, 90), top, border_radius=max(2, radius - 3))
    draw.rect(s, tuple(border) + (255,), rect, 2, border_radius=radius)
    if light and rect.w > 12 and rect.h > 12:
        draw.rect(s, (255, 255, 255, 150), rect.inflate(-6, -6), 1, border_radius=max(2, radius - 3))


def glossy(s, rect, color, radius=12, border=2):
    """Nút bóng kiểu game casual: chuyển sắc trên sáng – dưới đậm, vệt bóng trắng, viền trong, bóng đổ."""
    rect = pygame.Rect(rect)
    radius = min(radius, rect.h // 2)
    draw.rect(s, shade(color, 0.45) + (150,), rect.move(0, 3), border_radius=radius)     # bóng đổ
    draw.rect(s, shade(color, 0.82), rect, border_radius=radius)                          # nửa dưới đậm
    upper = pygame.Rect(rect.x, rect.y, rect.w, rect.h * 0.62)
    draw.rect(s, shade(color, 1.08), upper, border_radius=radius)
    gloss = pygame.Rect(rect.x + 4, rect.y + 3, rect.w - 8, max(3, rect.h * 0.36))
    draw.rect(s, (255, 255, 255, 85), gloss, border_radius=max(2, radius - 3))
    if rect.w > 10 and rect.h > 10:
        draw.rect(s, (255, 255, 255, 70), rect.inflate(-4, -4), 1, border_radius=max(2, radius - 2))
    draw.rect(s, shade(color, 0.55), rect, border, border_radius=radius)


class Button:
    def __init__(self, rect, label, cb, color=(90, 180, 70), size=22, icon=None, tip="", tcolor=(255, 255, 255)):
        self.rect = pygame.Rect(rect)
        self.label, self.cb, self.color, self.size = label, cb, color, size
        self.icon, self.tip, self.tcolor = icon, tip, tcolor
        self.enabled = True
        self.active = False
        self.hover = False

    def draw(self, s):
        c = self.color if self.enabled else (150, 150, 150)
        if self.hover and self.enabled:
            c = shade(c, 1.12)
        if self.active:
            draw.rect(s, (255, 230, 80), self.rect.inflate(6, 6), 3, border_radius=14)
        glossy(s, self.rect, c)
        cx = self.rect.centerx
        if self.icon:
            ix = self.rect.x + 18 if self.label else cx
            draw_icon(s, self.icon, ix, self.rect.centery, 10)
            if self.label:
                text(s, self.label, (self.rect.x + 34, self.rect.centery), self.size, self.tcolor, "midleft",
                     shadow=shade(c, 0.5))
        else:
            text(s, self.label, self.rect.center, self.size, self.tcolor, "center", shadow=shade(c, 0.5))

    def handle(self, ev):
        if ev.type == pygame.MOUSEMOTION:
            self.hover = self.rect.collidepoint(ev.pos)
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.rect.collidepoint(ev.pos):
            audio.play("click" if self.enabled else "error")
            if self.enabled and self.cb:
                self.cb()
            return True
        return False


# ---------------------------------------------------------------- biểu tượng
def draw_icon(s, name, x, y, r=10):
    x, y = int(x), int(y)
    if name == "leaf":
        draw_leaf(s, x, y, r, (110, 200, 80))
    elif name == "leaf_red":
        draw_leaf(s, x, y, r, (220, 70, 60), (140, 30, 30))
    elif name == "money":
        draw.circle(s, (250, 196, 40), (x, y), r)
        draw.circle(s, (190, 130, 20), (x, y), r, 2)
        draw_dollar(s, x, y, (255, 255, 240))
    elif name == "people":
        for dx, c in ((-4, (90, 150, 220)), (4, (240, 130, 90))):
            draw.circle(s, (250, 215, 180), (x + dx, y - r // 2), r // 3 + 1)
            draw.ellipse(s, c, (x + dx - r // 2, y - 1, r, r))
    elif name == "power":
        pts = [(x + 2, y - r), (x - r // 2, y + 1), (x, y + 1), (x - 2, y + r), (x + r // 2, y - 2), (x, y - 2)]
        draw.polygon(s, (250, 210, 40), pts)
        draw.polygon(s, (180, 130, 20), pts, 1)
    elif name == "goal":
        draw.circle(s, (240, 80, 70), (x, y), r)
        draw.circle(s, (255, 255, 255), (x, y), r - 3)
        draw.circle(s, (240, 80, 70), (x, y), r - 6)
    elif name == "co2":
        for dx, dy, rr in ((-4, 1, r // 2 + 1), (3, -2, r // 2 + 2), (6, 2, r // 2)):
            draw.circle(s, (150, 150, 150), (x + dx, y + dy), rr)
        text(s, "CO₂", (x + 1, y + 1), 13, (255, 255, 255), "center")
    elif name == "trash":
        draw.rect(s, (110, 120, 120), (x - r // 2, y - r // 2, r, r + 2), border_radius=2)
        draw.rect(s, (80, 90, 90), (x - r // 2 - 2, y - r // 2 - 3, r + 4, 3))
    elif name == "star":
        draw_star(s, x, y, r, (255, 210, 40))
    elif name == "mat":   # chồng gạch + tấm gỗ
        bw, bh = max(6, r), max(3, r // 2)
        for i, (dx, dy) in enumerate(((-bw // 2 - 1, 1), (bw // 2 - 1, 1), (0, 1 - bh - 1))):
            col = (206, 96, 64) if i < 2 else (214, 112, 78)
            draw.rect(s, col, (x + dx - bw // 2, y + dy, bw, bh), border_radius=1)
            draw.rect(s, (130, 60, 40), (x + dx - bw // 2, y + dy, bw, bh), 1, border_radius=1)
        draw.rect(s, (196, 150, 96), (x - r, y + bh + 2, 2 * r, max(2, r // 3)), border_radius=1)
    elif name == "policy":
        draw.rect(s, (250, 250, 240), (x - r // 2 - 1, y - r + 1, r + 2, 2 * r - 2), border_radius=2)
        for k in range(3):
            draw.line(s, (100, 100, 100), (x - r // 2 + 2, y - r // 2 + k * 5), (x + r // 2 - 2, y - r // 2 + k * 5), 1)
    elif name == "chart":
        for k, h in enumerate((6, 11, 8, 15)):
            draw.rect(s, (255, 255, 255), (x - 9 + k * 5, y + 7 - h, 4, h))
    elif name == "pause":
        draw.rect(s, (255, 255, 255), (x - 5, y - 6, 4, 12))
        draw.rect(s, (255, 255, 255), (x + 1, y - 6, 4, 12))
    elif name == "play":
        draw.polygon(s, (255, 255, 255), [(x - 4, y - 7), (x + 6, y), (x - 4, y + 7)])
    elif name == "next":
        draw.polygon(s, (255, 255, 255), [(x - 7, y - 6), (x, y), (x - 7, y + 6)])
        draw.polygon(s, (255, 255, 255), [(x, y - 6), (x + 7, y), (x, y + 6)])
    elif name == "water":  # giọt nước
        pts = [(x, y - r)] + [(x + r * 0.62 * math.sin(a), y + r * 0.25 - r * 0.62 * math.cos(a))
                              for a in [math.pi / 2 + i * math.pi / 8 for i in range(9)]]
        draw.polygon(s, (70, 150, 230), pts)
        draw.circle(s, (190, 230, 255), (x - r * 0.22, y + r * 0.1), max(1, r * 0.18))
    elif name == "car":    # xe con nhìn ngang
        draw.rect(s, (230, 90, 70), (x - r, y - 1, 2 * r, r * 0.6), border_radius=2)
        draw.rect(s, (230, 90, 70), (x - r * 0.55, y - r * 0.55, r * 1.1, r * 0.6), border_radius=3)
        draw.rect(s, (190, 230, 250), (x - r * 0.4, y - r * 0.45, r * 0.8, r * 0.35), border_radius=2)
        for dx in (-0.55, 0.55):
            draw.circle(s, (40, 40, 44), (x + dx * r, y + r * 0.55), max(2, r * 0.28))
    elif name == "season_xuan":    # hoa đào 5 cánh
        for k in range(5):
            a = -math.pi / 2 + k * math.tau / 5
            draw.circle(s, (246, 170, 200), (x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.55), r * 0.45)
        draw.circle(s, (255, 220, 90), (x, y), r * 0.3)
    elif name == "season_ha":      # mặt trời
        for k in range(8):
            a = k * math.tau / 8
            draw.line(s, (255, 200, 60), (x + math.cos(a) * r * 0.6, y + math.sin(a) * r * 0.6),
                      (x + math.cos(a) * r, y + math.sin(a) * r), 2)
        draw.circle(s, (255, 214, 70), (x, y), r * 0.5)
    elif name == "season_thu":     # lá phong vàng cam
        draw_leaf(s, x, y, r, (232, 140, 50), (160, 80, 30))
    elif name == "season_dong":    # bông tuyết
        for k in range(3):
            a = k * math.pi / 3
            draw.line(s, (220, 236, 255), (x - math.cos(a) * r, y - math.sin(a) * r), (x + math.cos(a) * r, y + math.sin(a) * r), 2)
        draw.circle(s, (220, 236, 255), (x, y), 2)
    elif name == "layers":   # ba tấm bản đồ chồng lên nhau
        for k, col in enumerate(((120, 200, 255), (130, 220, 130), (255, 200, 90))):
            dy = 6 - k * 6
            draw.polygon(s, col, [(x, y - 5 + dy), (x + 11, y + dy), (x, y + 5 + dy), (x - 11, y + dy)])
            draw.polygon(s, (40, 60, 70), [(x, y - 5 + dy), (x + 11, y + dy), (x, y + 5 + dy), (x - 11, y + dy)], 1)
    elif name == "undo":     # mũi tên vòng ngược
        pts = [(x + 7 * math.cos(a), y + 7 * math.sin(a)) for a in [math.pi * (0.25 + i * 0.1) for i in range(14)]]
        draw.lines(s, (255, 255, 255), False, pts, 2)
        tip = pts[-1]
        draw.polygon(s, (255, 255, 255), [(tip[0] - 5, tip[1] - 4), (tip[0] + 4, tip[1] - 4), (tip[0] - 1, tip[1] + 4)])
    elif name == "tech":   # bình thí nghiệm có chất lỏng xanh
        draw.rect(s, (240, 240, 250), (x - 3, y - 12, 6, 8))
        body = [(x - 3, y - 5), (x + 3, y - 5), (x + 10, y + 9), (x - 10, y + 9)]
        draw.polygon(s, (240, 240, 250), body)
        draw.polygon(s, (120, 220, 140), [(x - 6, y + 2), (x + 6, y + 2), (x + 10, y + 9), (x - 10, y + 9)])
        draw.circle(s, (200, 255, 210), (x - 2, y + 5), 2)
        draw.rect(s, (200, 200, 220), (x - 5, y - 14, 10, 3), border_radius=1)
    elif name == "land":   # mảnh đất hình thoi cắm cờ
        draw.polygon(s, (130, 200, 96), [(x, y - 2), (x + 12, y + 4), (x, y + 10), (x - 12, y + 4)])
        draw.polygon(s, (70, 130, 56), [(x, y - 2), (x + 12, y + 4), (x, y + 10), (x - 12, y + 4)], 1)
        draw.line(s, (250, 250, 240), (x - 1, y + 4), (x - 1, y - 11), 2)
        draw.polygon(s, (235, 70, 60), [(x, y - 11), (x + 9, y - 8), (x, y - 5)])
    elif name == "bulldoze":
        draw.rect(s, (250, 200, 50), (x - 8, y - 3, 13, 7))
        draw.rect(s, (60, 60, 60), (x - 9, y + 4, 15, 4), border_radius=2)
        draw.rect(s, (200, 200, 200), (x + 5, y - 6, 4, 13))
    elif name in CAT_ICON:
        CAT_ICON[name](s, x, y, r)


def _cat_res(s, x, y, r):
    draw.rect(s, (245, 235, 210), (x - 7, y - 2, 14, 10))
    draw.polygon(s, (210, 80, 60), [(x - 9, y - 1), (x, y - 10), (x + 9, y - 1)])
    draw.rect(s, (120, 80, 50), (x - 2, y + 3, 4, 5))


def _cat_com(s, x, y, r):
    draw.rect(s, (220, 235, 245), (x - 7, y - 10, 14, 19))
    for j in range(4):
        draw.rect(s, (70, 160, 190), (x - 5, y - 8 + j * 4, 10, 2))


def _cat_eco(s, x, y, r):
    draw.rect(s, (110, 80, 50), (x - 1, y + 2, 3, 7))
    draw.circle(s, (80, 170, 70), (x, y - 3), 8)
    draw.circle(s, (130, 210, 100), (x - 3, y - 6), 3)


def _cat_pow(s, x, y, r):
    draw.line(s, (250, 250, 250), (x, y + 9), (x, y - 3), 2)
    for k in range(3):
        a = k * 2.094 - 1.57
        draw.line(s, (250, 250, 250), (x, y - 3), (x + 9 * math.cos(a), y - 3 + 9 * math.sin(a)), 2)


def _cat_ind(s, x, y, r):
    draw.rect(s, (180, 180, 175), (x - 9, y - 1, 18, 9))
    draw.rect(s, (220, 70, 60), (x - 6, y - 10, 4, 10))
    draw.rect(s, (220, 70, 60), (x + 1, y - 8, 4, 8))
    draw.circle(s, (160, 160, 160), (x - 3, y - 13), 3)


def _cat_srv(s, x, y, r):
    for k, c in enumerate(((60, 120, 220), (250, 200, 50), (60, 170, 80))):
        draw.rect(s, c, (x - 9 + k * 6, y - 5, 5, 12), border_radius=1)


def _cat_inf(s, x, y, r):
    """Hạ tầng: giọt nước + xe buýt nhỏ."""
    draw_icon(s, "water", x - 5, y - 3, 7)
    draw.rect(s, (70, 170, 110), (x - 1, y + 1, 12, 8), border_radius=2)
    draw.rect(s, (200, 236, 250), (x + 1, y + 2, 8, 3))
    draw.circle(s, (40, 40, 44), (x + 2, y + 9), 2)
    draw.circle(s, (40, 40, 44), (x + 8, y + 9), 2)



def _cat_pub(s, x, y, r):
    """Dịch vụ công: khiên trắng có chữ thập đỏ."""
    pts = [(x - 9, y - 9), (x + 9, y - 9), (x + 9, y), (x, y + 10), (x - 9, y)]
    draw.polygon(s, (250, 250, 250), pts)
    draw.polygon(s, (60, 80, 120), pts, 1)
    draw.rect(s, (220, 50, 50), (x - 2, y - 7, 4, 12))
    draw.rect(s, (220, 50, 50), (x - 6, y - 3, 12, 4))


def _ic_happy(s, x, y, r):
    """Mặt cười (độ hài lòng)."""
    draw.circle(s, (250, 210, 60), (x, y), r)
    draw.circle(s, (180, 130, 20), (x, y), r, 1)
    draw.circle(s, (60, 50, 30), (x - r // 3, y - r // 4), max(1, r // 6))
    draw.circle(s, (60, 50, 30), (x + r // 3, y - r // 4), max(1, r // 6))
    pts = [(x + r * 0.5 * math.cos(a), y + r * 0.1 + r * 0.38 * math.sin(a))
           for a in [math.pi * (0.15 + 0.1 * i) for i in range(8)]]
    draw.lines(s, (60, 50, 30), False, pts, max(1, r // 6))


def _ic_job(s, x, y, r):
    """Cặp táp (việc làm)."""
    draw.rect(s, (150, 100, 60), (x - r, y - r // 2, 2 * r, r + 3), border_radius=2)
    draw.rect(s, (110, 70, 40), (x - r // 3, y - r // 2 - 3, 2 * r // 3, 4), 1)
    draw.line(s, (220, 180, 120), (x - r, y + 1), (x + r, y + 1), 1)


CAT_ICON = {"res": _cat_res, "com": _cat_com, "eco": _cat_eco, "pow": _cat_pow, "ind": _cat_ind, "srv": _cat_srv,
            "pub": _cat_pub, "happy": _ic_happy, "job": _ic_job,
            "inf": _cat_inf}


def draw_star(s, x, y, r, color, outline=(170, 120, 20)):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    draw.polygon(s, color, pts)
    draw.polygon(s, outline, pts, 2)


def ink(color):
    """Màu chữ trên nền sáng: trắng → chữ tối; màu cảnh báo/nhấn → cùng sắc nhưng đậm để đọc rõ."""
    r, g, b = color[:3]
    if r > 230 and g < 170:                  # đỏ / cam cảnh báo
        return (196, 52, 40)
    if min(r, g, b) >= 150:                  # trắng và các màu nhạt (vàng, xanh nhạt) → chữ tối
        return (44, 56, 48)
    return shade(color, 0.55)


def pill(s, rect, icon, value, color=(255, 255, 255), bg=(40, 60, 45), sub=None):
    """Ô chỉ số trên thanh HUD sáng: ô lõm màu sáng, bong bóng biểu tượng bóng bẩy, chữ tối."""
    rect = pygame.Rect(rect)
    rad = rect.h // 2
    draw.rect(s, (150, 166, 150), rect.move(0, 1), border_radius=rad)
    draw.rect(s, (232, 238, 228), rect, border_radius=rad)
    draw.rect(s, (214, 222, 210), pygame.Rect(rect.x, rect.y, rect.w, rect.h * 0.45), border_radius=rad)  # lõm: đỉnh tối hơn
    draw.rect(s, (160, 176, 158), rect, 1, border_radius=rad)
    cx, cy, r = rect.x + rad, rect.centery, rad + 3
    draw.circle(s, (120, 140, 120), (cx, cy + 2), r)
    draw.circle(s, (255, 255, 255), (cx, cy), r)
    draw.circle(s, (232, 240, 226), (cx, cy + 2), r - 3)
    draw.circle(s, (150, 170, 150), (cx, cy), r, 2)
    draw_icon(s, icon, cx, cy, rad - 3)
    text(s, value, (rect.x + rect.h + 6, rect.centery - (6 if sub else 0)), 24, ink(color), "midleft")
    if sub:
        text(s, sub, (rect.x + rect.h + 6, rect.centery + 9), 16, (70, 120, 70), "midleft")


def ring_timer(s, center, r, frac, label):
    x, y = center
    draw.circle(s, (40, 60, 45, 130), (x, y + 3), r + 6)
    draw.circle(s, (176, 186, 180), (x, y), r + 6)          # vành bạc
    draw.circle(s, (246, 248, 246), (x, y - 1), r + 4)
    draw.circle(s, (210, 218, 212), (x, y + 2), r + 2)
    draw.circle(s, (70, 80, 72), (x, y), r - 5)
    col = (110, 200, 70) if frac > 0.3 else (240, 170, 50) if frac > 0.12 else (230, 70, 60)
    n = max(2, int(60 * frac))
    pts = [(x, y)]
    for i in range(n + 1):
        a = -math.pi / 2 + 2 * math.pi * frac * i / n
        pts.append((x + (r + 1) * math.cos(a), y + (r + 1) * math.sin(a)))
    if frac > 0:
        draw.polygon(s, col, pts)
    draw.circle(s, (55, 62, 57), (x, y), r - 6)
    rr = pygame.Rect(0, 0, r * 1.5, r * 0.8)
    rr.center = (x, y)
    draw.rect(s, (40, 46, 42), rr, border_radius=6)
    draw.rect(s, (150, 160, 150), rr, 1, border_radius=6)
    text(s, label, (x, y + 1), 26, (255, 255, 255), "center")


def bar(s, rect, frac, color, bg=(60, 70, 62)):
    rect = pygame.Rect(rect)
    color = cb(color)
    draw.rect(s, bg, rect, border_radius=rect.h // 2)
    f = rect.copy()
    f.w = max(0, int(rect.w * max(0.0, min(1.0, frac))))
    if f.w:
        draw.rect(s, color, f, border_radius=rect.h // 2)
    draw.rect(s, (220, 225, 215), rect, 1, border_radius=rect.h // 2)


def line_chart(s, rect, series, title, markers=None, fmt="%d"):
    """series: list[(nhãn, màu, list giá trị)]; markers: list[(lượt, màu)] – điểm quyết định."""
    rect = pygame.Rect(rect)
    panel(s, rect, (255, 255, 252), 250, 10, (180, 190, 175))
    text(s, title, (rect.x + 10, rect.y + 6), 20, (40, 60, 45))
    area = pygame.Rect(rect.x + 44, rect.y + 28, rect.w - 56, rect.h - 50)
    vals = [v for _, _, d in series for v in d]
    if not vals:
        text(s, "Chưa có dữ liệu", area.center, 18, (140, 140, 140), "center")
        return
    lo, hi = min(vals + [0]), max(vals + [1])
    if hi - lo < 1e-6:
        hi = lo + 1
    n = max(len(d) for _, _, d in series)
    for k in range(5):
        yy = area.bottom - area.h * k / 4
        draw.line(s, (230, 232, 226), (area.x, yy), (area.right, yy), 1)
        text(s, fmt % (lo + (hi - lo) * k / 4), (area.x - 4, yy), 15, (120, 125, 120), "midright")
    if lo < 0 < hi:
        y0 = area.bottom - area.h * (0 - lo) / (hi - lo)
        draw.line(s, (200, 120, 110), (area.x, y0), (area.right, y0), 1)

    def px(i):
        return area.x + (area.w * i / max(1, n - 1))

    if markers:
        for t, col in markers:
            if 0 < t <= n:
                xx = px(t - 1)
                draw.line(s, col, (xx, area.y), (xx, area.bottom), 1)
                draw.circle(s, col, (int(xx), area.y), 3)
    for i, (label, col, d) in enumerate(series):
        if len(d) >= 2:
            pts = [(px(j), area.bottom - area.h * (v - lo) / (hi - lo)) for j, v in enumerate(d)]
            draw.lines(s, col, False, pts, 2)
        lx = rect.right - 10 - (len(series) - i) * 78
        draw.rect(s, col, (lx, rect.y + 10, 12, 4))
        text(s, label, (lx + 16, rect.y + 5), 16, (70, 75, 70))
    text(s, "lượt %d" % n, (area.right, area.bottom + 4), 15, (120, 125, 120), "topright")

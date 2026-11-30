"""Hướng dẫn tương tác (màn 1) và bong bóng lời khuyên của cố vấn "Cô Lá" trong PlayScene."""
import math

import pygame

from . import audio, storage, ui
from .config import SCREEN_W, SCREEN_H, CATEGORIES, TILE_W
from .gfx import draw
from .render import Renderer
from .bots import _best_lot
from .i18n import tr

LEVEL_COL = {"bad": (200, 70, 55), "warn": (225, 140, 40), "tip": (50, 150, 90)}


def draw_mascot(s, x, y, r, t=0.0):
    """Cô Lá: chiếc lá tròn có mặt cười, nhún nhẹ theo thời gian."""
    y += math.sin(t * 3) * 2
    draw.circle(s, (60, 130, 55), (x, y + 2), r)
    draw.circle(s, (104, 190, 84), (x, y), r)
    draw.circle(s, (150, 220, 120), (x - r * 0.35, y - r * 0.4), r * 0.3)
    ui.draw_leaf(s, x + r * 0.3, y - r - 2, r * 0.55, (120, 205, 90))
    blink = (t % 4) > 3.85
    for dx in (-0.35, 0.35):
        ex, ey = x + dx * r, y - r * 0.08
        if blink:
            draw.line(s, (40, 60, 40), (ex - r * 0.15, ey), (ex + r * 0.15, ey), 2)
        else:
            draw.circle(s, (255, 255, 255), (ex, ey), r * 0.2)
            draw.circle(s, (40, 50, 40), (ex + 1, ey + 1), r * 0.1)
    pts = [(x - r * 0.35 + r * 0.7 * i / 8, y + r * 0.3 + math.sin(i / 8 * math.pi) * r * 0.22) for i in range(9)]
    draw.lines(s, (50, 90, 45), False, pts, 2)
    draw.circle(s, (240, 150, 140), (x - r * 0.6, y + r * 0.22), r * 0.12)
    draw.circle(s, (240, 150, 140), (x + r * 0.6, y + r * 0.22), r * 0.12)


def draw_arrow(s, target, t, diamond=False):
    """Mũi tên nhấp nhô chỉ vào vùng `target` (pygame.Rect) + viền nhấp nháy quanh nó.
    `diamond`: viền hình thoi cho ô đất trên bản đồ isometric."""
    k = (math.sin(t * 6) + 1) / 2
    col = (255, int(200 + 40 * k), 60)
    if diamond:
        r = target.inflate(8 * k, 4 * k)
        draw.lines(s, col, True, [r.midtop, r.midright, r.midbottom, r.midleft], 3)
    else:
        draw.rect(s, col, target.inflate(10 + 6 * k, 10 + 6 * k), 3, border_radius=12)
    bob = abs(math.sin(t * 5)) * 8
    if target.centerx < 120:                    # thanh bên trái: mũi tên từ bên phải chỉ sang trái
        d, tip = (-1, 0), (target.right + 10 + bob, target.centery)
    elif target.y < 110:                         # HUD trên cùng: từ dưới chỉ lên
        d, tip = (0, -1), (target.centerx, target.bottom + 10 + bob)
    else:                                        # còn lại: từ trên chỉ xuống
        d, tip = (0, 1), (target.centerx, target.y - 10 - bob)
    px, py = -d[1], d[0]

    def at(back, side):
        return tip[0] - d[0] * back + px * side, tip[1] - d[1] * back + py * side

    for c, grow in (((90, 60, 10), 3), (col, 0)):
        draw.line(s, c, at(40 + grow, 0), at(18, 0), 6 + 2 * grow)
        draw.polygon(s, c, [at(-grow, 0), at(22 + grow, 14 + grow), at(22 + grow, -14 - grow)])


def bubble(s, rect, title, msg, color, t, size=18):
    """Khung lời thoại có Cô Lá bên trái."""
    ui.panel(s, rect, (252, 252, 246), 245, 16, color)
    draw.rect(s, color, (rect.x, rect.y, 8, rect.h), border_radius=4)
    draw_mascot(s, rect.x + 44, rect.y + 46, 24, t)
    ui.text(s, title, (rect.x + 84, rect.y + 10), 17, color)
    return ui.text_block(s, msg, (rect.x + 84, rect.y + 32), size, rect.w - 100, (45, 55, 45))


# =====================================================================================
class Tutorial:
    """Từng bước có mũi tên chỉ vào chỗ cần bấm; tự sang bước khi người chơi làm xong."""

    STEPS = [
        ("house", "Chào thị trưởng! Mình là Cô Lá. Thành phố cần dân, hãy xây một Nhà riêng nhé."),
        ("windmill", "Tuyệt! Mỗi ngôi nhà cần điện – ô tia sét trên cùng là cung/cầu điện. Hãy xây Cối xay gió."),
        ("walkway", "Đặt Đường đi dạo sát nhà: nhà bên cạnh có tiền thuê cao hơn và thêm điểm lá."),
        ("bubble", "Thời gian bắt đầu chạy! Bong bóng $ và lá sẽ nổi trên công trình – rê chuột qua (hoặc bấm) để thu thưởng."),
        ("goals", "Bảng Mục tiêu bên phải (phím G) cho biết cần gì để thắng. Khi thành phố gặp chuyện, "
                  "mình sẽ nhắc ở góc này – phím C để bật/tắt. Chúc may mắn!"),
    ]

    def __init__(self, scene):
        self.p = scene
        self.i = 0
        self.t = 0.0
        self._lot = (None, None, None)   # (kind, số công trình lúc tính, ô gợi ý)
        scene.speed = 0                  # dừng thời gian cho đến khi xây xong những thứ đầu tiên
        self.buttons = []
        self._make_buttons()

    # ---- bố cục
    def rect(self):
        return pygame.Rect(SCREEN_W - 460, SCREEN_H - 158, 450, 148)

    def _make_buttons(self):
        r = self.rect()
        B = ui.Button
        self.buttons = [B((r.x + 84, r.bottom - 42, 150, 32), "Bỏ qua hướng dẫn", self.finish, (150, 150, 145), 16)]
        kind = self.STEPS[self.i][0]
        if kind == "bubble":
            self.buttons.append(B((r.right - 124, r.bottom - 42, 110, 32), "Tiếp ›", self.next, (90, 185, 70), 18))
        elif kind == "goals":
            self.buttons.append(B((r.right - 124, r.bottom - 42, 110, 32), "Xong!", self.finish, (90, 185, 70), 20))

    # ---- tiến trình
    def next(self):
        self.i += 1
        if self.i >= len(self.STEPS):
            self.finish()
            return
        audio.play("good")
        if self.STEPS[self.i][0] == "bubble":
            self.p.speed = 1
        self._make_buttons()

    def finish(self):
        g = self.p.game
        g.profile["tutorial_done"] = True
        storage.save(g.profile)
        self.p.tutorial = None
        if not self.p.speed:
            self.p.speed = 1

    def update(self, dt):
        self.t += dt
        kind = self.STEPS[self.i][0]
        c = self.p.city
        if kind in c.B and c.count(kind) >= 1:
            self.next()
        elif kind == "bubble" and c.stats["bubbles"] >= 1:
            self.next()

    def handle(self, ev):
        for b in self.buttons:
            if b.handle(ev):
                return True
        return ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.rect().collidepoint(ev.pos)

    # ---- chỉ dẫn theo ngữ cảnh
    def _cat_of(self, kind):
        return self.p.city.B[kind]["cat"]

    def _suggest(self, kind):
        c = self.p.city
        k, n, lot = self._lot
        if k != kind or n != len(c.grid) or (lot and not c.fits(kind, *lot)):
            lot = _best_lot(c, kind)
            self._lot = (kind, len(c.grid), lot)
        return lot

    def _tile_rect(self, x, y, kind):
        p = self.p
        foot = p.city.foot(kind)
        wx, wy = Renderer.world(*Renderer.center(x, y, foot))
        z = p.r.zoom
        sx, sy = p.camx + wx * z, p.camy + wy * z
        w = TILE_W * z * (foot[0] + foot[1]) / 2
        return pygame.Rect(sx - w / 2, sy - w / 4, w, w / 2)

    def guide(self):
        """(lời nhắc thêm, vùng cần chỉ) cho bước hiện tại."""
        p = self.p
        kind = self.STEPS[self.i][0]
        if kind in p.city.B:
            name = p.city.B[kind]["name"]
            cat = self._cat_of(kind)
            if p.kind == kind:
                lot = self._suggest(kind)
                return "Bấm vào ô đất trống trên bản đồ để xây (ô được đánh dấu là chỗ tốt).", \
                    self._tile_rect(*lot, kind) if lot else None
            if p.cat == cat:
                card = next((r for r, k in p._cards() if k == kind), None)
                return "Bấm thẻ %s ở dưới." % name, card
            idx = [cid for cid, _ in CATEGORIES].index(cat)
            btn = dict(p.cat_buttons)[cat]
            return "Mở nhóm %s ở thanh bên trái (phím %d)." % (CATEGORIES[idx][1], idx + 1), btn.rect
        if kind == "bubble":
            rects = [r for r, b in p.r.bubble_rects if b.bubble]
            return ("" if rects else "Chờ một chút để bong bóng xuất hiện…"), (rects[0] if rects else None)
        if kind == "goals":
            return "", pygame.Rect(SCREEN_W - 230, 172, 216, 66)
        return "", None

    def draw(self, s):
        extra, target = self.guide()
        if target is not None:
            draw_arrow(s, pygame.Rect(target), self.t, diamond=self.p.kind == self.STEPS[self.i][0])
        r = self.rect()
        msg = tr(self.STEPS[self.i][1]) + ((" " + tr(extra)) if extra else "")     # dịch từng đoạn trước khi ghép
        bubble(s, r, "Cô Lá hướng dẫn  •  bước %d/%d" % (self.i + 1, len(self.STEPS)), msg, (60, 150, 80), self.t, 17)
        for b in self.buttons:
            b.draw(s)


# =====================================================================================
class AdvisorBubble:
    """Hiện lời khuyên của cố vấn ở góc dưới bên phải trong vài giây."""
    TTL = 10.0

    def __init__(self):
        self.item = None
        self.ttl = 0.0
        self.t = 0.0

    def show(self, item):
        self.item, self.ttl = item, self.TTL
        audio.play("event" if item[1] == "bad" else "click")

    def hide(self):
        self.item = None

    def update(self, dt):
        self.t += dt
        if self.item:
            self.ttl -= dt
            if self.ttl <= 0:
                self.item = None

    def rect(self):
        if not self.item:
            return None
        lines = len(ui.wrap(self.item[2], 17, 450 - 100))
        h = max(84, 46 + lines * 21)
        return pygame.Rect(SCREEN_W - 460, SCREEN_H - h - 10, 450, h)

    def handle(self, ev, on_target):
        """Bấm vào khung: chọn công trình liên quan (nếu có) rồi ẩn đi."""
        r = self.rect()
        if r and ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and r.collidepoint(ev.pos):
            if self.item[3] is not None:
                on_target(self.item[3])
            self.item = None
            return True
        return False

    def draw(self, s):
        r = self.rect()
        if not r:
            return
        aid, level, msg, b = self.item
        title = {"bad": "Cô Lá cảnh báo!", "warn": "Cô Lá nhắc", "tip": "Cô Lá gợi ý"}[level]
        bubble(s, r, title, msg, LEVEL_COL[level], self.t, 17)
        hint = "bấm để xem công trình" if b is not None else "bấm để đóng"
        ui.text(s, hint + "  •  C: tắt cố vấn", (r.right - 12, r.y + 11), 14, (140, 145, 140), "topright")
        # thanh thời gian còn lại
        draw.rect(s, LEVEL_COL[level], (r.x + 84, r.bottom - 6, (r.w - 100) * max(0, self.ttl / self.TTL), 3))

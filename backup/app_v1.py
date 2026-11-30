"""Các màn hình (scene) của game: Menu, Chọn màn, Chơi, Tổng kết, Thành tựu, Bảng xếp hạng."""
import math

import pygame

from . import storage, achievements as ACH, perks as PERKS
from .config import SCREEN_W, SCREEN_H, CATEGORIES, load_balance
from .city import City
from .levels import LEVELS, PHASES
from .render import Renderer, SpriteBook, ANCHOR, LAND_LOOK, shade
from .policies import DESCRIPTIONS as POLICY_DESC
from .events import INFO as EVENT_INFO
from .bots import BalancedBot
from . import ui

POLICY_IDS = ["carbon_tax", "ebus", "reforest", "pause_factory"]


class Game:
    def __init__(self, screen):
        self.screen = screen
        self.bal = load_balance()
        self.profile = storage.load()
        self.scene = None
        self.running = True
        self.unlock_all = False
        self.book = SpriteBook()
        self.goto(MenuScene(self))

    def goto(self, scene):
        self.scene = scene

    def stars_missing(self, n):
        """Số sao còn thiếu để vào màn n. Tính trên sao đã kiếm, không trừ sao đã tiêu."""
        return max(0, LEVELS[n - 1]["stars_req"] - storage.total_stars(self.profile))

    def level_unlocked(self, n):
        levels = self.profile["levels"]
        if self.unlock_all or n == 1 or str(n) in levels:
            return True
        return str(n - 1) in levels and not self.stars_missing(n)

    def frame(self, dt):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                self.running = False
            else:
                self.scene.handle(ev)
        self.scene.update(dt)
        self.scene.draw(self.screen)


# =====================================================================================
class Scene:
    def __init__(self, game):
        self.game = game
        self.buttons = []

    def handle(self, ev):
        for b in list(self.buttons):
            if b.handle(ev):
                return True
        return False

    def update(self, dt):
        pass

    def draw(self, s):
        for b in self.buttons:
            b.draw(s)


def title_banner(s, msg, y, size=64):
    ui.text(s, msg, (SCREEN_W // 2 + 2, y + 4), size, (30, 70, 30), "center")
    ui.text(s, msg, (SCREEN_W // 2, y), size, (255, 255, 255), "center", shadow=(60, 120, 50))


class BackdropCity:
    """Thành phố tự xây (bot) làm nền cho menu."""

    def __init__(self, game):
        L = dict(LEVELS[33])
        L["turns"] = 999
        self.city = City(game.bal, L)
        bot = BalancedBot(3, 0.9)
        for _ in range(30):
            bot.act(self.city)
            self.city.step()
            self.city.finished = None
        self.city.co2 = 0
        self.city.recompute()
        self.r = Renderer(self.city)
        self.t = 0.0

    def draw(self, s, dt):
        self.t += dt
        self.r.update(dt)
        n = self.city.size
        cx, cy = Renderer.world(n / 2, n / 2)
        s.fill(self.r.backdrop)
        self.r.draw(s, SCREEN_W // 2 - cx + math.sin(self.t * 0.1) * 120, SCREEN_H // 2 - cy + 40)
        shade_s = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        shade_s.fill((20, 40, 20, 90))
        s.blit(shade_s, (0, 0))


# =====================================================================================
class MenuScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        if not hasattr(game, "backdrop"):
            game.backdrop = BackdropCity(game)
        self.editing = False
        self.dt = 0
        cx = SCREEN_W // 2
        self.name_rect = pygame.Rect(cx - 160, 300, 320, 44)
        B = ui.Button
        self.buttons = [
            B((cx - 130, 356, 260, 50), "Chơi", lambda: game.goto(LevelSelectScene(game)), (90, 185, 70), 34),
            B((cx - 130, 414, 260, 42), "Nâng cấp", lambda: game.goto(UpgradeScene(game)), (60, 165, 150), 28),
            B((cx - 130, 464, 260, 42), "Thành tựu", lambda: game.goto(AchievementScene(game)), (230, 160, 50), 28),
            B((cx - 130, 514, 260, 42), "Bảng xếp hạng", lambda: game.goto(LeaderboardScene(game)), (70, 150, 220), 28),
            B((cx - 130, 564, 260, 42), "Hướng dẫn", lambda: game.goto(HelpScene(game)), (150, 120, 200), 28),
        ]

    def handle(self, ev):
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            was = self.editing
            self.editing = self.name_rect.collidepoint(ev.pos)
            if self.editing and not was:
                pygame.key.start_text_input()
            elif was and not self.editing:
                self._commit()
        if self.editing:
            if ev.type == pygame.TEXTINPUT:
                if len(self.game.profile["name"]) < 18:
                    self.game.profile["name"] += ev.text
                return True
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_BACKSPACE:
                    self.game.profile["name"] = self.game.profile["name"][:-1]
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                    self.editing = False
                    self._commit()
                return True
        return super().handle(ev)

    def _commit(self):
        if not self.game.profile["name"].strip():
            self.game.profile["name"] = "Thị trưởng"
        storage.save(self.game.profile)
        pygame.key.stop_text_input()

    def update(self, dt):
        self.dt = dt

    def draw(self, s):
        self.game.backdrop.draw(s, self.dt)
        ui.panel(s, pygame.Rect(SCREEN_W // 2 - 260, 60, 520, 560), (240, 248, 235), 225, 22, (90, 150, 80))
        title_banner(s, "GREEN CITY", 125, 84)
        ui.text(s, "Quản lý & quy hoạch đô thị xanh bền vững – Nhóm 10", (SCREEN_W // 2, 178), 24, (50, 90, 50), "center")
        st = storage.total_stars(self.game.profile)
        ui.draw_icon(s, "star", SCREEN_W // 2 - 70, 222, 13)
        ui.text(s, "%d / 144 sao   •   %d / 25 thành tựu" % (st, len(self.game.profile["achievements"])),
                (SCREEN_W // 2 - 50, 222), 22, (70, 80, 70), "midleft")
        ui.text(s, "Tên thị trưởng (bấm để sửa):", (SCREEN_W // 2, 285), 20, (80, 90, 80), "center")
        ui.rrect(s, self.name_rect, (255, 255, 255), 10, 2, (80, 160, 70) if self.editing else (160, 170, 160))
        nm = self.game.profile["name"] + ("|" if self.editing and pygame.time.get_ticks() // 400 % 2 else "")
        ui.text(s, nm, self.name_rect.center, 28, (40, 50, 40), "center")
        super().draw(s)


# =====================================================================================
class LevelSelectScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.dt = 0
        self.buttons = [ui.Button((20, 16, 110, 40), "‹ Menu", lambda: game.goto(MenuScene(game)), (120, 130, 120), 24)]
        self.cells = []
        x0, y0, w, h, gap = 92, 150, 82, 80, 10
        for n in range(1, 49):
            i = n - 1
            col, row = i % 12, i // 12
            self.cells.append((pygame.Rect(x0 + col * (w + gap), y0 + row * (h + 26), w, h), n))
        self.hover = None

    def handle(self, ev):
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_u:
            self.game.unlock_all = not self.game.unlock_all
        if ev.type == pygame.MOUSEMOTION:
            self.hover = next((n for r, n in self.cells if r.collidepoint(ev.pos)), None)
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for r, n in self.cells:
                if r.collidepoint(ev.pos) and self.game.level_unlocked(n):
                    self.game.goto(PlayScene(self.game, LEVELS[n - 1]))
                    return True
        return super().handle(ev)

    def update(self, dt):
        self.dt = dt

    def draw(self, s):
        self.game.backdrop.draw(s, self.dt)
        ui.panel(s, pygame.Rect(60, 70, SCREEN_W - 120, 560), (240, 248, 235), 230, 20, (90, 150, 80))
        title_banner(s, "Chọn màn chơi", 106, 54)
        ui.draw_star(s, SCREEN_W - 190, 110, 12, (255, 210, 40), (170, 120, 20))
        ui.text(s, "%d / 144" % storage.total_stars(self.game.profile), (SCREEN_W - 172, 110), 26, (70, 80, 70), "midleft")
        phase_col = {1: (100, 190, 80), 2: (230, 160, 60), 3: (90, 150, 220)}
        for r, n in self.cells:
            L = LEVELS[n - 1]
            unlocked = self.game.level_unlocked(n)
            rec = self.game.profile["levels"].get(str(n))
            c = phase_col[L["phase"]] if unlocked else (170, 170, 165)
            ui.glossy(s, r, c, 12)
            ui.text(s, str(n), (r.centerx, r.y + 30), 38, (255, 255, 255), "center", shadow=shade(c, 0.5))
            look = LAND_LOOK[L["land"]]
            pygame.draw.circle(s, look["water"] or look["grass"], (r.x + 14, r.y + 14), 7)
            pygame.draw.circle(s, (255, 255, 255), (r.x + 14, r.y + 14), 7, 2)
            if not unlocked and self.game.stars_missing(n):
                ui.text(s, "Cần %d ★" % L["stars_req"], (r.centerx, r.bottom - 14), 19, (255, 235, 130), "center",
                        shadow=(90, 90, 90))
            else:
                for k in range(3):
                    got = rec and rec["stars"] > k
                    ui.draw_star(s, r.centerx - 20 + k * 20, r.bottom - 14, 8,
                                 (255, 215, 40) if got else (255, 255, 255), (150, 110, 20) if got else (150, 150, 150))
            if not unlocked:
                pygame.draw.rect(s, (90, 90, 90), (r.right - 22, r.y + 6, 14, 11), border_radius=2)
                pygame.draw.circle(s, (90, 90, 90), (r.right - 15, r.y + 6), 5, 2)
        ty = 560
        for ph, c in phase_col.items():
            x = 110 + (ph - 1) * 380
            pygame.draw.rect(s, c, (x, ty, 18, 18), border_radius=4)
            rng = {1: "1–12", 2: "13–28", 3: "29–48"}[ph]
            ui.text(s, "%s: %s" % (rng, PHASES[ph]), (x + 26, ty + 9), 20, (60, 70, 60), "midleft")
        if self.hover:
            L = LEVELS[self.hover - 1]
            tip = "Màn %d – %d lượt – Mục tiêu: %s" % (self.hover, L["turns"], "; ".join(g[3] for g in L["goals"]))
            ui.text(s, tip, (SCREEN_W // 2, 608), 19, (40, 60, 40), "center")
            land = self.game.bal["lands"][L["land"]]
            lack = self.game.stars_missing(self.hover)
            need = " – còn thiếu %d sao để đến vùng này" % lack if lack and not self.game.level_unlocked(self.hover) else ""
            ui.text(s, "%s: %s%s" % (land["name"], land["desc"], need), (SCREEN_W // 2, 588), 19, (30, 110, 120), "center")
        ui.text(s, "Phím U: mở khóa tất cả màn (chế độ demo)%s" % (" – ĐANG BẬT" if self.game.unlock_all else ""),
                (SCREEN_W // 2, 650), 18, (255, 255, 255), "center", shadow=(0, 0, 0))
        super().draw(s)


# =====================================================================================
class PlayScene(Scene):
    SPEEDS = [0, 1, 2, 4]

    def __init__(self, game, level):
        super().__init__(game)
        self.level = level
        self.city = City(game.bal, level, perks=game.profile.get("perks"))
        self.r = Renderer(self.city)
        n = level["size"]
        wx, wy = Renderer.world((n - 1) / 2, (n - 1) / 2)
        self.camx, self.camy = SCREEN_W // 2 - wx + 30, SCREEN_H // 2 - wy + 10
        self.turn_s = game.bal["turn_seconds"]
        self.acc = 0.0
        self.speed = 1
        self.elapsed = 0.0
        self.cat = "res"
        self.kind = None          # loại công trình đang đặt
        self.bulldoze = False
        self.selected = None
        self.hover_tile = None
        self.overlay = "intro"    # intro | policy | dash | goals | menu | event | None
        self.toasts = []
        self.drag = None
        self.mouse = (0, 0)
        self.event_popup = None
        self.combo, self.combo_t = 0, 0.0   # thu bong bóng liên tiếp
        self.cards = []
        self._build_ui()

    # ------------------------------------------------------------------ UI cố định
    def _build_ui(self):
        B = ui.Button
        self.buttons = []
        self.btn_menu = B((10, 8, 92, 38), "Menu", lambda: self._open("menu"), (90, 185, 70), 26)
        self.cat_buttons = []
        for i, (cid, name) in enumerate(CATEGORIES):
            b = B((10, 108 + i * 64, 58, 58), "", lambda c=cid: self._set_cat(c), (80, 150, 200), icon=cid, tip=name)
            self.cat_buttons.append((cid, b))
        y = SCREEN_H - 66
        self.round_buttons = [
            B((10, y - 128, 58, 58), "", lambda: self._open("policy"), (240, 170, 50), icon="policy", tip="Chính sách (P)"),
            B((10, y - 64, 58, 58), "", lambda: self._open("dash"), (90, 150, 220), icon="chart", tip="Dashboard (TAB)"),
            B((10, y, 58, 58), "", lambda: self._toggle_bulldoze(), (220, 90, 70), icon="bulldoze", tip="Phá bỏ (X)"),
        ]
        sx = SCREEN_W - 230
        self.speed_buttons = []
        for i, (sp, ic) in enumerate(((0, "pause"), (1, "play"), (2, "next"), (4, "next"))):
            b = B((sx + i * 44, 92, 40, 34), "" if sp in (0, 1) else "", lambda v=sp: self._set_speed(v),
                  (110, 120, 112), icon=ic)
            self.speed_buttons.append((sp, b))
        self.btn_step = B((sx, 132, 216, 32), "Lượt tiếp ▸", self._step_now, (90, 185, 70), 22)

    def _all_buttons(self):
        bl = [self.btn_menu] + [b for _, b in self.cat_buttons] + self.round_buttons + \
             [b for _, b in self.speed_buttons] + [self.btn_step]
        return bl

    def _set_cat(self, c):
        self.cat = None if self.cat == c else c
        self.kind = None

    def _toggle_bulldoze(self):
        self.bulldoze = not self.bulldoze
        self.kind = None
        self.selected = None

    def _set_speed(self, v):
        self.speed = v

    def _open(self, name):
        self.overlay = None if self.overlay == name else name
        self.kind = None

    def _step_now(self):
        self._advance()

    def toast(self, msg, color=(40, 60, 45), ttl=3.5):
        self.toasts.append([msg, color, ttl])
        self.toasts = self.toasts[-5:]

    # ------------------------------------------------------------------ vòng lượt
    def _advance(self):
        c = self.city
        if c.finished or c.events.pending_decision:
            return
        c.step()
        for kind, m in c.messages:
            if kind == "event":
                title, desc = EVENT_INFO[m]
                if m == "leak":
                    self.overlay = "event"
                else:
                    good = m in ("greentech", "festival")
                    self.toast(title + " " + desc, (40, 120, 50) if good else (190, 70, 50), 5)
            else:
                self.toast(m, (60, 110, 160))
        c.messages.clear()
        for aid in ACH.check(c, self.game.profile):
            self.toast("Thành tựu mới: " + ACH.BY_ID[aid][1], (180, 130, 20), 5)
            storage.save(self.game.profile)
        if c.finished:
            won = c.finished == "win"
            new = ACH.check(c, self.game.profile, won)
            rec = storage.record_result(self.game.profile, c, self.elapsed)
            new += ACH.check(c, self.game.profile, won)  # thành tựu phụ thuộc tổng sao/màn đã qua
            storage.save(self.game.profile)
            storage.api_submit(rec, self.game.profile["achievements"])
            self.game.goto(SummaryScene(self.game, c, self.elapsed, new, self))

    def update(self, dt):
        self.r.update(dt)
        for t in self.toasts:
            t[2] -= dt
        self.toasts = [t for t in self.toasts if t[2] > 0]
        self.combo_t = max(0.0, self.combo_t - dt)
        if not self.combo_t:
            self.combo = 0
        keys = pygame.key.get_pressed()
        v = 500 * dt
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.camx += v
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.camx -= v
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.camy += v
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.camy -= v
        if self.overlay in ("intro", "menu", "event") or self.city.finished:
            return
        self.elapsed += dt * (1 if self.speed else 0)
        self.acc += dt * self.speed
        if self.acc >= self.turn_s:
            self.acc -= self.turn_s
            self._advance()

    # ------------------------------------------------------------------ input
    def handle(self, ev):
        c = self.city
        if ev.type == pygame.MOUSEMOTION:
            self.mouse = ev.pos
            if self.drag:
                self.camx += ev.rel[0]
                self.camy += ev.rel[1]
            self.hover_tile = self.r.screen_to_tile(ev.pos[0], ev.pos[1], self.camx, self.camy)
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                if self.kind or self.bulldoze or self.selected:
                    self.kind, self.bulldoze, self.selected = None, False, None
                else:
                    self._open("menu")
                return True
            if self.overlay in ("intro",) and ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.overlay = None
                return True
            if ev.key == pygame.K_SPACE:
                self.speed = 0 if self.speed else 1
            elif ev.key == pygame.K_n:
                self._advance()
            elif ev.key == pygame.K_p:
                self._open("policy")
            elif ev.key == pygame.K_TAB:
                self._open("dash")
            elif ev.key == pygame.K_g:
                self._open("goals")
            elif ev.key == pygame.K_x:
                self._toggle_bulldoze()
            elif pygame.K_1 <= ev.key <= pygame.K_6:
                self._set_cat(CATEGORIES[ev.key - pygame.K_1][0])
        if ev.type == pygame.MOUSEBUTTONUP and ev.button in (2, 3):
            if self.drag and self.drag[1] < 6:
                self.kind, self.bulldoze, self.selected = None, False, None
            self.drag = None
        if ev.type == pygame.MOUSEMOTION and self.drag:
            self.drag[1] += abs(ev.rel[0]) + abs(ev.rel[1])

        # overlay (modal) nhận input trước
        if self.overlay:
            if self._overlay_handle(ev):
                return True
            if self.overlay in ("intro", "menu", "event"):
                return True
        for b in self._all_buttons():
            if b.handle(ev):
                return True
        for b in self.buttons:  # nút trong panel thông tin
            if b.handle(ev):
                return True
        if ev.type == pygame.MOUSEBUTTONDOWN:
            if ev.button in (2, 3):
                self.drag = [ev.pos, 0]
                return True
            if ev.button == 1:
                if self.cat and self._click_cards(ev.pos):
                    return True
                if self._panel_rect().collidepoint(ev.pos) and self.selected:
                    return True
                # bong bóng
                for rect, b in reversed(self.r.bubble_rects):
                    if rect.collidepoint(ev.pos) and b.bubble:
                        self._collect_bubble(b)
                        return True
                t = self.hover_tile
                if not t:
                    return False
                if self.kind:
                    ok, why = c.place(self.kind, *t)
                    if not ok:
                        self.toast(why, (190, 70, 50), 2)
                    else:
                        ACH.check(c, self.game.profile)
                    if ok and c.money < c.cost_of(self.kind):
                        self.kind = None
                    return True
                b = c.grid.get(t)
                if self.bulldoze:
                    if b:
                        c.demolish(b)
                        self.toast("Đã phá bỏ " + c.B[b.kind]["name"], (120, 90, 60), 2)
                    return True
                self.selected = b
                self._build_info_buttons()
                return True
        if ev.type == pygame.MOUSEWHEEL and self.cat:
            pass
        return False

    def _collect_bubble(self, b):
        """Thu liên tiếp trong khoảng thời gian ngắn thì mỗi bong bóng sau được thưởng thêm."""
        E = self.game.bal["economy"]
        self.combo = min(self.combo + 1, E["combo_max"])
        self.combo_t = E["combo_window"]
        kind = b.bubble[0]
        v = self.city.collect(b, E["combo_step"] * (self.combo - 1))
        msg = ("+$%d" if kind == "money" else "+%d lá xanh") % v
        if self.combo > 1:
            msg += "  •  Liên hoàn x%d" % self.combo
        self.toast(msg, (40, 120, 50), 1.5)

    def _overlay_handle(self, ev):
        for b in self.overlay_buttons():
            if b.handle(ev):
                return True
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.overlay in ("policy", "dash", "goals"):
            if not self._overlay_rect().collidepoint(ev.pos):
                self.overlay = None
            return True
        return False

    # ------------------------------------------------------------------ thẻ xây dựng (dưới đáy)
    def _cards(self):
        kinds = [k for k, d in self.city.B.items() if d["cat"] == self.cat]
        out = []
        x = 84
        for k in kinds:
            out.append((pygame.Rect(x, SCREEN_H - 136, 128, 128), k))
            x += 136
        return out

    def _click_cards(self, pos):
        for r, k in self._cards():
            if r.collidepoint(pos):
                if not self.city.unlocked(k):
                    self.toast("Chưa mở khóa ở màn này", (150, 100, 60), 2)
                else:
                    self.kind = None if self.kind == k else k
                    self.bulldoze = False
                    self.selected = None
                return True
        return False

    # ------------------------------------------------------------------ panel thông tin công trình
    def _panel_rect(self):
        return pygame.Rect(SCREEN_W - 290, 176, 280, 360)

    def _build_info_buttons(self):
        self.buttons = []
        b = self.selected
        if not b:
            return
        c = self.city
        pr = self._panel_rect()
        u = c.upgrade_cost(b)
        if u:
            cost, leaf, name = u
            bt = ui.Button((pr.x + 14, pr.bottom - 92, pr.w - 28, 36), "Nâng cấp → %s" % name, self._do_upgrade,
                           (90, 185, 70), 20)
            bt.enabled = c.money >= cost and c.leaf >= leaf
            self.buttons.append(bt)
        self.buttons.append(ui.Button((pr.x + 14, pr.bottom - 50, pr.w - 28, 36),
                                      "Phá bỏ (hoàn %d$)" % (c.B[b.kind]["cost"] * c.E["demolish_refund"]),
                                      self._do_demolish, (210, 90, 70), 20))

    def _do_upgrade(self):
        ok, why = self.city.upgrade(self.selected)
        self.toast("Đã nâng cấp!" if ok else why, (40, 120, 50) if ok else (190, 70, 50), 2)
        ACH.check(self.city, self.game.profile)
        self._build_info_buttons()

    def _do_demolish(self):
        self.city.demolish(self.selected)
        self.selected = None
        self.buttons = []

    # ------------------------------------------------------------------ overlay
    def _overlay_rect(self):
        if self.overlay == "dash":
            return pygame.Rect(80, 60, SCREEN_W - 160, SCREEN_H - 100)
        if self.overlay == "policy":
            return pygame.Rect(SCREEN_W // 2 - 330, 96, 660, 510)
        if self.overlay == "goals":
            return pygame.Rect(SCREEN_W // 2 - 300, 120, 600, 370)
        if self.overlay == "intro":
            return pygame.Rect(SCREEN_W // 2 - 300, 90, 600, 510)
        return pygame.Rect(SCREEN_W // 2 - 280, 130, 560, 420)

    def overlay_buttons(self):
        if not hasattr(self, "_ob_cache") or self._ob_cache[0] != (self.overlay, self.city.turn, self.city.money // 50):
            self._ob_cache = ((self.overlay, self.city.turn, self.city.money // 50), self._make_overlay_buttons())
        return self._ob_cache[1]

    def _make_overlay_buttons(self):
        r = self._overlay_rect()
        B = ui.Button
        g = self.game
        if self.overlay == "intro":
            return [B((r.centerx - 100, r.bottom - 64, 200, 46), "Bắt đầu!", self._close, (90, 185, 70), 30)]
        if self.overlay == "menu":
            y = r.y + 110
            return [B((r.centerx - 140, y, 280, 46), "Tiếp tục", self._close, (90, 185, 70), 28),
                    B((r.centerx - 140, y + 58, 280, 46), "Chơi lại màn này",
                      lambda: g.goto(PlayScene(g, self.level)), (230, 160, 50), 26),
                    B((r.centerx - 140, y + 116, 280, 46), "Chọn màn khác",
                      lambda: g.goto(LevelSelectScene(g)), (70, 150, 220), 26),
                    B((r.centerx - 140, y + 174, 280, 46), "Về menu chính",
                      lambda: g.goto(MenuScene(g)), (150, 150, 150), 26)]
        if self.overlay == "event":
            d = self.city.events.pending_decision
            if not d:
                return [B((r.centerx - 80, r.bottom - 64, 160, 44), "Đóng", self._close, (90, 185, 70), 26)]
            pay = B((r.x + 40, r.bottom - 70, 230, 48), "Chi $%d xử lý ngay" % d["cost"],
                    lambda: self._resolve(True), (90, 185, 70), 24)
            pay.enabled = self.city.money >= d["cost"]
            return [pay, B((r.right - 270, r.bottom - 70, 230, 48), "Bỏ qua (mất điểm lá)",
                           lambda: self._resolve(False), (210, 90, 70), 24)]
        if self.overlay == "policy":
            out = []
            for i, pid in enumerate(POLICY_IDS):
                cfg = g.bal["policies"][pid]
                on = self.city.policies.is_on(pid)
                lbl = ("Thêm ($%d)" % cfg["cost"]) if pid == "reforest" else \
                    ("Tắt" if on else ("Bật" + (" ($%d)" % cfg["cost"] if cfg["cost"] else "")))
                b = B((r.right - 220, r.y + 70 + i * 96, 190, 40), lbl, lambda p=pid: self._policy(p),
                      (210, 90, 70) if on and pid != "reforest" else (90, 185, 70), 21)
                b.enabled = self.city.unlocked("policy:" + pid)
                out.append(b)
            out.append(B((r.centerx - 70, r.bottom - 52, 140, 38), "Đóng", self._close, (120, 130, 120), 24))
            return out
        if self.overlay in ("dash", "goals"):
            return [B((r.right - 120, r.y + 12, 104, 34), "Đóng", self._close, (120, 130, 120), 22)]
        return []

    def _close(self):
        self.overlay = None
        self._ob_cache = (None, None)

    def _resolve(self, pay):
        self.city.events.resolve(self.city, pay)
        self.city.recompute()
        ACH.check(self.city, self.game.profile)
        self._close()

    def _policy(self, pid):
        ok, why = self.city.toggle_policy(pid)
        if not ok:
            self.toast(why, (190, 70, 50), 2)
        else:
            ACH.check(self.city, self.game.profile)
        self._ob_cache = (None, None)

    # ------------------------------------------------------------------ vẽ
    def draw(self, s):
        c = self.city
        s.fill(self.r.backdrop)
        hover = ghost = aura = None
        t = self.hover_tile
        over_ui = self._over_ui(self.mouse)
        if t and not over_ui and not self.overlay:
            if self.kind:
                ok, _ = c.can_place(self.kind, *t)
                hover = (t[0], t[1], ok)
                if 0 <= t[0] < c.size and 0 <= t[1] < c.size and t not in c.roads and t not in c.grid:
                    ghost = (t[0], t[1], self.kind)
                a = c.B[self.kind].get("aura")
                if a:
                    aura = (t[0], t[1], a["radius"], a["eco"] >= 0)
            elif self.bulldoze:
                hover = (t[0], t[1], t in c.grid)
            elif t in c.grid:
                hover = (t[0], t[1], True)
        self.r.draw(s, self.camx, self.camy, hover, ghost, self.selected, aura)
        self._draw_hud(s)
        self._draw_left(s)
        if self.cat:
            self._draw_cards(s)
        if self.selected and self.selected.kind in c.B and (self.selected.x, self.selected.y) in c.grid:
            self._draw_info(s)
            for b in self.buttons:
                b.draw(s)
        if self.kind:
            self._draw_place_tip(s)
        self._draw_toasts(s)
        if self.overlay:
            dim = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            dim.fill((0, 0, 0, 110))
            s.blit(dim, (0, 0))
            getattr(self, "_ov_" + self.overlay)(s, self._overlay_rect())
            for b in self.overlay_buttons():
                b.draw(s)

    def _over_ui(self, pos):
        x, y = pos
        if y < 170 and (x > SCREEN_W - 240 or y < 80):
            return True
        if x < 76:
            return True
        if self.cat and y > SCREEN_H - 140 and x < 84 + 136 * 3:
            return True
        if self.selected and self._panel_rect().collidepoint(pos):
            return True
        return False

    def _draw_hud(self, s):
        c = self.city
        bar = pygame.Surface((SCREEN_W, 54), pygame.SRCALPHA)
        bar.fill((20, 40, 25, 120))
        s.blit(bar, (0, 0))
        self.btn_menu.draw(s)
        eco_neg = c.eco < 0
        ui.pill(s, (112, 10, 140, 34), "leaf_red" if eco_neg else "leaf", "%+d" % c.eco,
                (255, 120, 110) if eco_neg else (255, 255, 255), (120, 40, 35) if eco_neg else (40, 70, 45))
        ui.pill(s, (264, 10, 132, 34), "people", "%d" % c.pop)
        pc = (255, 255, 255) if c.supply >= c.demand else (255, 130, 110)
        ui.pill(s, (406, 10, 146, 34), "power", "%d/%d" % (c.supply, c.demand), pc)
        d, tot = c.goals_done()
        ui.pill(s, (562, 10, 110, 34), "goal", "%d/%d" % (d, tot), (255, 255, 120) if d == tot else (255, 255, 255))
        ui.pill(s, (682, 10, 120, 34), "leaf", "%d" % c.leaf, (200, 255, 180))
        ui.pill(s, (812, 10, 210, 34), "money", "%d" % c.money, (255, 245, 180))
        ui.text(s, "%+d/lượt" % c.net_income, (1012, 27), 20, (180, 255, 160) if c.net_income >= 0 else (255, 140, 120), "midright")
        # dòng phụ: AQI, CO₂, rác, năng lượng
        y2 = 60
        ui.panel(s, pygame.Rect(112, y2, 580, 30), (30, 45, 34), 170, 12, (100, 130, 100))
        aqi_col = (110, 200, 70) if c.aqi < 50 else (240, 200, 50) if c.aqi < 100 else (240, 140, 50) if c.aqi < 150 else (220, 60, 50)
        ui.text(s, "AQI", (122, y2 + 15), 18, (230, 230, 230), "midleft")
        ui.bar(s, (154, y2 + 9, 110, 12), c.aqi / 300.0, aqi_col)
        ui.text(s, "%d" % c.aqi, (270, y2 + 15), 18, aqi_col, "midleft")
        ui.draw_icon(s, "co2", 318, y2 + 15, 10)
        ui.text(s, "%d (+%.0f/-%.0f)" % (c.co2, c.emissions, c.absorb), (334, y2 + 15), 17, (230, 230, 230), "midleft")
        ui.draw_icon(s, "trash", 470, y2 + 15, 10)
        wc = (230, 230, 230) if c.waste_gen <= c.waste_proc else (255, 160, 120)
        ui.text(s, "%d (+%.0f/-%.0f)" % (c.waste, c.waste_gen, c.waste_proc), (484, y2 + 15), 17, wc, "midleft")
        ui.text(s, "Vui %d%%" % (c.happy * 100), (620, y2 + 15), 17, (230, 230, 230), "midleft")
        # sự kiện đang diễn ra
        x = 704
        for eid, left in c.events.active.items():
            title = EVENT_INFO[eid][0]
            good = eid in ("greentech", "festival")
            w = ui.font(18).size(title)[0] + 46
            ui.rrect(s, pygame.Rect(x, y2 + 2, w, 26), (50, 140, 60) if good else (190, 70, 50), 12)
            ui.text(s, "%s (%d)" % (title, left), (x + 10, y2 + 15), 18, (255, 255, 255), "midleft")
            x += w + 6
        # đồng hồ đếm ngược
        left_turns = max(0, c.level["turns"] - c.turn)
        secs = int(left_turns * self.turn_s - self.acc)
        frac = (left_turns - self.acc / self.turn_s) / c.level["turns"]
        ui.ring_timer(s, (SCREEN_W - 46, 44), 36, max(0, frac), "%02d:%02d" % (max(0, secs) // 60, max(0, secs) % 60))
        ui.text(s, "Màn %d • Lượt %d/%d" % (c.level["id"], c.turn, c.level["turns"]), (SCREEN_W - 96, 20), 20,
                (255, 255, 255), "midright", shadow=(0, 0, 0))
        ui.text(s, "★★ nếu xong trước lượt %d" % c.level["star_turns"], (SCREEN_W - 96, 40), 16,
                (255, 240, 170), "midright", shadow=(0, 0, 0))
        for sp, b in self.speed_buttons:
            b.active = self.speed == sp
            b.draw(s)
            if sp in (2, 4):
                ui.text(s, "x%d" % sp, (b.rect.right - 3, b.rect.bottom - 2), 15, (255, 255, 200), "bottomright")
        self.btn_step.draw(s)
        # mục tiêu thu gọn
        gy = 172
        ui.panel(s, pygame.Rect(SCREEN_W - 230, gy, 216, 22 + 22 * tot), (30, 45, 34), 170, 10, (100, 130, 100))
        ui.text(s, "Mục tiêu (G)", (SCREEN_W - 220, gy + 4), 18, (255, 240, 170))
        if not self.selected:
            for i, (label, ok, v, val, op) in enumerate(c.goal_status()):
                col = (150, 240, 120) if ok else (235, 235, 235)
                ui.text(s, ("✓ " if ok else "• ") + label, (SCREEN_W - 220, gy + 24 + i * 22), 17, col)

    def _draw_left(self, s):
        for cid, b in self.cat_buttons:
            b.active = self.cat == cid
            b.draw(s)
        for i, b in enumerate(self.round_buttons):
            b.active = (i == 2 and self.bulldoze)
            b.draw(s)
        for cid, b in self.cat_buttons + [(None, x) for x in self.round_buttons]:
            if b.rect.collidepoint(self.mouse):
                ui.rrect(s, pygame.Rect(b.rect.right + 6, b.rect.y + 16, ui.font(20).size(b.tip)[0] + 16, 26), (30, 40, 32), 8)
                ui.text(s, b.tip, (b.rect.right + 14, b.rect.y + 29), 20, (255, 255, 255), "midleft")

    def _draw_cards(self, s):
        c = self.city
        for r, k in self._cards():
            d = c.B[k]
            unlocked = c.unlocked(k)
            sel = self.kind == k
            pygame.draw.rect(s, (60, 70, 62), r.move(0, 3), border_radius=12)
            ui.rrect(s, r, (255, 255, 250) if unlocked else (190, 190, 185), 12, 3,
                     (255, 210, 40) if sel else (150, 165, 150))
            pygame.draw.rect(s, (230, 236, 226), (r.x + 6, r.y + 6, 18, 14), border_radius=3)
            ui.text(s, ":::", (r.x + 15, r.y + 13), 14, (120, 130, 120), "center")
            spr = self.game.book.thumb(k)
            sub = spr.subsurface(pygame.Rect(0, max(0, ANCHOR[1] - 100), spr.get_width(), min(spr.get_height(), 100 + 22)))
            sc = pygame.transform.smoothscale(sub, (int(sub.get_width() * 0.82), int(sub.get_height() * 0.82)))
            s.blit(sc, sc.get_rect(midbottom=(r.centerx, r.y + 88)))
            ui.text(s, d["name"], (r.centerx, r.y + 96), 17, (40, 50, 40), "center")
            cost = c.cost_of(k)
            ui.rrect(s, pygame.Rect(r.x + 6, r.bottom - 22, r.w - 12, 18), (240, 236, 220), 8)
            ui.draw_icon(s, "money", r.x + 16, r.bottom - 13, 7)
            col = (40, 120, 40) if c.money >= cost else (200, 60, 50)
            if cost < d["cost"]:
                col = (30, 150, 200)
            ui.text(s, "%d" % cost, (r.x + 27, r.bottom - 13), 18, col, "midleft")
            e = c.energy_of(k)
            if e:
                ui.draw_icon(s, "power", r.right - 40, r.bottom - 13, 6)
                ui.text(s, "%+d" % e, (r.right - 32, r.bottom - 13), 16, (90, 90, 60), "midleft")
            if not unlocked:
                ui.text(s, "KHÓA", r.center, 26, (120, 60, 50), "center")
        if self.cat:
            name = dict(CATEGORIES)[self.cat]
            ui.text(s, name, (88, SCREEN_H - 150), 20, (255, 255, 255), "midleft", shadow=(0, 0, 0))

    def _draw_place_tip(self, s):
        c = self.city
        d = c.B[self.kind]
        lines = [d["name"], "Tiền thuê/lãi: %+d   Điện: %+d" % (d["income"], c.energy_of(self.kind)),
                 "CO₂: %+g   Lá: %+d   Rác: %+g" % (d["co2"], d["eco"], d["waste"])]
        a = d.get("aura")
        if a:
            lines.append(("Lan tỏa r=%d: tiền thuê +%d%%, lá %+d" % (a["radius"], a["rent"] * 100, a["eco"])))
        if d["income"] > 0:
            lines.append("Hoàn vốn ~%d lượt khi đủ dân và điện" % math.ceil(c.cost_of(self.kind) / d["income"]))
        if d.get("levels"):
            lines.append("Nâng cấp bằng tiền + lá xanh" if d["levels"][0]["leaf"] else "Nâng cấp bằng tiền")
        lines.append("Chuột phải / ESC: hủy")
        x, y = self.mouse[0] + 18, self.mouse[1] + 18
        w = max(ui.font(18).size(l)[0] for l in lines) + 20
        x = min(x, SCREEN_W - w - 6)
        y = min(y, SCREEN_H - 22 * len(lines) - 16)
        ui.panel(s, pygame.Rect(x, y, w, 22 * len(lines) + 10), (30, 40, 32), 220, 10, (120, 160, 110))
        for i, l in enumerate(lines):
            ui.text(s, l, (x + 10, y + 6 + i * 22), 18 if i else 20, (255, 255, 255) if i else (255, 230, 120))

    def _draw_info(self, s):
        c = self.city
        b = self.selected
        d = c.B[b.kind]
        pr = self._panel_rect()
        ui.panel(s, pr, (246, 248, 240), 240, 14)
        name = d["levels"][b.level - 1]["name"] if b.level else d["name"]
        ui.text(s, name, (pr.x + 14, pr.y + 12), 26, (40, 60, 40))
        if b.abandoned:
            ui.text(s, "BỊ BỎ HOANG – ô nhiễm lân cận quá nặng!", (pr.x + 14, pr.y + 40), 17, (200, 60, 50))
        rows = [("Thu nhập/lượt", "%+.0f" % b.income), ("Hệ số tiền thuê", "x%.2f" % b.rent_mult),
                ("Môi trường lân cận", "%+.0f" % b.local_eco), ("Điện", "%+d" % c.energy_of(b.kind)),
                ("CO₂ / Rác", "%+g / %+g" % (d["co2"], d["waste"])), ("Điểm lá", "%+d" % d["eco"])]
        if d["pop"]:
            rows.insert(0, ("Sức chứa dân", "%d" % (d["pop"] * c.mult(b))))
        for i, (k, v) in enumerate(rows):
            ui.text(s, k, (pr.x + 14, pr.y + 62 + i * 22), 19, (90, 100, 90))
            ui.text(s, v, (pr.right - 14, pr.y + 62 + i * 22), 19, (40, 50, 40), "topright")
        u = c.upgrade_cost(b)
        if u:
            price = "Nâng cấp: $%d" % u[0] + (" + %d lá xanh" % u[1] if u[1] else "")
            ui.text(s, price, (pr.x + 14, pr.bottom - 116), 18, (60, 110, 60))
            gain = c.upgrade_gain(b)
            if gain > 0:
                ui.text(s, "%+d/lượt, hoàn vốn ~%d lượt" % (gain, math.ceil(u[0] / gain)), (pr.x + 14, pr.bottom - 138), 18,
                        (30, 110, 120))

    def _draw_toasts(self, s):
        y = 100
        for msg, col, ttl in self.toasts:
            lines = ui.wrap(msg, 20, 520)
            h = 22 * len(lines) + 10
            surf = pygame.Surface((560, h), pygame.SRCALPHA)
            a = int(235 * min(1, ttl))
            pygame.draw.rect(surf, col + (a,), surf.get_rect(), border_radius=12)
            s.blit(surf, (SCREEN_W // 2 - 280, y))
            for i, l in enumerate(lines):
                ui.text(s, l, (SCREEN_W // 2, y + 16 + i * 22), 20, (255, 255, 255), "center")
            y += h + 6

    # ---- overlay vẽ
    def _ov_intro(self, s, r):
        ui.panel(s, r, (246, 250, 240), 250, 18)
        L = self.level
        ui.text(s, "Màn %d – %s" % (L["id"], PHASES[L["phase"]]), (r.centerx, r.y + 30), 30, (40, 90, 40), "center")
        ui.text(s, "Thời gian: %d lượt (%d giây ở tốc độ x1)" % (L["turns"], L["turns"] * self.turn_s),
                (r.centerx, r.y + 62), 20, (80, 90, 80), "center")
        land = self.game.bal["lands"][L["land"]]
        y = ui.text_block(s, "Vùng đất – %s: %s" % (land["name"], land["desc"]), (r.x + 40, r.y + 90), 20, r.w - 80,
                          (30, 110, 120)) + 12
        for _k, _o, _v, label in L["goals"]:
            ui.draw_icon(s, "goal", r.x + 50, y + 9, 8)
            ui.text(s, label, (r.x + 68, y), 24, (40, 50, 40))
            y += 32
        y += 6
        if L["hint"]:
            y = ui.text_block(s, "Gợi ý: " + L["hint"], (r.x + 40, y), 20, r.w - 80, (60, 110, 60))
        ui.text(s, "3 sao: thắng trước lượt %d và điểm lá ≥ %d" % (L["star_turns"], L["eco_star"]),
                (r.centerx, r.bottom - 92), 19, (150, 110, 30), "center")

    def _ov_menu(self, s, r):
        ui.panel(s, r, (246, 250, 240), 250, 18)
        ui.text(s, "Tạm dừng", (r.centerx, r.y + 50), 40, (40, 90, 40), "center")

    def _ov_event(self, s, r):
        ui.panel(s, r, (255, 246, 236), 250, 18, (200, 120, 80))
        title, desc = EVENT_INFO["leak"]
        ui.text(s, title, (r.centerx, r.y + 46), 34, (190, 70, 50), "center")
        y = ui.text_block(s, desc, (r.x + 40, r.y + 90), 22, r.w - 80, (60, 50, 40))
        cfg = self.game.bal["events"]["leak"]
        ui.text_block(s, "CO₂ +%d, rác +%d đã xả ra môi trường. Nếu bỏ qua: điểm lá %d trong %d lượt."
                      % (cfg["co2"], cfg["waste"], cfg["ignore_eco"], cfg["ignore_turns"]),
                      (r.x + 40, y + 10), 20, r.w - 80, (120, 80, 60))
        for k in range(3):
            pygame.draw.circle(s, (130, 160, 70), (r.centerx - 30 + k * 30, r.y + 260), 14)

    def _ov_policy(self, s, r):
        ui.panel(s, r, (246, 250, 240), 250, 18)
        ui.text(s, "Chính sách thành phố", (r.x + 24, r.y + 20), 32, (40, 90, 40))
        for i, pid in enumerate(POLICY_IDS):
            cfg = self.game.bal["policies"][pid]
            y = r.y + 64 + i * 96
            pygame.draw.line(s, (220, 225, 215), (r.x + 20, y - 6), (r.right - 20, y - 6), 1)
            st = self.city.policies.status(pid)
            unlocked = self.city.unlocked("policy:" + pid)
            ui.text(s, cfg["name"], (r.x + 24, y), 25, (40, 50, 40) if unlocked else (150, 150, 150))
            sc = (40, 140, 50) if st == "hiệu lực" or st.startswith("x") else (220, 140, 30) if st.startswith("chờ") else (140, 140, 140)
            ui.text(s, "Trạng thái: " + (st if unlocked else "chưa mở khóa"), (r.x + 250, y + 3), 19, sc)
            extra = "  Phí: $%d/lượt." % cfg["upkeep"] if cfg["upkeep"] else ""
            ui.text_block(s, POLICY_DESC[pid] + extra, (r.x + 24, y + 26), 18, r.w - 290, (90, 100, 90))

    def _ov_goals(self, s, r):
        ui.panel(s, r, (246, 250, 240), 250, 18)
        ui.text(s, "Mục tiêu màn %d" % self.level["id"], (r.x + 24, r.y + 20), 30, (40, 90, 40))
        land = self.game.bal["lands"][self.level["land"]]
        ui.text(s, "%s: %s" % (land["name"], land["desc"]), (r.x + 24, r.y + 56), 18, (30, 110, 120))
        for i, (label, ok, v, val, op) in enumerate(self.city.goal_status()):
            y = r.y + 84 + i * 50
            ui.text(s, ("✓  " if ok else "•  ") + label, (r.x + 30, y), 24, (40, 140, 50) if ok else (60, 60, 60))
            frac = (v / val if op == ">=" and val else (1 if v <= val else val / max(v, 1))) if val else (1 if ok else 0)
            ui.bar(s, (r.x + 30, y + 24, r.w - 140, 12), frac, (110, 200, 70) if ok else (240, 170, 50))
            ui.text(s, "%d" % v, (r.right - 30, y + 30), 20, (60, 60, 60), "midright")

    def _ov_dash(self, s, r):
        ui.panel(s, r, (244, 247, 240), 250, 18)
        c = self.city
        h = c.history
        ui.text(s, "Dashboard chỉ số – hậu quả quyết định", (r.x + 22, r.y + 18), 30, (40, 90, 40))
        cat_col = {"res": (230, 140, 60), "com": (70, 160, 200), "eco": (60, 170, 60), "pow": (240, 200, 40),
                   "ind": (120, 120, 120), "srv": (150, 110, 200), "policy": (60, 110, 220), "bad": (220, 60, 50)}
        marks = [(t + 1, cat_col.get(cat, (0, 0, 0))) for t, _l, cat in c.decisions]
        w2 = (r.w - 60) // 2
        y0 = r.y + 60
        ui.line_chart(s, (r.x + 20, y0, w2, 190), [("Ngân sách", (220, 170, 30), h["money"]),
                                                   ("Thu nhập", (90, 170, 90), h["income"])], "Tài chính", marks)
        ui.line_chart(s, (r.x + 40 + w2, y0, w2, 190), [("Điểm lá", (60, 170, 60), h["eco"])], "Môi trường (lá xanh)", marks)
        ui.line_chart(s, (r.x + 20, y0 + 200, w2, 190), [("AQI", (200, 90, 60), h["aqi"]),
                                                         ("Rác", (130, 110, 90), h["waste"])], "Không khí & rác", marks)
        ui.line_chart(s, (r.x + 40 + w2, y0 + 200, w2, 190), [("Cung", (60, 150, 220), h["supply"]),
                                                              ("Cầu", (230, 120, 60), h["demand"]),
                                                              ("Dân/10", (150, 100, 200), [p / 10 for p in h["pop"]])],
                      "Năng lượng & dân số", marks)
        y = y0 + 404
        ui.text(s, "Quyết định gần đây (vạch dọc trên biểu đồ):", (r.x + 22, y), 19, (60, 70, 60))
        x = r.x + 22
        y += 24
        for t, label, cat in c.decisions[-8:]:
            msg = "L%d %s" % (t + 1, label)
            w = ui.font(17).size(msg)[0] + 16
            if x + w > r.right - 20:
                x = r.x + 22
                y += 24
            ui.rrect(s, pygame.Rect(x, y, w, 20), cat_col.get(cat, (0, 0, 0)), 8)
            ui.text(s, msg, (x + 8, y + 10), 17, (255, 255, 255), "midleft")
            x += w + 6
        ui.text(s, "CO₂ đã cắt giảm nhờ năng lượng tái tạo: %d   •   Đã chi: $%d   •   Đã thu: $%d"
                % (c.stats["co2_cut"], c.stats["spent"], c.stats["earned"]), (r.x + 22, r.bottom - 26), 19, (40, 90, 40))


# =====================================================================================
class SummaryScene(Scene):
    def __init__(self, game, city, seconds, new_ach, play_scene):
        super().__init__(game)
        self.city, self.seconds, self.new_ach = city, seconds, new_ach
        self.play = play_scene
        self.t = 0
        lv = city.level["id"]
        B = ui.Button
        r = pygame.Rect(SCREEN_W // 2 - 340, 50, 680, 620)
        self.r = r
        y = r.bottom - 64
        self.buttons = [B((r.x + 24, y, 150, 46), "Chơi lại", lambda: game.goto(PlayScene(game, city.level)), (230, 160, 50), 26),
                        B((r.x + 186, y, 150, 46), "Chọn màn", lambda: game.goto(LevelSelectScene(game)), (70, 150, 220), 26),
                        B((r.x + 348, y, 150, 46), "Xếp hạng", lambda: game.goto(LeaderboardScene(game, lv)), (150, 120, 200), 26)]
        nxt = B((r.x + 510, y, 146, 46), "Màn tiếp ›", lambda: game.goto(PlayScene(game, LEVELS[lv])), (90, 185, 70), 26)
        nxt.enabled = lv < 48 and game.level_unlocked(lv + 1)
        if lv < 48 and city.finished == "win" and not nxt.enabled and game.stars_missing(lv + 1):
            nxt.label = "Cần %d ★" % LEVELS[lv]["stars_req"]
        self.buttons.append(nxt)

    def update(self, dt):
        self.t += dt
        self.play.r.update(dt)

    def draw(self, s):
        p = self.play
        s.fill(p.r.backdrop)
        p.r.draw(s, p.camx, p.camy)
        dim = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 120))
        s.blit(dim, (0, 0))
        c, r = self.city, self.r
        ui.panel(s, r, (246, 250, 240), 250, 22)
        won = c.finished == "win"
        title_banner(s, "HOÀN THÀNH!" if won else "THẤT BẠI", r.y + 46, 56)
        if not won:
            ui.text(s, c.lose_reason, (r.centerx, r.y + 88), 24, (190, 70, 50), "center")
        st = c.stars()
        for k in range(3):
            got = k < st and self.t > 0.4 + k * 0.35
            sc = 1.0 + (0.3 * max(0, 1 - (self.t - 0.4 - k * 0.35) * 4) if got else 0)
            ui.draw_star(s, r.centerx - 80 + k * 80, r.y + 140 - (12 if k == 1 else 0), int(32 * sc),
                         (255, 215, 40) if got else (220, 220, 215), (170, 120, 20) if got else (170, 170, 170))
        L = c.level
        crit = [("Hoàn thành mục tiêu", won),
                ("Nhanh: xong trước lượt %d (bạn: %d)" % (L["star_turns"], c.turn), won and c.turn <= L["star_turns"]),
                ("Môi trường: điểm lá ≥ %d (bạn: %d)" % (L["eco_star"], c.eco), won and c.eco >= L["eco_star"])]
        for i, (lbl, ok) in enumerate(crit):
            ui.text(s, ("★ " if ok else "☆ ") + lbl, (r.x + 50, r.y + 186 + i * 26), 21, (40, 130, 40) if ok else (130, 130, 130))
        stats = [("Thời gian", "%d lượt • %02d:%02d" % (c.turn, self.seconds // 60, self.seconds % 60)),
                 ("Dân số", "%d" % c.pop), ("Ngân sách", "$%d" % c.money), ("Điểm lá xanh", "%+d" % c.eco),
                 ("AQI cuối", "%d" % c.aqi),
                 ("CO₂ cắt giảm nhờ năng lượng tái tạo", "%d tấn" % c.stats["co2_cut"]),
                 ("Công trình đã xây / nâng cấp", "%d / %d" % (c.stats["built"], c.stats["upgrades"])),
                 ("Bong bóng đã thu", "%d" % c.stats["bubbles"])]
        y = r.y + 272
        for k, v in stats:
            ui.text(s, k, (r.x + 50, y), 21, (90, 100, 90))
            ui.text(s, v, (r.x + 380, y), 21, (40, 50, 40), "topright")
            y += 25
        ui.line_chart(s, (r.x + 400, r.y + 272, 260, 190), [("Lá", (60, 170, 60), c.history["eco"]),
                                                            ("AQI", (200, 90, 60), c.history["aqi"])], "Diễn biến")
        if self.new_ach:
            names = ", ".join(ACH.BY_ID[a][1] for a in self.new_ach)
            ui.text_block(s, "Thành tựu mới: " + names, (r.x + 50, r.bottom - 112), 20, r.w - 100, (170, 120, 20))
        super().draw(s)


# =====================================================================================
class UpgradeScene(Scene):
    """Mua nâng cấp vĩnh viễn bằng sao kiếm được ở các màn."""
    W, H = 380, 104

    def __init__(self, game):
        super().__init__(game)
        self.dt = 0
        self._build()

    def _cell(self, i):
        return pygame.Rect(58 + i % 3 * (self.W + 10), 158 + i // 3 * (self.H + 8), self.W, self.H)

    def _build(self):
        g = self.game
        B = ui.Button
        self.buttons = [B((20, 16, 110, 40), "‹ Menu", lambda: g.goto(MenuScene(g)), (120, 130, 120), 24)]
        reset = B((SCREEN_W // 2 - 110, 612, 220, 40), "Hoàn lại toàn bộ sao", self._reset, (210, 90, 70), 22)
        reset.enabled = bool(g.profile.get("perks"))
        self.buttons.append(reset)
        free = PERKS.stars_free(g.bal, g.profile)
        for i, pid in enumerate(g.bal["perks"]):
            r = self._cell(i)
            cost = PERKS.next_cost(g.bal, g.profile, pid)
            label = "Tối đa" if cost is None else "Mua: %d sao" % cost
            b = B((r.right - 112, r.bottom - 44, 100, 34), label, lambda p=pid: self._buy(p), (60, 165, 150), 19)
            b.enabled = cost is not None and free >= cost
            self.buttons.append(b)

    def _buy(self, pid):
        if PERKS.buy(self.game.bal, self.game.profile, pid):
            storage.save(self.game.profile)
        self._build()

    def _reset(self):
        PERKS.reset(self.game.profile)
        storage.save(self.game.profile)
        self._build()

    def update(self, dt):
        self.dt = dt

    def draw(self, s):
        g = self.game
        self.game.backdrop.draw(s, self.dt)
        ui.panel(s, pygame.Rect(40, 64, SCREEN_W - 80, SCREEN_H - 80), (240, 248, 235), 235, 20)
        title_banner(s, "Nâng cấp thành phố", 100, 50)
        ui.draw_star(s, SCREEN_W // 2 - 92, 142, 11, (255, 210, 40), (170, 120, 20))
        ui.text(s, "Còn %d sao để dùng" % PERKS.stars_free(g.bal, g.profile), (SCREEN_W // 2 - 76, 142), 22,
                (70, 80, 70), "midleft")
        for i, (pid, cfg) in enumerate(g.bal["perks"].items()):
            r = self._cell(i)
            t = PERKS.tier(g.profile, pid)
            ui.rrect(s, r, (255, 255, 250) if t else (236, 240, 232), 12, 2, (60, 165, 150) if t else (180, 188, 178))
            ui.text(s, cfg["name"], (r.x + 14, r.y + 10), 24, (40, 60, 40))
            max_t = len(cfg["values"])
            now = PERKS.describe(g.bal, pid, t) if t else "Chưa mua"
            ui.text(s, now, (r.x + 14, r.y + 40), 19, (30, 120, 100) if t else (130, 135, 130))
            if t < max_t:
                ui.text(s, "Bậc tiếp: " + PERKS.describe(g.bal, pid, t + 1), (r.x + 14, r.y + 64), 18, (90, 100, 90))
            for k in range(max_t):
                c = (60, 165, 150) if k < t else (205, 210, 202)
                pygame.draw.rect(s, c, (r.right - 112 + k * 34, r.y + 14, 30, 10), border_radius=4)
        super().draw(s)


# =====================================================================================
class AchievementScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.dt = 0
        self.buttons = [ui.Button((20, 16, 110, 40), "‹ Menu", lambda: game.goto(MenuScene(game)), (120, 130, 120), 24)]

    def update(self, dt):
        self.dt = dt

    def draw(self, s):
        self.game.backdrop.draw(s, self.dt)
        ui.panel(s, pygame.Rect(40, 64, SCREEN_W - 80, SCREEN_H - 90), (240, 248, 235), 235, 20)
        have = set(self.game.profile["achievements"])
        title_banner(s, "Thành tựu  %d/25" % len(have), 100, 50)
        w, h = 226, 96
        for i, (aid, name, desc, _f) in enumerate(ACH.ACHIEVEMENTS):
            col, row = i % 5, i // 5
            r = pygame.Rect(55 + col * (w + 10), 136 + row * (h + 8), w, h)
            ok = aid in have
            ui.rrect(s, r, (255, 250, 225) if ok else (225, 228, 222), 12, 2, (230, 180, 40) if ok else (180, 185, 180))
            ui.draw_star(s, r.x + 24, r.y + 26, 15, (255, 210, 40) if ok else (200, 200, 200), (170, 120, 20) if ok else (160, 160, 160))
            ui.text(s, name, (r.x + 46, r.y + 16), 21, (60, 50, 20) if ok else (110, 110, 110))
            ui.text_block(s, desc, (r.x + 12, r.y + 46), 17, w - 20, (90, 90, 80) if ok else (140, 140, 140))
        super().draw(s)


class LeaderboardScene(Scene):
    def __init__(self, game, level=None):
        super().__init__(game)
        self.dt = 0
        self.level = level or 1
        self.buttons = [ui.Button((20, 16, 110, 40), "‹ Menu", lambda: game.goto(MenuScene(game)), (120, 130, 120), 24),
                        ui.Button((SCREEN_W // 2 - 260, 120, 44, 36), "‹", lambda: self._lv(-1), (90, 150, 220), 30),
                        ui.Button((SCREEN_W // 2 - 60, 120, 44, 36), "›", lambda: self._lv(1), (90, 150, 220), 30)]
        self._fetch()

    def _lv(self, d):
        self.level = max(1, min(48, self.level + d))
        self._fetch()

    def _fetch(self):
        self.server = storage.api_leaderboard(self.level)
        self.server_stars = storage.api_leaderboard()

    def update(self, dt):
        self.dt = dt

    def draw(self, s):
        self.game.backdrop.draw(s, self.dt)
        ui.panel(s, pygame.Rect(60, 64, SCREEN_W - 120, SCREEN_H - 90), (240, 248, 235), 235, 20)
        title_banner(s, "Bảng xếp hạng", 96, 50)
        ui.text(s, "Màn %d" % self.level, (SCREEN_W // 2 - 140, 138), 30, (40, 60, 40), "center")
        x0 = 100
        ui.text(s, "Kỷ lục thời gian hoàn thành (ít lượt nhất)", (x0, 176), 22, (60, 90, 60))
        rows = self.server if self.server is not None else [
            r for r in self.game.profile["leaderboard"] if r["level"] == self.level]
        rows = sorted(rows, key=lambda r: (r["turns"], r["seconds"]))[:12]
        src = "server" if self.server is not None else "máy này (chưa kết nối server)"
        ui.text(s, "Nguồn: " + src, (x0, 200), 17, (120, 120, 120))
        for i, rr in enumerate(rows):
            y = 228 + i * 30
            ui.rrect(s, pygame.Rect(x0, y, 560, 26), (255, 255, 250) if i % 2 == 0 else (236, 242, 232), 6)
            ui.text(s, "%d." % (i + 1), (x0 + 10, y + 13), 20, (90, 90, 90), "midleft")
            ui.text(s, rr.get("player", "?"), (x0 + 44, y + 13), 20, (40, 50, 40), "midleft")
            ui.text(s, "%d lượt  %ss" % (rr["turns"], rr["seconds"]), (x0 + 330, y + 13), 20, (40, 50, 40), "midleft")
            for k in range(rr["stars"]):
                ui.draw_star(s, x0 + 480 + k * 22, y + 13, 9, (255, 210, 40))
        if not rows:
            ui.text(s, "Chưa có ai hoàn thành màn này.", (x0 + 10, 240), 20, (130, 130, 130))
        x1 = 720
        ui.text(s, "Tổng số sao", (x1, 176), 22, (60, 90, 60))
        stars = self.server_stars if self.server_stars is not None else [
            {"player": self.game.profile["name"], "stars": storage.total_stars(self.game.profile),
             "levels": len(self.game.profile["levels"])}]
        for i, rr in enumerate(stars[:12]):
            y = 228 + i * 30
            ui.rrect(s, pygame.Rect(x1, y, 440, 26), (255, 255, 250) if i % 2 == 0 else (236, 242, 232), 6)
            ui.text(s, "%d. %s" % (i + 1, rr["player"]), (x1 + 10, y + 13), 20, (40, 50, 40), "midleft")
            ui.draw_star(s, x1 + 330, y + 13, 9, (255, 210, 40))
            ui.text(s, "%d  (%d màn)" % (rr["stars"], rr.get("levels", 0)), (x1 + 344, y + 13), 20, (40, 50, 40), "midleft")
        super().draw(s)


class HelpScene(Scene):
    LINES = [
        "Bạn là thị trưởng. Mỗi lượt (3 giây) thành phố thu tiền thuê, sinh khí thải, rác và dân số thay đổi.",
        "Chọn nhóm công trình bên trái (phím 1–6) → bấm thẻ ở dưới → bấm ô đất trống để xây. Chuột phải/ESC để hủy.",
        "Đặt công viên, đường đi dạo, rừng sát nhà ở để tăng tiền thuê (hiệu ứng lan tỏa). Nhà máy đặt gần dân → dân bỏ đi!",
        "Chiếc lá (trên cùng) = điểm môi trường: đỏ khi âm. Lá xanh tích lũy dùng để nâng cấp nhà → chung cư cao tầng.",
        "Bấm bong bóng $ và lá nổi trên công trình để thu thưởng – nhanh tay như Green City!",
        "Thanh điện: cung/cầu. Thiếu điện → thu nhập giảm, dân không vui. Điện gió/mặt trời sạch, than rẻ nhưng bẩn.",
        "Chính sách (P): thuế carbon, xe buýt điện, trồng rừng, tạm dừng nhà máy – hiệu lực sau vài lượt.",
        "Sự kiện ngẫu nhiên: khói bụi, đột phá công nghệ xanh, rò rỉ chất thải, nắng nóng, lễ hội.",
        "Dashboard (TAB): biểu đồ tiền, lá, AQI, điện; vạch dọc màu = các quyết định của bạn.",
        "Phím: SPACE tạm dừng • N lượt tiếp • G mục tiêu • X phá bỏ • WASD/mũi tên hoặc kéo chuột phải để di chuyển.",
        "3 sao: hoàn thành + xong trước 70% thời gian + đạt ngưỡng lá. Dùng sao để mua nâng cấp ở Menu.",
        "Mỗi 4 màn là một vùng đất mới: gió, nắng, đất và khí hậu thay đổi cách bạn quy hoạch. Phải đủ tổng số sao mới đến được vùng xa hơn.",
        "Văn phòng và trung tâm thương mại cũng nâng cấp được bằng tiền. Bấm vào công trình để xem lãi thêm và số lượt hoàn vốn trước khi chi.",
        "Thu bong bóng liên tiếp trong 2 giây để nhận thưởng liên hoàn, tới +50% – càng nhanh tay càng nhiều tiền.",
    ]

    def __init__(self, game):
        super().__init__(game)
        self.dt = 0
        self.buttons = [ui.Button((20, 16, 110, 40), "‹ Menu", lambda: game.goto(MenuScene(game)), (120, 130, 120), 24)]

    def update(self, dt):
        self.dt = dt

    def draw(self, s):
        self.game.backdrop.draw(s, self.dt)
        ui.panel(s, pygame.Rect(80, 64, SCREEN_W - 160, SCREEN_H - 90), (240, 248, 235), 235, 20)
        title_banner(s, "Hướng dẫn chơi", 104, 50)
        y = 150
        for i, l in enumerate(self.LINES):
            ui.draw_icon(s, "leaf", 118, y + 10, 8)
            y = ui.text_block(s, l, (138, y), 22, SCREEN_W - 300, (40, 50, 40)) + 10
        super().draw(s)

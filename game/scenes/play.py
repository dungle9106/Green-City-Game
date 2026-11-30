"""Màn chơi chính: khởi tạo, vòng lượt, xử lý phím/chuột, vẽ tổng thể.

Phần HUD và bảng thông tin nằm ở play_hud.py, các bảng phủ ở play_overlays.py (hai lớp mixin)."""
import pygame

from .. import audio, storage, achievements as ACH, overlays as OV, savegame, ui
from ..config import SCREEN_W, SCREEN_H, CATEGORIES
from ..gfx import draw
from ..city import City
from ..events import GOOD as GOOD_EVENTS, DECISIONS, INFO as EVENT_INFO
from ..citizens import TYPES as CITIZEN_TYPES
from ..render import Renderer, DAY_TURNS
from ..advisor import Advisor
from ..scenarios import fact_for
from .. import replay as REPLAY, share as SHARE
from ..coach import Tutorial, AdvisorBubble
from .base import Scene
from . import summary
from .play_hud import PlayHudMixin
from .play_overlays import PlayOverlayMixin


class PlayScene(PlayOverlayMixin, PlayHudMixin, Scene):
    SPEEDS = [0, 1, 2, 4]

    def __init__(self, game, level, city=None, elapsed=0.0):
        super().__init__(game)
        self.level = level
        self.resumed = city is not None
        self.city = city or City(game.bal, level, perks=game.profile.get("perks"))
        self.level = level = self.city.level        # có thể đã nâng mục tiêu theo nâng cấp sao (City.expectations)
        n = self.city.size
        self.r = Renderer(self.city, zoom=Renderer.fit_zoom(level["size"]))
        self.r.daynight = game.profile.get("daynight", True)
        bs = list(self.city.grid.values())
        if bs:          # canh vào giữa khu đã xây (ván dở, màn dựng sẵn); bản đồ trống thì canh giữa bản đồ
            wx, wy = Renderer.world(sum(b.x + b.w / 2 for b in bs) / len(bs) - 0.5, sum(b.y + b.h / 2 for b in bs) / len(bs) - 0.5)
        else:
            wx, wy = Renderer.world((n - 1) / 2, (n - 1) / 2)
        self.camx, self.camy = SCREEN_W // 2 - wx * self.r.zoom + 30, SCREEN_H // 2 - wy * self.r.zoom + 10
        self.turn_s = game.bal["turn_seconds"]
        self.acc = 0.0
        self.speed = 1
        self.elapsed = 0.0
        self.cat = "res"
        self.kind = None          # loại công trình đang đặt
        self.bulldoze = False
        self.expand = False       # chế độ mở rộng đất
        self.layer = None         # lớp bản đồ đang bật (xem game/overlays.py)
        self._ov_key = None
        self._pv = (None, None)   # bộ nhớ đệm xem trước tác động: (khóa, kết quả)
        self.selected = None
        self.hover_tile = None
        self.overlay = "intro"    # intro | policy | dash | goals | menu | event | None
        self.toasts = []
        self.drag = None
        self.mouse = (0, 0)
        self.event_popup = None
        self.combo, self.combo_t = 0, 0.0   # thu bong bóng liên tiếp
        self.cards = []
        self.seen_cards = set(self.city.blueprints)   # bản vẽ đã có từ đầu màn
        self.new_cards = set()                        # bản vẽ vừa mở, gắn nhãn MỚI đến khi được bấm
        self._build_ui()
        self.advisor = Advisor()
        self.advice = AdvisorBubble()
        self.tutorial = Tutorial(self) if level["id"] == 1 and not game.profile.get("tutorial_done") \
            and not self.resumed else None
        if self.resumed:            # tiếp tục ván dở: vào thẳng bản đồ, tạm dừng để người chơi định hướng
            self.elapsed = elapsed
            self.overlay = None
            self.speed = 0
            self.toast("Tiếp tục %s từ lượt %d – đang tạm dừng, bấm SPACE để chạy tiếp."
                       % (savegame.describe_level(level), self.city.turn), (60, 110, 160), 4)

    def autosave(self):
        """Lưu ván đang chơi vào hồ sơ (một ô lưu). Ván đã kết thúc thì xóa ô lưu."""
        p = self.game.profile
        if self.city.finished:
            p.pop("resume", None)
        else:
            p["resume"] = savegame.dump(self.city, self.elapsed)
        storage.save(p)

    def _leave(self, scene):
        self.autosave()
        self.game.goto(scene)

    def _ambient(self, dt):
        """Âm thanh môi trường theo tình hình: chim khi trời sáng và không khí sạch, dế ban đêm,
        sóng ở vùng có biển, mưa, tiếng xe theo dân số và mức kẹt xe."""
        c, r = self.city, self.r
        night = r.light()[1]
        green = min(1.0, 0.25 + c.count_cat("eco") / 6.0)
        audio.ambient({"birds": (1 - night) * green * (1.0 if c.aqi < 90 else 0.25) * (0.4 if r.raining() else 1.0),
                       "night": night * (0.3 if r.raining() else 1.0),
                       "waves": 0.8 if r.look["water"] else 0.0,
                       "rain": r.raining(),
                       "traffic": min(1.0, c.pop / 1200.0) * (0.5 + 0.5 * min(1.0, c.congestion))}, dt)

    def _advisor_on(self):
        return self.game.profile.get("advisor", True)

    # ------------------------------------------------------------------ UI cố định
    def _build_ui(self):
        B = ui.Button
        self.buttons = []
        self.btn_menu = B((10, 8, 92, 38), "Menu", lambda: self._open("menu"), (90, 185, 70), 26)
        self.cat_buttons = []
        for i, (cid, name) in enumerate(CATEGORIES):
            b = B((10, 94 + i * 50, 58, 46), "", lambda c=cid: self._set_cat(c), (80, 150, 200), icon=cid,
                  tip="%s (%d)" % (name, i + 1))
            self.cat_buttons.append((cid, b))
        y = SCREEN_H - 60
        self.round_buttons = [
            B((10, y - 168, 58, 52), "", self._toggle_expand, (150, 120, 70), icon="land", tip="Mở rộng đất (E)"),
            B((10, y - 112, 58, 52), "", lambda: self._open("policy"), (240, 170, 50), icon="policy", tip="Chính sách (P)"),
            B((10, y - 56, 58, 52), "", lambda: self._open("dash"), (90, 150, 220), icon="chart", tip="Dashboard (TAB)"),
            B((10, y, 58, 52), "", lambda: self._toggle_bulldoze(), (220, 90, 70), icon="bulldoze", tip="Phá bỏ (X)"),
        ]
        sx = SCREEN_W - 230
        self.speed_buttons = []
        for i, (sp, ic) in enumerate(((0, "pause"), (1, "play"), (2, "next"), (4, "next"))):
            b = B((sx + i * 44, 92, 40, 34), "" if sp in (0, 1) else "", lambda v=sp: self._set_speed(v),
                  (110, 120, 112), icon=ic)
            self.speed_buttons.append((sp, b))
        self.btn_step = B((sx, 132, 216, 32), "Lượt tiếp ▸", self._step_now, (90, 185, 70), 22)
        self.btn_tech = B((sx - 62, 92, 56, 72), "", lambda: self._open("tech"), (130, 100, 190), icon="tech",
                          tip="Nghiên cứu (R)")
        self.btn_layer = B((sx - 124, 92, 56, 34), "", self._cycle_layer, (70, 130, 150), icon="layers",
                           tip="Lớp bản đồ (V)")
        self.btn_undo = B((sx - 124, 130, 56, 34), "", self._undo, (150, 130, 100), icon="undo",
                          tip="Hoàn tác (Z)")
        self.btn_budget = B((sx - 186, 92, 56, 72), "", lambda: self._open("budget"), (200, 150, 40), icon="money",
                            tip="Ngân sách, thuế & giao thương (B)")

    def _all_buttons(self):
        bl = [self.btn_menu] + [b for _, b in self.cat_buttons] + self.round_buttons + \
             [b for _, b in self.speed_buttons] + [self.btn_step, self.btn_tech, self.btn_layer, self.btn_undo,
                                                   self.btn_budget]
        return bl

    # ------------------------------------------------------------------ lớp bản đồ & hoàn tác
    def _cycle_layer(self):
        ids = [None] + [k for k, _ in OV.LAYERS]
        self.layer = ids[(ids.index(self.layer) + 1) % len(ids)]
        self._ov_key = None
        if self.layer:
            self.toast("Lớp bản đồ: %s (V để đổi, rê chuột lên ô để xem chi tiết)" % OV.NAMES[self.layer],
                       (40, 100, 120), 2.5)

    def _update_layer(self):
        c = self.city
        if not self.layer:
            self.r.overlay_tiles = None
            return
        key = (self.layer, c.turn, len(c.decisions), len(c.owned), len(c.requests.active))
        if key != self._ov_key:
            self._ov_key = key
            self.r.overlay_tiles = OV.compute(c, self.layer)

    def _undo(self):
        c = self.city
        ok, msg = c.undo()
        audio.play("demolish" if ok else "error")
        if ok:
            self.toast("Đã hoàn tác: " + msg + " (hoàn lại toàn bộ chi phí)", (120, 100, 70), 2.5)
            if self.selected and (self.selected.x, self.selected.y) not in c.grid:
                self.selected = None
                self.buttons = []
            elif self.selected:
                self._build_info_buttons()
            self._ob_cache = (None, None)
        else:
            self.toast(msg, (150, 100, 60), 2.5)

    def _set_cat(self, c):
        self.cat = None if self.cat == c else c
        self.kind = None
        self.expand = False

    def _toggle_bulldoze(self):
        self.bulldoze = not self.bulldoze
        self.kind = None
        self.selected = None
        self.expand = False

    def _toggle_expand(self):
        if not self.city.margin:
            return
        self.expand = not self.expand
        self.kind, self.bulldoze, self.selected = None, False, None
        if self.expand:
            self.cat = None
            n = len(self.city.buyable_parcels())
            self.toast("Mở rộng đất: bấm vào lô có viền vàng để mua (%d lô đang bán). ESC để thoát." % n
                       if n else "Đã mua hết đất quanh thành phố!", (150, 110, 50), 3)

    def _buy(self, p):
        c = self.city
        cost = c.parcel_cost(p)
        ok, why = c.buy_parcel(p)
        audio.play("done" if ok else "error")
        if ok:
            self.toast("Đã mua lô đất mới (−$%d). Lô tiếp theo giá cao hơn." % cost, (150, 110, 50), 3)
            tiles = c.parcel_land(p) or c.parcel_tiles(p)
            tx = sum(t[0] for t in tiles) / len(tiles)
            ty = sum(t[1] for t in tiles) / len(tiles)
            wx, wy = Renderer.world(tx, ty)
            self.r.fx.burst(wx, wy - 20, 40, 60, ((120, 214, 96), (255, 214, 80), (255, 255, 255)), 1.4, 0.3, 2.2)
            if not c.buyable_parcels():
                self.expand = False
        else:
            self.toast(why, (190, 70, 50), 2)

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
                if m in DECISIONS:
                    self.overlay = "event"
                    audio.play("event")
                else:
                    good = m in GOOD_EVENTS or m == "flood_safe"
                    audio.play("good" if good else "event")
                    self.toast(title + ": " + desc, (40, 120, 50) if good else (190, 70, 50), 5)
                    if m in ("storm", "drought", "flood_hit"):
                        self.r.shake = 0.6
            elif kind in ("request_new", "request_done", "request_fail"):
                audio.play({"request_new": "click", "request_done": "coin", "request_fail": "error"}[kind])
                col = {"request_new": (60, 110, 170), "request_done": (40, 130, 60), "request_fail": (140, 110, 90)}[kind]
                self.toast(m, col, 4)
            elif kind == "tech":
                audio.play("achieve")
                self.toast(m, (90, 70, 160), 5)
            elif kind == "blueprint":
                audio.play("achieve")
                self.toast(m, (30, 110, 150), 5)
                self.new_cards |= {k for k in c.blueprints if k not in self.seen_cards}
                self.seen_cards |= set(c.blueprints)
            elif kind == "broken":
                audio.play("event")
                self.toast(m + " đã hỏng hẳn – hãy phá dỡ và xây công trình mới!", (190, 70, 50), 5)
            elif kind == "netzero":
                audio.play("achieve" if "đạt" in m else "event")
                self.toast(m, (40, 120, 90) if "Trễ" not in m else (170, 100, 50), 6)
            elif kind == "fire":
                name, saved, (fx, fy) = m
                audio.play("event")
                wx, wy = Renderer.world(fx, fy)
                self.r.fx.burst(wx, wy - 30, 30 if saved else 60, 40, ((255, 120, 40), (255, 200, 60), (90, 90, 90)),
                                1.6, 0.35, 1.6)
                if saved:
                    self.toast("Cháy ở %s – trạm cứu hỏa đã dập kịp, thiệt hại nhỏ." % name, (190, 110, 40), 4)
                else:
                    self.r.shake = 0.4
                    self.toast("Cháy lớn ở %s! Độ bền giảm mạnh. Khu này chưa có trạm cứu hỏa." % name, (190, 70, 50), 5)
            else:
                self.toast(m, (60, 110, 160))
        c.messages.clear()
        fact = fact_for(c.level, c.turn)
        if fact:
            self.toast("Bạn có biết? " + fact, (40, 110, 130), 8)
        if not self.tutorial and self._advisor_on() and not c.finished:
            item = self.advisor.pick(c)
            if item:
                self.advice.show(item)
        for aid in ACH.check(c, self.game.profile):
            self.toast("Thành tựu mới: " + ACH.BY_ID[aid][1], (180, 130, 20), 5)
            audio.play("achieve")
            storage.save(self.game.profile)
        self.autosave()         # tự lưu mỗi lượt (ván kết thúc thì xóa ô lưu)
        if c.finished:
            won = c.finished == "win"
            audio.play("win" if won else "lose")
            new = ACH.check(c, self.game.profile, won)
            bonus = 0
            if c.level.get("mode") == "daily":
                rec, bonus = storage.record_daily(self.game.profile, c, self.elapsed)
            elif c.level.get("mode") == "boss":
                rec, bonus = storage.record_boss(self.game.profile, c, self.elapsed)
            elif c.level.get("mode") == "scenario":
                rec, bonus = storage.record_scenario(self.game.profile, c, self.elapsed)
            elif c.level.get("mode") == "custom":
                rec, bonus = storage.record_custom(self.game.profile, c, self.elapsed)
            elif c.level.get("mode") == "run":
                rec, bonus = storage.record_run_stage(self.game.profile, c, self.elapsed)
            elif c.level.get("mode") == "challenge":
                rec = None          # thách đấu: chỉ so với người gửi mã, không cộng sao, không gửi điểm
            else:
                rec = storage.record_result(self.game.profile, c, self.elapsed)
            new += ACH.check(c, self.game.profile, won)  # thành tựu phụ thuộc tổng sao/màn đã qua
            data = REPLAY.build(c, self.game.profile["name"], self.elapsed)
            if data:
                REPLAY.store(self.game.profile, data)
            self.replay_data = data
            storage.save(self.game.profile)
            if rec and rec.get("board"):
                storage.api_submit(rec, self.game.profile["achievements"])
            self.game.goto(summary.SummaryScene(self.game, c, self.elapsed, new, self, bonus))

    def update(self, dt):
        self.r.daynight = self.game.profile.get("daynight", True)     # có thể vừa đổi trong Cài đặt
        self.r.seasons = self.game.profile.get("seasons", True)
        self.r.update(dt)
        if self.r.season_changed:
            self.toast(self.r.season_changed + " đã đến", (110, 90, 150), 3)
            self.r.season_changed = None
        self._ambient(dt)
        self.advice.update(dt)
        if self.tutorial and not self.overlay:
            self.tutorial.update(dt)
        for t in self.toasts:
            t[2] -= dt
        self.toasts = [t for t in self.toasts if t[2] > 0]
        self.combo_t = max(0.0, self.combo_t - dt)
        self._hover_collect()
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
        self.camx, self.camy = self.r.clamp_cam(self.camx, self.camy, SCREEN_W, SCREEN_H)
        # giờ trong ngày chạy theo lượt chơi (tạm dừng thì trời cũng đứng yên)
        self.r.day_t = (self.city.turn + self.acc / self.turn_s) / DAY_TURNS + 0.05
        if self.overlay in ("intro", "menu", "event", "nz_intro") or self.city.finished:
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
            self._hover_collect()
        if ev.type == pygame.MOUSEWHEEL and not self.overlay and not self._over_ui(self.mouse):
            self.camx, self.camy = self.r.zoom_step(1 if ev.y > 0 else -1, *self.mouse, self.camx, self.camy)
            return True
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                if self.kind or self.bulldoze or self.selected or self.expand:
                    self.kind, self.bulldoze, self.selected, self.expand = None, False, None, False
                else:
                    self._open("menu")
                return True
            if self.overlay in ("intro", "nz_intro") and ev.key in (pygame.K_RETURN, pygame.K_SPACE):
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
            elif ev.key == pygame.K_e:
                self._toggle_expand()
            elif ev.key == pygame.K_r:
                self._open("tech")
            elif ev.key == pygame.K_b:
                self._open("budget")
            elif ev.key in (pygame.K_k, pygame.K_F12):
                path = self.capture()
                self.toast(("Đã lưu ảnh: " + path) if path else "Không lưu được ảnh", (60, 110, 160), 4)
            elif ev.key == pygame.K_v:
                self._cycle_layer()
            elif ev.key == pygame.K_z:
                self._undo()
            elif ev.key == pygame.K_l:
                on = not self.r.daynight
                self.r.daynight = self.game.profile["daynight"] = on
                storage.save(self.game.profile)
                self.toast("Ngày/đêm và mây: " + ("BẬT" if on else "TẮT"), (60, 110, 160), 2)
            elif ev.key == pygame.K_c:
                on = not self._advisor_on()
                self.game.profile["advisor"] = on
                storage.save(self.game.profile)
                if not on:
                    self.advice.hide()
                self.toast("Cố vấn Cô Lá: " + ("BẬT" if on else "TẮT"), (60, 110, 160), 2)
            elif pygame.K_1 <= ev.key < pygame.K_1 + len(CATEGORIES):
                self._set_cat(CATEGORIES[ev.key - pygame.K_1][0])
        if ev.type == pygame.MOUSEBUTTONUP and ev.button in (2, 3):
            if self.drag and self.drag[1] < 6:
                self.kind, self.bulldoze, self.selected, self.expand = None, False, None, False
            self.drag = None
        if ev.type == pygame.MOUSEMOTION and self.drag:
            self.drag[1] += abs(ev.rel[0]) + abs(ev.rel[1])

        # overlay (modal) nhận input trước
        if self.overlay:
            if self._overlay_handle(ev):
                return True
            if self.overlay in ("intro", "menu", "event", "nz_intro"):
                return True
        if self.tutorial and not self.overlay and self.tutorial.handle(ev):
            return True
        if not self.tutorial and not self.selected and self.advice.handle(ev, self._select):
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
                cr = self._cancel_rect()
                if cr and cr.collidepoint(ev.pos):
                    audio.play("click")
                    self.kind, self.bulldoze, self.expand = None, False, False
                    return True
                if self.cat and self._click_cards(ev.pos):
                    return True
                if self._panel_rect().collidepoint(ev.pos) and self.selected:
                    return True
                # bong bóng yêu cầu của dân
                for rect, b in reversed(self.r.request_rects):
                    if rect.collidepoint(ev.pos):
                        req = c.requests.of(b)
                        if req:
                            audio.play("click")
                            self._select(b)
                            self.toast("Người dân: \"%s\" – còn %d lượt để đáp ứng."
                                       % (CITIZEN_TYPES[req["type"]][0], req["left"]), (60, 110, 170), 3)
                        return True
                # bong bóng
                for rect, b in reversed(self.r.bubble_rects):
                    if rect.collidepoint(ev.pos) and b.bubble:
                        self._collect_bubble(b)
                        return True
                t = self.hover_tile
                if not t:
                    return False
                if self.expand:
                    p = c.parcel_of(*t)
                    if c.can_buy(p):
                        self._buy(p)
                    else:
                        audio.play("error")
                    return True
                if self.kind:
                    ok, why = c.place(self.kind, *c.snap(self.kind, *t))
                    audio.play("place" if ok else "error")
                    if not ok:
                        self.toast(why, (190, 70, 50), 2)
                    else:
                        ACH.check(c, self.game.profile)
                    if ok and (c.money < c.cost_of(self.kind) or c.mat < c.mat_of(self.kind)):
                        self.kind = None
                    return True
                b = c.occ.get(t)
                if not b and c.margin and t not in c.owned and t not in c.roads and 0 <= t[0] < c.size \
                        and 0 <= t[1] < c.size:
                    self.toast("Đất hoang chưa thuộc thành phố – bấm nút Mở rộng đất (phím E) để mua.",
                               (150, 110, 50), 2.5)
                    return True
                if self.bulldoze:
                    if b:
                        c.demolish(b)
                        audio.play("demolish")
                        self.toast("Đã phá bỏ " + c.B[b.kind]["name"], (120, 90, 60), 2)
                    return True
                self.selected = b
                self._build_info_buttons()
                return True
        return False

    def _select(self, b):
        """Chọn công trình (từ lời khuyên của cố vấn) nếu nó vẫn còn trên bản đồ."""
        if (b.x, b.y) in self.city.grid and self.city.grid[(b.x, b.y)] is b:
            self.kind, self.bulldoze = None, False
            self.selected = b
            self._build_info_buttons()

    def _hover_collect(self):
        """Rê chuột qua bong bóng là thu luôn (tắt được trong Cài đặt). Không thu khi đang kéo bản đồ,
        đang mở bảng phủ hoặc con trỏ nằm trên giao diện."""
        if not self.game.profile.get("hover_collect", True) or self.overlay or self.drag or self.city.finished:
            return
        if self._over_ui(self.mouse):
            return
        for rect, b in reversed(self.r.bubble_rects):
            if b.bubble and rect.collidepoint(self.mouse):
                self._collect_bubble(b)
                return

    def _collect_bubble(self, b):
        """Thu liên tiếp trong khoảng thời gian ngắn thì mỗi bong bóng sau được thưởng thêm."""
        E = self.game.bal["economy"]
        self.combo = min(self.combo + 1, E["combo_max"])
        self.combo_t = E["combo_window"]
        kind = b.bubble[0]
        audio.play("coin" if kind == "money" else "leaf")
        v = self.city.collect(b, E["combo_step"] * (self.combo - 1))
        msg = ("+$%d" if kind == "money" else "+%d lá xanh") % v
        if self.combo > 1:
            msg += "  •  Liên hoàn x%d" % self.combo
        self.toast(msg, (40, 120, 50), 1.5)

    def _overlay_handle(self, ev):
        for b in self.overlay_buttons():
            if b.handle(ev):
                return True
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.overlay in ("policy", "dash", "goals", "tech"):
            if not self._overlay_rect().collidepoint(ev.pos):
                self.overlay = None
            return True
        return False

    # ------------------------------------------------------------------ vẽ
    def draw(self, s):
        c = self.city
        hover = ghost = aura = None
        t = self.hover_tile
        over_ui = self._over_ui(self.mouse)
        self.r.expand = None
        if self.expand:
            p = c.parcel_of(*t) if t and not over_ui and not self.overlay else None
            self.r.expand = (p, p is not None and c.money >= c.parcel_cost(p))
        if t and not over_ui and not self.overlay and not self.expand:
            if self.kind:
                foot = c.foot(self.kind)
                ax, ay = c.snap(self.kind, *t)
                ok, _ = c.can_place(self.kind, ax, ay)
                hover = (ax, ay, ok, foot)
                if c.fits(self.kind, ax, ay):
                    ghost = (ax, ay, self.kind)
                a = c.B[self.kind].get("aura")
                rad = c.society.svc_radius(self.kind)
                if a:
                    aura = (ax, ay, a["radius"], a["eco"] >= 0, foot)
                elif rad:
                    aura = (ax, ay, rad, True, foot)
            elif t in c.occ:
                b = c.occ[t]
                hover = (b.x, b.y, True, (b.w, b.h))
            elif self.bulldoze:
                hover = (t[0], t[1], False, (1, 1))
        self._update_layer()
        self.r.draw(s, self.camx, self.camy, hover, ghost, self.selected, aura)
        if self.expand:
            self._draw_land_prices(s)
        self._draw_hud(s)
        self._draw_left(s)
        if self.cat:
            self._draw_cards(s)
        self._draw_cancel(s)
        if self.selected and self.selected.kind in c.B and (self.selected.x, self.selected.y) in c.grid:
            self._draw_info(s)
            for b in self.buttons:
                b.draw(s)
            if self._resident_rect():
                self._draw_resident(s)
        if self.kind:
            self._draw_place_tip(s)
        if self.layer and not self.overlay:
            self._draw_layer_info(s)
        self._draw_toasts(s)
        tip = getattr(self, "_hud_tip", None)
        if tip and not self.overlay:
            w = ui.font(17).size(tip)[0] + 16
            ui.rrect(s, pygame.Rect(112, 94, w, 24), (30, 40, 32), 8)
            ui.text(s, tip, (120, 106), 17, (255, 255, 255), "midleft")
        self._hud_tip = None
        if getattr(self, "_happy_tip", False) and not self.overlay:
            self._draw_happy_tip(s)
        self._happy_tip = False
        if self.tutorial and not self.overlay:
            self.tutorial.draw(s)
        elif not self.selected:
            self.advice.draw(s)
        if self.overlay:
            draw.rect(s, (0, 0, 0, 110), (0, 0, SCREEN_W, SCREEN_H))
            getattr(self, "_ov_" + self.overlay)(s, self._overlay_rect())
            for b in self.overlay_buttons():
                b.draw(s)

    def _cancel_rect(self):
        """Nút hủy chế độ đang dùng (rất cần trên màn hình cảm ứng, nơi không có chuột phải/ESC)."""
        if self.kind and self.cat:
            return pygame.Rect(84 + 136 * len(self._cards()), SCREEN_H - 136, 84, 128)
        if self.bulldoze or (self.expand and not self.kind):
            return pygame.Rect(84, SCREEN_H - 56, 150, 44)
        return None

    def _draw_cancel(self, s):
        r = self._cancel_rect()
        if r:
            ui.glossy(s, r, (200, 90, 70), 12)
            ui.text(s, "✕ Hủy" if self.kind else "✕ Thoát", r.center, 20, (255, 255, 255), "center", shadow=(120, 40, 30))

    def _over_ui(self, pos):
        x, y = pos
        if y < 170 and (x > SCREEN_W - 420 or y < 80):
            return True
        rr = self._resident_rect()
        if rr and rr.collidepoint(pos):
            return True
        if x < 76:
            return True
        if self.cat and y > SCREEN_H - 140 and x < 84 + 136 * len(self._cards()):
            return True
        if self.selected and self._panel_rect().collidepoint(pos):
            return True
        if self.tutorial and self.tutorial.rect().collidepoint(pos):
            return True
        cr = self._cancel_rect()
        if cr and cr.collidepoint(pos):
            return True
        r = self.advice.rect()
        if r and not self.tutorial and not self.selected and r.collidepoint(pos):
            return True
        return False

    def _draw_toasts(self, s):
        y = 100
        for msg, col, ttl in self.toasts:
            lines = ui.wrap(msg, 20, 520)
            h = 22 * len(lines) + 10
            a = int(235 * min(1, ttl)) // 16 * 16 + 11     # chia bậc để dùng lại ảnh đã dựng khi mờ dần
            draw.rect(s, tuple(col) + (min(255, a),), (SCREEN_W // 2 - 280, y, 560, h), border_radius=12)
            for i, l in enumerate(lines):
                ui.text(s, l, (SCREEN_W // 2, y + 16 + i * 22), 20, (255, 255, 255), "center", raw=True)
            y += h + 6

    # ---- ảnh chụp thành phố để chia sẻ
    def capture(self, code_hint=None):
        """Vẽ thành phố (không có bảng điều khiển) kèm thẻ thông tin rồi lưu PNG. Trả về đường dẫn/tên file."""
        st = self.game.stage
        s = st.ui
        c = self.city
        self.r.draw(s, self.camx, self.camy)
        r = pygame.Rect(16, SCREEN_H - 128, 560, 112)
        ui.panel(s, r, (250, 250, 244), 236, 16, (90, 150, 80))
        ui.draw_icon(s, "leaf", r.x + 26, r.y + 24, 12)
        ui.text(s, "GREEN CITY", (r.x + 44, r.y + 12), 24, (40, 100, 40))
        ref = SHARE.level_ref(c.start_level)
        title = SHARE.describe_ref(ref) if ref else c.level.get("name", "")
        ui.text(s, "%s • Thị trưởng %s" % (title, self.game.profile["name"]), (r.x + 190, r.y + 16), 18, (80, 80, 70))
        renew = 0 if c.supply <= 0 else 100 * c.renew_supply / c.supply
        ui.text(s, "Dân %d • Điểm lá %+d • AQI %d • Điện sạch %d%% • Vui %d%% • Lượt %d"
                % (c.pop, c.eco, c.aqi, renew, c.happy * 100, c.turn), (r.x + 18, r.y + 48), 18, (40, 50, 40))
        if c.finished == "win":
            for k in range(3):
                ui.draw_star(s, r.right - 90 + k * 26, r.y + 26, 11, (255, 210, 40) if k < c.stars() else (220, 220, 215))
        hint = code_hint or ("Chơi đúng màn này: Xếp hạng → Chia sẻ → dán mã thách đấu" if ref else "")
        ui.text(s, hint, (r.x + 18, r.y + 78), 16, (40, 110, 130))
        return SHARE.save_png(st.world)











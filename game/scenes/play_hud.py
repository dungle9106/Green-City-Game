"""Màn chơi – phần HUD và bảng thông tin (mixin của PlayScene, xem play.py)."""
import math
import pygame
from .. import audio, achievements as ACH, overlays as OV, access, ui
from ..config import SCREEN_W, SCREEN_H, CATEGORIES
from ..gfx import draw
from ..events import GOOD as GOOD_EVENTS, INFO as EVENT_INFO
from ..tech import INFO as TECH_INFO
from ..citizens import TYPES as CITIZEN_TYPES
from ..render import shade, PREMUL, DAY_TURNS, SEASONS
from ..society import SERVICES, SERVICE_NAMES, SVC_BIT, resident, gap


class PlayHudMixin:
    """Phần vẽ HUD của màn chơi: thanh chỉ số, nút bên trái, thẻ công trình, gợi ý khi đặt, bảng thông tin công trình, thẻ hộ dân, phân tích độ hài lòng, bảng Net Zero."""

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
                    audio.play("error")
                    need = self.city.blueprint_need(k)
                    self.toast("Chưa mở khóa ở màn này" if need is None else "Cần dân số ≥ %d để mở bản vẽ này" % need,
                               (150, 100, 60), 2)
                else:
                    audio.play("click")
                    self.new_cards.discard(k)
                    self.kind = None if self.kind == k else k
                    self.bulldoze = self.expand = False
                    self.selected = None
                return True
        return False

    # ------------------------------------------------------------------ panel thông tin công trình
    def _panel_rect(self):
        return pygame.Rect(SCREEN_W - 290, 176, 280, 440)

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
            bt.enabled = c.money >= cost and c.leaf >= leaf and c.mat >= c.upgrade_mat(b)
            self.buttons.append(bt)
        eco = c.eco_upgrade_cost(b)
        if eco:
            label = "Hạng xanh %d: $%d + %d lá" % (b.eco_lv + 1, eco[0], eco[1])
            bt = ui.Button((pr.x + 14, pr.bottom - 134, pr.w - 28, 36), label, self._do_eco, (50, 150, 120), 19)
            bt.enabled = c.money >= eco[0] and c.leaf >= eco[1]
            self.buttons.append(bt)
        self.buttons.append(ui.Button((pr.x + 14, pr.bottom - 50, pr.w - 28, 36),
                                      "Phá bỏ (hoàn %d$)" % (c.B[b.kind]["cost"] * c.E["demolish_refund"]),
                                      self._do_demolish, (210, 90, 70), 20))

    def _do_upgrade(self):
        ok, why = self.city.upgrade(self.selected)
        audio.play("upgrade" if ok else "error")
        self.toast("Đã nâng cấp!" if ok else why, (40, 120, 50) if ok else (190, 70, 50), 2)
        ACH.check(self.city, self.game.profile)
        self._build_info_buttons()

    def _do_eco(self):
        ok, why = self.city.eco_upgrade(self.selected)
        audio.play("leaf" if ok else "error")
        self.toast("Công trình đã xanh hơn!" if ok else why, (40, 120, 50) if ok else (190, 70, 50), 2)
        ACH.check(self.city, self.game.profile)
        self._build_info_buttons()

    def _do_demolish(self):
        audio.play("demolish")
        self.city.demolish(self.selected)
        self.selected = None
        self.buttons = []

    def _draw_layer_info(self, s):
        """Chú thích màu của lớp bản đồ + giá trị của ô dưới con trỏ."""
        leg = OV.LEGEND[self.layer]
        r = pygame.Rect(84, 100, 250, 34 + 22 * len(leg))
        ui.panel(s, r, (30, 45, 34), 215, 10, (100, 140, 150))
        ui.text(s, OV.NAMES[self.layer], (r.x + 10, r.y + 6), 18, (180, 230, 240))
        for i, (col, label) in enumerate(leg):
            draw.rect(s, access.cb(col), (r.x + 10, r.y + 32 + i * 22, 16, 14), border_radius=3)
            ui.text(s, label, (r.x + 32, r.y + 30 + i * 22), 16, (235, 235, 230))
        t = self.hover_tile
        if t and not self.kind and not self._over_ui(self.mouse):
            msg = OV.describe(self.city, self.layer, t)
            if msg:
                w = ui.font(17).size(msg)[0] + 16
                x = min(self.mouse[0] + 16, SCREEN_W - w - 6)
                ui.rrect(s, pygame.Rect(x, self.mouse[1] + 18, w, 26), (30, 40, 32), 8)
                ui.text(s, msg, (x + 8, self.mouse[1] + 31), 17, (255, 255, 255), "midleft")

    def _draw_land_prices(self, s):
        """Bảng giá nổi trên biển bán đất; lô đang trỏ được làm nổi bật."""
        c = self.city
        hover_p = self.r.expand[0] if self.r.expand else None
        for p, x, y in self.r.sale_pos:
            cost = c.parcel_cost(p)
            label = "$%d" % cost
            w = ui.font(18).size(label)[0] + 30
            rect = pygame.Rect(x - w / 2, y - 26, w, 24)
            hot = p == hover_p
            bg = (40, 120, 50) if c.money >= cost else (170, 60, 50)
            ui.rrect(s, rect.inflate(6, 4) if hot else rect, shade(bg, 1.15) if hot else bg, 10, 2, (255, 240, 170))
            ui.draw_icon(s, "money", rect.x + 13, rect.centery, 7)
            ui.text(s, label, (rect.x + 23, rect.centery), 18, (255, 255, 255), "midleft")
        ui.panel(s, pygame.Rect(SCREEN_W // 2 - 250, SCREEN_H - 50, 500, 40), (60, 46, 30), 220, 12, (200, 160, 90))
        ui.text(s, "MỞ RỘNG ĐẤT • đã mua %d lô • bấm lô viền vàng để mua • ESC thoát" % c.parcels_bought,
                (SCREEN_W // 2, SCREEN_H - 30), 17, (255, 236, 190), "center")

    def _draw_hud(self, s):
        c = self.city
        draw.rect(s, (20, 40, 25, 70), (0, 54, SCREEN_W, 3))            # bóng dưới thanh
        draw.rect(s, (238, 244, 236, 225), (0, 0, SCREEN_W, 54))
        draw.rect(s, (255, 255, 255, 120), (0, 0, SCREEN_W, 22))
        draw.rect(s, (150, 170, 150), (0, 53, SCREEN_W, 1))
        self.btn_menu.draw(s)
        eco_neg = c.eco < 0
        ui.pill(s, (112, 10, 118, 34), "leaf_red" if eco_neg else "leaf", "%+d" % c.eco,
                (255, 120, 110) if eco_neg else (255, 255, 255), (120, 40, 35) if eco_neg else (40, 70, 45))
        ui.pill(s, (238, 10, 112, 34), "people", "%d" % c.pop)
        pc = (255, 255, 255) if c.supply >= c.demand else (255, 130, 110)
        ui.pill(s, (358, 10, 126, 34), "power", "%d/%d" % (c.supply, c.demand), pc)
        d, tot = c.goals_done()
        stars = c.star_preview()   # sao dự kiến nếu hoàn thành ngay bây giờ
        ui.pill(s, (492, 10, 96, 34), "star", "–" if c.free else "%d/3" % stars,
                (255, 230, 120) if stars == 3 and not c.free else (255, 255, 255))
        ui.pill(s, (596, 10, 96, 34), "leaf", "%d" % c.leaf, (200, 255, 180))
        mc = (255, 255, 255) if c.mat >= 10 else (255, 150, 120)
        ui.pill(s, (700, 10, 118, 34), "mat", "%d" % c.mat, mc)
        ui.text(s, "+%d" % c.mat_income, (810, 27), 16, (150, 90, 50), "midright")
        ui.pill(s, (826, 10, 190, 34), "money", "%d" % c.money, (255, 245, 180))
        ui.text(s, "%+d/lượt" % c.net_income, (1006, 27), 20, (40, 130, 50) if c.net_income >= 0 else (196, 52, 40), "midright")
        # dòng phụ: AQI, CO₂, rác, nước, giao thông, độ hài lòng
        y2 = 60
        ui.panel(s, pygame.Rect(112, y2, 700, 30), (30, 45, 34), 170, 12, (100, 130, 100))
        aqi_col = (110, 200, 70) if c.aqi < 50 else (240, 200, 50) if c.aqi < 100 else (240, 140, 50) if c.aqi < 150 else (220, 60, 50)
        ui.text(s, "AQI", (122, y2 + 15), 18, (230, 230, 230), "midleft")
        ui.bar(s, (154, y2 + 9, 70, 12), c.aqi / 300.0, aqi_col)
        ui.text(s, "%d" % c.aqi, (230, y2 + 15), 18, aqi_col, "midleft")
        ui.draw_icon(s, "co2", 276, y2 + 15, 10)
        ui.text(s, "%d (+%.0f/-%.0f)" % (c.co2, c.emissions, c.absorb), (292, y2 + 15), 17, (230, 230, 230), "midleft")
        ui.draw_icon(s, "trash", 420, y2 + 15, 10)
        wc = (230, 230, 230) if c.waste_gen <= c.waste_proc else (255, 160, 120)
        ui.text(s, "%d (+%.0f/-%.0f)" % (c.waste, c.waste_gen, c.waste_proc), (434, y2 + 15), 17, wc, "midleft")
        ui.draw_icon(s, "water", 562, y2 + 14, 9)
        wcol = (230, 230, 230) if c.water_supply >= c.water_demand else (255, 140, 120)
        ui.text(s, "%d/%d" % (c.water_supply, c.water_demand), (576, y2 + 15), 17, wcol, "midleft")
        ui.draw_icon(s, "car", 654, y2 + 15, 9)
        tcol = (230, 230, 230) if c.jam <= 0 else (255, 200, 110) if c.jam < 0.5 else (255, 130, 110)
        ui.text(s, "%d%%" % (c.congestion * 100), (668, y2 + 15), 17, tcol, "midleft")
        ui.text(s, "Vui %d%%" % (c.happy * 100), (722, y2 + 15), 17, (230, 230, 230), "midleft")
        if pygame.Rect(716, y2, 96, 30).collidepoint(self.mouse):
            self._happy_tip = True
        if pygame.Rect(552, y2, 160, 30).collidepoint(self.mouse):
            tip = "Nước: cung %d / cần %d • Giao thông: %d lượt đi / sức chứa %d (trên 85%% là bắt đầu kẹt)" \
                  % (c.water_supply, c.water_demand, c.trips, c.transit_cap)
            self._hud_tip = tip     # vẽ sau cùng để không bị nút khác che
        # sự kiện đang diễn ra
        x, ey = 822, y2 + 2
        for eid, left in c.events.active.items():
            title = EVENT_INFO[eid][0]
            good = eid in GOOD_EVENTS
            w = ui.font(18).size(title)[0] + 46
            if x + w > SCREEN_W - 96:        # tràn sang đồng hồ: xuống dòng dưới, bên trái
                x, ey = 112, y2 + 34
            ui.rrect(s, pygame.Rect(x, ey, w, 26), (50, 140, 60) if good else (190, 70, 50), 12)
            ui.text(s, "%s (%d)" % (title, left), (x + 10, ey + 13), 18, (255, 255, 255), "midleft")
            x += w + 6
        # đồng hồ đếm ngược
        if c.free:
            days = c.turn // DAY_TURNS + 1
            head = ("Net Zero 2050 • Năm %d • Lượt %d" % (c.netzero.year(c), c.turn)) if c.netzero else \
                "Chế độ Tự do • Ngày %d • Lượt %d" % (days, c.turn)
            ui.text(s, head, (SCREEN_W - 20, 18), 20, (40, 60, 44), "midright")
            ui.text(s, "Đã mua %d lô đất • %d công trình" % (c.parcels_bought, len(c.grid)), (SCREEN_W - 20, 40), 16,
                    (110, 90, 40), "midright")
        else:
            left_turns = max(0, c.level["turns"] - c.turn)
            secs = int(left_turns * self.turn_s - self.acc)
            frac = (left_turns - self.acc / self.turn_s) / c.level["turns"]
            ui.ring_timer(s, (SCREEN_W - 46, 44), 36, max(0, frac), "%02d:%02d" % (max(0, secs) // 60, max(0, secs) % 60))
            mode = c.level.get("mode")
            title = {"daily": "Thử thách ngày", "boss": "Màn trùm %d" % (c.level.get("boss", 0) + 1),
                     "run": "Chặng %d/5" % (c.level.get("stage", 0) + 1)}.get(
                mode, c.level.get("name", "") if mode else "Màn %d" % c.level["id"])
            ui.text(s, "%s • Lượt %d/%d" % (title, c.turn, c.level["turns"]), (SCREEN_W - 96, 18), 20,
                    (40, 60, 44), "midright")
            ui.text(s, "★★ nếu xong trước lượt %d" % c.level["star_turns"], (SCREEN_W - 96, 39), 16,
                    (170, 110, 20), "midright")
        if self.r.seasons:      # biểu tượng mùa cạnh đồng hồ
            sx, sy = (SCREEN_W - 22, 74) if c.free else (SCREEN_W - 82, 76)
            draw.circle(s, (40, 50, 44), (sx, sy), 13)
            draw.circle(s, (200, 210, 196), (sx, sy), 13, 2)
            ui.draw_icon(s, "season_" + self.r.season, sx, sy, 8)
            if math.hypot(self.mouse[0] - sx, self.mouse[1] - sy) < 14:
                self._hud_tip = dict(SEASONS)[self.r.season] + " – chỉ là hình ảnh, tắt trong Cài đặt"
        for sp, b in self.speed_buttons:
            b.active = self.speed == sp
            b.draw(s)
            if sp in (2, 4):
                ui.text(s, "x%d" % sp, (b.rect.right - 3, b.rect.bottom - 2), 15, (255, 255, 200), "bottomright")
        self.btn_step.draw(s)
        bt = self.btn_tech
        bt.enabled = c.unlocked("tech")
        bt.active = self.overlay == "tech"
        bt.draw(s)
        cur = c.research.current
        if cur:     # vòng tiến độ nghiên cứu dưới nút
            total = self.game.bal["tech"][cur[0]]["turns"]
            ui.bar(s, (bt.rect.x + 6, bt.rect.bottom - 12, bt.rect.w - 12, 6), 1 - cur[1] / total, (220, 200, 255))
        self.btn_layer.active = bool(self.layer)
        self.btn_layer.draw(s)
        bb = self.btn_budget
        bb.active = self.overlay == "budget"
        bb.draw(s)
        ui.text(s, "Thuế", (bb.rect.centerx, bb.rect.bottom - 12), 15, (255, 250, 220), "center")
        can, why = c.can_undo()
        self.btn_undo.enabled = can
        self.btn_undo.draw(s)
        hud_tips = [(bt, bt.tip if not cur else "Đang nghiên cứu: %s (còn %d lượt)" % (TECH_INFO[cur[0]][0], cur[1])),
                    (self.btn_layer, "Lớp bản đồ (V): " + (OV.NAMES[self.layer] if self.layer else "tắt")),
                    (self.btn_undo, ("Hoàn tác (Z): " + why) if can else why),
                    (self.btn_budget, self.btn_budget.tip)]
        for btn, tip in hud_tips:
            if btn.rect.collidepoint(self.mouse):
                w = ui.font(18).size(tip)[0] + 16
                ui.rrect(s, pygame.Rect(btn.rect.right - w, btn.rect.bottom + 6, w, 26), (30, 40, 32), 8)
                ui.text(s, tip, (btn.rect.right - w + 8, btn.rect.bottom + 19), 18, (255, 255, 255), "midleft")
        # mục tiêu thu gọn
        gy = 172
        if c.netzero:
            if not self.selected:
                self._draw_netzero(s, gy)
        elif c.free:
            if not self.selected:
                ui.panel(s, pygame.Rect(SCREEN_W - 230, gy, 216, 104), (30, 45, 34), 170, 10, (100, 130, 100))
                ui.text(s, "Chế độ Tự do", (SCREEN_W - 220, gy + 4), 18, (255, 240, 170))
                for i, line in enumerate(("Xây tùy thích, không giới hạn", "E: mở rộng đất • R: nghiên cứu",
                                          "Dân tối đa: %d" % c.stats["max_pop"])):
                    ui.text(s, line, (SCREEN_W - 220, gy + 28 + i * 22), 16, (230, 235, 225))
        elif not self.selected:
            ui.panel(s, pygame.Rect(SCREEN_W - 230, gy, 216, 66 + 22 * tot), (30, 45, 34), 170, 10, (100, 130, 100))
            ui.text(s, "Mục tiêu (G)  %d/%d" % (d, tot), (SCREEN_W - 220, gy + 4), 18, (255, 240, 170))
            for i, (label, ok, v, val, op) in enumerate(c.goal_status()):
                col = (150, 240, 120) if ok else (235, 235, 235)
                ui.text(s, ("✓ " if ok else "• ") + label, (SCREEN_W - 220, gy + 24 + i * 22), 17, col)
            y = gy + 26 + tot * 22
            L = c.level
            for k, (ok, label) in enumerate(((c.turn <= L["star_turns"], "★2: xong trước lượt %d" % L["star_turns"]),
                                             (c.eco >= L["eco_star"], "★3: điểm lá ≥ %d" % L["eco_star"]))):
                ui.text(s, label, (SCREEN_W - 220, y + k * 20), 16, (255, 220, 110) if ok else (170, 170, 160))
        else:
            ui.panel(s, pygame.Rect(SCREEN_W - 230, gy, 216, 22), (30, 45, 34), 170, 10, (100, 130, 100))
            ui.text(s, "Mục tiêu (G)  %d/%d" % (d, tot), (SCREEN_W - 220, gy + 4), 18, (255, 240, 170))

    def _draw_left(self, s):
        for cid, b in self.cat_buttons:
            b.active = self.cat == cid
            b.draw(s)
        for i, b in enumerate(self.round_buttons):
            b.active = (i == 3 and self.bulldoze) or (i == 0 and self.expand)
            b.enabled = i != 0 or bool(self.city.margin)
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
            draw.rect(s, (60, 70, 62), r.move(0, 3), border_radius=12)
            ui.rrect(s, r, (255, 255, 250) if unlocked else (190, 190, 185), 12, 3,
                     (255, 210, 40) if sel else (150, 165, 150))
            fw, fh = c.foot(k)                # sơ đồ số ô công trình chiếm
            cell = 6
            draw.rect(s, (230, 236, 226), (r.x + 6, r.y + 6, 2 * cell + 8, 2 * cell + 8), border_radius=3)
            for i in range(fw):
                for j in range(fh):
                    draw.rect(s, (96, 150, 90), (r.x + 10 + i * (cell + 0.5), r.y + 10 + j * (cell + 0.5), cell - 1, cell - 1))
            sc =self.game.book.thumb(k, int((r.w - 16) * s.R), int(74 * s.R))
            s.raw.blit(sc, sc.get_rect(midbottom=s.pt(r.centerx, r.y + 90)), special_flags=PREMUL)
            if unlocked:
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
            m = c.mat_of(k)
            if m:   # vật liệu cần để xây
                ui.rrect(s, pygame.Rect(r.x + 30, r.y + 6, 48, 18), (240, 236, 220), 8)
                ui.draw_icon(s, "mat", r.x + 41, r.y + 13, 6)
                ui.text(s, "%d" % m, (r.x + 51, r.y + 15), 16, (40, 120, 40) if c.mat >= m else (200, 60, 50), "midleft")
            if not unlocked:
                draw.rect(s, (40, 46, 42, 150), r, border_radius=12)
                need = c.blueprint_need(k)
                cx = r.centerx
                draw.circle(s, (232, 232, 226), (cx, r.y + 38), 13, 4)     # ổ khóa
                draw.rect(s, (232, 232, 226), (cx - 18, r.y + 40, 36, 28), border_radius=4)
                draw.circle(s, (70, 76, 72), (cx, r.y + 52), 4)
                ui.text(s, "Chưa có ở màn này" if need is None else "Cần dân ≥ %d" % need, (cx, r.y + 92), 19,
                        (255, 240, 200), "center", shadow=(30, 30, 30))
            if k in self.new_cards:
                ui.rrect(s, pygame.Rect(r.right - 46, r.y + 6, 40, 18), (230, 80, 60), 6)
                ui.text(s, "MỚI", (r.right - 26, r.y + 15), 15, (255, 255, 255), "center")
        if self.cat:
            name = dict(CATEGORIES)[self.cat]
            ui.text(s, name, (88, SCREEN_H - 150), 20, (255, 255, 255), "midleft", shadow=(0, 0, 0))

    def _draw_place_tip(self, s):
        c = self.city
        d = c.B[self.kind]
        fw, fh = c.foot(self.kind)
        W_, G_, R_, Y_ = (255, 255, 255), (150, 240, 120), (255, 140, 120), (255, 230, 120)
        lines = [(d["name"] + ("  (%d×%d ô)" % (fw, fh) if fw * fh > 1 else ""), Y_),
                 ("Giá: $%d + %d vật liệu" % (c.cost_of(self.kind), c.mat_of(self.kind)), W_)]
        pv = self._preview()
        if pv:
            lines.append(("Nếu xây ở đây:", (180, 220, 255)))
            for label, v, good_up, fmt in (("Sức chứa dân", pv["capacity"], True, "%+d"),
                                           ("Thu nhập/lượt", pv["net_income"], True, "%+d"),
                                           ("Điểm lá", pv["eco"], True, "%+d"),
                                           ("Điện dư", pv["supply"] - pv["demand"], True, "%+d"),
                                           ("Nước dư", pv["water_supply"] - pv["water_demand"], True, "%+d"),
                                           ("Kẹt xe", pv["congestion"] * 100, False, "%+d%%"),
                                           ("Độ hài lòng", pv["happy"] * 100, True, "%+d%%"),
                                           ("CO₂ mỗi lượt", pv["emissions"] - pv["absorb"], False, "%+.1f"),
                                           ("Rác mỗi lượt", pv["waste_gen"] - pv["waste_proc"], False, "%+.1f")):
                if abs(v) >= 0.5:
                    lines.append(("  %s: %s" % (label, fmt % v), G_ if (v > 0) == good_up else R_))
            if pv["abandon"]:
                lines.append(("  ⚠ %d công trình lân cận sẽ bị BỎ HOANG!" % pv["abandon"], (255, 110, 90)))
        else:
            lines += [("Tiền thuê/lãi: %+d   Điện: %+d" % (d["income"], c.energy_of(self.kind)), W_),
                      ("CO₂: %+g   Lá: %+d   Rác: %+g" % (d["co2"], d["eco"], d["waste"]), W_)]
        extra = []
        if d.get("mat_prod"):
            extra.append("Sản xuất vật liệu: +%d/lượt (khi đủ điện)" % d["mat_prod"])
        extra += self._special_lines(d)
        if d.get("water"):
            extra.append("Cấp nước: +%d" % d["water"])
        elif c.bal.get("water") and d["cat"] in c.bal["water"]["use"] and not pv:
            extra.append("Dùng nước: −%g" % c.bal["water"]["use"][d["cat"]])
        if d.get("transit"):
            extra.append("Chở thêm %d lượt đi lại mỗi lượt (giảm kẹt xe)" % d["transit"])
        rad = c.society.svc_radius(self.kind)
        if rad:
            svc = c.society.service_of(self.kind)
            extra.append("Phủ sóng %s bán kính %d ô (vùng sáng trên bản đồ)" % (SERVICE_NAMES[svc].lower(), rad))
        if d.get("jobs"):
            extra.append("Tạo %d chỗ làm việc" % d["jobs"])
        if d.get("noise") and d["noise"]["v"]:
            n = d["noise"]
            extra.append(("Gây ồn %+g cho nhà trong %d ô" if n["v"] > 0 else "Làm dịu tiếng ồn %g trong %d ô")
                         % (abs(n["v"]) if n["v"] < 0 else n["v"], n["radius"]))
        if d.get("water_pol"):
            extra.append("Làm bẩn %g nguồn nước sạch mỗi lượt" % d["water_pol"])
        if d.get("water_treat"):
            extra.append("Lọc %g nước bẩn" % d["water_treat"])
        if d["upkeep"]:
            extra.append("Phí duy trì: $%d/lượt" % d["upkeep"])
        a = d.get("aura")
        if a:
            extra.append(("Lan tỏa r=%d: tiền thuê +%d%%, lá %+d" % (a["radius"], a["rent"] * 100, a["eco"])))
        if d["income"] > 0 and not pv:
            extra.append("Hoàn vốn ~%d lượt khi đủ dân và điện" % math.ceil(c.cost_of(self.kind) / d["income"]))
        if d.get("levels") and not pv:
            extra.append("Nâng cấp bằng tiền + vật liệu" + (" + lá xanh" if d["levels"][0]["leaf"] else ""))
        lines += [(t, W_) for t in extra]
        lines.append(("Chuột phải / ESC: hủy" + ("" if pv else " • trỏ vào ô trống để xem tác động"), (190, 200, 190)))
        x, y = self.mouse[0] + 18, self.mouse[1] + 18
        w = max(ui.font(18).size(t)[0] for t, _c in lines) + 20
        x = min(x, SCREEN_W - w - 6)
        y = min(y, SCREEN_H - 21 * len(lines) - 16)
        ui.panel(s, pygame.Rect(x, y, w, 21 * len(lines) + 10), (30, 40, 32), 225, 10, (120, 160, 110))
        for i, (t, col) in enumerate(lines):
            ui.text(s, t, (x + 10, y + 6 + i * 21), 18 if i else 20, col)

    def _preview(self):
        """Tác động dự kiến khi đặt công trình đang chọn tại ô đang trỏ (có bộ nhớ đệm)."""
        c, t = self.city, self.hover_tile
        if not t or self._over_ui(self.mouse):
            return None
        ax, ay = c.snap(self.kind, *t)
        if not c.fits(self.kind, ax, ay):
            return None
        key = (self.kind, ax, ay, c.turn, len(c.decisions), len(c.owned), round(c.pop))
        if self._pv[0] != key:
            self._pv = (key, c.preview(self.kind, ax, ay))
        return self._pv[1]

    def _special_lines(self, d):
        """Hiệu ứng toàn thành phố của trường học, trạm sạc, trạm pin (có trần cộng dồn)."""
        caps = self.game.bal.get("building_caps", {})
        out = []
        for key, fmt in (("happy", "Dân vui hơn +%d%% (cộng dồn tối đa +%d%%)"),
                         ("traffic_cut", "Khói xe cả thành phố −%d%% (cộng dồn tối đa −%d%%)"),
                         ("renew_boost", "Điện gió/mặt trời +%d%% (cộng dồn tối đa +%d%%)")):
            if d.get(key):
                out.append(fmt % (d[key] * 100, caps.get(key, 1) * 100))
        return out

    def _draw_info(self, s):
        c = self.city
        b = self.selected
        d = c.B[b.kind]
        pr = self._panel_rect()
        req = c.requests.of(b)
        if req:     # yêu cầu của dân gắn với công trình này
            br = pygame.Rect(pr.x, pr.bottom + 6, pr.w, 44)
            ui.rrect(s, br, (230, 240, 255), 12, 2, (90, 130, 200))
            ui.text_block(s, "Người dân: \"%s\" (còn %d lượt)" % (CITIZEN_TYPES[req["type"]][0], req["left"]),
                          (br.x + 10, br.y + 4), 16, br.w - 20, (40, 70, 120), gap=0)
        ui.panel(s, pr, (246, 248, 240), 240, 14)
        name = d["levels"][b.level - 1]["name"] if b.level else d["name"]
        ui.text(s, name, (pr.x + 14, pr.y + 12), 26, (40, 60, 40))
        if c.is_broken(b):
            ui.text(s, "ĐÃ HỎNG – phá dỡ để xây công trình mới!", (pr.x + 14, pr.y + 40), 17, (200, 60, 50))
        elif b.abandoned:
            ui.text(s, "BỊ BỎ HOANG – ô nhiễm lân cận quá nặng!", (pr.x + 14, pr.y + 40), 17, (200, 60, 50))
        elif c.is_worn(b):
            ui.text(s, "XUỐNG CẤP (độ bền %d%%) – thu nhập -%d%%" % (b.cond, round((1 - c.wear_mult(b)) * 100)),
                    (pr.x + 14, pr.y + 40), 17, (210, 120, 30))
        elif c.wear_rate(b) > 0:
            ui.text(s, "Độ bền %d%% (-%g mỗi lượt)" % (b.cond, c.wear_rate(b)), (pr.x + 14, pr.y + 40), 17,
                    (70, 120, 80))
        soc = c.society
        rows = [("Thu nhập/lượt", "%+.0f" % b.income), ("Hệ số tiền thuê", "x%.2f" % b.rent_mult),
                ("Môi trường lân cận", "%+.0f" % b.local_eco),
                ("Điện / Điểm lá", "%+d / %+d" % (c.energy_of(b.kind), d["eco"])),
                ("CO₂ / Rác", "%+g / %+g" % (d["co2"], d["waste"]))]
        if d["pop"]:
            rows.insert(0, ("Sức chứa dân", "%d" % (d["pop"] * c.mult(b))))
        if d["cat"] in ("res", "com") and soc.N:
            rows.append(("Tiếng ồn", "%.1f%s" % (soc.noise_at(c, b), " (thuê −%d%%)" % round((1 - soc.noise_rent(c, b)) * 100)
                                                if d["cat"] == "res" and soc.noise_rent(c, b) < 0.995 else "")))
        if d.get("jobs") and soc.J:
            rows.append(("Chỗ làm việc", "%d" % round(d["jobs"] * c.mult(b) ** 0.5)))
        rad = soc.svc_radius(b.kind)
        if rad:
            bit = SVC_BIT[soc.service_of(b.kind)]
            homes = [h for h in c.grid.values() if c.B[h.kind]["cat"] == "res" and c.B[h.kind]["pop"] > 0
                     and h.svc & bit and gap(b.x, b.y, b.w, b.h, h.x, h.y, h.w, h.h) <= rad]
            rows.append(("Bán kính phủ sóng", "%d ô" % rad))
            rows.append(("Nhà ở được phục vụ", "%d (%d dân)" % (len(homes), sum(c.B[h.kind]["pop"] * c.mult(h) for h in homes))))
        if d.get("mat_prod"):
            rows.insert(0, ("Vật liệu/lượt", "+%d" % d["mat_prod"]))
        if d.get("happy"):
            rows.append(("Độ hài lòng (cả TP)", "+%d%%" % (d["happy"] * 100)))
        if d.get("traffic_cut"):
            rows.append(("Khói xe (cả TP)", "−%d%%" % (d["traffic_cut"] * 100)))
        if d.get("renew_boost"):
            rows.append(("Điện tái tạo thêm", "+%d" % round(c.battery_bonus)))
        if d.get("water"):
            rows.append(("Cấp nước", "+%d" % d["water"]))
        if d.get("transit"):
            rows.append(("Sức chở", "+%d lượt đi" % d["transit"]))
        for i, (k, v) in enumerate(rows):
            ui.text(s, k, (pr.x + 14, pr.y + 62 + i * 22), 19, (90, 100, 90))
            ui.text(s, v, (pr.right - 14, pr.y + 62 + i * 22), 19, (40, 50, 40), "topright")
        u = c.upgrade_cost(b)
        if u:
            um = c.upgrade_mat(b)
            price = "Nâng cấp: $%d" % u[0] + (" + %d VL" % um if um else "") + (" + %d lá" % u[1] if u[1] else "")
            ui.text(s, price, (pr.x + 14, pr.bottom - 158), 17, (60, 110, 60))
            gain = c.upgrade_gain(b)
            if gain > 0:
                ui.text(s, "%+d/lượt, hoàn vốn ~%d lượt" % (gain, math.ceil(u[0] / gain)), (pr.x + 14, pr.bottom - 180), 18,
                        (30, 110, 120))
        cfg = self.game.bal.get("eco_upgrade")
        if cfg and d["cat"] in cfg["cats"]:
            tiers = len(cfg["tiers"])
            fx = c.eco_fx(b)
            ui.text_block(s, "Hạng xanh %d/%d: CO₂ %d%%, rác %d%%, điện %d%%, điểm lá %+d"
                          % (b.eco_lv, tiers, fx["co2"] * 100, fx["waste"] * 100, fx["energy"] * 100, fx["eco"]),
                          (pr.x + 14, pr.bottom - 224), 17, pr.w - 28, (40, 120, 90))

    def _resident_rect(self):
        b = self.selected
        c = self.city
        if not b or self.overlay or (b.x, b.y) not in c.grid or c.B[b.kind]["cat"] != "res" \
                or not c.B[b.kind]["pop"] or b.abandoned:
            return None
        pr = self._panel_rect()
        return pygame.Rect(pr.x - 282, pr.y, 272, 214)

    def _draw_resident(self, s):
        c = self.city
        r = self._resident_rect()
        info = resident(c, self.selected)
        ui.panel(s, r, (252, 248, 236), 245, 14, (200, 170, 110))
        ui.text(s, info["name"], (r.x + 12, r.y + 10), 20, (90, 60, 30))
        ui.text(s, "%d người • %s" % (info["size"], info["job"]), (r.x + 12, r.y + 36), 16, (90, 90, 80))
        ui.draw_icon(s, "happy", r.x + 22, r.y + 70, 9)
        ui.bar(s, (r.x + 38, r.y + 64, 140, 12), min(1.0, info["mood"]),
               (110, 200, 80) if info["mood"] >= 0.9 else (240, 170, 50) if info["mood"] >= 0.7 else (220, 80, 60))
        ui.text(s, "Vui %d%%" % (info["mood"] * 100), (r.x + 186, r.y + 70), 15, (90, 90, 80), "midleft")
        soc = c.society
        x = r.x + 12
        for svc in SERVICES:
            if not soc.S.get(svc):
                continue
            ok = bool(self.selected.svc & SVC_BIT[svc])
            need = soc.need[svc] > 0
            label = ("✓ " if ok else "✗ " if need else "· ") + SERVICE_NAMES[svc]
            w = ui.font(15).size(label)[0] + 14
            ui.rrect(s, pygame.Rect(x, r.y + 88, w, 22), (220, 240, 220) if ok else (255, 226, 214) if need else (236, 236, 230), 8)
            ui.text(s, label, (x + 7, r.y + 99), 15, (40, 110, 50) if ok else (180, 70, 50) if need else (140, 140, 130),
                    "midleft")
            x += w + 6
        ui.rrect(s, pygame.Rect(r.x + 10, r.y + 120, r.w - 20, r.h - 130), (255, 255, 252), 10, 1, (220, 210, 180))
        ui.text_block(s, "\u201c%s\u201d" % info["thought"], (r.x + 20, r.y + 128), 17, r.w - 40, (80, 70, 50), gap=0)

    def _draw_happy_tip(self, s):
        """Bảng phân tích vì sao dân vui / không vui (rê chuột lên ô "Vui" trên HUD)."""
        c = self.city
        parts = [(k, v) for k, v in getattr(c, "happy_parts", {}).items() if abs(v) >= 0.005]
        parts.sort(key=lambda kv: kv[1])
        r = pygame.Rect(600, 96, 300, 56 + 22 * max(1, len(parts)))
        ui.panel(s, r, (30, 40, 32), 235, 10, (120, 160, 110))
        ui.text(s, "Độ hài lòng %d%% (gốc 100%%)" % (c.happy * 100), (r.x + 12, r.y + 8), 18, (255, 240, 170))
        for i, (k, v) in enumerate(parts):
            ui.text(s, k, (r.x + 14, r.y + 36 + i * 22), 16, (230, 235, 225))
            ui.text(s, "%+.1f%%" % (v * 100), (r.right - 14, r.y + 36 + i * 22), 16,
                    (150, 240, 120) if v > 0 else (255, 150, 120), "topright")
        if not parts:
            ui.text(s, "Không có yếu tố nào đáng kể", (r.x + 14, r.y + 36), 16, (230, 235, 225))
        ui.text(s, "Dân chỉ ở kín nhà khi hài lòng ≥ 100%", (r.x + 12, r.bottom - 22), 15, (190, 200, 190))

    def _draw_netzero(self, s, gy):
        c = self.city
        nz = c.netzero
        st = nz.status(c)
        r = pygame.Rect(SCREEN_W - 230, gy, 216, 32 + 40 * len(st))
        ui.panel(s, r, (30, 45, 34), 180, 10, (80, 150, 120))
        ui.text(s, "Net Zero • %d/%d cột mốc" % (len(nz.done), len(st)), (r.x + 10, r.y + 6), 18, (170, 240, 200))
        for i, (mid, year, label, state) in enumerate(st):
            y = r.y + 30 + i * 40
            col = {"done": (150, 240, 120), "missed": (255, 150, 120), "ok_now": (255, 230, 120)}.get(state, (230, 235, 225))
            mark = {"done": "✓", "missed": "✗", "ok_now": "◆"}.get(state, "•")
            ui.text(s, "%s %d%s" % (mark, year, " (đạt %d)" % nz.done[mid] if state == "done" else ""), (r.x + 10, y), 17, col)
            ui.text(s, label if len(label) < 34 else label[:32] + "…", (r.x + 22, y + 19), 14, (200, 210, 200))

"""Màn chơi – các bảng phủ: chính sách, nghiên cứu, dashboard, ngân sách… (mixin của PlayScene, xem play.py)."""
import math
import pygame
from .. import audio, storage, achievements as ACH, ui
from ..config import SCREEN_W, SCREEN_H
from ..gfx import draw
from ..levels import PHASES, UNLOCKS as LEVEL_UNLOCKS
from ..events import DECISIONS, decision_detail, INFO as EVENT_INFO
from ..tech import BRANCHES as TECH_BRANCHES, INFO as TECH_INFO, describe as tech_describe
from ..policies import DESCRIPTIONS as POLICY_DESC, ORDER as POLICY_IDS
from ..netzero import MILESTONES as NZ_MILESTONES
from ..society import SECTORS, SECTOR_NAMES, SERVICES, SERVICE_NAMES
from . import menus, settings


class PlayOverlayMixin:
    """Các bảng phủ của màn chơi (giới thiệu, tạm dừng, sự kiện, nghiên cứu, chính sách, mục tiêu, dashboard, ngân sách & thuế) và nút của chúng."""

    # ------------------------------------------------------------------ overlay
    def _overlay_rect(self):
        if self.overlay == "dash":
            return pygame.Rect(80, 60, SCREEN_W - 160, SCREEN_H - 100)
        if self.overlay == "policy":
            return pygame.Rect(SCREEN_W // 2 - 450, 66, 900, 610)
        if self.overlay == "tech":
            return pygame.Rect(SCREEN_W // 2 - 440, 70, 880, 590)
        if self.overlay == "goals":
            return pygame.Rect(SCREEN_W // 2 - 300, 120, 600, 370)
        if self.overlay == "budget":
            return pygame.Rect(SCREEN_W // 2 - 470, 62, 940, 620)
        if self.overlay in ("intro", "nz_intro"):
            return pygame.Rect(SCREEN_W // 2 - 300, 90, 600, 510)
        return pygame.Rect(SCREEN_W // 2 - 280, 130, 560, 420)

    def overlay_buttons(self):
        soc = self.city.society
        key = (self.overlay, self.city.turn, self.city.money // 50, int(self.city.leaf), int(self.city.mat),
               tuple(soc.tax.values()), tuple(soc.export.values()))
        if not hasattr(self, "_ob_cache") or self._ob_cache[0] != key:
            self._ob_cache = (key, self._make_overlay_buttons())
        return self._ob_cache[1]

    def _make_overlay_buttons(self):
        r = self._overlay_rect()
        B = ui.Button
        g = self.game
        if self.overlay in ("intro", "nz_intro"):
            return [B((r.centerx - 100, r.bottom - 64, 200, 46), "Bắt đầu!", self._close, (90, 185, 70), 30)]
        if self.overlay == "menu":
            y = r.y + 110
            return [B((r.centerx - 140, y, 280, 46), "Tiếp tục", self._close, (90, 185, 70), 28),
                    B((r.centerx - 140, y + 58, 280, 46), "Chơi lại màn này", self._restart, (230, 160, 50), 26),
                    B((r.centerx - 140, y + 116, 280, 46), "Chọn màn khác (đã lưu)",
                      lambda: self._leave(menus.LevelSelectScene(g)), (70, 150, 220), 24),
                    B((r.centerx - 140, y + 174, 280, 46), "Về menu chính (đã lưu)",
                      lambda: self._leave(menus.MenuScene(g)), (150, 150, 150), 24),
                    B((r.centerx - 140, y + 232, 280, 46), "Cài đặt", lambda: g.goto(settings.SettingsScene(g, self)),
                      (120, 130, 150), 24)]
        if self.overlay == "event":
            d = self.city.events.pending_decision
            if not d:
                return [B((r.centerx - 80, r.bottom - 64, 160, 44), "Đóng", self._close, (90, 185, 70), 26)]
            pay_lbl, skip_lbl = DECISIONS[d["id"]]
            pay = B((r.x + 40, r.bottom - 70, 230, 48), pay_lbl % d["cost"],
                    lambda: self._resolve(True), (90, 185, 70), 22)
            pay.enabled = self.city.money >= d["cost"]
            return [pay, B((r.right - 270, r.bottom - 70, 230, 48), skip_lbl,
                           lambda: self._resolve(False), (210, 90, 70), 22)]
        if self.overlay == "tech":
            res = self.city.research
            out = []
            for tid, cr in self._tech_cells(r):
                st = res.state(tid)
                cfg = g.bal["tech"][tid]
                if st == "done":
                    lbl, col = "Đã xong ✓", (60, 150, 80)
                elif st == "running":
                    lbl, col = "Còn %d lượt…" % res.current[1], (130, 100, 190)
                elif st == "locked":
                    lbl, col = "Cần: " + TECH_INFO[cfg["req"]][0], (150, 150, 150)
                else:
                    lbl, col = "Nghiên cứu: %d lá" % res.cost(self.city, tid), (130, 100, 190)
                b = B((cr.x + 12, cr.bottom - 44, cr.w - 24, 34), lbl, lambda t=tid: self._research(t), col, 17)
                b.enabled = st == "ready" and not res.current and self.city.leaf >= res.cost(self.city, tid) \
                    and self.city.unlocked("tech")
                out.append(b)
            out.append(B((r.right - 160, r.y + 16, 140, 38), "Đóng", self._close, (120, 130, 120), 22))
            return out
        if self.overlay == "policy":
            out = []
            for i, pid in enumerate(POLICY_IDS):
                cfg = g.bal["policies"][pid]
                on = self.city.policies.is_on(pid)
                lbl = ("Thêm ($%d)" % cfg["cost"]) if pid == "reforest" else \
                    ("Tắt" if on else ("Bật" + (" ($%d)" % cfg["cost"] if cfg["cost"] else "")))
                cr = self._policy_cell(r, i)
                b = B((cr.right - 150, cr.y + 8, 138, 34), lbl, lambda p=pid: self._policy(p),
                      (210, 90, 70) if on and pid != "reforest" else (90, 185, 70), 19)
                b.enabled = self.city.unlocked("policy:" + pid)
                out.append(b)
            out.append(B((r.right - 160, r.bottom - 50, 140, 38), "Đóng", self._close, (120, 130, 120), 24))
            return out
        if self.overlay == "budget":
            return self._budget_buttons(r)
        if self.overlay in ("dash", "goals"):
            return [B((r.right - 120, r.y + 12, 104, 34), "Đóng", self._close, (120, 130, 120), 22)]
        return []

    def _close(self):
        self.overlay = None
        self._ob_cache = (None, None)

    def _restart(self):
        from .play import PlayScene
        self.game.profile.pop("resume", None)
        storage.save(self.game.profile)
        self.game.goto(PlayScene(self.game, self.level))

    def _resolve(self, pay):
        self.city.resolve_event(pay)
        ACH.check(self.city, self.game.profile)
        self._close()

    @staticmethod
    def _tech_cells(r):
        w = (r.w - 80) // 3
        for col, (_name, ids) in enumerate(TECH_BRANCHES):
            for row, tid in enumerate(ids):
                yield tid, pygame.Rect(r.x + 20 + col * (w + 20), r.y + 128 + row * 150, w, 124)

    def _research(self, tid):
        ok, why = self.city.start_research(tid)
        audio.play("policy" if ok else "error")
        self.toast(("Bắt đầu nghiên cứu: " + TECH_INFO[tid][0]) if ok else why,
                   (90, 70, 160) if ok else (190, 70, 50), 2.5)
        self._ob_cache = (None, None)

    def _policy(self, pid):
        ok, why = self.city.toggle_policy(pid)
        audio.play("policy" if ok else "error")
        if not ok:
            self.toast(why, (190, 70, 50), 2)
        else:
            ACH.check(self.city, self.game.profile)
        self._ob_cache = (None, None)

    # ---- ngân sách, thuế, giao thương
    def _tax(self, sector, delta):
        c = self.city
        if c.set_tax(sector, c.society.tax[sector] + delta):
            audio.play("click")
        else:
            audio.play("error")
        self._ob_cache = (None, None)

    def _export(self, what):
        ok, why = self.city.toggle_export(what)
        audio.play("policy" if ok else "error")
        if not ok:
            self.toast(why, (190, 70, 50), 2)
        self._ob_cache = (None, None)

    def _trade_mat(self, sell):
        ok, msg = self.city.trade_mat(sell)
        audio.play("coin" if ok else "error")
        self.toast(msg, (40, 120, 50) if ok else (190, 70, 50), 2)
        self._ob_cache = (None, None)

    def _budget_buttons(self, r):
        B = ui.Button
        c = self.city
        soc = c.society
        out = [B((r.right - 120, r.y + 12, 104, 34), "Đóng", self._close, (120, 130, 120), 22)]
        if soc.T:
            for i, sec in enumerate(SECTORS):
                y = r.y + 112 + i * 62
                lo = B((r.x + 250, y, 40, 34), "−", lambda k=sec: self._tax(k, -1), (210, 110, 80), 26)
                hi = B((r.x + 370, y, 40, 34), "+", lambda k=sec: self._tax(k, 1), (90, 170, 90), 26)
                lo.enabled = soc.tax[sec] > soc.T["min"]
                hi.enabled = soc.tax[sec] < soc.T["max"]
                out += [lo, hi]
            out.append(B((r.x + 24, r.y + 300, 180, 32), "Về mặc định 10%", self._tax_reset, (130, 140, 130), 18))
        if soc.TR:
            open_ = soc.trade_open(c)
            x0, y = r.x + 500, r.y + 488
            for j, what in enumerate(("power", "water")):
                on = soc.export[what]
                bt = B((x0 + j * 212, y, 200, 34), ("Ngừng bán " if on else "Bán ") + ("điện dư" if what == "power" else "nước dư"),
                       lambda w=what: self._export(w), (210, 90, 70) if on else (60, 140, 200), 18)
                bt.enabled = open_
                out.append(bt)
            lot = soc.TR["lot"]
            sell = B((x0, y + 44, 200, 34), "Bán %d vật liệu (+$%d)" % (lot, lot * soc.TR["mat_sell"]),
                     lambda: self._trade_mat(True), (150, 110, 60), 17)
            buy = B((x0 + 212, y + 44, 200, 34), "Mua %d vật liệu (−$%d)" % (lot, lot * soc.TR["mat_buy"]),
                    lambda: self._trade_mat(False), (150, 110, 60), 17)
            sell.enabled = open_ and c.mat >= lot
            buy.enabled = open_ and c.money >= lot * soc.TR["mat_buy"]
            out += [sell, buy]
        return out

    def _tax_reset(self):
        c = self.city
        for sec in SECTORS:
            c.set_tax(sec, c.society.T["default"])
        audio.play("click")
        self._ob_cache = (None, None)

    def _ov_budget(self, s, r):
        c = self.city
        soc = c.society
        ui.panel(s, r, (248, 246, 236), 250, 18, (200, 160, 60))
        ui.text(s, "Ngân sách, thuế & giao thương", (r.x + 24, r.y + 18), 32, (120, 80, 20))
        # ---- cột trái: thuế
        ui.text(s, "Thuế suất", (r.x + 24, r.y + 70), 24, (80, 60, 30))
        if soc.T:
            ui.text(s, "Thuế cao: thu nhiều tiền, dân kém vui. Thuế thấp: ngược lại.", (r.x + 150, r.y + 76), 16,
                    (120, 110, 90))
            for i, sec in enumerate(SECTORS):
                y = r.y + 112 + i * 62
                ui.text(s, SECTOR_NAMES[sec], (r.x + 24, y + 17), 22, (50, 50, 40), "midleft")
                ui.rrect(s, pygame.Rect(r.x + 296, y, 68, 34), (255, 255, 250), 8, 2, (200, 190, 160))
                t = soc.tax[sec]
                col = (40, 50, 40) if t == soc.T["default"] else (200, 90, 40) if t > soc.T["default"] else (40, 130, 60)
                ui.text(s, "%d%%" % t, (r.x + 330, y + 17), 24, col, "center")
                inc = (soc.tax_mult(sec) - 1) * 100
                hp = -(t - soc.T["default"]) * soc.T["happy_per_pt"][sec] * 100
                ui.text(s, "Thu %+d%%  •  Vui %+.1f%%" % (inc, hp), (r.x + 24, y + 44), 16,
                        (40, 130, 60) if inc >= 0 else (190, 80, 50))
        # ---- cột trái dưới: việc làm & dịch vụ
        draw.line(s, (220, 210, 180), (r.x + 24, r.y + 404), (r.right - 24, r.y + 404), 2)
        y = r.y + 416
        ui.text(s, "Việc làm & dịch vụ công", (r.x + 24, y), 24, (80, 60, 30))
        if soc.J:
            ui.draw_icon(s, "job", r.x + 34, y + 44, 9)
            ui.text(s, "Chỗ làm %d • Người lao động %d • Thất nghiệp %d%%" % (soc.jobs, soc.workers, soc.unemployment * 100),
                    (r.x + 52, y + 44), 18, (190, 80, 50) if soc.unemployment > soc.J["tolerance"] else (50, 60, 50), "midleft")
            if soc.labor_fill < 0.98:
                ui.text(s, "Thiếu người làm: thương mại/công nghiệp chỉ chạy %d%% (thu −%d%%)"
                        % (soc.labor_fill * 100, (1 - soc.labor_mult()) * 100), (r.x + 52, y + 68), 16, (190, 110, 40), "midleft")
        for k, svc in enumerate(SERVICES):
            if not soc.S.get(svc):
                continue
            yy = y + 104 + k * 28
            need = soc.need[svc]
            ui.text(s, SERVICE_NAMES[svc], (r.x + 34, yy), 18, (50, 60, 50), "midleft")
            ui.bar(s, (r.x + 120, yy - 6, 160, 12), soc.coverage[svc],
                   (90, 180, 90) if soc.coverage[svc] >= 0.8 or need <= 0 else (240, 160, 50))
            note = "chưa cần (dân < %d)" % soc.S[svc]["min_pop"] if need <= 0 else "phủ %d%% nhà ở" % (soc.coverage[svc] * 100)
            ui.text(s, note, (r.x + 292, yy), 16, (110, 110, 100), "midleft")
        # ---- cột phải: thu chi mỗi lượt
        x0 = r.x + 500
        ui.text(s, "Thu chi mỗi lượt", (x0, r.y + 70), 24, (80, 60, 30))
        P = getattr(c, "income_parts", {})
        rows = [("Tiền thuê nhà ở", P.get("res", 0)), ("Thương mại", P.get("com", 0)), ("Công nghiệp", P.get("ind", 0)),
                ("Thuế carbon", P.get("carbon", 0)), ("Bán điện, nước", P.get("trade", 0)),
                ("Duy trì công trình", P.get("upkeep_b", 0)), ("Duy trì chính sách", P.get("upkeep_p", 0))]
        top = max(1.0, max(abs(v) for _, v in rows))
        for i, (label, v) in enumerate(rows):
            yy = r.y + 112 + i * 34
            ui.text(s, label, (x0, yy + 10), 18, (60, 60, 50), "midleft")
            w = int(200 * abs(v) / top)
            if w:
                draw.rect(s, (110, 190, 90) if v >= 0 else (220, 110, 90), (x0 + 180, yy + 2, w, 16), border_radius=4)
            ui.text(s, "%+d" % v, (r.right - 24, yy + 10), 18, (40, 120, 50) if v >= 0 else (190, 70, 50), "midright")
        yy = r.y + 112 + len(rows) * 34 + 4
        draw.line(s, (180, 170, 140), (x0, yy), (r.right - 24, yy), 2)
        ui.text(s, "Thu nhập ròng", (x0, yy + 18), 21, (40, 40, 30), "midleft")
        ui.text(s, "%+d/lượt" % c.net_income, (r.right - 24, yy + 18), 22,
                (40, 120, 50) if c.net_income >= 0 else (190, 70, 50), "midright")
        # ---- giao thương (cột phải, nửa dưới)
        if soc.TR:
            x0, y = r.x + 500, r.y + 416
            ui.text(s, "Giao thương với vùng lân cận", (x0, y), 24, (80, 60, 30))
            if not soc.trade_open(c):
                msg = "Mở từ màn %d." % soc.TR["min_level"]
            else:
                msg = "Điện dư %d × $%g • nước dư %d × $%g mỗi lượt. Đang thu $%d/lượt." % (
                    max(0, c.supply - c.demand), soc.TR["power"], max(0, c.water_supply - c.water_demand),
                    soc.TR["water"], soc.trade_income)
            ui.text(s, msg, (x0, y + 36), 16, (110, 100, 80))
            ui.text_block(s, "Mẹo: bán điện từ gió, mặt trời là cách kiếm tiền sạch. Bán bớt vật liệu thừa khi cần tiền gấp, "
                             "mua vật liệu khi xưởng không kịp sản xuất.", (x0, r.y + 576), 15, 412, (120, 120, 100))

    # ---- overlay vẽ
    def _ov_intro(self, s, r):
        ui.panel(s, r, (246, 250, 240), 250, 18)
        L = self.level
        mode = L.get("mode")
        title = "Chế độ Tự do" if mode == "sandbox" else L.get("name", "") if mode else \
            "Màn %d – %s" % (L["id"], PHASES[L["phase"]])
        ui.text(s, title, (r.centerx, r.y + 30), 30, (40, 90, 40), "center")
        if mode == "sandbox":
            ui.text(s, "Không giới hạn thời gian", (r.centerx, r.y + 62), 20, (80, 90, 80), "center")
            land = self.game.bal["lands"][L["land"]]
            y = ui.text_block(s, "Vùng đất – %s: %s" % (land["name"], land["desc"]), (r.x + 40, r.y + 100), 20,
                              r.w - 80, (30, 110, 120)) + 16
            for line in ("Mọi công trình, chính sách và nghiên cứu đều đã mở.",
                         "Bản đồ có vành đất hoang rộng – bấm E để mua thêm đất.",
                         "Thiên tai: " + ("có, theo vùng đất" if not L.get("no_disasters") else "tắt"),
                         "Thoát bất cứ lúc nào bằng Menu → Về menu chính."):
                ui.draw_icon(s, "leaf", r.x + 50, y + 10, 8)
                ui.text(s, line, (r.x + 68, y), 21, (40, 50, 40))
                y += 34
            return
        ui.text(s, "Thời gian: %d lượt (%d giây ở tốc độ x1)" % (L["turns"], L["turns"] * self.turn_s),
                (r.centerx, r.y + 62), 20, (80, 90, 80), "center")
        land = self.game.bal["lands"][L["land"]]
        y = ui.text_block(s, "Vùng đất – %s: %s" % (land["name"], land["desc"]), (r.x + 40, r.y + 90), 20, r.w - 80,
                          (30, 110, 120)) + 12
        step = 32 if len(L["goals"]) <= 5 else 27
        for _k, _o, _v, label in L["goals"]:
            ui.draw_icon(s, "goal", r.x + 50, y + 9, 8)
            ui.text(s, label, (r.x + 68, y), 24 if step == 32 else 21, (40, 50, 40))
            y += step
        y += 6
        if L["hint"]:
            story = mode in ("boss", "scenario")
            y = ui.text_block(s, ("Tình huống: " if story else "Gợi ý: ") + L["hint"], (r.x + 40, y), 20 if not story or
                              len(L["goals"]) <= 4 else 18, r.w - 80, (150, 70, 40) if story else (60, 110, 60))
        if L.get("facts") and y < r.bottom - 150:
            ui.text_block(s, "Bạn có biết? " + L["facts"][0], (r.x + 40, y + 8), 17, r.w - 80, (40, 110, 130))
        ui.text(s, "3 sao: thắng trước lượt %d và điểm lá ≥ %d" % (L["star_turns"], L["eco_star"]),
                (r.centerx, r.bottom - 92), 19, (150, 110, 30), "center")
        if L.get("expect"):
            ui.text(s, "Kỳ vọng của người dân: mục tiêu dân số, ngân sách, thu nhập +%d%% vì thành phố đã có nâng cấp sao"
                    % round(L["expect"] * 100), (r.centerx, r.bottom - 118), 16, (120, 90, 150), "center")

    def _ov_nz_intro(self, s, r):
        ui.panel(s, r, (240, 250, 246), 250, 18, (60, 150, 120))
        ui.text(s, "Hành trình Net Zero 2050", (r.centerx, r.y + 34), 32, (30, 110, 80), "center")
        y = ui.text_block(s, "Thành phố tiếp tục phát triển, không còn giới hạn lượt. Mỗi 4 lượt là một năm, bắt đầu "
                             "từ 2026. Hãy đạt các cột mốc trước hạn chót để đưa thành phố về phát thải ròng bằng 0:",
                          (r.x + 36, r.y + 74), 19, r.w - 72, (50, 70, 60)) + 10
        for _mid, year, label, _c in NZ_MILESTONES:
            ui.rrect(s, pygame.Rect(r.x + 36, y, 64, 26), (60, 150, 120), 8)
            ui.text(s, "%d" % year, (r.x + 68, y + 13), 18, (255, 255, 255), "center")
            ui.text_block(s, label, (r.x + 112, y + 3), 18, r.w - 150, (40, 50, 40), gap=0)
            y += 40
        ui.text(s, "Quá hạn vẫn chơi tiếp được, nhưng cột mốc đó tính là trễ hẹn.", (r.centerx, r.bottom - 92), 17,
                (120, 110, 80), "center")

    def _ov_menu(self, s, r):
        ui.panel(s, r, (246, 250, 240), 250, 18)
        ui.text(s, "Tạm dừng", (r.centerx, r.y + 50), 40, (40, 90, 40), "center")

    def _ov_event(self, s, r):
        ui.panel(s, r, (255, 246, 236), 250, 18, (200, 120, 80))
        d = self.city.events.pending_decision
        eid = d["id"] if d else "leak"
        title, desc = EVENT_INFO[eid]
        ui.text(s, title, (r.centerx, r.y + 46), 34, (190, 70, 50), "center")
        y = ui.text_block(s, desc, (r.x + 40, r.y + 90), 22, r.w - 80, (60, 50, 40))
        ui.text_block(s, decision_detail(eid, self.game.bal["events"], self.city),
                      (r.x + 40, y + 10), 20, r.w - 80, (120, 80, 60))
        if eid == "flood":      # sóng nước
            for k in range(3):
                pts = [(r.x + 120 + i * 8, r.y + 262 + k * 16 + math.sin(i * 0.8 + k + self.r.time * 3) * 5)
                       for i in range(46)]
                draw.lines(s, (70, 140, 210), False, pts, 4)
        else:
            for k in range(3):
                draw.circle(s, (130, 160, 70), (r.centerx - 30 + k * 30, r.y + 260), 14)

    def _ov_tech(self, s, r):
        ui.panel(s, r, (244, 242, 252), 250, 18, (130, 100, 190))
        ui.text(s, "Nghiên cứu công nghệ", (r.x + 24, r.y + 18), 32, (80, 60, 140))
        c = self.city
        res = c.research
        ui.pill(s, (r.x + 26, r.y + 64, 130, 34), "leaf", "%d" % c.leaf, (220, 255, 200), (60, 50, 100))
        if not c.unlocked("tech"):
            msg = "Nghiên cứu mở từ màn %d." % self.game.bal["tech"]["min_level"]
        elif res.current:
            msg = "Đang nghiên cứu: %s – còn %d lượt." % (TECH_INFO[res.current[0]][0], res.current[1])
        else:
            msg = "Dùng lá xanh để nghiên cứu, mỗi lúc một đề tài. Hiệu lực trong màn này."
        ui.text(s, msg, (r.x + 172, r.y + 81), 18, (90, 80, 120), "midleft")
        w = (r.w - 80) // 3
        for col, (name, _ids) in enumerate(TECH_BRANCHES):
            ui.text(s, name, (r.x + 20 + col * (w + 20) + w // 2, r.y + 112), 21, (110, 80, 170), "center")
        for tid, cr in self._tech_cells(r):
            st = res.state(tid)
            bg = {"done": (232, 246, 232), "running": (240, 232, 255), "ready": (255, 255, 252)}.get(st, (234, 234, 232))
            ui.rrect(s, cr, bg, 12, 2, (130, 100, 190) if st in ("running", "ready") else (190, 195, 190))
            ui.text(s, TECH_INFO[tid][0], (cr.x + 12, cr.y + 8), 19, (50, 40, 80) if st != "locked" else (140, 140, 140))
            ui.text_block(s, tech_describe(self.game.bal, tid), (cr.x + 12, cr.y + 34), 16, cr.w - 24,
                          (80, 90, 80) if st != "locked" else (150, 150, 150), gap=0)
            if st == "running":
                total = self.game.bal["tech"][tid]["turns"]
                ui.bar(s, (cr.x + 12, cr.bottom - 54, cr.w - 24, 6), 1 - res.current[1] / total, (130, 100, 190))
            if cr.bottom < r.bottom - 40:   # mũi tên xuống bậc sau
                x = cr.centerx
                draw.polygon(s, (170, 150, 210), [(x - 8, cr.bottom + 8), (x + 8, cr.bottom + 8), (x, cr.bottom + 20)])

    @staticmethod
    def _policy_cell(r, i):
        """Ô của chính sách thứ i: 2 cột, mỗi cột 4 hàng."""
        w = (r.w - 60) // 2
        return pygame.Rect(r.x + 20 + (i // 4) * (w + 20), r.y + 62 + (i % 4) * 124, w, 116)

    def _ov_policy(self, s, r):
        ui.panel(s, r, (246, 250, 240), 250, 18)
        ui.text(s, "Chính sách thành phố", (r.x + 24, r.y + 18), 32, (40, 90, 40))
        ui.text(s, "Phí duy trì chính sách đang bật: $%d/lượt" % self.city.policies.upkeep(), (r.right - 24, r.y + 28), 18,
                (110, 110, 100), "topright")
        for i, pid in enumerate(POLICY_IDS):
            cfg = self.game.bal["policies"][pid]
            cr = self._policy_cell(r, i)
            st = self.city.policies.status(pid)
            unlocked = self.city.unlocked("policy:" + pid)
            ui.rrect(s, cr, (255, 255, 250) if unlocked else (236, 236, 230), 12, 2, (200, 210, 195))
            ui.text(s, cfg["name"], (cr.x + 12, cr.y + 8), 21, (40, 50, 40) if unlocked else (150, 150, 150))
            sc = (40, 140, 50) if st == "hiệu lực" or st.startswith("x") else (220, 140, 30) if st.startswith("chờ") else (140, 140, 140)
            lock = next((lv for lv, items in LEVEL_UNLOCKS if "policy:" + pid in items), None)
            ui.text(s, "Trạng thái: " + (st if unlocked else "mở từ màn %d" % lock if lock else "chưa mở khóa"),
                    (cr.x + 12, cr.y + 34), 17, sc)
            extra = " Phí: $%d/lượt." % cfg["upkeep"] if cfg["upkeep"] else ""
            ui.text_block(s, POLICY_DESC[pid] + extra, (cr.x + 12, cr.y + 56), 16, cr.w - 24, (90, 100, 90))

    def _ov_goals(self, s, r):
        ui.panel(s, r, (246, 250, 240), 250, 18)
        ui.text(s, "Mục tiêu màn %d" % self.level["id"], (r.x + 24, r.y + 20), 30, (40, 90, 40))
        land = self.game.bal["lands"][self.level["land"]]
        ui.text(s, "%s: %s" % (land["name"], land["desc"]), (r.x + 24, r.y + 56), 18, (30, 110, 120))
        goals = self.city.goal_status()
        step = min(50, (r.h - 100) // max(1, len(goals)))
        for i, (label, ok, v, val, op) in enumerate(goals):
            y = r.y + 84 + i * step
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
                                                         ("Rác", (130, 110, 90), h["waste"]),
                                                         ("Kẹt xe%", (120, 120, 140), h.get("traffic", [])),
                                                         ("Thất nghiệp%", (200, 150, 40), h.get("unemp", []))],
                      "Không khí, rác & giao thông", marks)
        ui.line_chart(s, (r.x + 40 + w2, y0 + 200, w2, 190), [("Điện", (60, 150, 220), h["supply"]),
                                                              ("Cầu", (230, 120, 60), h["demand"]),
                                                              ("Nước", (40, 190, 200), h.get("water_s", [])),
                                                              ("Dân/10", (150, 100, 200), [p / 10 for p in h["pop"]])],
                      "Điện, nước & dân số", marks)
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

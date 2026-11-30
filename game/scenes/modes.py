"""Các chế độ chơi đặc biệt: Tự do, Thử thách ngày, Thử thách trùm."""
import pygame

from .. import audio, storage, ui
from ..config import SCREEN_W, SCREEN_H
from ..gfx import draw
from ..levels import LANDS, sandbox_level, daily_level, BOSSES, boss_level
from ..render import LAND_LOOK
from .base import Scene, title_banner, today_key
from . import menus, play


class SandboxScene(Scene):
    """Chọn vùng đất, ngân sách và thiên tai cho Chế độ Tự do."""

    def __init__(self, game):
        super().__init__(game)
        self.dt = 0
        self.land, self.unlimited, self.disasters = "dong_bang", False, True
        self._build()

    def _build(self):
        g, B = self.game, ui.Button
        cx = SCREEN_W // 2
        self.buttons = [B((20, 16, 110, 40), "‹ Menu", lambda: g.goto(menus.MenuScene(g)), (120, 130, 120), 24)]
        for i, lid in enumerate(LANDS):
            b = B((cx - 390 + (i % 3) * 264, 210 + (i // 3) * 64, 252, 52), g.bal["lands"][lid]["name"],
                  lambda v=lid: self._set("land", v), LAND_LOOK[lid]["edge"], 22)
            b.active = self.land == lid
            self.buttons.append(b)
        for i, (lbl, v) in enumerate((("Thường: $30.000", False), ("Không giới hạn", True))):
            b = B((cx - 390 + i * 264, 420, 252, 46), lbl, lambda v=v: self._set("unlimited", v), (220, 170, 50), 22)
            b.active = self.unlimited == v
            self.buttons.append(b)
        for i, (lbl, v) in enumerate((("Có thiên tai", True), ("Không thiên tai", False))):
            b = B((cx - 390 + i * 264, 512, 252, 46), lbl, lambda v=v: self._set("disasters", v), (90, 150, 220), 22)
            b.active = self.disasters == v
            self.buttons.append(b)
        self.buttons.append(B((cx - 140, 590, 280, 54), "Bắt đầu xây!", self._start, (90, 185, 70), 30))

    def _set(self, key, v):
        setattr(self, key, v)
        self._build()

    def _start(self):
        L = sandbox_level(self.land, self.unlimited, self.disasters, seed=pygame.time.get_ticks() % 99991)
        self.game.goto(play.PlayScene(self.game, L))

    def update(self, dt):
        self.dt = dt

    def draw(self, s):
        self.game.backdrop.draw(s, self.dt)
        ui.panel(s, pygame.Rect(SCREEN_W // 2 - 420, 70, 840, 600), (240, 248, 235), 235, 20)
        title_banner(s, "Chế độ Tự do", 104, 50)
        ui.text(s, "Không mục tiêu, không giới hạn thời gian, mở sẵn mọi công trình – bản đồ rộng gấp đôi để mở rộng đất.",
                (SCREEN_W // 2, 150), 18, (70, 90, 70), "center")
        ui.text(s, "Vùng đất", (SCREEN_W // 2 - 390, 184), 22, (40, 90, 40))
        ui.text(s, self.game.bal["lands"][self.land]["desc"], (SCREEN_W // 2 - 390, 346), 18, (30, 110, 120))
        ui.text(s, "Ngân sách", (SCREEN_W // 2 - 390, 394), 22, (40, 90, 40))
        ui.text(s, "Thiên tai theo vùng đất (lũ, bão, hạn hán)", (SCREEN_W // 2 - 390, 486), 22, (40, 90, 40))
        super().draw(s)


class DailyScene(Scene):
    """Thử thách hằng ngày: mọi người chơi cùng một màn, cùng luật trong ngày."""

    def __init__(self, game):
        super().__init__(game)
        self.dt = 0
        self.key = today_key()
        self.level = daily_level(self.key)
        B = ui.Button
        cx = SCREEN_W // 2
        self.buttons = [B((20, 16, 110, 40), "‹ Menu", lambda: game.goto(menus.MenuScene(game)), (120, 130, 120), 24),
                        B((cx - 140, 586, 280, 54), "Nhận thử thách!",
                          lambda: game.goto(play.PlayScene(game, self.level)), (220, 120, 60), 28)]

    def update(self, dt):
        self.dt = dt

    def draw(self, s):
        g, L = self.game, self.level
        g.backdrop.draw(s, self.dt)
        r = pygame.Rect(SCREEN_W // 2 - 380, 70, 760, 590)
        ui.panel(s, r, (250, 244, 232), 238, 20, (210, 140, 70))
        title_banner(s, L["name"], 104, 50)
        land = g.bal["lands"][L["land"]]
        ui.text(s, "Dựa trên màn %d • %s • %d lượt • $%d" % (L["base_id"], land["name"], L["turns"], L["money"]),
                (r.centerx, 150), 20, (110, 80, 50), "center")
        ui.rrect(s, pygame.Rect(r.x + 40, 176, r.w - 80, 44), (230, 120, 60), 12)
        ui.text(s, "Luật hôm nay: " + L["rule"], (r.centerx, 198), 20, (255, 255, 255), "center")
        y = 236
        for _k, _o, _v, label in L["goals"]:
            ui.draw_icon(s, "goal", r.x + 60, y + 10, 8)
            ui.text(s, label, (r.x + 78, y), 21, (50, 50, 40))
            y += 28
        y += 6
        ui.text(s, "Vùng đất: " + land["desc"], (r.x + 50, y), 18, (30, 110, 120))
        rec = g.profile.get("daily", {}).get(str(self.key))
        best = "Chưa chơi hôm nay" if not rec else ("Tốt nhất hôm nay: %d ★ trong %d lượt" % (rec["stars"], rec["turns"])
                                                    if rec["stars"] else "Hôm nay chưa thắng – thử lại nhé!")
        ui.text(s, best, (r.centerx, 500), 22, (60, 90, 50), "center")
        ui.text(s, "Chuỗi ngày hoàn thành: %d  •  Lần đầu thắng mỗi ngày: +%d sao để mua nâng cấp"
                % (storage.daily_streak(g.profile, self.key), storage.DAILY_BONUS), (r.centerx, 534), 19,
                (150, 100, 40), "center")
        super().draw(s)


class BossScene(Scene):
    """Thử thách trùm: mỗi vùng đất một màn "cứu thành phố", mở dần theo tổng số sao."""

    def __init__(self, game):
        super().__init__(game)
        self.dt = 0
        B = ui.Button
        self.buttons = [B((20, 16, 140, 40), "‹ Chọn màn", lambda: game.goto(menus.LevelSelectScene(game)), (120, 130, 120), 22)]
        for i in range(len(BOSSES)):
            r = self._cell(i)
            b = B((r.x + 16, r.bottom - 50, r.w - 32, 38), "Vào trận", lambda k=i: self._play(k), (200, 90, 60), 22)
            b.enabled = self._open(i)
            self.buttons.append(b)

    @staticmethod
    def _cell(i):
        return pygame.Rect(70 + (i % 3) * 386, 140 + (i // 3) * 262, 370, 248)

    def _open(self, i):
        return self.game.unlock_all or storage.total_stars(self.game.profile) >= BOSSES[i]["stars_req"]

    def _play(self, i):
        audio.play("click")
        self.game.goto(play.PlayScene(self.game, boss_level(i)))

    def update(self, dt):
        self.dt = dt

    def draw(self, s):
        g = self.game
        g.backdrop.draw(s, self.dt)
        ui.panel(s, pygame.Rect(50, 70, SCREEN_W - 100, SCREEN_H - 84), (248, 240, 232), 238, 20, (200, 110, 70))
        title_banner(s, "Thử thách trùm", 104, 50)
        st = storage.total_stars(g.profile)
        ui.text(s, "Bạn có %d ★ • thắng lần đầu mỗi màn: +%d sao để mua nâng cấp" % (st, storage.BOSS_BONUS),
                (SCREEN_W // 2, 128), 18, (150, 90, 50), "center")
        for i, B in enumerate(BOSSES):
            r = self._cell(i)
            ok = self._open(i)
            look = LAND_LOOK[B["land"]]
            ui.rrect(s, r, (255, 252, 246) if ok else (226, 222, 216), 14, 2, (200, 110, 70) if ok else (180, 175, 170))
            draw.rect(s, look["water"] or look["grass"], (r.x + 2, r.y + 2, r.w - 4, 36), border_radius=12)
            ui.text(s, B["name"], (r.x + 14, r.y + 20), 22, (255, 255, 255), "midleft", shadow=(40, 40, 40))
            ui.text(s, g.bal["lands"][B["land"]]["name"], (r.right - 14, r.y + 20), 16, (255, 255, 240), "midright",
                    shadow=(40, 40, 40))
            y = ui.text_block(s, B["story"], (r.x + 14, r.y + 46), 16, r.w - 28,
                              (80, 70, 60) if ok else (140, 140, 140), gap=0) + 4
            for _k, _o, _v, label in B["goals"]:
                ui.text(s, "• " + label, (r.x + 14, y), 15, (60, 90, 60) if ok else (150, 150, 150))
                y += 17
            rec = g.profile.get("boss", {}).get(str(i))
            for k in range(3):
                got = rec and rec.get("stars", 0) > k
                ui.draw_star(s, r.right - 70 + k * 22, r.bottom - 64, 9, (255, 215, 40) if got else (230, 230, 225),
                             (150, 110, 20) if got else (170, 170, 170))
        super().draw(s)
        for b in self.buttons[1:]:
            if not b.enabled:      # màn còn khóa: che nút để chữ "Cần … ★" hiện rõ
                draw.rect(s, (226, 222, 216), b.rect.inflate(4, 8))
                i = self.buttons.index(b) - 1
                r = self._cell(i)
                ui.text(s, "Cần %d ★ (còn thiếu %d)" % (BOSSES[i]["stars_req"],
                                                       BOSSES[i]["stars_req"] - storage.total_stars(g.profile)),
                        (r.centerx, r.bottom - 31), 19, (120, 110, 100), "center")


class ScenarioScene(Scene):
    """Kịch bản giáo dục: tình huống dựa trên vấn đề môi trường có thật, kèm mẩu "Bạn có biết"."""

    def __init__(self, game):
        super().__init__(game)
        from ..scenarios import SCENARIOS
        self.items = SCENARIOS
        self.dt = 0
        B = ui.Button
        self.buttons = [B((20, 16, 110, 40), "‹ Menu", lambda: game.goto(menus.MenuScene(game)), (120, 130, 120), 24)]
        for i, S in enumerate(self.items):
            r = self._cell(i)
            self.buttons.append(B((r.x + 16, r.bottom - 48, r.w - 32, 36), "Bắt đầu", lambda k=S["id"]: self._play(k),
                                  (40, 130, 150), 22))

    @staticmethod
    def _cell(i):
        return pygame.Rect(70 + (i % 3) * 386, 140 + (i // 3) * 266, 370, 254)

    def _play(self, sid):
        from ..scenarios import scenario_level
        audio.play("click")
        self.game.goto(play.PlayScene(self.game, scenario_level(sid)))

    def update(self, dt):
        self.dt = dt

    def draw(self, s):
        g = self.game
        g.backdrop.draw(s, self.dt)
        ui.panel(s, pygame.Rect(50, 70, SCREEN_W - 100, SCREEN_H - 84), (236, 246, 246), 238, 20, (60, 140, 150))
        title_banner(s, "Kịch bản giáo dục", 104, 50)
        ui.text(s, "Tình huống dựa trên vấn đề môi trường có thật ở Việt Nam • thắng lần đầu: +%d sao để mua nâng cấp"
                % storage.SCENARIO_BONUS, (SCREEN_W // 2, 128), 18, (40, 100, 110), "center")
        for i, S in enumerate(self.items):
            r = self._cell(i)
            look = LAND_LOOK[S["land"]]
            ui.rrect(s, r, (255, 255, 252), 14, 2, (60, 140, 150))
            draw.rect(s, look["water"] or look["grass"], (r.x + 2, r.y + 2, r.w - 4, 36), border_radius=12)
            ui.text(s, S["name"], (r.x + 14, r.y + 20), 22, (255, 255, 255), "midleft", shadow=(40, 40, 40))
            ui.text(s, g.bal["lands"][S["land"]]["name"], (r.right - 14, r.y + 20), 16, (255, 255, 240), "midright",
                    shadow=(40, 40, 40))
            y = ui.text_block(s, S["story"], (r.x + 14, r.y + 46), 15, r.w - 28, (70, 70, 60), gap=0) + 4
            for _k, _o, _v, label in S["goals"]:
                ui.text(s, "• " + label, (r.x + 14, y), 14, (50, 100, 70))
                y += 16
            rec = g.profile.get("scenario", {}).get(S["id"])
            for k in range(3):
                got = rec and rec.get("stars", 0) > k
                ui.draw_star(s, r.right - 70 + k * 22, r.bottom - 62, 9, (255, 215, 40) if got else (230, 230, 225),
                             (150, 110, 20) if got else (170, 170, 170))
        super().draw(s)


class RunScene(Scene):
    """Hành trình ngẫu nhiên: 5 chặng, chọn 1 trong 3 lá bài trước mỗi chặng."""

    def __init__(self, game):
        super().__init__(game)
        self.dt = 0
        self._build()

    @property
    def run(self):
        return self.game.profile.get("run")

    def _build(self):
        from .. import run as RUN
        g, B = self.game, ui.Button
        cx = SCREEN_W // 2
        self.buttons = [B((20, 16, 110, 40), "‹ Menu", lambda: g.goto(menus.MenuScene(g)), (120, 130, 120), 24)]
        self.card_rects = []
        r = self.run
        if not r or r.get("over"):
            self.buttons.append(B((cx - 160, 590, 320, 54), "Bắt đầu hành trình mới", self._new, (150, 90, 190), 26))
            return
        if len(r["cards"]) <= r["stage"]:
            for i, cid in enumerate(RUN.choices(r)):
                rect = pygame.Rect(cx - 450 + i * 310, 256, 280, 250)
                self.card_rects.append((rect, cid))
                self.buttons.append(B((rect.x + 30, rect.bottom - 54, rect.w - 60, 40), "Chọn lá này",
                                      lambda c=cid: self._pick(c), (150, 90, 190), 22))
        else:
            self.buttons.append(B((cx - 160, 560, 320, 54), "Vào chặng %d ›" % (r["stage"] + 1), self._go, (90, 185, 70), 28))
        self.buttons.append(B((SCREEN_W - 230, 16, 210, 40), "Bỏ hành trình", self._quit, (190, 90, 70), 20))

    def _new(self):
        from .. import run as RUN
        self.game.profile["run"] = RUN.new_run(pygame.time.get_ticks() * 7919 % 1000003)
        storage.save(self.game.profile)
        audio.play("click")
        self._build()

    def _pick(self, cid):
        from .. import run as RUN
        RUN.pick(self.run, cid)
        storage.save(self.game.profile)
        audio.play("achieve")
        self._build()

    def _go(self):
        from .. import run as RUN
        audio.play("click")
        self.game.goto(play.PlayScene(self.game, RUN.stage_level(self.run)))

    def _quit(self):
        r = self.run
        if r:
            r["over"] = True
            storage.save(self.game.profile)
        self._build()

    def update(self, dt):
        self.dt = dt

    def draw(self, s):
        from .. import run as RUN
        g = self.game
        g.backdrop.draw(s, self.dt)
        r = pygame.Rect(SCREEN_W // 2 - 500, 70, 1000, 600)
        ui.panel(s, r, (246, 240, 252), 238, 20, (150, 100, 190))
        title_banner(s, "Hành trình ngẫu nhiên", 104, 50)
        run = self.run
        best = g.profile.get("run_best")
        btxt = ("Kỷ lục: qua %d/%d chặng, %d ★" % (best["stages"], RUN.STAGES, best["stars"])) if best else "Chưa có kỷ lục"
        ui.text(s, btxt + "   •   Đi hết lần đầu: +%d sao để mua nâng cấp" % RUN.RUN_BONUS, (r.centerx, 140), 18,
                (110, 80, 150), "center")
        for k in range(RUN.STAGES):           # các chặng
            x = r.centerx - 2 * 90 + k * 90
            done = run and k < len([h for h in run["history"] if h["won"]])
            cur = run and not run.get("over") and k == run["stage"]
            lost = run and run.get("over") and not run.get("won") and k == run["stage"]
            col = (90, 185, 70) if done else (230, 150, 50) if cur else (210, 80, 60) if lost else (200, 196, 206)
            if k < RUN.STAGES - 1:
                draw.line(s, (190, 180, 200), (x + 22, 186), (x + 68, 186), 3)
            draw.circle(s, col, (x, 186), 20)
            ui.text(s, "%d" % (k + 1), (x, 186), 20, (255, 255, 255), "center")
        if not run or run.get("over"):
            lines = ["5 chặng liên tiếp, khó dần từ thị trấn nhỏ tới siêu đô thị; vùng đất mỗi chặng là ngẫu nhiên.",
                     "Trước mỗi chặng chọn 1 trong 3 lá bài. Lá bài giữ hiệu lực tới hết hành trình.",
                     "Lá xanh là lợi thế; lá cam là thỏa thuận: một bất lợi đổi lấy phần thưởng lớn.",
                     "Thua một chặng là kết thúc. Mỗi lần chơi là một hành trình khác!"]
            y = 236
            if run and run.get("over"):
                won = sum(1 for h in run["history"] if h["won"])
                msg = ("HOÀN THÀNH cả %d chặng với %d ★!" % (RUN.STAGES, run["stars"])) if run.get("won") else \
                    "Hành trình trước dừng ở chặng %d (qua %d chặng, %d ★)." % (run["stage"] + 1, won, run["stars"])
                ui.text(s, msg, (r.centerx, y), 24, (40, 120, 50) if run.get("won") else (170, 80, 50), "center")
                y += 46
            for line in lines:
                ui.draw_icon(s, "leaf", r.x + 90, y + 10, 8)
                ui.text(s, line, (r.x + 110, y), 20, (60, 50, 80))
                y += 40
            super().draw(s)
            return
        ui.text(s, "Chặng %d/%d • %d ★ đã có" % (run["stage"] + 1, RUN.STAGES, run["stars"]), (r.centerx, 226), 22,
                (90, 60, 130), "center")
        held = ", ".join(RUN.CARDS[c][0] for c in run["cards"]) or "chưa có"
        ui.text_block(s, "Lá bài đang giữ: " + held, (r.x + 40, r.bottom - 60), 18, r.w - 80, (110, 90, 140))
        if self.card_rects:
            for rect, cid in self.card_rects:
                name, kind, desc, _fx = RUN.CARDS[cid]
                deal = kind == "deal"
                ui.rrect(s, rect, (255, 246, 232) if deal else (240, 252, 240), 16, 3, (230, 140, 50) if deal else (80, 170, 90))
                draw.rect(s, (230, 140, 50) if deal else (80, 170, 90), (rect.x + 3, rect.y + 3, rect.w - 6, 40),
                          border_radius=13)
                ui.text(s, "THỎA THUẬN" if deal else "LỢI THẾ", (rect.centerx, rect.y + 23), 18, (255, 255, 255), "center")
                ui.text(s, name, (rect.centerx, rect.y + 70), 23, (60, 50, 40), "center")
                ui.text_block(s, desc, (rect.x + 20, rect.y + 104), 19, rect.w - 40, (80, 80, 70))
        else:
            L = RUN.stage_level(run)
            land = g.bal["lands"][L["land"]]
            y = 270
            ui.text(s, "Dựa trên màn %d • %s • %d lượt • $%d" % (L["base_id"], land["name"], L["turns"], L["money"]),
                    (r.centerx, y), 20, (80, 70, 100), "center")
            y += 36
            for _k, _o, _v, label in L["goals"]:
                ui.draw_icon(s, "goal", r.centerx - 220, y + 10, 8)
                ui.text(s, label, (r.centerx - 200, y), 20, (50, 50, 40))
                y += 28
        super().draw(s)

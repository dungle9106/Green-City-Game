"""Menu chính, chọn màn, nâng cấp sao, thành tựu, bảng xếp hạng, hướng dẫn."""
import pygame

from .. import audio, storage, achievements as ACH, perks as PERKS, ui
from ..config import SCREEN_W, SCREEN_H
from ..gfx import draw
from ..levels import LEVELS, PHASES
from ..render import LAND_LOOK, shade
from .base import BackdropCity, Scene, sound_buttons, title_banner
from . import modes, play, settings


class MenuScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        if not hasattr(game, "backdrop"):
            game.backdrop = BackdropCity(game)
        self.editing = False
        self.dt = 0
        cx = SCREEN_W // 2
        self.name_rect = pygame.Rect(cx - 150, 212, 300, 40)
        B = ui.Button
        self.resume = game.profile.get("resume")
        L, W, G = cx - 200, 400, 8                 # cột nút: trái, rộng, khe
        half = (W - G) // 2
        py = 300 if self.resume else 282           # có ván dở thì chừa một dòng nhắc
        play_btns = [B((L, py, W, 58), "Chơi", lambda: game.goto(LevelSelectScene(game)), (90, 185, 70), 36)]
        if self.resume:
            play_btns = [B((L, py, half, 58), "Chơi", lambda: game.goto(LevelSelectScene(game)), (90, 185, 70), 32),
                         B((L + half + G, py, half, 58), "Tiếp tục", game.resume, (230, 150, 50), 30)]
        y = py + 96                                # nhóm "Chế độ chơi"
        self.sections = [("Chế độ chơi", y - 18)]
        from . import editor
        modes_btns = [
            B((L, y, half, 42), "Tự do", lambda: game.goto(modes.SandboxScene(game)), (110, 160, 90), 23),
            B((L + half + G, y, half, 42), "Thử thách ngày", lambda: game.goto(modes.DailyScene(game)), (220, 120, 60), 21),
            B((L, y + 50, half, 42), "Kịch bản", lambda: game.goto(modes.ScenarioScene(game)), (40, 130, 150), 23),
            B((L + half + G, y + 50, half, 42), "Hành trình", lambda: game.goto(modes.RunScene(game)), (150, 90, 190), 23),
            B((L, y + 100, W, 42), "Tạo màn của bạn", lambda: game.goto(editor.CustomScene(game)), (60, 140, 160), 23),
        ]
        y += 178                                   # hàng tính năng phụ
        self.sections.append(("Khác", y - 18))
        q = (W - 3 * G) // 4
        extra = [B((L + i * (q + G), y, q, 40), lab, fn, col, 18) for i, (lab, fn, col) in enumerate((
            ("Nâng cấp", lambda: game.goto(UpgradeScene(game)), (60, 165, 150)),
            ("Thành tựu", lambda: game.goto(AchievementScene(game)), (230, 160, 50)),
            ("Xếp hạng", lambda: game.goto(LeaderboardScene(game)), (70, 150, 220)),
            ("Hướng dẫn", lambda: game.goto(HelpScene(game)), (150, 120, 200))))]
        self.panel_rect = pygame.Rect(cx - 236, 48, 472, y + 40 + 28 - 48)
        self.buttons = play_btns + modes_btns + extra + [
            B((SCREEN_W - 486, 16, 150, 36), "Cài đặt", lambda: game.goto(settings.SettingsScene(game)), (120, 130, 150), 19),
        ] + sound_buttons(game, 16, SCREEN_W - 328)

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

    def _chip(self, s, x, y, icon, msg):
        """Viên thông tin bo tròn (sao, thành tựu); trả về bề rộng."""
        w = ui.font(19).size(msg)[0] + 44
        ui.rrect(s, pygame.Rect(x, y - 15, w, 30), (255, 255, 255), 15, 1, (190, 205, 180))
        ui.draw_icon(s, icon, x + 17, y, 9)
        ui.text(s, msg, (x + 32, y), 19, (60, 75, 60), "midleft")
        return w

    def draw(self, s):
        self.game.backdrop.draw(s, self.dt)
        cx = SCREEN_W // 2
        ui.panel(s, self.panel_rect, (240, 248, 235), 230, 24, (90, 150, 80))
        title_banner(s, "GREEN CITY", 104, 80)
        for side in (-1, 1):                       # lá trang trí hai bên tiêu đề
            ui.draw_leaf(s, cx + side * 205, 104, 15, (110, 200, 80))
        p = self.game.profile
        chips = [("star", "%d / 144 sao" % storage.total_stars(p)),
                 ("goal", "%d / %d thành tựu" % (len(p["achievements"]), len(ACH.ACHIEVEMENTS)))]
        ws = [ui.font(19).size(m)[0] + 44 for _, m in chips]
        x = cx - (sum(ws) + 10) // 2
        for (ic, m), w in zip(chips, ws):
            self._chip(s, x, 162, ic, m)
            x += w + 10
        ui.text(s, "Tên thị trưởng (bấm để sửa)", (cx, 198), 17, (100, 115, 100), "center")
        ui.rrect(s, self.name_rect, (255, 255, 255), 12, 2, (80, 160, 70) if self.editing else (175, 190, 170))
        nm = p["name"] + ("|" if self.editing and pygame.time.get_ticks() // 400 % 2 else "")
        ui.text(s, nm, self.name_rect.center, 26, (40, 50, 40), "center")
        if self.resume:
            ui.text(s, "Ván đang chơi dở: %s • lượt %d" % (self.resume.get("label", ""), self.resume.get("turn", 0)),
                    (cx, 280), 18, (180, 110, 30), "center")
        for lab, y in self.sections:               # tiêu đề nhóm + gạch mảnh hai bên
            r = ui.text(s, ui.tr(lab).upper(), (cx, y), 15, (110, 135, 105), "center", raw=True)
            for x0, x1 in ((cx - 200, r.x - 10), (r.right + 10, cx + 200)):
                draw.line(s, (190, 210, 185), (x0, y), (x1, y), 1)
        super().draw(s)


class LevelSelectScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.dt = 0
        self.buttons = [ui.Button((20, 16, 110, 40), "‹ Menu", lambda: game.goto(MenuScene(game)), (120, 130, 120), 24),
                        ui.Button((SCREEN_W - 270, 16, 250, 40), "Thử thách trùm ›", lambda: game.goto(modes.BossScene(game)),
                                  (200, 90, 60), 22)]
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
                if r.collidepoint(ev.pos):
                    if self.game.level_unlocked(n):
                        audio.play("click")
                        self.game.goto(play.PlayScene(self.game, LEVELS[n - 1]))
                    else:
                        audio.play("error")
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
            draw.circle(s, look["water"] or look["grass"], (r.x + 14, r.y + 14), 7)
            draw.circle(s, (255, 255, 255), (r.x + 14, r.y + 14), 7, 2)
            if not unlocked and self.game.stars_missing(n):
                ui.text(s, "Cần %d ★" % L["stars_req"], (r.centerx, r.bottom - 14), 19, (255, 235, 130), "center",
                        shadow=(90, 90, 90))
            else:
                for k in range(3):
                    got = rec and rec["stars"] > k
                    ui.draw_star(s, r.centerx - 20 + k * 20, r.bottom - 14, 8,
                                 (255, 215, 40) if got else (255, 255, 255), (150, 110, 20) if got else (150, 150, 150))
            if not unlocked:
                draw.rect(s, (90, 90, 90), (r.right - 22, r.y + 6, 14, 11), border_radius=2)
                draw.circle(s, (90, 90, 90), (r.right - 15, r.y + 6), 5, 2)
        ty = 560
        for ph, c in phase_col.items():
            x = 110 + (ph - 1) * 380
            draw.rect(s, c, (x, ty, 18, 18), border_radius=4)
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


class UpgradeScene(Scene):
    """Mua nâng cấp vĩnh viễn bằng sao kiếm được ở các màn."""
    W, H = 286, 104

    def __init__(self, game):
        super().__init__(game)
        self.dt = 0
        self._build()

    def _cell(self, i):
        return pygame.Rect(56 + i % 4 * (self.W + 8), 158 + i // 4 * (self.H + 8), self.W, self.H)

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
            b = B((r.right - 112, r.bottom - 38, 100, 30), label, lambda p=pid: self._buy(p), (60, 165, 150), 18)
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
            ui.text(s, cfg["name"], (r.x + 12, r.y + 10), 20, (40, 60, 40))
            max_t = len(cfg["values"])
            now = PERKS.describe(g.bal, pid, t) if t else "Chưa mua"
            ui.text(s, now, (r.x + 12, r.y + 34), 17, (30, 120, 100) if t else (130, 135, 130))
            if t < max_t:
                ui.text(s, "Tiếp: " + PERKS.describe(g.bal, pid, t + 1), (r.x + 12, r.y + 52), 15, (90, 100, 90))
            for k in range(max_t):
                c = (60, 165, 150) if k < t else (205, 210, 202)
                draw.rect(s, c, (r.x + 12 + k * 34, r.bottom - 20, 30, 10), border_radius=4)
        super().draw(s)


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
        title_banner(s, "Thành tựu  %d/%d" % (len(have), len(ACH.ACHIEVEMENTS)), 100, 50)
        w, h = 226, 64     # 5 cột × 8 hàng (38 thành tựu)
        for i, (aid, name, desc, _f) in enumerate(ACH.ACHIEVEMENTS):
            col, row = i % 5, i // 5
            r = pygame.Rect(55 + col * (w + 10), 124 + row * (h + 5), w, h)
            ok = aid in have
            ui.rrect(s, r, (255, 250, 225) if ok else (225, 228, 222), 12, 2, (230, 180, 40) if ok else (180, 185, 180))
            ui.draw_star(s, r.x + 20, r.y + 17, 11, (255, 210, 40) if ok else (200, 200, 200), (170, 120, 20) if ok else (160, 160, 160))
            ui.text(s, name, (r.x + 38, r.y + 7), 19, (60, 50, 20) if ok else (110, 110, 110))
            ui.text_block(s, desc, (r.x + 10, r.y + 30), 15, w - 18, (90, 90, 80) if ok else (140, 140, 140), gap=0)
        super().draw(s)


class HelpScene(Scene):
    LINES = [
        "Bạn là thị trưởng. Mỗi lượt (7 giây) thành phố thu tiền thuê, sinh khí thải, rác và dân số thay đổi.",
        "Chọn nhóm công trình bên trái (phím 1–8) → bấm thẻ ở dưới → bấm ô đất trống để xây. Chuột phải/ESC để hủy.",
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
        "Công trình mới: Trường học (dân vui hơn), Trạm sạc xe điện (bớt khói xe), Trạm pin lưu trữ (tăng điện tái tạo). "
        "Chính sách mới: hạn chế đồ nhựa, tiết kiệm điện giờ cao điểm, điện mặt trời áp mái.",
        "Mở rộng đất (phím E): mua thêm lô đất hoang có biển bán quanh thành phố, lô sau đắt hơn lô trước. "
        "Phím L bật/tắt ngày đêm và mây trôi.",
        "Nước (giọt nước) và giao thông (xe) ở dòng thứ hai: thiếu nước thì dân kém vui; đường kẹt (trên 85%) thì CO₂ tăng, "
        "thương mại ế. Nhóm Hạ tầng (phím 7): tháp nước, nhà máy nước, trạm xe buýt, ga tàu điện ngầm.",
        "V: lớp bản đồ (môi trường, giá đất, xe buýt, tình trạng). Z: hoàn tác lần xây/nâng cấp/mua đất trong lượt. "
        "Khi đặt công trình, bảng gợi ý cho biết trước dân, tiền, điểm lá, điện, nước, kẹt xe sẽ đổi ra sao.",
        "Game tự lưu mỗi lượt – nút Tiếp tục ở menu mở lại ván dở. Chọn màn → Thử thách trùm: 6 màn cứu thành phố, "
        "thắng lần đầu được thêm sao.",
        "Menu có Chế độ Tự do và Thử thách ngày. Phím R: nghiên cứu công nghệ bằng lá xanh. Bong bóng lời thoại "
        "trên nhà là yêu cầu của dân. Lũ, bão, hạn hán xảy ra tùy vùng đất.",
        "Cố vấn Cô Lá nhắc ở góc dưới phải khi thiếu điện, nhà sắp bị bỏ hoang, rác tăng… Bấm vào lời nhắc để xem "
        "công trình liên quan, phím C để bật/tắt.",
        "Thành phố đông dân cần dịch vụ công (phím 8): trạm cứu hỏa, đồn công an, bệnh viện. Dân cần việc làm; nhà máy "
        "gây ồn và làm bẩn nước. Phím B: chỉnh thuế, bán điện/nước dư, mua bán vật liệu. Rê chuột lên ô Vui để xem lý do.",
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
        y = 146
        for i, l in enumerate(self.LINES):
            ui.draw_icon(s, "leaf", 118, y + 9, 7)
            y = ui.text_block(s, l, (138, y), 19, SCREEN_W - 290, (40, 50, 40), gap=0) + 7
        super().draw(s)


from .social import LeaderboardScene  # noqa: E402,F401  (màn xếp hạng mới, có nhiều tab)

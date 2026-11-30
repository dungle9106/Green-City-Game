"""Màn tổng kết sau khi thắng/thua."""
import pygame

from .. import audio, achievements as ACH, ui, online, replay as REPLAY, share as SHARE
from ..config import SCREEN_W, SCREEN_H
from ..gfx import draw
from ..levels import LEVELS
from .base import Scene, title_banner
from . import menus, modes, play


class SummaryScene(Scene):
    def __init__(self, game, city, seconds, new_ach, play_scene, bonus=0):
        super().__init__(game)
        self.city, self.seconds, self.new_ach = city, seconds, new_ach
        self.play = play_scene
        self.bonus = bonus
        self.t = 0
        lv = city.level["id"]
        B = ui.Button
        r = pygame.Rect(SCREEN_W // 2 - 340, 50, 680, 620)
        self.r = r
        y = r.bottom - 64
        mode = city.level.get("mode")
        self.nz_button = None
        if city.finished == "win" and mode not in ("run", "sandbox", "endless"):
            self.nz_button = B((r.right - 214, r.y + 96, 196, 44), "Chơi tiếp Net Zero ›", self._endless, (40, 140, 110), 19)
        self.msg = ""
        self.req = None
        self.short_id = None
        if mode in ("scenario", "custom", "run", "challenge"):
            self.buttons = self._mode_buttons(mode, r, y)
            if self.nz_button:
                self.buttons.append(self.nz_button)
            self._share_buttons()
            return
        if mode in ("daily", "boss"):
            back = (("Thử thách ngày", lambda: game.goto(modes.DailyScene(game))) if mode == "daily"
                    else ("Các màn trùm", lambda: game.goto(modes.BossScene(game))))
            self.buttons = [
                B((r.x + 24, y, 200, 46), "Chơi lại", lambda: game.goto(play.PlayScene(game, city.level)), (230, 160, 50), 26),
                B((r.x + 240, y, 200, 46), back[0], back[1], (220, 120, 60), 24),
                B((r.x + 456, y, 200, 46), "Về menu", lambda: game.goto(menus.MenuScene(game)), (120, 130, 120), 26)]
            if self.nz_button:
                self.buttons.append(self.nz_button)
            self._share_buttons()
            return
        self.buttons = [B((r.x + 24, y, 150, 46), "Chơi lại", lambda: game.goto(play.PlayScene(game, city.level)), (230, 160, 50), 26),
                        B((r.x + 186, y, 150, 46), "Chọn màn", lambda: game.goto(menus.LevelSelectScene(game)), (70, 150, 220), 26),
                        B((r.x + 348, y, 150, 46), "Xếp hạng", lambda: game.goto(menus.LeaderboardScene(game, lv)), (150, 120, 200), 26)]
        nxt = B((r.x + 510, y, 146, 46), "Màn tiếp ›", lambda: game.goto(play.PlayScene(game, LEVELS[lv])), (90, 185, 70), 26)
        nxt.enabled = lv < 48 and game.level_unlocked(lv + 1)
        if lv < 48 and city.finished == "win" and not nxt.enabled and game.stars_missing(lv + 1):
            nxt.label = "Cần %d ★" % LEVELS[lv]["stars_req"]
        self.buttons.append(nxt)
        if self.nz_button:
            self.buttons.append(self.nz_button)
        self._share_buttons()

    # ---- chia sẻ
    def _share_buttons(self):
        B, r = ui.Button, self.r
        y = r.bottom - 112
        self.buttons += [B((r.x + 24, y, 200, 36), "Lưu ảnh thành phố", self._shot, (60, 110, 160), 18),
                         B((r.x + 240, y, 200, 36), "Xem lại ván ▶", self._watch, (90, 150, 90), 18),
                         B((r.x + 456, y, 200, 36), "Mã thách đấu", self._challenge, (190, 110, 50), 18)]
        self.buttons[-2].enabled = bool(getattr(self.play, "replay_data", None))
        self.buttons[-1].enabled = SHARE.level_ref(self.city.start_level) is not None

    def _shot(self):
        hint = ("Mã thách đấu: %s (Xếp hạng → Chia sẻ)" % self.short_id) if self.short_id else None
        path = self.play.capture(hint)
        self.msg = ("Đã lưu ảnh: %s" % path) if path else "Không lưu được ảnh."
        audio.play("done" if path else "error")

    def _watch(self):
        from .social import ReplayScene
        data = REPLAY.clean(self.play.replay_data)
        if data:
            self.game.goto(ReplayScene(self.game, data))

    def _challenge(self):
        code = SHARE.challenge_code(self.city, self.game.profile["name"], self.seconds)
        if not code:
            return
        copied = SHARE.clip_put(code)
        self.msg = ("Đã chép mã thách đấu (%d ký tự). " % len(code) if copied else "") + "Đang lấy mã ngắn từ server…"
        self.req = online.share_upload("challenge", code)
        audio.play("click")

    def _mode_buttons(self, mode, r, y):
        g, B, city = self.game, ui.Button, self.city
        home = B((r.x + 456, y, 200, 46), "Về menu", lambda: g.goto(menus.MenuScene(g)), (120, 130, 120), 26)
        if mode == "run":
            from .. import run as RUN
            run = g.profile.get("run") or {}
            label = "Chặng tiếp ›" if not run.get("over") else "Hành trình"
            return [B((r.x + 24, y, 300, 46), label, lambda: g.goto(modes.RunScene(g)), (150, 90, 190), 26), home]
        if mode == "challenge":
            from .social import ShareScene
            back = B((r.x + 240, y, 200, 46), "Chia sẻ", lambda: g.goto(ShareScene(g)), (40, 130, 150), 24)
        elif mode == "scenario":
            back = B((r.x + 240, y, 200, 46), "Kịch bản khác", lambda: g.goto(modes.ScenarioScene(g)), (40, 130, 150), 24)
        else:
            from . import editor
            back = B((r.x + 240, y, 200, 46), "Màn tự tạo", lambda: g.goto(editor.CustomScene(g)), (60, 140, 160), 24)
        return [B((r.x + 24, y, 200, 46), "Chơi lại", lambda: g.goto(play.PlayScene(g, city.level)), (230, 160, 50), 26),
                back, home]

    def _endless(self):
        """Chơi tiếp chính thành phố vừa thắng với hành trình Net Zero 2050."""
        from ..netzero import go_endless
        city = go_endless(self.city)
        p = play.PlayScene(self.game, city.level, city=city, elapsed=self.seconds)
        p.toasts = []
        p.overlay = "nz_intro"
        p.speed = 1
        audio.play("achieve")
        self.game.goto(p)

    def update(self, dt):
        if self.req and self.req.done:
            req, self.req = self.req, None
            if req.ok:
                self.short_id = req.result.get("id")
                SHARE.clip_put(self.short_id)
                self.msg = "Mã thách đấu ngắn: %s (đã chép) – bạn bè vào Xếp hạng → Chia sẻ để nhập." % self.short_id
            else:
                self.msg = self.msg.replace("Đang lấy mã ngắn từ server…", "") + "Không có server: gửi mã dài cho bạn bè."
        before = self.t
        self.t += dt
        self.play.r.update(dt)
        for k in range(self.city.stars()):      # tiếng "ting" đúng lúc mỗi ngôi sao hiện ra
            if before <= 0.4 + k * 0.35 < self.t:
                audio.play("star")

    def draw(self, s):
        p = self.play
        p.r.draw(s, p.camx, p.camy)
        draw.rect(s, (0, 0, 0, 120), (0, 0, SCREEN_W, SCREEN_H))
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
                 ("Dân số", "%d" % c.pop), ("Ngân sách / vật liệu", "$%d / %d" % (c.money, c.mat)),
                 ("Điểm lá xanh", "%+d" % c.eco),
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
        notes = []
        if self.bonus:
            what = {"boss": "hạ màn trùm", "scenario": "hoàn thành kịch bản", "run": "đi hết hành trình"}.get(
                c.level.get("mode"), "thử thách ngày")
            notes.append("Thưởng %s: +%d sao để mua nâng cấp!" % (what, self.bonus))
        if self.new_ach:
            notes.append("Thành tựu mới: " + ", ".join(ACH.BY_ID[a][1] for a in self.new_ach))
        ch = c.level.get("challenge")
        if ch:
            mine = (st, -c.turn) if won else (0, 0)
            theirs = (ch["stars"], -ch["turns"]) if ch["won"] else (0, 0)
            verdict = "Bạn THẮNG thách đấu!" if mine > theirs else "Hòa!" if mine == theirs else "Bạn chưa vượt được"
            notes.insert(0, "%s Bạn: %d★ %d lượt • %s: %d★ %d lượt" % (verdict, st if won else 0, c.turn, ch["by"],
                                                                     ch["stars"], ch["turns"]))
        if self.msg:
            notes.append(self.msg)
        if notes:
            ui.text_block(s, "   ".join(notes), (r.x + 50, r.bottom - 150), 17, r.w - 100, (170, 120, 20), gap=0)
        super().draw(s)

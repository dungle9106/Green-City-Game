"""Bảng xếp hạng (nhiều loại), Chia sẻ & phát lại, màn hình xem lại ván.

  LeaderboardScene – các tab: màn chiến dịch, thử thách ngày, màn trùm, kịch bản, hành trình, tổng sao.
                     Có server thì lấy từ server (luồng nền), không thì dùng kết quả trên máy này.
  ShareScene       – ô nhập mã (gõ hoặc Ctrl+V): mã thách đấu GCC1, mã phát lại GCR1, mã màn tự tạo GC1,
                     hoặc mã ngắn 6 ký tự lấy từ server; danh sách các ván đã lưu để xem lại / chia sẻ.
  ReplayScene      – xem lại một ván: thành phố tự xây lại đúng từng hành động, có tua nhanh.
"""
import datetime

import pygame

from .. import audio, online, replay as REPLAY, share as SHARE, storage, ui
from ..config import SCREEN_W, SCREEN_H
from ..levels import BOSSES
from ..render import Renderer
from .base import Scene, title_banner, today_key
from . import menus, play

TABS = [("level", "Màn"), ("daily", "Thử thách ngày"), ("boss", "Màn trùm"), ("scenario", "Kịch bản"),
        ("run", "Hành trình"), ("stars", "Tổng sao")]


def _shift_day(key, d):
    day = datetime.date(key // 10000, key // 100 % 100, key % 100) + datetime.timedelta(days=d)
    return int(day.strftime("%Y%m%d"))


class LeaderboardScene(Scene):
    def __init__(self, game, level=None, tab=None):
        super().__init__(game)
        from ..scenarios import SCENARIOS
        self.scen_ids = [S["id"] for S in SCENARIOS]
        self.dt = 0
        self.tab = tab or "level"
        self.sel = {"level": level or 1, "daily": today_key(), "boss": 0, "scenario": 0}
        self.req = None
        self.status = online.health()
        self._build()
        self._fetch()

    # ---- bảng đang xem
    def board(self):
        t = self.tab
        if t == "level":
            return "level:%d" % self.sel["level"]
        if t == "daily":
            return "daily:%d" % self.sel["daily"]
        if t == "boss":
            return "boss:%d" % self.sel["boss"]
        if t == "scenario":
            return "scenario:%s" % self.scen_ids[self.sel["scenario"]]
        if t == "run":
            return "run"
        return None

    def board_title(self):
        t, v = self.tab, self.sel.get(self.tab)
        if t == "level":
            return "Màn %d" % v
        if t == "daily":
            return "%02d/%02d/%d%s" % (v % 100, v // 100 % 100, v // 10000, " (hôm nay)" if v == today_key() else "")
        if t == "boss":
            return BOSSES[v]["name"]
        if t == "scenario":
            from ..scenarios import BY_ID
            return BY_ID[self.scen_ids[v]]["name"]
        return "Hành trình ngẫu nhiên" if t == "run" else "Tổng số sao (màn chiến dịch)"

    def _build(self):
        g, B = self.game, ui.Button
        self.buttons = [B((20, 16, 110, 40), "‹ Menu", lambda: g.goto(menus.MenuScene(g)), (120, 130, 120), 24),
                        B((SCREEN_W - 290, 16, 270, 40), "Chia sẻ & phát lại ›", lambda: g.goto(ShareScene(g)),
                          (40, 130, 150), 20)]
        x = 90
        for tid, name in TABS:
            w = ui.font(19).size(name)[0] + 34
            b = B((x, 120, w, 38), name, lambda t=tid: self._set_tab(t), (90, 150, 220), 19)
            b.active = self.tab == tid
            self.buttons.append(b)
            x += w + 8
        if self.tab in ("level", "daily", "boss", "scenario"):
            self.buttons += [B((SCREEN_W // 2 - 270, 172, 44, 36), "‹", lambda: self._move(-1), (90, 150, 220), 28),
                             B((SCREEN_W // 2 + 226, 172, 44, 36), "›", lambda: self._move(1), (90, 150, 220), 28)]

    def _set_tab(self, t):
        self.tab = t
        audio.play("click")
        self._build()
        self._fetch()

    def _move(self, d):
        t = self.tab
        if t == "level":
            self.sel[t] = max(1, min(48, self.sel[t] + d))
        elif t == "daily":
            self.sel[t] = min(today_key(), _shift_day(self.sel[t], d))
        elif t == "boss":
            self.sel[t] = (self.sel[t] + d) % len(BOSSES)
        else:
            self.sel[t] = (self.sel[t] + d) % len(self.scen_ids)
        self._fetch()

    def _fetch(self):
        b = self.board()
        self.req = online.leaderboard(b) if b else online.stars_leaderboard()

    def update(self, dt):
        self.dt = dt

    # ---- dữ liệu hiển thị
    def _rows(self):
        """(nguồn, các dòng). Có server thì dùng server, không thì kết quả trên máy này."""
        if self.req and self.req.done and self.req.ok and isinstance(self.req.result, list):
            return "server", self.req.result
        p = self.game.profile
        if self.tab == "stars":
            return "máy này", [{"player": p["name"], "stars": storage.total_stars(p), "levels": len(p["levels"])}]
        rows = list(p.get("boards", {}).get(self.board(), []))
        if self.tab == "level" and not rows:      # hồ sơ cũ: kết quả màn chiến dịch nằm ở "leaderboard"
            rows = sorted((r for r in p.get("leaderboard", []) if r["level"] == self.sel["level"]),
                          key=lambda r: (-r["stars"], r["turns"], r["seconds"]))
        return "máy này", rows

    def draw(self, s):
        g = self.game
        g.backdrop.draw(s, self.dt)
        ui.panel(s, pygame.Rect(60, 64, SCREEN_W - 120, SCREEN_H - 78), (240, 248, 235), 235, 20)
        title_banner(s, "Bảng xếp hạng", 96, 50)
        ui.text(s, self.board_title(), (SCREEN_W // 2, 190), 26, (40, 60, 40), "center")
        st = self.status
        srv = ("trực tuyến" if st.ok else "ngoại tuyến – " + st.error) if st.done else "đang kết nối…"
        ui.text(s, "Server: %s (%s)" % (online.API_URL, srv), (90, SCREEN_H - 34), 16,
                (40, 120, 60) if st.done and st.ok else (140, 110, 90))
        if self.req and not self.req.done:
            ui.text(s, "Đang tải…", (SCREEN_W // 2, 260), 22, (120, 120, 120), "center")
            super().draw(s)
            return
        src, rows = self._rows()
        ui.text(s, "Nguồn: " + src, (SCREEN_W - 90, 230), 17, (120, 120, 120), "topright")
        x0, y0 = 110, 260
        if self.tab == "stars":
            head = ("#", "Người chơi", "Sao", "Số màn")
        elif self.tab == "run":
            head = ("#", "Người chơi", "Điểm (chặng × 100 + sao)", "Thời gian")
        else:
            head = ("#", "Người chơi", "Sao", "Lượt • thời gian")
        cols = (x0 + 10, x0 + 60, x0 + 520, x0 + 780)
        for h, x in zip(head, cols):
            ui.text(s, h, (x, y0 - 24), 17, (90, 110, 90))
        for i, r in enumerate(rows[:12]):
            y = y0 + i * 30
            me = r.get("player") == g.profile["name"]
            ui.rrect(s, pygame.Rect(x0, y, SCREEN_W - 2 * x0, 26), (255, 248, 210) if me else
                     (255, 255, 250) if i % 2 == 0 else (236, 242, 232), 6)
            ui.text(s, "%d." % (i + 1), (cols[0], y + 13), 19, (90, 90, 90), "midleft")
            ui.text(s, str(r.get("player", "?")), (cols[1], y + 13), 19, (40, 50, 40), "midleft")
            if self.tab == "stars":
                ui.draw_star(s, cols[2] + 8, y + 13, 9, (255, 210, 40))
                ui.text(s, "%d" % r.get("stars", 0), (cols[2] + 22, y + 13), 19, (40, 50, 40), "midleft")
                ui.text(s, "%d" % r.get("levels", 0), (cols[3], y + 13), 19, (40, 50, 40), "midleft")
            elif self.tab == "run":
                sc = r.get("score") or 0
                ui.text(s, "%d  (qua %d chặng, %d ★)" % (sc, sc // 100, sc % 100), (cols[2], y + 13), 19, (40, 50, 40),
                        "midleft")
                ui.text(s, "%ds" % r.get("seconds", 0), (cols[3], y + 13), 19, (40, 50, 40), "midleft")
            else:
                for k in range(3):
                    ui.draw_star(s, cols[2] + 8 + k * 22, y + 13, 9,
                                 (255, 210, 40) if k < r.get("stars", 0) else (220, 220, 215))
                ui.text(s, "%d lượt • %ds" % (r.get("turns", 0), r.get("seconds", 0)), (cols[3], y + 13), 19,
                        (40, 50, 40), "midleft")
        if not rows:
            ui.text(s, "Chưa có kết quả nào trên bảng này.", (SCREEN_W // 2, y0 + 30), 20, (130, 130, 130), "center")
        super().draw(s)


# ====================================================================== chia sẻ & phát lại
class ShareScene(Scene):
    def __init__(self, game, msg=""):
        super().__init__(game)
        self.dt = 0
        self.text = ""
        self.editing = True
        self.msg = msg
        self.pending = None        # (Request, việc cần làm khi xong)
        self.short_ids = {}        # vị trí ván → mã ngắn
        pygame.key.start_text_input()
        self._build()

    def _input_rect(self):
        return pygame.Rect(100, 170, SCREEN_W - 380, 46)

    def _replays(self):
        return list(reversed(self.game.profile.get("replays", [])))

    def _build(self):
        g, B = self.game, ui.Button
        self.buttons = [B((20, 16, 110, 40), "‹ Xếp hạng", lambda: self._leave(LeaderboardScene(g)), (120, 130, 120), 20),
                        B((SCREEN_W - 270, 170, 80, 46), "Dán", self._paste, (60, 140, 160), 22),
                        B((SCREEN_W - 182, 170, 82, 46), "Mở ›", lambda: self._open(self.text), (90, 185, 70), 22)]
        for i, d in enumerate(self._replays()):
            r = self._row(i)
            x = r.right - 4
            for lbl, fn, col, w in (("Mã ngắn", lambda k=i: self._short(k), (150, 120, 200), 110),
                                    ("Chép mã", lambda k=i: self._copy(k), (90, 150, 220), 100),
                                    ("Xem lại ▶", lambda k=i: self._watch(k), (90, 185, 70), 110)):
                x -= w + 8
                self.buttons.append(B((x, r.y + 9, w, 36), lbl, fn, col, 17))

    def _row(self, i):
        return pygame.Rect(100, 300 + i * 50, SCREEN_W - 200, 54 - 6)

    def _leave(self, scene):
        pygame.key.stop_text_input()
        self.game.goto(scene)

    def handle(self, ev):
        if ev.type == pygame.TEXTINPUT:
            if len(self.text) < 200000:
                self.text += ev.text
            return True
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
                return True
            if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._open(self.text)
                return True
            if ev.key == pygame.K_v and ev.mod & (pygame.KMOD_CTRL | pygame.KMOD_META):
                self._paste()
                return True
            if ev.key == pygame.K_ESCAPE:
                self._leave(LeaderboardScene(self.game))
                return True
        return super().handle(ev)

    def _paste(self):
        got = SHARE.clip_get().strip()
        if got:
            self.text = got
            self.msg = "Đã dán %d ký tự – bấm Mở." % len(got)
        else:
            self.msg = "Clipboard trống hoặc không truy cập được. Hãy gõ mã ngắn 6 ký tự."

    def _open(self, text):
        """Mở một mã bất kỳ: thách đấu, phát lại, màn tự tạo, hoặc mã ngắn trên server."""
        from .. import custom as CU
        code = (text or "").strip()
        g = self.game
        if code.startswith(SHARE.CHALLENGE_PREFIX):
            L = SHARE.challenge_level(code, g.bal)
            if L:
                audio.play("click")
                return self._leave(play.PlayScene(g, L))
        elif code.startswith(REPLAY.PREFIX):
            data = REPLAY.from_code(code)
            if data and REPLAY.make_city(g.bal, data):
                audio.play("click")
                return self._leave(ReplayScene(g, data))
        elif code.startswith(CU.CODE_PREFIX):
            sp = CU.import_code(g.profile, code)
            if sp:
                storage.save(g.profile)
                from . import editor
                return self._leave(editor.CustomScene(g))
        elif len(code) == 6 and code.isalnum():
            self.msg = "Đang lấy mã %s từ server…" % code.upper()
            self.pending = (online.share_fetch(code), "open")
            return
        audio.play("error")
        self.msg = "Mã không hợp lệ (mã thách đấu bắt đầu bằng GCC1:, mã phát lại bằng GCR1:, màn tự tạo bằng GC1:)."

    def _watch(self, k):
        data = REPLAY.clean(self._replays()[k])
        if data and REPLAY.make_city(self.game.bal, data):
            self._leave(ReplayScene(self.game, data))
        else:
            self.msg = "Ván này không xem lại được."

    def _copy(self, k):
        code = REPLAY.to_code(self._replays()[k])
        self.msg = ("Đã chép mã phát lại (%d ký tự)." % len(code)) if SHARE.clip_put(code) else \
            "Không truy cập được clipboard – hãy dùng Mã ngắn (cần server)."

    def _short(self, k):
        if k in self.short_ids:
            SHARE.clip_put(self.short_ids[k])
            self.msg = "Mã ngắn: %s (đã chép)" % self.short_ids[k]
            return
        self.msg = "Đang gửi ván lên server…"
        self.pending = (online.share_upload("replay", REPLAY.to_code(self._replays()[k])), ("short", k))

    def update(self, dt):
        self.dt = dt
        if self.pending and self.pending[0].done:
            req, what = self.pending
            self.pending = None
            if not req.ok:
                self.msg = "Server: " + req.error
                audio.play("error")
            elif what == "open":
                self._open((req.result or {}).get("code", ""))
            else:
                sid = req.result.get("id", "")
                self.short_ids[what[1]] = sid
                SHARE.clip_put(sid)
                self.msg = "Mã ngắn: %s – đã chép. Bạn bè gõ mã này vào ô trên để xem lại ván." % sid
                audio.play("done")

    def draw(self, s):
        g = self.game
        g.backdrop.draw(s, self.dt)
        ui.panel(s, pygame.Rect(60, 64, SCREEN_W - 120, SCREEN_H - 78), (236, 246, 248), 236, 20, (60, 140, 160))
        title_banner(s, "Chia sẻ & phát lại", 96, 50)
        ui.text(s, "Dán mã thách đấu, mã phát lại, mã màn tự tạo – hoặc gõ mã ngắn 6 ký tự:", (100, 142), 18, (50, 80, 90))
        r = self._input_rect()
        ui.rrect(s, r, (255, 255, 255), 10, 2, (60, 150, 160))
        shown = self.text if len(self.text) < 70 else self.text[:34] + " … " + self.text[-30:]
        cur = "|" if pygame.time.get_ticks() // 400 % 2 else ""
        ui.text(s, shown + cur, (r.x + 12, r.centery), 20, (40, 50, 40), "midleft")
        if self.msg:
            ui.text(s, self.msg, (100, 232), 17, (40, 110, 120))
        reps = self._replays()
        ui.text(s, "Các ván đã chơi gần đây (%d) – xem lại từng nước đi, hoặc gửi cho bạn bè:" % len(reps), (100, 270), 18,
                (50, 80, 90))
        if not reps:
            ui.text(s, "Chơi xong một màn là ván đó được lưu ở đây.", (100, 310), 18, (130, 130, 130))
        for i, d in enumerate(reps):
            rr = self._row(i)
            ui.rrect(s, rr, (255, 255, 252), 10, 2, (180, 205, 205))
            res = {"win": "Thắng", "lose": "Thua"}.get(d.get("result"), "Dở dang")
            ui.text(s, "%s • %s" % (d.get("name", "?"), res), (rr.x + 14, rr.y + 6), 19, (40, 60, 60))
            ui.text(s, "%s • %d lượt • %d hành động • %s" % (d.get("player", "?"), d.get("turns", 0),
                                                           len(d.get("actions", [])), d.get("date", "")),
                    (rr.x + 14, rr.y + 28), 14, (110, 120, 120))
            for k in range(3):
                ui.draw_star(s, rr.x + 470 + k * 20, rr.y + 24, 8,
                             (255, 215, 40) if k < d.get("stars", 0) else (225, 225, 220))
        super().draw(s)


# ====================================================================== xem lại ván
class ReplayScene(play.PlayScene):
    SPEEDS = [0, 1, 2, 4, 8]

    def __init__(self, game, data):
        city = REPLAY.make_city(game.bal, data)
        self.data = data
        self.player = REPLAY.Player(city, data)
        self.feed = []
        self.done = False
        super().__init__(game, city.level, city=city)
        self.toasts = []
        self.overlay = None
        self.speed = 2
        self.cat = None

    def autosave(self):
        pass

    def _hover_collect(self):
        pass            # xem lại ván: không được tự thu bong bóng (sẽ làm lệch ván đang phát)

    def _build_ui(self):
        super()._build_ui()
        B = ui.Button
        x = SCREEN_W // 2 + 150
        self.rp_buttons = []
        for i, sp in enumerate(self.SPEEDS):
            b = B((x + i * 50, SCREEN_H - 52, 44, 36), "II" if sp == 0 else "x%d" % sp, lambda v=sp: self._set_speed(v),
                  (110, 120, 112), 17)
            self.rp_buttons.append((sp, b))
        self.rp_exit = B((SCREEN_W - 122, SCREEN_H - 52, 108, 36), "Thoát", self._exit, (200, 90, 70), 19)

    def _all_buttons(self):
        return [b for _, b in self.rp_buttons] + [self.rp_exit] + [b for _, b in self.speed_buttons]

    def _exit(self):
        self.game.goto(ShareScene(self.game))

    def _restart(self):
        self.game.goto(ReplayScene(self.game, self.data))

    def _advance(self):
        if self.done:
            return
        c = self.city
        for label, pos in self.player.step():
            self.feed.append("Lượt %d: %s" % (c.turn, label))
            if pos:
                wx, wy = Renderer.world(*pos)
                self.r.fx.burst(wx, wy - 20, 18, 30, ((255, 230, 120), (255, 255, 255)), 0.9, 0.25, 1.4)
        self.feed = self.feed[-7:]
        for kind, m in c.messages:
            if kind == "event":
                from ..events import INFO as EVENT_INFO
                self.toast(EVENT_INFO[m][0], (150, 90, 50), 3)
        c.messages.clear()
        if self.player.finished():
            self.player.apply_turn()
            self.done = True
            self.speed = 0
            self.overlay = "rp_end"
            audio.play("win" if c.finished == "win" else "click")

    def update(self, dt):
        if self.city.finished and not self.done:      # vd. ván có chơi tiếp Net Zero sau khi thắng
            self._advance()
        if self.overlay == "rp_end":
            self.r.update(dt)
            return
        super().update(dt)

    def handle(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                self._exit()
            elif ev.key == pygame.K_SPACE:
                self.speed = 0 if self.speed else 2
            elif ev.key in (pygame.K_k, pygame.K_F12):
                path = self.capture("Phát lại ván của %s" % self.data.get("player", "?"))
                self.toast(("Đã lưu ảnh: " + path) if path else "Không lưu được ảnh", (60, 110, 160), 3)
            return True
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if self.overlay:
                for b in self.overlay_buttons():
                    if b.handle(ev):
                        return True
                return True
            for b in self._all_buttons():
                if b.handle(ev):
                    return True
            return True
        if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            return True
        return super().handle(ev)       # di chuyển, phóng to bản đồ

    def _draw_left(self, s):
        pass

    def _overlay_rect(self):
        if self.overlay == "rp_end":
            return pygame.Rect(SCREEN_W // 2 - 280, 170, 560, 330)
        return super()._overlay_rect()

    def overlay_buttons(self):
        if self.overlay == "rp_end":
            r = self._overlay_rect()
            if not hasattr(self, "_rp_btns"):
                self._rp_btns = [ui.Button((r.x + 40, r.bottom - 66, 220, 46), "Xem lại từ đầu", self._restart,
                                           (90, 185, 70), 22),
                                 ui.Button((r.right - 260, r.bottom - 66, 220, 46), "Thoát", self._exit, (120, 130, 120), 22)]
            return self._rp_btns
        return []

    def _ov_rp_end(self, s, r):
        c = self.city
        ui.panel(s, r, (246, 250, 240), 250, 18)
        ui.text(s, "Hết phát lại", (r.centerx, r.y + 40), 32, (40, 90, 40), "center")
        res = {"win": "THẮNG – %d ★" % c.stars(), "lose": "THUA – " + c.lose_reason}.get(c.finished, "Ván dở dang")
        ui.text(s, "%s • %s" % (self.data.get("name", ""), res), (r.centerx, r.y + 86), 21, (60, 70, 60), "center")
        ui.text(s, c.summary_line(), (r.centerx, r.y + 122), 15, (90, 100, 90), "center")
        ok = self.player.matches()
        ui.text(s, "✓ Kết quả trùng khớp với ván gốc" if ok else "⚠ Kết quả lệch so với ván gốc (có thể do khác phiên bản game)",
                (r.centerx, r.y + 160), 19, (40, 130, 50) if ok else (190, 110, 40), "center")

    def draw(self, s):
        super().draw(s)
        if self.overlay:
            return
        p = pygame.Rect(84, SCREEN_H - 62, SCREEN_W - 98, 56)
        ui.panel(s, p, (30, 40, 32), 215, 12, (120, 160, 110))
        ui.text(s, "PHÁT LẠI • %s • %s" % (self.data.get("name", ""), self.data.get("player", "")), (p.x + 14, p.y + 8), 18,
                (255, 240, 170))
        total = max(1, self.data.get("turns", 1))
        ui.bar(s, (p.x + 14, p.y + 34, 380, 10), min(1.0, self.city.turn / total), (120, 200, 90))
        ui.text(s, "Lượt %d/%d" % (self.city.turn, total), (p.x + 404, p.y + 39), 16, (230, 235, 225), "midleft")
        for sp, b in self.rp_buttons:
            b.active = self.speed == sp
            b.draw(s)
        self.rp_exit.draw(s)
        fr = pygame.Rect(84, SCREEN_H - 70 - 22 * len(self.feed) - 12, 360, 22 * len(self.feed) + 8)
        if self.feed:
            ui.panel(s, fr, (30, 40, 32), 180, 10, (100, 130, 100))
            for i, line in enumerate(self.feed):
                ui.text(s, line, (fr.x + 10, fr.y + 6 + i * 22), 16, (235, 240, 230))

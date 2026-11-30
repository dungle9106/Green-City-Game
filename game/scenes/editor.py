"""Trình tạo màn và danh sách màn tự tạo.

EditorScene dùng lại toàn bộ màn chơi (bản đồ, thẻ công trình, phá bỏ, bảng thông tin, nâng cấp) nhưng thời gian
đứng yên, xây miễn phí, và có thêm bảng Thiết lập: tên màn, vùng đất, kích thước, ngân sách, số lượt, mục tiêu.
Bản thiết kế lưu trong hồ sơ người chơi và (trên máy tính) trong thư mục custom_levels/ – xem game/custom.py.
"""
import pygame

from .. import audio, custom as CU, storage, ui
from ..config import SCREEN_W, SCREEN_H
from ..gfx import draw
from ..levels import LANDS
from ..render import LAND_LOOK
from .base import Scene, title_banner
from . import menus, play

BLOCKED_KEYS = (pygame.K_SPACE, pygame.K_n, pygame.K_p, pygame.K_TAB, pygame.K_g, pygame.K_e, pygame.K_r, pygame.K_b)


def clip_put(text):
    try:
        if not pygame.scrap.get_init():
            pygame.scrap.init()
        pygame.scrap.put_text(text)
        return True
    except Exception:
        return False


def clip_get():
    try:
        if not pygame.scrap.get_init():
            pygame.scrap.init()
        return pygame.scrap.get_text() or ""
    except Exception:
        return ""


class EditorScene(play.PlayScene):
    def __init__(self, game, spec=None, overlay=None):
        self.spec = CU.clean(spec) if spec else CU.blank_spec(author=game.profile.get("name", ""))
        if spec and spec.get("id"):
            self.spec["id"] = spec["id"]
        L = CU.make_level(self.spec, game.bal)
        L.update(mode="editor", margin=0, money=10 ** 9, mat=10 ** 9, leaf=10 ** 6, no_disasters=True,
                 name="Trình tạo màn")
        self.name_edit = False
        super().__init__(game, L)
        self.overlay = overlay
        self.speed = 0

    # ------------------------------------------------------------------ bỏ những gì chỉ có khi chơi thật
    def autosave(self):
        pass                        # không bao giờ lưu trình tạo màn vào ô "Tiếp tục"

    def _advance(self):
        pass

    def _build_ui(self):
        super()._build_ui()
        B = ui.Button
        self.round_buttons = [self.round_buttons[3]]           # chỉ giữ nút Phá bỏ
        x = SCREEN_W - 650
        self.ed_buttons = [
            B((x, 8, 150, 38), "Thiết lập & mục tiêu", lambda: self._open("editor"), (60, 140, 160), 17),
            B((x + 158, 8, 110, 38), "Lưu", self._save, (90, 185, 70), 22),
            B((x + 276, 8, 130, 38), "Chơi thử ›", self._test, (230, 150, 50), 21),
            B((x + 414, 8, 150, 38), "Lưu & thoát", self._exit, (120, 130, 150), 20),
            B((x + 572, 8, 68, 38), "Xóa hết", self._clear, (200, 90, 70), 15),
        ]

    def _all_buttons(self):
        return [self.btn_menu] + [b for _, b in self.cat_buttons] + self.round_buttons + self.ed_buttons

    def _build_info_buttons(self):
        super()._build_info_buttons()
        self.buttons = [b for b in self.buttons if not b.label.startswith("Hạng xanh")]   # hạng xanh không được lưu

    def handle(self, ev):
        if self.name_edit:
            if ev.type == pygame.TEXTINPUT:
                if len(self.spec["name"]) < 30:
                    self.spec["name"] += ev.text
                return True
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_BACKSPACE:
                    self.spec["name"] = self.spec["name"][:-1]
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                    self._stop_name()
                return True
        if ev.type == pygame.KEYDOWN and ev.key in BLOCKED_KEYS:
            return True
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.overlay == "editor":
            if self._name_rect().collidepoint(ev.pos):
                self.name_edit = True
                pygame.key.start_text_input()
                return True
            self._stop_name()
        return super().handle(ev)

    def _stop_name(self):
        if self.name_edit:
            self.name_edit = False
            self.spec["name"] = self.spec["name"].strip() or "Màn của tôi"
            pygame.key.stop_text_input()

    # ------------------------------------------------------------------ bản thiết kế
    def _collect(self):
        c = self.city
        M = c.margin
        self.spec["preset"] = sorted([b.kind, b.x - M, b.y - M, b.level] for b in c.grid.values())
        return self.spec

    def _rebuild(self):
        self.game.goto(EditorScene(self.game, self._collect(), overlay=self.overlay))

    def _save(self, quiet=False):
        p = self.game.profile
        spec = CU.save_spec(p, self._collect())
        self.spec["id"] = spec["id"]
        storage.save(p)
        if not quiet:
            audio.play("done")
            path = CU._path(spec["id"])
            self.toast("Đã lưu \"%s\"%s" % (spec["name"], (" – file: custom_levels/%s.json" % spec["id"])
                                              if storage.IS_WEB is False and path else ""), (40, 120, 50), 3)
        return spec

    def _test(self):
        spec = self._save(quiet=True)
        self.game.goto(play.PlayScene(self.game, CU.make_level(spec, self.game.bal)))

    def _exit(self):
        self._stop_name()
        self._save(quiet=True)
        self.game.goto(CustomScene(self.game))

    def _clear(self):
        for b in list(self.city.grid.values()):
            self.city.demolish(b)
        self.selected = None
        self.buttons = []
        self.toast("Đã xóa mọi công trình dựng sẵn", (120, 90, 60), 2)

    def _set(self, key, v, rebuild=False):
        self.spec[key] = v
        audio.play("click")
        if rebuild:
            self._rebuild()
        self._ob_cache = (None, None)

    def _step(self, key, d, lo, hi):
        self._set(key, max(lo, min(hi, self.spec[key] + d)))

    def _toggle_goal(self, key):
        goals = self.spec["goals"]
        have = [g[0] for g in goals]
        if key in have:
            if len(goals) > 1:
                goals.pop(have.index(key))
        elif len(goals) < CU.MAX_GOALS:
            goals.append([key, CU.GOAL_TYPES[key][3]])
        else:
            self.toast("Tối đa %d mục tiêu" % CU.MAX_GOALS, (190, 70, 50), 2)
        audio.play("click")
        self._ob_cache = (None, None)

    def _goal_step(self, key, sign):
        for g in self.spec["goals"]:
            if g[0] == key:
                op, fmt, step, d, lo, hi = CU.GOAL_TYPES[key]
                g[1] = max(lo, min(hi, g[1] + sign * step))
        audio.play("click")
        self._ob_cache = (None, None)

    # ------------------------------------------------------------------ bảng thiết lập
    def _overlay_rect(self):
        if self.overlay == "editor":
            return pygame.Rect(SCREEN_W // 2 - 490, 44, 980, 660)
        return super()._overlay_rect()

    def _name_rect(self):
        r = self._overlay_rect()
        return pygame.Rect(r.x + 130, r.y + 62, 380, 40)

    def overlay_buttons(self):
        if self.overlay == "editor":
            key = ("editor", self.spec["land"], self.spec["size"], self.spec["money"], self.spec["turns"],
                   self.spec["eco_star"], self.spec["disasters"], str(self.spec["goals"]))
            if not hasattr(self, "_ob_cache") or self._ob_cache[0] != key:
                self._ob_cache = (key, self._editor_buttons())
            return self._ob_cache[1]
        return super().overlay_buttons()

    def _make_overlay_buttons(self):
        if self.overlay == "menu":
            r = self._overlay_rect()
            B = ui.Button
            y = r.y + 110
            return [B((r.centerx - 140, y, 280, 46), "Tiếp tục sửa", self._close, (90, 185, 70), 26),
                    B((r.centerx - 140, y + 58, 280, 46), "Lưu & thoát", self._exit, (120, 130, 150), 24),
                    B((r.centerx - 140, y + 116, 280, 46), "Thoát không lưu",
                      lambda: self.game.goto(CustomScene(self.game)), (200, 90, 70), 24)]
        return super()._make_overlay_buttons()

    def _editor_buttons(self):
        B = ui.Button
        r = self._overlay_rect()
        sp = self.spec
        out = [B((r.right - 130, r.y + 14, 110, 36), "Xong", self._close, (90, 185, 70), 22)]
        for i, lid in enumerate(LANDS):
            b = B((r.x + 24 + i * 156, r.y + 142, 148, 38), self.game.bal["lands"][lid]["name"],
                  lambda v=lid: self._set("land", v, True), LAND_LOOK[lid]["edge"], 17)
            b.active = sp["land"] == lid
            out.append(b)
        for i, n in enumerate(CU.SIZES):
            b = B((r.x + 24 + i * 76, r.y + 222, 70, 36), "%d×%d" % (n, n), lambda v=n: self._set("size", v, True),
                  (110, 130, 160), 18)
            b.active = sp["size"] == n
            out.append(b)
        for j, (key, step, lo, hi) in enumerate((("money", 1000, 1000, 200000), ("turns", 5, 10, 300),
                                                 ("eco_star", 10, -100, 600))):
            x = r.x + 280 + j * 190
            out.append(B((x, r.y + 222, 36, 36), "−", lambda k=key, s=step, a=lo, b=hi: self._step(k, -s, a, b),
                         (210, 110, 80), 24))
            out.append(B((x + 128, r.y + 222, 36, 36), "+", lambda k=key, s=step, a=lo, b=hi: self._step(k, s, a, b),
                         (90, 170, 90), 24))
        b = B((r.x + 856, r.y + 222, 100, 36), "Có" if sp["disasters"] else "Không",
              lambda: self._set("disasters", not sp["disasters"]), (90, 150, 220), 19)
        b.active = sp["disasters"]
        out.append(b)
        have = {g[0]: g[1] for g in sp["goals"]}
        for i, key in enumerate(CU.GOAL_ORDER):
            x = r.x + 24 + (i % 2) * 470
            y = r.y + 320 + (i // 2) * 44
            on = key in have
            op, fmt, step, d, lo, hi = CU.GOAL_TYPES[key]
            label = CU.goal_label(key, have[key] if on else d)
            b = B((x, y, 330, 36), ("✓ " if on else "+ ") + label, lambda k=key: self._toggle_goal(k),
                  (60, 150, 90) if on else (170, 175, 170), 16)
            b.active = on
            out.append(b)
            if on and step:
                out.append(B((x + 338, y, 36, 36), "−", lambda k=key: self._goal_step(k, -1), (210, 110, 80), 22))
                out.append(B((x + 380, y, 36, 36), "+", lambda k=key: self._goal_step(k, 1), (90, 170, 90), 22))
        return out

    def _ov_editor(self, s, r):
        sp = self.spec
        ui.panel(s, r, (244, 248, 246), 250, 18, (60, 140, 160))
        ui.text(s, "Thiết lập màn chơi", (r.x + 24, r.y + 18), 30, (30, 90, 100))
        ui.text(s, "Tên màn:", (r.x + 24, r.y + 82), 20, (60, 70, 60), "midleft")
        nr = self._name_rect()
        ui.rrect(s, nr, (255, 255, 255), 10, 2, (60, 150, 160) if self.name_edit else (170, 180, 170))
        cur = "|" if self.name_edit and pygame.time.get_ticks() // 400 % 2 else ""
        ui.text(s, sp["name"] + cur, (nr.x + 12, nr.centery), 22, (40, 50, 40), "midleft")
        ui.text(s, "Tác giả: %s" % (sp["author"] or "–"), (nr.right + 20, nr.centery), 18, (110, 110, 100), "midleft")
        ui.text(s, "Vùng đất (đổi vùng hoặc kích thước sẽ dựng lại bản đồ, giữ các công trình còn vừa):", (r.x + 24, r.y + 116),
                17, (60, 70, 60))
        ui.text(s, self.game.bal["lands"][sp["land"]]["desc"], (r.x + 24, r.y + 190), 16, (30, 110, 120))
        labels = (("Kích thước", r.x + 24), ("Ngân sách", r.x + 280), ("Số lượt", r.x + 470), ("Lá cho ★3", r.x + 660),
                  ("Thiên tai", r.x + 856))
        for lbl, x in labels:
            ui.text(s, lbl, (x, r.y + 200), 17, (60, 70, 60))
        for j, (fmt, v) in enumerate((("$%d", sp["money"]), ("%d", sp["turns"]), ("%d", sp["eco_star"]))):
            x = r.x + 280 + j * 190
            ui.rrect(s, pygame.Rect(x + 40, r.y + 222, 84, 36), (255, 255, 252), 8, 2, (190, 200, 190))
            ui.text(s, fmt % v, (x + 82, r.y + 240), 19, (40, 50, 40), "center")
        ui.text(s, "≈ %d phút ở tốc độ x1 • ★2 khi xong trước lượt %d" % (sp["turns"] * self.turn_s / 60, sp["turns"] * 0.7),
                (r.x + 470, r.y + 270), 15, (110, 110, 100))
        ui.text(s, "Mục tiêu (chọn 1–%d, bấm để bật/tắt, −/+ để chỉnh):" % CU.MAX_GOALS, (r.x + 24, r.y + 294), 18,
                (60, 70, 60))
        ui.text(s, "Đặt công trình dựng sẵn ngay trên bản đồ (miễn phí). Bấm vào công trình để nâng cấp hoặc phá.",
                (r.centerx, r.bottom - 22), 16, (110, 110, 100), "center")

    # ------------------------------------------------------------------ HUD gọn cho trình tạo màn
    def _draw_hud(self, s):
        c = self.city
        draw.rect(s, (20, 40, 25, 150), (0, 0, SCREEN_W, 54))
        self.btn_menu.draw(s)
        ui.text(s, "Trình tạo màn: %s" % self.spec["name"], (112, 16), 21, (255, 255, 255), shadow=(0, 0, 0))
        land = self.game.bal["lands"][self.spec["land"]]["name"]
        ui.text(s, "%s • %d×%d • %d công trình • %d mục tiêu" % (land, self.spec["size"], self.spec["size"], len(c.grid),
                                                                len(self.spec["goals"])), (112, 38), 15, (210, 230, 210))
        for b in self.ed_buttons:
            b.draw(s)
        ui.panel(s, pygame.Rect(SCREEN_W - 300, 60, 290, 76), (30, 45, 34), 170, 10, (100, 130, 100))
        ui.text(s, "Dân %d • điện %d/%d • nước %d/%d" % (c.capacity * 0.6, c.supply, c.demand, c.water_supply,
                                                         c.water_demand), (SCREEN_W - 290, 68), 15, (230, 235, 225))
        ui.text(s, "Điểm lá %+d • AQI ban đầu %d" % (c.eco, c.aqi), (SCREEN_W - 290, 90), 15, (230, 235, 225))
        ui.text(s, "Thời gian đứng yên khi sửa màn", (SCREEN_W - 290, 112), 15, (190, 200, 180))

    def _draw_left(self, s):
        for cid, b in self.cat_buttons:
            b.active = self.cat == cid
            b.draw(s)
        bd = self.round_buttons[0]
        bd.active = self.bulldoze
        bd.draw(s)


class CustomScene(Scene):
    """Danh sách màn tự tạo: chơi, sửa, chia sẻ mã, xóa; tạo mới; dán mã người khác gửi."""
    PAGE = 6

    def __init__(self, game, page=0):
        super().__init__(game)
        self.dt = 0
        self.page = page
        self.confirm = None
        n = CU.import_folder(game.profile)
        if n:
            storage.save(game.profile)
        self.msg = ("Đã nạp %d màn mới từ thư mục custom_levels/" % n) if n else ""
        self._build()

    def _specs(self):
        return CU.all_specs(self.game.profile)

    def _build(self):
        g, B = self.game, ui.Button
        self.buttons = [B((20, 16, 110, 40), "‹ Menu", lambda: g.goto(menus.MenuScene(g)), (120, 130, 120), 24),
                        B((SCREEN_W // 2 - 300, 132, 290, 44), "+ Tạo màn mới", lambda: g.goto(EditorScene(g, overlay="editor")),
                          (90, 185, 70), 24),
                        B((SCREEN_W // 2 + 10, 132, 290, 44), "Dán mã chia sẻ", self._paste, (60, 140, 160), 22)]
        specs = self._specs()
        start = self.page * self.PAGE
        for i, sp in enumerate(specs[start:start + self.PAGE]):
            r = self._row(i)
            x = r.right - 4
            for lbl, fn, col, w in (("Xóa" if self.confirm != sp["id"] else "Chắc chưa?", lambda v=sp: self._delete(v),
                                     (200, 90, 70), 110),
                                    ("Chép mã", lambda v=sp: self._copy(v), (150, 120, 200), 100),
                                    ("Sửa", lambda v=sp: g.goto(EditorScene(g, v)), (60, 140, 160), 80),
                                    ("Chơi ›", lambda v=sp: self._play(v), (90, 185, 70), 96)):
                x -= w + 8
                self.buttons.append(B((x, r.y + 14, w, 38), lbl, fn, col, 18))
        pages = max(1, (len(specs) + self.PAGE - 1) // self.PAGE)
        if pages > 1:
            prev = B((SCREEN_W // 2 - 150, SCREEN_H - 66, 60, 38), "‹", lambda: self._goto_page(-1), (110, 130, 160), 26)
            nxt = B((SCREEN_W // 2 + 90, SCREEN_H - 66, 60, 38), "›", lambda: self._goto_page(1), (110, 130, 160), 26)
            prev.enabled, nxt.enabled = self.page > 0, self.page < pages - 1
            self.buttons += [prev, nxt]

    def _row(self, i):
        return pygame.Rect(SCREEN_W // 2 - 520, 196 + i * 74, 1040, 66)

    def _goto_page(self, d):
        self.page += d
        self._build()

    def _play(self, sp):
        audio.play("click")
        self.game.goto(play.PlayScene(self.game, CU.make_level(sp, self.game.bal)))

    def _copy(self, sp):
        code = CU.to_code(sp)
        if clip_put(code):
            self.msg = "Đã chép mã \"%s\" (%d ký tự) – gửi cho bạn bè để họ bấm Dán mã chia sẻ." % (sp["name"], len(code))
        else:
            path = CU.export_file(sp)
            self.msg = ("Không truy cập được clipboard. Gửi file %s cho bạn bè." % path) if path else \
                "Không truy cập được clipboard trên thiết bị này."
        audio.play("done")

    def _paste(self):
        sp = CU.import_code(self.game.profile, clip_get())
        if sp:
            storage.save(self.game.profile)
            self.msg = "Đã thêm màn \"%s\" từ mã chia sẻ." % sp["name"]
            audio.play("achieve")
            self.page = (len(self._specs()) - 1) // self.PAGE
        else:
            self.msg = "Clipboard không có mã màn chơi hợp lệ (mã bắt đầu bằng %s)." % CU.CODE_PREFIX
            audio.play("error")
        self._build()

    def _delete(self, sp):
        if self.confirm != sp["id"]:
            self.confirm = sp["id"]
        else:
            CU.delete_spec(self.game.profile, sp["id"])
            storage.save(self.game.profile)
            self.confirm = None
            self.msg = "Đã xóa \"%s\"." % sp["name"]
            self.page = min(self.page, max(0, (len(self._specs()) - 1) // self.PAGE))
        audio.play("click")
        self._build()

    def update(self, dt):
        self.dt = dt

    def draw(self, s):
        g = self.game
        g.backdrop.draw(s, self.dt)
        ui.panel(s, pygame.Rect(SCREEN_W // 2 - 560, 70, 1120, SCREEN_H - 84), (240, 246, 248), 238, 20, (60, 140, 160))
        title_banner(s, "Màn tự tạo", 104, 50)
        specs = self._specs()
        best = g.profile.get("custom_best", {})
        start = self.page * self.PAGE
        if not specs:
            ui.text(s, "Chưa có màn nào. Bấm \"Tạo màn mới\" để thiết kế thành phố và mục tiêu của riêng bạn!",
                    (SCREEN_W // 2, 300), 21, (70, 90, 90), "center")
            ui.text(s, "Màn do bạn bè gửi: bấm \"Dán mã chia sẻ\", hoặc chép file .json vào thư mục custom_levels/.",
                    (SCREEN_W // 2, 336), 18, (100, 110, 110), "center")
        for i, sp in enumerate(specs[start:start + self.PAGE]):
            r = self._row(i)
            look = LAND_LOOK[sp["land"]]
            ui.rrect(s, r, (255, 255, 252), 12, 2, (170, 200, 200))
            draw.rect(s, look["water"] or look["grass"], (r.x + 2, r.y + 2, 12, r.h - 4), border_radius=6)
            ui.text(s, sp["name"], (r.x + 26, r.y + 10), 22, (40, 60, 60))
            info = "%s • %d×%d • %d lượt • $%d • %d công trình • %s" % (
                g.bal["lands"][sp["land"]]["name"], sp["size"], sp["size"], sp["turns"], sp["money"], len(sp["preset"]),
                "; ".join(CU.goal_label(k, v) for k, v in sp["goals"][:3]) + ("…" if len(sp["goals"]) > 3 else ""))
            ui.text(s, info if len(info) < 96 else info[:94] + "…", (r.x + 26, r.y + 40), 14, (100, 110, 110))
            rec = best.get(sp["id"], {})
            for k in range(3):
                got = rec.get("stars", 0) > k
                ui.draw_star(s, r.x + 460 + k * 20, r.y + 20, 8, (255, 215, 40) if got else (230, 230, 225),
                             (150, 110, 20) if got else (170, 170, 170))
        if self.msg:
            ui.text(s, self.msg, (SCREEN_W // 2, SCREEN_H - 100), 18, (40, 110, 120), "center")
        ui.text(s, "Màn tự tạo không cộng sao nâng cấp. File: custom_levels/<mã>.json (máy tính).",
                (SCREEN_W // 2, SCREEN_H - 24), 15, (120, 130, 130), "center")
        super().draw(s)
